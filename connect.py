"""Install the reviewed client in a project with cloud rendering enabled."""
from pathlib import Path
import sys,json
farm=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
cloud=json.loads((root/'PROJECT_SETTINGS.json').read_text())['cloud_rendering']
if cloud!={'enabled':True,'mode':'on_request','repository':'AmanSiddiqi1/GitHub-Render-Farm'}:
    raise SystemExit('Review PROJECT_SETTINGS.json first')
sources={root/'render_farm.py':farm/'client/render_farm.py',root/'CLOUD_RENDERING.md':farm/'CLIENT_SETUP.md'}
for p,src in sources.items():
    if p.is_symlink():raise SystemExit(str(p))
    if p.exists() and p.read_bytes()!=src.read_bytes():
        template=farm.parent/'Project-Standards/optional/Cloud-Rendering.md'
        if p.name!='CLOUD_RENDERING.md' or not template.exists() or p.read_bytes()!=template.read_bytes():
            raise SystemExit('Review existing '+str(p))
for p,src in sources.items():
    p.write_bytes(src.read_bytes())
    print(p)
