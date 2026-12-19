"""One disjoint subset per runner, with no credentials in Blender's environment."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
from package import SIZES, SAMPLE, check, chunks, inspect_zip, png, sha

def render(source, digest, size, parts, part, output):
    check(size in SIZES and 0<=part<parts<=64, "Invalid range or size")
    check(sha(source)==digest, "Package digest mismatch")
    output = output.resolve()
    output.mkdir()
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder).resolve()
        job = inspect_zip(source, base)
        frames = chunks(job["frames"],parts)[part]
        check(len(frames)<=120, "Use smaller batches")
        args=["blender","--factory-startup","-b","-t","4","--disable-autoexec","--python-exit-code","1","--python"]
        if job==SAMPLE:
            check(size=="320x180","Synthetic size must be 320x180")
            args += [str(Path(__file__).resolve().with_name("synthetic.py")), "--", "small",
                     str(frames[0]),str(frames[-1]),str(base/"generated")]
        else:
            args += ["blender/render_film.py","--","--film",job["film"],"--only",
                     ",".join(map(str,frames)),"--res",size,"--outdir",str(output)]
        env={k:os.environ[k] for k in ("PATH","LANG","LC_ALL","TMPDIR") if k in os.environ}
        env.update(HOME=str(base),OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="4")
        start=time.monotonic()
        subprocess.run(args,cwd=base,env=env,check=True,timeout=3000)
        elapsed=time.monotonic()-start
        files={}
        for frame in frames:
            name=f"{frame:04d}.png"
            path=output/name
            if job==SAMPLE:
                (base/"generated"/("320-"+name)).replace(path)
            check(path.is_file() and not path.is_symlink(),"Missing frame")
            png(path,size)
            files[name]=sha(path)
        check(set(files)=={p.name for p in output.iterdir()},"Unexpected render files")
        report=dict(digest=digest,size=size,part=part,parts=parts,run=os.environ["GITHUB_RUN_ID"],
                    files=files,seconds=round(elapsed,3),revision=os.environ["GITHUB_SHA"])
        (output/"manifest.json").write_text(json.dumps(report,indent=2))

if __name__=="__main__":
    render(Path("inputs.zip"),os.environ["DIGEST"],os.environ["SIZE"],
           int(os.environ["PARTS"]),int(os.environ["PART"]),Path("output"))
