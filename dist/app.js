'use strict';
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[char]);
const key='sonic-archive-v2:';
const languages={en:{signIn:'Sign in',login:'Username',password:'Password',title:'Sign in with your account',change:'Change password',newPassword:'New password',changeHint:'Choose a new password to continue.',changed:'Password changed. Please sign in again.',language:'Language'},ru:{signIn:'Войти',login:'Логин',password:'Пароль',title:'Вход по логину и паролю',change:'Сменить пароль',newPassword:'Новый пароль',changeHint:'Чтобы продолжить, задайте новый пароль.',changed:'Пароль изменён. Войдите снова.',language:'Язык'},pl:{signIn:'Zaloguj się',login:'Login',password:'Hasło',title:'Logowanie na konto',change:'Zmień hasło',newPassword:'Nowe hasło',changeHint:'Aby kontynuować, ustaw nowe hasło.',changed:'Hasło zmienione. Zaloguj się ponownie.',language:'Język'},uk:{signIn:'Увійти',login:'Логін',password:'Пароль',title:'Вхід до облікового запису',change:'Змінити пароль',newPassword:'Новий пароль',changeHint:'Щоб продовжити, встановіть новий пароль.',changed:'Пароль змінено. Увійдіть знову.',language:'Мова'}};
let language=localStorage.getItem(key+'language')||'en';if(!languages[language])language='en';document.documentElement.lang=language;
const tr=k=>languages[language][k]||languages.en[k]||k;
function languageSelect(){return '<label>'+tr('language')+'<select id="language-select" translate="no" onchange="setLanguage(this.value)">'+['en','ru','pl','uk'].map(l=>'<option lang="'+l+'" value="'+l+'" '+(l===language?'selected':'')+'>'+({en:'English',ru:'Русский',pl:'Polski',uk:'Українська'})[l]+'</option>').join('')+'</select></label>'}
async function setLanguage(value){if(!languages[value])return;language=value;localStorage.setItem(key+'language',value);document.documentElement.lang=value;if(session){state.language=value;persist();if(personalReady)await pushPersonal()}queueSignature='';render();syncOutputControls();syncPlayer();renderQueueCandidates();renderDevices();translateUI()}
const newListId = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('');
const read = (name, fallback) => {try{return JSON.parse(localStorage.getItem(name)) ?? fallback}catch{return fallback}};
const save = (name,value) => localStorage.setItem(name,JSON.stringify(value));
const seed = [
  ['Neon Horizons','Signal Theory','Synthwave',2024,'neon','Night Drive','Magnetic Coast','Afterimage'],
  ['Blue Hour','Mira Vale','Ambient',2023,'blue','Still Water','Blue Hour','Soft Focus'],
  ['Concrete Bloom','District 84','Electronic',2025,'concrete','Skyline Pulse','Concrete Bloom','Late Platform'],
  ['Golden Static','Tape Gardens','Downtempo',2022,'gold','Sepia Skies','Golden Static','Driftwood'],
  ['After the Rain','Northbound','Ambient',2024,'rain','Low Clouds','Open Fields','After the Rain']
];
const demo = seed.flatMap(([album,artist,genre,year,art,...titles],i) => titles.map((title,j)=>({
  id:art+'-'+j,album,artist,genre:i===0&&j===2?'':genre,year,art,title,folder:genre+'/'+album,track:j+1,duration:34,src:'audio/'+[i,j].join('-')+'.mp3'
})));
const defaultState = () => ({likes:[],history:[],lists:[],edits:{},taste:'',dismissed:[]});
let profiles = read(key+'profiles',['User','Guest']);
let profile = read(key+'profile',profiles[0]);
const settings=Object.freeze({url:location.origin,path:'',mode:'api'});
let session = '', identity = '', scope = '';
let output='phone', remoteState=null, castWait=null;
let favoritePending=new Map(),favoriteBusy=false,favoriteReady=false,favoriteTimer,queueSignature='';
let folderMemory=new Map(),folderTree=false;
let catalogRevision='',catalogBusy=false,catalogArtists=[],catalogReleases=[];
let personalBase={};
let me=null,personalReady=false,personalTimer,personalBusy=false,personalDirty=false,artistFilter='',artistOrder='name';
let folderData={folders:[],tracks:[],admin:false},fileEdit=false,fileSelection=new Map();
let playlistBase=[],playlistReady=false,playlistBusy=false,playlistDirty=false,playlistTimer;
let tracks = demo;
let state = read(key+'user:'+profile,defaultState());
let view = 'home', detail = '', query = '', queue = [], current = '', shuffle = false, repeat = false, indexStatus = '', lastIndex = '';
let playbackRequest = 0;
let listened = 0, recorded = false, prevTime = 0, timer;
const audio = $('audio');
// Do not put Web Audio between the native player and the lock screen.
// A locked WebKit element can echo a write and silently undo it next task.
// Listen for a real change on a silent probe, never on a playing track.
let volumeWritable=false;
function detectVolumeControl(){
  const probe=document.createElement('audio');
  probe.addEventListener('volumechange',()=>{
    if(Math.abs(probe.volume-.375)>.001)return;
    try{
      audio.volume=personalReady?(state.volume??.75):.75;
      volumeWritable=true;
    }catch{volumeWritable=false}
    syncOutputControls();
  },{once:true});
  try{probe.volume=.375}catch{/* Hardware keys only. */}
}
detectVolumeControl();
const hardware=document.createElement('small');hardware.id='hardware-volume';hardware.hidden=true;
$('volume').after(hardware);
let originalQueue=null,remoteVersion=0,modeActions=Promise.resolve(),volumeEditing=false;
function syncOutputControls(){
  const local=output==='phone',modes=local?{shuffle,repeat}:remoteState;
  for(const name of ['shuffle','repeat']){
    const button=$(name),enabled=!inBook()&&modes?.[name]===true;
    button.disabled=inBook()||typeof modes?.[name]!=='boolean';
    button.classList.toggle('on',enabled);button.setAttribute('aria-pressed',String(enabled));
  }
  $('volume').hidden=local&&!volumeWritable;hardware.hidden=!$('volume').hidden;
  hardware.textContent=ui('volumeKeys');
  const muted=local?audio.muted:remoteState?.volume===0;
  $('mute').classList.toggle('on',muted);$('mute').setAttribute('aria-pressed',String(muted));
  if(!volumeEditing)$('volume').value=local?audio.volume:(remoteState?.volume??0)/100;
  window.deck?.update();
}
function phoneVolume(){
  if(output!=='phone')return;
  if(volumeWritable && personalReady && Math.abs(audio.volume-(state.volume??.75))>.0001){state.volume=audio.volume;persist()}
  syncOutputControls();
}
audio.addEventListener('volumechange',phoneVolume);
function mixPhone(first){
  originalQueue??=queue.slice();
  const rest=queue.filter(id=>id!==first);
  for(let i=rest.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[rest[i],rest[j]]=[rest[j],rest[i]]}
  if(queue.includes(first))rest.unshift(first);
  else if(rest.length>1&&rest[0]===current)[rest[0],rest[1]]=[rest[1],rest[0]];
  queue=rest;
}
function setShuffle(enabled){
  if(enabled===shuffle)return;
  shuffle=enabled;
  if(output!=='phone'||inBook())return;
  if(shuffle&&queue.length)mixPhone(current);
  else if(!shuffle&&originalQueue){queue=originalQueue;originalQueue=null}
  renderQueueItems();
}
function toggleMode(name){
  if(output!=='phone'){
    const device=output;
    modeActions=modeActions.then(()=>{
      if(output===device && typeof remoteState?.[name]==='boolean')return remoteAction('mode',{name,value:!remoteState[name]});
    });return;
  }
  if(name==='shuffle')setShuffle(!shuffle);else repeat=!repeat;
  state[name]=name==='shuffle'?shuffle:repeat;syncOutputControls();persist();queueChanged();
  toast(name==='shuffle'?(shuffle?'Перемешивание включено':'Перемешивание выключено'):(repeat?'Повтор включён':'Повтор выключен'));
}
const labels = {get books(){return ui('books')},help:'Помощь',organize:'Упорядочить каталог',devices:'Устройства воспроизведения',downloads:'Загрузки',home:'Обзор',albums:'Альбомы',artists:'Исполнители',folders:'Папки',queue:'Очередь',playlists:'Плейлисты',favorites:'Избранное',history:'История',smart:'AI-подборки',settings:'Источник музыки',profiles:'Профили',search:'Поиск',group:'Каталог',playlist:'Плейлист'};
const navGroups = [
  ['БИБЛИОТЕКА',[['home','⌂'],['albums','▣'],['artists','♧'],['folders','▱'],['books','▤'],['downloads','↓']]],
  ['МОЯ МУЗЫКА',[['queue','♫'],['playlists','☷'],['favorites','♡'],['history','◷'],['smart','✧']]],
  ['НАСТРОЙКИ',[['organize','≋'],['devices','◉'],['settings','⚙'],['profiles','♙'],['help','?']]]
];
function persist(){
  if(settings.mode==='api' && !session) return;
  save(key+'user:'+(settings.mode==='api'?scope:profile),state);
  if(settings.mode==='api'&&personalReady){personalDirty=true;clearTimeout(personalTimer);personalTimer=setTimeout(pushPersonal,350);}
  if(settings.mode==='api'&&playlistReady){playlistDirty=true;save(key+'playlist-pending:'+scope,true);clearTimeout(playlistTimer);playlistTimer=setTimeout(pushPlaylists,350);}
}
function toast(message){
  $('toast').textContent=translateUiMessage(message);
  clearTimeout(timer);
  timer=setTimeout(()=>$('toast').textContent='',3300);
}
// These File references and media URLs never leave the active tab.
const localFiles=new Map(),localMarks=new Map(),localBatches=new Map();
function localCaption(path){
 return localBatches.has(path)?`USB · ${localBatches.get(path)} / ${ui('localSelection')}`:null;
}
let localSerial=0,downloadTarget='music';
let catalogRef,trackMap;
let bookMap=new Map(),bookMarks={},bookShelf={},bookmarkWrite=Promise.resolve(),bookPoll;
let audioBindingPending=false,restorePoint=null,remotePreview=null,ownedOutput='',lastSaved=0,contextPage=null;
const inBook=()=>!!bookMap.get(current);
const resumeKey=()=>key+'resume:'+scope+':'+output;
function positionNow(){
  if(restorePoint?.id===current)return restorePoint.position;
  return Math.max(0,(output==='phone'?audio.currentTime:remoteState?.position)||0);
}
function savePoint(t,position){
  const point={id:current,position,queue:queue.filter(x=>!localFiles.has(x)),original:output==='phone'&&originalQueue?originalQueue.filter(x=>!localFiles.has(x)):null,page:contextPage};
  try{save(resumeKey()+(t.book?':book':''),point);save(resumeKey()+':kind',t.book?'book':'music')}catch{phoneEvent('save-failed')}
}
function queueChanged(){
  if(output!=='phone'||!current||!session)return;
  if(restorePoint?.id===current)savePoint(byId(current),restorePoint.position);
  else remember(true);
  stageNext();
}
function remember(force=false){
  if(!session||!me||!current||!queue.includes(current)||!byId(current)||restorePoint||audioBindingPending||
     (output==='phone'?!audio.getAttribute('src'):ownedOutput!==output||!remoteState?.active))return;
  if(!force&&Date.now()-lastSaved<5000)return;
  lastSaved=Date.now();const t=byId(current),position=positionNow();
  if(t.local){if(t.book){const m={id:current,position};bookMarks[t.folder]=m;localMarks.set(t.folder,m)}return}
  savePoint(t,position);
  if(!t.book)return;
  const mark={id:current,position,at:Date.now()/1000},active=session;
  bookMarks[t.folder]=mark;
  bookmarkWrite=bookmarkWrite.then(()=>{
    if(session===active)return api('/books',{method:'POST',keepalive:true,body:JSON.stringify(mark)});
  }).catch(()=>{if(session===active)toast(ui('failed'))});
}
async function loadBooks(scan=false){
  const active=session;clearTimeout(bookPoll);
  try{
    await bookmarkWrite;if(!active||active!==session)return;
    if(scan)await api('/books',{method:'POST',body:JSON.stringify({action:'scan'})});
    const data=await api('/books');if(active!==session)return;
    if(data.running&&bookShelf.running&&data.tracks.length===bookMap.size){bookPoll=setTimeout(()=>loadBooks(),3000);return}
    bookShelf=data;bookMap=new Map(data.tracks.map(t=>[t.id,t]));bookMarks=data.marks;
    for(const t of localFiles.values())if(t.book)bookMap.set(t.id,t);
    for(const [folder,mark] of localMarks)bookMarks[folder]=mark;
    if(data.running)bookPoll=setTimeout(()=>loadBooks(),1200);
  }catch{if(active===session)bookShelf={error:true}}
  if(view==='books'&&active===session)render();
}
function bookName(folder){if(localBatches.has(folder))return localCaption(folder);return folder==='.'?ui('bookRoot'):folder.replace(/^Torrents\/[a-f0-9]{40}\//i,'').split('/').join(' / ')}
function bookPage(){
  const groups=new Map();
  for(const t of bookMap.values()){if(!groups.has(t.folder))groups.set(t.folder,[]);groups.get(t.folder).push(t)}
  const list=groups.get(detail),scan=me?.role==='admin'?action('book-scan',ui('bookIndex')):'';
  if(!list)return heading(ui('books'),scan)+(bookShelf.running?empty(ui('indexing')):bookShelf.error?empty(ui('indexFailed')):'')+
    (groups.size?'<div class="tiles folder-tiles">'+[...groups].map(([f,items])=>{
      const m=bookMarks[f],last=bookMap.get(m?.id);
      return '<article class="tile folder-card">'+action('book-folder',esc(bookName(f)),f,'folder-open')+'<small>'+ui('chapters')+': '+items.length+'</small>'+(last?action('book-resume','▶ '+ui('resumeBook')+' · '+esc(last.title)+' · '+format(m.position),f):'')+'</article>';
    }).join('')+'</div>':empty(ui('noBooks')));
  shown=list.map(t=>t.id);const m=bookMarks[detail],last=bookMap.get(m?.id);
  return heading(bookName(detail),viewButton('books',ui('books'),'link'))+'<div class="actions">'+
    (last?action('book-resume','▶ '+ui('resumeBook')+' · '+esc(last.title)+' · '+format(m.position),detail,'primary'):'')+
    action('book-chapter',ui('bookStart'),shown[0])+'</div><div class="list">'+list.map(t=>
    '<div class="row" data-track-id="'+t.id+'">'+action('book-chapter','▷',t.id,'icon')+'<div><strong>'+esc(t.title)+'</strong><small>'+format(t.duration)+'</small></div></div>').join('')+'</div>';
}
function readBook(folder,id,position=0){
  const ids=[...bookMap.values()].filter(t=>t.folder===folder).map(t=>t.id);
  if(!ids.includes(id))return;
  if(detail!==folder)navigate('books',folder);
  play(id,ids,position);
}
function restoreOutput(){
  if(!scope||remoteState?.active)return;
  const slot=resumeKey()+(read(resumeKey()+':kind','music')==='book'?':book':'');
  const p=read(slot,null),t=byId(p?.id);
  if(!t||t.local||!Array.isArray(p?.queue)||!p.queue.includes(p.id)||!Number.isFinite(p.position)||p.position<0)return;
  const valid=id=>byId(id)&&!!byId(id).book===!!t.book&&(!t.book||byId(id).folder===t.folder);
  queue=p.queue.filter(valid);originalQueue=Array.isArray(p.original)?p.original.filter(valid):null;
  current=p.id;restorePoint=p;contextPage=p.page;
  if(output!=='phone')remotePreview=p;
  if(p.page?.view==='group'&&visibleMenu(state).includes('folders')){
    const f=folderData.folders.find(f=>p.page.detail===JSON.stringify(['folder',f.id])&&(t.folder===f.path||t.folder.startsWith(f.path+'/')));
    if(f){if(f.path!==t.folder)folderTree=true;navigate('group',p.page.detail)}
  }
  if(p.page?.view==='group'&&!t.book){
    const album=JSON.stringify(['album',groupKey('album',track(current))]);
    if(p.page.detail===album&&visibleMenu(state).includes('albums'))navigate('group',album);
  }
  if(p.page?.view==='playlist'&&visibleMenu(state).includes('playlists')&&state.lists.some(x=>x.id===p.page.detail&&x.ids.includes(current)))navigate('playlist',p.page.detail);
  if(t.book&&visibleMenu(state).includes('books'))navigate('books',t.folder);
  syncOutputControls();syncPlayer();time();
  $('elapsed').textContent=format(p.position);$('duration').textContent=format(t.duration);
  $('seek').value=t.duration?p.position/t.duration*100:0;window.deck?.update();
}

function byId(id){
  if(tracks!==catalogRef){catalogRef=tracks;trackMap=new Map(tracks.map(t=>[t.id,t]))}
  return trackMap.get(id)||bookMap.get(id)||localFiles.get(id);
}
const all = () => [...new Map(tracks.concat([...localFiles.values()].filter(t=>!t.book)).map(t=>[t.id,{...displayTrack(t),...(settings.mode==='demo'?state.edits[t.id]:{}),id:t.id}])).values()];
const track = id => {const t=byId(id);return t && {...displayTrack(t),...(settings.mode==='demo'?state.edits[id]:{}),id}};
const format = seconds => !Number.isFinite(seconds) ? '0:00' : Math.floor(seconds/60)+':'+String(Math.floor(seconds%60)).padStart(2,'0');
const heading = (title, action='') => '<div class="section-title"><h2>'+esc(title)+'</h2>'+action+'</div>';
const viewButton = (id,text,cls='secondary') => '<button class="'+cls+'" data-view="'+id+'">'+text+'</button>';
const action = (name,text,value='',cls='secondary') => '<button class="'+cls+'" data-action="'+name+'" data-value="'+esc(value)+'">'+text+'</button>';
const empty = text => '<div class="empty">'+esc(text)+'</div>';
const art = t => artImage('album',t.release_id)||(t.cover_url?'<img class="cover" loading="lazy" src="'+esc(settings.url+t.cover_url)+'" alt="'+esc(translateUiMessage('Обложка'))+' '+esc(t.album)+'">':t.art&&seed.some(s=>s[4]===t.art)?'<img class="cover" src="art/'+esc(t.art)+'.jpg" alt="">':'<span class="cover cover-placeholder" aria-label="Нет обложки">♫</span>');
const groupKey = (field,t) => t.local&&field==='album'?'@tab-album:'+t.folder:t.local&&field==='artist'?'@tab-artist':field==='album'?(t.release_id||JSON.stringify([t.artist,t.album])):field==='artist'?(t.artist_ids?.[0]||t.artist):t[field];
const artistName=id=>{if(id==='@tab-artist')return ui('thisTab');const a=catalogArtists.find(a=>a.id===id);return a?(a.name||ui('artist')):id};
const artistMatches=(t,id)=>t.artist_ids?[...t.artist_ids,...(t.album_artist_ids||[])].includes(id):groupKey('artist',t)===id;
function groups(field,items=all()){
  const result=new Map();
  for(const t of items){
    const names=field==='artist'&&t.artist_ids?[...new Set([...t.artist_ids,...(t.album_artist_ids||[])])]:[groupKey(field,t)];
    for(const name of names){if(!result.has(name))result.set(name,[]);result.get(name).push(t);}
  }
  return [...result.entries()];
}
function groupLink(field,name){
  return ' data-action="group" data-value="'+esc(JSON.stringify([field,name]))+'"';
}
function layoutButton(key){return action('layout',ui(state[key]==='list'?'asGrid':'asList'),key)}
function albums(items,home=false){
  return items.length ? '<div class="grid '+(home?'home':view==='albums'&&state.album_view==='list'?'library-list':'')+'">'+items.map(([name,list])=>'<button class="album"'+groupLink('album',name)+'>'+art(list[0])+'<b>'+esc(list[0].album)+'</b><small>'+esc(list[0].is_compilation?translateUiMessage('Разные исполнители'):(list[0].album_artist||list[0].artist))+(list[0].year?' · '+esc(list[0].year):'')+'</small></button>').join('')+'</div>' : empty('Альбомов пока нет');
}
let shown=[];
function rows(items,context=''){
  const editing=fileEdit&&folderData.admin&&(view==='folders'||view==='group'&&JSON.parse(detail)[0]==='folder');
  shown=items.map(t=>t.id);
  if(!items.length) return empty('Здесь пока нет треков');
  return '<div class="list">'+items.map(t=>'<div data-track-id="'+esc(t.id)+'" class="row '+(t.local?'tab-track ':'')+(editing?'file-edit-row':'')+(t.id===current?' is-current':'')+'">'+(editing&&!t.local?fileCheckbox('track',t.id,t.title):'')+'<button class="icon" data-action="play" data-value="'+esc(t.id)+'" aria-label="Воспроизвести '+esc(t.title)+'">▷</button><div><strong>'+esc(t.title)+'</strong><small class="'+(context==='search'?'search-location':'')+'">'+esc(t.artist)+(context==='search'?' · '+esc(folderName(t.folder)):'')+(t.when?' · '+esc(new Date(t.when).toLocaleString(language)):'')+'</small></div><span class="record">'+esc(t.album)+'</span><time>'+format(t.duration)+'</time><button class="icon '+(state.likes.includes(t.id)?'on':'')+'" data-action="like" data-value="'+esc(t.id)+'" aria-label="Избранное">'+(state.likes.includes(t.id)?'♥':'♡')+'</button><button class="icon" data-action="track-menu" data-value="'+esc(t.id)+'" aria-label="Действия с треком">⋯</button></div>').join('')+'</div>';
}
function recommendations(){
  const list=all();
  const scores=new Map();
  function vote(genre,n){if(genre) scores.set(genre,(scores.get(genre)||0)+n)}
  for(const id of state.likes) vote(track(id)?.genre,4);
  for(const event of state.history.slice(0,40)) vote(track(event.id)?.genre,1);
  vote(state.taste,12);
  return list.filter(t=>!t.local&&!state.dismissed.includes(t.id)).sort((a,b)=>
    ((scores.get(b.genre)||0)+(state.likes.includes(b.id)?2:0))-((scores.get(a.genre)||0)+(state.likes.includes(a.id)?2:0))
  ).slice(0,10);
}
function draw(){
  const canvas=$('hero-canvas');
  if(!canvas) return;
  const w=canvas.width=canvas.clientWidth*2,h=canvas.height=canvas.clientHeight*2,c=canvas.getContext('2d');
  for(let j=0;j<22;j++){
    c.beginPath();
    c.strokeStyle='rgba('+[175+j*3,126+j*2,255].join(',')+','+(.1+j*.009)+')';
    c.lineWidth=1.3;
    for(let x=0;x<=w;x+=4){
      const a=x/w, envelope=Math.pow(a,1.7)*h*.29;
      const y=h*.52+Math.sin(a*18+j*.16)*envelope+Math.sin(a*33+j*.41)*envelope*.23+(j-11)*h*.011;
      if(x===0)c.moveTo(x,y);else c.lineTo(x,y);
    }
    c.stroke();
  }
  for(let i=0;i<110;i++){
    const x=(i*379.31)%w,y=(i*117.83)%h;
    c.fillStyle='rgba(201,169,255,'+(x/w*.32)+')';
    c.fillRect(x,y,2,2);
  }
}
function indexCaption(){
 if(indexRunning)return ui('indexing');
 if(indexStatus==='failed')return ui('indexFailed');
 if(indexStatus==='ready')return formatUi('readyTracks',{count:tracks.length});
 return translateUiMessage(indexStatus);
}
function render(){
  const logged=!!session;document.title='Sonic Archive — '+ui('library');
  $('profile-name').textContent=identity||profile;
  $('initial').textContent=(identity||profile).slice(0,1).toUpperCase();
  $('source-name').textContent=settings.mode==='api'?'Домашний сервер':'Демо-библиотека';
  $('source-status').textContent=indexCaption()||(settings.mode==='api'?(session?'Подключено':'Требуется вход'):'Каталог доступен');
  $('nav').innerHTML=navigation();
  const list=all();
  shown=[];
  let html='';
  if(!logged){
    html=heading('Вход в домашнюю фонотеку')+loginForm();
  } else if(view==='books'){
    html=bookPage();
  } else if(view==='downloads'){
    html=heading(labels.downloads)+importPanel();
    setTimeout(downloadRefresh,0);

  } else if(view==='organize'){
    html=heading(labels.organize)+(me?.role==='admin'?'<div class="actions"><button class="secondary" onclick="render()">'+ui('artReview')+'</button><button class="secondary" id="tab-art">'+ui('artTab')+'</button></div><div id="review-body">'+'<p>'+ui('localCards')+' '+ui('reviewTip')+'</p><div id="organizer">Загрузка предварительного отчёта…</div></div>':empty('Требуется администратор'));if(me?.role==='admin')setTimeout(loadOrganizer,0);
  } else if(view==='help'){
    html=helpMarkup();
  } else if(view==='devices'){
    html=heading(labels.devices)+'<div class="panel">'+ui(deviceSnapshot.enabled?'selectOutput':'local')+'</div>';
    if(deviceSnapshot.enabled){
      if(me?.role==='admin')html+='<button class="primary" id="discover">Найти устройства в сети</button><p id="device-search-status" role="status"></p>';
      html+='<h3>Добавленные устройства</h3><div id="device-saved"></div>';
      if(me?.role==='admin')html+='<h3>Найденные устройства</h3><div id="device-found"></div>';
      setTimeout(()=>{if($('discover'))$('discover').onclick=searchDevices;renderDevices()},0);
    }

  } else if(view==='home'){
    html='<div class="hero"><canvas id="hero-canvas" aria-hidden="true"></canvas><div><div class="hero-mark">◈ '+(settings.mode==='demo'?'РЕЖИМ ДЕМО':'ДОМАШНЯЯ БИБЛИОТЕКА')+'</div><h1>Моя фонотека</h1><p>'+list.length+' треков · '+groups('album').length+' альбомов · '+groups('artist').length+' исполнителей</p>'+action('smart-play','▶ Слушать подборку','','primary')+viewButton('settings','⚙ Источник')+'</div></div>'+
      heading('Альбомы',viewButton('albums','Все альбомы','link'))+albums(groups('album').slice(0,5),true)+
      heading('Треки',viewButton('search','Все треки','link'))+rows(list.slice(0,8));
  } else if(view==='albums'){
    html=heading(labels[view],layoutButton('album_view'))+albums(groups('album'));
  } else if(view==='folders'){
    const folders=folderTree?topFolderRecords().concat(musicFolders(list.filter(t=>t.local))):musicFolders(list);
    const loose=list.filter(t=>t.folder==='.'||(folderTree&&t.folder==='Torrents'));
    html=heading('Папки','<div class="actions">'+layoutButton('folder_view')+action('folder-mode',ui(folderTree?'directMusic':'tree'))+'</div>')+fileToolbar()+
      folderCards(folders)+(loose.length||!folders.length?rows(loose):'');
  } else if(view==='artists'){
    html=heading(labels[view])+'<div class="catalog-filters"><label>Имя<input id="artist-filter" value="'+esc(artistFilter)+'" placeholder="Найти исполнителя" oninput="artistFilter=this.value;renderArtists()"></label><label>Сортировка<select id="artist-sort" onchange="artistOrder=this.value;renderArtists()"><option value="name">По имени</option><option value="tracks" '+(artistOrder==='tracks'?'selected':'')+'>По числу треков</option></select></label></div><div class="tiles" id="artist-results"></div>';setTimeout(renderArtists,0);
  } else if(view==='group'){
    const [field,groupId]=JSON.parse(detail);
    const name=field==='folder'?((folderData.folders.find(f=>f.id===groupId)||folderMemory.get(groupId))?.path||(groupId.includes('/')?groupId:'')):groupId;
    const children=field==='folder'&&folderTree?folderChildren(name):[];
    const items=list.filter(t=>field==='artist'?artistMatches(t,name):field==='folder'&&folderTree?folderMatch(groupKey(field,t),name):groupKey(field,t)===name);
    const branch=children.length&&!items.length;
    if(field==='album')items.sort((a,b)=>(a.disc||0)-(b.disc||0)||(a.track||0)-(b.track||0)||a.title.localeCompare(b.title));
    html=heading(field==='album'?(catalogReleases.find(r=>r.id===name)?.name||items[0]?.album||translateUiMessage('Альбом')):field==='artist'?artistName(name):field==='folder'?(folderName(name)||translateUiMessage('Папка недоступна')):name,viewButton({album:'albums',artist:'artists',folder:'folders'}[field],'К списку','link'))+
      (field==='folder'?fileToolbar()+(children.length?folderCards(children):''):'')+
      (field==='album'&&!items[0]?.local&&me?.role==='admin'?action('release-id',ui('offlineId'),name):'')+(field==='artist'?heading('Альбомы и сборники')+albums(groups('album',items)):'')+(branch?'':'<div class="actions">'+action('play-shown','▶ Воспроизвести','','primary')+'</div>'+heading('Треки')+(field==='album'&&new Set(items.map(t=>t.disc||1)).size>1?discRows(items):rows(items)));
    if(branch){
      shown=list.filter(t=>t.folder.startsWith(name+'/')).map(t=>t.id);
      if(shown.length)html=heading(folderName(name),viewButton('folders','К списку','link'))+action('play-shown','▶ '+ui('playBranch')+' · '+shown.length,'','primary')+folderCards(children);
    }
    if(field==='album'||field==='folder')html=artImage(field,groupId)+html;
  } else if(view==='favorites'){
    html=heading(labels[view])+rows(state.likes.map(track).filter(Boolean));
  } else if(view==='history'){
    html=heading(labels[view])+rows(state.history.map(e=>{const t=track(e.id);return t&&{...t,when:e.at}}).filter(Boolean));
  } else if(view==='search'){
    const q=query.toLowerCase();
    const found=list.filter(t=>[t.title,t.album,t.artist,t.genre,t.folder].some(v=>String(v).toLowerCase().includes(q))||(t.artist_aliases||[]).some(a=>a.toLowerCase().includes(q)));
    html=heading(q?'Результаты поиска':'Все треки','<span class="subtle">'+found.length+'</span>')+(q?searchArtistCards(q):'')+rows(found,'search');
  } else if(view==='queue'){
    html=heading('Очередь воспроизведения',action('queue-page-close','Закрыть очередь'))+queueMarkup();
    setTimeout(()=>{renderQueueItems();renderQueueCandidates()},0);
  } else if(view==='playlists'){
    html=heading(labels[view],action('list-new','＋ Создать','','primary'))+
      (state.lists.length?'<div class="tiles">'+state.lists.map(p=>'<button class="tile" data-action="playlist" data-value="'+esc(p.id)+'">'+artImage('playlist',p.id)+'<b>'+esc(p.name)+'</b><small>Треков: '+p.ids.length+'</small></button>').join('')+'</div>':empty('Создайте плейлист или сохраните подборку.'));
    if(state.lists.length)html+='<button class="secondary" id="my-art">'+ui('artTab')+'</button><div id="my-art-panel"></div>';
  } else if(view==='playlist'){
    const p=state.lists.find(x=>x.id===detail);
    if(p) html=artImage('playlist',p.id)+heading(p.name,viewButton('playlists','Все плейлисты','link'))+
      '<div class="actions">'+action('play-shown','▶ Воспроизвести','','primary')+action('list-edit','Редактировать',p.id)+action('list-delete','Удалить',p.id)+'</div>'+heading('Треки')+rows(p.ids.map(track).filter(Boolean));
  } else if(view==='smart'){
    const genres=[...new Set(list.map(t=>t.genre).filter(Boolean))].sort();
    html=heading(labels[view])+'<div class="split"><div class="panel"><h3>Персональный микс</h3><p class="subtle">Подборка учитывает выбранный жанр, избранное и историю прослушивания. Жанры и альбомы можно исправлять вручную.</p><div class="fields"><label>Любимый жанр<select id="taste"><option value="">Любой жанр</option>'+genres.map(g=>'<option '+(g===state.taste?'selected':'')+'>'+esc(g)+'</option>').join('')+'</select></label></div><div class="actions">'+action('smart-play','▶ Слушать','','primary')+action('smart-save','Сохранить микс')+action('smart-reset','Вернуть скрытые')+'</div></div><div class="panel"><h3>Группировка альбомов</h3><p class="subtle">Локальные правила предлагают исполнителя, альбом и жанр по папкам и соседним трекам для треков с неполными тегами. Предложения можно проверить перед сохранением.</p>'+action('classify','Проверить классификацию')+'</div></div>'+heading('Рекомендации')+rows(recommendations());
  } else if(view==='settings'){
    const rescan=canIndex&&me?.role==='admin'?'<button class="primary" data-action="refresh" '+(indexRunning?'disabled':'')+'>'+ui(indexRunning?'indexing':'rescan')+'</button>':'';
    html=heading(labels[view])+'<div class="panel"><p>'+ui('localCards')+'</p><p id="index-live" role="status">'+esc(indexCaption())+'</p>'+
      (lastIndex?'<p id="index-updated" class="subtle">'+ui('updated')+': '+esc(lastIndex.toLocaleString(language))+'</p>':'')+rescan+'</div>';
    if(me?.role==='admin'){html+='<section id="archive-panel" class="panel"></section>';setTimeout(()=>{archivePanel();libraryTest()},0)}


  } else if(view==='profiles'){
    html=heading(labels[view])+'<div class="panel"><h3 data-metadata>'+esc(identity)+'</h3>'+languageSelect()+'<p class="subtle">Плейлисты, избранное, история и предпочтения хранятся на сервере и доступны на ваших устройствах.</p>'+trustStatus()+action('logout','Выйти')+'</div>';
    html+='<section class="panel"><label class="check"><input type="checkbox" id="phone-buffer" '+(usePhoneBuffer()?'checked':'')+'>'+esc(ui('phoneBuffer'))+'</label><p class="subtle">'+esc(ui('phoneHint'))+'</p>'+action('phone-report',ui('phoneReport'))+'</section>';
    if(personalReady)html+=personalization();
  }
  if(view==='profiles'&&session&&me?.role==='admin'){html+='<section class="panel"><h3>Семейные аккаунты</h3><button class="primary" onclick="newAccount()">Добавить пользователя</button><div id="accounts-management"></div></section>';setTimeout(loadAccounts,0)}
  $('main').innerHTML=html;
  if($('tab-art'))$('tab-art').onclick=()=>artPanel($('review-body'));
  if($('my-art'))$('my-art').onclick=()=>artPanel($('my-art-panel'),true);
  paintArt();
  if($('phone-buffer'))$('phone-buffer').onchange=e=>{
    try{save(phoneBufferKey(),e.target.checked);if(!e.target.checked)dropNext()}catch{e.target.checked=usePhoneBuffer();toast(ui('failed'))}
  };
  if(view==='group'&&me?.role==='admin'&&!shown.some(x=>localFiles.has(x))&&['folder','album','artist'].includes(JSON.parse(detail)[0]))$('main').querySelector('.section-title')?.insertAdjacentHTML('afterend',action('rename-card',ui('labelEdit')));
  if(view==='group'||view==='playlist'||(view==='books'&&detail))$('main').querySelector('h2')?.setAttribute('data-metadata','');
  if($('taste')) $('taste').onchange=e=>{state.taste=e.target.value;persist();render()};
  draw();
}
const trustKey=key+'trust';
let trustedBrowser='',trustUntil=0,trustTimer,authPending=false;
function trustOption(){
  const mesh=/^100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\./.test(location.hostname);
  const lan=/^(?:10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)/.test(location.hostname)&&/^\d+\.\d+\.\d+\.\d+$/.test(location.hostname);
  if(!lan && !mesh && location.protocol!=='https:' && !['localhost','127.0.0.1'].includes(location.hostname))return '';
  return '<label class="trust-browser"><input id="trust-browser" type="checkbox" autocomplete="off"><span>'+esc(ui('trustBrowser'))+'<small class="subtle">'+esc(ui('trustTip'))+'</small></span></label>';
}
function trustStatus(){
  if(!trustUntil)return '';
  const time=new Date(trustUntil).toLocaleString(language,{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  return '<p id="trust-status" class="subtle">'+esc(formatUi('trustStatus',{time}))+'</p>';
}
function checkTrust(){
  if(!trustedBrowser)return;
  clearTimeout(trustTimer);
  const left=trustUntil-Date.now();
  if(left<=0 || read(trustKey,'')!==trustedBrowser){logout();return}
  trustTimer=setTimeout(checkTrust,left);
}
window.addEventListener('pageshow',checkTrust);
document.addEventListener('visibilitychange',checkTrust);
window.addEventListener('storage',e=>{if(e.key===trustKey||e.key===null)checkTrust()});
async function enterSession(result,browser){
  if(result.trustUntil){
    trustedBrowser=browser;trustUntil=result.trustUntil*1000;
    checkTrust();if(!trustedBrowser)return;
  }
  identity=result.user;session=result.token;scope=settings.url+'|'+identity;
  if(result.must_change){showRequiredPassword();return;}
  me=await api('/me');scope=settings.url+'|'+me.id;state=read(key+'user:'+scope,defaultState());await loadPlaylists();await loadFavorites();await loadPersonal();
  const signedIn=session,initial=playbackRequest;
  await refresh();
  if(session!==signedIn)return;
  if(view==='home'||!visibleMenu(state).includes(view))navigate(visibleMenu(state)[0]);
  // Restore only after authentication and catalog validation, never over a new Play.
  const idle=()=>session===signedIn&&output==='phone'&&!current&&playbackRequest===initial;
  if(idle())restoreOutput();
  await loadBooks();
  if(session!==signedIn)return;
  if(idle())restoreOutput();
  syncPlayer();await refreshDevices();
  if(session===signedIn && me?.role==='admin' && !localStorage.getItem(key+'setup:'+scope) && !$('dialog').open)firstLibrary();
}
async function resumeBrowser(){
  const browser=read(trustKey,'');
  if(!browser || session || authPending)return;
  authPending=true;
  const button=document.querySelector('#login-form button');
  if(button)button.disabled=true;
  try{
    const result=await api('/login/resume',{method:'POST',referrerPolicy:'same-origin',body:JSON.stringify({browser})});
    if(!session && browser===read(trustKey,''))await enterSession(result,browser);
  }catch(error){
    // Do not forget a device on a temporary network outage.
    if(error.status===401 && browser===read(trustKey,''))localStorage.removeItem(trustKey);
    if(error.status!==401)toast(error.message);
  }finally{
    authPending=false;if(button)button.disabled=false;
  }
}
function copyField(el){el.select();if(navigator.clipboard)navigator.clipboard.writeText(el.value).catch(()=>el.select());else document.execCommand('copy')}
function loginForm(){
 setTimeout(async()=>{const form=$('login-form');if(!form||$('first-setup'))return;try{const r=await fetch('/setup-status',{cache:'no-store'});if(!r.ok)return;const data=await r.json();if(!data.first||!form.isConnected||$('first-setup'))return;
 const words=({ru:'Первый вход|В терминале сервера из папки установки выполните команду. Войдите как admin и смените временный пароль.|Копировать',uk:'Перший вхід|У терміналі сервера з папки встановлення виконайте команду. Увійдіть як admin та змініть пароль.|Копіювати',pl:'Pierwsze logowanie|W katalogu instalacji na serwerze wykonaj polecenie. Zaloguj się jako admin i zmień hasło.|Kopiuj'}[language]||'First sign-in|Run this in the installation folder on the server. Sign in as admin and change the temporary password.|Copy').split('|');
 const div=document.createElement('section');div.id='first-setup';div.innerHTML=`<h3>${words[0]}</h3><p>${words[1]}</p><input readonly><button type="button" class="secondary">${words[2]}</button>`;div.querySelector('input').value=data.command;div.querySelector('button').onclick=()=>copyField(div.querySelector('input'));form.before(div);if(!form.elements.login.value)form.elements.login.value='admin'}catch{}},0);

  return '<div class="panel"><h3>'+tr('title')+'</h3>'+languageSelect()+'<form id="login-form" class="fields"><label>'+tr('login')+'<input name="login" autocomplete="username" required></label><label>'+tr('password')+'<input name="password" type="password" autocomplete="current-password" required></label>'+trustOption()+'<div><button class="primary">'+tr('signIn')+'</button></div></form></div>';
}
function navigate(id,arg=''){
  if(id!=='profiles')draft=null;view=id;detail=arg;fileSelection.clear();if(!['folders','group'].includes(id))fileEdit=false;
  if(id!=='search'){$('search').value='';query=''}
  document.querySelector('aside').classList.remove('open');
  render();
  window.scrollTo(0,0);
}
function dialog(title,html){
  const el=$('dialog');
  el.classList.toggle('queue-dialog',html.includes('id="queue-window"'));
  el.innerHTML='<div class="dialog-head"><h2>'+esc(title)+'</h2><button type="button" class="dialog-close" data-action="close" aria-label="Закрыть окно">Закрыть ×</button></div>'+html;
  el.querySelector('.dialog-close').onclick=e=>{e.stopPropagation();close()};
  if(!el.open) el.showModal();
}
function close(){const el=$('dialog');if(el.open)el.close();el.classList.remove('queue-dialog');if(el.querySelector('#queue-window')){el.replaceChildren();queueSignature=''}}
function syncPlayer(){
  if(castWait && !sameCastWait())clearCastWait();
  document.querySelectorAll('[data-track-id]').forEach(el=>{el.classList.toggle('is-current',el.dataset.trackId===current);if(el.dataset.trackId===current)el.setAttribute('aria-current','true');else el.removeAttribute('aria-current')});
  updateFavoriteButtons();renderQueueItems();
  const t=track(current);
  $('now-like').hidden=!!(t?.book||t?.local);
  syncMetadata(t);$('now-title').textContent=t?.title||translateUiMessage('Выберите трек');
  $('now-artist').textContent=t?.artist||ui('library');
  $('mini-art').innerHTML=t?art(t):'♫';
  const cover=$('mini-art').querySelector('[data-art]');if(cover)loadImage(cover);
  $('now-like').textContent=state.likes.includes(current)?'♥':'♡';
  const paused=output!=='phone'?remoteState?.status!=='play':audio.paused;
  syncMediaControls();
  window.deck?.sync(t,paused);
  $('toggle').textContent=paused?'▶':'❚❚';
  $('toggle').setAttribute('aria-label',translateUiMessage(paused?'Воспроизвести':'Пауза'));
  paintCastWait();
}
function stop(){remember(true);restorePoint=remotePreview=null;playbackRequest++;current='';queue=[];originalQueue=null;releasePhone();audio.removeAttribute('src');audio.load();syncPlayer();time()}
async function play(id,ids,offset=0){
  if(waitingForCast())return;
  const t=byId(id);
  if(!t) return toast('Выберите трек');
  if(t.local&&output!=='phone')return toast(ui('tabOnly'));
  if(id!==current)remember(true);
  restorePoint=remotePreview=null;
  if(ids||!queue.includes(id)){
    contextPage=['group','books','playlist'].includes(view)?{view,detail}:null;
    queue=[...new Set(ids||[id])];if(!queue.includes(id))queue=[id];
    originalQueue=null;if(output==='phone'&&shuffle&&!t.book)mixPhone(id);
  }
  if(output!=='phone'){
    if(settings.mode!=='api'||!session)return toast('Войдите в домашний сервер');
    audio.pause();current=id;
    queue=queue.filter(x=>!localFiles.has(x));
    const full=typeof remoteState?.shuffle==='boolean';
    ownedOutput=output;
    if(!await remoteAction('play',{id,position:offset,ids:full?queue:queue.slice(queue.indexOf(id))}))ownedOutput='';return;
  }
  const prepared=takeNext(id);
  const request=++playbackRequest;
  audioBindingPending=false;pausePhone();discardPhoneBuffer();preparePhone();
  audioBindingPending=true;
  current=id;listened=0;prevTime=0;recorded=false;
  try{
    if(prepared){
      songURL=prepared;audio.src=prepared;phoneEvent('next-hit');
    }else if(t.local){
      if(!t.src)t.src=URL.createObjectURL(t.file);audio.src=t.src;
    }else if(settings.mode==='api'){
      const stream=await api('/stream-ticket',{method:'POST',body:JSON.stringify({id})});
      if(request!==playbackRequest)return;
      const url=settings.url+stream.path;
      if(usePhoneBuffer()&&!t.book&&!inBook()){
        const source=await bufferSong(url,request);
        if(request!==playbackRequest)return;
        audio.src=source;
      }else audio.src=url;
    }else audio.src=t.src;
    syncOutputControls();
    if(offset>0)audio.currentTime=offset;
    await audio.play();
    if(request!==playbackRequest)return;
  }catch(e){
    if(request===playbackRequest&&e.name!=='AbortError'){
      phoneEvent(e.name==='NotAllowedError'?'play-denied':'play-failed');
      toast(translateUiMessage('Воспроизведение:')+' '+e.message);
    }
  }
  finally{if(request===playbackRequest)audioBindingPending=false}
  if(request!==playbackRequest)return;
  if(!audio.paused){remember(true);stageNext()}
  syncPlayer();
}
function step(direction,auto=false){
  if(output!=='phone'){if(!auto)remoteAction(direction>0?'next':'prev');return;}
  if(!queue.length)return;
  const i=queue.indexOf(current);
  let n=i+direction;

  if(n<0||n>=queue.length){
    if(inBook()||auto&&!repeat)return;
    if(shuffle&&direction>0)mixPhone(null);
    n=(n+queue.length)%queue.length;
  }
  phoneEvent(auto?'auto-next':direction>0?'next':'previous');
  play(queue[n]);
}
function mark(){
  if(recorded||!current||inBook()||localFiles.has(current))return;
  recorded=true;
  state.history.unshift({id:current,at:Date.now()});
  state.history=state.history.slice(0,160);
  persist();
  if(view==='history')render();
}
function time(){
  if(output!=='phone'||restorePoint)return;
  $('elapsed').textContent=format(audio.currentTime);
  if(localFiles.has(current)&&Number.isFinite(audio.duration))localFiles.get(current).duration=audio.duration;
  $('duration').textContent=format(audio.duration);
  $('seek').value=Number.isFinite(audio.duration)&&audio.duration>0?audio.currentTime/audio.duration*100:0;
}
function toggleLike(id){
  if(!track(id)||bookMap.has(id)||localFiles.has(id))return;
  const at=state.likes.indexOf(id);
  if(at===-1)state.likes.push(id);else state.likes.splice(at,1);
  if(settings.mode==='api'&&session){favoritePending.set(id,state.likes.includes(id));saveFavoritePending();clearTimeout(favoriteTimer);favoriteTimer=setTimeout(flushFavorites,100)}
  persist();if(view==='favorites')render();syncPlayer();
}
function editList(id){
  const p=state.lists.find(x=>x.id===id);
  const order=[...(p?.ids||[]).map(track).filter(Boolean),...all().filter(t=>!t.local&&!p?.ids.includes(t.id))];
  dialog(p?'Редактировать плейлист':'Новый плейлист','<form id="list-form" class="fields" data-id="'+esc(id)+'"><label>Название<input name="name" required maxlength="70" value="'+esc(p?.name)+'"></label><small>Отметьте треки. Переместите выбранные треки кнопками ↑ и ↓.</small><div class="scroll">'+order.map(t=>'<div class="check"><label class="check"><input type="checkbox" name="track" value="'+esc(t.id)+'" '+(p?.ids.includes(t.id)?'checked':'')+'>'+esc(t.title)+' · '+esc(t.artist)+'</label>'+action('up','↑','','icon')+action('down','↓','','icon')+'</div>').join('')+'</div><div><button class="primary">Сохранить</button></div></form>');
  $('list-form').querySelectorAll('[data-action]').forEach(b=>b.type='button');
}
function renameCard(){
  if(me?.role!=='admin'||view!=='group')return;
  const [field,id]=JSON.parse(detail);
  const body=field==='folder'?{action:'folder-label',id}:{action:'rename',kind:field==='album'?'releases':'artists',id};
  const currentName=$('main').querySelector('h2').textContent;
  dialog(ui('labelEdit'),`<form id="card-form" class="fields"><p>${ui('localCards')}</p><input id="card-name" aria-label="${ui('labelEdit')}" required maxlength="200" value="${esc(currentName)}"><button class="primary">${ui('save')}</button></form>`);
  $('card-form').onsubmit=async e=>{
    e.preventDefault();e.stopPropagation();const name=$('card-name').value.trim();
    if(!name||name===currentName)return close();
    close();await applyReview({...body,name});
  };
}
function menuTrack(id){
  const t=track(id);
  if(!t)return;
  const p=state.lists.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.name)+'</option>').join('');
  const editor=me?.role==='admin'?`<form id="track-form" class="fields" data-id="${esc(id)}"><p>${ui('localCards')}</p><label>${ui('labelEdit')}<input name="title" maxlength="200" required value="${esc(byId(id).title||'')}"></label><button class="primary">${ui('save')}</button></form>`:'';
  dialog(t.title,editor+'<div class="actions">'+(p?'<select id="playlist-select" aria-label="Плейлист">'+p+'</select>'+action('add-list','Добавить',id):action('list-new','Создать плейлист'))+action('dismiss','Скрыть из рекомендаций',id)+'</div>');
  $('dialog').querySelector('h2').setAttribute('data-metadata','');
  $('dialog').insertAdjacentHTML('beforeend',action('file-properties','Свойства','track:'+id));
}
function classification(){
  if(settings.mode==='api'&&me?.role!=='admin')return toast('Правки общего каталога доступны администратору');
  const catalog=tracks;
  const byFolder=new Map();
  for(const t of catalog){
    if(!byFolder.has(t.folder))byFolder.set(t.folder,[]);
    byFolder.get(t.folder).push(t);
  }
  const proposals=catalog.filter(t=>!state.edits[t.id]).map(t=>{
    const parts=t.folder.split('/').filter(part=>part&&part!=='.');
    const peers=byFolder.get(t.folder);
    const known=(field,missing)=>peers.find(p=>p[field]&&p[field]!==missing)?.[field];
    const album=t.album||known('album','')||parts.at(-1)||'';
    const artist=t.artist||known('artist','')||parts.at(-2)||'';
    const genre=t.genre||known('genre','')||'';
    return {id:t.id,title:t.title,album,artist,genre,changed:album!==t.album||artist!==t.artist||genre!==t.genre};
  }).filter(p=>p.changed);
  if(!proposals.length)return dialog('Классификация',empty('В текущем каталоге нет треков с неполными тегами. Через «⋯» можно исправить любой трек.'));
  dialog('Классификация','<form id="class-form" class="fields"><div class="scroll">'+proposals.map(p=>'<label class="check"><input type="checkbox" name="choice" value="'+esc(JSON.stringify(p))+'" checked>'+esc(p.title+' · '+p.artist+' / '+p.album+(p.genre?' · '+p.genre:''))+'</label>').join('')+'</div><div><button class="primary">Применить выбранные</button></div></form>');
}
async function api(path,opts={}){
  if(settings.url!==location.origin)throw Error(ui('readonly'));const requestSession=session;
  const headers={...opts.headers};
  if(opts.body) headers['Content-Type']='application/json';
  if(session)headers.Authorization='Bearer '+session;
  const response=await fetch(settings.url+path,{...opts,headers,signal:opts.signal||AbortSignal.timeout(10000)});
  if(requestSession!==session)throw Error(ui('failed'));
  if(response.status===401 && session){logout();throw Error('Сессия истекла. Войдите снова.')}
  const data=await response.json();
  if(!response.ok){const error=Error(translateUiMessage(data.error||translateUiMessage('Ошибка API')+' '+response.status));error.status=response.status;throw error;}
  return data;
}
function logout(){
  clearTimeout(trustTimer);
  if(trustedBrowser && read(trustKey,'')===trustedBrowser)localStorage.removeItem(trustKey);
  trustedBrowser='';trustUntil=0;
  clearArt();phoneLog.length=0;
  clearLocal();downloadTarget='music';
  clearTimeout(bookPoll);bookMap.clear();bookMarks={};bookShelf={};restorePoint=remotePreview=contextPage=null;ownedOutput='';
  draft=null;applyDesign('classic');catalogArtists=[];catalogReleases=[];view='home';query='';$('search').value='';shuffle=repeat=false;if(volumeWritable)audio.volume=.75;audio.muted=false;$('volume').value=.75;for(const id of ['shuffle','repeat','mute'])$(id).classList.remove('on');me=null;personalBase={};catalogRevision='';personalReady=false;personalDirty=false;clearTimeout(personalTimer);
  favoriteReady=false;favoritePending=new Map();clearTimeout(favoriteTimer);
  fileEdit=false;fileSelection.clear();folderData={folders:[],tracks:[],admin:false};folderMemory.clear();folderTree=false;
  playlistReady=false;playlistDirty=false;playlistBase=[];clearTimeout(playlistTimer);
  output='phone';remoteState=null;deviceSnapshot={saved:[],found:[],errors:[]};$('output-status').textContent='';
  cancelRemoteEdit();remoteVersion++;$('seek').disabled=false;syncOutputControls();
  clearTimeout(pollTimer);canIndex=indexRunning=false;renderDevices();stop();session='';identity='';scope='';tracks=[];indexStatus='';lastIndex='';state=defaultState();close();render();
}
let pollTimer,canIndex=false,indexRunning=false;
async function applyCatalog(catalog){
  const active=session;
  let files;
  try{files=await api('/file-catalog')}
  catch{
    files={folders:[],tracks:[],admin:false};if(session===active)toast(ui('foldersFailed'));
  }
  if(session!==active||Number(catalog.revision)<Number(catalogRevision))return false;
  if(catalog.artwork)artwork=catalog.artwork;
  tracks=catalog.tracks;folderData=files;folderMemory.clear();
  for(const f of files.folders){
    f.label=catalog.folder_labels?.[f.id]||folderCaption(f.path,f.label);
    folderMemory.set(f.id,f);
  }
  catalogArtists=catalog.artists||[];catalogReleases=catalog.releases||[];
  catalogRevision=String(catalog.revision??'');
  const status=catalog.index;canIndex=!!catalog.full_library;indexRunning=status.running;
  indexStatus=status.running?'scanning':status.error?'failed':'ready';
  lastIndex=status.updated?new Date(status.updated*1000):null;
  return true;
}
async function refresh(scan=false,poll=false){
  if(settings.mode==='demo'){
    tracks=demo;indexStatus='Демо-каталог обновлён';lastIndex=new Date();render();return;
  }
  if(!session)return toast('Войдите в домашний API');
  if(scan&&(!canIndex||me?.role!=='admin'||indexRunning))return;
  clearTimeout(pollTimer);
  try{
    if(scan){
      indexRunning=true;indexStatus='starting';render();
      await api('/scan',{method:'POST'});
    }
    const active=session;
    const catalog=await api(poll?'/catalog?since='+encodeURIComponent(catalogRevision):'/catalog');
    if(active!==session)return;
    if(catalog.unchanged){
      indexRunning=catalog.index.running;
      indexStatus=indexRunning?'scanning':catalog.index.error?'failed':'ready';
    }else await applyCatalog(catalog);
    if(active!==session)return;
    if(indexRunning)pollTimer=setTimeout(()=>refresh(false,true),3000);
    if(poll&&(catalog.unchanged||view==='settings')){
      for(const id of ['source-status','index-live']){const el=$(id);if(el&&el.textContent!==indexCaption())el.textContent=indexCaption()}
      if(view==='settings'){
        const btn=document.querySelector('[data-action="refresh"]');
        if(btn){btn.disabled=indexRunning;btn.textContent=ui(indexRunning?'indexing':'rescan')}
        const date=$('index-updated');if(date&&lastIndex)date.textContent=ui('updated')+': '+lastIndex.toLocaleString(language);
      }
      return;
    }
  }catch(e){indexRunning=false;indexStatus='failed';toast(e.message)}
  render();
}
function switchProfile(name){
  stop();profile=name;save(key+'profile',profile);state=read(key+'user:'+profile,defaultState());render();
}
$('search').addEventListener('input',e=>{query=e.target.value.trim();view='search';render()});
$('menu').onclick=()=>document.querySelector('aside').classList.toggle('open');
document.addEventListener('keydown',e=>{
  if(e.key==='/'&&!['INPUT','SELECT','TEXTAREA'].includes(document.activeElement.tagName)&&!$('dialog').open){e.preventDefault();$('search').focus()}
});
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(!b)return;
  if(b.dataset.view){navigate(b.dataset.view);return}
  const {action:name,value:id}=b.dataset;
  switch(name){
    case 'book-scan':loadBooks(true);break;
    case 'book-folder':navigate('books',id);break;
    case 'book-resume':readBook(id,bookMarks[id]?.id,bookMarks[id]?.position);break;
    case 'book-chapter':readBook(bookMap.get(id)?.folder,id);break;

    case 'file-edit':fileEdit=!fileEdit;fileSelection.clear();render();break;
    case 'file-properties':showFileProperties(id);break;
    case 'file-move':{
      const items=[...fileSelection.values()];if(!items.length||items.some(x=>x.kind!=='track')){toast(moveText(1));break}
      dialog(moveText(0),'<select id="move-folder">'+folderData.folders.filter(f=>f.path&&!f.path.startsWith('@')).map(f=>'<option value="'+esc(f.path)+'">'+esc(f.path)+'</option>').join('')+'</select>'+action('move-confirm',moveText(0)));break}
    case 'move-confirm':{const destination=$('move-folder').value;if(destination)awaitFileJob('move',[...fileSelection.values()].map(x=>({...x,destination})));break}
    case 'file-delete':confirmFileDelete();break;
    case 'file-confirm':awaitFileJob('trash');break;
    case 'file-trash':showTrash();break;
    case 'file-restore':restoreTrash(id);break;
    case 'layout':
      if(!['album_view','folder_view'].includes(id))break;
      state[id]=state[id]==='list'?'grid':'list';personalDirty=true;render();pushPersonal();break;
    case 'rename-card':renameCard();break;
    case 'release-id':releaseReview(id);break;
    case 'folder-mode':folderTree=!folderTree;render();break;
    case 'group':navigate('group',id);break;
    case 'playlist':navigate('playlist',id);break;
    case 'play':play(id,shown);break;
    case 'play-shown':{
      const same=output.startsWith('cast:')&&remoteState?.active&&remoteState.status==='pause'&&
        shown.length===queue.length&&(remoteState.shuffle?
          new Set([...shown,...queue]).size===queue.length:shown.every((id,i)=>queue[i]===id));
      if(same)toggleRemote(true);else play(shown[0],shown);
      break;
    }
    case 'phone-report':showPhoneReport();break;
    case 'track-menu':menuTrack(id);break;
    case 'queue-page-close':navigate('home');break;
    case 'trash-purge':confirmTrashPurge(id);break;
    case 'queue-play':playFromQueue(id);break;
    case 'queue-list':chooseQueuePlaylist(id);break;
    case 'queue-list-add':addQueuePlaylist(id);break;
    case 'queue-add':appendQueue(id);break;
    case 'queue-remove':removeQueueTrack(id);break;
    case 'like':toggleLike(id);break;
    case 'close':close();break;
    case 'list-new':editList('');break;
    case 'list-edit':editList(id);break;
    case 'list-delete':
      dialog('Удалить плейлист?',action('list-confirm','Удалить',id,'primary')+' '+action('close','Отмена'));break;
    case 'list-confirm':
      state.lists=state.lists.filter(p=>p.id!==id);persist();close();navigate('playlists');break;
    case 'up':case 'down':{
      const row=b.parentElement;
      if(name==='up'&&row.previousElementSibling)row.before(row.previousElementSibling);
      if(name==='down'&&row.nextElementSibling)row.after(row.nextElementSibling);
      b.focus();break;
    }
    case 'add-list':{
      const p=state.lists.find(x=>x.id===$('playlist-select').value);
      if(p&&!p.ids.includes(id))p.ids.push(id);
      persist();close();render();toast('Добавлено в плейлист');break;
    }
    case 'dismiss':state.dismissed.push(id);persist();close();render();toast('Трек скрыт из рекомендаций');break;
    case 'smart-reset':state.dismissed=[];persist();render();toast('Скрытые треки возвращены');break;
    case 'classify':classification();break;
    case 'smart-play':{const ids=recommendations().map(t=>t.id);play(ids[0],ids);break}
    case 'smart-save':{
      const ids=recommendations().map(t=>t.id);
      if(!ids.length){toast('Нет треков для подборки');break}
      const p={id:newListId(),name:'Персональный микс',ids};
      state.lists.push(p);persist();navigate('playlist',p.id);break;
    }
    case 'switch':switchProfile(id);break;
    case 'refresh':refresh(true);break;
    case 'logout':{
      const signingOut=session;
      remember(true);
      if(trustedBrowser && read(trustKey,'')===trustedBrowser)localStorage.removeItem(trustKey);
      bookmarkWrite.finally(()=>{
        if(signingOut!==session)return;
        api('/logout',{method:'POST',keepalive:true}).catch(()=>{});logout();
      });break;
    }
  }
});
document.addEventListener('submit',async e=>{
  const form=e.target;
  const data=new FormData(form);
  const values=Object.fromEntries(data);
  e.preventDefault();
  try{
    switch(form.id){
      case 'profile-form':{
        const name=values.name.trim();
        if(!name||profiles.includes(name))throw Error('Введите уникальное имя');
        profiles.push(name);save(key+'profiles',profiles);switchProfile(name);break;
      }
      case 'source-form':return;

      case 'login-form':{
        if(authPending)break;
        const b=form.querySelector('button');b.disabled=authPending=true;
        try{
          const browser=form.querySelector('#trust-browser')?.checked ? newListId()+newListId() : '';
          if(browser){values.browser=browser;values.timezone=Intl.DateTimeFormat().resolvedOptions().timeZone}
          const result=await api('/login',{method:'POST',referrerPolicy:'same-origin',body:JSON.stringify(values)});
          form.reset();
          if(read(trustKey,''))localStorage.removeItem(trustKey);
          if(result.trustUntil){
            try{save(trustKey,browser)}catch{
              await fetch('/logout',{method:'POST',headers:{Authorization:'Bearer '+result.token}}).catch(()=>{});
              throw Error(ui('trustError'));
            }
          }
          await enterSession(result,browser);
        }catch(error){
          if(values.browser && [400,403].includes(error.status))throw Error(ui('trustError'));
          throw error;
        }finally{b.disabled=authPending=false}
        break;
      }
      case 'track-form':close();await applyReview({action:'track-label',id:form.dataset.id,name:values.title});break;
      case 'class-form':
        if(settings.mode==='api'){await api('/catalog-edits',{method:'POST',body:JSON.stringify({changes:data.getAll('choice').map(x=>JSON.parse(x))})});close();await refresh();break;}
        for(const choice of data.getAll('choice')){
          const p=JSON.parse(choice);
          state.edits[p.id]={artist:p.artist,album:p.album,genre:p.genre};
        }
        persist();close();render();syncPlayer();toast('Классификация сохранена');break;
      case 'list-form':{
        const name=values.name.trim();
        if(!name)throw Error('Введите название');
        let p=state.lists.find(x=>x.id===form.dataset.id);
        if(!p){p={id:newListId()};state.lists.push(p)}
        p.name=name;p.ids=data.getAll('track');
        persist();close();navigate('playlist',p.id);break;
      }
    }
  }catch(err){toast(err.message)}
});
$('toggle').onclick=()=>output!=='phone'?toggleRemote():togglePhone();
$('next').onclick=()=>step(1);
$('prev').onclick=()=>output!=='phone'?remoteAction('prev'):audio.currentTime>4?audio.currentTime=0:step(-1);
for(const name of ['shuffle','repeat'])$(name).onclick=()=>toggleMode(name);
$('queue').onclick=showQueue;
$('now-like').onclick=()=>toggleLike(current);
let volumeTimer=0,seekEditing=false,dragVolume=null;
function cancelRemoteEdit(){
 clearTimeout(volumeTimer);volumeTimer=0;dragVolume=null;volumeEditing=seekEditing=false;
}
function sendVolume(){
 clearTimeout(volumeTimer);volumeTimer=0;volumeEditing=false;
 const value=Math.round(Number($('volume').value)*100);
 if(output!=='phone'&&value!==dragVolume){dragVolume=value;remoteAction('volume',{value})}
}
$('volume').onchange=()=>{
 if(output!=='phone'){sendVolume();dragVolume=null;volumeEditing=false}else phoneVolume();
};
$('volume').oninput=e=>{
 if(output!=='phone'){
  volumeEditing=true;clearTimeout(volumeTimer);volumeTimer=setTimeout(sendVolume,120);return;
 }
 if(volumeWritable){audio.muted=false;audio.volume=Number(e.target.value);phoneVolume()}
};
$('volume').onblur=$('volume').onpointercancel=()=>{clearTimeout(volumeTimer);dragVolume=null;volumeEditing=false};
$('mute').onclick=()=>{if(output!=='phone'){cancelRemoteEdit();remoteAction('volume',{value:remoteState?.volume?0:15});return;}audio.muted=!audio.muted;syncOutputControls()};
$('seek').oninput=e=>{
 if(output!=='phone'){if(remoteState?.seekable)seekEditing=true;return}
 if(Number.isFinite(audio.duration))audio.currentTime=audio.duration*Number(e.target.value)/100;
};
$('seek').onchange=e=>{
 seekEditing=false;
 if(output!=='phone'&&remoteState?.seekable&&remoteState.duration>0)
  remoteAction('seek',{position:remoteState.duration*Number(e.target.value)/100});
};
$('seek').onblur=$('seek').onpointercancel=()=>{seekEditing=false};
audio.addEventListener('pause',()=>{if(output==='phone')remember(true)});
audio.addEventListener('seeked',()=>{if(output==='phone')remember(true)});
document.addEventListener('visibilitychange',()=>{if(document.hidden)remember(true)});
window.addEventListener('pagehide',()=>remember(true));
audio.addEventListener('timeupdate',()=>{
  if(output==='phone'&&!audio.paused)remember();
  time();
  const jump=audio.currentTime-prevTime;
  if(!audio.seeking&&jump>0&&jump<1.25)listened+=jump;
  prevTime=audio.currentTime;
  if(listened>=Math.min(12,audio.duration*.6))mark();
});
audio.addEventListener('seeked',()=>{prevTime=audio.currentTime});
audio.addEventListener('ended',()=>{
  if(output!=='phone'||!audio.ended||audioBindingPending)return;
  phoneEvent('ended');
  try{if(listened>=1)mark()}finally{step(1,true)}
});
for(const event of ['loadedmetadata','emptied'])audio.addEventListener(event,time);
for(const event of ['playing','pause','ended'])audio.addEventListener(event,syncPlayer);
// On the phone, let the native media element own Play/Pause even when JS is suspended.
function bindMediaAction(name,handler){
  try{navigator.mediaSession?.setActionHandler(name,handler)}catch{/* optional action */}
}
let remoteControls=false;
function syncMediaControls(){
  const remote=output!=='phone';
  if(remote===remoteControls)return;
  remoteControls=remote;
  bindMediaAction('play',remote?()=>{
    if(output!=='phone'&&remoteState?.active&&remoteState.status==='pause')remoteAction('resume');
  }:null);
  bindMediaAction('pause',remote?()=>{
    if(output!=='phone'&&remoteState?.active&&remoteState.status==='play')remoteAction('pause');
  }:null);
}
bindMediaAction('nexttrack',()=>step(1));
bindMediaAction('previoustrack',()=>step(-1));

