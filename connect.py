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
def released(path):
    # Every version this farm has committed. A project copy that matches one was never edited.
    return {hashlib.sha256(subprocess.check_output(['git','show',c+':'+path],cwd=farm)).hexdigest()
            for c in git('log','--diff-filter=AM','--format=%H','--',path).split()}
previous={'render_farm.py':released('client/render_farm.py'),'CLOUD_RENDERING.md':released('CLIENT_SETUP.md')}
for p,data in sources.items():
    if p.resolve()!=p:
        raise SystemExit('Linked destination '+str(p))
    if p.exists() and p.read_bytes()!=data:
        template=farm.parent/'Project-Standards/optional/Cloud-Rendering.md'
        if hashlib.sha256(p.read_bytes()).hexdigest() in previous[p.name]:continue
        if p.name!='CLOUD_RENDERING.md' or not template.exists() or p.read_bytes()!=template.read_bytes():
            raise SystemExit('Review existing '+str(p))
for p,data in sources.items():
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data)
    print(p)
