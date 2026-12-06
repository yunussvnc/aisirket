/* Offline sector demos: preferences become a local text draft, never a network request. */
(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let craft;
  if (!reduced.matches && window.ScrollCraft) craft = window.ScrollCraft.mount(document.body);
  reduced.addEventListener('change', () => location.reload());
  window.addEventListener('pagehide', () => craft?.destroy(), {once:true});
  const menu = document.querySelector('.mobile-menu');
  const toggle = document.querySelector('.menu-toggle');
  function closeMenu() {menu.hidden=true;toggle.setAttribute('aria-expanded','false');toggle.textContent='Menü';}
  toggle.addEventListener('click', () => {const open=toggle.getAttribute('aria-expanded')!=='true';menu.hidden=!open;toggle.setAttribute('aria-expanded',String(open));toggle.textContent=open?'Kapat':'Menü';});
  menu.querySelectorAll('a').forEach(a => a.addEventListener('click',closeMenu));
  document.addEventListener('keydown', e => {if(e.key==='Escape'&&!menu.hidden){closeMenu();toggle.focus();}});
  const form=document.querySelector('#sector-request');
  const subject=form.elements.subject;
  document.querySelectorAll('[data-subject]').forEach(button => button.addEventListener('click', () => {
    subject.value=button.dataset.subject;
    if(button.dataset.detail!==button.dataset.subject)form.elements.note.value='İlgilendiğim başlık: '+button.dataset.detail;
    document.querySelector('#talep').scrollIntoView({behavior:reduced.matches?'instant':'smooth'});
    subject.focus({preventScroll:true});
  }));
  document.querySelectorAll('[data-filter]').forEach(button => button.addEventListener('click', () => {
    document.querySelectorAll('[data-filter]').forEach(b => b.setAttribute('aria-pressed',String(b===button)));
    document.querySelectorAll('[data-menu-row]').forEach(row => row.hidden=button.dataset.filter!=='all'&&row.dataset.menuRow!==button.dataset.filter);
  }));
  const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
  const today=['year','month','day'].map(type=>parts.find(p=>p.type===type).value).join('-');
  form.querySelectorAll('input[type=date]').forEach(input=>input.min=today);
  const departure=form.elements.departure;
  function checkRange(){
    if(!departure)return;
    const day=form.elements.day.value;
    departure.setCustomValidity(departure.value&&day&&departure.value<=day?'Çıkış günü giriş gününden sonra olmalı.':'');
  }
  if(departure){
    form.elements.day.addEventListener('change',()=>{departure.min=form.elements.day.value||today;checkRange();});
    departure.addEventListener('input',checkRange);
    departure.addEventListener('change',checkRange);
  }
  // Validation runs in the submit handler so a stale range error never blocks a corrected submit.
  form.noValidate=true;
  const status=form.querySelector('.form-status');
  const output=document.querySelector('#draft-output');
  form.addEventListener('submit', e => {
    e.preventDefault();
    checkRange();
    if(!form.reportValidity())return;
    const data=new FormData(form);
    const format=day=>new Intl.DateTimeFormat('tr-TR',{dateStyle:'long'}).format(new Date(day+'T12:00:00+03:00'));
    const lines=[document.body.dataset.category+' için görüşme taslağı','Konu: '+data.get('subject')];
    if(data.get('day'))lines.push((departure?'Giriş: ':'Tercih edilen gün: ')+format(data.get('day')));
    if(data.get('departure'))lines.push('Çıkış: '+format(data.get('departure')));
    if(data.get('guests'))lines.push('Katılım: '+data.get('guests'));
    const note=String(data.get('note')||'').trim().slice(0,600);
    if(note)lines.push('Not: '+note);
    lines.push('Bu bir demo taslağıdır. Gönderilmedi; randevu veya rezervasyon kesinleşmedi.');
    output.value=lines.join('\n');
    document.querySelector('.request-result').hidden=false;
    status.textContent='Taslak hazır. Bilgiler yalnızca bu sayfada; hiçbir işletmeye gönderilmedi.';
    output.focus({preventScroll:true});
  });
  document.querySelector('#copy-draft').addEventListener('click',async()=>{
    const copied=document.querySelector('#copy-status');
    try{await navigator.clipboard.writeText(output.value);copied.textContent='Taslak kopyalandı. Mesaj gönderilmedi.';}
    catch{output.focus();output.select();copied.textContent='Metni seçip kopyalayabilirsiniz. Mesaj gönderilmedi.';}
  });
})();
