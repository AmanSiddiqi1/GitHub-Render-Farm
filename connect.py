"""Install the reviewed client for direct public Farm jobs."""
from pathlib import Path
import sys,json,subprocess,hashlib,re
farm=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve(strict=True)
settings=json.loads((root/'PROJECT_SETTINGS.json').read_text())
if settings['cloud_rendering']!={'enabled':True,'mode':'on_request','repository':'AmanSiddiqi1/GitHub-Render-Farm'}:
    raise SystemExit('Review PROJECT_SETTINGS.json first')
if not re.fullmatch(r'AmanSiddiqi1/[\w.-]+',settings.get('origin','')) or settings['origin'].lower()=='amansiddiqi1/github-render-farm':
    raise SystemExit('Set origin to the private project slug in PROJECT_SETTINGS.json first')
def git(*args):
    return subprocess.check_output(['git',*args],cwd=farm,text=True).strip()
if git('status','--porcelain','--untracked-files=no'):
    raise SystemExit('Use a clean reviewed Farm checkout')
if git('remote','get-url','origin') not in ['https://github.com/AmanSiddiqi1/GitHub-Render-Farm.git','git@github.com:AmanSiddiqi1/GitHub-Render-Farm.git']:
    raise SystemExit('Wrong farm checkout')
sources={root/'render_farm.py':(farm/'client/render_farm.py').read_bytes(),
         root/'CLOUD_RENDERING.md':(farm/'CLIENT_SETUP.md').read_bytes()}
previous={'render_farm.py': '070ff5d2c08cc73dba0795b138abfae7fa4d7ec25824c99d717d151a61fa8191', 'CLOUD_RENDERING.md': '9168d120a7992df8cde4434cc81547ec1650c28668a7eda7b9b87cc97389dace'}
for p,data in sources.items():
    if p.resolve()!=p:
        raise SystemExit('Linked destination '+str(p))
    if p.exists() and p.read_bytes()!=data:
        template=farm.parent/'Project-Standards/optional/Cloud-Rendering.md'
        if hashlib.sha256(p.read_bytes()).hexdigest()==previous.get(p.name):continue
        if p.name!='CLOUD_RENDERING.md' or not template.exists() or p.read_bytes()!=template.read_bytes():
            raise SystemExit('Review existing '+str(p))
for p,data in sources.items():
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data)
    print(p)
