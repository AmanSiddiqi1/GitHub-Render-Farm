"""Offline package, frame verification and interrupted cleanup checks."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import client
from package import BLENDER_SCRIPTS, SAMPLE, chunks, inspect_zip, sha


class Checks(unittest.TestCase):
    def test_project_scripts(self):
        def digest(data):
            return hashlib.sha256(data).hexdigest()

        with tempfile.TemporaryDirectory() as tmp, patch("package.COOLING_SHA256", digest(b"stub")):
            root=Path(tmp).resolve()
            path=root/"test.zip"
            files={"tools/cool_health.py":b"stub","parts/index.json":b"{}","parts/colours.json":b"{}",
                   "out/film/demo/0000.bin":b"",
                   "out/film/demo/cast.json":b'{"frames":1,"fps":30,"move":[],"lights":{}}'}
            (root/"blender").mkdir()
            for name in BLENDER_SCRIPTS:
                files[name]=b"# project revision"
                (root/name).write_bytes(files[name])

            def pack():
                job=dict(SAMPLE,film="demo",frames=[0],fps=30,files={k:digest(v) for k,v in files.items()})
                with zipfile.ZipFile(path,"w") as z:
                    z.writestr("job.json",json.dumps(job))
                    for name,data in files.items():
                        z.writestr(name,data)

            pack()
            original=sha(path)
            with self.assertRaisesRegex(ValueError,"trusted digest"):
                inspect_zip(path)
            with patch.multiple(client,ROOT=root,STATE=root/"state",OUT=root/"out"), patch("client.gh") as gh:
                with patch("sys.argv",["client","prepare","--zip",str(path)]):
                    client.main()
                token=next(client.STATE.iterdir()).name
                script=root/BLENDER_SCRIPTS[0]
                script.write_bytes(b"# edited")
                with patch("sys.argv",["client","submit",token,"--public"]), self.assertRaisesRegex(ValueError,"Repack"):
                    client.main()
                gh.assert_not_called()
            inspect_zip(path,root/"runner",authorized_digest=original)
            self.assertEqual((root/"runner"/BLENDER_SCRIPTS[0]).read_bytes(),b"# project revision")
            files[BLENDER_SCRIPTS[0]]=script.read_bytes()
            pack()
            inspect_zip(path,project=root)
            with self.assertRaisesRegex(ValueError,"digest mismatch"):
                inspect_zip(path,root/"reject",authorized_digest=original)
            self.assertFalse((root/"reject").exists())
            script.rename(root/"other")
            script.symlink_to(root/"other")
            with self.assertRaisesRegex(ValueError,"linked"):
                inspect_zip(path,project=root)
            files["blender/extra.py"]=b"# extra"
            pack()
            with self.assertRaisesRegex(ValueError,"Unexpected scene"):
                inspect_zip(path,authorized_digest=sha(path))
            del files["blender/extra.py"]
            files["tools/cool_health.py"]=b"changed"
            pack()
            with self.assertRaisesRegex(ValueError,"cooling stub"):
                inspect_zip(path,authorized_digest=sha(path))

    def test_chunks(self):
        self.assertEqual(chunks([1,4,8,22,35],2),[[1,4],[8,22,35]])
        with self.assertRaises(ValueError):
            chunks([1],2)

    def test_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"example.zip"
            with zipfile.ZipFile(path,"w") as z:
                z.writestr("job.json",json.dumps(SAMPLE))
            self.assertEqual(inspect_zip(path),SAMPLE)
            with zipfile.ZipFile(path,"a") as z:
                z.writestr("../unexpected.py","")
            with self.assertRaises(ValueError):
                inspect_zip(path)
            with zipfile.ZipFile(path,"w") as z:
                z.writestr("job.json",json.dumps(dict(SAMPLE,film="other")))
            with self.assertRaises(ValueError):
                inspect_zip(path)

    def test_interrupted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            token="scene-"+"b"*24
            folder=root/token
            folder.mkdir()
            receipt=dict(job=token,run=21,digest="b"*64,parts=2,size="320x180")
            task=dict(head_sha="deadbeef",conclusion="failure")
            part=folder/("frames-"+token+"-0")
            part.mkdir()
            with patch.object(client,"OUT",root/"out"), patch.object(client,"artifacts",return_value={}), \
                 patch.object(client,"gh") as github, patch.object(client,"release_id") as release:
                with self.assertRaises(FileNotFoundError):
                    client.retrieve(folder,SAMPLE,receipt,task)
                with patch.object(client,"verify",return_value={}):
                    with self.assertRaises(SystemExit):
                        client.retrieve(folder,SAMPLE,receipt,task)
                github.assert_not_called()
                release.assert_not_called()

if __name__=="__main__":
    unittest.main()
