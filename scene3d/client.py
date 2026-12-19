"""Public Blender tests. Run this client from the root of a connected project."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import zipfile

from package import SAMPLE, SIZES, check, chunks, inspect_zip, png, sha

FARM = "AmanSiddiqi1/GitHub-Render-Farm"
API = "repos/"+FARM
ROOT = Path.cwd().resolve()
STATE = ROOT/"untracked/Don't Backup/Processing/Farm3D"
OUT = ROOT/"untracked/Don't Backup/Working files/Blender"


def gh(*args):
    return subprocess.check_output(["gh",*args],text=True).strip()


def api(endpoint):
    return json.loads(gh("api",API+endpoint))


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2)+"\n")
    tmp.replace(path)


def read(path):
    return json.loads(path.read_text())


def guard():
    r = api("")
    check(r["id"]==1503067565 and r["full_name"]==FARM and not r["private"] and not r["archived"]
          and gh("api","user","--jq",".login")==r["owner"]["login"]=="AmanSiddiqi1", "Wrong Farm or account")


def prepare(args):
    token="scene-"+secrets.token_hex(12)
    folder=STATE/token
    folder.mkdir(parents=True)
    source=folder/"inputs.zip"
    if args.synthetic:
        with zipfile.ZipFile(source,"x") as z:
            z.writestr("job.json",json.dumps(SAMPLE))
    else:
        check(args.zip.is_file(),"Missing package")
        inspect_zip(args.zip, project=ROOT)
        shutil.copyfile(args.zip,source)
    j=inspect_zip(source, project=ROOT)
    size=args.size or ("320x180" if j==SAMPLE else "1920x1080")
    check(j!=SAMPLE or size=="320x180","Synthetic size must be 320x180")
    check(1<=args.batch<=120,"Choose 1 to 120 frames per batch")
    parts=math.ceil(len(j["frames"])/args.batch)
    chunks(j["frames"],parts)
    write(folder/"receipt.json",dict(job=token,digest=sha(source),parts=parts,size=size))
    print(j["film"],len(j["frames"]),"frames in",parts,"parts at",size)
    print("Review this public package before submission:",source)
    print(token)


def release_id(token,digest,source):
    r=api("/releases/tags/"+token)
    check(r["tag_name"]==r["name"]==token and r["author"]["login"]=="AmanSiddiqi1"
          and r["prerelease"] and not r["draft"], "Unexpected release")
    assets=[a for a in r["assets"] if a["name"]=="inputs.zip"]
    if not assets:
        return None
    a=assets[0]
    check(len(assets)==1 and a["digest"]=="sha256:"+digest and a["size"]==source.stat().st_size
          and a["state"]=="uploaded" and type(a["id"]) is int,"Input asset mismatch")
    return a["id"]


def wait(receipt,path):
    token=receipt["job"]
    if "run" not in receipt:
        for _ in range(20):
            runs=api("/actions/workflows/render3d.yml/runs?event=workflow_dispatch&per_page=100")
            matches=[r for r in runs["workflow_runs"] if r["display_title"]=="Blender "+token]
            if matches:
                check(len(matches)==1,"Ambiguous run")
                receipt["run"]=matches[0]["id"]
                write(path,receipt)
                break
            time.sleep(5)
    run=receipt.get("run")
    check(type(run) is int,"No run found. Inspect the public release and dispatch before retrying.")
    print(f"https://github.com/{FARM}/actions/runs/{run}",flush=True)
    while True:
        task=api(f"/actions/runs/{run}")
        check(task["display_title"]=="Blender "+token and task["head_branch"]=="main"
              and task["event"]=="workflow_dispatch" and task["actor"]["login"]=="AmanSiddiqi1"
              and task["path"]==".github/workflows/render3d.yml","Unexpected run")
        if task["status"]=="completed":
            return task
        time.sleep(10)


def artifacts(run,expected):
    page=api(f"/actions/runs/{run}/artifacts?per_page=100")
    items=page["artifacts"]
    found={a["name"]:a["id"] for a in items}
    check(len(found)==len(items)==page["total_count"] and set(found)<=set(expected)
          and all(type(i) is int for i in found.values()),"Ambiguous or unexpected artifacts")
    return found


def verify(folder,frames,receipt,part,rev):
    check(folder.resolve()==folder,"Linked result")
    report=read(folder/"manifest.json")
    check(all(report[k]==receipt[k] for k in ("digest","size","parts")) and
          report["run"]==str(receipt["run"]) and report["part"]==part and report["revision"]==rev,
          "Result identity mismatch")
    names={f"{n:04d}.png" for n in frames}
    check(names==set(report["files"]) and {p.name for p in folder.iterdir()}==names|{"manifest.json"}
          and all(p.is_file() and not p.is_symlink() for p in folder.iterdir()),"Frame list mismatch")
    for name in names:
        png(folder/name,receipt["size"])
        check(sha(folder/name)==report["files"][name],"Frame checksum mismatch")
    return report["files"]


def retrieve(folder,j,r,task):
    token,run=r["job"],r["run"]
    expected={f"frames-{token}-{i}":(i,frames) for i,frames in enumerate(chunks(j["frames"],r["parts"]))}
    available=artifacts(run,expected)
    destination=OUT/token
    check(destination.resolve()==destination,"Linked output")
    destination.mkdir(exist_ok=True,parents=True)
    hashes={}
    for name,(part,frames) in expected.items():
        path=folder/name
        if not path.exists():
            if name not in available:
                continue
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                scratch=Path(temp)/"download"
                gh("run","download",str(run),"-R",FARM,"-n",name,"-D",str(scratch))
                verify(scratch,frames,r,part,task["head_sha"])
                scratch.rename(path)
        for filename,h in verify(path,frames,r,part,task["head_sha"]).items():
            target=destination/filename
            if not os.path.lexists(target):
                os.link(path/filename,target)
            check(not target.is_symlink() and sha(target)==h,"Local conflict. Inspect "+str(target))
            hashes[filename]=h
    missing=[f for f in j["frames"] if f"{f:04d}.png" not in hashes]
    if missing or task["conclusion"]!="success":
        print("Missing:",missing)
        raise SystemExit(f"Retained verified parts. Review run {run}, rerun failed jobs, then fetch {token}. Inputs remain public.")
    check({p.name for p in destination.glob("*.png")}==set(hashes),"Unexpected local frames")
    write(destination/"manifest.json",dict(film=j["film"],fps=j["fps"],revision=task["head_sha"],
                                            frames=hashes,approval="draft",**r))
    print("Verified",len(hashes),"frames in",destination,flush=True)
    asset=release_id(token,r["digest"],folder/"inputs.zip")
    if asset is not None:
        gh("api","--method","DELETE",API+f"/releases/assets/{asset}")
    check(release_id(token,r["digest"],folder/"inputs.zip") is None,"Input removal unconfirmed")
    for artifact in available.values():
        gh("api","--method","DELETE",API+f"/actions/artifacts/{artifact}")
    check(not artifacts(run,expected),"Result removal unconfirmed")
    r["cleaned"]=True
    write(folder/"receipt.json",r)
    print("Confirmed upload and all result artifacts removed")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("prepare")
    choice=p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--synthetic",action="store_true")
    choice.add_argument("--zip",type=Path)
    p.add_argument("--size",choices=SIZES)
    p.add_argument("--batch",type=int,default=6)
    for cmd in ("submit","fetch"):
        p=sub.add_parser(cmd)
        p.add_argument("job")
        if cmd=="submit":
            p.add_argument("--public",action="store_true",required=True)
    args=parser.parse_args()
    check(STATE.resolve()==STATE and OUT.resolve()==OUT,"Linked paths")
    if args.cmd=="prepare":
        return prepare(args)
    token=args.job
    check(re.fullmatch("scene-[a-f0-9]{24}",token),"Bad job ID")
    folder=STATE/token
    path=folder/"receipt.json"
    source=folder/"inputs.zip"
    check(folder.resolve()==folder and path.resolve()==path and source.resolve()==source,"Linked job")
    r=read(path)
    check(r["job"]==token and r["size"] in SIZES,"Package changed")
    check(isinstance(r["digest"],str),"Missing receipt digest")
    j=inspect_zip(source, authorized_digest=r["digest"],
                  project=ROOT if args.cmd=="submit" else None)
    chunks(j["frames"],r["parts"])
    guard()
    if args.cmd=="submit":
        if j!=SAMPLE:
            cloud=read(ROOT/"PROJECT_SETTINGS.json")["cloud_rendering"]
            check(cloud==dict(enabled=True,repository=FARM,mode="on_request"),"Cloud rendering disabled")
        check("started" not in r,"Already attempted. Use fetch and inspect public release.")
        r["started"]=True
        write(path,r)
        print("PUBLIC upload. Keep running through cleanup. If interrupted, fetch",token,flush=True)
        gh("release","create",token,str(source),"-R",FARM,"--target","main","--prerelease",
           "--title",token,"--notes","Temporary public renderer test. Cleanup follows verified retrieval.")
        check(release_id(token,r["digest"],source) is not None,"Missing upload")
        gh("workflow","run","render3d.yml","-R",FARM,"--ref","main",
           *[v for key in ("job","digest","parts","size") for v in ("-f",f"{key}={r[key]}")])
    retrieve(folder,j,r,wait(r,path))


if __name__=="__main__":
    main()