// AudioSession.type may exist without state notifications. Never infer a call
// from visibility, focus or an ordinary pause (including lock-screen Pause).
const phoneSession=navigator.audioSession;
// Opt-in, bounded in-memory playback. No service worker or disk cache.
const phoneBufferKey=()=>key+'phone-buffer:'+scope;
const usePhoneBuffer=()=>read(phoneBufferKey(),true)===true;
let songURL=null,songFetch=null;
function discardPhoneBuffer(){
  songFetch?.abort();songFetch=null;
  if(songURL){URL.revokeObjectURL(songURL);songURL=null}
}
async function fetchSong(url,controller){
  const response=await fetch(url,{signal:controller.signal,cache:'no-store',redirect:'error'});
  const length=Number(response.headers.get('Content-Length'));
  if(response.status!==200||!Number.isSafeInteger(length)||length<1||length>24*1024*1024||response.headers.has('Content-Encoding')){
    controller.abort();throw Error();
  }
  const blob=await response.blob();
  if(blob.size!==length||controller.signal.aborted)throw Error();
  return blob;
}
async function bufferSong(url,request){
  const controller=songFetch=new AbortController();
  const deadline=setTimeout(()=>controller.abort(),9000);
  toast(ui('phoneLoading'));
  try{
    const blob=await fetchSong(url,controller);
    if(request!==playbackRequest)return;
    songURL=URL.createObjectURL(blob);
    if($('toast').textContent===ui('phoneLoading'))$('toast').textContent='';
    return songURL;
  }catch{
    if(request===playbackRequest){phoneEvent('fallback');toast(ui('phoneFallback'))}
    return url;
  }finally{
    clearTimeout(deadline);if(songFetch===controller)songFetch=null;
  }
}
// One additional song at most, in RAM only. A completed handoff must call
// play() inside ended, without waiting for either a ticket or a file read.
let staged=null;
function dropNext(){
  if(!staged)return;
  staged.controller.abort();
  if(staged.url)URL.revokeObjectURL(staged.url);
  staged=null;
}
function takeNext(id){
  if(staged?.url&&staged.id===id&&staged.request===playbackRequest&&usePhoneBuffer()){
    const url=staged.url;staged=null;return url;
  }
  dropNext();return null;
}
async function stageNext(){
  const i=queue.indexOf(current);
  const id=queue[i+1]??(repeat&&!shuffle?queue[0]:null),t=byId(id);
  if(!session||output!=='phone'||!songURL||i<0||!usePhoneBuffer()||!t||t.book||t.local||id===current){dropNext();return}
  if(staged?.id===id&&staged.request===playbackRequest)return;
  dropNext();
  if(audio.paused||audioBindingPending)return;
  const controller=new AbortController();
  const slot=staged={id,controller,request:playbackRequest};
  const deadline=setTimeout(()=>controller.abort(),9000);
  try{
    const stream=await api('/stream-ticket',{method:'POST',body:JSON.stringify({id}),signal:controller.signal});
    if(staged!==slot)return;
    const blob=await fetchSong(settings.url+stream.path,controller);
    if(staged!==slot)return;
    slot.url=URL.createObjectURL(blob);phoneEvent('next-ready');
  }catch{
    if(staged===slot){dropNext();phoneEvent('next-miss')}
  }finally{clearTimeout(deadline)}
}
// Diagnostics stay in tab memory. Never log URLs, metadata or exception text.
const phoneLog=[];
function phoneEvent(name){
  if(output!=='phone'||!session||!current)return;
  const t=audio.currentTime;let ahead=0;
  try{
    const ranges=audio.buffered;
    for(let i=0;i<ranges.length;i++)if(ranges.start(i)<=t&&t<=ranges.end(i))ahead=ranges.end(i)-t;
  }catch{}
  const s=phoneSession?.state;
  const state=['active','inactive','interrupted'].includes(s)?s:'-';
  phoneLog.push([new Date().toISOString().slice(11,23),name,document.hidden?'hidden':'visible',
    audio.src.startsWith('blob:')?(localFiles.has(current)?'local':'buffer'):'stream',audio.paused?'paused':'play',state,
    t.toFixed(1),ahead.toFixed(1),audio.readyState,audio.networkState,audio.error?.code||0].join(' '));
  if(phoneLog.length>40)phoneLog.shift();
}
for(const name of ['playing','pause','waiting','stalled','error','canplay','seeking','seeked'])
  audio.addEventListener(name,()=>phoneEvent(name));
