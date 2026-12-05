import {spawn} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const clients=JSON.parse(fs.readFileSync('client-sites/clients.json','utf8')).clients.filter(c=>!process.env.CLIENT_SITE_CHECK||c.slug===process.env.CLIENT_SITE_CHECK);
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
async function viewport(w,h,reduced=false){const previous=await value(`({reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,origin:performance.timeOrigin,app:!!document.querySelector('script[src$="site.js"]')})`);await send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:w<700});await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:reduced?'reduce':'no-preference'}]});if(previous.app&&previous.reduced!==reduced){for(let n=0;n<100;n++){if(await value(`performance.timeOrigin!==${previous.origin}&&document.readyState==='complete'`))break;await pause(100);}}}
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
  const report={pages:[],timeline:[],mobileTimeline:[],responsive:[],reduced:[],forms:[],keyboard:[],errors,navigationDisposals,requests:0,checks:0};
  await viewport(1440,900);await go('');
  assert(await value(`document.querySelectorAll('.collection-card').length`)===10,'Gallery must show 10 clients');
  await value(`document.querySelector('#search-clients').value='Sibel';document.querySelector('#search-clients').dispatchEvent(new Event('input'));`);
  assert(await value(`document.querySelectorAll('.collection-card:not([hidden])').length`)===1,'Search must match Sibel');
  await value(`document.querySelector('#search-clients').value='';document.querySelector('#search-clients').dispatchEvent(new Event('input'));`);
  await screenshot('collection-desktop');
  for(const c of clients){
    for(const [width,height] of [[1440,900],[1024,768],[768,1024],[390,844],[320,720]]){
      await viewport(width,height);await go(c.slug+'/');await pause(180);
      const state=await value(`({title:document.title,headings:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1,badImages:[...document.images].filter(i=>i.getBoundingClientRect().top<innerHeight&&i.getBoundingClientRect().bottom>0&&(!i.complete||i.naturalWidth===0)).map(i=>i.getAttribute('src')),width:innerWidth})`);
      assert(state.headings===1,c.slug+' one h1');assert(!state.overflow,c.slug+' overflow at '+width);assert(state.badImages.length===0,c.slug+' missing images '+state.badImages);
      assert(await value(`(()=>{const r=document.querySelector('.hero-copy .btn').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight;})()`),c.slug+' hero action inside viewport '+width);
      assert(await value(`document.querySelector('.hero').classList.contains('sc-has-clip')||getComputedStyle(document.querySelector('video')).opacity==='0'`),c.slug+' video must not cover poster before decode');
      report.responsive.push({slug:c.slug,width,height,overflow:state.overflow});
      if(width===1440||width===390){await pause(850);await screenshot(c.slug+'-'+width);}
      if(width===390){await value(`document.querySelector('.menu-toggle').click()`);assert(await value(`document.querySelector('.menu-toggle').getAttribute('aria-expanded')`) === 'true',c.slug+' mobile menu opens');await value(`document.querySelector('.menu-toggle').click()`);}
      if(width===390&&['sibel-la','kozyatagi-guzellik','asia-kadikoy'].includes(c.slug)){
        for(let n=0;n<100;n++){if(await value(`Number.isFinite(document.querySelector('video').duration)`))break;await pause(100);}
        const mobile=[];
        for(const progress of [.15,.75,.3]){
          const s=await value(`(async()=>{const el=document.querySelector('.hero'),v=document.querySelector('video');scrollTo({top:el.offsetTop+(el.offsetHeight-innerHeight)*${progress},behavior:'instant'});await new Promise(r=>setTimeout(r,800));return {progress:${progress},time:v.currentTime,duration:v.duration};})()`);
          assert(Math.abs(s.time/s.duration-progress)<.08,c.slug+' mobile timeline '+JSON.stringify(s));mobile.push(s);
        }
        assert(mobile[1].time>mobile[0].time&&mobile[2].time<mobile[1].time,c.slug+' mobile forward/backward');report.mobileTimeline.push({slug:c.slug,samples:mobile});
      }
    }
    await viewport(1440,900);await go(c.slug+'/');
    if(c.slug==='sibel-la'){
      for(let tab=0;tab<10;tab++){
        await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await pause(100);
        const focus=await value(`(()=>{const e=document.activeElement,r=e.getBoundingClientRect();return {name:e.getAttribute('aria-label')||e.textContent.trim().slice(0,50),visible:r.top>=0&&r.bottom<=innerHeight,outline:getComputedStyle(e).outlineWidth};})()`);
        assert(focus.visible,'Keyboard focus offscreen '+JSON.stringify(focus));report.keyboard.push(focus);
      }
      await value(`document.activeElement.blur();scrollTo({top:0,behavior:'instant'});`);
    }
    for(let n=0;n<100;n++){if(await value(`Number.isFinite(document.querySelector('video').duration)&&document.querySelector('video').readyState>=2`))break;await pause(100);}
    assert(await value(`Number.isFinite(document.querySelector('video').duration)`),c.slug+' video metadata '+await value(`JSON.stringify({src:document.querySelector('video').currentSrc,error:document.querySelector('video').error?.message,ready:document.querySelector('video').readyState,engine:typeof ScrollCraft,instances:ScrollCraft.instances.length,reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,y:scrollY,top:document.querySelector('.hero').getBoundingClientRect().top,height:document.querySelector('.hero').offsetHeight,classes:document.documentElement.className,dom:document.readyState})`)+JSON.stringify(errors));
    const samples=[];
    for(const progress of [.05,.45,.9,.25]){
      const sample=await value(`(async()=>{const el=document.querySelector('.hero'),v=document.querySelector('video');const y=el.getBoundingClientRect().top+scrollY+(el.offsetHeight-innerHeight)*${progress};scrollTo({top:y,behavior:'instant'});await new Promise(r=>setTimeout(r,800));return {progress:${progress},time:v.currentTime,duration:v.duration,scene:el.dataset.scene,measured:Number(el.dataset.videoProgress),paused:v.paused};})()`);
      assert(Math.abs(sample.time/sample.duration-progress)<.08,c.slug+' timeline mismatch '+JSON.stringify(sample));assert(sample.paused,c.slug+' must never autoplay');samples.push(sample);
    }
    assert(samples[2].time>samples[1].time&&samples[3].time<samples[2].time,c.slug+' forward/backward seeking');report.timeline.push({slug:c.slug,samples});
    if(c.slug==='sibel-la')await screenshot('sibel-la-mid-sequence');
    await value(`document.querySelector('#name').value='İnceleme';document.querySelector('.form').requestSubmit();`);
    assert(await value(`!document.querySelector('.form-result').hidden && document.querySelector('#request-text').value.includes('İnceleme')`),c.slug+' request preview');
    assert(await value(`document.querySelector('#request-status').textContent.includes('Gönderilmedi')`),c.slug+' no fictitious send');report.forms.push(c.slug);
    await viewport(390,844,true);const before=requests.length;await go(c.slug+'/');await pause(150);
    assert(await value(`document.querySelector('video').getAttribute('src')===null`),c.slug+' reduced motion must not load video');
    assert(!requests.slice(before).some(u=>/video-.*\.mp4/.test(u)),c.slug+' reduced motion video fetch');
    assert(await value(`[...document.querySelectorAll('.scene')].every(e=>getComputedStyle(e).opacity==='1')`),c.slug+' reduced motion content visible');
    report.reduced.push(c.slug);report.pages.push(c.slug);
    if(c.slug==='sibel-la')await screenshot('sibel-la-reduced-mobile');
    console.log('PASS',c.slug,'5 widths, timeline, form, reduced motion');
  }
  const outbound=requests.filter(u=>/^https?:/.test(u)&&!u.startsWith('http://127.0.0.1:8766/'));
  assert(outbound.length===0,'Unexpected external network request '+outbound.slice(0,3));
  assert(errors.length===0,'Browser runtime/network errors '+errors.slice(0,5));
  report.requests=requests.length;report.checks=checks;report.outbound=outbound;
  fs.mkdirSync('client-sites/review',{recursive:true});fs.writeFileSync('client-sites/review/'+(process.env.CLIENT_SITE_CHECK?'browser-focused-results.json':'browser-results.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({pages:report.pages.length,responsive:report.responsive.length,timelines:report.timeline.length,mobileTimelines:report.mobileTimeline.length,reduced:report.reduced.length,forms:report.forms.length,checks,errors:errors.length,outbound:outbound.length}));
}finally{if(ws)ws.close();chrome.kill();}
