import {stitch} from '@google/stitch-sdk';
const r = await (stitch.listTools ? stitch.listTools() : stitch.client?.listTools());
const tools = r.tools ?? r;
for (const t of tools) console.log(t.name, '-', (t.description||'').slice(0,90).replace(/\n/g,' '));
