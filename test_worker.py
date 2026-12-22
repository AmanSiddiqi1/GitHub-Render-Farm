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

# Exercise the public client and worker together without uploads or project assets.
client=worker.parent/'client/render_farm.py'
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    def run(*args):
        sp.run(args,cwd=root,check=True)
    run('git','init','-q')
    run('git','-c','user.name=test','-c','user.email=test@example.invalid','-c','commit.gpgsign=false','commit','-qm','fixture','--allow-empty')
    (root/'PROJECT_SETTINGS.json').write_text(json.dumps({'project':'fixture','job_output':'untracked/Save/Media/Render Jobs'}))
    prepare=[sys.executable,str(client),'prepare','test','--pattern','--seconds','1']
    for rate in (None,12,24,30,60):
        fps=rate or 24
        opts=[] if rate is None else ['--fps',str(rate)]
        if fps==60:
            opts+=['--quality','high','--orientation','landscape']
        result=sp.check_output(prepare+opts,cwd=root,text=True)
        job=Path(result.splitlines()[-1]).parent
        for command in ['unpack','render']:
            args=[job.name,json.loads((job/'receipt.json').read_text())['sha256']] if command=='unpack' else []
            sp.run([sys.executable,str(worker),command,*args],cwd=job,check=True)
        streams=json.loads((job/'results/Reports/probe.json').read_text())['streams']
        video=next(s for s in streams if s['codec_type']=='video')
        assert video['avg_frame_rate']==f'{fps}/1' and int(video['nb_frames'])==fps
        assert (video['width'],video['height'])==((1920,1080) if fps==60 else (540,960))
        assert any(s['codec_type']=='audio' for s in streams)
        print('Passed',rate or 'default',fps,'fps')
    assert sp.run(prepare+['--fps','48'],cwd=root,capture_output=True).returncode==2
    path=job/'work/job.json'
    path.write_text(json.dumps(dict(json.loads(path.read_text()),fps=48)))
    bad=sp.run([sys.executable,str(worker),'render'],cwd=job,capture_output=True)
    assert bad.returncode and b'Invalid timing' in bad.stderr
