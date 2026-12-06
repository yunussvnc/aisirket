// Browser acceptance for the 16 cinematic previews. Run with scripts/serve_client_sites.py on 127.0.0.1:8766.
import {spawn} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const salons=JSON.parse(fs.readFileSync('client-sites/clients.json','utf8')).clients.map(c=>({slug:c.slug,path:c.slug+'/',first:c.services[0]}));
const sectors=JSON.parse(fs.readFileSync('client-sites/sectors.json','utf8')).sectors.map(c=>({slug:c.slug,path:'sektor-'+c.slug+'/',first:c.options.includes(c.offers[0][0])?c.offers[0][0]:c.options[0]}));
const sites=[...salons,...sectors];
const cine=JSON.parse(fs.readFileSync('client-sites/cine.json','utf8')).sites;
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'butikai-cine-check-'));
const shots='client-sites/review/shots';fs.mkdirSync(shots,{recursive:true});
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
let stderr='';chrome.stderr.on('data',b=>stderr+=b.toString());
let ws,id=0;const pending=new Map();const errors=[];const requests=[];let checks=0;
function assert(condition,message){if(!condition)throw new Error(message);checks++;}
function send(method,params={}){return new Promise((resolve,reject)=>{const n=++id;const timer=setTimeout(()=>{pending.delete(n);reject(new Error('CDP timeout '+method));},25000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}));});}
async function value(expression){const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function screenshot(name){const r=await send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(shots,name+'.png'),Buffer.from(r.data,'base64'));}
async function viewport(w,h,reduced=false){await send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<700});await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:reduced?'reduce':'no-preference'}]});}
async function go(p){const old=await value('performance.timeOrigin');await send('Page.navigate',{url:'http://127.0.0.1:8766/'+p});for(let n=0;n<200;n++){if(await value(`performance.timeOrigin!==${old}&&location.pathname===${JSON.stringify('/'+p)}&&document.readyState==='complete'`)){await value(`Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,2500))]).then(()=>true)`);return;}await pause(100);}throw new Error('Page not ready '+p);}
// Canvas is painted when the first scene has loaded and its centre pixel is not empty.
const painted=`new Promise(done=>{const t0=Date.now();(function poll(){const c=document.getElementById('stage');let ok=false;try{const d=c.getContext('2d').getImageData(c.width>>1,c.height>>1,1,1).data;ok=d[3]>0;}catch(e){}if(ok||Date.now()-t0>8000)done(ok);else setTimeout(poll,150);})();})`;
const scrollTo=sel=>value(`(()=>{const el=document.querySelector(${JSON.stringify(sel)});scrollTo({top:scrollY+el.getBoundingClientRect().top,behavior:'instant'});return true;})()`);
try{
  let port;
  for(let n=0;n<120;n++){const f=path.join(profile,'DevToolsActivePort');if(fs.existsSync(f)){port=fs.readFileSync(f,'utf8').split('\n')[0];break;}if(chrome.exitCode!==null)throw new Error('Chrome exited '+stderr.slice(-1000));await pause(100);}
  if(!port)throw new Error('Chrome CDP unavailable');
  const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});});
  ws.addEventListener('message',event=>{const m=JSON.parse(event.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);clearTimeout(p.timer);m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);}
    if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);
    if(m.method==='Network.requestWillBeSent')requests.push(m.params.request.url);
    if(m.method==='Network.loadingFailed'&&!m.params.canceled)errors.push('load failed '+m.params.errorText);});
  await send('Page.enable');await send('Runtime.enable');await send('Network.enable');
  const report={pages:[],responsive:[],scenes:[],forms:[],reduced:[],keyboard:[],errors,checks:0};
  await viewport(1440,900);await go('');
  assert(await value(`document.querySelectorAll('.collection-card').length`)===16,'Gallery shows 16 designs');
  for(const term of ['Diş','Kafe','Sibel','Lune']){
    await value(`document.querySelector('#search-clients').value=${JSON.stringify(term)};document.querySelector('#search-clients').dispatchEvent(new Event('input'))`);
    assert(await value(`document.querySelectorAll('.collection-card:not([hidden])').length`)>0,'Gallery search '+term);
  }
  for(const s of sites){
    for(const [width,height] of [[1440,900],[1024,768],[768,1024],[390,844],[320,720]]){
      await viewport(width,height);await go(s.path);
      const ok=await value(painted);
      const state=await value(`({h1:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1,transition:document.body.dataset.transition})`);
      assert(ok,s.slug+' canvas painted '+width);assert(state.h1===1,s.slug+' one h1 '+width);assert(!state.overflow,s.slug+' overflow '+width);
      assert(state.transition===cine[s.slug].transition,s.slug+' transition '+state.transition);
      await pause(1600);
      const action=await value(`(()=>{const e=document.querySelector(innerWidth<=860?'.dock .btn':'.top .btn'),r=e.getBoundingClientRect();return {top:r.top,bottom:r.bottom,height:r.height,left:r.left,right:r.right}})()`);
      assert(action.top>=0&&action.bottom<=height&&action.height>=44&&action.left>=0&&action.right<=width,s.slug+' visible main action '+width);
      const hero=await value(`(()=>{const r=document.querySelector('h1').getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right}})()`);
      assert(hero.top>=40&&hero.bottom<=height&&hero.left>=0&&hero.right<=width+1,s.slug+' headline fits first screen '+width+' '+JSON.stringify(hero));
      if(width===1440||width===390)await screenshot('cine-'+s.slug+'-'+width);
      report.responsive.push({slug:s.slug,width,height,...state});
    }
    await viewport(1440,900);await go(s.path);await value(painted);
    const seen=[];
    for(const id of ['#hizmetler','#atmosfer','#surec','#talep']){await scrollTo(id);await pause(700);seen.push(await value(`Number(document.getElementById('stage').dataset.scene)`));}
    assert(JSON.stringify(seen)==='[1,2,3,4]',s.slug+' scenes follow chapters '+JSON.stringify(seen));
    assert(await value(`document.querySelector('.index button[aria-current="true"]').dataset.go`)==='4',s.slug+' chapter index follows');
    // Mid-transition frame: next chapter half way in, blur active.
    await value(`(()=>{const el=document.querySelector('#atmosfer');scrollTo({top:scrollY+el.getBoundingClientRect().top-innerHeight*0.85,behavior:'instant'});})()`);await pause(500);
    const mid=await value(`({filter:document.getElementById('stage').style.filter})`);
    assert(/blur/.test(mid.filter),s.slug+' focus pull during transition');
    await screenshot('cine-'+s.slug+'-transition');
    await scrollTo('#surec');await pause(900);
    assert(await value(`Number(getComputedStyle(document.querySelector('.steps')).getPropertyValue('--p'))>0`),s.slug+' steps line fills');
    report.scenes.push({slug:s.slug,seen,mid});
    await scrollTo('#hizmetler');await pause(300);
    await value(`document.querySelector('[data-subject]').click()`);
    assert(await value(`document.querySelector('[name=subject]').value`)===s.first,s.slug+' pick selects form subject');
    if(s.slug==='restoran'){
      await value(`document.querySelector('[data-filter="1"]').click()`);assert(await value(`document.querySelectorAll('[data-group]:not([hidden])').length`)===1,'Restaurant filter');
      await value(`document.querySelector('[data-filter="all"]').click()`);assert(await value(`document.querySelectorAll('[data-group]:not([hidden])').length`)===3,'Restaurant all');
    }
    await value(`document.querySelector('[name=note]').value='<script>window.BAD=true</script>';document.querySelector('#request-form').requestSubmit()`);
    const form=await value(`({shown:!document.querySelector('#draft').hidden,text:document.querySelector('#draft-out').value,bad:!!window.BAD,wa:document.querySelector('#whatsapp-link')?.href||''})`);
    assert(form.shown&&form.text.includes(s.first)&&form.text.includes('Gönderilmedi'),s.slug+' local draft');assert(!form.bad,s.slug+' note stays text');
    if(salons.includes(s))assert(form.wa.startsWith('https://wa.me/90')&&form.wa.includes('?text='),s.slug+' WhatsApp link carries draft');
    if(s.slug==='butik-otel'){
      await value(`document.querySelector('[name=day]').value='2027-01-10';document.querySelector('[name=departure]').value='2027-01-09';document.querySelector('#request-form').requestSubmit()`);
      assert(await value(`!document.querySelector('[name=departure]').checkValidity()`),'Hotel rejects departure before arrival');
      await value(`document.querySelector('[name=departure]').value='2027-01-12';document.querySelector('[name=departure]').dispatchEvent(new Event('input'));document.querySelector('#request-form').requestSubmit()`);
      assert(await value(`document.querySelector('#draft-out').value.includes('12 Ocak 2027')`),'Hotel corrected range drafts');
    }
    report.forms.push({slug:s.slug,passed:true});
    await viewport(390,844,true);await go(s.path);await value(painted);
    const reduced=await value(`({filter:document.getElementById('stage').style.filter,reveal:getComputedStyle(document.querySelector('.reveal')).opacity,word:getComputedStyle(document.querySelector('.word>span')).transform,overflow:document.documentElement.scrollWidth>innerWidth+1})`);
    assert(reduced.filter==='none'&&reduced.reveal==='1'&&reduced.word==='none'&&!reduced.overflow,s.slug+' reduced motion keeps content still '+JSON.stringify(reduced));
    report.reduced.push({slug:s.slug,...reduced});report.pages.push(s.slug);
  }
  await viewport(1440,900);await go('sibel-la/');
  for(let n=0;n<10;n++){
    await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await pause(150);
    const focus=await value(`(()=>{const e=document.activeElement,r=e.getBoundingClientRect(),s=getComputedStyle(e);return {tag:e.tagName,text:(e.textContent||'').trim().slice(0,30),visible:r.bottom>0&&r.top<innerHeight,outline:s.outlineStyle!=='none'}})()`);
    assert(focus.visible&&focus.outline,'Visible keyboard focus '+n+' '+JSON.stringify(focus));report.keyboard.push(focus);
  }
  const outbound=requests.filter(url=>/^https?:/.test(url)&&!url.startsWith('http://127.0.0.1:8766/'));
  assert(outbound.length===0,'No external runtime requests '+outbound.join(','));assert(errors.length===0,'No runtime errors: '+JSON.stringify(errors));
  report.checks=checks;report.outbound=outbound;fs.writeFileSync('client-sites/review/cine-browser-results.json',JSON.stringify(report,null,2));
  console.log(JSON.stringify({pages:report.pages.length,responsive:report.responsive.length,scenes:report.scenes.length,forms:report.forms.length,reduced:report.reduced.length,keyboard:report.keyboard.length,checks,errors:errors.length,outbound:outbound.length}));
}finally{if(ws)ws.close();chrome.kill();}
