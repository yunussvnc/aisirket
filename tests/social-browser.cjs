const assert=require('node:assert/strict');
const fs=require('node:fs');
const http=require('node:http');
const {chromium}=require('playwright');
async function run(){
  const section=fs.readFileSync('web/index.html','utf8').match(/<section class="view" data-view="sosyal"[\s\S]*?<\/section>/)[0].replace(' hidden>','>');
  const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aRFcAAAAASUVORK5CYII=','base64');
  const server=http.createServer((req,res)=>{
    const files={'/social.js':['web/social.js','text/javascript'],'/social.css':['web/social.css','text/css'],'/style.css':['web/style.css','text/css']};
    if(files[req.url]){res.setHeader('Content-Type',files[req.url][1]);return res.end(fs.readFileSync(files[req.url][0]));}
    res.setHeader('Content-Type','text/html; charset=utf-8');
    res.end(`<!doctype html><html lang="tr"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/social.css"><main>${section}</main><script src="/social.js" defer></script></html>`);
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));let browser;
  try{
    browser=await chromium.launch({executablePath:process.env.BROWSER_EXECUTABLE_PATH||undefined});
    const page=await browser.newPage();const errors=[];page.on('pageerror',error=>errors.push(String(error)));
    let config={connected:true,dm_available:true,publish_available:true,dm_auto:false,publishing:true,daily_dm_limit:25,brand_context:'ButikAI'};
    let posts=[],approvals=0;
    await page.route('**/api/social/**',async route=>{
      const request=route.request(),path=new URL(request.url()).pathname,method=request.method();let data;
      if(path==='/api/social/settings'){if(method==='PUT')config={...config,...request.postDataJSON()};data=config;}
      else if(path==='/api/social/assets'&&method==='POST')data={id:7,mime:'image/jpeg'};
      else if(path==='/api/social/assets/7')return route.fulfill({body:png,contentType:'image/png'});
      else if(path==='/api/social/content-plan')data={goal_id:8};
      else if(path==='/api/social/history')data=[{id:'9002',caption:'<script>safe text</script>',media_type:'IMAGE',permalink:'https://www.instagram.com/p/example/'}];
      else if(path.endsWith('/approve')){approvals++;posts[0].approved=true;posts[0].status='published';data=posts[0];}
      else if(method==='PATCH'){posts[0]={...posts[0],...request.postDataJSON()};data=posts[0];}
      else if(path==='/api/social/posts'&&method==='POST'){posts=[{id:1,status:'draft',approved:false,...request.postDataJSON()}];data=posts[0];}
      else data=posts;
      return route.fulfill({json:data});
    });
    await page.goto(`http://127.0.0.1:${server.address().port}/#sosyal`);
    await page.evaluate(()=>document.dispatchEvent(new CustomEvent('hq:organization')));
    await page.getByText('İlk gönderini soldaki stüdyoda hazırla.',{exact:false}).waitFor();
    await page.getByLabel('Görsel veya video').setInputFiles({name:'intro.png',mimeType:'image/png',buffer:png});
    await page.getByLabel('Açıklama',{exact:true}).fill('<img src=x onerror=alert(1)> ButikAI');
    await page.getByRole('button',{name:'Taslağı kaydet'}).click();
    await page.getByRole('button',{name:'Düzenle',exact:true}).waitFor();
    assert.equal(await page.locator('#social-posts img').count(),1);
    for(const width of [390,768,1440]){await page.setViewportSize({width,height:1100});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,`overflow ${width}`);}
    await page.getByRole('button',{name:'Düzenle',exact:true}).click();
    await page.getByLabel('Açıklama',{exact:true}).fill('İşletmenizin dijital ekibi.');
    await page.getByRole('button',{name:'Taslağı kaydet'}).click();
    await page.getByText('İşletmenizin dijital ekibi.',{exact:true}).waitFor();
    page.once('dialog',dialog=>dialog.dismiss());
    await page.getByRole('button',{name:'Onayla ve paylaş',exact:true}).click();assert.equal(approvals,0);
    page.once('dialog',dialog=>dialog.accept());
    await page.getByRole('button',{name:'Onayla ve paylaş',exact:true}).click();
    await page.getByText('Yayımlandı',{exact:true}).waitFor();assert.equal(approvals,1);
    await page.getByLabel("Yeni gelen DM'lere yapay zekâ yanıtlasın").check();
    await page.getByRole('button',{name:'Ayarları kaydet'}).click();
    await page.getByText('AI yanıtları açık',{exact:false}).waitFor();
    await page.getByRole('button',{name:"Atlas'a içerik planı hazırlat"}).click();
    await page.getByText('Atlas içerik planı #8',{exact:false}).waitFor();
    await page.getByRole('button',{name:"Instagram'dan getir"}).click();
    await page.getByText('<script>safe text</script>',{exact:true}).waitFor();
    assert.equal(await page.locator('#social-history script').count(),0);
    await page.evaluate(()=>document.dispatchEvent(new CustomEvent('hq:logout')));
    assert.equal(await page.locator('#social-posts').textContent(),'');assert.deepEqual(errors,[]);
    console.log('Social Chromium: upload/create/edit, 3 widths, XSS, cancel/approve, AI settings, content plan, history, logout passed (mock API).');
  }finally{if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}
}
run().catch(error=>{console.error(error);process.exitCode=1;});