document.addEventListener('visibilitychange',()=>phoneEvent('visibility'));
phoneSession?.addEventListener?.('statechange',()=>phoneEvent('session'));
function showPhoneReport(){
  phoneEvent('report');
  dialog(ui('phoneReport'),'<p>'+esc(ui('phoneInfo'))+'</p><textarea id="phone-report" rows="12" readonly spellcheck="false" style="width:100%" aria-label="'+esc(ui('phoneReport'))+'"></textarea>');
  $('phone-report').value=['UTC event tab mode player session pos_s ahead_s ready net error',...phoneLog].join('\n');
}
let priorType=null,playingLocally=false,interruption=null;
function preparePhone(){
  // Match the native baseline if the browser reports changes without a usable state.
  if(!phoneSession||priorType!==null||!['active','inactive','interrupted'].includes(phoneSession.state))return;
  try{
    const type=phoneSession.type;
    phoneSession.type='playback';priorType=type;
  }catch{/* native audio still works without a session hint */}
}
function pausePhone(){
  if(!audio.paused)phoneEvent('app-pause');
  interruption=null;playingLocally=false;audio.pause();
  if(audioBindingPending){
    ++playbackRequest;audioBindingPending=false;discardPhoneBuffer();
    audio.removeAttribute('src');audio.load();
    if($('toast').textContent===ui('phoneLoading'))$('toast').textContent='';
  }
}
function releasePhone(){
  dropNext();audioBindingPending=false;pausePhone();discardPhoneBuffer();
  if(priorType!==null){
    try{if(phoneSession.type==='playback')phoneSession.type=priorType}catch{/* optional */}
    priorType=null;
  }
}
function rememberInterruption(){
  if(playingLocally&&output==='phone'&&current&&!audio.ended&&!audio.error)
    interruption={request:playbackRequest,id:current,src:audio.src};
}
audio.addEventListener('playing',()=>{
  if(!audio.paused){playingLocally=output==='phone';interruption=null;if(!audioBindingPending)stageNext()}
});
audio.addEventListener('pause',()=>{
  if(!audio.paused)return;
  // The pause event can precede the session's statechange callback.
  if(phoneSession?.state==='interrupted')rememberInterruption();
  playingLocally=false;
});
phoneSession?.addEventListener?.('statechange',()=>{
  if(phoneSession.state==='interrupted'){
    if(!audio.paused)rememberInterruption();
    return;
  }
  resumeInterruptedPhone();
});
function resumeInterruptedPhone(){
  if(!interruption||!['active','inactive'].includes(phoneSession?.state))return;
  const saved=interruption;interruption=null;
  if(output!=='phone'||saved.request!==playbackRequest||saved.id!==current||saved.src!==audio.src||
     !audio.paused||audio.ended||audio.error)return;
  // Only one attempt, on the same element. Never reload or seek the track.
  audio.play().catch(e=>{
    if(saved.request===playbackRequest&&e.name!=='AbortError'&&audio.paused)toast(ui('resumeBlocked'));
  });
}
// After a page freeze, sample an already observed interruption. Visibility
// alone is not permission to play: native/Bluetooth pauses must stay paused.
function onPhoneReturn(){if(!document.hidden)resumeInterruptedPhone()}
document.addEventListener('visibilitychange',onPhoneReturn);
window.addEventListener('pageshow',onPhoneReturn);
window.addEventListener('resize',draw);
tracks=[];state=defaultState();applyDesign('classic');
render();
queueMicrotask(resumeBrowser);

