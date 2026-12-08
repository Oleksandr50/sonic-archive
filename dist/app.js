'use strict';
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[char]);
const key = 'sonic-archive-v1';
const languages={en:{signIn:'Sign in',login:'Username',password:'Password',title:'Sign in with your account',change:'Change password',newPassword:'New password',changeHint:'Choose a new password to continue.',changed:'Password changed. Please sign in again.',language:'Language'},ru:{signIn:'Войти',login:'Логин',password:'Пароль',title:'Вход по логину и паролю',change:'Сменить пароль',newPassword:'Новый пароль',changeHint:'Чтобы продолжить, задайте новый пароль.',changed:'Пароль изменён. Войдите снова.',language:'Язык'},pl:{signIn:'Zaloguj się',login:'Login',password:'Hasło',title:'Logowanie na konto',change:'Zmień hasło',newPassword:'Nowe hasło',changeHint:'Aby kontynuować, ustaw nowe hasło.',changed:'Hasło zmienione. Zaloguj się ponownie.',language:'Język'},uk:{signIn:'Увійти',login:'Логін',password:'Пароль',title:'Вхід до облікового запису',change:'Змінити пароль',newPassword:'Новий пароль',changeHint:'Щоб продовжити, встановіть новий пароль.',changed:'Пароль змінено. Увійдіть знову.',language:'Мова'}};
let language=localStorage.getItem(key+'language')||'en';if(!languages[language])language='en';document.documentElement.lang=language;
const tr=k=>languages[language][k]||languages.en[k]||k;
function languageSelect(){return '<label>'+tr('language')+'<select id="language-select" onchange="setLanguage(this.value)">'+['en','ru','pl','uk'].map(l=>'<option value="'+l+'" '+(l===language?'selected':'')+'>'+({en:'English',ru:'Русский',pl:'Polski',uk:'Українська'})[l]+'</option>').join('')+'</select></label>'}
async function setLanguage(value){if(!languages[value])return;language=value;localStorage.setItem(key+'language',value);document.documentElement.lang=value;if(session){state.language=value;persist();if(personalReady)await pushPersonal()}render();translateUI()}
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
let settings = read(key+'settings',{url:'',path:'',mode:'demo'});
let session = '', identity = '', scope = '';
let output='phone', remoteState=null;
let favoritePending=new Map(),favoriteBusy=false,favoriteReady=false,favoriteTimer,queueSignature='';
let folderMemory=new Map();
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
audio.volume = .75;
const labels = {help:'Помощь',organize:'Упорядочить каталог',devices:'Устройства воспроизведения',downloads:'Загрузки',home:'Обзор',albums:'Альбомы',artists:'Исполнители',folders:'Папки',queue:'Очередь',playlists:'Плейлисты',favorites:'Избранное',history:'История',smart:'AI-подборки',settings:'Источник музыки',profiles:'Профили',search:'Поиск',group:'Каталог',playlist:'Плейлист'};
const navGroups = [
  ['БИБЛИОТЕКА',[['home','⌂'],['albums','▣'],['artists','♧'],['folders','▱'],['downloads','↓']]],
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
const byId = id => tracks.find(t=>t.id===id);
const all = () => [...new Map(tracks.map(t=>[t.id,{...t,...(settings.mode==='demo'?state.edits[t.id]:{}),id:t.id}])).values()];
const track = id => all().find(t=>t.id===id);
const format = seconds => !Number.isFinite(seconds) ? '0:00' : Math.floor(seconds/60)+':'+String(Math.floor(seconds%60)).padStart(2,'0');
const heading = (title, action='') => '<div class="section-title"><h2>'+esc(title)+'</h2>'+action+'</div>';
const viewButton = (id,text,cls='secondary') => '<button class="'+cls+'" data-view="'+id+'">'+text+'</button>';
const action = (name,text,value='',cls='secondary') => '<button class="'+cls+'" data-action="'+name+'" data-value="'+esc(value)+'">'+text+'</button>';
const empty = text => '<div class="empty">'+esc(text)+'</div>';
const art = t => t.cover_url?'<img class="cover" loading="lazy" src="'+esc(settings.url+t.cover_url)+'" alt="Обложка '+esc(t.album)+'">':t.art&&seed.some(s=>s[4]===t.art)?'<img class="cover" src="art/'+esc(t.art)+'.jpg" alt="">':'<span class="cover cover-placeholder" aria-label="Нет обложки">♫</span>';
const groupKey = (field,t) => field==='album'?(t.release_id||JSON.stringify([t.artist,t.album])):field==='artist'?(t.artist_ids?.[0]||t.artist):t[field];
const artistName=id=>{const name=catalogArtists.find(a=>a.id===id)?.name||id;return name==='Разные исполнители'?translateUiMessage(name):name};
const artistMatches=(t,id)=>t.artist_ids?[...t.artist_ids,...(t.album_artist_ids||[])].includes(id):t.artist===id;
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
function albums(items,home=false){
  return items.length ? '<div class="grid '+(home?'home':'')+'">'+items.map(([name,list])=>'<button class="album"'+groupLink('album',name)+'>'+art(list[0])+'<b>'+esc(list[0].album)+'</b><small>'+esc(list[0].is_compilation?translateUiMessage('Разные исполнители'):(list[0].album_artist||list[0].artist))+(list[0].year?' · '+esc(list[0].year):'')+'</small></button>').join('')+'</div>' : empty('Альбомов пока нет');
}
let shown=[];
function rows(items,context=''){
  const editing=fileEdit&&folderData.admin&&(view==='folders'||view==='group'&&JSON.parse(detail)[0]==='folder');
  shown=items.map(t=>t.id);
  if(!items.length) return empty('Здесь пока нет треков');
  return '<div class="list">'+items.map(t=>'<div data-track-id="'+esc(t.id)+'" class="row '+(editing?'file-edit-row':'')+(t.id===current?' is-current':'')+'">'+(editing?fileCheckbox('track',t.id,t.title):'')+'<button class="icon" data-action="play" data-value="'+esc(t.id)+'" aria-label="Воспроизвести '+esc(t.title)+'">▷</button><div><strong>'+esc(t.title)+'</strong><small class="'+(context==='search'?'search-location':'')+'">'+esc(t.artist)+(context==='search'?' · '+esc(folderName(t.folder)):'')+(t.when?' · '+esc(new Date(t.when).toLocaleString('ru')):'')+'</small></div><span class="record">'+esc(t.album)+'</span><time>'+format(t.duration)+'</time><button class="icon '+(state.likes.includes(t.id)?'on':'')+'" data-action="like" data-value="'+esc(t.id)+'" aria-label="Избранное">'+(state.likes.includes(t.id)?'♥':'♡')+'</button><button class="icon" data-action="track-menu" data-value="'+esc(t.id)+'" aria-label="Действия с треком">⋯</button></div>').join('')+'</div>';
}
function recommendations(){
  const list=all();
  const scores=new Map();
  function vote(genre,n){if(genre) scores.set(genre,(scores.get(genre)||0)+n)}
  for(const id of state.likes) vote(track(id)?.genre,4);
  for(const event of state.history.slice(0,40)) vote(track(event.id)?.genre,1);
  vote(state.taste,12);
  return list.filter(t=>!state.dismissed.includes(t.id)).sort((a,b)=>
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
function render(){
  const logged = settings.mode!=='api'||!!session;
  $('profile-name').textContent=identity||profile;
  $('initial').textContent=(identity||profile).slice(0,1).toUpperCase();
  $('source-name').textContent=settings.mode==='api'?'Домашний сервер':'Демо-библиотека';
  $('source-status').textContent=indexStatus||(settings.mode==='api'?(session?'Подключено':'Требуется вход'):'Каталог доступен');
  $('nav').innerHTML=navGroups.map(([label,entries])=>'<div class="nav-label">'+label+'</div>'+entries.filter(([id])=>id!=='organize'||me?.role==='admin').map(([id,icon])=>'<button data-view="'+id+'" class="nav-btn '+(view===id?'active':'')+'"><span>'+icon+'</span><span>'+labels[id]+'</span></button>').join('')).join('');
  const list=all();
  shown=[];
  let html='';
  if(!logged && !['settings','profiles','help'].includes(view)){
    html=heading('Вход в домашнюю фонотеку')+loginForm();
  } else if(view==='downloads'){
    html=heading('Загрузки')+'<p>Transmission 3.00: безопасный отбор до скачивания поддерживается только для .torrent</p><div class="panel download-form"><div class="download-add"><label>Файл .torrent<input id="torrent-file" type="file" accept=".torrent"></label><button class="primary" onclick="downloadAdd()">Добавить</button></div><div class="download-speed"><label>Загрузка, КиБ/с<input id="dl-down" type="number" min="1" placeholder="Без ограничения"></label><label>Отдача, КиБ/с<input id="dl-up" type="number" min="1" placeholder="Без ограничения"></label><button class="secondary" onclick="downloadLimits()">Сохранить лимиты</button><small>Пустое поле — без ограничения</small></div></div><p id="download-error" role="status"></p><div class="download-table-wrap" tabindex="0" aria-label="Очередь загрузок, горизонтальная прокрутка"><table class="download-table"><thead><tr><th>Название</th><th>Статус</th><th>Прогресс, %</th><th>↓ КиБ/с</th><th>↑ КиБ/с</th><th>Действия</th></tr></thead><tbody id="download-jobs"></tbody></table></div>';
    setTimeout(downloadRefresh,0);
  } else if(view==='organize'){
    html=heading(labels.organize)+(me?.role==='admin'?'<p>Исходные теги и ID треков сохраняются. Совпадение имени — повод для проверки, а не решение.</p><div id="organizer">Загрузка предварительного отчёта…</div>':empty('Требуется администратор'));if(me?.role==='admin')setTimeout(loadOrganizer,0);
  } else if(view==='help'){
    html=helpMarkup();
  } else if(view==='devices'){
    html=heading(labels.devices)+'<button class="primary" onclick="searchDevices()">Найти устройства в сети</button><p id="device-search-status" role="status"></p><h3>Добавленные устройства</h3><div id="device-saved"></div><h3>Найденные устройства</h3><div id="device-found"></div>';
    setTimeout(refreshDevices,0);
  } else if(view==='home'){
    html='<div class="hero"><canvas id="hero-canvas" aria-hidden="true"></canvas><div><div class="hero-mark">◈ '+(settings.mode==='demo'?'РЕЖИМ ДЕМО':'ДОМАШНЯЯ БИБЛИОТЕКА')+'</div><h1>Моя фонотека</h1><p>'+list.length+' треков · '+groups('album').length+' альбомов · '+groups('artist').length+' исполнителей</p>'+action('smart-play','▶ Слушать подборку','','primary')+viewButton('settings','⚙ Источник')+'</div></div>'+
      heading('Альбомы',viewButton('albums','Все альбомы','link'))+albums(groups('album').slice(0,5),true)+
      heading('Треки',viewButton('search','Все треки','link'))+rows(list.slice(0,8));
  } else if(view==='albums'){
    html=heading(labels[view])+albums(groups('album'));
  } else if(view==='folders'){
    html=heading('Папки',fileToolbar())+folderCards(topFolderRecords())+rows(list.filter(t=>t.folder==='.'));
  } else if(view==='artists'){
    html=heading(labels[view])+'<div class="catalog-filters"><label>Имя<input id="artist-filter" value="'+esc(artistFilter)+'" placeholder="Найти исполнителя" oninput="artistFilter=this.value;renderArtists()"></label><label>Сортировка<select id="artist-sort" onchange="artistOrder=this.value;renderArtists()"><option value="name">По имени</option><option value="tracks" '+(artistOrder==='tracks'?'selected':'')+'>По числу треков</option></select></label></div><div class="tiles" id="artist-results"></div>';setTimeout(renderArtists,0);
  } else if(view==='group'){
    const [field,groupId]=JSON.parse(detail);
    const name=field==='folder'?((folderData.folders.find(f=>f.id===groupId)||folderMemory.get(groupId))?.path||(groupId.includes('/')?groupId:'')):groupId;
    const items=list.filter(t=>field==='artist'?artistMatches(t,name):groupKey(field,t)===name);
    if(field==='album')items.sort((a,b)=>(a.disc||0)-(b.disc||0)||(a.track||0)-(b.track||0)||a.title.localeCompare(b.title));
    html=heading(field==='album'?(catalogReleases.find(r=>r.id===name)?.name||items[0]?.album||'Альбом'):field==='artist'?artistName(name):field==='folder'?(folderName(name)||'Папка недоступна'):name,viewButton({album:'albums',artist:'artists',folder:'folders'}[field],'К списку','link'))+
      (field==='folder'?fileToolbar()+folderCards(folderData.folders.filter(f=>f.path.startsWith(name+'/')&&f.path.slice(name.length+1).indexOf('/')<0)):'')+
      (field==='album'&&me?.role==='admin'?'<button class="secondary" onclick="releaseReview('+esc(JSON.stringify(name))+')">'+esc(translateUiMessage('Уточнить релиз и обложку'))+'</button>':'')+(field==='artist'?heading('Альбомы и сборники')+albums(groups('album',items)):'')+'<div class="actions">'+action('play-shown','▶ Воспроизвести','','primary')+'</div>'+heading('Треки')+(field==='album'&&new Set(items.map(t=>t.disc||1)).size>1?discRows(items):rows(items));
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
      (state.lists.length?'<div class="tiles">'+state.lists.map(p=>'<button class="tile" data-action="playlist" data-value="'+esc(p.id)+'"><b>'+esc(p.name)+'</b><small>Треков: '+p.ids.length+'</small></button>').join('')+'</div>':empty('Создайте плейлист или сохраните подборку.'));
  } else if(view==='playlist'){
    const p=state.lists.find(x=>x.id===detail);
    if(p) html=heading(p.name,viewButton('playlists','Все плейлисты','link'))+
      '<div class="actions">'+action('play-shown','▶ Воспроизвести','','primary')+action('list-edit','Редактировать',p.id)+action('list-delete','Удалить',p.id)+'</div>'+heading('Треки')+rows(p.ids.map(track).filter(Boolean));
  } else if(view==='smart'){
    const genres=[...new Set(list.map(t=>t.genre).filter(Boolean))].sort();
    html=heading(labels[view])+'<div class="split"><div class="panel"><h3>Персональный микс</h3><p class="subtle">Подборка учитывает выбранный жанр, избранное и историю прослушивания. Жанры и альбомы можно исправлять вручную.</p><div class="fields"><label>Любимый жанр<select id="taste"><option value="">Любой жанр</option>'+genres.map(g=>'<option '+(g===state.taste?'selected':'')+'>'+esc(g)+'</option>').join('')+'</select></label></div><div class="actions">'+action('smart-play','▶ Слушать','','primary')+action('smart-save','Сохранить микс')+action('smart-reset','Вернуть скрытые')+'</div></div><div class="panel"><h3>Группировка альбомов</h3><p class="subtle">Локальные правила предлагают исполнителя, альбом и жанр по папкам и соседним трекам для треков с неполными тегами. Предложения можно проверить перед сохранением.</p>'+action('classify','Проверить классификацию')+'</div></div>'+heading('Рекомендации')+rows(recommendations());
  } else if(view==='settings'){
    html=heading(labels[view])+'<div class="split"><div class="panel"><h3>Подключение</h3><form id="source-form" class="fields"><label>Источник<select name="mode"><option value="demo">Демо-библиотека</option><option value="api" '+(settings.mode==='api'?'selected':'')+'>Домашний API</option></select></label><label>Адрес API<input name="url" placeholder="https://music.example.net" value="'+esc(settings.url)+'"></label><div class="actions"><button class="primary">Сохранить</button></div></form></div><div class="panel"><h3>Индексация</h3><p class="pill">'+esc(indexStatus||(settings.mode==='demo'?'Демо-каталог готов':'Ожидание подключения'))+'</p><p class="subtle">Последнее обновление: '+esc(lastIndex||'—')+'</p>'+action('refresh','Обновить библиотеку')+'</div></div>'+
    (settings.mode==='api'?(session?'<div class="panel">Вы вошли как '+esc(identity)+' '+action('logout','Выйти')+'</div>':loginForm()):'');
  if(session&&me?.role==='admin'){html+='<section class="panel"><h3>Музыкальные источники</h3><div id="sources-management"></div></section><section class="panel"><h3>Обложки альбомов</h3><div id="covers-management"></div></section>';setTimeout(()=>{loadSources();loadCovers()},0)}
  } else if(view==='profiles'){
    html=heading(labels[view])+(settings.mode==='api'?(session?'<div class="panel"><h3>'+esc(identity)+'</h3>'+languageSelect()+'<p class="subtle">Плейлисты, избранное, история и предпочтения хранятся на сервере и доступны на ваших устройствах.</p><button class="secondary" onclick="importBrowserProfile()">Перенести старые данные браузера</button> '+action('logout','Выйти')+'</div>':loginForm()):
    '<div class="panel"><h3>Локальные демо-профили</h3><p class="subtle">История, плейлисты, предпочтения и избранное сохраняются в этом браузере отдельно для каждого профиля.</p><div class="actions">'+profiles.map(p=>action('switch',esc(p)+(p===profile?' ✓':''),p)).join('')+'</div><form id="profile-form" class="fields"><label>Имя нового профиля<input name="name" required maxlength="48"></label><div><button class="primary">Добавить профиль</button></div></form></div>');
  }
  if(view==='profiles'&&session&&me?.role==='admin'){html+='<section class="panel"><h3>Семейные аккаунты</h3><button class="primary" onclick="newAccount()">Добавить пользователя</button><div id="accounts-management"></div></section>';setTimeout(loadAccounts,0)}
  $('main').innerHTML=html;
  if($('taste')) $('taste').onchange=e=>{state.taste=e.target.value;persist();render()};
  draw();
}
function loginForm(){
  return '<div class="panel"><h3>'+tr('title')+'</h3>'+languageSelect()+'<form id="login-form" class="fields"><label>'+tr('login')+'<input name="login" autocomplete="username" required></label><label>'+tr('password')+'<input name="password" type="password" autocomplete="current-password" required></label><div><button class="primary">'+tr('signIn')+'</button></div></form></div>';
}
function navigate(id,arg=''){
  view=id;detail=arg;fileSelection.clear();if(!['folders','group'].includes(id))fileEdit=false;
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
  document.querySelectorAll('[data-track-id]').forEach(el=>{el.classList.toggle('is-current',el.dataset.trackId===current);if(el.dataset.trackId===current)el.setAttribute('aria-current','true');else el.removeAttribute('aria-current')});
  updateFavoriteButtons();renderQueueItems();
  const t=track(current);
  $('now-title').textContent=t?.title||'Выберите трек';
  $('now-artist').textContent=t?.artist||'Демо-библиотека';
  $('mini-art').innerHTML=t?art(t):'♫';
  $('now-like').textContent=state.likes.includes(current)?'♥':'♡';
  const paused=output!=='phone'?remoteState?.status!=='play':audio.paused;
  $('toggle').textContent=paused?'▶':'❚❚';
  $('toggle').setAttribute('aria-label',paused?'Воспроизвести':'Пауза');
}
function stop(){playbackRequest++;current='';queue=[];audio.pause();audio.removeAttribute('src');audio.load();syncPlayer();time()}
async function play(id,ids){
  const t=byId(id);
  if(!t) return toast('Выберите трек');
  if(ids) queue=[...new Set(ids)];
  if(!queue.includes(id)) queue=[id];
  if(output!=='phone'){
    if(settings.mode!=='api'||!session)return toast('Войдите в домашний сервер');
    audio.pause();current=id;
    const pos=queue.indexOf(id);
    await remoteAction('play',{id,ids:queue.slice(pos)});return;
  }
  const request=++playbackRequest;
  audio.pause();
  current=id;listened=0;prevTime=0;recorded=false;
  try{
    if(settings.mode==='api'){
      const stream=await api('/stream-ticket',{method:'POST',body:JSON.stringify({id})});
      if(request!==playbackRequest)return;
      audio.src=settings.url+stream.path;
    }else audio.src=t.src;
    await audio.play();
    if(request!==playbackRequest)return;
    if('mediaSession' in navigator && 'MediaMetadata' in window) navigator.mediaSession.metadata=new MediaMetadata({title:track(id).title,artist:track(id).artist,album:track(id).album});
  }catch(e){if(request===playbackRequest&&e.name!=='AbortError')toast('Воспроизведение: '+e.message)}
  syncPlayer();
}
function step(direction,auto=false){
  if(output!=='phone'){if(!auto)remoteAction(direction>0?'next':'prev');return;}
  if(!queue.length)return;
  const i=queue.indexOf(current);
  let n=i+direction;
  if(shuffle&&queue.length>1&&direction>0)n=(i+1+Math.floor(Math.random()*(queue.length-1)))%queue.length;
  if(n<0||n>=queue.length){
    if(auto&&!repeat)return;
    n=(n+queue.length)%queue.length;
  }
  play(queue[n]);
}
function mark(){
  if(recorded||!current)return;
  recorded=true;
  state.history.unshift({id:current,at:Date.now()});
  state.history=state.history.slice(0,160);
  persist();
  if(view==='history')render();
}
function time(){
  if(output!=='phone')return;
  $('elapsed').textContent=format(audio.currentTime);
  $('duration').textContent=format(audio.duration);
  $('seek').value=Number.isFinite(audio.duration)&&audio.duration>0?audio.currentTime/audio.duration*100:0;
}
function toggleLike(id){
  if(!track(id))return;
  const at=state.likes.indexOf(id);
  if(at===-1)state.likes.push(id);else state.likes.splice(at,1);
  if(settings.mode==='api'&&session){favoritePending.set(id,state.likes.includes(id));saveFavoritePending();clearTimeout(favoriteTimer);favoriteTimer=setTimeout(flushFavorites,100)}
  persist();if(view==='favorites')render();syncPlayer();
}
function editList(id){
  const p=state.lists.find(x=>x.id===id);
  const order=[...(p?.ids||[]).map(track).filter(Boolean),...all().filter(t=>!p?.ids.includes(t.id))];
  dialog(p?'Редактировать плейлист':'Новый плейлист','<form id="list-form" class="fields" data-id="'+esc(id)+'"><label>Название<input name="name" required maxlength="70" value="'+esc(p?.name)+'"></label><small>Отметьте треки. Переместите выбранные треки кнопками ↑ и ↓.</small><div class="scroll">'+order.map(t=>'<div class="check"><label class="check"><input type="checkbox" name="track" value="'+esc(t.id)+'" '+(p?.ids.includes(t.id)?'checked':'')+'>'+esc(t.title)+' · '+esc(t.artist)+'</label>'+action('up','↑','','icon')+action('down','↓','','icon')+'</div>').join('')+'</div><div><button class="primary">Сохранить</button></div></form>');
  $('list-form').querySelectorAll('[data-action]').forEach(b=>b.type='button');
}
function menuTrack(id){
  const t=track(id);
  if(!t)return;
  const p=state.lists.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.name)+'</option>').join('');
  dialog(t.title,(settings.mode==='demo'||me?.role==='admin'?'<form id="track-form" class="fields" data-id="'+esc(id)+'"><label>Название<input name="title" value="'+esc(t.title)+'" required></label><label>Исполнитель<input name="artist" value="'+esc(t.artist)+'" required></label><label>Альбом<input name="album" value="'+esc(t.album)+'" required></label><label>Жанр<input name="genre" value="'+esc(t.genre)+'"></label><div><button class="primary">Сохранить классификацию</button></div></form>':'')+'<div class="actions">'+(p?'<select id="playlist-select" aria-label="Плейлист">'+p+'</select>'+action('add-list','Добавить',id):action('list-new','Создать плейлист'))+action('dismiss','Скрыть из рекомендаций',id)+'</div>');
  $('dialog').insertAdjacentHTML('beforeend',action('file-properties','Свойства','track:'+id));
}
function classification(){
  if(settings.mode==='api'&&me?.role!=='admin')return toast('Правки общего каталога доступны администратору');
  const catalog=all();
  const byFolder=new Map();
  for(const t of catalog){
    if(!byFolder.has(t.folder))byFolder.set(t.folder,[]);
    byFolder.get(t.folder).push(t);
  }
  const proposals=catalog.filter(t=>!state.edits[t.id]).map(t=>{
    const parts=t.folder.split('/').filter(part=>part&&part!=='.');
    const peers=byFolder.get(t.folder);
    const known=(field,missing)=>peers.find(p=>p[field]&&p[field]!==missing)?.[field];
    const album=t.album&&t.album!=='Без альбома'?t.album:known('album','Без альбома')||parts.at(-1)||t.album;
    const artist=t.artist&&t.artist!=='Неизвестный исполнитель'?t.artist:known('artist','Неизвестный исполнитель')||parts.at(-2)||t.artist;
    const genre=t.genre||known('genre','')||'';
    return {id:t.id,title:t.title,album,artist,genre,changed:album!==t.album||artist!==t.artist||genre!==t.genre};
  }).filter(p=>p.changed);
  if(!proposals.length)return dialog('Классификация',empty('В текущем каталоге нет треков с неполными тегами. Через «⋯» можно исправить любой трек.'));
  dialog('Классификация','<form id="class-form" class="fields"><div class="scroll">'+proposals.map(p=>'<label class="check"><input type="checkbox" name="choice" value="'+esc(JSON.stringify(p))+'" checked>'+esc(p.title+' · '+p.artist+' / '+p.album+(p.genre?' · '+p.genre:''))+'</label>').join('')+'</div><div><button class="primary">Применить выбранные</button></div></form>');
}
async function api(path,opts={}){
  if(!settings.url)throw Error('Укажите адрес API');
  const headers={...opts.headers};
  if(opts.body) headers['Content-Type']='application/json';
  if(session)headers.Authorization='Bearer '+session;
  const response=await fetch(settings.url+path,{...opts,headers,signal:AbortSignal.timeout(10000)});
  if(response.status===401 && session){logout();throw Error('Сессия истекла. Войдите снова.')}
  const data=await response.json();
  if(!response.ok){const error=Error(translateUiMessage(data.error||'Ошибка API '+response.status));error.status=response.status;throw error;}
  return data;
}
function logout(){
  me=null;personalBase={};catalogRevision='';personalReady=false;personalDirty=false;clearTimeout(personalTimer);
  favoriteReady=false;favoritePending=new Map();clearTimeout(favoriteTimer);
  fileEdit=false;fileSelection.clear();folderData={folders:[],tracks:[],admin:false};folderMemory.clear();
  playlistReady=false;playlistDirty=false;playlistBase=[];clearTimeout(playlistTimer);
  stop();session='';identity='';scope='';tracks=[];indexStatus='';lastIndex='';state=defaultState();close();render();
}
let pollTimer;
async function refresh(scan=false){
  if(settings.mode==='demo'){
    tracks=demo;indexStatus='Демо-каталог обновлён';lastIndex=new Date().toLocaleString('ru');render();return;
  }
  if(!session)return toast('Войдите в домашний API');
  clearTimeout(pollTimer);
  try{
    if(scan)await api('/scan',{method:'POST'});
    const catalog=await api('/catalog');
    tracks=catalog.tracks;catalogArtists=catalog.artists||[];catalogReleases=catalog.releases||[];catalogRevision=String(catalog.revision??'');
    try{folderData=await api('/file-catalog');for(const f of folderData.folders)folderMemory.set(f.id,f)}catch{folderData={folders:[],tracks:[],admin:false}}
    const status=catalog.index;
    indexStatus=status.running?'Индексация · '+status.count+' треков':status.error?'Ошибка: '+status.error:'Готово · '+tracks.length+' треков';
    lastIndex=status.updated?new Date(status.updated*1000).toLocaleString('ru'):'';
    if(status.running)pollTimer=setTimeout(()=>refresh(),1600);
  }catch(e){indexStatus='Ошибка подключения';toast(e.message)}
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
    case 'file-edit':fileEdit=!fileEdit;fileSelection.clear();render();break;
    case 'file-properties':showFileProperties(id);break;
    case 'file-delete':confirmFileDelete();break;
    case 'file-confirm':awaitFileJob('trash');break;
    case 'file-trash':showTrash();break;
    case 'file-restore':restoreTrash(id);break;
    case 'group':navigate('group',id);break;
    case 'playlist':navigate('playlist',id);break;
    case 'play':play(id,shown);break;
    case 'play-shown':play(shown[0],shown);break;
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
      api('/logout',{method:'POST'}).catch(()=>{});logout();break;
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
      case 'source-form':{
        let url=values.url.trim().replace(/\/$/,'');
        if(values.mode==='api'){
          const check=new URL(url||location.origin);
          if(!['https:','http:'].includes(check.protocol)||check.username||check.password||check.search||check.hash)throw Error('Введите корректный адрес HTTP(S)');
          if(location.protocol==='https:'&&check.protocol!=='https:')throw Error('Для Sites нужен HTTPS-адрес API');
          url=check.href.replace(/\/$/,'');
        }
        logout();settings={mode:values.mode,url,path:settings.path||''};save(key+'settings',settings);
        if(settings.mode==='demo'){tracks=demo;state=read(key+'user:'+profile,defaultState())}
        render();toast('Источник сохранён');break;
      }
      case 'login-form':{
        const b=form.querySelector('button');b.disabled=true;
        try{
          const result=await api('/login',{method:'POST',body:JSON.stringify(values)});
          identity=result.user;session=result.token;scope=settings.url+'|'+identity;
          if(result.must_change){form.reset();showRequiredPassword();break;}
          state=read(key+'user:'+scope,defaultState());me=await api('/me');await loadPlaylists();await loadFavorites();await loadPersonal();form.reset();
          await refresh();await migrateCatalogEdits();await refreshDevices();navigate('home');
        }finally{b.disabled=false}
        break;
      }
      case 'track-form':if(settings.mode==='api'){await api('/catalog-edits',{method:'POST',body:JSON.stringify({changes:[{id:form.dataset.id,...values}]})});await refresh()}else{state.edits[form.dataset.id]=values;persist()}close();render();syncPlayer();toast('Исправления сохранены в каталоге');break;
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
$('shuffle').onclick=e=>{shuffle=!shuffle;e.currentTarget.classList.toggle('on',shuffle);e.currentTarget.setAttribute('aria-pressed',shuffle);state.shuffle=shuffle;persist();toast(shuffle?'Перемешивание включено':'Перемешивание выключено')};
$('repeat').onclick=e=>{repeat=!repeat;e.currentTarget.classList.toggle('on',repeat);e.currentTarget.setAttribute('aria-pressed',repeat);state.repeat=repeat;persist();toast(repeat?'Повтор включён':'Повтор выключен')};
$('queue').onclick=showQueue;
$('now-like').onclick=()=>toggleLike(current);
$('volume').onchange=e=>{if(output!=='phone')remoteAction('volume',{value:Math.round(Number(e.target.value)*100)});else{state.volume=audio.volume;persist()}};
$('volume').oninput=e=>{if(output==='phone'){audio.muted=false;audio.volume=Number(e.target.value)}};
$('mute').onclick=()=>{if(output!=='phone'){remoteAction('volume',{value:remoteState?.volume?0:15});return;}audio.muted=!audio.muted;$('mute').classList.toggle('on',audio.muted)};
$('seek').oninput=e=>{if(output!=='phone')return;if(Number.isFinite(audio.duration))audio.currentTime=audio.duration*Number(e.target.value)/100};
audio.addEventListener('timeupdate',()=>{
  time();
  const jump=audio.currentTime-prevTime;
  if(!audio.seeking&&jump>0&&jump<1.25)listened+=jump;
  prevTime=audio.currentTime;
  if(listened>=Math.min(12,audio.duration*.6))mark();
});
audio.addEventListener('seeked',()=>{prevTime=audio.currentTime});
audio.addEventListener('ended',()=>{if(listened>=1)mark();step(1,true)});
for(const event of ['loadedmetadata','emptied'])audio.addEventListener(event,time);
for(const event of ['playing','pause','ended'])audio.addEventListener(event,syncPlayer);
if('mediaSession' in navigator){
  navigator.mediaSession.setActionHandler('nexttrack',()=>step(1));
  navigator.mediaSession.setActionHandler('previoustrack',()=>step(-1));
}
window.addEventListener('resize',draw);
if(settings.mode==='api'){tracks=[];state=defaultState()}
render();
// A self-hosted page already knows its API address. Browser demo profiles are
// separate from server accounts and do not authorize download management.
let localApiDetection;
function detectLocalApi(){
  if(localApiDetection)return localApiDetection;
  localApiDetection=(async()=>{
    if(!['http:','https:'].includes(location.protocol))return;
    try{
      const response=await fetch(location.origin+'/catalog',{signal:AbortSignal.timeout(4000)});
      if(!response.headers.get('Content-Type')?.includes('application/json'))return;
      const data=await response.json();
      if(!((response.status===401&&data.error==='Требуется вход')||(response.ok&&Array.isArray(data.tracks))))return;
      if(settings.mode!=='api'||!settings.url){
        settings={...settings,mode:'api',url:location.origin};
        save(key+'settings',settings);tracks=[];state=defaultState();render();
      }
    }catch{/* A separately hosted demo can still use its configured remote API. */}
  })();
  return localApiDetection;
}
detectLocalApi();

let downloadPolling=false;
async function downloadRefresh(){
 if(view!=='downloads'||downloadPolling)return;
 downloadPolling=true;
 try{const d=await api('/downloads');if(view!=='downloads')return;renderDownloadRows(d);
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
  const values=[j.name||id,[j.status,j.error].filter(Boolean).join(' · '),Number(j.percent||0).toFixed(1),((j.down||0)/1024).toFixed(1),((j.up||0)/1024).toFixed(1)];
  values.forEach((v,i)=>{if(row.cells[i].textContent!==v)row.cells[i].textContent=v});
  const paused=j.paused||j.status==='Пауза';const actions=[['pause','Пауза',!!j.local_cleaned||paused],['resume','Пуск',!!j.local_cleaned||!paused],['remove','Удалить',false]];
  const signature=JSON.stringify(actions);
  if(row.cells[5].dataset.actions!==signature){
   const buttons=document.createElement('div');buttons.className='row-actions';
   for(const [action,label,disabled] of actions){const b=document.createElement('button');b.className='secondary';b.textContent=label;b.disabled=disabled;b.onclick=()=>downloadAction(action,id);buttons.append(b)}
   row.cells[5].replaceChildren(buttons);row.cells[5].dataset.actions=signature;
  }
 }
 for(const row of rows.values())row.remove();
}
async function downloadAction(action,id,extra={}){try{await api('/downloads',{method:'POST',body:JSON.stringify({action,id,...extra})});await downloadRefresh()}catch(e){toast(e.message)}}
async function downloadAdd(){let f=$('torrent-file').files[0],torrent;if(f){if(f.size>2000000)return toast('Слишком большой файл');const b=new Uint8Array(await f.arrayBuffer());let s='';for(const c of b)s+=String.fromCharCode(c);torrent=btoa(s)}await downloadAction('add',null,{torrent})}
function downloadLimits(){downloadAction('limits',null,Object.fromEntries(['down','up'].map(k=>[k,$('dl-'+k).value===''?null:Number($('dl-'+k).value)])))}
setInterval(downloadRefresh,3000);

async function remoteAction(action,extra={}){
 try{remoteState=await api(output==='arylic'?'/arylic':'/device-player',{method:'POST',body:JSON.stringify({action,device:output,...extra})});showRemote();return true}
 catch(e){toast(e.message);$('output-status').textContent=e.message;return false}
}
function showRemote(){
 if(output==='phone'||!remoteState)return;
 const r=remoteState;
 current=r.queue[r.index]||'';queue=r.queue;
 $('output-status').textContent=r.error||({play:'Играет',pause:'Пауза',stop:'Остановлен',load:'Подключение…'}[r.status]||r.status);
 $('seek').disabled=true;$('shuffle').disabled=true;$('repeat').disabled=true;
 $('elapsed').textContent=format(r.position);$('duration').textContent=format(r.duration);
 $('seek').value=r.duration?r.position/r.duration*100:0;
 if(document.activeElement!==$('volume'))$('volume').value=r.volume/100;
 syncPlayer();
}
$('output').onchange=async e=>{
 const value=e.target.value;
 if(value!==output&&output!=='phone'){
  try{await api(output==='arylic'?'/arylic':'/device-player',{method:'POST',body:JSON.stringify({action:'stop',device:output})})}catch(err){toast('Прежнее устройство не отвечает; переключаю выход.')}
 }
 output=value;remoteState=null;current='';queue=[];audio.pause();
 for(const id of ['seek','shuffle','repeat'])$(id).disabled=output!=='phone';
 if(output!=='phone')await pollRemote();
 else{$('output-status').textContent='';current='';queue=[];syncPlayer();time()}
};
async function pollRemote(){
 if(output==='phone'||!session)return;
 try{remoteState=await api(remoteEndpoint());showRemote()}catch(e){$('output-status').textContent=e.message}
}
setInterval(pollRemote,1500);

async function toggleRemote(){
 try{
  remoteState=await api(remoteEndpoint());showRemote();
  if(!remoteState.active){const id=queue.includes(current)?current:queue[0];return id?remoteAction('select',{id}):play(tracks[0]?.id,tracks.map(t=>t.id))}
  if(!['play','pause'].includes(remoteState.status))return toast('Дождитесь подключения Arylic');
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
 try{deviceSnapshot=await api('/devices');renderDevices()}catch(e){if($('device-search-status'))$('device-search-status').textContent=e.message}
}
function renderDevices(){
 const select=$('output'),selected=select.value;
 select.replaceChildren();for(const [id,name] of [['phone',translateUiMessage('Этот телефон')],...(deviceSnapshot.arylic_configured?[['arylic',translateUiMessage('Моя система')]]:[]),...deviceSnapshot.saved.map(d=>[d.id,d.name+(d.available?'':' — '+translateUiMessage('Недоступно'))])]){const o=document.createElement('option');o.value=id;o.textContent=name;select.append(o)}
 select.value=[...select.options].some(o=>o.value===selected)?selected:'phone';
 if(view!=='devices')return;
 $('device-search-status').textContent=deviceSnapshot.scanning?'Поиск mDNS / SSDP с Ubuntu…':deviceSnapshot.errors.length?deviceSnapshot.errors.join('; '):deviceSnapshot.found.length?'Поиск завершён':'Устройства пока не найдены. Нажмите «Найти устройства в сети».';
 for(const [target,items,saved] of [['device-saved',deviceSnapshot.saved,true],['device-found',deviceSnapshot.found,false]]){
  const box=$(target);box.replaceChildren();for(const d of items){const panel=document.createElement('article');panel.className='panel';const name=document.createElement('strong'),type=document.createElement('p'),b=document.createElement('button');name.textContent=d.name;type.textContent=d.type+' · '+translateUiMessage(d.available?'Доступно':'Недоступно');b.className='secondary';const exists=deviceSnapshot.saved.some(x=>x.id===d.id);b.textContent=translateUiMessage(saved?'Удалить':exists?'Добавлено':'Добавить');b.disabled=!saved&&exists;b.onclick=()=>deviceAction(saved?'remove':'add',d.id);panel.append(name,type,b);box.append(panel)}
 }
}
async function searchDevices(){await deviceAction('search')}
async function deviceAction(action,id){
 try{
  if(action==='remove'&&output===id){await api('/device-player',{method:'POST',body:JSON.stringify({device:id,action:'stop'})});output='phone';audio.pause();current='';queue=[];for(const key of ['seek','shuffle','repeat'])$(key).disabled=false;syncPlayer();time();$('output-status').textContent='';$('output').value='phone';}deviceSnapshot=await api('/devices',{method:'POST',body:JSON.stringify({action,id})});renderDevices()}
 catch(e){toast(e.message)}
}
let deviceRefreshTicks=0;
setInterval(()=>{if(session&&document.visibilityState==='visible'&&(view==='devices'||deviceSnapshot.scanning||++deviceRefreshTicks>=7)){deviceRefreshTicks=0;refreshDevices()}},1500);

function folderName(path){
 const record=folderData.folders.find(f=>f.path===path)||[...folderMemory.values()].find(f=>f.path===path);if(record)return record.label;
 const parts=path.split('/');if(parts[0]==='Torrents'&&/^[a-f0-9]{40}$/i.test(parts[1]||''))return parts.slice(2).join(' / ')||'Импортированный альбом';
 return path;
}
function topFolderRecords(){
 return folderData.folders.filter(f=>{
  const p=f.path.split('/');
  if(p[0]==='Torrents'&&/^[a-f0-9]{40}$/i.test(p[1]||''))return p.length===3||(p.length===2&&tracks.some(t=>t.folder===f.path));
  return p.length===1;
 }).sort((a,b)=>a.label.localeCompare(b.label));
}
function fileCheckbox(kind,id,label,disabled=false){
 const key=kind+':'+id;
 return '<label class="file-check"><input type="checkbox" data-file-kind="'+kind+'" data-file-id="'+esc(id)+'" data-file-label="'+esc(label)+'" '+(fileSelection.has(key)?'checked ':'')+(disabled?'disabled ':'')+'aria-label="Выбрать '+esc(label)+'"></label>';
}
function folderCards(folders){return '<div class="tiles folder-tiles">'+folders.map(f=>'<article class="tile folder-card" data-folder-id="'+esc(f.id)+'">'+(fileEdit&&folderData.admin?fileCheckbox('folder',f.id,f.label,f.protected):'')+'<button class="folder-open"'+groupLink('folder',f.id)+'><b>'+esc(f.label)+'</b></button><small>Треков: '+f.count+'</small>'+action('file-properties','Свойства','folder:'+f.id,'link')+'</article>').join('')+'</div>'}
function fileToolbar(){
 if(!folderData.admin)return '';
 return '<div class="actions file-toolbar">'+action('file-edit',fileEdit?'Выйти из режима':'Редактировать')+(fileEdit?'<button class="secondary" data-action="file-delete" '+(!fileSelection.size?'disabled':'')+'>Удалить</button><span id="selected-count">Выбрано: '+fileSelection.size+'</span>':'')+action('file-trash','Корзина')+'</div>';
}
document.addEventListener('change',e=>{
 if(!e.target.matches('[data-file-id]'))return;
 const el=e.target,key=el.dataset.fileKind+':'+el.dataset.fileId;
 if(el.checked)fileSelection.set(key,{kind:el.dataset.fileKind,id:el.dataset.fileId,label:el.dataset.fileLabel});else fileSelection.delete(key);
 const b=document.querySelector('[data-action=file-delete]');if(b)b.disabled=!fileSelection.size;
 if($('selected-count'))$('selected-count').textContent='Выбрано: '+fileSelection.size;
});
function showFileProperties(key){
 const [kind,id]=key.split(':');const record=kind==='folder'?folderData.folders.find(f=>f.id===id):folderData.tracks.find(t=>t.id===id);
 if(!record)return;
 dialog('Свойства','<p>'+esc(record.label||record.title)+'</p><p>Путь в музыкальной библиотеке:</p><code class="property-path">'+esc(record.full_path||((folderData.root?folderData.root+'/':'')+(record.path||record.folder)))+'</code>');
}
function confirmFileDelete(){
 if(!fileSelection.size)return;
 dialog('Переместить в корзину?','<p>Будут обработаны выбранные элементы. Музыку можно восстановить из корзины.</p><ul>'+[...fileSelection.values()].map(x=>'<li>'+esc(x.label)+'</li>').join('')+'</ul>'+action('file-confirm','Переместить в корзину','','primary')+' '+action('close','Отмена'));
}
async function awaitFileJob(operation,items=[...fileSelection.values()]){
 try{
  close();const response=await api('/files',{method:'POST',body:JSON.stringify({action:operation,items,confirm:true})});toast('Операция выполняется…');
  let result;do{await new Promise(r=>setTimeout(r,700));result=await api('/file-jobs?id='+encodeURIComponent(response.job));if(result.error)throw Error('Операция прервана. Проверьте корзину: '+result.error)}while(!result.done);
  fileSelection.clear();await refresh(operation!=='purge');
  const text=result.results.map(r=>'<li>'+esc(folderName(r.path||r.id))+' — '+esc(r.ok?(r.permanent?'Удалено навсегда':(r.warning||'Убрано / восстановлено')):r.error)+'</li>').join('');dialog('Результат операции','<ul>'+text+'</ul>'+action('close','Закрыть'));
 }catch(e){toast(e.message)}
}
async function showTrash(){
 try{const d=await api('/trash');dialog('Корзина',d.items.length?d.items.map(x=>'<div class="panel"><p class="property-path">'+esc(x.relative)+'</p><small>'+esc(({trashed:'В корзине',copied:'В корзине',copying:'Незавершённая операция',prepared:'Незавершённая операция',error:'Требуется восстановление'})[x.state]||x.state)+'</small><p>'+esc(x.error||x.warning||'')+'</p>'+action('file-restore','Восстановить',x.id)+' '+action('trash-purge','Удалить навсегда',x.id)+'</div>').join(''):empty('Корзина пуста'))}catch(e){toast(e.message)}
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
 const folders=[...new Set(all().map(t=>t.folder))];
 return '<section id="queue-window"><div id="queue-items"></div><div class="panel queue-browser"><h3>Добавить из папки</h3><label>Папка<select id="queue-folder">'+folders.map(path=>'<option value="'+esc(path)+'">'+esc(folderName(path))+'</option>').join('')+'</select></label><label>Название песни<input id="queue-search" type="search" placeholder="Поиск по названию"></label><div id="queue-candidates"></div></div></section>';
}
function showQueue(){if(view==='queue'){close();queueSignature='';renderQueueItems();renderQueueCandidates();return}dialog('Очередь воспроизведения',queueMarkup());queueSignature='';renderQueueItems();renderQueueCandidates()}
function renderQueueItems(){
 const box=$('queue-items');if(!box)return;
 const signature=JSON.stringify([queue,current,state.likes,output==='phone'?audio.paused:remoteState?.status]);if(signature===queueSignature&&box.childElementCount)return;queueSignature=signature;
 box.innerHTML=queue.length?queue.map(id=>{const t=track(id);return '<article class="queue-track '+(id===current?'is-current':'')+'" data-track-id="'+esc(id)+'"><div><button class="queue-title" data-action="queue-play" data-value="'+esc(id)+'">'+esc(t?.title||id)+'</button><small>'+esc(t?.artist||'Трек недоступен')+'</small><span class="queue-playing">'+(id===current?(output==='phone'?(audio.paused?'Текущий трек · Пауза':'Сейчас играет'):(remoteState?.status==='play'?'Сейчас играет':'Текущий трек')):'')+'</span></div><div class="queue-track-actions">'+action('like',state.likes.includes(id)?'♥':'♡',id,'icon')+action('queue-list','В плейлист',id)+ (id===current?'':'<button class="icon" data-action="queue-remove" data-value="'+esc(id)+'" aria-label="Убрать из очереди">×</button>')+'</div></article>'}).join(''):empty('Очередь пуста. Добавьте песни из папки ниже.');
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
 if(!byId(id))return;
 if(output!=='phone'){if(!await remoteAction('enqueue',{ids:[id]}))return}else queue=[...new Set([...queue,id])];
 renderQueueItems();renderQueueCandidates();toast('Добавлено в очередь');
}
async function removeQueueTrack(id){
 if(id===current)return;
 if(output!=='phone'){if(!await remoteAction('dequeue',{id}))return}else queue=queue.filter(x=>x!==id);
 renderQueueItems();renderQueueCandidates();
}
async function playFromQueue(id){if(output!=='phone')await remoteAction('select',{id});else await play(id);renderQueueItems()}
function chooseQueuePlaylist(id){
 if(!state.lists.length)return toast('Сначала создайте плейлист в разделе «Плейлисты».');
 dialog('Добавить в плейлист','<p>'+esc(track(id)?.title||id)+'</p><select id="queue-playlist-choice">'+state.lists.map(p=>'<option value="'+esc(p.id)+'">'+esc(p.name)+'</option>').join('')+'</select>'+action('queue-list-add','Добавить',id,'primary'));
}
function addQueuePlaylist(id){const p=state.lists.find(x=>x.id===$('queue-playlist-choice').value);if(p&&!p.ids.includes(id)){p.ids.push(id);persist()}close();showQueue();toast('Добавлено в плейлист')}

function togglePhone(){
 if(!audio.paused)return audio.pause();
 if(current&&audio.getAttribute('src'))return audio.play().catch(e=>toast(e.message));
 if(queue.length)return play(queue[0]);
 return play(tracks[0]?.id,tracks.map(t=>t.id));
}

$('dialog').addEventListener('cancel',e=>{e.preventDefault();close()});
function confirmTrashPurge(id){
 dialog('Удалить из корзины навсегда?','<p>Это действие нельзя отменить. Исходная музыка в библиотеке не затрагивается.</p>'+action('close','Отмена')+' <button class="primary" id="trash-purge-confirm">Удалить навсегда</button>');
 $('trash-purge-confirm').onclick=()=>awaitFileJob('purge',[{id}]);
}

// Server-backed personal state. The first merge imports browser history without
// replacing preferences already saved on the account.
function personalPreferences(){return {taste:state.taste||'',dismissed:state.dismissed||[],...(state.language?{language:state.language}:{}),...(state.volume!==undefined?{volume:state.volume}:{}),...(state.shuffle!==undefined?{shuffle:state.shuffle}:{}),...(state.repeat!==undefined?{repeat:state.repeat}:{})}}
function acceptPersonal(remote){personalBase=JSON.parse(JSON.stringify(remote.preferences||{}));state.history=remote.history||[];Object.assign(state,remote.preferences);if(languages[state.language]){language=state.language;localStorage.setItem(key+'language',language);document.documentElement.lang=language}if(typeof state.volume==='number'){audio.volume=state.volume;if(output==='phone')$('volume').value=state.volume}if(typeof state.shuffle==='boolean'){shuffle=state.shuffle;$('shuffle').classList.toggle('on',shuffle)}if(typeof state.repeat==='boolean'){repeat=state.repeat;$('repeat').classList.toggle('on',repeat)}save(key+'user:'+scope,state)}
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
 if(!session||!personalReady||personalBusy||personalDirty||document.visibilityState!=='visible')return;
 const active=session;
 try{const remote=await api('/personal');if(session!==active)return;const before=JSON.stringify([state.history,state.taste,state.dismissed]);acceptPersonal(remote);if(before!==JSON.stringify([state.history,state.taste,state.dismissed])&&['history','smart'].includes(view))render()}catch{}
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
 el.querySelectorAll('[data-account-role]').forEach(b=>b.onclick=async()=>{if(!confirm('Изменить роль пользователя?'))return;try{await postJSON('/accounts',{action:'role',id:b.dataset.accountRole,role:b.dataset.role});await loadAccounts()}catch(e){toast(e.message)}});
 el.querySelectorAll('[data-account-reset]').forEach(b=>b.onclick=()=>accountPassword(b.dataset.accountReset));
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
 el.innerHTML='<p>Встроенная обложка → cover.jpg / folder.jpg → MusicBrainz / Cover Art Archive. Спорные совпадения требуют вашего выбора. Изменения сохраняются в приложении.</p><button id="covers-reload" class="secondary">Обновить результаты</button><small>В фоне: '+data.pending+'</small>'+groups('album').map(([,ts])=>{const t=ts[0],r=byRelease.get(t.release_id)||{};return '<article class="cover-review" data-release="'+esc(t.release_id)+'">'+art(t)+'<div><b>'+esc(t.album)+'</b><small>'+esc(t.is_compilation?translateUiMessage('Разные исполнители'):(t.album_artist||t.artist))+'</small><p>'+esc(r.error||r.status||r.local_kind||'Ожидание поиска')+'</p><label>Выбрать обложку вручную<input type="file" accept="image/jpeg,image/png,image/webp" data-cover-upload="'+esc(t.release_id)+'"></label><div class="cover-candidates">'+(r.candidates||[]).map(c=>'<div><img class="cover" src="'+esc(settings.url+c.cover_url)+'" alt="Вариант обложки"><small>'+esc(c.title+' · '+c.artist+' · '+c.year)+' · Треки: '+Math.round(c.track_match*100)+'%</small><button class="secondary" data-cover-apply="'+esc(c.id)+'" data-release="'+esc(t.release_id)+'">Применить</button></div>').join('')+'</div><button class="secondary" data-cover-skip="'+esc(t.release_id)+'">Пропустить</button></div></article>'}).join('');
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
   $('legacy-result').textContent='Перенос завершён. Добавлено плейлистов: '+changes.length+', избранных треков: '+add.length+'.';b.textContent='Готово';
  }catch(x){$('legacy-result').textContent=x.message;b.disabled=false}
 };
}

