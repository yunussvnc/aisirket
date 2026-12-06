// usage: node gen.mjs <name> <promptFile> [DESKTOP|MOBILE]
import {stitch} from '@google/stitch-sdk';
import fs from 'node:fs';
const [name, promptFile, device='DESKTOP'] = process.argv.slice(2);
const PROJECT='510920056866452077', DS='assets/5950914060927193541';
const prompt=fs.readFileSync(promptFile,'utf8');
const t0=Date.now();
const r=await stitch.callTool('generate_screen_from_text',{projectId:PROJECT,designSystem:DS,deviceType:device,prompt});
fs.writeFileSync(`out/${name}.raw.json`,JSON.stringify(r,null,1));
let screen=(r.outputComponents??[]).flatMap(c=>c.design?.screens??[])[0];
if(!screen) throw new Error('no screen in response: '+JSON.stringify(r).slice(0,500));
for(let i=0;i<60&&!(screen.htmlCode?.downloadUrl&&screen.screenshot?.downloadUrl);i++){
  await new Promise(d=>setTimeout(d,5000));
  screen=await stitch.callTool('get_screen',{name:screen.name});
}
if(!screen.htmlCode?.downloadUrl) throw new Error('screen not ready: '+JSON.stringify(screen.screenMetadata??screen).slice(0,400));
async function dl(url,file){const res=await fetch(url,{headers:{'X-Goog-Api-Key':process.env.STITCH_API_KEY}});if(!res.ok)throw new Error(file+' HTTP '+res.status);const buf=Buffer.from(await res.arrayBuffer());let out=buf;try{const j=JSON.parse(buf.toString('utf8'));if(typeof j.dataString==='string')out=j.imageMetadata?Buffer.from(j.dataString,'base64'):Buffer.from(j.dataString,'utf8');}catch{}fs.writeFileSync(file,out);}
await dl(screen.htmlCode.downloadUrl,`out/${name}.html`);
await dl(screen.screenshot.downloadUrl,`out/${name}.png`);
fs.writeFileSync(`out/${name}.meta.json`,JSON.stringify({id:screen.id,width:screen.width,height:screen.height,seconds:(Date.now()-t0)/1000},null,1));
console.log('saved',name,screen.id,(Date.now()-t0)/1000+'s');
