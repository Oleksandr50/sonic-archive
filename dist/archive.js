"use strict";
const libraryPost=(path,body)=>api(path,{method:'POST',body:JSON.stringify(body)});
async function archivePanel(){
  const box=$('archive-panel');if(!box)return;
  try{
    const data=await api('/archive');if(!box.isConnected)return;
    box.innerHTML=`<h3>${ui('archiveTitle')}</h3>
      <p>${ui('active')}: <code>${esc(data.path)}</code></p>
      <p>${ui('archivePending')}: <code id="archive-pending">${esc(data.pending)}</code></p>
      <form id="archive-form"><div class="fields"><label>${ui('archiveType')}<select id="archive-kind">
      <option value="local">${ui('archiveLocal')}</option><option value="smb">SMB / CIFS</option><option value="nfs">NFS</option></select></label></div>
      <section id="archive-nas" hidden><div class="fields"><label>${ui('archiveHost')}<input id="archive-host" placeholder="nas.local"></label>
      <label>${ui('archiveShare')}<input id="archive-share" placeholder="Music"></label></div>
      <p>${ui('archiveHint')}</p><details><summary>${ui('mountGuide')}</summary><p>${ui('mountNote')}</p><pre id="mount-hint"></pre></details></section>
      <div class="fields"><label>${ui('archivePath')}<input id="archive-path" required value="${esc(data.pending)}"></label></div>
      <div class="actions" id="archive-roots"></div><div class="actions" id="archive-folders"></div>
      <p>${ui('archiveNote')}</p>${data.managed?'<p>'+ui('archiveWarn')+'</p>':''}
      <div class="actions"><button type="button" class="secondary" id="archive-browse">${ui('archiveBrowse')}</button>
      <button type="button" class="secondary" id="archive-check">${ui('archiveCheck')}</button>
      <button type="submit" class="primary" disabled id="archive-save">${ui('archiveSave')}</button>
      <button type="button" class="secondary" id="archive-reset">${ui('archiveReset')}</button></div>
      <p role="status" id="archive-result"></p></form>`;
    const form=$('archive-form'),path=$('archive-path'),kind=$('archive-kind'),save=$('archive-save'),result=$('archive-result');
    const source=()=>{
      const host=$('archive-host').value.trim(),share=$('archive-share').value.trim().replace(/^\/+/, '');
      if(!/^[a-zA-Z0-9][a-zA-Z0-9.-]*$/.test(host)||!share||/[@\\]/.test(share))return '';
      return kind.value==='smb'?'//'+host+'/'+share:host+':/'+share;
    };
    function update(){
      save.disabled=true;result.textContent='';result.dataset.ok='';
      $('archive-nas').hidden=kind.value==='local';const addr=source();
      const smb=kind.value==='smb',target='/mnt/sonic-music';
      const opts='ro,nosuid,nodev,noexec'+(smb?',credentials=/etc/sonic-archive.smb,uid=$(id -u),gid=$(id -g)':'');
      $('mount-hint').textContent=addr&&/^[a-zA-Z0-9._:/ \p{L}-]+$/u.test(addr)&&!addr.split('/').includes('..')?
        `sudo mkdir -m 755 ${target} &&\nsudo mount -t ${smb?'cifs':'nfs'} -o ${opts} '${addr}' ${target}`:'';
    }
    function setSource(d){
      kind.value=d.kind||'local';
      const parts=/^(?:\/\/([^/]+)\/|([^:]+):\/)(.+)$/.exec(d.source||'');
      $('archive-host').value=parts?.[1]||parts?.[2]||'';$('archive-share').value=parts?.[3]||'';update();
    }
    setSource(data);form.oninput=update;kind.onchange=update;
    function choices(target,items){
      target.replaceChildren();for(const item of items){
        const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=item;
        b.onclick=()=>{path.value=item;update();send('browse')};target.append(b);
      }
    }
    choices($('archive-roots'),data.roots);
    async function send(action){
      const change=action==='save'||action==='reset';
      if(change&&!confirm(ui('archiveNote')+(data.managed?' '+ui('archiveWarn'):'')))return;
      const value=path.value;save.disabled=true;
      try{
        const r=await libraryPost('/archive',{action,path:value,kind:kind.value,source:kind.value==='local'?'':source()});
        if(!box.isConnected||value!==path.value)return;
        if(action==='browse'){if(r.kind!=='local')setSource(r);choices($('archive-folders'),r.folders);return}
        if(change){$('archive-pending').textContent=path.value=r.pending;setSource(r)}
        result.textContent=change?ui('archivePending')+': '+r.pending:'✓ '+r.fs+' · '+r.path;
        result.dataset.ok=change?'saved':'yes';save.disabled=change;
      }catch{result.dataset.ok='no';result.textContent=ui('archiveBad')}
    }
    for(const action of ['check','browse','reset'])$('archive-'+action).onclick=()=>send(action);
    form.onsubmit=e=>{e.preventDefault();e.stopPropagation();if(!save.disabled)send('save')};
  }catch{box.hidden=true}
}
let artwork={album:{},folder:{},playlist:{}};
const artCache=new Map();
function clearArt(){
  for(const url of artCache.values())URL.revokeObjectURL(url);
  artCache.clear();artwork={album:{},folder:{},playlist:{}};
}
function artImage(kind,id){
  const digest=artwork[kind]?.[id];
  if(!/^[a-f0-9]{64}$/.test(digest))return '';
  return `<img class="cover custom-art" alt="${esc(ui('artTab'))}" data-art="${digest}">`;
}
const artObserver=new IntersectionObserver(entries=>{
  for(const entry of entries)if(entry.isIntersecting){artObserver.unobserve(entry.target);loadImage(entry.target)}
});
async function loadImage(img){
  const id=img.dataset.art,owner=session;
  if(!owner||!id)return;
  try{
    if(!artCache.has(id)){
      const r=await fetch('/artwork/'+id,{headers:{Authorization:'Bearer '+owner},cache:'no-store',redirect:'error'});
      if(!r.ok)return;
      const blob=await r.blob();if(!img.isConnected||session!==owner||img.dataset.art!==id)return;
      if(!artCache.has(id))artCache.set(id,URL.createObjectURL(blob));
      if(artCache.size>80){const old=artCache.keys().next().value;URL.revokeObjectURL(artCache.get(old));artCache.delete(old)}
    }
    img.src=artCache.get(id);
  }catch{/* Artwork is optional. */}
}
function paintArt(){
  artObserver.disconnect();
  for(const img of document.querySelectorAll('img[data-art]:not([src])'))artObserver.observe(img);
}
function artPanel(container,playlistOnly=false){
  const kinds=playlistOnly?['playlist']:['album','folder','playlist'];
  const label=k=>translateUiMessage(labels[{album:'albums',folder:'folders',playlist:'playlists'}[k]]);
  container.innerHTML=`<div class="panel artwork-editor"><h3>${ui('artTab')}</h3><p>${ui('artNote')}</p>
  <div class="fields"><label>${ui('artTarget')}<select id="art-kind">${kinds.map(k=>`<option value="${k}">${esc(label(k))}</option>`).join('')}</select></label>
  <label>${ui('artItem')}<select id="art-item" data-metadata></select></label></div>
  <div class="art-row"><div class="art-stage"><img id="art-preview" alt=""><span aria-hidden="true">♫</span></div><div><label>${ui('artCurrent')}<select id="art-existing" data-metadata></select></label>
  <label>${ui('artUpload')} · JPEG / PNG / WebP ≤ 2 MB<input type="file" accept="image/jpeg,image/png,image/webp" id="art-file"></label></div></div>
  <div class="actions"><button class="primary" id="art-save">${ui('artApply')}</button><button class="secondary" id="art-reset">${ui('artReset')}</button></div><p role="status" id="art-result"></p></div>`;
  const kind=$('art-kind'),item=$('art-item'),file=$('art-file'),existing=$('art-existing'),preview=$('art-preview'),result=$('art-result');
  const titles={album:groups('album',tracks.filter(t=>t.release_id)).map(([id,l])=>{const t=displayTrack(l[0]);return [id,[t.album,t.album_artist||t.artist,t.year||'',!l[0].album?t.folder:''].filter(Boolean).join(' · ')]}),folder:folderData.folders.map(f=>[f.id,f.path||f.label]),playlist:state.lists.map(p=>[p.id,p.name])};
  function show(hash){preview.removeAttribute('src');delete preview.dataset.art;if(hash){preview.dataset.art=hash;loadImage(preview)}}
  function choices(){
    existing.replaceChildren(new Option('—',''));const used=new Set();
    for(const k of Object.keys(titles))for(const [id,name] of titles[k]){
      const digest=artwork[k]?.[id];if(digest&&!used.has(digest)){existing.add(new Option(name,digest));used.add(digest)}
    }
  }
  function select(){
    file.value='';existing.value='';show(artwork[kind.value]?.[item.value]);
    result.textContent='';result.dataset.ok='';$('art-save').disabled=$('art-reset').disabled=!item.value;
  }
  kind.onchange=()=>{item.replaceChildren();for(const [id,name] of titles[kind.value])item.add(new Option(name,id));select()};
  item.onchange=select;existing.onchange=()=>{file.value='';show(existing.value)};
  function read(f){return new Promise((ok,fail)=>{
    if(!f||f.size>2000000||!['image/png','image/jpeg','image/webp'].includes(f.type))return fail();
    const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=fail;reader.readAsDataURL(f);
  })}
  file.onchange=async()=>{
    existing.value='';show(null);const f=file.files[0];
    try{const src=await read(f);if(file.files[0]===f)preview.src=src}catch{result.textContent=ui('artFail')}
  };
  async function save(reset){
    const data={kind:kind.value,id:item.value,action:reset?'reset':existing.value?'choose':'upload'};
    const controls=container.querySelectorAll('input,button,select');for(const c of controls)c.disabled=true;
    try{
      if(data.action==='upload')data.data=(await read(file.files[0])).split(',')[1];
      if(data.action==='choose')data.digest=existing.value;
      if(!container.isConnected)return;
      const owner=session,next=await libraryPost('/artwork',data);if(owner!==session)return;artwork=next;syncPlayer();
      if(!container.isConnected)return;
      choices();select();result.textContent=ui('artDone');result.dataset.ok='yes';
    }catch{result.textContent=ui('artFail');result.dataset.ok='no'}finally{for(const c of controls)c.disabled=false}
  }
  $('art-save').onclick=()=>save(false);$('art-reset').onclick=()=>save(true);choices();kind.onchange();
}

function tvPicker(panel,d){
  const label=document.createElement('label'),select=document.createElement('select'),help=document.createElement('p');
  label.textContent=ui('tvLabel');select.className='tv-mode';
  for(const [key,text] of [['off',ui('tvOff')],['spectrum',ui('tvSpectrum')],['wave',ui('tvWave')],['winter',ui('tvWinter')]])select.add(new Option(text,key));
  select.value=d.visual||'off';help.textContent=ui('tvNote');
  select.onchange=async()=>{
    select.disabled=true;
    try{await libraryPost('/devices',{action:'visual',id:d.id,mode:select.value});await refreshDevices()}
    catch(e){select.value=d.visual||'off';toast(e.message)}
    finally{select.disabled=false}
  };
  label.append(select);panel.append(label,help);
}
