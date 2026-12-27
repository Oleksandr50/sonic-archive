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
// Only the active admin panel owns this queue. Never persist search terms or previews.
function bulkArt(container,albums,live,locked,updated){
  const panel=document.createElement('section');panel.id='bulk-art';panel.className='panel';
  panel.innerHTML=`<h3>${ui('bulkTitle')}</h3><p id="bulk-count"></p>
    <label>${ui('artService')}<select id="bulk-provider"><option value="deezer">Deezer</option><option value="musicbrainz">MusicBrainz / Cover Art Archive</option></select></label>
    <p>${ui('artPrivacy')} ${ui('bulkHint')}</p>
    <div class="actions"><button class="secondary" id="bulk-start"></button><button class="secondary" id="bulk-stop" hidden>${ui('bulkStop')}</button></div>
    <p role="status" id="bulk-progress"></p><div id="bulk-list"></div>
    <div class="actions"><label><input id="bulk-all" type="checkbox">${ui('bulkAll')}</label><button class="primary" id="bulk-save"></button></div>`;
  container.append(panel);
  const single=$('art-single'),provider=$('bulk-provider'),start=$('bulk-start'),stop=$('bulk-stop');
  const all=$('bulk-all'),save=$('bulk-save'),list=$('bulk-list'),status=$('bulk-progress'),count=$('bulk-count');
  let busy=false,stopped=false,pending=[],rows=[],saved=0,found=0,total=0,done=0;
  const missing=()=>albums.filter(([id])=>!artwork.album[id]);
  const candidates=()=>rows.filter(r=>r.image);
  function controls(){
    const matches=candidates(),n=matches.filter(r=>r.box.checked).length;
    count.textContent=formatUi('bulkCount',{count:missing().length});
    start.textContent=ui(pending.length?'bulkNext':'bulkStart');
    single.disabled=provider.disabled=busy;stop.hidden=!busy;stop.disabled=stopped;
    start.disabled=busy||locked();all.disabled=start.disabled||!matches.length;
    all.checked=n>0&&n===matches.length;all.indeterminate=n>0&&n<matches.length;
    save.disabled=start.disabled||!n;save.textContent=formatUi('bulkSave',{count:n});
    for(const r of matches)r.box.disabled=busy;
  }
  function progress(message=''){
    status.textContent=[message,formatUi('bulkStats',{done,total,found,saved})].filter(Boolean).join(' · ');
  }
  function add(id,name,answer){
    const card=document.createElement('label'),box=document.createElement('input');box.type='checkbox';
    const title=document.createElement('span'),note=document.createElement('small');
    title.dataset.metadata='';title.textContent=name;card.append(box,title);
    const row={id,box,note};rows.push(row);
    if(answer.state==='found'&&answer.image){
      const img=new Image();img.alt='';img.loading='lazy';row.image=answer.image;
      img.src='data:image/jpeg;base64,'+row.image;card.append(img);found++;
      box.disabled=true;box.onchange=controls;note.dataset.metadata='';
      note.textContent=[provider.selectedOptions[0].textContent,answer.title].filter(Boolean).join(' · ');
    }else{
      box.hidden=true;box.disabled=true;
      note.textContent=ui(({missing:'artNoMatch',incomplete:'artIncomplete',disabled:'artDisabled',present:'bulkSkip'})[answer.state]||'artUnavailable');
    }
    card.append(note);list.append(card);
  }
  async function current(){
    const snapshot=await libraryPost('/artwork',{action:'status'});
    if(!live()||stopped)return false;
    artwork=snapshot;
    if(snapshot.scanning){progress(ui('artScanning'));return false}
    return true;
  }
  async function search(){
    if(!await current())return;
    if(candidates().length&&!confirm(ui('bulkReplace')))return;
    list.replaceChildren();rows=[];
    if(!pending.length){pending=missing();total=pending.length;done=found=saved=0}
    progress(ui('artSearching'));
    let failures=0,reason='';
    while(pending.length&&rows.length<25&&live()&&!stopped){
      const [id,name]=pending[0];
      let answer={state:'present'};
      if(!artwork.album[id]){
        const body={kind:'album',id,action:'lookup',provider:provider.value,consent:true,missingOnly:true};
        for(let attempt=0;attempt<3;attempt++){
          if(done||attempt)await new Promise(resolve=>setTimeout(resolve,1300));
          if(!live()||stopped)return;
          try{answer=await api('/artwork',{method:'POST',body:JSON.stringify(body),signal:AbortSignal.timeout(38000)})}
          catch{answer={state:'failed'}}
          if(!live()||stopped)return;
          if(answer.state!=='busy')break;
        }
      }
      if(answer.state==='disabled'){reason=ui('artDisabled');pending=[];break}
      if(answer.state==='busy'){reason=ui('artUnavailable');break}
      pending.shift();done++;add(id,name,answer);progress(ui('artSearching'));
      failures=answer.state==='failed'?failures+1:0;
      if(failures>=3){reason=ui('artUnavailable');break}
    }
    progress(reason);
  }
  async function apply(){
    for(const row of candidates().filter(r=>r.box.checked)){
      if(!live()||stopped)return;
      progress(ui('bulkSaving'));
      try{
        if(!await current())return;
        let skipped=!!artwork.album[row.id];
        if(!skipped){
          const body={kind:'album',id:row.id,action:'upload',data:row.image,missingOnly:true};
          const next=await libraryPost('/artwork',body);
          if(!live())return;
          artwork=next;skipped=!!next.skipped;
        }
        if(!skipped)saved++;
        row.image=null;row.box.checked=false;row.box.hidden=true;row.box.disabled=true;
        row.note.textContent=ui(skipped?'bulkSkip':'bulkSaved');progress();
      }catch{row.note.textContent=ui('bulkError');progress(ui('bulkError'));break}
    }
  }
  async function run(task){
    if(busy||locked()||!live())return;
    busy=true;stopped=false;controls();
    try{await task()}catch{if(live())progress(ui('artUnavailable'))}
    finally{
      busy=false;
      if(live()){if(stopped)progress(ui('bulkStopped'));controls();updated()}
    }
  }
  start.onclick=()=>run(search);save.onclick=()=>run(apply);
  stop.onclick=()=>{stopped=true;stop.disabled=true;progress(ui('bulkStopped'))};
  provider.onchange=()=>{pending=[];controls()};
  all.onchange=()=>{for(const r of candidates())r.box.checked=all.checked;controls()};
  controls();return controls;
}