let downloadPolling=false;
async function downloadRefresh(){
 if(view!=='downloads'||downloadPolling)return;
 downloadPolling=true;
 try{const d=await api('/downloads');if(view!=='downloads'||!$('torrent-controls'))return;
 const dest=$('storage-dest');
 if(dest&&!importRunning){
  const target=$('destination'),list=d.locations||[],label=dest.closest('label');let note=$('save-directory');
  if(!note){note=document.createElement('p');note.id='save-directory';label.after(note)}
  const fill=()=>{const old=dest.value,rows=list.filter(x=>x.media===target.value);dest.replaceChildren();
   if(!d.external_only)dest.add(new Option(ui('target'),''));for(const row of rows)dest.add(new Option(row.path,row.id));
   if(old&&rows.some(x=>x.id===old))dest.value=old;
   label.style.display=dest.options.length>1?'':'none';note.textContent=dest.options.length===1?dest.options[0].text:dest.options.length?'':({ru:'Нет папки с правом записи. Откройте настройки хранилищ.',uk:'Немає папки для запису. Відкрийте налаштування сховищ.',pl:'Brak zapisu. Sprawdź ustawienia pamięci.'}[language]||'No writable folder. Open storage settings.');
   $('torrent-controls').disabled=!d.rpc||!dest.options.length;$('import-go').disabled=!d.intake||!dest.options.length||importRunning;
  };fill();target.onchange=()=>{downloadTarget=target.value;fill()};
 }
 $('torrent-controls').querySelector('.download-speed').style.display=d.shared||!d.rpc?'none':'';
 $('import-controls').disabled=importRunning;if(importRunning)$('import-go').disabled=true;
 if(!d.intake&&!importRunning)$('intake-info').textContent=ui('readonly');
 if(!d.rpc&&!d.rights?.includes('manage'))d.error='Transmission · '+ui('inactive');renderDownloadRows(d);
 if(!$('dl-down').dataset.loaded){for(const k of ['down','up'])$('dl-'+k).value=d.limits[k]??'';$('dl-down').dataset.loaded='1';}
 }catch(e){if($('download-error'))$('download-error').textContent=e.message}
 finally{downloadPolling=false}
}
function renderDownloadRows(d){
 const body=$('download-jobs');if(!body)return;
 $('download-error').textContent=d.error||(!Object.keys(d.jobs).length?'Очередь пуста':'');
 const rows=new Map([...body.rows].map(r=>[r.dataset.id,r]));
 for(const [id,j] of Object.entries(d.jobs)){
  let row=rows.get(id);
  if(!row){row=document.createElement('tr');row.dataset.id=id;for(let i=0;i<6;i++)row.append(document.createElement('td'));body.append(row)}
  rows.delete(id);
  const values=[(j.name||id)+' · '+(j.shared?ui('sharedQueue'):ui(j.target==='books'?'books':'musicTarget')),[d.shared&&!d.rights?ui('queue_'+j.status):translateUiMessage(j.status),j.reason&&window.sonicBeta[j.reason]?ui(j.reason):translateUiMessage(j.error)].filter(Boolean).join(' · '),Number(j.percent||0).toFixed(1),((j.down||0)/1024).toFixed(1),((j.up||0)/1024).toFixed(1)];
  values.forEach((v,i)=>{
    const cell=row.cells[i];if(cell.textContent!==v)cell.textContent=v;
    if(i>1)cell.dataset.caption=body.closest('table').tHead.rows[0].cells[i].textContent;
  });
  const paused=j.paused||j.status==='Пауза',retry=j.status==='error'||j.reason==='importFailed';
  const actions=j.shared?[]:[['pause',translateUiMessage('Пауза'),!!j.local_cleaned||paused],['resume',retry?ui('jobRetry'):translateUiMessage('Пуск'),!!j.local_cleaned||(!paused&&!retry)]];
  if(!j.shared||d.detach)actions.push([d.detach?'detach':'remove',ui('detachJob'),j.status==='importing']);
  if(d.rights&&!d.rights.includes('manage'))actions.length=0;
  const signature=JSON.stringify(actions);
  if(row.cells[5].dataset.actions!==signature){
   const buttons=document.createElement('div');buttons.className='row-actions';
   for(const [action,label,disabled] of actions){const b=document.createElement('button');b.className='secondary';b.textContent=label;b.disabled=disabled;b.onclick=()=>['detach','remove'].includes(action)?confirmDetach(action,id,j.name):downloadAction(action,id);buttons.append(b)}
   row.cells[5].replaceChildren(buttons);row.cells[5].dataset.actions=signature;
  }
 }
 for(const row of rows.values())row.remove();
}
function confirmDetach(action,id,name){
 const active=session;
 dialog(ui('detachJob')+'?',`<p data-metadata>${esc(name||id)}</p><p>${ui('detachInfo')}</p><button id="detach-yes" class="primary">${ui('detachJob')}</button>`);
 $('detach-yes').onclick=()=>{close();if(active===session)downloadAction(action,id,{confirm:true})};
}
async function downloadAction(action,id,extra={}){
 const active=session;
 try{
   const response=await api('/downloads',{method:'POST',signal:AbortSignal.timeout(60000),body:JSON.stringify({action,id,...extra})});
   if(active===session){
     await downloadRefresh();
     if(response?.ok===false){
       const reason=['duplicateJob','diskFull','selection','noAudio'].includes(response.reason)?response.reason:'jobFailed';
       if(action!=='add')toast(ui(reason));return reason;
     }
     return true;
   }
 }catch(e){if(active===session){toast(ui('jobFailed'));await downloadRefresh()}}
 return false;
}
async function downloadAdd(){
 const input=$('torrent-file'),f=input.files[0],btn=$('torrent-add'),info=$('torrent-info'),active=session,target=$('destination').value;
 if(!f||!f.size||f.size>2000000||!f.name.toLowerCase().endsWith('.torrent')){info.textContent=ui('pickTorrent');return}
 btn.disabled=true;info.textContent='…';
 try{
   const b=new Uint8Array(await f.arrayBuffer());let s='';
   for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));
   if(active!==session)return;
   const ok=await downloadAction('add',null,{torrent:btoa(s),target,location:$('storage-dest')?.value||''});
   info.textContent=ui(ok===true?'queuedOk':ok||'jobFailed');if(ok===true)input.value='';
 }catch{info.textContent=ui('jobFailed')}finally{btn.disabled=false}
}
function downloadLimits(){downloadAction('limits',null,Object.fromEntries(['down','up'].map(k=>[k,$('dl-'+k).value===''?null:Number($('dl-'+k).value)])))}
setInterval(()=>{if(session&&view==='downloads'&&document.visibilityState==='visible')downloadRefresh()},3500);
let importRunning=false;

