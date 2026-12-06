import {stitch} from '@google/stitch-sdk';
try {
  const projects = await stitch.projects();
  console.log('OK projects:', projects.length);
  for (const p of projects.slice(0, 10)) console.log(' -', p.id, p.data?.title ?? p.title ?? '');
} catch (e) { console.error('FAIL', e?.code ?? '', e?.message ?? e); process.exit(1); }
