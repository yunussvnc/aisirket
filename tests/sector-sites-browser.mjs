import {spawn} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const sectors=JSON.parse(fs.readFileSync('client-sites/sectors.json','utf8')).sectors;
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'butikai-client-check-'));
const shots='client-sites/review/shots';fs.mkdirSync(shots,{recursive:true});
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
  '--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'
],{windowsHide:true,stdio:['ignore','ignore','pipe']});
let stderr='';chrome.stderr.on('data',b=>stderr+=b.toString());
let ws,id=0;const pending=new Map();const errors=[];const requests=[];const activeRequests=new Map();const epochs=new Map();const navigationDisposals=[];let epoch=0;let checks=0;
function assert(condition,message){if(!condition)throw new Error(message);checks++;}
function send(method,params={}){return new Promise((resolve,reject)=>{const n=++id;const timer=setTimeout(()=>{pending.delete(n);reject(new Error('CDP timeout '+method));},25000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}));});}
async function value(expression){const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function screenshot(name){const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});fs.writeFileSync(path.join(shots,name+'.png'),Buffer.from(r.data,'base64'));}
async function viewport(w,h,reduced=false){const previous=await value(`({reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,origin:performance.timeOrigin,app:!!document.querySelector('script[src$="site.js"],script[src$="sector-sites.js"]')})`);await send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<700});await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:reduced?'reduce':'no-preference'}]});if(previous.app&&previous.reduced!==reduced){for(let n=0;n<100;n++){if(await value(`performance.timeOrigin!==${previous.origin}&&document.readyState==='complete'`))break;await pause(100);}}}
async function go(slug){const old=await value('performance.timeOrigin');epoch++;await send('Page.navigate',{url:'http://127.0.0.1:8766/'+slug});for(let n=0;n<200;n++){if(await value(`performance.timeOrigin!==${old} && location.pathname===${JSON.stringify('/'+slug)} && document.readyState==='complete' && !!document.querySelector('main')`)){await value(`Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,2500))]).then(()=>Promise.all([...document.images].filter(i=>i.getBoundingClientRect().top<innerHeight&&i.getBoundingClientRect().bottom>0).map(i=>i.decode().catch(()=>false)))).then(()=>true)`);return;}await pause(100);}throw new Error('Page not ready '+slug+' '+await value(`JSON.stringify({url:location.href,state:document.readyState,fonts:document.fonts.status})`)+' Pending: '+JSON.stringify([...activeRequests.values()]));}
try{
  let port;
  for(let n=0;n<120;n++){
    const f=path.join(profile,'DevToolsActivePort');if(fs.existsSync(f)){port=fs.readFileSync(f,'utf8').split('\n')[0];break;}
    if(chrome.exitCode!==null)throw new Error('Chrome exited '+stderr.slice(-1000));await pause(100);
  }
  if(!port)throw new Error('Chrome CDP unavailable '+stderr.slice(-1000));
  const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});});
  ws.addEventListener('message',event=>{const m=JSON.parse(event.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);clearTimeout(p.timer);m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(m.method==='Network.requestWillBeSent'){requests.push(m.params.request.url);epochs.set(m.params.requestId,epoch);}if(m.method==='Network.loadingFailed'&&!m.params.canceled){const detail={url:activeRequests.get(m.params.requestId),error:m.params.errorText,requestEpoch:epochs.get(m.params.requestId),currentEpoch:epoch};if(detail.requestEpoch<epoch&&/\.mp4/.test(detail.url||''))navigationDisposals.push(detail);else errors.push(detail);}});
  ws.addEventListener('message',event=>{const m=JSON.parse(event.data);if(m.method==='Network.requestWillBeSent')activeRequests.set(m.params.requestId,m.params.request.url);if(m.method==='Network.loadingFinished'||m.method==='Network.loadingFailed')activeRequests.delete(m.params.requestId);});
  await send('Page.enable');await send('Runtime.enable');await send('Network.enable');
  await send('Page.addScriptToEvaluateOnNewDocument',{source:`Element.prototype.requestPointerLock=function(){return Promise.reject(new Error('Pointer lock disabled in tests'));};`});
  const report={pages:[],responsive:[],forms:[],motion:[],reduced:[],keyboard:[],errors,checks:0};
  await viewport(1440,900);await go('');
  assert(await value(`document.querySelectorAll('.collection-card').length`)===16,'Gallery must show 16 designs');
  for(const term of ['Diş','Kafe','Restoran','Pilates']){
    await value(`document.querySelector('#search-clients').value=${JSON.stringify(term)};document.querySelector('#search-clients').dispatchEvent(new Event('input'))`);
    assert(await value(`document.querySelectorAll('.collection-card:not([hidden])').length`)>0,'Gallery search '+term);
  }
  await go('');await screenshot('sector-collection');
  for(const c of sectors){
    const slug='sektor-'+c.slug+'/';
    for(const [width,height] of [[1440,900],[1024,768],[820,1180],[768,1024],[390,844],[320,720]]){
      await viewport(width,height);await go(slug);await pause(1000);
      await value(`Promise.race([Promise.all([...document.images].filter(i=>{const r=i.getBoundingClientRect();return r.top<innerHeight&&r.bottom>0&&!i.complete;}).map(i=>new Promise(d=>{i.addEventListener('load',d,{once:true});i.addEventListener('error',d,{once:true});}))),new Promise(d=>setTimeout(d,8000))])`);
      const state=await value(`({h1:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1,missing:[...document.images].filter(i=>i.getBoundingClientRect().top<innerHeight&&i.getBoundingClientRect().bottom>0&&(!i.complete||!i.naturalWidth)).map(i=>i.src),moment:document.documentElement.dataset.momentsReady,failed:document.querySelectorAll('[data-moment-failed]').length,heroHeight:document.querySelector('.hero').getBoundingClientRect().height})`);
      assert(state.h1===1,c.slug+' one h1 '+width);assert(!state.overflow,c.slug+' overflow '+width);assert(state.missing.length===0,c.slug+' visible images '+width+' '+state.missing.join(','));assert(state.failed===0,c.slug+' moment failed '+width);assert(Number(state.moment)===1,c.slug+' moment mounted '+width);
      const action=await value(`(()=>{const e=document.querySelector(innerWidth<=700?'.phone-bar a':'.hero-copy .button'),r=e.getBoundingClientRect();return {top:r.top,bottom:r.bottom,height:r.height,left:r.left,right:r.right}})()`);
      assert(action.top>=0&&action.bottom<=height&&action.height>=44&&action.left>=0&&action.right<=width,c.slug+' visible main action '+width);
      if(width===1440||width===390)await screenshot('sector-'+c.slug+'-'+width);
      if(width===390){
        await value(`document.querySelector('.menu-toggle').click()`);assert(await value(`!document.querySelector('.mobile-menu').hidden`),c.slug+' mobile menu opens');
        await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape'});assert(await value(`document.querySelector('.mobile-menu').hidden`),c.slug+' Escape closes menu');
      }
      report.responsive.push({slug:c.slug,width,height,...state});
    }
    await viewport(1440,900);await go(slug);await pause(800);
    const motion=[];
    for(const progress of [.08,.82,.15]){
      await value(`(()=>{const el=document.querySelector('#hikaye'),r=el.getBoundingClientRect();scrollTo({top:scrollY+r.top+Math.max(0,r.height-innerHeight)*${progress},behavior:'instant'});})()`);await pause(650);
      motion.push(await value(`({chapter:[...document.querySelectorAll('.mo-ph__ch,.mo-pc__step')].findIndex(e=>e.classList.contains('is-on')),words:document.querySelectorAll('.mo-wh__text .is-on').length,live:document.querySelector('#hikaye').classList.contains('is-live'),failed:document.querySelectorAll('[data-moment-failed]').length})`));
    }
    if(c.moment==='photo-chapters'||c.moment==='pinned-chapters'){
      assert(motion[1].chapter>motion[0].chapter,c.slug+' scroll advances chapter');assert(motion[2].chapter<motion[1].chapter,c.slug+' reverse scroll restores chapter');
    }
    assert(motion.every(m=>m.failed===0),c.slug+' story no failed moment');report.motion.push({slug:c.slug,motion});await screenshot('sector-'+c.slug+'-story');
    await value(`document.querySelector('[data-subject]').click()`);
    const expected=c.options.includes(c.offers[0][0])?c.offers[0][0]:c.options[0];
    assert(await value(`document.querySelector('[name=subject]').value`)===expected,c.slug+' subject selects correct form option');
    if(c.slug==='restoran'){
      await value(`document.querySelector('[data-filter="1"]').click()`);assert(await value(`document.querySelectorAll('[data-menu-row]:not([hidden])').length`)===1,'Restaurant category filters');
      await value(`document.querySelector('[data-filter="all"]').click()`);assert(await value(`document.querySelectorAll('[data-menu-row]:not([hidden])').length`)===3,'Restaurant all categories');
    }
    await value(`document.querySelector('[name=note]').value='<script>window.BAD=true</script>';document.querySelector('#sector-request').requestSubmit()`);
    const form=await value(`({shown:!document.querySelector('.request-result').hidden,text:document.querySelector('#draft-output').value,bad:!!window.BAD,forms:document.querySelectorAll('form').length})`);
    assert(form.shown&&form.text.includes(expected)&&form.text.includes('Gönderilmedi'),c.slug+' correct local draft');assert(!form.bad,c.slug+' note remains text');
    if(c.slug==='butik-otel'){
      await value(`document.querySelector('[name=day]').value='2027-01-10';document.querySelector('[name=departure]').value='2027-01-09';document.querySelector('#sector-request').requestSubmit()`);
      assert(await value(`!document.querySelector('[name=departure]').checkValidity()`),'Hotel rejects departure before arrival');
      await value(`document.querySelector('[name=departure]').value='2027-01-12';document.querySelector('#sector-request').requestSubmit()`);
      assert(await value(`document.querySelector('#draft-output').value.includes('12 Ocak 2027')`),'Hotel valid date range produces draft');
    }
    report.forms.push({slug:c.slug,passed:true});
    await viewport(390,844,true);await go(slug);await pause(800);
    const reduced=await value(`({still:document.querySelector('[data-moment]').dataset.momentStill,live:document.querySelector('[data-moment]').classList.contains('is-live'),overflow:document.documentElement.scrollWidth>innerWidth+1,images:[...document.images].length,animated:getComputedStyle(document.querySelector('.hero-copy')).animationName})`);
    assert(reduced.still==='reduced'&&!reduced.live&&!reduced.overflow&&reduced.animated==='none',c.slug+' reduced motion retains content');report.reduced.push({slug:c.slug,...reduced});
    report.pages.push(c.slug);
  }
  await viewport(1440,900);await go('sektor-dis-klinigi/');await pause(800);
  for(let n=0;n<10;n++){
    await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await pause(100);
    const focus=await value(`(()=>{const e=document.activeElement,r=e.getBoundingClientRect(),s=getComputedStyle(e);return {tag:e.tagName,text:(e.textContent||'').slice(0,40),visible:r.top>=0&&r.bottom<=innerHeight,outline:s.outlineStyle!=='none'}})()`);
    assert(focus.visible&&focus.outline,'Visible keyboard focus '+n);report.keyboard.push(focus);
  }
  const outbound=requests.filter(url=>/^https?:/.test(url)&&!url.startsWith('http://127.0.0.1:8766/'));
  assert(outbound.length===0,'No external runtime requests');assert(errors.length===0,'No runtime or loading errors: '+JSON.stringify(errors));
  report.checks=checks;report.outbound=outbound;fs.writeFileSync('client-sites/review/sector-browser-results.json',JSON.stringify(report,null,2));
  console.log(JSON.stringify({pages:report.pages.length,responsive:report.responsive.length,forms:report.forms.length,motion:report.motion.length,reduced:report.reduced.length,checks,errors:errors.length,outbound:outbound.length}));
}finally{if(ws)ws.close();chrome.kill();}
