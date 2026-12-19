"""Data contract shared by the local uploader and the Linux runner."""
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path

# Exact approved executable content only. A manifest cannot authorize its own code.
SCRIPTS = {
    "blender/render_film.py": "e54f555d5255743526f25eaa689b5703ea40f0d597549a39514ccfeddbd17d44",
    "blender/render_still.py": "78faf6e105cb307a4253b7aadfb8848129f8a8940cd7648e7e46152f9efeb394",
    "blender/develop.py": "f57cb16a731a2083e25eaa6192280eeb5967e194cebff089f83ac662e2276f38",
    "tools/cool_health.py": "380348928cb869213c945b45c306ad1789f9f363dd1c87a6910ace23ee63a218",
}
LIMIT = 1500_000_000
SAMPLE = dict(film="synthetic", frames=list(range(12)), fps=12, blender="4.3.2", files={})
SIZES = ("320x180","480x270","640x360","1280x720","1920x1080")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def chunks(frames, n):
    check(1 <= n <= min(len(frames), 64), "Invalid partition count")
    return [frames[i*len(frames)//n:(i+1)*len(frames)//n] for i in range(n)]


def inspect_zip(path, dest=None):
    check(path.stat().st_size < LIMIT, "Oversized ZIP")
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        names = set(z.namelist())
        check(len(names)==len(entries) and 0<len(names)<=12000, "Duplicate or excessive entries")
        check(sum(p.file_size for p in entries)<LIMIT, "Oversized extracted package")
        check(all(stat.S_IFMT(p.external_attr >> 16) in (0,stat.S_IFREG) and
                  p.filename==p.orig_filename and not p.is_dir() for p in entries), "Non-file member")
        check(z.getinfo("job.json").file_size<4000000, "Oversized manifest")
        j = json.loads(z.read("job.json"))
        check(set(j)==set(SAMPLE) and j["blender"]=="4.3.2", "Unknown package")
        film, frames, files = j["film"], j["frames"], j["files"]
        check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,90}",film), "Invalid shot")
        check(isinstance(frames,list) and 0<len(frames)<=6000 and
              all(type(f) is int and 0<=f<=9999 for f in frames) and
              frames==sorted(set(frames)), "Invalid frame list")
        check(type(j["fps"]) in (int,float) and 0<j["fps"]<=120, "Invalid fps")
        check(isinstance(files,dict) and names==set(files)|{"job.json"} and "job.json" not in files, "Unexpected files")
        if j==SAMPLE:
            return j
        check(film!="synthetic" and all(files.get(k)==v for k,v in SCRIPTS.items()), "Unapproved script revision")
        base = f"out/film/{film}/"
        required = set(SCRIPTS) | {"parts/index.json","parts/colours.json",base+"cast.json"}
        required.update(base+f"{f:04d}.bin" for f in frames)
        check(required<=names, "Missing scene inputs")
        for name in ("parts/index.json",base+"cast.json"):
            check(z.getinfo(name).file_size<=128_000_000, "Oversized metadata")
        cast = json.loads(z.read(base+"cast.json"))
        check(frames[-1]<cast["frames"] and cast["fps"]==j["fps"], "Inconsistent bake")
        index = json.loads(z.read("parts/index.json"))
        for shape in index.values():
            check(re.fullmatch(r"[A-Za-z0-9_~.-]+\.bin",shape["file"]), "Unsafe shape path")
            required.add("parts/"+shape["file"])
        if cast["lights"].get("clouds"):
            check(re.fullmatch(r"[A-Za-z0-9_-]+",cast["light"]), "Unsafe sky name")
            required.add("out/sky/"+cast["light"]+".bin")
        check(set(files)==required, "Unexpected scene inputs")
        for f in frames:
            check(z.getinfo(base+f"{f:04d}.bin").file_size==96*len(cast["move"]), "Wrong motion size")
        for name in sorted(required):
            h = hashlib.sha256()
            target = None
            if dest is not None:
                path = dest/name
                check(path.resolve()==path, "Linked destination")
                path.parent.mkdir(parents=True,exist_ok=True)
                target = path.open("xb")
            try:
                with z.open(name) as stream:
                    for block in iter(lambda: stream.read(1048576), b""):
                        h.update(block)
                        if target:
                            target.write(block)
            finally:
                if target:
                    target.close()
            check(h.hexdigest()==files[name], "Incorrect hash for "+name)
        return j


def png(path, size):
    with path.open("rb") as stream:
        header = stream.read(24)
        stream.seek(-12, 2)
        end = stream.read()
    import struct
    check(header[:8]==b"\x89PNG\r\n\x1a\n" and header[12:16]==b"IHDR" and
          struct.unpack(">II",header[16:24])==tuple(map(int,size.split("x"))) and
          end==bytes.fromhex("0000000049454e44ae426082"), "Invalid PNG or resolution")
