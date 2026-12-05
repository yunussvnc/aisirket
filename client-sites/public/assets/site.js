/* Page behaviour reads decoded video time. The unchanged Scrollcraft engine owns scroll and seeking. */
(() => {
  'use strict';
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const nav = document.querySelector('.site-nav');
  const menu = document.querySelector('.menu-toggle');
  menu?.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open));
    menu.textContent = open ? 'Kapat' : 'Menü';
    nav.classList.toggle('menu-open', open);
  });
  function closeMenu() { if(menu) {menu.setAttribute('aria-expanded','false');menu.textContent='Menü';nav.classList.remove('menu-open');} }
  nav?.querySelectorAll('a').forEach(link => link.addEventListener('click',closeMenu));
  document.addEventListener('keydown',e => {if(e.key==='Escape') closeMenu();});
  const video = document.querySelector('[data-scroll-video]');
  const scenes = [...document.querySelectorAll('.scene')];
  const hero = document.querySelector('.hero');
  const clamp = x => Math.max(0,Math.min(1,x));
  const smooth = x => x*x*(3-2*x);
  let lastScene = -1;
  function syncText() {
    if (!video || reduced.matches || !Number.isFinite(video.duration)) return;
    const p = clamp(video.currentTime / video.duration);
    let active = 0;
    scenes.forEach((scene,index) => {
      const start = Number(scene.dataset.start), end = Number(scene.dataset.end);
      const entry = index===0 ? 1 : smooth(clamp((p-start)/.09));
      const exit = index===scenes.length-1 ? 1 : 1-smooth(clamp((p-(end-.09))/.09));
      const opacity = entry*exit;
      scene.style.opacity = String(opacity);
      scene.style.transform = `translateY(${(1-entry)*22-(1-exit)*12}px)`;
      scene.style.clipPath = `inset(0 0 ${(1-entry)*100}% 0)`;
      scene.style.pointerEvents='none';
      if(opacity>.5) active=index;
    });
    hero.dataset.videoProgress=p.toFixed(4);
    hero.dataset.scene=String(active);
    if(active!==lastScene){lastScene=active; scenes.forEach((s,i)=>{if(i!==0)s.setAttribute('aria-hidden',String(i!==active));});}
  }
  let mount;
  let frame=0;
  if(video && !reduced.matches && window.ScrollCraft) {
    if(window.innerWidth<761) hero.setAttribute('data-sc-span','2.2');
    mount=window.ScrollCraft.mount(document.body);
    const timeline=mount.acts.find(act=>act.el===hero);
    // Native ranged media starts without fetching the entire MP4 into a Blob.
    // Scrollcraft's pin progress is the sole target for this decoded-time timeline.
    video.preload='auto';
    video.src=window.innerWidth<761?video.dataset.srcMobile:video.dataset.src;
    video.load();
    let playhead=0,last=performance.now();
    function tick(now){
      const dt=Math.min(50,now-last);last=now;
      if(Number.isFinite(video.duration)&&timeline){
        const target=clamp(timeline.p)*(video.duration-.04);
        playhead+=(target-playhead)*(1-Math.exp(-dt/85));
        if(Math.abs(target-playhead)<.012)playhead=target;
        if(!video.seeking&&Math.abs(video.currentTime-playhead)>.018){try{video.currentTime=playhead;}catch{}}
      }
      frame=requestAnimationFrame(tick);
    }
    frame=requestAnimationFrame(tick);
    function painted(){if(video.readyState>=2)hero.classList.add('sc-has-clip');}
    video.addEventListener('loadeddata',painted);
    video.addEventListener('seeked',painted);
    video.addEventListener('seeked',syncText);
    video.addEventListener('loadeddata',syncText);
    video.addEventListener('timeupdate',syncText);
    video.addEventListener('error',() => {document.querySelector('.media-fallback')?.removeAttribute('hidden');});
    syncText();
  }
  reduced.addEventListener('change',()=> location.reload());
  document.querySelectorAll('[data-sc-parallax]').forEach(el=>{if(reduced.matches) el.style.transform='none';});
  const bar = document.querySelector('.reading-progress');
  let scheduled=false;
  function onScroll(){if(scheduled)return;scheduled=true;requestAnimationFrame(()=>{scheduled=false;if(bar)bar.style.transform=`scaleX(${clamp(window.scrollY/(document.documentElement.scrollHeight-window.innerHeight||1))})`;});}
  window.addEventListener('scroll',onScroll,{passive:true});onScroll();
  const form = document.querySelector('.form');
  const result = document.querySelector('.form-result');
  const output = document.querySelector('#request-text');
  const status = document.querySelector('#request-status');
  const select = document.querySelector('#service');
  const date = document.querySelector('#day');
  if(date){const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());date.min=`${parts.find(p=>p.type==='year').value}-${parts.find(p=>p.type==='month').value}-${parts.find(p=>p.type==='day').value}`;}
  document.querySelectorAll('[data-choose-service]').forEach(btn => btn.addEventListener('click',()=>{if(select)select.value=btn.dataset.chooseService;document.querySelector('#randevu').scrollIntoView({behavior:reduced.matches?'instant':'smooth'});select?.focus({preventScroll:true});}));
  form?.addEventListener('submit',event=>{
    event.preventDefault();
    if(!form.reportValidity())return;
    const data=new FormData(form);
    const name=String(data.get('name')||'').trim().slice(0,100);
    const service=String(data.get('service')||'');
    const day=String(data.get('day')||'');
    const dayText=day ? new Intl.DateTimeFormat('tr-TR',{dateStyle:'long'}).format(new Date(`${day}T12:00:00+03:00`)):'Uygun günleri öğrenmek istiyorum';
    output.value=`Merhaba ${document.body.dataset.brand} ekibi,${name?' ben '+name: ''}\n${service} hakkında bilgi ve randevu uygunluğunu öğrenmek istiyorum.\nTercih: ${dayText}.\nTeşekkür ederim.`;
    document.querySelector('#whatsapp-link').href=`https://wa.me/${document.body.dataset.phone.replace(/\D/g,'')}?text=${encodeURIComponent(output.value)}`;
    result.hidden=false;
    status.textContent='Talep metni hazırlandı. Gönderilmedi; randevu kesinleşmedi.';
    output.focus({preventScroll:true});
    result.scrollIntoView({behavior:reduced.matches?'instant':'smooth',block:'nearest'});
  });
  document.querySelector('#copy-request')?.addEventListener('click',async()=>{
    try{await navigator.clipboard.writeText(output.value);status.textContent='Metin kopyalandı. Henüz mesaj gönderilmedi.';}
    catch{output.focus();output.select();status.textContent='Metni seçip kopyalayabilirsin. Henüz mesaj gönderilmedi.';}
  });
  document.querySelector('#search-clients')?.addEventListener('input',event=>{
    const q=event.target.value.toLocaleLowerCase('tr-TR').trim();let count=0;
    document.querySelectorAll('.collection-card').forEach(card=>{card.hidden=!card.dataset.search.includes(q);if(!card.hidden)count++;});
    document.querySelector('#client-count').textContent=`${count} tasarım önizlemesi`;
    document.querySelector('#no-results').hidden=count!==0;
  });
  window.addEventListener('pagehide',()=>{cancelAnimationFrame(frame);mount?.destroy();},{once:true});
  window.addEventListener('pageshow',event=>{if(event.persisted)location.reload();});
})();
