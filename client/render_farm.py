"""Prepare selected media locally. Only submit performs an upload."""
import time,argparse,datetime,hashlib,json,os,re,secrets,shutil,subprocess as sp,sys,tempfile,zipfile
from pathlib import Path as P
root=P.cwd().resolve()
farm_repo='AmanSiddiqi1/GitHub-Render-Farm'
config=json.loads((root/'PROJECT_SETTINGS.json').read_text())
repo=farm_repo
# Beside the project, or one folder higher for projects kept in a group folder
farm=next((p/'GitHub-Render-Farm' for p in (root.parent,root.parent.parent) if (p/'GitHub-Render-Farm/worker.py').is_file()),root.parent/'GitHub-Render-Farm')
tmp=root/"untracked/Don't Backup/Processing/Farm"
jobs=root/'untracked/Save/Media/Render Jobs'
def need(test,msg):
    if not test:raise SystemExit(msg)
def call(*a):return sp.check_output(a,text=True).strip()
def gh(*a):return call('gh',*a)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1048576),b''):h.update(c)
    return h.hexdigest()
def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def check_farm():
    c=config['cloud_rendering']
    need(c['enabled'] and c['repository']==repo and c['mode']=='on_request','Cloud disabled or wrong farm')
    r=json.loads(gh('api','repos/'+repo))
    need(r['id']==1503067565 and r['full_name']==repo and not r['private']
         and not r['archived'] and gh('api','user','--jq','.login')==r['owner']['login']==repo.split('/')[0],
         'Expected the public Farm and its owner account')

def find_run(token):
    runs=json.loads(gh('run','list','-R',repo,'--workflow','render.yml','--event','workflow_dispatch','--limit','100','--json','databaseId,displayTitle,status,conclusion,url'))
    found=[x for x in runs if x['displayTitle']=='Render '+token]
    need(len(found)<=1,'Ambiguous render run')
    return found[0] if found else None

def wait_for_run(token):
    for _ in range(24):
        task=find_run(token)
        if task:
            break
        time.sleep(5)
    else:
        raise SystemExit('Dispatch pending. Check status and fetch later. Do not resubmit.')
    print(task['url'],flush=True)
    run=str(task['databaseId'])
    while task['status']!='completed':
        time.sleep(10)
        task=json.loads(gh('run','view',run,'-R',repo,'--json','databaseId,displayTitle,status,conclusion,url'))
        need(str(task['databaseId'])==run and task['displayTitle']=='Render '+token,'Unexpected run')
    return task

def prepare(a):
    need(re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,90}',a.story),'Invalid story ID')
    need(0<a.seconds<=600 and 0<=a.start<=14400,'Invalid duration or start')
    media={}
    def add(path,name,allowed,expected=None):
        p=(root/path).resolve()
        need(p.is_file() and p.is_relative_to(root) and '.git' not in p.parts,'Select a file within this project')
        ext=p.suffix.lower()
        need(ext in allowed.split(),'Unsupported format')
        if expected:need(sha(p)==expected,'Wrong recording for this project')
        media[name+ext]=p
    if a.shorts:
        need(not any([a.image,a.video,a.audio,a.juha,a.pattern]),'Select one recipe')
        item=next(x for x in read(root/'tools/learners/players.json') if x['project']==a.story)
        audio=next(x for x in read(root/'Audio Files/Corrected/manifest.json') if x['id']==item['id'])
        need(not item['pending'] and not audio['pending'],'Unresolved input')
        add(item['file'],'player','.html')
        add(audio['file'],'sound','.mp3',audio['sha256'])
        if a.story=='KD-005':add('tools/learners/jackal.js','patch','.js')
        mode='canvas'
    elif a.pattern:
        need(not any([a.video,a.image,a.audio,a.juha]),'Pattern takes no files')
        mode='pattern'
    else:
        need(not (a.video and a.image) and not (a.audio and a.juha),'Choose one visual and one audio source')
        if a.image:add(a.image,'picture','.png .jpg .jpeg')
        if a.video:add(a.video,'clip','.mp4 .mov .webm')
        if a.audio:add(a.audio,'sound','.mp3 .wav .m4a')
        if a.juha:
            item=read(root/'episodes/_batch/audio-production-v1/sync-v1/index.json')[a.story]
            add(item['audio'],'sound','.mp3 .wav .m4a',item['audio_sha256'])
        need(media,'Choose a recipe or input')
        mode='image' if a.image else 'video' if a.video else 'waveform'
        need(not (mode=='image' and 'audio' in a.outputs and len(media)==1),'No audio selected')
    need(sum(p.stat().st_size for p in media.values())<1499*10**6,'Job exceeds input size limit')
    token='render-'+secrets.token_hex(12)
    d=tmp/token;d.mkdir(parents=True)
    j=dict(id=token,story=a.story,project=config['project'],mode=mode,seconds=a.seconds,start=a.start,
           quality=a.quality,orientation=a.orientation,fps=a.fps,outputs=a.outputs,
           revision=call('git','rev-parse','HEAD'),dirty=bool(call('git','status','--porcelain')),
           created=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={n:sha(p) for n,p in media.items()})
    save(d/'job.json',j)
    with zipfile.ZipFile(d/'inputs.zip','x') as z:
        z.write(d/'job.json','job.json')
        for n,p in media.items():
            print(n,'<--',p.relative_to(root))
            z.write(p,n)
    save(d/'receipt.json',dict(sha256=sha(d/'inputs.zip')))
    print('Prepared locally',token)
    print(d/'job.json')
