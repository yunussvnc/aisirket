(() => {
  const $ = (query) => document.querySelector(query);
  const form = $('#social-compose'), settingsForm = $('#social-settings');
  const note = $('#social-note'), posts = $('#social-posts');
  let active = false, generation = 0, editing = null, asset = null, config = null, timer = null;
  const states = {draft:'Taslak',creating:'Medya hazırlanıyor',processing:'Instagram işliyor',ready:'Yayın sırası bekliyor',
    publishing:'Paylaşılıyor',published:'Yayımlandı',failed:'İşlem başarısız',unknown:'Sonuç doğrulanmalı',cancelled:'İptal edildi'};
  const el = (tag,text='') => {const node=document.createElement(tag);node.textContent=text;return node;};
  async function api(path, method='GET', payload) {
    const response = await fetch('/api/social'+path,{method,headers:payload===undefined?{}:{'Content-Type':'application/json'},
      body:payload===undefined?undefined:JSON.stringify(payload)});
    if (!response.ok) { const data=await response.json().catch(()=>({})); throw new Error(typeof data.detail==='string'?data.detail:'İşlem tamamlanamadı.'); }
    return response.json();
  }
  function reset() {editing=null;asset=null;form.reset();$('#social-editor-title').textContent='Gönderi hazırla';}
  function action(name, handler, disabled=false) {
    const button=el('button',name);button.type='button';button.disabled=disabled;
    button.addEventListener('click',async()=>{button.disabled=true;try{await handler();}catch(error){note.textContent=error.message;}finally{button.disabled=disabled;}});
    return button;
  }
  function render(rows) {
    $('#social-count').textContent=`${rows.length} içerik`;
    posts.replaceChildren();
    if(!rows.length){const empty=el('p','İlk gönderini soldaki stüdyoda hazırla. Kaydettiğin taslaklar burada görünür.');empty.className='social-empty';posts.append(empty);}
    for(const row of rows){
      const card=el('article');card.className='social-post';
      const visual=row.asset_id?el(row.media_type==='REELS'?'video':'img'):el('span','Medya bekliyor');
      if(row.asset_id){visual.src=`/api/social/assets/${row.asset_id}`;if(row.media_type==='REELS'){visual.controls=true;visual.preload='metadata';}else visual.alt='Gönderi önizlemesi';}
      const body=el('div'), status=el('span',states[row.status]||row.status);status.className='social-state';
      body.append(status,el('h3',row.media_type==='REELS'?'Video / Reels':'Görsel gönderi'),el('p',row.caption));
      if(row.scheduled_at)body.append(el('small',`Plan: ${new Date(row.scheduled_at).toLocaleString('tr-TR')}`));
      if(row.error)body.append(el('small',row.error==='delivery_unknown'?'İşlemin sonucu kesinleşmedi; Instagram hesabını kontrol et.':'Instagram işlemi tamamlayamadı. Hesap izinlerini ve medya dosyasını kontrol et.'));
      const actions=el('div');actions.className='social-actions';
      if(row.status==='draft'){
        actions.append(action('Düzenle',async()=>{
          editing=row.id;asset=row.asset_id;form.elements.caption.value=row.caption;form.elements.media_type.value=row.media_type;
          form.elements.ai_generated.checked=row.ai_generated;form.elements.file.value='';form.elements.scheduled_at.value='';
          if(row.scheduled_at){const d=new Date(row.scheduled_at);form.elements.scheduled_at.value=new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);}
          $('#social-editor-title').textContent=`Taslağı düzenle · #${row.id}`;form.elements.caption.focus();
        }));
        actions.append(action(row.approved?'Yayın onaylandı':row.scheduled_at?'Zamanlamayı onayla':'Onayla ve paylaş',async()=>{
          if(!confirm('Bu içerik butikai.app Instagram hesabında yayımlanacak. Görsel/video ve açıklamayı onaylıyor musun?'))return;
          await api(`/posts/${row.id}/approve`,'POST');await loadPosts();
        },!row.asset_id||row.approved||!config?.publishing||!config?.publish_available));
      }
      if(['draft','processing','ready'].includes(row.status))actions.append(action('İptal et',async()=>{
        if(!confirm('Bu içeriğin yayınını iptal etmek istiyor musun?'))return;
        await api(`/posts/${row.id}/cancel`,'POST');await loadPosts();
      }));
      if(row.status==='published'){
        const link=el('a','Instagram’da görüntüle ve düzenle');link.href='https://www.instagram.com/butikai.app/';link.target='_blank';link.rel='noopener noreferrer';actions.append(link);
      }
      if(['unknown','creating','publishing'].includes(row.status))body.append(el('small','Tekrar paylaşmadan önce Instagram hesabını kontrol et.'));
      body.append(actions);card.append(visual,body);posts.append(card);
    }
  }
  async function loadPosts(){const own=generation;const rows=await api('/posts');if(active&&own===generation)render(rows);}
  async function load(){const own=++generation;try{
    const result=await api('/settings');if(!active||own!==generation)return;config=result;
    for(const key of ['dm_auto','publishing'])settingsForm.elements[key].checked=!!result[key];
    settingsForm.elements.daily_dm_limit.value=result.daily_dm_limit;settingsForm.elements.brand_context.value=result.brand_context;
    note.textContent=result.connected?`Instagram bağlı · AI yanıtları ${result.dm_auto&&result.dm_available?'açık':'kapalı'} · İçerik yayını ${result.publishing&&result.publish_available?'açık':'kapalı'}`:'Instagram bağlantısı bekleniyor.';
    await loadPosts();
  }catch(error){if(active&&own===generation)note.textContent=error.message;}}
  form.addEventListener('submit',async(event)=>{
    event.preventDefault();const button=form.querySelector('[type=submit]');button.disabled=true;
    try{
      const file=form.elements.file.files[0];
      if(file){const response=await fetch('/api/social/assets',{method:'POST',headers:{'Content-Type':file.type},body:file});
        const value=await response.json();if(!response.ok)throw new Error(typeof value.detail==='string'?value.detail:'Medya yüklenemedi');asset=value.id;}
      const scheduled=form.elements.scheduled_at.value;
      const payload={asset_id:asset,caption:form.elements.caption.value,media_type:form.elements.media_type.value,
        ai_generated:form.elements.ai_generated.checked,scheduled_at:scheduled?new Date(scheduled).toISOString():null};
      await api(editing?`/posts/${editing}`:'/posts',editing?'PATCH':'POST',payload);
      reset();await loadPosts();note.textContent='Taslak kaydedildi. Paylaşmak için içeriği onayla.';
    }catch(error){note.textContent=error.message;}finally{button.disabled=false;}
  });
  settingsForm.addEventListener('submit',async(event)=>{event.preventDefault();const button=settingsForm.querySelector('button');button.disabled=true;
    try{await api('/settings','PUT',{dm_auto:settingsForm.elements.dm_auto.checked,publishing:settingsForm.elements.publishing.checked,
      daily_dm_limit:Number(settingsForm.elements.daily_dm_limit.value),brand_context:settingsForm.elements.brand_context.value});await load();}
    catch(error){note.textContent=error.message;}finally{button.disabled=false;}});
  $('#social-new').addEventListener('click',reset);$('#social-refresh').addEventListener('click',load);
  $('#social-plan').addEventListener('click',async()=>{const button=$('#social-plan');button.disabled=true;try{
    const result=await api('/content-plan','POST');note.textContent=`Atlas içerik planı #${result.goal_id} oluşturuldu. Sonucu Komuta bölümünden takip edebilirsin.`;
  }catch(error){note.textContent=error.message;}finally{button.disabled=false;}});
  $('#social-history-refresh').addEventListener('click',async()=>{const own=generation;try{
    const rows=await api('/history');if(!active||own!==generation)return;
    const root=$('#social-history');root.replaceChildren();if(!rows.length)root.append(el('p','Bu hesapta henüz gönderi bulunamadı.'));
    for(const row of rows){const card=el('article');card.append(el('h3',row.media_type),el('p',row.caption));
      if(row.permalink){const link=el('a','Instagram’da aç');link.href=row.permalink;link.target='_blank';link.rel='noopener noreferrer';card.append(link);}root.append(card);}
  }catch(error){note.textContent=error.message;}});
  document.addEventListener('hq:organization',()=>{active=true;load();clearInterval(timer);timer=setInterval(()=>{
    if(active&&location.hash==='#sosyal')loadPosts().catch(error=>{note.textContent=error.message;});},15000);});
  document.addEventListener('hq:logout',()=>{active=false;generation++;clearInterval(timer);timer=null;posts.replaceChildren();$('#social-history').replaceChildren();note.textContent='';reset();config=null;});
})();
