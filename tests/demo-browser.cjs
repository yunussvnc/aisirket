const fs = require('node:fs');
const { spawn } = require('node:child_process');
const { chromium } = require('playwright');

async function run() {
  const python = process.env.DEMO_PYTHON || (process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python');
  const server = spawn(python, ['tests/demo-preview.py'], {stdio: ['ignore','ignore','pipe'], windowsHide: true});
  let serverError = '';
  server.stderr.on('data', data => {serverError += data.toString();});
  let browser;
  try {
    browser = await chromium.launch({executablePath: process.env.BROWSER_EXECUTABLE_PATH || undefined});
    let ready = false;
    for (let n = 0; n < 40; n++) {
      try { if ((await fetch('http://127.0.0.1:8765/beauty.html')).ok) {ready = true; break;} } catch {}
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    if (!ready) throw new Error('Demo server did not start: ' + serverError);
    const context = await browser.newContext();
    await context.route('**/*', route => new URL(route.request().url()).hostname === '127.0.0.1' ? route.continue() : route.abort());
    const page = await context.newPage();
    const check = new Function('return (' + fs.readFileSync('tests/demo-browser-checks.js','utf8') + ')')();
    console.log(await check(page));
    console.log('Demo Chromium quality checks passed');
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
}
run().catch(error => {console.error(error); process.exitCode = 1;});
