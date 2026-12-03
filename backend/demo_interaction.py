"""Fixed, isolated appointment demo. Business values never enter JavaScript."""

SCRIPT = r"""(() => {
'use strict';
const $ = id => document.getElementById(id);
const services = Array.from($('service').options, x => x.textContent);
const times = ['10:00','11:30','13:00','14:30','16:00','17:30'];
const bookings = []; let serial=0, selected='', chat={}, editing=null;
document.querySelectorAll('[data-menu-filter]').forEach(button=>button.addEventListener('click',()=>{document.querySelectorAll('[data-menu-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));document.querySelectorAll('[data-menu-group]').forEach(item=>{item.hidden=button.dataset.menuFilter!=='all'&&item.dataset.menuGroup!==button.dataset.menuFilter;});}));
const node = (tag,text,cls='') => {const el=document.createElement(tag);el.textContent=text;el.className=cls;return el;};
const day = (offset=0) => {const iso=new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Istanbul'}).format(new Date());const d=new Date(iso+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+offset);return d.toISOString().slice(0,10);};
const dateLabel = d => new Intl.DateTimeFormat('tr-TR',{day:'numeric',month:'long',weekday:'short',timeZone:'Europe/Istanbul'}).format(new Date(d+'T12:00:00Z'));
const free = (date,time,ignore=null) => date>=day() && times.includes(time) && !bookings.some(b=>b.id!==ignore&&!b.cancelled&&b.date===date&&b.time===time) && (date!==day()||time>new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Istanbul',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date()));
const phoneOK = value => /^\+?[0-9 ()-]{10,22}$/.test(value)&&value.replace(/\D/g,'').length>=10&&value.replace(/\D/g,'').length<=15;
function drawSlots(){
 $('slots').replaceChildren();
 for(const time of times){const b=node('button',time,'slot');b.type='button';b.disabled=!free($('date').value,time,editing);b.setAttribute('aria-pressed',String(time===selected));b.setAttribute('aria-label',time+(b.disabled?' uygun değil':' saatini seç'));b.addEventListener('click',()=>{selected=time;drawSlots();$('booking-status').textContent='';});$('slots').append(b);}
}
function drawBookings(){
 $('appointments').replaceChildren();
 if(!bookings.length)$('appointments').append(node('p','Henüz örnek talep yok. Formdan veya WhatsApp konuşmasından ilk talebi oluşturun.','empty'));
 for(const b of [...bookings].reverse()){
  const row=node('div','','appointment');row.append(node('strong',b.name+' · '+b.service),node('small',dateLabel(b.date)+' '+b.time+' · '+b.id),node('small',b.cancelled?'İptal edildi; saat tekrar seçilebilir.':'Örnek talep alındı · hatırlatma adımı hazırlanabilir.'));
  if(!b.cancelled){const change=node('button','Saati değiştir','btn quiet');change.type='button';change.addEventListener('click',()=>{editing=b.id;selected=b.time;$('service').value=b.service;$('date').value=b.date;$('client-name').value=b.name;$('client-phone').value=b.phone;$('book').textContent='Değişikliği kaydet';drawSlots();$('booking-status').textContent=b.id+' için yeni gün ve saat seçin. Kaydedene kadar eski saat korunur.';$('booking').scrollIntoView({block:'start'});$('date').focus({preventScroll:true});});
   const cancel=node('button','Talebi iptal et','btn quiet');cancel.type='button';cancel.addEventListener('click',()=>{b.cancelled=true;if(editing===b.id){editing=null;$('book').textContent='Örnek talebi oluştur';}drawBookings();drawSlots();$('booking-status').textContent=b.id+' iptal edildi.';});row.append(change,cancel);}$('appointments').append(row);
 }
 $('appointment-count').textContent=String(bookings.filter(b=>!b.cancelled).length);
}
function reserve(data,editId=null){
 if(!services.includes(data.service)||!free(data.date,data.time,editId))return null;
 let b;if(editId){b=bookings.find(item=>item.id===editId&&!item.cancelled);if(!b)return null;Object.assign(b,data);}else{b={...data,id:'DEMO-'+String(++serial).padStart(3,'0'),cancelled:false};bookings.push(b);}
 selected='';editing=null;$('book').textContent='Örnek talebi oluştur';drawSlots();drawBookings();return b;
}
$('date').min=day();$('date').value=day(1);$('date').addEventListener('change',()=>{selected='';drawSlots();});
$('book').addEventListener('click',()=>{
 $('client-phone').setCustomValidity(phoneOK($('client-phone').value)?'':'Geçerli bir telefon numarası girin.');
 for(const id of ['service','date','client-name','client-phone'])if(!$(id).reportValidity())return;
 const status=$('booking-status');if(!selected){status.textContent='Önce uygun bir saat seçin.';return;}
 const data={name:$('client-name').value.trim(),phone:$('client-phone').value.trim(),service:$('service').value,date:$('date').value,time:selected};
 if(data.name.length<2){status.textContent='Adınız en az iki karakter olmalı.';return;}
 const b=reserve(data,editing);status.textContent=b?b.id+' örnek talebiniz kaydedildi: '+dateLabel(b.date)+' '+b.time+'. Gerçek randevu veya mesaj oluşturulmadı.':'Bu saat artık uygun değil; başka bir saat seçin.';
});
document.querySelectorAll('[data-service]').forEach(b=>b.addEventListener('click',()=>{$('service').value=b.dataset.service;$('booking').scrollIntoView({block:'start'});$('service').focus({preventScroll:true});}));
function bubble(text,user=false){$('messages').append(node('div',text,'bubble'+(user?' user':'')));$('messages').scrollTop=$('messages').scrollHeight;}
function choices(items,callback){$('chat-actions').replaceChildren();for(const [label,value]of items){const b=node('button',label);b.type='button';b.addEventListener('click',()=>{bubble(label,true);$('chat-actions').replaceChildren();callback(value);});$('chat-actions').append(b);}}
function start(){
 chat={step:'service'};$('messages').replaceChildren();$('chat-entry').hidden=true;$('chat-input').value='';
 bubble('Merhaba! Örnek WhatsApp asistanında talep ve randevu adımlarını deneyin. Hangi hizmetle ilgileniyorsunuz?');
 choices(services.map(s=>[s,s]),service=>{chat.service=service;chat.step='day';bubble('Size hangi gün uygun?');
  choices([1,2,3].map(n=>[dateLabel(day(n)),day(n)]),date=>{chat.date=date;chat.step='time';const available=times.filter(t=>free(date,t));
   if(!available.length){bubble('Bu gün için uygun saat kalmadı. Yeni konuşma ile başka bir gün seçin.');return;}
   bubble('Uygun bir saat seçin. Formda alınan saatler burada da kapanır.');
   choices(available.map(t=>[t,t]),time=>{chat.time=time;chat.step='name';bubble('Adınızı nasıl kaydedelim? Örnek bilgi kullanabilirsiniz.');$('chat-entry').hidden=false;$('chat-input').placeholder='Örnek: Deniz';$('chat-input').setAttribute('aria-label','Örnek müşteri adı');$('chat-input').focus();});
  });
 });
}
function send(){const input=$('chat-input'),value=input.value.trim();
 if(chat.step==='name'){
  if(value.length<2||value.length>80){bubble('Adınız 2–80 karakter olmalı.');return;}
  chat.name=value;bubble(value,true);chat.step='phone';input.value='';input.placeholder='0555 000 00 00';input.setAttribute('aria-label','Örnek telefon numarası');bubble('Örnek telefon numarası yazın. Bu numaraya mesaj gönderilmeyecek.');
 }else if(chat.step==='phone'){
  if(!phoneOK(value)){bubble('Telefon numarası 10–15 rakam içermeli. Örnek: 0555 000 00 00.');return;}
  chat.phone=value;bubble(value,true);input.value='';$('chat-entry').hidden=true;chat.step='confirm';bubble(chat.name+', talebiniz: '+chat.service+'\n'+dateLabel(chat.date)+', '+chat.time+'. Onaylıyor musunuz?');
  choices([['Örnek talebi onayla','confirm'],['Vazgeç','cancel']],action=>{chat.step='done';if(action==='cancel'){bubble('Talep oluşturulmadı. Yeniden başlayabilirsiniz.');return;}const b=reserve(chat);bubble(b?b.id+' örnek talebi işletme ekranına eklendi. Gerçek randevu veya WhatsApp mesajı oluşturulmadı.':'Seçtiğiniz saat az önce alındı. Yeni konuşmadan başka saat seçin.');});
 }
}
$('chat-send').addEventListener('click',send);$('chat-input').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();send();}});$('chat-reset').addEventListener('click',start);
$('reset-demo').addEventListener('click',()=>{bookings.length=0;selected='';editing=null;$('book').textContent='Örnek talebi oluştur';$('booking-status').textContent='Örnek talepler temizlendi.';$('client-name').value='';$('client-phone').value='';drawBookings();drawSlots();start();});
drawSlots();drawBookings();start();
})();"""
