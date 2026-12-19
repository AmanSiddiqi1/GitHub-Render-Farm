from pathlib import Path
import subprocess as sp,sys,tempfile,json,hashlib
worker=Path(__file__).resolve().parent/'worker.py'
with tempfile.TemporaryDirectory() as location:
    for command in ['smoke','render']:
        sp.run([sys.executable,str(worker),command],cwd=location,check=True)
    out=Path(location)/'results'
    m=json.loads((out/'manifest.json').read_text())
    assert m['approval']=='draft'
    assert set(m['outputs'])=={'Video/draft.mp4','Stills/first.png','Audio/mix.wav','Reports/probe.json'}
    for n,h in m['outputs'].items():assert hashlib.sha256((out/n).read_bytes()).hexdigest()==h
    print('Mixed output test passed')