function chosenAudio(){
 return [...$('import-files').files,...$('import-folder').files].filter(f=>/\.(mp3|wav|flac|m4a|ogg|opus|aac|webm|m4b)$/i.test(f.name));
}
function indexSelection(){
 if(importRunning)return;
 const books=$('destination').value==='books',files=chosenAudio();
 if(!files.length)return toast(ui('pickAudio'));
 files.sort((a,b)=>(a.webkitRelativePath||a.name).localeCompare(b.webkitRelativePath||b.name,language,{numeric:true}));
 const folders=new Set(),batch=++localSerial;
 for(const f of files){
   const path=f.webkitRelativePath||f.name,dir=path.slice(0,-f.name.length).replace(/\/$/,'');
   const folder=dir?`USB · ${batch} / ${dir}`:`USB · ${batch} /`;
   if(!dir)localBatches.set(folder,batch);
   const id='local-'+batch+'-'+localFiles.size;
   const item={id,local:true,book:books,folder,
     get album(){return dir.split('/').pop()||ui('localSelection')},
     get artist(){return ui('thisTab')},
     title:f.name.replace(/\.[^.]+$/,''),duration:0,codec:f.name.split('.').pop(),file:f};
   localFiles.set(id,item);folders.add(folder);
   if(books)bookMap.set(id,item);
 }
 folderTree=false;
 if(folders.size>1)return navigate(books?'books':'folders');
 const [folder]=folders;
 if(books)navigate('books',folder);else navigate('group',JSON.stringify(['folder',folder]));
}
function clearLocal(){
 if(localFiles.has(current))stop();
 queue=queue.filter(id=>!localFiles.has(id));if(originalQueue)originalQueue=originalQueue.filter(id=>!localFiles.has(id));
 for(const t of localFiles.values()){
   if(t.src)URL.revokeObjectURL(t.src);
   if(t.book){bookMap.delete(t.id);delete bookMarks[t.folder]}
   folderMemory.delete(t.folder);
 }
 localFiles.clear();localMarks.clear();localBatches.clear();
}
function importPanel(){
 return `<section class="intake-zone">
 <label class="dl-target">${ui('target')} <select id="destination" onchange="downloadTarget=this.value" ${importRunning?'disabled':''}><option value="music">${ui('musicTarget')}</option><option value="books" ${downloadTarget==='books'?'selected':''}>${ui('books')}</option></select></label>
 <label class="dl-target">${({ru:'Место сохранения',pl:'Miejsce zapisu',uk:'Місце збереження'})[language]||'Save to'} <select id="storage-dest"><option value="">${({ru:'Основной архив',uk:'Основний архів',pl:'Główne archiwum'})[language]||'Primary archive'}</option></select></label>
 <div class="dl-columns"><section id="local-panel" class="panel intake"><h3>${ui('sourceFiles')}</h3>
 <p class="subtle">${ui('places')}</p><fieldset id="import-controls" ${importRunning?'disabled':''}>
 <label>${({ru:'Подпапка внутри папки загрузок',uk:'Підпапка завантажень',pl:'Podfolder przesyłania'})[language]||'Subfolder inside upload folder'}<input id="upload-subdir" maxlength="480" placeholder="Artist/Album"></label>
 <label>${ui('pickFiles')}<input type="file" id="import-files" multiple accept="audio/*,.m4b,.opus,.flac,.wav,.mp3,.ogg"></label>
 <label>${ui('sourceFolder')}<input type="file" id="import-folder" webkitdirectory multiple></label>
 <div class="dl-buttons"><button class="primary" disabled id="import-go" onclick="copySelection()">${ui('copyAudio')}</button>
 <button class="secondary" id="local-index" onclick="indexSelection()">${ui('indexOnly')}</button></div></fieldset>
 <p class="subtle">${ui('tabOnly')}</p>${localFiles.size?`<button id="local-clear" class="link" onclick="clearLocal();render()">${ui('clearLocal')} · ${localFiles.size}</button>`:''}
 <p id="intake-info" role="status"></p></section>
 <fieldset id="torrent-controls" disabled class="panel"><h3>BitTorrent</h3><p class="subtle">${ui('torrentHint')}</p>
 <label>${ui('torrentFile')}<input id="torrent-file" type="file" accept=".torrent"></label>
 <button class="primary" id="torrent-add" onclick="downloadAdd()">${ui('addTorrent')}</button><p id="torrent-info" role="status"></p>
 <div class="download-speed" style="display:none"><label>Загрузка, КиБ/с<input id="dl-down" type="number" min="1"></label><label>Отдача, КиБ/с<input id="dl-up" type="number" min="1"></label><button class="secondary" onclick="downloadLimits()">Сохранить лимиты</button></div></fieldset></div>
 <p id="download-error" role="status"></p><div class="download-table-wrap" tabindex="0" aria-label="Очередь загрузок, горизонтальная прокрутка"><table class="download-table"><thead><tr><th>Название</th><th>Статус</th><th>Прогресс, %</th><th>↓ КиБ/с</th><th>↑ КиБ/с</th><th>Действия</th></tr></thead><tbody id="download-jobs"></tbody></table></div></section>`;
}
async function copySelection(){
 const active=session,target=$('destination').value,info=$('intake-info');
 const files=chosenAudio();
 if(importRunning||!files.length)return toast(ui('pickAudio'));
 const send=body=>{if(session!==active)throw Error();return api('/import',{method:'POST',body:JSON.stringify(body),signal:AbortSignal.timeout(300000)})};
 const selectedLocation=$('storage-dest')?.value||'';let upload,done=0;importRunning=true;$('import-controls').disabled=true;$('destination').disabled=true;
 try{
   for(const f of files){
     const sub=$('upload-subdir')?.value.trim()||'';const path=(sub?sub+'/':'')+(f.webkitRelativePath||f.name);
     upload=(await send({action:'begin',target,path,size:f.size,location:selectedLocation})).upload;
     for(let offset=0;offset<f.size;){
       info.textContent=`${done+1}/${files.length} · ${path} · ${Math.floor(100*offset/f.size)}%`;
       const buf=new Uint8Array(await f.slice(offset,offset+1048576).arrayBuffer());let binary='';
       for(let j=0;j<buf.length;j+=8192)binary+=String.fromCharCode(...buf.subarray(j,j+8192));
       const ack=await send({action:'chunk',upload,offset,chunk:btoa(binary)});
       if(ack.offset!==offset+buf.length)throw Error();offset=ack.offset;
     }
     await send({action:'finish',upload});done++;upload=null;
   }
   info.textContent=ui('copied')+': '+done;
 }catch{
   if(upload&&active===session)await send({action:'cancel',upload}).catch(()=>{});
   info.textContent=ui('copyFailed')+' · '+(files[done]?.name||'')+' · '+ui('copied')+': '+done;
 }finally{
   importRunning=false;
   if(active===session){
     if($('destination'))$('destination').disabled=false;
     if(done&&target==='books')await loadBooks();
     if(done&&target==='music')await refresh();
     if(view==='downloads'){await downloadRefresh();if($('intake-info'))$('intake-info').textContent=info.textContent;if($('destination'))$('destination').value=target}
   }
 }
}

// Execute transport writes in issue order. Ignore polls that straddle a write.
let remoteWrites=Promise.resolve(),pendingWrites=0,pollSerial=0,volumeSerial=0;
// Show a pending transfer, not simulated playback. Never replay Next.
function sameCastWait(){return !!castWait && castWait.device===output && castWait.auth===session}
function waitingForCast(){return sameCastWait() && !castWait.expired}
function paintCastWait(){
 const busy=waitingForCast(),bar=document.querySelector('.transport');
 if(!busy && !bar.hasAttribute('aria-busy'))return;
 if(busy)bar.setAttribute('aria-busy','true');else bar.removeAttribute('aria-busy');
 for(const id of ['next','prev','toggle','start'])$(id).disabled=busy;
 if(busy)$('output-status').textContent=translateUiMessage('Подключение…');
}
function clearCastWait(){
 clearTimeout(castWait?.timer);castWait=null;paintCastWait();
}
function beginCastWait(pending){
 clearTimeout(castWait?.timer);
 const wait=castWait={device:output,auth:session,pending};
 paintCastWait();
 wait.timer=setTimeout(()=>{
  if(castWait!==wait)return;
  // Repeated loading snapshots must not re-arm the same deadline.
  wait.expired=true;paintCastWait();
  if(output===wait.device && session===wait.auth)pollRemote();
 },35000);
 return wait;
}
function remoteAction(action,extra={}){
 const device=output,auth=session,body=JSON.stringify({action,device,...extra});
 const transfer=device.startsWith('cast:') && ['next','prev','play','select','resume'].includes(action);
 if(transfer && waitingForCast())return Promise.resolve(false);
 const wait=transfer?beginCastWait(true):null;
 const volumeId=action==='volume'?++volumeSerial:0;
 remoteVersion++;pendingWrites++;
 async function send(){
  try{
   if(auth!==session||device!==output||device==='phone'||(volumeId&&volumeId!==volumeSerial))return false;
   const result=await api(device==='arylic'?'/arylic':'/device-player',{method:'POST',body,signal:AbortSignal.timeout(device.startsWith('cast:')?30000:18000)});
   if(device!==output||auth!==session)return false;
   if(wait)wait.pending=false;
   remoteState=result;showRemote();
   if(result.status==='load')setTimeout(()=>{if(device===output&&auth===session&&remoteState?.status==='load')pollRemote()},450);
   return true;
  }catch(e){if(device===output&&auth===session){toast(e.message);$('output-status').textContent=e.message}return false}
  finally{
   pendingWrites--;remoteVersion++;
   if(wait?.pending && castWait===wait){
    clearCastWait();
    if(device===output && auth===session)pollRemote();
   }
  }
 }
 remoteWrites=remoteWrites.then(send,send);return remoteWrites;
}
let remoteObserved=0;
function showRemote(){
 if(output==='phone'||!remoteState)return;
 const r=remoteState;remoteObserved=performance.now();
 if(output.startsWith('cast:') && !castWait?.pending){
  if(r.active && r.status==='load'){
   if(!sameCastWait())beginCastWait(false);
  }else if(castWait)clearCastWait();
 }
 // A scrub started for the previous item must not freeze the next timeline.
 if(current!==r.queue[r.index]||r.status==='load')seekEditing=false;
 if(remotePreview&&!r.active){syncOutputControls();return}
 remotePreview=restorePoint=null;
 current=r.queue[r.index]||'';queue=r.queue;
 if(r.status==='play')remember();else if(r.status==='pause'&&ownedOutput===output)remember();
 $('output-status').textContent=translateUiMessage(r.error||({play:'Играет',pause:'Пауза',stop:'Остановлен',load:'Подключение…'}[r.status]||r.status));
 $('seek').disabled=!r.seekable;syncOutputControls();
 $('elapsed').textContent=format(r.position);$('duration').textContent=format(r.duration);
 if(!seekEditing)$('seek').value=r.duration?r.position/r.duration*100:0;

 syncPlayer();
}
$('output').onchange=async e=>{
 const value=e.target.value;
 if(output===value)return;
 cancelRemoteEdit();
 if(pendingWrites){await remoteWrites;if(!session||$('output').value!==value)return}
 remember(true);ownedOutput='';restorePoint=remotePreview=null;
 if(value!==output&&output!=='phone'&&remoteState?.active&&!(output.startsWith('cast:')&&remoteState.status==='pause')){
  try{await api(output==='arylic'?'/arylic':'/device-player',{method:'POST',body:JSON.stringify({action:'stop',device:output})})}catch(err){toast('Прежнее устройство не отвечает; переключаю выход.')}
 }
 output=value;remoteState=null;current='';queue=[];playbackRequest++;releasePhone();audio.removeAttribute('src');audio.load();$('volume').value=audio.volume;syncPlayer();
 remoteVersion++;originalQueue=null;volumeEditing=false;$('seek').disabled=output!=='phone';syncOutputControls();
 if(output!=='phone')await pollRemote();
 else{$('output-status').textContent='';current='';queue=[];syncPlayer();time()}
 if(output===value)restoreOutput();
};
let pollFlight=null;
function pollRemote(){
 if(output==='phone'||!session||pendingWrites)return;
 if(pollFlight?.device===output&&pollFlight.version===remoteVersion)return pollFlight.request;
 const flight={device:output,version:remoteVersion};
 pollFlight=flight;
 flight.request=readRemote().finally(()=>{if(pollFlight===flight)pollFlight=null});
 return flight.request;
}
async function readRemote(){
 const requested=output,version=remoteVersion,serial=++pollSerial;
 try{
   const result=await api(remoteEndpoint());if(output!==requested||version!==remoteVersion||serial!==pollSerial)return;
   remoteState=result;showRemote();return true;
 }catch(e){if(output===requested&&version===remoteVersion&&serial===pollSerial)$('output-status').textContent=e.message}
}
setInterval(pollRemote,1500);
// Smooth the position between reports without polling or waking a receiver.
function remotePosition(now=performance.now()){
 const r=remoteState;
 return Math.min(r.duration||Infinity,(r.position||0)+(r.status==='play'?Math.min(2.5,Math.max(0,now-remoteObserved)/1000):0));
}
setInterval(()=>{
 if(output==='phone'||document.hidden||seekEditing||!remoteState?.active||remoteState.status!=='play')return;
 const pos=remotePosition(),label=format(pos);
 if($('elapsed').textContent!==label)$('elapsed').textContent=label;
 if(remoteState.duration>0)$('seek').value=pos/remoteState.duration*100;
 window.deck?.update();
},250);

let toggleFlight=null;
function toggleRemote(playOnly=false){
 if(waitingForCast())return Promise.resolve(false);
 if(toggleFlight?.device===output&&toggleFlight.auth===session)return toggleFlight.promise;
 const flight={device:output,auth:session};toggleFlight=flight;
 flight.promise=performToggle(playOnly).finally(()=>{if(toggleFlight===flight)toggleFlight=null});
 return flight.promise;
}
async function performToggle(playOnly){
 try{
  const device=output;await remoteWrites;
  if(device!==output||!session)return;
  if(!remoteState&&!await pollRemote())return;
  if(device!==output||!session||!remoteState)return;
  if(!remoteState.active&&restorePoint)return play(current,queue,restorePoint.position);
  if(!remoteState.active){const id=queue.includes(current)?current:queue[0];return id?remoteAction('select',{id}):play(tracks[0]?.id,tracks.map(t=>t.id))}
  if(playOnly&&remoteState.status==='play')return;
  if(!['play','pause'].includes(remoteState.status))return toast(translateUiMessage('Подключение…'));
  await remoteAction(remoteState.status==='play'?'pause':'resume');
 }catch(e){toast(e.message)}
}

const playlistEqual=(a,b)=>JSON.stringify([a.name,a.ids])===JSON.stringify([b.name,b.ids]);
function cachePlaylists(){save(key+'user:'+scope,state);save(key+'playlist-base:'+scope,playlistBase);save(key+'playlist-pending:'+scope,playlistDirty)}
async function loadPlaylists(){
 const active=session;playlistReady=false;
 const local=JSON.parse(JSON.stringify(state.lists));
 let remote=await api('/playlists');if(session!==active)return;
 const previous=read(key+'playlist-base:'+scope,[]);
 const pending=read(key+'playlist-pending:'+scope,false);
 let changes=local.filter(p=>!remote.lists.some(r=>r.id===p.id)&&!Object.hasOwn(remote.deleted,p.id)).map(p=>({...p,revision:0}));
 let deleted=[];
 if(pending){
  changes=local.filter(p=>!previous.some(b=>b.id===p.id&&playlistEqual(p,b))).map(p=>({...p,revision:previous.find(b=>b.id===p.id)?.revision||0}));
  deleted=previous.filter(b=>!local.some(p=>p.id===b.id)).map(b=>({id:b.id,revision:b.revision}));
 }
 if(changes.length||deleted.length){
  save(key+'playlist-migration:'+scope,{at:Date.now(),lists:local});
  try{remote=await api('/playlists',{method:'POST',body:JSON.stringify({changes,deleted})})}
  catch(e){
   if(e.status!==409)throw e;
   const copies=changes.map(p=>({...p,id:newListId(),name:p.name+' (копия)',revision:0}));
   remote=await api('/playlists',{method:'POST',body:JSON.stringify({changes:copies})});
   toast('Несохранённые изменения перенесены отдельной копией.');
  }
 }
 if(session!==active)return;
 state.lists=remote.lists;playlistBase=JSON.parse(JSON.stringify(remote.lists));playlistReady=true;playlistDirty=false;cachePlaylists();
}
async function pushPlaylists(){
 if(!session||!playlistReady||playlistBusy||!playlistDirty)return;
 playlistBusy=true;const active=session;
 const wanted=JSON.parse(JSON.stringify(state.lists));const base=JSON.parse(JSON.stringify(playlistBase));
 const changes=wanted.filter(p=>!base.some(b=>b.id===p.id&&playlistEqual(p,b))).map(p=>({...p,revision:base.find(b=>b.id===p.id)?.revision||0}));
 const deleted=base.filter(b=>!wanted.some(p=>p.id===b.id)).map(b=>({id:b.id,revision:b.revision}));
 playlistDirty=false;
 try{
  if(!changes.length&&!deleted.length)return;
  const remote=await api('/playlists',{method:'POST',body:JSON.stringify({changes,deleted})});if(session!==active)return;
  playlistBase=JSON.parse(JSON.stringify(remote.lists));
  if(JSON.stringify(state.lists)===JSON.stringify(wanted))state.lists=remote.lists;
  else{playlistDirty=true;for(const p of remote.lists)if(!base.some(b=>b.id===p.id)&&!state.lists.some(x=>x.id===p.id))state.lists.push(p)}
  cachePlaylists();if(['playlists','playlist'].includes(view))render();
 }catch(e){
  if(session!==active)return;
  playlistDirty=true;
  if(e.status===409){
   const remote=await api('/playlists');if(session!==active)return;
   save(key+'playlist-conflict:'+scope,{at:Date.now(),lists:state.lists});
   const copies=state.lists.filter(p=>!base.some(b=>b.id===p.id&&playlistEqual(p,b))).map(p=>({...p,id:newListId(),name:p.name+' (копия)',revision:0}));
   state.lists=[...remote.lists,...copies];playlistBase=JSON.parse(JSON.stringify(remote.lists));cachePlaylists();render();
   toast('Плейлист изменён на другом устройстве. Ваш вариант сохранён отдельной копией.');
  }else toast('Не удалось синхронизировать плейлисты. Локальная копия сохранена.');
 }finally{
  playlistBusy=false;if(playlistDirty&&session===active)playlistTimer=setTimeout(pushPlaylists,1500);
 }
}
async function pullPlaylists(){
 if(!session||!playlistReady||playlistBusy||document.visibilityState!=='visible')return;
 if(playlistDirty){await pushPlaylists();return}
 const active=session;playlistBusy=true;
 try{const remote=await api('/playlists');if(session!==active||playlistDirty)return;
  const changed=JSON.stringify(remote.lists)!==JSON.stringify(state.lists);
  state.lists=remote.lists;playlistBase=JSON.parse(JSON.stringify(remote.lists));cachePlaylists();if(changed&&['playlists','playlist'].includes(view))render();
 }catch{/* Offline changes remain local until the next successful sync. */}finally{playlistBusy=false}
}
setInterval(pullPlaylists,5000);
window.addEventListener('focus',pullPlaylists);
document.addEventListener('visibilitychange',pullPlaylists);

