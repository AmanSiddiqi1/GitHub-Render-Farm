// Only trusted, self-contained project players. No network or file navigation.
const {chromium}=require('playwright-core');
const fs=require('node:fs');
const {once}=require('node:events');
(async()=>{
 const browser=await chromium.launch({args:['--disable-gpu','--force-color-profile=srgb','--font-render-hinting=none']});
 try {
  const page=await browser.newPage({serviceWorkers:'block'});
  let error;
  page.on('pageerror',e=>{error=e});
  await page.route('**/*',route=>route.abort());
  await page.setContent(fs.readFileSync('work/player.html','utf8'));
  await page.waitForFunction(()=>window.__ready && typeof window.seek==='function',null,{timeout:60000});
  if(fs.existsSync('work/patch.js'))await page.addScriptTag({content:fs.readFileSync('work/patch.js','utf8')});
  const {start,seconds,fps}=JSON.parse(fs.readFileSync('work/job.json','utf8'));
  const length=await page.evaluate(()=>window.original===false && window.DURATION);
  if(!length || start>=length)throw Error('Invalid learner player or time');
  for(let k=0;k<Math.ceil(Math.min(seconds,length-start)*fps);k++){
   const data=await page.evaluate(t=>{
     window.seek(t);
     return document.getElementById('c').toDataURL('image/png').split(',')[1];
   },start+k/fps);
   if(error)throw error;
   if(!process.stdout.write(Buffer.from(data,'base64')))await once(process.stdout,'drain');
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
