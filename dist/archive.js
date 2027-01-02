"use strict";
const libraryPost=(path,body)=>api(path,{method:'POST',body:JSON.stringify(body)});
const storageWords={
  "en": "Storage access|Read only|Read and write|Advanced|Upload audio|Add torrents|Manage own downloads|Move to trash|Restore|Delete permanently|Permissions|Save permissions|Restart Sonic Archive to apply. Permanent deletion affects the shared trash.|Upload folder|Torrent folder|RPC port|Local or SSH tunnel|Check the folder, write access and Transmission RPC.|Saved",
  "pl": "Dostęp do biblioteki|Tylko odczyt|Odczyt i zapis|Zaawansowane|Prześlij audio|Dodawaj torrenty|Zarządzaj własnymi pobraniami|Przenieś do kosza|Przywróć|Usuń trwale|Uprawnienia|Zapisz uprawnienia|Uruchom Sonic Archive ponownie. Trwałe usuwanie dotyczy wspólnego kosza.|Folder przesyłania|Folder torrentów|Port RPC|Lokalnie lub tunel SSH|Sprawdź katalog, zapis i RPC Transmission.|Zapisano",
  "ru": "Доступ к хранилищу|Только чтение|Чтение и запись|Расширенный|Загружать аудио|Добавлять торренты|Управлять своими загрузками|Перемещать в корзину|Восстанавливать|Удалять навсегда|Права пользователя|Сохранить права|Для применения перезапустите Sonic Archive. Удаление навсегда затрагивает общую корзину.|Папка загрузок|Папка торрентов|Порт RPC|Локально или туннель SSH|Проверьте каталог, право записи и RPC Transmission.|Сохранено",
  "uk": "Доступ до сховища|Лише читання|Читання й запис|Розширений|Завантажувати аудіо|Додавати торенти|Керувати власними завантаженнями|Переміщати до кошика|Відновлювати|Видаляти назавжди|Права користувача|Зберегти права|Перезапустіть Sonic Archive для застосування. Остаточне видалення стосується спільного кошика.|Папка завантажень|Папка торентів|Порт RPC|Локально або тунель SSH|Перевірте каталог, дозвіл на запис і RPC Transmission.|Збережено"
};
const storageText=i=>(storageWords[language]||storageWords.en).split('|')[i];
const storageKeys=['upload','torrent','manage','trash','restore','purge'];
function rightBoxes(values=[]){return storageKeys.map((k,i)=>`<label><input type="checkbox" data-right="${k}" ${values.includes(k)?'checked':''}> ${storageText(i+4)}</label>`).join('')}
const selectedRights=root=>Array.from(root.querySelectorAll('[data-right]:checked'),x=>x.dataset.right);
function accountRights(el,users){
 const ha=document.createElement('button');ha.type='button';ha.id='ha-link';ha.textContent='Home Assistant';ha.className='primary';ha.onclick=()=>haPanel(users).catch(e=>toast(e.message));el.prepend(ha);
 for(const row of el.querySelectorAll('[data-account-role]')){
  const u=users.find(x=>x.id===row.dataset.accountRole);if(!u||u.role==='admin')continue;
  const box=document.createElement('details');box.innerHTML=`<summary>${storageText(10)}</summary><div class="storage-rights">${rightBoxes(u.permissions)}<label><input type="checkbox" data-network ${u.network?'checked':''}> ${haWord(0)}</label></div><p>${storageText(12)}</p><button class="secondary" type="button">${storageText(11)}</button>`;
  row.closest('.management-row').after(box);
  box.querySelector('button').onclick=async()=>{const permissions=selectedRights(box);if(permissions.includes('purge')&&!confirm(storageText(9)+'? '+storageText(12)))return;
   try{await libraryPost('/accounts',{action:'permissions',id:u.id,permissions,network:box.querySelector('[data-network]').checked});toast(storageText(18));await loadAccounts()}catch(e){toast(e.message)}};
 }
}
function storagePanel(box,data){
 const L=({ru:'Управление хранилищами|Музыка|Аудиокниги|Загрузки|Торренты|Чтение|Запись без индексации|Чтение и запись|Создать|Добавить|Проверить|В терминале сервера из папки установки выполните команду. Сверьте пути, введите APPLY и после перезапуска войдите снова.|Дополнительные настройки и источники|Укажите четыре разные абсолютные папки без вложения. Для загрузок и торрентов нужны чтение и запись.|Не проверено|Готово|Проверьте путь, доступ и применение команды|Промежуточные файлы браузера|Промежуточные файлы Transmission|Путь на сервере',
 uk:'Керування сховищами|Музика|Аудіокниги|Завантаження|Торенти|Читання|Запис без індексації|Читання і запис|Створити|Додати|Перевірити|У каталозі встановлення на сервері виконайте команду, звірте шляхи, введіть APPLY та увійдіть знову.|Додаткові параметри та джерела|Вкажіть чотири окремі абсолютні шляхи. Завантаження й торенти потребують читання та запису.|Не перевірено|Готово|Перевірте доступ і команду|Тимчасові файли браузера|Тимчасові файли Transmission|Шлях на сервері',
 pl:'Zarządzanie pamięcią|Muzyka|Audiobooki|Przesyłanie|Torrenty|Odczyt|Zapis bez indeksowania|Odczyt i zapis|Utwórz|Dodaj|Sprawdź|Uruchom w katalogu instalacji na serwerze, sprawdź ścieżki, wpisz APPLY i zaloguj się ponownie.|Ustawienia zaawansowane i źródła|Podaj cztery rozłączne ścieżki bezwzględne. Transfery wymagają odczytu i zapisu.|Nie sprawdzono|Gotowe|Sprawdź uprawnienia i polecenie|Pliki tymczasowe przeglądarki|Pliki tymczasowe Transmission|Ścieżka na serwerze'}[language]||'Storage management|Music|Audiobooks|Uploads|Torrents|Read|Write without indexing|Read and write|Create|Add|Check|Run from the installation directory on the server. Review paths, type APPLY and sign in after restart.|Advanced settings and sources|Use four separate absolute paths. Uploads and torrents require read and write.|Not checked|Ready|Check permissions and command|Browser staging|Transmission staging|Server path').split('|');
 const old=document.createElement('details');old.innerHTML=`<summary>${L[12]}</summary>`;old.append(...Array.from(box.childNodes));box.append(old);
 const panel=document.createElement('section');panel.id='storage-plan';box.prepend(panel);
 panel.innerHTML=`<h3>${L[0]}</h3><p class="subtle">${L[13]}</p>`;
 const rows=['music','books','uploads','downloads'].map((name,i)=>{
 const r=document.createElement('div');r.style.cssText='display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:12px 0;border-bottom:1px solid #8794ab40';
 r.innerHTML=`<div style="flex:1 1 155px"><strong>${L[i+1]}</strong>${i>1?`<br><small>${L[i+15]}</small>`:''}</div><input style="flex:3 1 220px;min-width:0" aria-label="${L[i+1]} — ${L[19]}" placeholder="${L[19]}"><select style="flex:1 1 175px" aria-label="${L[i+1]}">${i<2?`<option value="ro">${L[5]}</option><option value="wo">${L[6]}</option>`:''}<option value="rw">${L[7]}</option></select><label style="display:flex;gap:6px;align-items:center"><input style="width:auto" type="checkbox">${L[8]}</label><output style="min-width:105px" aria-live="polite"></output>`;
 panel.append(r);const [path,create]=r.querySelectorAll('input'),mode=r.querySelector('select'),status=r.querySelector('output');const saved=data.plan?.[i];path.value=saved?.path||'';create.checked=!!saved?.create;mode.value=saved?.mode||'rw';return {status,get:()=>({name,path:path.value.trim().replace(/\/+$/,''),mode:mode.value,create:create.checked})}});
 const actions=document.createElement('div');actions.innerHTML=`<div class="actions"><button type="button" id="plan-save">${L[9]}</button><button type="button" class="secondary" id="plan-check">${L[10]}</button></div><p role="status"></p><div id="plan-command" hidden><p>storage.json · ${L[11]}</p><pre style="overflow:auto;user-select:all">${esc(data.storageCommand)}</pre></div>`;panel.append(actions);
 const message=actions.querySelector('p'),cmd=$('plan-command'),check=$('plan-check'),save=$('plan-save');let rev=0;
 function reset(){rev++;message.textContent='';cmd.hidden=check.disabled=true;rows.forEach(({status})=>{status.style.color='';status.textContent=L[14]})}
 panel.oninput=reset;reset();if(data.plan?.length===4)cmd.hidden=check.disabled=false;
 async function run(test){const n=rev;save.disabled=check.disabled=true;message.textContent='…';try{const result=await libraryPost('/archive',{action:test?'storage-check':'storage-plan',rows:rows.map(x=>x.get())});if(n!==rev)return;message.textContent='';cmd.hidden=false;rows.forEach(({status},i)=>{const ok=result.ok?.[i];status.textContent=result.pending?({ru:'Не применено',uk:'Не застосовано',pl:'Nie zastosowano'}[language]||'Not applied'):!test?L[14]:ok?'✅ '+L[15]:'✗ '+L[16];status.style.color=result.pending?'#edb75c':!test?'':ok?'#48c98a':'#ed9167'})}catch{message.textContent=test?L[16]:L[13];rows.forEach(x=>x.status.textContent=L[14])}finally{save.disabled=false;check.disabled=cmd.hidden}}
 save.onclick=()=>run(false);check.onclick=()=>run(true);
}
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
      const mode=$('storage-mode')?.value||'read';
      if(!data.managed){$('write-settings').hidden=mode==='read';$('store-advanced').hidden=mode!=='advanced';$('store-rpc').hidden=!$('store-tx').checked}
      const opts=(mode==='read'?'ro':'rw')+',nosuid,nodev,noexec'+(smb?',credentials=/etc/sonic-archive.smb,uid=$(id -u),gid=$(id -g)':'');
      $('mount-hint').textContent=addr&&/^[a-zA-Z0-9._:/ \p{L}-]+$/u.test(addr)&&!addr.split('/').includes('..')?
        `sudo mkdir -m 755 ${target} &&\nsudo mount -t ${smb?'cifs':'nfs'} -o ${opts} '${addr}' ${target}`:'';
    }
    function setSource(d){
      kind.value=d.kind||'local';
      const parts=/^(?:\/\/([^/]+)\/|([^:]+):\/)(.+)$/.exec(d.source||'');
      $('archive-host').value=parts?.[1]||parts?.[2]||'';$('archive-share').value=parts?.[3]||'';update();
    }
    const policy=data.policy||{};
    if(!data.managed){
      const area=document.createElement('fieldset');area.id='storage-options';
      area.innerHTML=`<legend>${storageText(0)}</legend><label>${storageText(0)}<select id="storage-mode">${['read','write','advanced'].map((m,i)=>`<option value="${m}">${storageText(i+1)}</option>`).join('')}</select></label>
      <section id="write-settings"><div class="fields"><label>${storageText(13)}<input id="store-imports" maxlength="63" value="${esc(policy.imports||'Uploads')}"></label><label>${storageText(14)}<input id="store-torrents" maxlength="63" value="${esc(policy.torrents||'Torrents')}"></label></div>
      <label class="storage-toggle"><input type="checkbox" id="store-tx" ${policy.transmission?'checked':''}> Transmission · ${storageText(16)}</label>
      <label id="store-rpc">${storageText(15)} <input id="store-port" type="number" min="1024" max="65535" value="${Number(policy.port)||9091}"></label>
      <section id="store-advanced"><div class="storage-rights">${rightBoxes(policy.flags)}</div></section><p>${storageText(12)}</p></section>`;
      $('archive-roots').before(area);$('storage-mode').value=policy.mode||'read';
    }
    function options(){return data.managed?{}:{mode:$('storage-mode').value,flags:selectedRights(form),transmission:$('store-tx').checked,port:Number($('store-port').value),imports:$('store-imports').value,torrents:$('store-torrents').value}}
    setSource(data);form.oninput=update;kind.onchange=update;
    function choices(target,items){
      target.replaceChildren();for(const item of items){
        const b=document.createElement('button');b.type='button';b.className='secondary';b.textContent=item;
        b.onclick=()=>{path.value=item;update();send('browse')};target.append(b);
      }
    }
    choices($('archive-roots'),data.roots);
    if(data.docker){
      const words=({ru:['Применить и перезапустить','Текущие сеансы и воспроизведение прервутся. Продолжить?','Завершите загрузки и сканирование, проверьте папку.','Встроенная библиотека для загрузок'],uk:['Застосувати й перезапустити','Сеанси та відтворення перервуться. Продовжити?','Завершіть завантаження та сканування, перевірте папку.','Вбудована бібліотека для завантажень'],pl:['Zastosuj i uruchom ponownie','Sesje i odtwarzanie zostaną przerwane. Kontynuować?','Zakończ przesyłanie i skanowanie, sprawdź folder.','Wbudowana biblioteka do przesyłania plików']})[language]||['Apply and restart','Sessions and playback will stop. Continue?','Finish uploads and scanning, check folder.','Built-in library for uploads'];
      const b=document.createElement('button');b.type='button';b.id='archive-apply';b.className='secondary';b.textContent=words[0];
      const labels=({ru:['Добавить для чтения','Убрать из каталога'],uk:['Додати для читання','Прибрати з каталогу'],pl:['Dodaj do odczytu','Usuń z katalogu']})[language]||['Add read-only source','Remove from catalog'];
      const S=(({ru:'Назначение|Музыка|Аудиокниги|Добавить источник|Разрешить запись|Файлы|Переместить|В корзину|Восстановить|Удалить навсегда|Папка назначения|Не удалось выполнить операцию|Корзина',pl:'Przeznaczenie|Muzyka|Audiobooki|Dodaj źródło|Zezwól na zapis|Pliki|Przenieś|Do kosza|Przywróć|Usuń na zawsze|Folder docelowy|Operacja nie powiodła się|Kosz',uk:'Призначення|Музика|Аудіокниги|Додати джерело|Дозволити запис|Файли|Перемістити|У кошик|Відновити|Видалити назавжди|Папка призначення|Помилка операції|Кошик'})[language]||'Purpose|Music|Audiobooks|Add source|Enable writing|Files|Move|Trash|Restore|Delete permanently|Destination folder|Operation failed|Trash').split('|');
      const area=document.createElement('fieldset');area.id='additional-storage';area.innerHTML=`<legend>${S[0]}</legend><select id="media-kind"><option value="music">${S[1]}</option><option value="books">${S[2]}</option></select><label class="storage-toggle"><input type="checkbox" id="media-write">${S[4]}</label>`;form.append(area);
      async function manage(row){
        const apiFile=(operation,more={})=>libraryPost('/archive',{action:'location-files',operation,location:row.id,...more});
        try{const items=await apiFile('list');const opts=rows=>rows.map(x=>`<option value="${esc(x.id)}">${esc(x.path)}</option>`).join('');
          dialog(S[5]+' · '+esc(row.path),`<select id="extra-track">${opts(items.entries)}</select><label>${S[10]}<input id="extra-dir" placeholder="Artist/Album"></label><button data-loc="move">${S[6]}</button> <button data-loc="trash">${S[7]}</button><h4>${S[12]}</h4><select id="extra-bin">${opts(items.trash)}</select><button data-loc="restore">${S[8]}</button> <button data-loc="purge">${S[9]}</button>`);
          $('dialog').querySelectorAll('[data-loc]').forEach(x=>x.onclick=async()=>{const op=x.dataset.loc,src=$(['move','trash'].includes(op)?'extra-track':'extra-bin');if(!src.value||!confirm(x.textContent+' — '+src.selectedOptions[0].textContent))return;
            try{const r=await apiFile(op,{id:src.value,destination:$('extra-dir').value,confirm:true});let status;do{await new Promise(r=>setTimeout(r,700));status=await apiFile('job',{job:r.job})}while(!status.done);if(!status.results[0].ok)throw Error();close();toast('✓')}catch{toast(S[11])}})
        }catch{toast(S[11])}
      }
      function extra(op,label,value){const x=document.createElement('button');x.type='button';x.className='secondary';x.textContent=label;x.dataset.extra=op;x.onclick=async()=>{if(!confirm(label+' — '+(value||path.value)))return;try{await libraryPost('/archive',{action:op,media:$('media-kind').value,writable:$('media-write').checked,path:value||path.value,kind:kind.value,source:kind.value==='local'?'':source()});await archivePanel()}catch{result.textContent=words[2]}};area.append(x)}
      const ownerWords=(({ru:'Новая папка сервера|Путь на хосте|Загрузки Transmission (пустой каталог)|Запросить доступ|Подтвердите на сервере в папке установки. Код запроса',uk:'Нова папка сервера|Шлях на хості|Завантаження Transmission (порожня папка)|Запитати доступ|Підтвердьте на сервері в папці встановлення. Код',pl:'Nowy folder serwera|Ścieżka na hoście|Transmission (pusty folder)|Poproś o dostęp|Potwierdź na serwerze w folderze instalacji. Kod'})[language]||'New server folder|Host path|Transmission staging (empty directory)|Request access|Confirm on server in the installation directory. Request ID').split('|');
      const grant=document.createElement('details');grant.innerHTML=`<summary>${ownerWords[0]}</summary><label>${ownerWords[1]}<input id="grant-path" placeholder="/mnt/storage/Media"></label><label><input type="checkbox" id="grant-create">${({ru:'Создать новую папку после подтверждения',uk:'Створити нову папку після підтвердження',pl:'Utwórz nowy folder po zatwierdzeniu'})[language]||'Create a new folder after approval'}</label><select id="grant-role"><option value="ro">${storageText(1)}</option><option value="rw">${storageText(2)}</option><option value="staging">${ownerWords[2]}</option></select><button type="button" class="secondary" id="grant-request">${ownerWords[3]}</button><p id="grant-status"></p>`;form.append(grant);
      $('grant-request').onclick=async()=>{const v=$('grant-role').value;try{const r=await libraryPost('/archive',{action:'request-root',create:$('grant-create').checked,path:$('grant-path').value,mode:v==='ro'?'ro':'rw',role:v==='staging'?'staging':'media'});$('grant-status').textContent=ownerWords[4]+': '+r.ticket+' · python3 grant.py sonic-archive-docker '+r.ticket}catch{$('grant-status').textContent=S[11]}};
      extra('attach',S[3]);for(const row of data.locations||[]){const info=document.createElement('p');info.textContent=(row.media==='books'?S[2]:S[1])+' · '+row.path+' · '+(row.writable?'RW':'RO');area.append(info);if(row.writable){const btn=document.createElement('button');btn.type='button';btn.className='secondary';btn.textContent=S[5];btn.onclick=()=>manage(row);area.append(btn)}extra('detach',labels[1]+' '+row.path,row.path)}
      $('archive-reset').after(b);b.onclick=async()=>{if(!confirm(words[1]))return;b.disabled=true;try{await libraryPost('/archive',{action:'apply'});setTimeout(()=>location.reload(),5000)}catch{result.textContent=words[2];b.disabled=false}};
      const hint=document.createElement('p');hint.textContent=words[3]+': /media/library';$('archive-roots').before(hint);
    }
    async function send(action){
      const change=action==='save'||action==='reset';
      if(change&&!confirm(ui('archiveNote')+(data.managed?' '+ui('archiveWarn'):'')))return;
      const value=path.value;save.disabled=true;
      const submitted=JSON.stringify(options());
      try{
        const r=await libraryPost('/archive',{action,policy:options(),path:value,kind:kind.value,source:kind.value==='local'?'':source()});
        if(!box.isConnected||value!==path.value||submitted!==JSON.stringify(options()))return;
        if(action==='browse'){if(data.docker||r.kind!=='local')setSource(r);choices($('archive-folders'),r.folders);return}
        if(action==='reset'){await archivePanel();return}
        if(change){$('archive-pending').textContent=path.value=r.pending;setSource(r)}
        result.textContent=change?ui('archivePending')+': '+r.pending:'✓ '+r.fs+' · '+r.path;
        result.dataset.ok=change?'saved':'yes';save.disabled=change;
      }catch{result.dataset.ok='no';result.textContent=storageText(17)}
    }
    for(const action of ['check','browse','reset'])$('archive-'+action).onclick=()=>send(action);
    form.onsubmit=e=>{e.preventDefault();e.stopPropagation();if(!save.disabled)send('save')};
    if(data.docker)storagePanel(box,data);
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
function setupWords(){return ({
 en:['Your first music folder','Use the local folder or select USB / a mounted NAS. Windows: enable Upload, save, restart Sonic and choose Downloads → Files or folder.','Choose folder','Test first track','Scan library','Later','No tracks yet'],
 pl:['Pierwszy folder muzyki','Wybierz folder lokalny, USB lub zamontowany NAS. Windows: włącz przesyłanie, zapisz, uruchom Sonic ponownie i otwórz Pobieranie → pliki lub folder.','Wybierz folder','Odtwórz pierwszy utwór','Skanuj bibliotekę','Później','Brak utworów'],
 uk:['Перша музична папка','Виберіть локальну папку, USB або змонтований NAS. Windows: увімкніть завантаження, збережіть, перезапустіть Sonic і відкрийте Завантаження → файли або папка.','Вибрати папку','Прослухати перший трек','Сканувати','Пізніше','Треків поки немає'],
 ru:['Первая папка с музыкой','Выберите локальную папку, USB или смонтированный NAS. С Windows: разрешите загрузку, сохраните, перезапустите Sonic и откройте Загрузки → файлы или папка.','Выбрать папку','Проверить воспроизведение','Сканировать','Позже','Треков пока нет']
})[language]}
function libraryTest(){
 const box=$('archive-panel');if(!box)return;
 const words=setupWords(),div=document.createElement('div');div.className='actions';div.innerHTML=`<button id="easy-scan">${words[4]}</button><button id="easy-play">${words[3]}</button>`;box.before(div);
 div.firstChild.onclick=()=>refresh(true);div.lastChild.onclick=()=>tracks.length?play(tracks[0].id,[tracks[0].id]):toast(words[6]);
}
function firstLibrary(){
 const d=$('dialog'),w=setupWords(),seen=key+'setup:'+scope;
 d.innerHTML=`<h2>${w[0]}</h2><p>${w[1]}</p><div class="actions"><button class="primary" id="easy-folder">${w[2]}</button><button id="easy-check">${w[3]}</button><button id="easy-later">${w[5]}</button></div>`;
 $('easy-folder').onclick=()=>{localStorage.setItem(seen,'1');close();navigate('settings')};
 $('easy-check').onclick=()=>{if(!tracks.length){$('easy-folder').click();toast(w[6]);return}localStorage.setItem(seen,'1');close();play(tracks[0].id,[tracks[0].id])};
 $('easy-later').onclick=()=>{localStorage.setItem(seen,'1');close()};d.showModal();
}
// HA025
function haWord(i){const words={
 ru:'Воспроизведение на сетевых устройствах и через API|Выберите обычного пользователя с правом сетевого воспроизведения. После сохранения прав ему нужно войти заново.|Создать токен и включить API|Без срока действия|Отозвать|Скопируйте токен сейчас — повторно он не отображается.|Действует до|Последнее использование|Только для доверенной сети: HTTP не шифрует ключ.|дней|Пользователь|ТВ|История|Избранное|Плейлисты|Аудиокниги|Обложки|Без срока действия: храните ключ как пароль. Продолжить?',
 en:'Network and API playback|Choose a regular user with network playback enabled. Sign in again after rights change.|Create token and enable API|No expiry|Revoke|Copy the token now. It will not be shown again.|Expires|Last used|Trusted networks only: HTTP does not encrypt the key.|days|User|TV|History|Favorites|Playlists|Audiobooks|Covers|No expiry: protect the key like a password. Continue?',
 uk:'Відтворення на мережевих пристроях і через API|Оберіть користувача з правом мережевого відтворення. Після зміни прав увійдіть знову.|Створити токен і ввімкнути API|Безстроково|Відкликати|Скопіюйте токен зараз. Він більше не відображатиметься.|Діє до|Останнє використання|Лише для довірених мереж: HTTP не шифрує ключ.|днів|Користувач|ТБ|Історія|Уподобання|Списки|Аудіокниги|Обкладинки|Безстроково: бережіть ключ як пароль. Продовжити?',
 pl:'Odtwarzanie sieciowe i przez API|Wybierz użytkownika z prawem odtwarzania sieciowego. Po zmianie uprawnień zaloguj się ponownie.|Utwórz token i włącz API|Bezterminowo|Unieważnij|Skopiuj token teraz. Nie pojawi się ponownie.|Ważny do|Ostatnie użycie|Tylko zaufana sieć: HTTP nie szyfruje klucza.|dni|Użytkownik|TV|Historia|Ulubione|Listy|Audiobooki|Okładki|Bezterminowo: chroń klucz jak hasło. Kontynuować?'};return (words[language]||words.en).split('|')[i]}
