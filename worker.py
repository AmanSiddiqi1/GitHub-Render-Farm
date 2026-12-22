"""Fixed media recipes for private, owner-supplied render jobs."""
import hashlib,json,os,re,subprocess as sp,sys,zipfile
from pathlib import Path as P
W=P('work')
R=P('results')
HERE=P(__file__).resolve().parent
def sha(p):
    d=hashlib.sha256()
    with open(p,'rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):d.update(chunk)
    return d.hexdigest()
def require(test,reason):
    if not test:raise ValueError(reason)
def save(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def validate(j):
    require(j['mode'] in ['pattern','canvas','image','video','waveform'],'Unknown recipe')
    require(0<j['seconds']<=600 and 0<=j['start']<=14400 and j['fps'] in [12,24,30,60],'Invalid timing')
    require(j['quality'] in ['draft','high'] and j['orientation'] in ['vertical','landscape'],'Invalid format')
    require(j['outputs'] and set(j['outputs'])<=set(['video','still','audio']),'Invalid outputs')
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,90}',j['story']),'Invalid story ID')
    require(all(sha(W/k)==v for k,v in j['files'].items()),'Incorrect input checksum')
def unpack(job,digest):
    require(re.fullmatch('render-[0-9a-f]{24}',job) and sha(P('inputs.zip'))==digest,'Incorrect input package')
    W.mkdir()
    with zipfile.ZipFile('inputs.zip') as z:
        infos=z.infolist()
        require(len(infos)<=6 and sum(i.file_size for i in infos)<1500*10**6,'Input package too large')
        for item in infos:
            require(re.fullmatch(r'job\.json|player\.html|patch\.js|sound\.(wav|mp3|m4a)|picture\.(jpg|png|jpeg)|clip\.(mp4|mov|webm)',item.filename),'Unknown input')
            with (W/item.filename).open('xb') as f:f.write(z.read(item))
    j=json.loads((W/'job.json').read_text())
    require(j['id']==job and set(j['files'])=={p.name for p in W.iterdir()}-{'job.json'},'Incorrect job manifest')
    validate(j)
def smoke():
    W.mkdir()
    save(W/'job.json',dict(id='smoke',story='test',project='test',mode='pattern',seconds=1,start=0,fps=12,quality='draft',orientation='vertical',outputs=['video','still','audio'],files={}))
def render():
    j=json.loads((W/'job.json').read_text());validate(j)
    R.mkdir()
    def dest(n):
        p=R/n;p.parent.mkdir(exist_ok=True,parents=True);return str(p)
    files=j['files']
    def selected(prefix):return next((str(W/k) for k in files if k.startswith(prefix)),None)
    sec=str(j['seconds']);start=str(j['start']);fps=str(j['fps'])
    mode=j['mode'];audio=selected('sound.')
    w,h=(540,960) if j['quality']=='draft' else (1080,1920)
    if j['orientation']=='landscape':w,h=h,w
    size=f'{w}x{h}'
    ff=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-n','-filter_threads','1']
    def inp(p):return ['-ss',start,'-protocol_whitelist','file,pipe','-i',p]
    vf=f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1'
    if mode=='pattern':
        args=['-f','lavfi','-i',f'testsrc2=size={size}:rate={fps}','-f','lavfi','-i','sine=frequency=440']
    elif mode=='video':args=inp(selected('clip.'))
    elif mode=='image':
        args=['-loop','1','-framerate',fps,'-i',selected('picture.')]
    elif mode=='canvas':
        args=['-f','image2pipe','-framerate',fps,'-vcodec','png','-i','pipe:0']
        vf='null'
    else:
        args=inp(audio)+['-filter_complex',f'[0:a]showwaves=s={size}:mode=cline:rate={fps}:colors=0x6edbc9,format=yuv420p[v]','-map','[v]','-map','0:a']
        vf=None
    if audio and mode!='waveform':args+=inp(audio)+['-map','0:v:0','-map','1:a:0','-shortest']
    if vf:args+=['-vf',vf]
    mp4=dest('Video/draft.mp4') if 'video' in j['outputs'] else str(W/'preview.mp4')
    command=ff+args+['-t',sec,'-r',fps,'-c:v','libx264','-preset','veryfast','-crf','18' if j['quality']=='high' else '26','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',mp4]
    if mode=='canvas':
        proc=sp.Popen(['node',str(HERE/'renderers/canvas.cjs')],stdout=sp.PIPE)
        try:sp.run(command,stdin=proc.stdout,check=True)
        finally:
            proc.stdout.close()
            rc=proc.wait()
        require(rc==0,'Player capture failed')
    else:sp.run(command,check=True)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',mp4]))
    require(float(info['format']['duration'])>0 and any(s['codec_type']=='video' for s in info['streams']),'Empty render')
    if audio:require(any(s['codec_type']=='audio' for s in info['streams']),'Missing narration')
    if 'still' in j['outputs']:sp.run(ff+['-i',mp4,'-frames:v','1',dest('Stills/first.png')],check=True)
    if 'audio' in j['outputs']:sp.run(ff+['-i',mp4,'-vn','-c:a','pcm_s16le',dest('Audio/mix.wav')],check=True)
    save(P(dest('Reports/probe.json')),info)
    outputs={str(p.relative_to(R)):sha(p) for p in R.rglob('*') if p.is_file()}
    save(R/'manifest.json',dict(job=j,outputs=outputs,approval='draft',renderer=os.getenv('GITHUB_SHA','local'),run=os.getenv('GITHUB_RUN_ID','local')))
if __name__=='__main__':
    {'smoke':smoke,'unpack':unpack,'render':render}[sys.argv[1]](*sys.argv[2:])
