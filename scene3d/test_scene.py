"""Offline package, frame verification and interrupted cleanup checks."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import client
from package import SAMPLE, chunks, inspect_zip, sha


class Checks(unittest.TestCase):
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