function artPanel(container,playlistOnly=false){
  const kinds=playlistOnly?['playlist']:['album','folder','playlist'];
  const label=k=>translateUiMessage(labels[{album:'albums',folder:'folders',playlist:'playlists'}[k]]);
  container.innerHTML=`<div class="panel artwork-editor"><fieldset id="art-single"><h3>${ui('artTab')}</h3><p>${ui('artNote')}</p>
  ${playlistOnly?'':`<p>${ui('artLocal')}</p><div class="actions"><button class="secondary" id="art-scan">${ui('artScan')}</button><span id="art-progress" role="status"></span></div>`}
  <div class="fields"><label>${ui('artTarget')}<select id="art-kind">${kinds.map(k=>`<option value="${k}">${esc(label(k))}</option>`).join('')}</select></label>
  <label>${ui('artItem')}<select id="art-item" data-metadata></select></label></div>
  <p id="art-source"></p>
  <div class="art-row"><div class="art-stage"><img id="art-preview" alt=""><span aria-hidden="true">♫</span></div><div><label>${ui('artCurrent')}<select id="art-existing" data-metadata></select></label>
  <label>${ui('artUpload')} · JPEG / PNG / WebP ≤ 2 MB<input type="file" accept="image/jpeg,image/png,image/webp" id="art-file"></label></div></div>
  ${playlistOnly?'':`<div id="art-network"><label>${ui('artService')}<select id="art-provider"><option value="deezer">Deezer</option><option value="musicbrainz">MusicBrainz / Cover Art Archive</option></select></label><p>${ui('artPrivacy')}</p><button class="secondary" id="art-lookup">${ui('artOnline')}</button></div>`}
  <div class="actions"><button class="primary" id="art-save">${ui('artApply')}</button><button class="secondary" id="art-reset">${ui('artReset')}</button></div><p role="status" id="art-result"></p></fieldset></div>`;
  const kind=$('art-kind'),item=$('art-item'),file=$('art-file'),existing=$('art-existing'),preview=$('art-preview'),result=$('art-result');
  const titles={album:groups('album',tracks.filter(t=>t.release_id)).map(([id,l])=>{const t=displayTrack(l[0]);return [id,[t.album,t.album_artist||t.artist,t.year||'',!l[0].album?t.folder:''].filter(Boolean).join(' · ')]}),folder:folderData.folders.map(f=>[f.id,f.path||f.label]),playlist:state.lists.map(p=>[p.id,p.name])};
  function show(hash){preview.removeAttribute('src');delete preview.dataset.art;if(hash){preview.dataset.art=hash;loadImage(preview)}}
  function choices(){
    existing.replaceChildren(new Option('—',''));const used=new Set();
    for(const k of Object.keys(titles))for(const [id,name] of titles[k]){
      const digest=artwork[k]?.[id];if(digest&&!used.has(digest)){existing.add(new Option(name,digest));used.add(digest)}
    }
  }
  let remote='',reading=false,bulkControls=()=>{};
  const scan=$('art-scan'),ownerSession=session;
  const live=()=>session===ownerSession && kind.isConnected;
  function source(){
    const key=kind.value,id=item.value;
    const origin=key==='playlist'?'manual':artwork.source?.[key]?.[id];
    $('art-source').textContent=ui(artwork[key]?.[id]?({manual:'artManual',embedded:'artEmbedded',album:'artAlbum',folder:'artFolder'}[origin]||'artManual'):'artMissing');
    if(scan)$('art-network').hidden=kind.value!=='album'||!id;
  }
  function select(){
    remote='';source();
    file.value='';existing.value='';show(artwork[kind.value]?.[item.value]);
    result.textContent='';result.dataset.ok='';$('art-save').disabled=$('art-reset').disabled=!item.value;
  }
  kind.onchange=()=>{item.replaceChildren();for(const [id,name] of titles[kind.value])item.add(new Option(name,id));select()};
  item.onchange=select;existing.onchange=()=>{remote='';file.value='';result.textContent='';show(existing.value||artwork[kind.value]?.[item.value])};
  function read(f){return new Promise((ok,fail)=>{
    if(!f||f.size>2000000||!['image/png','image/jpeg','image/webp'].includes(f.type))return fail();
    const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=fail;reader.readAsDataURL(f);
  })}
  file.onchange=async()=>{
    remote='';result.textContent='';existing.value='';show(null);const f=file.files[0];
    try{const src=await read(f);if(file.files[0]===f)preview.src=src}catch{result.textContent=ui('artFail')}
  };
  async function save(reset){
    result.dataset.ok='';result.textContent='';reading=true;
    const data={kind:kind.value,id:item.value,action:reset?'reset':existing.value?'choose':'upload'};
    const controls=container.querySelectorAll('#art-single :is(input,button,select)');for(const c of controls)c.disabled=true;bulkControls();
    try{
      if(data.action==='upload')data.data=remote||(await read(file.files[0])).split(',')[1];
      if(data.action==='choose')data.digest=existing.value;
      if(!live())return;
      const next=await libraryPost('/artwork',data);if(!live())return;artwork=next;syncPlayer();
      choices();select();result.textContent=ui('artDone');result.dataset.ok='yes';
    }catch{result.textContent=ui('artFail');result.dataset.ok='no'}finally{reading=false;for(const c of controls)c.disabled=false;bulkControls()}
  }
  async function checkLocal(action){
    if(!live() || !scan)return;
    if(reading){setTimeout(()=>checkLocal(action),1700);return}
    const status=$('art-progress');scan.disabled=true;bulkControls();status.textContent=ui('artScanning');
    try{
      const next=await libraryPost('/artwork',{action});
      if(!live())return;
      if(next.scanning){setTimeout(()=>checkLocal('status'),1700);return}
      if(reading){setTimeout(()=>checkLocal('status'),1700);return}
      artwork=next;source();syncPlayer();
      if(!remote&&!file.files.length&&!existing.value){choices();show(artwork[kind.value]?.[item.value])}
      status.textContent=next.errors?ui('artErrors'):ui('artDone');
    }catch{if(live())status.textContent=ui('artFail')}
    if(live()){scan.disabled=false;bulkControls()}
  }
  if(scan){
    bulkControls=bulkArt(container,titles.album,live,()=>reading||scan.disabled,()=>{
      source();syncPlayer();
      if(!remote&&!file.files.length&&!existing.value){choices();show(artwork[kind.value]?.[item.value])}
    });
    scan.onclick=()=>checkLocal('rescan');
    if(artwork.scanning)checkLocal('status');
    $('art-provider').onchange=select;
    $('art-lookup').onclick=async()=>{
      const controls=container.querySelectorAll('#art-single :is(input,button,select)');
      reading=true;for(const c of controls)c.disabled=true;
      bulkControls();result.textContent=ui('artSearching');result.dataset.ok='';
      try{
        const body={kind:'album',id:item.value,action:'lookup',provider:$('art-provider').value,consent:true};
        const answer=await api('/artwork',{method:'POST',body:JSON.stringify(body),signal:AbortSignal.timeout(38000)});
        if(!live())return;
        if(answer.state==='found'&&answer.image){
          show(null);existing.value='';file.value='';remote=answer.image;
          preview.src='data:image/jpeg;base64,'+remote;result.textContent=(answer.title?answer.title+' · ':'')+ui('artFound');
        }else result.textContent=ui(({missing:'artNoMatch',incomplete:'artIncomplete',disabled:'artDisabled'})[answer.state]||'artUnavailable');
      }catch{if(live())result.textContent=ui('artUnavailable')}
      finally{reading=false;for(const c of controls)c.disabled=false;bulkControls()}
    };
  }
  $('art-save').onclick=()=>save(false);$('art-reset').onclick=()=>save(true);choices();kind.onchange();
}

