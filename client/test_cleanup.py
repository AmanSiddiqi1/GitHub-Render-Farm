import importlib.util,json,sys,tempfile,zipfile,os
from pathlib import Path
from unittest.mock import patch

client=Path(__file__).resolve().with_name('render_farm.py')
farm='AmanSiddiqi1/GitHub-Render-Farm'
repo=farm
token='render-'+'a'*24
def test(case):
    spec=importlib.util.spec_from_file_location('client',client)
    f=importlib.util.module_from_spec(spec)
    Path('PROJECT_SETTINGS.json').write_text(json.dumps(dict(project='demo',origin='AmanSiddiqi1/demo',job_output='untracked/Save/Media/Render Jobs',cloud_rendering=dict(enabled=True,mode='on_request',repository=farm))))
    spec.loader.exec_module(f)
    f.call=lambda *args:'https://github.com/'+repo+'.git'
    d=f.tmp/token
    d.mkdir(parents=True)
    j=dict(id=token,story='Demo',project='demo',outputs=['video'],files={})
    f.save(d/'job.json',j)
    z=d/'inputs.zip'
    with zipfile.ZipFile(z,'w') as archive:archive.write(d/'job.json','job.json')
    url=f'https://github.com/{repo}/releases/tag/{token}'
    f.save(d/'receipt.json',dict(sha256=f.sha(z)) if case=='submit' else dict(upload=url,sha256=f.sha(z)))
    other=dict(name='other.zip')
    asset=dict(id=23,name='inputs.zip',state='uploaded',digest='sha256:'+f.sha(z),size=z.stat().st_size)
    if case=='digest':asset['digest']='wrong'
    assets=[other,asset]
    result=dict(id=42,name='results-'+token)
    artifacts=[other,result]
    deletions=[]
    def fake(*a):
        if a[0:2]==('api','user'):return 'AmanSiddiqi1'
        if a==('api','repos/'+repo):return json.dumps(dict(id=1503067565,archived=False,private=case=='private',full_name=repo,owner=dict(login='AmanSiddiqi1')))
        if a[:2] in [('release','create'),('workflow','run')]:
            assert a[a.index('-R')+1]==farm
            return url
        if a[:2]==('run','list'):return json.dumps([dict(displayTitle='Render '+token,databaseId=1,url=url,status='completed',conclusion='failure' if case=='failed' else 'success')])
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
        if a==('api',f'repos/{repo}/actions/runs/1/artifacts'):
            return json.dumps(dict(total_count=len(artifacts),artifacts=artifacts))
        if a==('api','--method','DELETE',f'repos/{repo}/actions/artifacts/42'):
            assert deletions==[23]
            artifacts.remove(result)
            deletions.append(42)
            return
        assert a==('api','--method','DELETE',f'repos/{repo}/releases/assets/23'),a
        assert (f.jobs/'Demo'/(token+'-1')/'Video/draft.mp4').is_file()
        deletions.append(23)
        assets.remove(asset)
    f.gh=fake
    args=['client','cleanup' if case=='missing' else 'fetch',token]
    if case=='submit':args=['client','submit',token,'--public']
    with patch.object(sys,'argv',args):
        try:f.main()
        except SystemExit:
            assert case not in ('ok','submit') and not deletions
            return
        assert case in ('ok','submit')
        sys.argv=['client','cleanup',token]
        f.main()
        assert deletions==[23,42] and assets==artifacts==[other]
        receipt=f.read(d/'receipt.json')
        assert receipt['input_removed'] and receipt['result_removed']

if __name__=='__main__':
    for case in ['private','failed','missing','wrong','corrupt','digest','ok','submit']:
        with tempfile.TemporaryDirectory() as t:
            start=Path.cwd()
            try:
                os.chdir(t)
                test(case)
            finally:os.chdir(start)
        print('PASS',case)
