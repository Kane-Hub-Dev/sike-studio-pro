(() => {
 const S=window.Sike,$=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 let requestKey='';
 function newKey(){return Array.from(crypto.getRandomValues(new Uint8Array(18)),b=>b.toString(16).padStart(2,'0')).join('')}
 async function load(){
  $('#uploadScopeWrap').hidden=S.me.role!=='admin';
  const select=$('#uploadProject'),value=select.value;select.innerHTML='<option value="">No project</option>'+S.work.projects.map(p=>'<option value="'+esc(p.id)+'">'+esc(p.title)+'</option>').join('');select.value=value;
  const all=S.me.role==='admin'&&$('#uploadAll').checked;const data=await S.api('uploads'+(all?'?scope=all':''));
  $('#uploadList').innerHTML=data.items.length?data.items.map(i=>'<article class="agenda-card"><h3>'+esc(i.filename)+'</h3><p>'+esc(i.media_type)+' · '+Math.ceil(i.size/1024)+' KiB · '+esc(new Date(i.created*1000).toLocaleString())+'</p><div class="agenda-actions"><a class="btn ghost sm" href="/api/uploads/'+encodeURIComponent(i.id)+'/download" download>Download ↓</a>'+(['image/png','image/jpeg'].includes(i.media_type)?'<button type="button" class="btn ghost sm" data-upload-preview="'+esc(i.id)+'">Preview</button>':'')+'</div><div id="preview-'+esc(i.id)+'"></div></article>').join(''):'<p>No workspace files yet.</p>';
  const selected=new URL(location.href).searchParams.get('upload');if(selected&&S.me.role==='admin'&&!all){$('#uploadAll').checked=true;return load()}
  if(selected){const card=document.getElementById('preview-'+selected);if(card)card.scrollIntoView({block:'center'});}
 }
 const attempt=fn=>fn().catch(e=>S.toast(e.message));
 window.addEventListener('sike:page',e=>{if(e.detail.page==='files')attempt(load)});
 $('#uploadAll').onchange=()=>attempt(load);
 $('#uploadFile').onchange=()=>{requestKey=newKey()};
 $('#uploadForm').onsubmit=e=>{e.preventDefault();attempt(async()=>{const file=$('#uploadFile').files[0];if(!file)return;if(!requestKey)requestKey=newKey();const query=new URLSearchParams({filename:file.name});if($('#uploadProject').value)query.set('project_id',$('#uploadProject').value);$('#uploadSubmit').disabled=true;try{const r=await fetch('/api/uploads?'+query,{method:'POST',credentials:'same-origin',headers:{'Content-Type':file.type||'application/octet-stream','X-CSRF-Token':S.me.csrf,'Idempotency-Key':requestKey},body:file});const data=await r.json();if(!r.ok)throw Error(data.detail||'Upload failed');$('#uploadMessage').textContent='File uploaded.';$('#uploadForm').reset();requestKey='';await load()}finally{$('#uploadSubmit').disabled=false}})};
 $('#uploadList').onclick=e=>{const b=e.target.closest('[data-upload-preview]');if(!b)return;const host=document.getElementById('preview-'+b.dataset.uploadPreview);host.replaceChildren();const image=document.createElement('img');image.src='/api/uploads/'+encodeURIComponent(b.dataset.uploadPreview)+'/preview';image.alt='Private upload preview';image.className='upload-preview';host.append(image)};
})();