async function haPanel(users){
 const {items}=await libraryPost('/ha-access',{action:'list'}),w=haWord;
 const help=({ru:['Нет подходящего пользователя. Ключи Home Assistant не выдаются администратору. Создайте обычного пользователя и в его правах включите сетевое воспроизведение. После смены временного пароля откройте это окно снова.','Создать пользователя','К правам пользователей'],en:['No eligible user. Admin accounts cannot issue a key for themselves. Create a regular user and enable network playback in their permissions. Change any temporary password, then reopen this panel.','Create user','User permissions'],uk:['Немає відповідного користувача. Створіть звичайного користувача, дозвольте мережеве відтворення та змініть тимчасовий пароль.','Створити користувача','Права користувачів'],pl:['Brak użytkownika. Utwórz zwykłe konto, włącz odtwarzanie sieciowe i zmień hasło tymczasowe.','Utwórz użytkownika','Uprawnienia użytkowników']})[language]||['Create a regular user and allow network playback.','Create user','Permissions'];
 const choices=users.filter(u=>u.role==='user'&&!u.disabled&&!u.must_change);
 const networkText=({ru:'Разрешить сетевое воспроизведение для выбранного пользователя при создании ключа',uk:'Дозволити мережеве відтворення вибраному користувачеві під час створення ключа',pl:'Zezwól wybranemu użytkownikowi na odtwarzanie sieciowe przy tworzeniu klucza'})[language]||'Enable network playback for this user when creating the key';
 const date=n=>n?new Date(n*1000).toLocaleString():'—';
 const guide=({ru:'Скачать интеграцию|Копировать адрес|Распакуйте ZIP в /config, перезапустите HA и добавьте Sonic Archive в «Устройства и службы». Создайте отдельного пользователя, смените его пароль и разрешите сетевое воспроизведение.|API активен|Ключи не выданы',uk:'Завантажити інтеграцію|Копіювати адресу|Розпакуйте ZIP у /config, перезапустіть HA і додайте Sonic Archive. Створіть користувача, змініть пароль і дозвольте мережеве відтворення.|API активний|Ключів немає',pl:'Pobierz integrację|Kopiuj adres|Rozpakuj ZIP do /config, uruchom HA ponownie i dodaj Sonic Archive. Utwórz użytkownika, zmień hasło i włącz odtwarzanie sieciowe.|API aktywne|Brak kluczy'}[language]||'Download integration|Copy address|Extract ZIP into /config, restart HA and add Sonic Archive. Create a user, change their password and allow network playback.|API active|No keys issued').split('|');
 dialog('Home Assistant',`<p>${items.length?guide[3]:guide[4]}</p><a href="/ha-component.zip" download>${guide[0]} · 0.2.7</a> · <a target="_blank" rel="noopener noreferrer" href="https://my.home-assistant.io/redirect/hacs_repository/?owner=Oleksandr50&repository=sonic-archive&category=integration">HACS</a><p>${guide[2]}</p><input id="ha-address" style="width:100%;box-sizing:border-box" readonly value="${esc(location.origin)}"><button type="button" id="copy-address">${guide[1]}</button><p>${w(1)}</p>${location.protocol==='http:'?`<p>${w(8)}</p>`:''}
 ${!choices.length?`<section class="panel"><p>${help[0]}</p><button class="primary" id="ha-add-user">${help[1]}</button> <button id="ha-rights">${help[2]}</button></section>`:''}
 ${choices.length?`<label>${w(10)}<select id="ha-user">${choices.map(u=>`<option value="${esc(u.id)}">${esc(u.login)}</option>`).join('')}</select></label>
 <div id="ha-network-row"><label><input id="ha-network" type="checkbox"> ${networkText}</label></div>
 <select id="ha-days">${[30,90,365,0].map(n=>`<option value="${n}" ${n===90?'selected':''}>${n?n+' '+w(9):w(3)}</option>`).join('')}</select>
 <div class="storage-rights">${['visualize','history','favorites','playlists','audiobooks','covers'].map((k,i)=>`<label><input type="checkbox" data-scope="${k}" ${[0,3,4,5].includes(i)?'checked':''}> ${w(11+i)}</label>`).join('')}</div><button class="primary" id="ha-create">${w(2)}</button>`:''}
 ${items.map(x=>`<section class="panel"><b>${esc(users.find(u=>u.id===x.uid)?.login||'—')}</b> · ${esc(x.id)}<p>${esc(x.scopes.join(', '))}</p><p>${w(6)}: ${x.expires?date(x.expires):w(3)} · ${w(7)}: ${date(x.last)}</p><button data-revoke="${esc(x.id)}">${w(4)}</button></section>`).join('')}`);
 if($('ha-add-user')){$('ha-add-user').onclick=()=>{close();newAccount()};$('ha-rights').onclick=()=>{close();$('ha-link')?.scrollIntoView({block:'start'})}}
 $('copy-address').onclick=()=>copyField($('ha-address'));
 if($('ha-user')){
   const sync=()=>{const u=choices.find(x=>x.id===$('ha-user').value);$('ha-network-row').hidden=!!u.network;$('ha-create').disabled=!u.network&&!$('ha-network').checked};
   $('ha-user').onchange=()=>{$('ha-network').checked=false;sync()};$('ha-network').onchange=sync;sync();
 }
 if($('ha-create'))$('ha-create').onclick=async e=>{
  const btn=e.currentTarget,days=Number($('ha-days').value);if(!days&&!confirm(w(17)))return;
  btn.disabled=true;
  try{const scopes=['library','stream',...Array.from($('dialog').querySelectorAll('[data-scope]:checked'),x=>x.dataset.scope)];
   const u=choices.find(x=>x.id===$('ha-user').value);
   if(!u.network){if(!$('ha-network').checked)return;await libraryPost('/accounts',{action:'permissions',id:u.id,permissions:u.permissions||[],network:true});u.network=true;}
   const r=await libraryPost('/ha-access',{action:'issue',uid:u.id,days,scopes});
   dialog('Home Assistant',`<p>${w(5)}</p><p>URL: ${esc(location.origin)}</p><p>ID: ${esc(r.id)}</p><textarea id="ha-once" readonly rows="3" style="width:100%"></textarea>`);
   const field=$('ha-once');field.value=r.token;field.onclick=()=>field.select();$('dialog').addEventListener('close',()=>field.value='',{once:true});
  }catch(err){toast(err.message)}finally{btn.disabled=false}
 };
 for(const b of $('dialog').querySelectorAll('[data-revoke]'))b.onclick=async()=>{if(confirm(w(4)+'?'))try{await libraryPost('/ha-access',{action:'revoke',id:b.dataset.revoke});await haPanel(users)}catch(e){toast(e.message)}};
}