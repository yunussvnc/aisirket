import {stitch} from '@google/stitch-sdk';
import fs from 'node:fs';
const designMd=fs.readFileSync('design.md','utf8');
const r=await stitch.callTool('create_design_system',{projectId:'510920056866452077',designSystem:{displayName:'ButikAI Pear',theme:{colorMode:'LIGHT',headlineFont:'NEWSREADER',bodyFont:'HANKEN_GROTESK',labelFont:'JETBRAINS_MONO',roundness:'ROUND_FOUR',customColor:'#1d5a8c',overrideNeutralColor:'#0b0f14',colorVariant:'FIDELITY',designMd}}});
fs.writeFileSync('out/ds.json',JSON.stringify(r,null,1));
console.log(JSON.stringify(r,(k,v)=>typeof v==='string'&&v.length>100?v.slice(0,100)+'…':v).slice(0,600));