function remoteEndpoint(){return output==='arylic'?'/arylic':'/device-player?device='+encodeURIComponent(output)}
let deviceSnapshot={saved:[],found:[],errors:[]};
async function refreshDevices(){
 if(!session)return;
 try{const before=deviceSnapshot.enabled;deviceSnapshot=await api('/devices');if(view==='devices'&&before!==deviceSnapshot.enabled)render();renderDevices()}catch(e){if($('device-search-status'))$('device-search-status').textContent=e.message}
}
function renderDevices(){
 const select=$('output'),selected=select.value;
 if(document.activeElement!==select || deviceSnapshot.saved.length+1!==select.options.length){select.replaceChildren();for(const [id,name] of [['phone',translateUiMessage('Этот телефон')],...(deviceSnapshot.arylic_configured?[['arylic',translateUiMessage('Моя система')]]:[]),...deviceSnapshot.saved.map(d=>[d.id,d.name+(d.available?'':' — '+translateUiMessage('Недоступно'))])]){const o=document.createElement('option');o.value=id;o.textContent=name;select.append(o)}
 select.value=[...select.options].some(o=>o.value===selected)?selected:'phone';}
 if(view!=='devices'||!$('device-saved')||document.activeElement?.matches('.tv-mode:not(:disabled)'))return;
 if($('device-search-status'))$('device-search-status').textContent=deviceSnapshot.scanning?ui('scanning'):deviceSnapshot.errors.length?deviceSnapshot.errors.map(translateUiMessage).join('; '):deviceSnapshot.found.length?ui('found'):'';
 for(const [target,items,saved] of [['device-saved',deviceSnapshot.saved,true],['device-found',deviceSnapshot.found,false]]){
  const box=$(target);if(!box)continue;box.replaceChildren();for(const d of items){const panel=document.createElement('article');panel.className='panel';const name=document.createElement('strong'),type=document.createElement('p'),b=document.createElement('button');name.textContent=d.name;type.textContent=d.type+' · '+translateUiMessage(d.available?'Доступно':'Недоступно');b.className='secondary';const exists=deviceSnapshot.saved.some(x=>x.id===d.id);b.textContent=translateUiMessage(saved?'Удалить':exists?'Добавлено':'Добавить');b.disabled=!saved&&exists;b.onclick=()=>deviceAction(saved?'remove':'add',d.id);panel.append(name,type);
  if(saved){const pick=document.createElement('button');pick.className='primary';if(d.id===output)panel.dataset.selected='true';pick.textContent=d.id===output?ui('active'):ui('useOutput');pick.disabled=!d.available||d.id===output;pick.onclick=()=>{select.value=d.id;select.dispatchEvent(new Event('change'));renderDevices()};panel.append(pick)}
  if(me?.role==='admin'){panel.append(b);if(saved&&d.video)tvPicker(panel,d)}box.append(panel)}
 }
}
async function searchDevices(){await deviceAction('search')}
async function deviceAction(action,id){
 try{
  if(action==='remove'&&output===id){cancelRemoteEdit();if(pendingWrites)await remoteWrites;if(remoteState?.active)await api('/device-player',{method:'POST',body:JSON.stringify({device:id,action:'stop'})});output='phone';audio.pause();current='';queue=[];$('seek').disabled=false;remoteVersion++;volumeEditing=false;originalQueue=null;remoteState=null;syncOutputControls();syncPlayer();time();$('output-status').textContent='';$('output').value='phone';}deviceSnapshot=await api('/devices',{method:'POST',body:JSON.stringify({action,id})});renderDevices()}
 catch(e){toast(e.message)}
}
let deviceRefreshTicks=0;
setInterval(()=>{if(session&&document.visibilityState==='visible'&&(view==='devices'||deviceSnapshot.scanning||++deviceRefreshTicks>=7)){deviceRefreshTicks=0;refreshDevices()}},1500);

// Shorten display names only; IDs, stream lookup and Properties use the real paths.
const nasImport=/^@sample\/Torrents\/[a-fA-F0-9]{40}(?:\/(.*))?$/;
function isTransport(path){
 const name=path.split('/').pop().toLowerCase();
 return name==='torrent'||name==='torrents'||(name&&name===folderData.torrent_dir?.toLowerCase());
}
function visiblePath(path){
 const parts=path.split('/');
 return parts.filter((part,i)=>!(i&&isTransport(parts[i-1])&&/^[a-f0-9]{40}$/i.test(part))).join('/');
}
function folderMatch(path,parent){return path===parent||(isTransport(parent)&&visiblePath(path)===parent)}
function folderCaption(path,label){
 if(/^@extra-[^/]+\//.test(path)){
   const parts=path.split('/').slice(1);
   if(isTransport(parts[0])&&/^[a-f0-9]{40}$/i.test(parts[1]||''))parts.splice(0,2);
   return parts.join(' / ')||tracks.find(t=>t.folder===path&&t.album)?.album||ui('album');
 }
 const clean=visiblePath(path);
 if(clean!==path&&!nasImport.test(path)&&!path.startsWith('Torrents/')){
   if(/\/[a-f0-9]{40}$/i.test(path))return tracks.find(t=>t.folder===path&&t.album)?.album||ui('album');
   return clean.split('/').pop();
 }
 if(localBatches.has(path))return localCaption(path);
 const imported=path.match(nasImport);
 if(imported)return imported[1]?.split('/').join(' / ')||tracks.find(t=>t.folder===path&&t.album)?.album||ui('album');
 if(label)return label;
 const parts=path.split('/');if(parts[0]==='Torrents'&&/^[a-f0-9]{40}$/i.test(parts[1]||''))return parts.slice(2).join(' / ')||ui('album');
 return path;
}
function folderName(path){
 if(localBatches.has(path))return localCaption(path);
 const record=folderData.folders.find(f=>f.path===path)||[...folderMemory.values()].find(f=>f.path===path);
 return record?.label||folderCaption(path);
}
function folderChildren(parent){
 if(isTransport(parent)){
   return folderData.folders.filter(f=>{
     if(!f.path.startsWith(parent+'/'))return false;
     const parts=f.path.slice(parent.length+1).split('/');
     return parts.length===(/^[a-f0-9]{40}$/i.test(parts[0])?2:1);
   }).sort((a,b)=>a.label.localeCompare(b.label,language,{numeric:true}));
 }
 const direct=folderData.folders.filter(f=>f.path.startsWith(parent+'/')&&!f.path.slice(parent.length+1).includes('/'));
 if(parent!=='@sample')return direct;
 // Skip the transport directories. Preserve non-hash folders, loose tracks and distinct IDs.
 const wrapper='@sample/Torrents',withMusic=new Set(tracks.map(t=>t.folder));
 if(withMusic.has(wrapper)||[...withMusic].some(p=>p.match(nasImport)&&!p.match(nasImport)[1]))return direct;
 const visible=direct.filter(f=>f.path!==wrapper);
 for(const f of folderData.folders){
   if(!f.path.startsWith(wrapper+'/'))continue;
   const tail=f.path.slice(wrapper.length+1),match=f.path.match(nasImport);
   if(!match){if(!tail.includes('/')&&!withMusic.has(wrapper))visible.push(f);continue}
   if(!match[1]){if(withMusic.has(f.path))visible.push(f);continue}
   const hashRoot=f.path.slice(0,f.path.lastIndexOf('/'));
   if(!match[1].includes('/')&&!withMusic.has(hashRoot))visible.push(f);
 }
 return visible.sort((a,b)=>a.label.localeCompare(b.label,language,{numeric:true}));
}
function musicFolders(list){
 const counts=new Map();
 for(const t of list)if(t.folder&&t.folder!=='.')counts.set(t.folder,(counts.get(t.folder)||0)+1);
 const byPath=new Map(folderData.folders.map(f=>[f.path,f]));
 return [...counts].map(([path,count])=>{
   const record=byPath.get(path)||{id:path,path,label:folderCaption(path),protected:true};
   folderMemory.set(record.id,record);
   return {...record,count};
 }).sort((a,b)=>a.label.localeCompare(b.label,language,{numeric:true}));
}
function topFolderRecords(){
 return folderData.folders.filter(f=>{
  const p=f.path.split('/');
  if(p[0]==='Torrents')return /^[a-f0-9]{40}$/i.test(p[1]||'')?p.length===3||(p.length===2&&tracks.some(t=>t.folder===f.path)):p.length===2;
  return p.length===1;
 }).sort((a,b)=>a.label.localeCompare(b.label));
}
function fileCheckbox(kind,id,label,disabled=false){
 const key=kind+':'+id;
 return '<label class="file-check"><input type="checkbox" data-file-kind="'+kind+'" data-file-id="'+esc(id)+'" data-file-label="'+esc(label)+'" '+(fileSelection.has(key)?'checked ':'')+(disabled?'disabled ':'')+'aria-label="'+esc(translateUiMessage('Выбрать'))+' '+esc(label)+'"></label>';
}
function folderCards(folders){return '<div class="tiles folder-tiles'+(state.folder_view==='list'?' library-list':'')+'">'+folders.map(f=>'<article class="tile folder-card" data-folder-id="'+esc(f.id)+'">'+(fileEdit&&folderData.admin?fileCheckbox('folder',f.id,f.label,f.protected):'')+'<button class="folder-open"'+groupLink('folder',f.id)+'>'+artImage('folder',f.id)+'<b>'+esc(f.label)+'</b></button><small>Треков: '+f.count+'</small>'+action('file-properties','Свойства','folder:'+f.id,'link')+'</article>').join('')+'</div>'}

function fileToolbar(){
 if(!folderData.admin)return '';
 if(!folderData.rights?.includes('trash'))return action('file-trash','Корзина');
 return '<div class="actions file-toolbar">'+action('file-edit',fileEdit?'Выйти из режима':'Редактировать')+(fileEdit?(me?.role==='admin'?action('file-move',moveText(0)):'')+'<button class="secondary" data-action="file-delete" '+(!fileSelection.size?'disabled':'')+'>Удалить</button><span id="selected-count">'+esc(translateUiMessage('Выбрано:'))+' '+fileSelection.size+'</span>':'')+action('file-trash','Корзина')+'</div>';
}
document.addEventListener('change',e=>{
 if(!e.target.matches('[data-file-id]'))return;
 const el=e.target,key=el.dataset.fileKind+':'+el.dataset.fileId;
 if(el.checked)fileSelection.set(key,{kind:el.dataset.fileKind,id:el.dataset.fileId,label:el.dataset.fileLabel});else fileSelection.delete(key);
 const b=document.querySelector('[data-action=file-delete]');if(b)b.disabled=!fileSelection.size;
 if($('selected-count'))$('selected-count').textContent=translateUiMessage('Выбрано:')+' '+fileSelection.size;
});
function showFileProperties(key){
 const [kind,id]=key.split(':');const record=kind==='folder'?folderData.folders.find(f=>f.id===id):folderData.tracks.find(t=>t.id===id);
 if(!record)return;
 dialog('Свойства','<p data-metadata>'+esc(record.label||record.title||ui('title'))+'</p><p>Путь в музыкальной библиотеке:</p><code data-metadata class="property-path">'+esc(record.full_path||((folderData.root?folderData.root+'/':'')+(record.path||record.folder)))+'</code>');
}
function moveText(i){return (({ru:['Переместить','Выберите треки'],uk:['Перемістити','Виберіть треки'],pl:['Przenieś','Wybierz utwory']})[language]||['Move','Select tracks'])[i]}
function confirmFileDelete(){
 if(!fileSelection.size)return;
 dialog('Переместить в корзину?','<p>Будут обработаны выбранные элементы. Музыку можно восстановить из корзины.</p><ul>'+[...fileSelection.values()].map(x=>'<li data-metadata>'+esc(x.label)+'</li>').join('')+'</ul>'+action('file-confirm','Переместить в корзину','','primary')+' '+action('close','Отмена'));
}
async function awaitFileJob(operation,items=[...fileSelection.values()]){
 try{
  close();const response=await api('/files',{method:'POST',body:JSON.stringify({action:operation,items,confirm:true})});toast('Операция выполняется…');
  let result;do{await new Promise(r=>setTimeout(r,700));result=await api('/file-jobs?id='+encodeURIComponent(response.job));if(result.error)throw Error(translateUiMessage('Операция прервана. Проверьте корзину:')+' '+translateUiMessage(result.error))}while(!result.done);
  fileSelection.clear();await refresh();
  const text=result.results.map(r=>'<li data-metadata>'+esc(folderName(r.path||r.id))+' — '+esc(translateUiMessage(r.ok?(r.permanent?'Удалено навсегда':(r.warning||'Убрано / восстановлено')):r.error))+'</li>').join('');dialog('Результат операции','<ul>'+text+'</ul>'+action('close','Закрыть'));
 }catch(e){toast(e.message)}
}
async function showTrash(){
 try{const d=await api('/trash');dialog('Корзина',d.items.length?d.items.map(x=>'<div class="panel"><p data-metadata class="property-path">'+esc(x.relative)+'</p><small>'+esc(({trashed:'В корзине',copied:'В корзине',copying:'Незавершённая операция',prepared:'Незавершённая операция',error:'Требуется восстановление'})[x.state]||x.state)+'</small><p>'+esc(translateUiMessage(x.error||x.warning||''))+'</p>'+(d.rights?.includes('restore')?action('file-restore',storageText(8),x.id):'')+(d.rights?.includes('purge')?action('trash-purge',storageText(9),x.id):'')+'</div>').join(''):empty('Корзина пуста'))}catch(e){toast(e.message)}
}
function restoreTrash(id){dialog('Восстановить элемент?',action('close','Отмена')+' <button class="primary" id="restore-confirm">Восстановить</button>');$('restore-confirm').onclick=()=>awaitFileJob('restore',[{id}])}

function saveFavoritePending(){if(scope)save(key+'favorite-pending:'+scope,[...favoritePending.entries()])}
function applyFavorites(data){
 const merged=new Set(data.likes);for(const [id,liked] of favoritePending){if(liked)merged.add(id);else merged.delete(id)}
 const changed=JSON.stringify([...merged].sort())!==JSON.stringify([...state.likes].sort());state.likes=[...merged];save(key+'user:'+scope,state);
 if(changed&&view==='favorites')render();syncPlayer();
}
async function loadFavorites(){
 const active=session;favoriteReady=false;favoritePending=new Map(read(key+'favorite-pending:'+scope,[]));
 const remote=await api('/favorites');if(session!==active)return;
 for(const id of state.likes)if(!remote.known.includes(id)&&!favoritePending.has(id))favoritePending.set(id,true);
 favoriteReady=true;saveFavoritePending();applyFavorites(remote);if(favoritePending.size)await flushFavorites();
}
async function flushFavorites(){
 if(!favoriteReady||!session||favoriteBusy||!favoritePending.size)return;
 const active=session,batch=[...favoritePending.entries()];favoriteBusy=true;
 try{const remote=await api('/favorites',{method:'POST',body:JSON.stringify({changes:batch.map(([id,liked])=>({id,liked}))})});if(session!==active)return;
  for(const [id,liked] of batch)if(favoritePending.get(id)===liked)favoritePending.delete(id);
  saveFavoritePending();applyFavorites(remote);
 }catch(e){if(session===active)toast('Избранное сохранено локально; синхронизация повторится.')}
 finally{favoriteBusy=false;if(session===active&&favoritePending.size)favoriteTimer=setTimeout(flushFavorites,2000)}
}
async function pullFavorites(){
 if(!session||!favoriteReady||favoriteBusy||document.visibilityState!=='visible')return;
 if(favoritePending.size)return flushFavorites();
 const active=session;favoriteBusy=true;
 try{const remote=await api('/favorites');if(session===active)applyFavorites(remote)}catch{}finally{favoriteBusy=false}
}
setInterval(pullFavorites,3000);window.addEventListener('focus',pullFavorites);document.addEventListener('visibilitychange',pullFavorites);
function updateFavoriteButtons(){
 for(const b of document.querySelectorAll('[data-action=like]')){const liked=state.likes.includes(b.dataset.value);b.textContent=liked?'♥':'♡';b.classList.toggle('on',liked);b.setAttribute('aria-pressed',String(liked))}
}
function queueMarkup(){
 if(inBook())return '<section id="queue-window"><div id="queue-items"></div></section>';
 const folders=[...new Set(all().map(t=>t.folder))].map(path=>({path,label:folderName(path)})).sort((a,b)=>a.label.localeCompare(b.label,language,{numeric:true}));
 return '<section id="queue-window"><div id="queue-items"></div><div class="panel queue-browser"><h3>Добавить из папки</h3><label>Папка<select id="queue-folder">'+folders.map(({path,label})=>'<option value="'+esc(path)+'">'+esc(label)+'</option>').join('')+'</select></label><label>Название песни<input id="queue-search" type="search" placeholder="Поиск по названию"></label><div id="queue-candidates"></div></div></section>';
}
function showQueue(){if(view==='queue'){close();queueSignature='';renderQueueItems();renderQueueCandidates();return}dialog('Очередь воспроизведения',queueMarkup());queueSignature='';renderQueueItems();renderQueueCandidates()}
function renderQueueItems(){
 const box=$('queue-items');if(!box)return;
 const signature=JSON.stringify([language,queue,current,state.likes,output==='phone'?audio.paused:remoteState?.status]);if(signature===queueSignature&&box.childElementCount)return;queueSignature=signature;
 if(inBook()){box.innerHTML=queue.map(id=>action('queue-play',esc(track(id)?.title||''),id,id===current?'primary':'secondary')).join('');return}
 box.innerHTML=queue.length?queue.map(id=>{const t=track(id);return '<article class="queue-track '+(id===current?'is-current':'')+'" data-track-id="'+esc(id)+'"><div><button class="queue-title" data-action="queue-play" data-value="'+esc(id)+'">'+esc(t?.title||id)+'</button><small>'+esc(t?.artist||translateUiMessage('Трек недоступен'))+'</small><span class="queue-playing">'+(id===current?(output==='phone'?(audio.paused?'Текущий трек · Пауза':'Сейчас играет'):(remoteState?.status==='play'?'Сейчас играет':'Текущий трек')):'')+'</span></div><div class="queue-track-actions">'+(t?.local?'':action('like',state.likes.includes(id)?'♥':'♡',id,'icon')+action('queue-list','В плейлист',id))+ (id===current?'':'<button class="icon" data-action="queue-remove" data-value="'+esc(id)+'" aria-label="'+esc(translateUiMessage('Убрать из очереди'))+'">×</button>')+'</div></article>'}).join(''):empty('Очередь пуста. Добавьте песни из папки ниже.');
 for(const el of box.querySelectorAll('[data-track-id]'))if(el.dataset.trackId===current)el.setAttribute('aria-current','true');updateFavoriteButtons();
}
function renderQueueCandidates(){
 const box=$('queue-candidates');if(!box)return;
 const folder=$('queue-folder').value,q=$('queue-search').value.trim().toLocaleLowerCase();
 const list=all().filter(t=>t.folder===folder&&t.title.toLocaleLowerCase().includes(q));
 box.innerHTML=list.slice(0,100).map(t=>'<div class="queue-candidate"><span>'+esc(t.title)+'</span><button class="secondary" data-action="queue-add" data-value="'+esc(t.id)+'" '+(queue.includes(t.id)?'disabled':'')+'>'+(queue.includes(t.id)?'В очереди':'Добавить')+'</button></div>').join('')||(empty('Песни не найдены'));
}
document.addEventListener('input',e=>{if(e.target.id==='queue-search')renderQueueCandidates()});document.addEventListener('change',e=>{if(e.target.id==='queue-folder')renderQueueCandidates()});
async function appendQueue(id){
 if(!byId(id)||inBook()||bookMap.has(id))return;
 if(localFiles.has(id)&&output!=='phone')return toast(ui('tabOnly'));
 if(output!=='phone'){if(!await remoteAction('enqueue',{ids:[id]}))return}else{queue=[...new Set([...queue,id])];if(originalQueue&&!originalQueue.includes(id))originalQueue.push(id)}
 queueChanged();renderQueueItems();renderQueueCandidates();toast('Добавлено в очередь');
}
async function removeQueueTrack(id){
 if(id===current)return;
 if(output!=='phone'){if(!await remoteAction('dequeue',{id}))return}else{queue=queue.filter(x=>x!==id);if(originalQueue)originalQueue=originalQueue.filter(x=>x!==id)}
 queueChanged();renderQueueItems();renderQueueCandidates();
}
async function playFromQueue(id){if(restorePoint)return play(id,output==='phone'?null:queue,id===current?restorePoint.position:0);if(output!=='phone')await remoteAction('select',{id});else await play(id);renderQueueItems()}
function chooseQueuePlaylist(id){
 if(!state.lists.length)return toast('Сначала создайте плейлист в разделе «Плейлисты».');
 dialog('Добавить в плейлист','<p>'+esc(track(id)?.title||id)+'</p><select id="queue-playlist-choice">'+state.lists.map(p=>'<option value="'+esc(p.id)+'">'+esc(p.name)+'</option>').join('')+'</select>'+action('queue-list-add','Добавить',id,'primary'));
}
function addQueuePlaylist(id){const p=state.lists.find(x=>x.id===$('queue-playlist-choice').value);if(p&&!p.ids.includes(id)){p.ids.push(id);persist()}close();showQueue();toast('Добавлено в плейлист')}

