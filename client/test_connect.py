"""Check updates from old clients and finding the farm. Uses temporary folders only."""
import json,os,shutil,subprocess as sp,sys,tempfile
from pathlib import Path
source=Path(__file__).resolve().parent.parent
settings=dict(project='demo',origin='AmanSiddiqi1/demo',job_output='untracked/Save/Media/Render Jobs',
              cloud_rendering=dict(enabled=True,mode='on_request',repository='AmanSiddiqi1/GitHub-Render-Farm'))
def git(cwd,*a):
    sp.run(['git','-c','user.name=test','-c','user.email=test@example.invalid','-c','commit.gpgsign=false',*a],cwd=cwd,check=True,capture_output=True)
def project(p):
    p.mkdir(parents=True)
    (p/'PROJECT_SETTINGS.json').write_text(json.dumps(settings))
    return p
def connect(farm,p):return sp.run([sys.executable,str(farm/'connect.py'),str(p)],capture_output=True,text=True)
with tempfile.TemporaryDirectory() as t:
    t=Path(t).resolve()
    farm=t/'GitHub-Render-Farm'
    (farm/'client').mkdir(parents=True)
    shutil.copy(source/'connect.py',farm)
    git(farm,'init','-q')
    git(farm,'remote','add','origin','https://github.com/AmanSiddiqi1/GitHub-Render-Farm.git')
    for n in range(4):
        (farm/'client/render_farm.py').write_text(f'client {n}\n')
        (farm/'CLIENT_SETUP.md').write_text(f'guide {n}\n')
        git(farm,'add','-A');git(farm,'commit','-qm',str(n))
    for n in range(4):
        p=project(t/f'old{n}')
        (p/'render_farm.py').write_text(f'client {n}\n');(p/'CLOUD_RENDERING.md').write_text(f'guide {n}\n')
        r=connect(farm,p)
        assert r.returncode==0,r.stderr
        assert (p/'render_farm.py').read_text()=='client 3\n' and (p/'CLOUD_RENDERING.md').read_text()=='guide 3\n'
    print('PASS every released version updates')
    for name in ['render_farm.py','CLOUD_RENDERING.md']:
        p=project(t/('edited-'+name))
        (p/'render_farm.py').write_text('client 0\n');(p/'CLOUD_RENDERING.md').write_text('guide 0\n')
        (p/name).write_text('edited by hand\n')
        before={f.name:f.read_bytes() for f in p.iterdir()}
        r=connect(farm,p)
        assert r.returncode and 'Review existing' in r.stderr
        assert before=={f.name:f.read_bytes() for f in p.iterdir()}
    print('PASS edited files are kept')
    (farm/'worker.py').touch()
    show='import runpy,sys;print(runpy.run_path(sys.argv[1],run_name="client")["farm"])'
    def found(p):return Path(sp.check_output([sys.executable,'-c',show,str(source/'client/render_farm.py')],cwd=p,text=True).strip())
    assert found(project(t/'beside'))==farm
    assert found(project(t/'group/project'))==farm
    deep=project(t/'a/b/project')
    assert found(deep)==deep.parent/'GitHub-Render-Farm'
    near=t/'group/GitHub-Render-Farm'
    near.mkdir();(near/'worker.py').touch()
    assert found(t/'group/project')==near
    print('PASS farm found beside or one folder higher')