function tvPicker(panel,d){
  const controls=document.createElement('section'),fields=document.createElement('div');
  const preview=document.createElement('img'),help=document.createElement('p');
  controls.className='tv-picker';preview.className='tv-preview';preview.alt='';
  const label=document.createElement('label'),mode=document.createElement('select');
  label.textContent=ui('tvLabel');mode.className='tv-mode';
  const modes=[['off',ui('tvOff')],['spectrum',ui('tvSpectrum')],['retro',ui('tvRetro')],
    ['fluid',ui('tvFluid')],['mandala',ui('tvMandala')],['analog',ui('tvAnalog')],['galaxy',ui('tvGalaxy')]];
  for(const [key,text] of modes){
    if(key==='off'||!d.effects||d.effects.includes(key))mode.add(new Option(text,key));
  }
  label.append(mode);fields.append(label);
  function show(){
    mode.value=d.visual||'off';if(!mode.value)mode.value='off';
    preview.hidden=mode.value==='off';
    if(!preview.hidden)preview.src='/art/'+mode.value+'.jpg';
  }
  mode.onchange=async()=>{
    mode.disabled=true;
    try{
      await libraryPost('/devices',{action:'visual',id:d.id,mode:mode.value});
      d.visual=mode.value;show();await refreshDevices();
    }catch(e){show();toast(e.message)}
    finally{mode.disabled=false}
  };
  show();help.textContent=ui('tvNote');help.className='subtle';
  controls.append(fields,preview);panel.append(controls,help);
}