function togglePhone(){
 if(audioBindingPending||!audio.paused)return pausePhone();
 interruption=null;
 if(restorePoint&&current)return play(current,null,restorePoint.position);
 if(current&&audio.getAttribute('src'))return audio.play().catch(e=>toast(e.message));
 if(queue.length)return play(queue.includes(current)?current:queue[0]);
 return play(tracks[0]?.id,tracks.map(t=>t.id));
}

$('dialog').addEventListener('cancel',e=>{e.preventDefault();close()});
function confirmTrashPurge(id){
 dialog('Удалить из корзины навсегда?','<p>Это действие нельзя отменить. Исходная музыка в библиотеке не затрагивается.</p>'+action('close','Отмена')+' <button class="primary" id="trash-purge-confirm">Удалить навсегда</button>');
 $('trash-purge-confirm').onclick=()=>awaitFileJob('purge',[{id}]);
}

// Server-backed personal state. The first merge imports browser history without
// replacing preferences already saved on the account.
function personalPreferences(){return {album_view:state.album_view||'grid',folder_view:state.folder_view||'grid',taste:state.taste||'',dismissed:state.dismissed||[],...(state.language?{language:state.language}:{}),...(state.volume!==undefined?{volume:state.volume}:{}),...(state.shuffle!==undefined?{shuffle:state.shuffle}:{}),...(state.repeat!==undefined?{repeat:state.repeat}:{})}}
function acceptPersonal(remote){personalBase=JSON.parse(JSON.stringify(remote.preferences||{}));state.history=remote.history||[];Object.assign(state,remote.preferences);applyDesign(state.preferred_design);if(languages[state.language]){language=state.language;localStorage.setItem(key+'language',language);document.documentElement.lang=language}
 if(volumeWritable && typeof state.volume==='number' && Math.abs(state.volume-audio.volume)>.0001)audio.volume=state.volume;
 if(typeof state.shuffle==='boolean')setShuffle(state.shuffle);
 if(typeof state.repeat==='boolean')repeat=state.repeat;
 syncOutputControls();save(key+'user:'+scope,state)
}
async function loadPersonal(){
 const active=session;personalReady=false;
 const local={history:state.history||[],preferences:{...personalPreferences(),...(state.volume!==undefined?{volume:state.volume}:{}),...(state.shuffle!==undefined?{shuffle:state.shuffle}:{}),...(state.repeat!==undefined?{repeat:state.repeat}:{})},migration:true};
 save(key+'personal-migration:'+scope,{at:Date.now(),...local});
 const remote=await api('/personal',{method:'POST',body:JSON.stringify(local)});
 if(session!==active)return;acceptPersonal(remote);personalDirty=false;personalReady=true;
}
async function pushPersonal(){
 if(!session||!personalReady||personalBusy||!personalDirty)return;
 personalBusy=true;const active=session;personalDirty=false;
 try{const changed=Object.fromEntries(Object.entries(personalPreferences()).filter(([k,v])=>JSON.stringify(v)!==JSON.stringify(personalBase[k])));await api('/personal',{method:'POST',body:JSON.stringify({history:state.history||[],preferences:changed})});if(session===active)Object.assign(personalBase,changed)}
 catch(e){if(session===active){personalDirty=true;toast('Личные данные ожидают синхронизации: '+e.message)}}
 finally{personalBusy=false;if(personalDirty&&session===active)personalTimer=setTimeout(pushPersonal,3000)}
}
async function pullPersonal(){
 if(draft||applying||!session||!personalReady||personalBusy||personalDirty||document.visibilityState!=='visible')return;
 const active=session;
 try{
  const remote=await api('/personal');if(session!==active||personalDirty||personalBusy||draft||applying)return;
  const before=JSON.stringify([language,state.menu_mode,state.visible_menu_items,state.preferred_design,state.album_view,state.folder_view]),previous=visibleMenu(state);
  const music=JSON.stringify([state.history,state.taste,state.dismissed]);
  acceptPersonal(remote);
  if(before!==JSON.stringify([language,state.menu_mode,state.visible_menu_items,state.preferred_design,state.album_view,state.folder_view])){
    reconcileView(previous);queueSignature='';render();syncPlayer();renderDevices();translateUI();
  }else if(music!==JSON.stringify([state.history,state.taste,state.dismissed])&&['history','smart'].includes(view))render();
 }catch{}
}
setInterval(pullPersonal,5000);window.addEventListener('focus',pullPersonal);
function renderArtists(){
 const el=$('artist-results');if(!el)return;
 const items=groups('artist').filter(([id])=>[artistName(id),...(catalogArtists.find(a=>a.id===id)?.aliases||[])].some(n=>n.toLocaleLowerCase().includes(artistFilter.toLocaleLowerCase())));
 items.sort((a,b)=>artistOrder==='tracks'?b[1].length-a[1].length||artistName(a[0]).localeCompare(artistName(b[0]),'ru'):artistName(a[0]).localeCompare(artistName(b[0]),'ru'));
 el.innerHTML=items.map(([name,ts])=>'<button class="tile"'+groupLink('artist',name)+'><b>'+esc(artistName(name))+'</b><small>Альбомов: '+groups('album',ts).length+' · Треков: '+ts.length+'</small></button>').join('')||empty('Исполнитель не найден');
}
const postJSON=(path,body)=>api(path,{method:'POST',body:JSON.stringify(body)});
async function loadAccounts(){
 const el=$('accounts-management');if(!el)return;
 try{const data=await api('/accounts');if(!el.isConnected)return;
 el.innerHTML=data.users.map(u=>'<div class="management-row"><div><b>'+esc(u.name)+'</b><small>'+esc(u.login)+' · '+(u.role==='admin'?'Администратор':'Пользователь')+' · '+(u.disabled?'Отключён':'Активен')+'</small></div><div class="actions"><button class="secondary" data-account-reset="'+esc(u.id)+'">Сбросить пароль</button><button class="secondary" data-account-role="'+esc(u.id)+'" data-role="'+(u.role==='admin'?'user':'admin')+'">'+(u.role==='admin'?'Снять администратора':'Назначить администратором')+'</button>'+(u.login!==identity?'<button class="secondary" data-account-disable="'+esc(u.id)+'" data-disabled="'+(!u.disabled)+'">'+(u.disabled?'Включить':'Отключить')+'</button>':'')+'</div></div>').join('');
 accountRights(el,data.users);
 // Render localized account controls before the next paint, not on the observer timer.
 translateUI();
 el.querySelectorAll('[data-account-role]').forEach(b=>b.onclick=async()=>{if(!confirm('Изменить роль пользователя?'))return;try{await postJSON('/accounts',{action:'role',id:b.dataset.accountRole,role:b.dataset.role});await loadAccounts()}catch(e){toast(e.message)}});
 el.querySelectorAll('[data-account-reset]').forEach(b=>b.onclick=()=>accountPassword(b.dataset.accountReset));
 const delText=({ru:['Удалить аккаунт','Удалить учётную запись? Файлы музыки останутся.'],uk:['Видалити акаунт','Видалити акаунт? Музика залишиться.'],pl:['Usuń konto','Usunąć konto? Muzyka pozostanie.']})[language]||['Delete account','Delete account? Music files will remain.'];
 el.querySelectorAll('[data-account-disable]').forEach(b=>{const u=data.users.find(x=>x.id===b.dataset.accountDisable);if(!u||u.role==='admin')return;const btn=document.createElement('button');btn.className='secondary';btn.type='button';btn.textContent=delText[0];btn.dataset.accountDelete=u.id;btn.onclick=async()=>{if(!confirm(delText[1]+' '+u.login))return;try{await postJSON('/accounts',{action:'delete',id:u.id});await loadAccounts()}catch(e){toast(e.message)}};b.after(btn)});
 el.querySelectorAll('[data-account-disable]').forEach(b=>b.onclick=async()=>{if(!confirm('Изменить доступ к аккаунту?'))return;try{await postJSON('/accounts',{action:'disable',id:b.dataset.accountDisable,disabled:b.dataset.disabled==='true'});await loadAccounts()}catch(e){toast(e.message)}});
 }catch(e){el.textContent=e.message}
}
function newAccount(){
 dialog('Добавить пользователя','<form id="account-create" class="fields"><label>Имя<input name="name" required maxlength="100"></label><label>Уникальный логин<input name="login" required maxlength="64" pattern="[A-Za-z0-9_.-]+" autocomplete="off"></label><label>Пароль<input type="password" name="password" required minlength="12" maxlength="256" autocomplete="new-password"></label><button class="primary">Добавить</button><p role="status"></p></form>');
 $('account-create').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const f=e.currentTarget,b=f.querySelector('button');b.disabled=true;try{await postJSON('/accounts',{action:'create',...Object.fromEntries(new FormData(f))});f.reset();close();await loadAccounts()}catch(x){f.querySelector('[role=status]').textContent=x.message}finally{b.disabled=false}};
}
function accountPassword(id){
 dialog('Сбросить пароль','<form id="account-reset" class="fields"><label>Новый пароль<input type="password" name="password" required minlength="12" maxlength="256" autocomplete="new-password"></label><small>Действующие сеансы этого аккаунта будут завершены.</small><button class="primary">Сохранить</button><p role="status"></p></form>');
 $('account-reset').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const f=e.currentTarget;try{await postJSON('/accounts',{action:'reset',id,password:new FormData(f).get('password')});f.reset();close();toast('Пароль обновлён')}catch(x){f.querySelector('[role=status]').textContent=x.message}};
}
let sourceSnapshot=null;
async function sourceAction(body){
 try{await api('/sources',{method:'POST',body:JSON.stringify(body),signal:AbortSignal.timeout(40000)});await loadSources();await refresh();if(view==='settings')await loadSources()}catch(e){toast(e.message)}
}
async function loadSources(){
 const el=$('sources-management');if(!el)return;
 try{sourceSnapshot=await api('/sources');if(!el.isConnected)return;
 el.innerHTML='<h4>Уже доступные диски и папки</h4><p>Выберите каталог из /mnt или домашней папки, либо укажите полный путь ниже. Приложение не перемонтирует существующие диски.</p><div class="catalog-filters"><select id="source-location">'+(sourceSnapshot.locations||[]).map(l=>'<option value="'+esc(l.id)+'">'+esc(l.path+(l.filesystem?' · '+l.filesystem:''))+'</option>').join('')+'</select><button class="secondary" id="source-browse-location">Выбрать папку</button></div><form id="source-add" class="fields source-add"><label>Имя<input name="name" maxlength="150" placeholder="Моя музыка"></label><label>Доступная серверу папка<input name="path" required placeholder="/путь/к/музыке"></label><button class="primary">Добавить папку и индексировать</button></form>'+sourceSnapshot.sources.map(s=>'<div class="management-row"><div><b>'+esc(s.id==='primary'&&s.name==='Основная библиотека'?translateUiMessage(s.name):s.name)+'</b><small>'+esc(s.path)+'</small><span class="pill">'+esc(s.status)+'</span></div>'+(s.id!=='primary'?'<button class="secondary" data-source-toggle="'+esc(s.id)+'" data-enabled="'+(!s.enabled)+'">'+(s.enabled?'Отключить от каталога':'Подключить к каталогу')+'</button>':'')+'</div>').join('')+'<h4>USB-флешки и внешние диски</h4><button class="secondary" id="source-discover">Обновить список носителей</button>'+ (sourceSnapshot.partitions.length?sourceSnapshot.partitions.map(d=>'<div class="management-row"><div><b>'+esc(d.label)+'</b><small>'+esc(d.filesystem)+' · '+(d.size/1024**3).toFixed(1)+' ГиБ · '+(d.mounts.length?'Подключён: '+esc(d.mounts.join(', ')):'Не подключён')+'</small></div><div class="actions">'+(d.mounts.length?'<button class="secondary" data-usb-browse="'+esc(d.id)+'">Выбрать папку</button><button class="secondary" data-usb-unmount="'+esc(d.id)+'">Безопасно отключить</button>':'<button class="primary" data-usb-mount="'+esc(d.id)+'">Подключить для чтения</button>')+'</div></div>').join(''):empty('USB-носители не обнаружены'));
 $('source-discover').onclick=loadSources;
 $('source-browse-location').onclick=()=>browseLocation($('source-location').value,'');
 $('source-add').onsubmit=async e=>{e.preventDefault();e.stopPropagation();await sourceAction({action:'add',...Object.fromEntries(new FormData(e.currentTarget))})};
 el.querySelectorAll('[data-source-toggle]').forEach(b=>b.onclick=()=>sourceAction({action:'enable',id:b.dataset.sourceToggle,enabled:b.dataset.enabled==='true'}));
 el.querySelectorAll('[data-usb-mount]').forEach(b=>b.onclick=async()=>{b.disabled=true;await sourceAction({action:'mount',id:b.dataset.usbMount});b.disabled=false});
 el.querySelectorAll('[data-usb-unmount]').forEach(b=>b.onclick=()=>sourceAction({action:'unmount',id:b.dataset.usbUnmount}));
 el.querySelectorAll('[data-usb-browse]').forEach(b=>b.onclick=()=>browseUSB(b.dataset.usbBrowse,''));
 }catch(e){el.textContent=e.message}
}
async function browseUSB(partition,relative){
 try{const data=await postJSON('/sources',{action:'browse',partition,relative});
 dialog('Папка с музыкой','<p class="property-path">/'+esc(relative)+'</p><div class="actions"><button class="primary" id="usb-add-folder">Добавить эту папку и индексировать</button>'+(relative?'<button class="secondary" id="usb-parent">↑ На уровень выше</button>':'')+'</div><div id="usb-directories" class="tiles">'+data.folders.map(n=>'<button class="tile" data-usb-folder="'+esc(n)+'">▱ '+esc(n)+'</button>').join('')+'</div>');
 $('usb-add-folder').onclick=async()=>{await sourceAction({action:'add',partition,relative});close()};
 if($('usb-parent'))$('usb-parent').onclick=()=>browseUSB(partition,relative.split('/').slice(0,-1).join('/'));
 $('usb-directories').querySelectorAll('[data-usb-folder]').forEach(b=>b.onclick=()=>browseUSB(partition,[relative,b.dataset.usbFolder].filter(Boolean).join('/')));
 }catch(e){toast(e.message)}
}
async function loadCovers(){
 const el=$('covers-management');if(!el)return;
 try{const data=await api('/covers');if(!el.isConnected)return;
 const byRelease=new Map(data.releases.map(r=>[r.id,r]));
 el.innerHTML='<p>Встроенная обложка → cover.jpg / folder.jpg → MusicBrainz / Cover Art Archive. Спорные совпадения требуют вашего выбора. Изменения сохраняются в приложении.</p><button id="covers-reload" class="secondary">Обновить результаты</button><small>В фоне: '+data.pending+'</small>'+groups('album').map(([,ts])=>{const t=ts[0],r=byRelease.get(t.release_id)||{};return '<article class="cover-review" data-release="'+esc(t.release_id)+'">'+art(t)+'<div><b>'+esc(t.album)+'</b><small>'+esc(t.is_compilation?translateUiMessage('Разные исполнители'):(t.album_artist||t.artist))+'</small><p>'+esc(r.error||r.status||r.local_kind||'Ожидание поиска')+'</p><label>Выбрать обложку вручную<input type="file" accept="image/jpeg,image/png,image/webp" data-cover-upload="'+esc(t.release_id)+'"></label><div class="cover-candidates">'+(r.candidates||[]).map(c=>'<div><img class="cover" src="'+esc(settings.url+c.cover_url)+'" alt="'+esc(translateUiMessage('Вариант обложки'))+'"><small>'+esc(c.title+' · '+c.artist+' · '+c.year)+' · '+esc(translateUiMessage('Совпадение треков:'))+' '+Math.round(c.track_match*100)+'%</small><button class="secondary" data-cover-apply="'+esc(c.id)+'" data-release="'+esc(t.release_id)+'">Применить</button></div>').join('')+'</div><button class="secondary" data-cover-skip="'+esc(t.release_id)+'">Пропустить</button></div></article>'}).join('');
 $('covers-reload').onclick=async()=>{await refresh();if(view==='settings')loadCovers()};
 el.querySelectorAll('[data-cover-apply]').forEach(b=>b.onclick=()=>coverAction({action:'apply',id:b.dataset.release,candidate:b.dataset.coverApply}));
 el.querySelectorAll('[data-cover-skip]').forEach(b=>b.onclick=()=>coverAction({action:'skip',id:b.dataset.coverSkip}));
 el.querySelectorAll('[data-cover-upload]').forEach(input=>input.onchange=async()=>{try{const f=input.files[0];if(!f)return;if(f.size>2000000)throw Error('Для ручной загрузки выберите изображение до 2 МБ');const buf=new Uint8Array(await f.arrayBuffer());let text='';for(const b of buf)text+=String.fromCharCode(b);await coverAction({action:'upload',id:input.dataset.coverUpload,data:btoa(text)})}catch(e){toast(e.message)}});
 }catch(e){el.textContent=e.message}
}
async function coverAction(body){try{await postJSON('/covers',body);await refresh();if(view==='settings')loadCovers();toast('Обложка сохранена')}catch(e){toast(e.message)}}
async function migrateCatalogEdits(){
 if(me?.role!=='admin'||!Object.keys(state.edits||{}).length)return;
 const serialized=JSON.stringify(state.edits),marker=key+'catalog-migration:'+scope;
 if(read(marker,'')===serialized)return;
 const available=new Set(tracks.filter(t=>t.available!==false).map(t=>t.id));
 const changes=Object.entries(state.edits).filter(([id])=>available.has(id)).map(([id,v])=>({id,...v}));
 if(changes.length){for(let i=0;i<changes.length;i+=1000)await postJSON('/catalog-edits',{migration:true,changes:changes.slice(i,i+1000)});save(marker,serialized);await refresh()}
}
function importBrowserProfile(){
 const choices=profiles.map(name=>({name,value:read(key+'user:'+name,null)})).filter(p=>p.value);
 if(!choices.length)return dialog('Перенос данных',empty('Старых демо-профилей в этом браузере нет. Данные текущего логина уже синхронизируются с сервером.'));
 dialog('Перенос в аккаунт '+identity,'<p>Будут добавлены плейлисты, избранное и история выбранного старого профиля. Существующие серверные данные сохранятся.</p><label>Профиль<select id="legacy-profile">'+choices.map((c,i)=>'<option value="'+i+'">'+esc(c.name)+' · плейлистов: '+(c.value.lists||[]).length+'</option>').join('')+'</select></label><p id="legacy-result" role="status"></p><button class="primary" id="legacy-import">Перенести выбранный профиль</button>');
 $('legacy-import').onclick=async e=>{
  const b=e.currentTarget;b.disabled=true;
  try{
   const choice=choices[Number($('legacy-profile').value)],old=choice.value;
   const real=id=>typeof id==='string'&&(/^[a-f0-9]{32}$/.test(id)||tracks.some(t=>t.id===id));
   save(key+'legacy-backup:'+scope+':'+choice.name,{at:Date.now(),state:old});
   let remote=await api('/playlists');const changes=[];
   for(const p of old.lists||[]){
    const ids=(p.ids||[]).filter(real);if(!ids.length)continue;
    if(remote.lists.some(r=>(r.name===p.name||r.name===p.name+' (из браузера)')&&JSON.stringify(r.ids)===JSON.stringify(ids)))continue;
    const conflict=remote.lists.some(r=>r.id===p.id)||Object.hasOwn(remote.deleted,p.id);
    changes.push({id:conflict?newListId():(p.id||newListId()),name:(p.name||'Из браузера')+(conflict?' (из браузера)':''),ids,revision:0});
   }
   if(changes.length)remote=await postJSON('/playlists',{changes});
   state.lists=remote.lists;playlistBase=JSON.parse(JSON.stringify(remote.lists));playlistDirty=false;cachePlaylists();
   const favorites=await api('/favorites'),known=new Set(favorites.known),add=(old.likes||[]).filter(id=>real(id)&&!known.has(id)).map(id=>({id,liked:true}));
   if(add.length)await postJSON('/favorites',{changes:add});await pullFavorites();
   const personal=await postJSON('/personal',{migration:true,history:(old.history||[]).filter(e=>real(e.id)).slice(0,500),preferences:{taste:old.taste||'',dismissed:(old.dismissed||[]).filter(real)}});acceptPersonal(personal);
   $('legacy-result').textContent=formatUi('migratedCounts',{lists:changes.length,tracks:add.length});b.textContent='Готово';
  }catch(x){$('legacy-result').textContent=x.message;b.disabled=false}
 };
}