def job(token):
    need(re.fullmatch('render-[a-f0-9]{24}',token),'Invalid job')
    d=tmp/token
    need(d.resolve()==d,'Unsafe path')
    j=read(d/'job.json')
    need(j['id']==token and j['project']==config['project'] and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,90}',j['story']),'Wrong job')
    return d,j,read(d/'receipt.json')
def verify_result(out,j,run):
    m=read(out/'manifest.json')
    need(m['job']==j and m['run']==run and m['approval']=='draft','Unexpected job result')
    actual={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p!=out/'manifest.json'}
    need(actual==m['outputs'] and all(not p.is_symlink() for p in out.rglob('*')),'Output checksum failure')
    wanted={'video':'Video/draft.mp4','still':'Stills/first.png','audio':'Audio/mix.wav'}
    need(set(actual)=={'Reports/probe.json'}|{wanted[k] for k in j['outputs']},'Unexpected files')
    need(all((out/n).stat().st_size>0 for n in actual),'Empty output')

def install(out,j,run):
    verify_result(out,j,run)
    dest=jobs/j['story']/(j['id']+'-'+run)
    need(dest.resolve()==dest and not os.path.lexists(dest),'Output exists or linked')
    dest.parent.mkdir(exist_ok=True,parents=True)
    out.rename(dest)
    print('Verified draft',dest)
def cleanup(d,j,r,run):
    # Recheck the final location even on retries. No workflow write token needed.
    token=j['id']
    dest=jobs/j['story']/(token+'-'+run)
    need(dest.is_dir() and dest.resolve()==dest,'Missing or linked draft')
    verify_result(dest,j,run)
    need(r.get('upload')==f'https://github.com/{repo}/releases/tag/{token}','Unrecognized upload receipt')
    need(sha(d/'inputs.zip')==r['sha256'],'Changed local upload package')
    with zipfile.ZipFile(d/'inputs.zip') as z:
        need(json.loads(z.read('job.json'))==j,'Input metadata mismatch')
    prior=r.get('verified_run')
    need(prior in (None,run),'Different verified run')
    r['verified_run']=run
    save(d/'receipt.json',r)
    def release():
        data=json.loads(gh('api',f'repos/{repo}/releases/tags/{token}'))
        need(data['tag_name']==token and data['name']==token and data['prerelease']
             and not data['draft'] and data['html_url']==r['upload']
             and data['author']['login']==repo.split('/')[0],'Unexpected release')
        return data
    data=release()
    matches=[x for x in data['assets'] if x['name']=='inputs.zip']
    if matches:
        need(len(matches)==1,'Ambiguous input assets')
        asset=matches[0]
        need(asset['state']=='uploaded' and asset['digest']=='sha256:'+r['sha256']
             and asset['size']==(d/'inputs.zip').stat().st_size,'Remote package mismatch')
        asset_id=asset['id']
        need(type(asset_id) is int and asset_id>0,'Invalid asset ID')
        gh('api','--method','DELETE',f'repos/{repo}/releases/assets/{asset_id}')
        after=release()
        need(after['id']==data['id'] and not any(x['name']=='inputs.zip' for x in after['assets']),'Deletion unconfirmed')
    r['input_removed']=True
    save(d/'receipt.json',r)

    # The input release and the Actions download have independent lifetimes.
    endpoint=f'repos/{repo}/actions/runs/{run}/artifacts'
    def results():
        page=json.loads(gh('api',endpoint))
        need(len(page['artifacts'])==page['total_count'],'Incomplete artifact list')
        return [a for a in page['artifacts'] if a['name']=='results-'+token]
    items=results()
    if items:
        need(len(items)==1,'Ambiguous result artifacts')
        result_id=items[0]['id']
        need(type(result_id) is int and result_id>0,'Invalid result artifact')
        gh('api','--method','DELETE',f'repos/{repo}/actions/artifacts/{result_id}')
        need(not results(),'Result removal unconfirmed')
    r['result_removed']=True
    save(d/'receipt.json',r)
    print('Confirmed public upload and result absent for',token)

