import importlib.util,json,sys,tempfile,zipfile,os
from pathlib import Path
from unittest.mock import patch

client=Path(__file__).resolve().with_name('render_farm.py')
repo='AmanSiddiqi1/GitHub-Render-Farm'
token='render-'+'a'*24
def test(case):
    spec=importlib.util.spec_from_file_location('client',client)
    f=importlib.util.module_from_spec(spec)
    Path('PROJECT_SETTINGS.json').write_text(json.dumps(dict(project='demo',job_output='untracked/Save/Media/Render Jobs',cloud_rendering=dict(enabled=True,mode='on_request',repository=repo))))
    spec.loader.exec_module(f)
    d=f.tmp/token
    d.mkdir(parents=True)
    j=dict(id=token,story='Demo',project='demo',outputs=['video'])
    f.save(d/'job.json',j)
    z=d/'inputs.zip'
    with zipfile.ZipFile(z,'w') as archive:archive.write(d/'job.json','job.json')
    url=f'https://github.com/{repo}/releases/tag/{token}'
    f.save(d/'receipt.json',dict(upload=url,sha256=f.sha(z)))
    other=dict(name='other.zip')
    asset=dict(id=23,name='inputs.zip',state='uploaded',digest='sha256:'+f.sha(z),size=z.stat().st_size)
    if case=='digest':asset['digest']='wrong'
    assets=[other,asset]
    deletions=[]
    def fake(*a):
        if a[0:2]==('api','user'):return 'AmanSiddiqi1'
        if a==('api','repos/'+repo):return json.dumps(dict(private=True,full_name=repo,owner=dict(login='AmanSiddiqi1')))
        if a[:2]==('run','list'):return json.dumps([dict(displayTitle='Render '+token,databaseId=1,conclusion='failure' if case=='failed' else 'success')])
        if a[:2]==('run','download'):
            out=Path(a[-1])
            files={}
            for n in ['Video/draft.mp4','Reports/probe.json']:
                p=out/n
                p.parent.mkdir(parents=True)
                p.write_bytes(b'example')
                files[n]=f.sha(p)
            f.save(out/'manifest.json',dict(job={} if case=='wrong' else j,run='1',approval='draft',outputs=files))
            if case=='corrupt':p.write_bytes(b'changed')
            return ''
        if a==('api',f'repos/{repo}/releases/tags/{token}'):
            return json.dumps(dict(id=4,name=token,tag_name=token,html_url=url,author=dict(login='AmanSiddiqi1'),prerelease=True,draft=False,assets=assets))
        assert a==('api','--method','DELETE',f'repos/{repo}/releases/assets/23'),a
        assert (f.jobs/'Demo'/(token+'-1')/'Video/draft.mp4').is_file()
        deletions.append(23)
        assets.remove(asset)
    f.gh=fake
    with patch.object(sys,'argv',['client','cleanup' if case=='missing' else 'fetch',token]):
        try:f.main()
        except SystemExit:
            assert case!='ok' and not deletions
            return
        assert case=='ok'
        f.main()
        assert deletions==[23] and assets==[other] and f.read(d/'receipt.json')['input_removed']

if __name__=='__main__':
    for case in ['failed','missing','wrong','corrupt','digest','ok']:
        with tempfile.TemporaryDirectory() as t:
            start=Path.cwd()
            try:
                os.chdir(t)
                test(case)
            finally:os.chdir(start)
        print('PASS',case)