// Cached catalog revision avoids transferring the whole library while background
// cover lookups are idle. Never replace an open form or file-selection view.
async function pullCatalogUpdates(){
 if(!session||catalogBusy||fileEdit||document.visibilityState!=='visible'||$('dialog').open||['settings','profiles','devices','downloads','organize'].includes(view)||document.activeElement?.matches('input,select,textarea'))return;
 const active=session;catalogBusy=true;
 try{
   const data=await api('/catalog?since='+encodeURIComponent(catalogRevision));
   if(session!==active||data.unchanged||!Array.isArray(data.tracks))return;
   if(await applyCatalog(data)){render();syncPlayer()}
 }catch{}finally{catalogBusy=false}
}
setInterval(pullCatalogUpdates,10000);

function discRows(items){const discs=[...new Set(items.map(t=>t.disc||1))].sort((a,b)=>a-b);let ids=[];const markup=discs.map(d=>{const ts=items.filter(t=>(t.disc||1)===d);const text=heading('CD'+d)+rows(ts);ids.push(...ts.map(t=>t.id));return text}).join('');shown=ids;return markup}
function searchArtistCards(q){const artists=catalogArtists.filter(a=>[artistName(a.id),...a.aliases].some(n=>n.toLowerCase().includes(q)));return artists.length?heading('Исполнители')+'<div class="tiles">'+artists.slice(0,24).map(a=>'<button class="tile"'+groupLink('artist',a.id)+'><b>'+esc(artistName(a.id))+'</b><small>'+translateUiMessage('Треки')+': '+a.track_ids.length+' </small></button>').join('')+'</div>':''}
async function browseLocation(location,relative){
 try{const data=await postJSON('/sources',{action:'browse',location,relative});
 dialog('Выбор музыкальной папки','<code class="property-path">'+esc(location+(relative?'/'+relative:''))+'</code><p>Будет добавлен источник чтения; существующее монтирование сохраняется.</p><div class="actions"><button class="primary" id="location-add">Добавить эту папку</button>'+(relative?'<button class="secondary" id="location-parent">↑ Выше</button>':'')+'</div><div id="location-folders" class="tiles">'+data.folders.map(n=>'<button class="tile" data-name="'+esc(n)+'">▱ '+esc(n)+'</button>').join('')+'</div>');
 $('location-add').onclick=async()=>{await sourceAction({action:'add',path:location+(relative?'/'+relative:'')});close()};
 if($('location-parent'))$('location-parent').onclick=()=>browseLocation(location,relative.split('/').slice(0,-1).join('/'));
 $('location-folders').querySelectorAll('[data-name]').forEach(b=>b.onclick=()=>browseLocation(location,[relative,b.dataset.name].filter(Boolean).join('/')));
 }catch(e){toast(e.message)}
}
// Interpolate counts only after choosing the locale. Never translate library values.
function formatUi(key,values){
 return ui(key).replace(/\{([a-z]+)\}/gi,(_,name)=>String(values[name]));
}
function reviewReason(reason){
 const match=String(reason).match(/^Похожее имя: (\d{1,3})%; одной опечатки недостаточно$/);
 return match?formatUi('reviewSimilarity',{count:match[1]}):translateUiMessage(reason);
}
function reviewGroup(g){
 const kind=translateUiMessage(g.kind==='artists'?'Исполнители':'Релизы');
 const match=translateUiMessage(g.safe?'Очевидное совпадение':'Нужна проверка');
 const tiles=g.members.map(m=>`<div class="tile">
   <b data-metadata>${esc(m.name)}</b>
   <small>${esc(translateUiMessage('Исходные варианты:'))} <span data-metadata>${esc(m.aliases.join(' / '))}</span> · ${esc(translateUiMessage('Треков:'))} ${esc(m.tracks)}</small>
   ${m.examples.map(t=>`<small data-metadata>${esc(t.original_artist+' — '+t.title+' / '+t.album+' / '+t.year+' / CD'+(t.disc||1))}</small>`).join('')}
 </div>`).join('');
 const choices=g.members.map(m=>`<option value="${esc(m.id)}" ${m.id===g.target?'selected':''}>${esc(m.name)}</option>`).join('');
 return `<article class="panel review-group" data-group="${esc(g.id)}">
   <h3>${esc(kind)} · ${esc(match)}</h3><p>${esc(translateUiMessage('Затронуто треков:'))} ${esc(g.affected_tracks)}</p>
   <div class="tiles">${tiles}</div>
   <ul>${g.reasons.map(r=>`<li>${esc(reviewReason(r))}</li>`).join('')}</ul>
   <div class="catalog-filters">
     <label>${ui('reviewKeep')}<select data-metadata class="review-target">${choices}</select></label>
     <label>${ui('reviewName')}<input class="review-name" value="${esc(g.suggested_name)}" maxlength="200"></label>
   </div>
   <div class="actions">
     <button class="primary" data-review-action="merge">${ui('mergeCards')}</button>
     <button class="secondary" data-review-action="keep">${ui('keepCards')}</button>
     <button class="secondary" data-review-action="rename">${esc(translateUiMessage('Выбрать другое имя'))}</button>
   </div></article>`;
}
let organizerData=null;
async function organizerPost(body){return api('/catalog-review',{method:'POST',body:JSON.stringify(body),signal:AbortSignal.timeout(45000)})}
async function loadOrganizer(){
 const el=$('organizer');if(!el)return;
 try{const d=await api('/catalog-review',{signal:AbortSignal.timeout(45000)});if(!el.isConnected)return;organizerData=d;const s=d.stats;
 const stats=formatUi('reviewStats',{tracks:s.tracks,artists:s.artist_cards,releases:s.release_cards});
 const changes=formatUi('reviewChanges',{artists:s.proposed_artist_reduction,releases:s.proposed_release_reduction,clear:s.obvious_groups,review:s.review_groups});
 el.innerHTML=`<div class="panel"><b>${esc(translateUiMessage('Предварительный отчёт по всей подключённой библиотеке'))}</b>
   <p>${esc(stats)}</p><p>${esc(changes)}</p><div class="actions">
   <button class="secondary" id="organizer-reload">${esc(translateUiMessage('Обновить отчёт'))}</button>
   <button class="primary" id="organizer-batch" ${s.obvious_groups?'':'disabled'}>${esc(translateUiMessage('Применить только очевидные совпадения'))}</button>
   <button class="secondary" id="organizer-joint">${ui('jointCard')}</button></div></div>`+
 d.groups.map(reviewGroup).join('')+(d.joint.length?heading('Возможные совместные записи')+d.joint.map(j=>'<div class="panel"><b data-metadata>'+esc(j.credit)+' — '+esc(j.title)+'</b><p>'+esc(translateUiMessage(j.reason))+'</p><button class="secondary" data-joint-track="'+esc(j.track)+'">'+esc(translateUiMessage('Проверить участников'))+'</button></div>').join(''):'')+
 heading(ui('reviewLog'))+'<div id="catalog-decisions">'+d.operations.slice().reverse().map(o=>'<div class="management-row"><div><b>'+esc(translateUiMessage(({merge:'Объединение',keep:'Оставлено раздельно',credit:'Совместная запись',rename:ui('labelEdit'),'folder-label':ui('labelEdit'),'track-label':ui('labelEdit'),confirm_release:'Подтверждение MusicBrainz'})[o.action]||o.action))+'</b><small><span data-metadata>'+esc(o.name||o.members?.map(id=>catalogArtists.find(a=>a.id===id)?.name||catalogReleases.find(r=>r.id===id)?.name||id).join(' / ')||o.mbid||o.id)+'</span> · '+ui(o.active?'reviewActive':'reviewUndone')+'</small></div>'+(o.active?'<button class="secondary" data-review-undo="'+esc(o.id)+'">'+ui('undoCard')+'</button>':'')+'</div>').join('')+'</div>';
 $('organizer-reload').onclick=loadOrganizer;
 $('organizer-batch').onclick=async()=>{if(confirm(formatUi('reviewBatch',{count:s.obvious_groups})))await applyReview({action:'batch'})};
 $('organizer-joint').onclick=()=>jointDialog();
 el.querySelectorAll('[data-review-action]').forEach(b=>b.onclick=async()=>{const row=b.closest('[data-group]'),g=d.groups.find(x=>x.id===row.dataset.group),op=b.dataset.reviewAction;
 if(op==='rename'){if(confirm('Сохранить выбранное имя карточки без объединения?'))await applyReview({action:'rename',kind:g.kind,id:row.querySelector('.review-target').value,name:row.querySelector('.review-name').value});return}
 if(op==='merge'||op==='keep'){if(!confirm(translateUiMessage(op==='merge'?'Объединить':'Оставить раздельно')+': '+g.members.map(m=>m.name).join(' / ')+'?'))return;await applyReview({action:op,group:g.id,target:row.querySelector('.review-target').value,name:row.querySelector('.review-name').value});return}
 });
 el.querySelectorAll('[data-review-undo]').forEach(b=>b.onclick=()=>{if(confirm(ui('confirmUndo')))applyReview({action:'undo',id:b.dataset.reviewUndo})});
 el.querySelectorAll('[data-joint-track]').forEach(b=>b.onclick=()=>jointDialog(b.dataset.jointTrack));
 }catch(e){el.textContent=e.message}
}
async function applyReview(body){
 const active=session;
 try{
   await organizerPost(body);
   if(session!==active)return;
   await refresh();
   if(session===active){syncPlayer();toast(ui('saved'))}
 }catch(e){if(session===active)toast(e.message)}
}
function jointDialog(id=''){
 const selected=track(id),suggestion=organizerData?.joint.find(j=>j.track===id);
 dialog('Подтвердить участников записи','<form id="joint-form" class="fields"><label>Трек<select data-metadata name="track">'+tracks.map(t=>'<option value="'+esc(t.id)+'" '+(t.id===id?'selected':'')+'>'+esc((t.artist_credit||t.artist)+' — '+t.title)+'</option>').join('')+'</select></label><label>Участники — одно полное имя на строке<textarea name="participants" rows="5" required placeholder="Ozzy Osbourne&#10;Lita Ford">'+esc(suggestion?.suggested_participants.join('\n')||'')+'</textarea></label><p>Запятые и & внутри имени не разделяются. Решение относится только к выбранному треку и может быть отменено.</p><button class="primary">Подтвердить совместную запись</button></form>');
 $('joint-form').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const f=e.currentTarget,body={action:'credit',tracks:[f.track.value],participants:f.participants.value.split('\n').map(x=>x.trim()).filter(Boolean)};close();await applyReview(body)};
}
async function releaseReview(id){
 const release=catalogReleases.find(r=>r.id===id);if(!release)return;
 dialog(ui('offlineId')+': '+release.name,`<p>${ui('localCards')}</p><form id="release-mbid" class="fields"><label>${ui('reviewId')}<input name="mbid" required placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"></label><button class="primary">${ui('save')}</button></form>`);
 $('release-mbid').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const mbid=e.currentTarget.mbid.value.trim();if(confirm('Подтвердить MusicBrainz ID для этого издания?')){close();await applyReview({action:'confirm-release',id,mbid})}};

}

function showRequiredPassword(){
 dialog(tr('change'),'<form id="required-password" class="fields"><p>'+tr('changeHint')+'</p><label>'+tr('newPassword')+'<input name="password" type="password" minlength="12" maxlength="256" required autocomplete="new-password"></label><button class="primary">'+tr('change')+'</button><p role="status"></p></form>');
 $('dialog').querySelector('.dialog-close').remove();$('dialog').addEventListener('cancel',blockRequiredCancel);
 $('required-password').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const f=e.currentTarget;try{await api('/change-password',{method:'POST',body:JSON.stringify({password:f.password.value})});$('dialog').removeEventListener('cancel',blockRequiredCancel);f.reset();close();logout();toast(tr('changed'))}catch(x){f.querySelector('[role=status]').textContent=x.message}};
}
function blockRequiredCancel(e){e.preventDefault()}

// Translate only application-owned UI nodes; never translate catalog metadata.
const originalUi=new WeakMap();
function translateUI(){
 if(!window.sonicTranslations)return;
 const index={en:0,pl:1,uk:2}[language];
 const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 for(let n; n=walk.nextNode();){const parent=n.parentElement;if(!parent||(parent.tagName==='OPTION'&&!parent.hasAttribute('value')&&!parent.closest('#artist-sort'))||parent.closest('[data-action=book-folder],[data-action=book-chapter],[data-action=book-resume],#language-select,#output,#queue-folder,#quality,script,style,textarea,.queue-track small,.queue-candidate span,#profile-name,[data-metadata],.album,.tile b,.row strong,.row small,.record,.now strong,.now small,.queue-title,.folder-open b,[data-file-label],.cover-review b,.management-row b,#device-saved,#device-found'))continue;
  const saved=originalUi.get(n)??n.nodeValue;const trimmed=saved.trim();const entry=window.sonicTranslations[trimmed];let value=entry?(index===undefined?trimmed:entry[index]):null;
  if(value===null&&index!==undefined){
   const patterns=[[/^(\d+) треков · (\d+) альбомов · (\d+) исполнителей$/,['$1 tracks · $2 albums · $3 artists','$1 utworów · $2 albumów · $3 wykonawców','$1 треків · $2 альбомів · $3 виконавців']],[/^Альбомов: (\d+) · Треков: (\d+)$/,['Albums: $1 · Tracks: $2','Albumy: $1 · Utwory: $2','Альбомів: $1 · Треків: $2']],[/^Треков: (\d+)$/,['Tracks: $1','Utwory: $1','Треків: $1']],[/^(.+) · (Действует|Отменено)$/,null],[/^В фоне: (\d+)$/,['In background: $1','W tle: $1','У фоні: $1']],[/^URL и файл ключа задаются только на сервере: (.+)$/,['The URL and key file are configured only on the server: $1','Adres URL i plik klucza konfiguruje się tylko na serwerze: $1','URL і файл ключа налаштовуються лише на сервері: $1']],[/^Готово · (\d+) треков$/,['Ready · $1 tracks','Gotowe · $1 utworów','Готово · $1 треків']],[/^Последнее обновление: (.+)$/,['Last updated: $1','Ostatnia aktualizacja: $1','Останнє оновлення: $1']],[/^Вы вошли как (.+)$/,['Signed in as $1','Zalogowano jako $1','Ви увійшли як $1']],[/^(.+) · (Администратор|Пользователь) · (Отключён|Активен)$/,null]];
   for(const [re,translations] of patterns)if(re.test(trimmed)){if(translations)value=trimmed.replace(re,translations[index]);else if(re.source.includes('Действует')){const m=trimmed.match(re);value=m[1]+' · '+(m[2]==='Действует'?['Active','Aktywne','Діє'][index]:['Undone','Cofnięto','Скасовано'][index])}else {const m=trimmed.match(re),roles=m[2]==='Администратор'?['Administrator','Administrator','Адміністратор']:['User','Użytkownik','Користувач'],states=m[3]==='Активен'?['Active','Aktywny','Активний']:['Disabled','Wyłączony','Вимкнено'];value=m[1]+' · '+roles[index]+' · '+states[index]}break}
   if(trimmed==='◈ ДОМАШНЯЯ БИБЛИОТЕКА')value=['◈ HOME LIBRARY','◈ DOMOWA BIBLIOTEKA','◈ ДОМАШНЯ БІБЛІОТЕКА'][index];
  }
  if(value!==null){originalUi.set(n,saved);n.nodeValue=saved.replace(trimmed,value)}else if(index===undefined&&originalUi.has(n))n.nodeValue=saved;
 }
 for(const el of document.querySelectorAll('[aria-label],[placeholder],[title]'))for(const attr of ['aria-label','placeholder','title']){const key='data-i18n-'+attr;if(!el.hasAttribute(attr))continue;const source=el.id==='toggle'?(audio.paused?'Воспроизвести':'Пауза'):(el.getAttribute(key)||el.getAttribute(attr));const entry=window.sonicTranslations[source];if(entry){el.setAttribute(key,source);el.setAttribute(attr,index===undefined?source:entry[index])}else if(attr==='aria-label'&&source.startsWith('Воспроизвести ')){el.setAttribute(key,source);el.setAttribute(attr,index===undefined?source:window.sonicTranslations['Воспроизвести'][index]+source.slice('Воспроизвести'.length))}}
}
let translationPending=false;new MutationObserver(()=>{if(!translationPending){translationPending=true;setTimeout(()=>{translationPending=false;translateUI()},0)}}).observe(document.body,{subtree:true,childList:true});translateUI();

function translateUiMessage(value){const text=String(value??'');const index={en:0,pl:1,uk:2}[language],dict=window.sonicTranslations||{},entry=dict[text];if(index===undefined)return text;if(entry)return entry[index];const prefix=Object.keys(dict).filter(k=>k.length>=12&&text.startsWith(k)).sort((a,b)=>b.length-a.length)[0];return prefix?dict[prefix][index]+text.slice(prefix.length):text} 
const nativeConfirm=window.confirm.bind(window);window.confirm=message=>nativeConfirm(translateUiMessage(message));

function helpMarkup(){const h=window.sonicHelp?.[language]||window.sonicHelp.en;return heading(h.title)+'<p>'+esc(h.intro)+'</p>'+h.sections.map(([title,body,code,after])=>'<section class="panel help-section"><h3>'+esc(title)+'</h3><p>'+esc(body)+'</p>'+(code?'<pre><code>'+esc(code)+'</code></pre>':'')+(after?'<p>'+esc(after)+'</p>':'')+'</section>').join('')}