def main():
    need(tmp.resolve()==tmp and jobs.resolve()==jobs and config['job_output']==str(jobs.relative_to(root)),'Unexpected job paths')
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('prepare')
    a.add_argument('story')
    for k in ['shorts','juha','pattern']:a.add_argument('--'+k,action='store_true')
    for k in ['video','image','audio']:a.add_argument('--'+k)
    a.add_argument('--seconds',type=float,default=5)
    a.add_argument('--start',type=float,default=0)
    a.add_argument('--fps',type=int,choices=[12,24,30,60],default=24)
    a.add_argument('--quality',choices=['draft','high'],default='draft')
    a.add_argument('--orientation',choices=['vertical','landscape'],default='vertical')
    a.add_argument('--outputs',choices=['video','still','audio'],nargs='+',default=['video','still'])
    for k in ['local','status','fetch','cleanup']:sub.add_parser(k).add_argument('job')
    send=sub.add_parser('submit',help='Upload publicly, wait, download, verify and clean up')
    send.add_argument('job')
    send.add_argument('--public',required=True,action='store_true',help='Acknowledge public inputs, outputs and logs')
    a=p.parse_args()
    if a.cmd=='prepare':return prepare(a)
    d,j,r=job(a.job)
    if a.cmd in ('submit','local'):
        need(sha(d/'inputs.zip')==r['sha256'],'Package changed')
        with zipfile.ZipFile(d/'inputs.zip') as z:
            need(json.loads(z.read('job.json'))==j and set(z.namelist())==set(j['files'])|{'job.json'},'Package mismatch')
    if a.cmd=='local':
        worker=farm/'worker.py'
        need(worker.is_file(),'Keep the farm checkout beside the project or one folder higher for local rendering')
        with tempfile.TemporaryDirectory(dir=d) as t:
            loc=P(t);os.link(d/'inputs.zip',loc/'inputs.zip')
            env=os.environ.copy()
            guard=root/'tools/browser/safe-chromium.cjs'
            if guard.exists() and j['mode']=='canvas':
                env['NODE_OPTIONS']=(env.get('NODE_OPTIONS','')+' --require "'+str(guard)+'"').strip()
            for args in [('unpack',a.job,r['sha256']),('render',)]:sp.run([sys.executable,str(worker),*args],cwd=loc,env=env,check=True)
            install(loc/'results',j,'local')
        return
    check_farm()
    if a.cmd=='submit':
        need('upload' not in r,'Already submitted or interrupted. Inspect the public release and run before retrying.')
        print('PUBLIC job. Inputs and results can be copied. Keep this process running until cleanup is confirmed.',flush=True)
        print('If interrupted, check the public release and retry fetch for',a.job,flush=True)
        r['upload']='started';save(d/'receipt.json',r)
        r['upload']=gh('release','create',a.job,str(d/'inputs.zip'),'-R',repo,'--target','main','--prerelease','--title',a.job,'--notes','Temporary public renderer inputs. The client removes inputs.zip after a verified fetch.')
        save(d/'receipt.json',r)
        print(gh('workflow','run','render.yml','-R',repo,'--ref','main','-f','job='+a.job,'-f','digest='+r['sha256']))
        task=wait_for_run(a.job)
    else:
        task=find_run(a.job)
        need(task,'No matching dispatch in the latest 100 Farm runs')
    print(task)
    if a.cmd in ('submit','fetch','cleanup'):
        need(task['conclusion']=='success','Job has not succeeded. Check the public upload and remove it if abandoned.')
        run=str(task['databaseId'])
        dest=jobs/j['story']/(a.job+'-'+run)
        if a.cmd in ('submit','fetch') and not os.path.lexists(dest):
            with tempfile.TemporaryDirectory(dir=d) as t:
                out=P(t)/'result'
                gh('run','download',run,'-R',repo,'-n','results-'+a.job,'-D',str(out))
                install(out,j,run)
        try:
            cleanup(d,j,r,run)
        except (Exception,SystemExit) as error:
            raise SystemExit(f'Cleanup unconfirmed. Keep the local receipt and result. Retry python3 render_farm.py cleanup {a.job} after review. {error}')
if __name__=='__main__':main()