// Cached catalog revision avoids transferring the whole library while background
// cover lookups are idle. Never replace an open form or file-selection view.
async function pullCatalogUpdates(){
 if(!session||catalogBusy||fileEdit||document.visibilityState!=='visible'||$('dialog').open||['settings','profiles','devices','downloads','organize'].includes(view)||document.activeElement?.matches('input,select,textarea'))return;
 const active=session;catalogBusy=true;
 try{const data=await api('/catalog?since='+encodeURIComponent(catalogRevision));if(session!==active||data.unchanged||!Array.isArray(data.tracks))return;tracks=data.tracks;catalogArtists=data.artists||[];catalogReleases=data.releases||[];catalogRevision=String(data.revision??'');try{folderData=await api('/file-catalog');for(const f of folderData.folders)folderMemory.set(f.id,f)}catch{}if(session===active){render();syncPlayer()}}catch{}finally{catalogBusy=false}
}
setInterval(pullCatalogUpdates,10000);

function discRows(items){const discs=[...new Set(items.map(t=>t.disc||1))].sort((a,b)=>a-b);let ids=[];const markup=discs.map(d=>{const ts=items.filter(t=>(t.disc||1)===d);const text=heading('CD'+d)+rows(ts);ids.push(...ts.map(t=>t.id));return text}).join('');shown=ids;return markup}
function searchArtistCards(q){const artists=catalogArtists.filter(a=>[a.name,...a.aliases].some(n=>n.toLowerCase().includes(q)));return artists.length?heading('Исполнители')+'<div class="tiles">'+artists.slice(0,24).map(a=>'<button class="tile"'+groupLink('artist',a.id)+'><b>'+esc(a.name)+'</b><small>'+a.track_ids.length+' треков</small></button>').join('')+'</div>':''}
async function browseLocation(location,relative){
 try{const data=await postJSON('/sources',{action:'browse',location,relative});
 dialog('Выбор музыкальной папки','<code class="property-path">'+esc(location+(relative?'/'+relative:''))+'</code><p>Будет добавлен источник чтения; существующее монтирование сохраняется.</p><div class="actions"><button class="primary" id="location-add">Добавить эту папку</button>'+(relative?'<button class="secondary" id="location-parent">↑ Выше</button>':'')+'</div><div id="location-folders" class="tiles">'+data.folders.map(n=>'<button class="tile" data-name="'+esc(n)+'">▱ '+esc(n)+'</button>').join('')+'</div>');
 $('location-add').onclick=async()=>{await sourceAction({action:'add',path:location+(relative?'/'+relative:'')});close()};
 if($('location-parent'))$('location-parent').onclick=()=>browseLocation(location,relative.split('/').slice(0,-1).join('/'));
 $('location-folders').querySelectorAll('[data-name]').forEach(b=>b.onclick=()=>browseLocation(location,[relative,b.dataset.name].filter(Boolean).join('/')));
 }catch(e){toast(e.message)}
}
let organizerData=null;
async function organizerPost(body){return api('/catalog-review',{method:'POST',body:JSON.stringify(body),signal:AbortSignal.timeout(45000)})}
async function loadOrganizer(){
 const el=$('organizer');if(!el)return;
 try{organizerData=await api('/catalog-review',{signal:AbortSignal.timeout(45000)});if(!el.isConnected)return;const d=organizerData,s=d.stats;
 el.innerHTML='<div class="panel"><b>Предварительный отчёт по всей подключённой библиотеке</b><p>Треков: '+s.tracks+' · Исполнителей (включая исполнителя альбома): '+s.artist_cards+' · Релизов: '+s.release_cards+'</p><p>Предлагается сократить карточек исполнителей: '+s.proposed_artist_reduction+' · Кандидатов сокращения релизов: '+s.proposed_release_reduction+' · Очевидных групп: '+s.obvious_groups+' · Требуют проверки: '+s.review_groups+'</p><div class="actions"><button class="secondary" id="organizer-reload">Обновить отчёт</button><button class="primary" id="organizer-batch" '+(!s.obvious_groups?'disabled':'')+'>Применить только очевидные совпадения</button><button class="secondary" id="organizer-joint">Подтвердить совместный трек</button></div></div><details class="panel"><summary>Опциональный LiteLLM — '+(d.ai.enabled&&d.ai.allow_requests?'разрешён':'выключен')+'</summary><p>Запросы выполняются только кнопкой в группе. Возможна оплата выбранной модели. ИИ не применяет решения.</p><form id="organizer-ai" class="fields"><label>Модель существующего LiteLLM<input name="model" value="'+esc(d.ai.model)+'" maxlength="150"></label><label class="check"><input type="checkbox" name="enabled" '+(d.ai.enabled?'checked':'')+'>Включить советы</label><label class="check"><input type="checkbox" name="allow_requests" '+(d.ai.allow_requests?'checked':'')+'>Отдельно разрешаю запросы к этой модели, включая возможную оплату</label><small>URL и файл ключа задаются только на сервере: '+esc(d.ai.config_file)+'</small><button class="secondary">Сохранить настройки LiteLLM</button></form></details>'+d.groups.map(g=>'<article class="panel review-group" data-group="'+esc(g.id)+'"><h3>'+(g.kind==='artists'?'Исполнители':'Релизы')+' · '+(g.safe?'Очевидное совпадение':'Нужна проверка')+'</h3><p>Затронуто треков: '+g.affected_tracks+'</p><div class="tiles">'+g.members.map(m=>'<div class="tile"><b>'+esc(m.name)+'</b><small>Исходные варианты: '+esc(m.aliases.join(' / '))+' · '+m.tracks+' треков</small>'+m.examples.map(t=>'<small>'+esc(t.original_artist+' — '+t.title+' / '+t.album+' / '+t.year+' / CD'+(t.disc||1))+'</small>').join('')+'</div>').join('')+'</div><ul>'+g.reasons.map(r=>'<li>'+esc(r)+'</li>').join('')+'</ul><div class="catalog-filters"><label>Сохранить ID карточки<select class="review-target">'+g.members.map(m=>'<option value="'+esc(m.id)+'" '+(m.id===g.target?'selected':'')+'>'+esc(m.name)+'</option>').join('')+'</select></label><label>Предлагаемое / другое имя<input class="review-name" value="'+esc(g.suggested_name)+'" maxlength="200"></label></div><div class="actions"><button class="primary" data-review-action="merge">Объединить</button><button class="secondary" data-review-action="keep">Оставить раздельно</button><button class="secondary" data-review-action="rename">Выбрать другое имя</button><button class="secondary" data-review-action="lookup">Кандидаты MusicBrainz</button><button class="secondary" data-review-action="advice" '+(!(d.ai.enabled&&d.ai.allow_requests)?'disabled':'')+'>Совет ИИ</button></div><div class="review-evidence" role="status">'+esc(g.external_evidence?.error||(g.external_evidence?.candidates?.length?'MusicBrainz: кандидатов '+g.external_evidence.candidates.length+'; откройте список':'Фоновый поиск кандидатов / локальная проверка'))+'</div></article>').join('')+(d.joint.length?heading('Возможные совместные записи')+d.joint.map(j=>'<div class="panel"><b>'+esc(j.credit)+' — '+esc(j.title)+'</b><p>'+esc(translateUiMessage(j.reason))+'</p><button class="secondary" data-joint-track="'+esc(j.track)+'">'+esc(translateUiMessage('Проверить участников'))+'</button></div>').join(''):'')+heading('Принятые решения')+'<div id="catalog-decisions">'+d.operations.slice().reverse().map(o=>'<div class="management-row"><div><b>'+esc(translateUiMessage(({merge:'Объединение',keep:'Оставлено раздельно',credit:'Совместная запись',rename:'Переименование',confirm_release:'Подтверждение MusicBrainz'})[o.action]||o.action))+'</b><small>'+esc(o.name||o.members?.map(id=>catalogArtists.find(a=>a.id===id)?.name||catalogReleases.find(r=>r.id===id)?.name||id).join(' / ')||o.mbid||o.id)+' · '+(o.active?'Действует':'Отменено')+'</small></div>'+(o.active?'<button class="secondary" data-review-undo="'+esc(o.id)+'">'+(o.action==='merge'?'Отменить объединение':'Отменить решение')+'</button>':'')+'</div>').join('')+'</div>';
 $('organizer-reload').onclick=loadOrganizer;
 $('organizer-batch').onclick=async()=>{if(confirm('Применить '+s.obvious_groups+' очевидных групп? Неоднозначные останутся без изменений.'))await applyReview({action:'batch'})};
 $('organizer-joint').onclick=()=>jointDialog();
 $('organizer-ai').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const f=e.currentTarget;try{await organizerPost({action:'ai-config',enabled:f.enabled.checked,allow_requests:f.allow_requests.checked,model:f.model.value});await loadOrganizer()}catch(x){toast(x.message)}};
 el.querySelectorAll('[data-review-action]').forEach(b=>b.onclick=async()=>{const row=b.closest('[data-group]'),g=d.groups.find(x=>x.id===row.dataset.group),op=b.dataset.reviewAction;
 if(op==='rename'){if(confirm('Сохранить выбранное имя карточки без объединения?'))await applyReview({action:'rename',kind:g.kind,id:row.querySelector('.review-target').value,name:row.querySelector('.review-name').value});return}
 if(op==='merge'||op==='keep'){if(!confirm((op==='merge'?'Объединить':'Оставить раздельно')+': '+g.members.map(m=>m.name).join(' / ')+'?'))return;await applyReview({action:op,group:g.id,target:row.querySelector('.review-target').value,name:row.querySelector('.review-name').value});return}
 const status=row.querySelector('.review-evidence');status.textContent='Получаю сведения…';b.disabled=true;
 try{const result=await organizerPost({action:op,group:g.id});status.textContent='';if(op==='advice')status.textContent='Предложение ИИ: '+result.suggested_name+' · '+result.explanation+' (применяется только вами)';else{status.innerHTML='<p>'+esc(result.reason)+'</p>'+result.candidates.map(c=>'<p><b>'+esc(c.name)+'</b> · '+esc(c.type+' '+c.year+' '+c.disambiguation)+'<br><small>MBID: '+esc(c.id)+' · '+esc(c.artist_credit||'')+'</small>'+(g.kind==='releases'?'<button class="secondary" data-confirm-mbid="'+esc(c.id)+'">Подтвердить этот релиз для обложки</button>':'')+'</p>').join('');status.querySelectorAll('[data-confirm-mbid]').forEach(x=>x.onclick=()=>{if(confirm('Привязать выбранную карточку к MusicBrainz release '+x.dataset.confirmMbid+'?'))applyReview({action:'confirm-release',id:row.querySelector('.review-target').value,mbid:x.dataset.confirmMbid})})}}catch(x){status.textContent=x.message}finally{b.disabled=false}});
 el.querySelectorAll('[data-review-undo]').forEach(b=>b.onclick=()=>{if(confirm('Отменить решение? Исходные карточки будут восстановлены после обновления каталога.'))applyReview({action:'undo',id:b.dataset.reviewUndo})});
 el.querySelectorAll('[data-joint-track]').forEach(b=>b.onclick=()=>jointDialog(b.dataset.jointTrack));
 }catch(e){el.textContent=e.message}
}
async function applyReview(body){try{await organizerPost(body);await refresh();if(view==='organize'){for(let i=0;i<40;i++){const c=await api('/catalog');if(!c.index.running)break;await new Promise(r=>setTimeout(r,250))}await refresh();await loadOrganizer()}toast('Решение сохранено')}catch(e){toast(e.message)}}
function jointDialog(id=''){
 const selected=track(id),suggestion=organizerData?.joint.find(j=>j.track===id);
 dialog('Подтвердить участников записи','<form id="joint-form" class="fields"><label>Трек<select name="track">'+tracks.map(t=>'<option value="'+esc(t.id)+'" '+(t.id===id?'selected':'')+'>'+esc((t.artist_credit||t.artist)+' — '+t.title)+'</option>').join('')+'</select></label><label>Участники — одно полное имя на строке<textarea name="participants" rows="5" required placeholder="Ozzy Osbourne&#10;Lita Ford">'+esc(suggestion?.suggested_participants.join('\n')||'')+'</textarea></label><p>Запятые и & внутри имени не разделяются. Решение относится только к выбранному треку и может быть отменено.</p><button class="primary">Подтвердить совместную запись</button></form>');
 $('joint-form').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const f=e.currentTarget,body={action:'credit',tracks:[f.track.value],participants:f.participants.value.split('\n').map(x=>x.trim()).filter(Boolean)};close();await applyReview(body)};
}
async function releaseReview(id){
 const release=catalogReleases.find(r=>r.id===id);if(!release)return;
 dialog('Уточнить релиз: '+release.name,'<p>MusicBrainz: проверяются название, исполнитель альбома, год, диски и треки. Решение принимаете вы.</p><div id="release-evidence">Поиск…</div><form id="release-mbid" class="fields"><label>Или известный MusicBrainz release ID<input name="mbid" required placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"></label><button class="secondary">Подтвердить ID релиза</button></form>');
 $('release-mbid').onsubmit=async e=>{e.preventDefault();e.stopPropagation();const mbid=e.currentTarget.mbid.value.trim();if(confirm('Подтвердить MusicBrainz ID для этого издания?')){close();await applyReview({action:'confirm-release',id,mbid})}};
 try{const d=await organizerPost({action:'lookup-release',id});const el=$('release-evidence');if(!el)return;
 el.innerHTML=d.candidates.map(c=>'<div class="management-row"><div><b>'+esc(c.name)+'</b><small>'+esc(c.artist_credit+' / '+c.year+' / '+c.disambiguation)+'</small><small>Совпадение треков: '+(c.track_match!==undefined?Math.round(c.track_match*100)+'%':'не проверено')+' · дисков: '+(c.discs??'—')+' · треков: '+(c.track_count??'—')+'</small><code>'+esc(c.id)+'</code></div><button class="secondary" data-release-mbid="'+esc(c.id)+'">Это моё издание</button></div>').join('')||empty('Совпадений нет; используйте локальную или ручную обложку');
 el.querySelectorAll('[data-release-mbid]').forEach(b=>b.onclick=()=>{if(confirm('Подтвердить именно это издание для обложки?')){close();applyReview({action:'confirm-release',id,mbid:b.dataset.releaseMbid})}});
 }catch(e){if($('release-evidence'))$('release-evidence').textContent=e.message}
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
 for(let n; n=walk.nextNode();){const parent=n.parentElement;if(!parent||(parent.tagName==='OPTION'&&!parent.hasAttribute('value')&&!parent.closest('#artist-sort'))||parent.closest('script,style,textarea,.album,.tile b,.row strong,.row small,.record,.now strong,.now small,.queue-title,.folder-open b,[data-file-label],.cover-review b,.management-row b,#device-saved,#device-found'))continue;
  const saved=originalUi.get(n)??n.nodeValue;const trimmed=saved.trim();const entry=window.sonicTranslations[trimmed];let value=entry?(index===undefined?trimmed:entry[index]):null;
  if(value===null&&index!==undefined){
   const patterns=[[/^(\d+) треков · (\d+) альбомов · (\d+) исполнителей$/,['$1 tracks · $2 albums · $3 artists','$1 utworów · $2 albumów · $3 wykonawców','$1 треків · $2 альбомів · $3 виконавців']],[/^Альбомов: (\d+) · Треков: (\d+)$/,['Albums: $1 · Tracks: $2','Albumy: $1 · Utwory: $2','Альбомів: $1 · Треків: $2']],[/^Треков: (\d+)$/,['Tracks: $1','Utwory: $1','Треків: $1']],[/^(.+) · (Действует|Отменено)$/,null],[/^В фоне: (\d+)$/,['In background: $1','W tle: $1','У фоні: $1']],[/^Треков: (\d+) · Исполнителей \(включая исполнителя альбома\): (\d+) · Релизов: (\d+)$/,['Tracks: $1 · Artists (including album artist): $2 · Releases: $3','Utwory: $1 · Wykonawcy (w tym wykonawca albumu): $2 · Wydania: $3','Треків: $1 · Виконавців (разом з виконавцем альбому): $2 · Релізів: $3']],[/^Предлагается сократить карточек исполнителей: (\d+) · Кандидатов сокращения релизов: (\d+) · Очевидных групп: (\d+) · Требуют проверки: (\d+)$/,['Proposed artist reductions: $1 · Release reductions: $2 · Clear groups: $3 · Need review: $4','Proponowane scalenia wykonawców: $1 · Wydania: $2 · Oczywiste grupy: $3 · Do sprawdzenia: $4','Пропонується об’єднати виконавців: $1 · Релізів: $2 · Очевидних груп: $3 · Потребують перевірки: $4']],[/^URL и файл ключа задаются только на сервере: (.+)$/,['The URL and key file are configured only on the server: $1','Adres URL i plik klucza konfiguruje się tylko na serwerze: $1','URL і файл ключа налаштовуються лише на сервері: $1']],[/^Готово · (\d+) треков$/,['Ready · $1 tracks','Gotowe · $1 utworów','Готово · $1 треків']],[/^Последнее обновление: (.+)$/,['Last updated: $1','Ostatnia aktualizacja: $1','Останнє оновлення: $1']],[/^Вы вошли как (.+)$/,['Signed in as $1','Zalogowano jako $1','Ви увійшли як $1']],[/^(.+) · (Администратор|Пользователь) · (Отключён|Активен)$/,null]];
   for(const [re,translations] of patterns)if(re.test(trimmed)){if(translations)value=trimmed.replace(re,translations[index]);else if(re.source.includes('Действует')){const m=trimmed.match(re);value=m[1]+' · '+(m[2]==='Действует'?['Active','Aktywne','Діє'][index]:['Undone','Cofnięto','Скасовано'][index])}else {const m=trimmed.match(re),roles=m[2]==='Администратор'?['Administrator','Administrator','Адміністратор']:['User','Użytkownik','Користувач'],states=m[3]==='Активен'?['Active','Aktywny','Активний']:['Disabled','Wyłączony','Вимкнено'];value=m[1]+' · '+roles[index]+' · '+states[index]}break}
   if(trimmed==='◈ ДОМАШНЯЯ БИБЛИОТЕКА')value=['◈ HOME LIBRARY','◈ DOMOWA BIBLIOTEKA','◈ ДОМАШНЯ БІБЛІОТЕКА'][index];
  }
  if(value!==null){originalUi.set(n,saved);n.nodeValue=saved.replace(trimmed,value)}else if(index===undefined&&originalUi.has(n))n.nodeValue=saved;
 }
 for(const el of document.querySelectorAll('[aria-label],[placeholder],[title]'))for(const attr of ['aria-label','placeholder','title']){const key='data-i18n-'+attr;if(!el.hasAttribute(attr))continue;const source=el.getAttribute(key)||el.getAttribute(attr);const entry=window.sonicTranslations[source];if(entry){el.setAttribute(key,source);el.setAttribute(attr,index===undefined?source:entry[index])}else if(attr==='aria-label'&&source.startsWith('Воспроизвести ')){el.setAttribute(key,source);el.setAttribute(attr,index===undefined?source:window.sonicTranslations['Воспроизвести'][index]+source.slice('Воспроизвести'.length))}}
}
let translationPending=false;new MutationObserver(()=>{if(!translationPending){translationPending=true;setTimeout(()=>{translationPending=false;translateUI()},0)}}).observe(document.body,{subtree:true,childList:true});translateUI();

function translateUiMessage(value){const text=String(value??'');const index={en:0,pl:1,uk:2}[language],dict=window.sonicTranslations||{},entry=dict[text];if(index===undefined)return text;if(entry)return entry[index];const prefix=Object.keys(dict).filter(k=>k.length>=12&&text.startsWith(k)).sort((a,b)=>b.length-a.length)[0];return prefix?dict[prefix][index]+text.slice(prefix.length):text} 
const nativeConfirm=window.confirm.bind(window);window.confirm=message=>nativeConfirm(translateUiMessage(message));

function helpMarkup(){const h=window.sonicHelp?.[language]||window.sonicHelp.en;return heading(h.title)+'<p>'+esc(h.intro)+'</p>'+h.sections.map(([title,body,code,after])=>'<section class="panel help-section"><h3>'+esc(title)+'</h3><p>'+esc(body)+'</p>'+(code?'<pre><code>'+esc(code)+'</code></pre>':'')+(after?'<p>'+esc(after)+'</p>':'')+'</section>').join('')}
