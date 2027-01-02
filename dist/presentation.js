"use strict";
// Stable identifiers only. No UI strings enter personal data or the index.
const ui = key => window.sonicBeta[key][['en','pl','ru','uk'].indexOf(language)];
const simpleItems = ['home','albums','artists','folders','queue','playlists','favorites','devices','profiles'];
const designs = {
  classic:{preview:'classic.png',mount(){document.documentElement.dataset.design='classic';window.deck?.idle()}},
  modern:{preview:'modern.png',mount(){window.deck.mount();document.documentElement.dataset.design='modern'}},
  nordic:{title:'Nordic Light',preview:'nordic.png',mount(){window.deck.mount();document.documentElement.dataset.design='nordic'}},
  industrial:{title:'Industrial Studio',preview:'industrial.png',mount(){window.deck.mount();document.documentElement.dataset.design='industrial'}}
};
let mountedDesign='',draft=null,applying=false;
function applyDesign(requested){
  const name=Object.hasOwn(designs,requested)&&designs[requested]?.mount?requested:'classic';
  if(mountedDesign===name)return;
  try{designs[name].mount();mountedDesign=name}
  catch{designs.classic.mount();mountedDesign='classic'}
}
function displayTrack(t){
  return {...t,title:t.title||ui('title'),artist:t.artist||ui('artist'),album:t.album||ui('album'),
    album_artist:t.is_compilation?translateUiMessage('Разные исполнители'):(t.album_artist||t.artist||ui('artist'))};
}
function syncMetadata(t){
  if('mediaSession' in navigator && 'MediaMetadata' in window){
    const meta=navigator.mediaSession.metadata;
    if(!t){if(meta)navigator.mediaSession.metadata=null;return}
    if(meta&&meta.title===t.title&&meta.artist===t.artist&&meta.album===t.album)return;
    navigator.mediaSession.metadata=new MediaMetadata({title:t.title,artist:t.artist,album:t.album});
  }
}
function eligible(id){return !['organize','downloads'].includes(id)||me?.role==='admin'||(id==='downloads'&&me?.permissions?.some(k=>['upload','torrent','manage'].includes(k)))}
function available(){return navGroups.flatMap(([,entries])=>entries.map(([id])=>id)).filter(eligible)}
function visibleMenu(p){
  return available().filter(id=>id==='profiles'||(p.menu_mode==='simple'?simpleItems.includes(id):
    p.menu_mode==='custom'?p.visible_menu_items?.includes(id):true));
}
function navigation(){
  const visible=visibleMenu(state);
  document.querySelector('aside .source').hidden=!visible.includes('settings');
  return navGroups.map(([label,entries])=>{
    const buttons=entries.filter(([id])=>visible.includes(id)).map(([id,icon])=>
      `<button data-view="${id}" class="nav-btn ${view===id?'active':''}"><span>${icon}</span><span>${labels[id]}</span></button>`);
    return buttons.length?`<div class="nav-label">${label}</div>`+buttons.join(''):'';
  }).join('');
}
function reconcileView(oldVisible){
  const now=visibleMenu(state);
  if(oldVisible.includes(view)&&!now.includes(view)){view=now[0];detail='';fileSelection.clear();fileEdit=false}
}
function personalization(){
  const p=draft||{menu_mode:state.menu_mode||'full',visible_menu_items:state.visible_menu_items||available(),preferred_design:mountedDesign};
  const items=visibleMenu(p);
  const cards=Object.entries(designs).map(([name,spec])=>`<label class="design-card">
      <input type="radio" name="design" value="${name}" ${p.preferred_design===name?'checked':''} ${spec?'':'disabled'}>
      ${spec?`<img alt="" src="${spec.preview}">`:'<span class="design-pending" aria-hidden="true">—</span>'}
      <b>${spec?.title || (name==='classic'?'Classic':'Modern')}</b> ${mountedDesign===name?`<small>✓ ${ui('active')}</small>`:''}
      <p>${ui(name)}</p></label>`).join('');
  const groups=navGroups.map(([label,entries])=>`<fieldset><legend>${label}</legend>`+
    entries.filter(([id])=>eligible(id)).map(([id])=>`<label><input type="checkbox" name="item" value="${id}" ${items.includes(id)?'checked':''} ${id==='profiles'?'disabled':''}><span>${labels[id]}</span>${id==='profiles'?`<small>${ui('locked')}</small>`:''}</label>`).join('')+'</fieldset>').join('');
  return `<section id="personalization" class="panel"><h2>${ui('personalization')}</h2>
    <h3 id="appearance">${ui('appearance')}</h3><div class="designs">${cards}</div>
    <h3 id="menu-editor">${ui('menu')}</h3><div class="modes">${['full','simple','custom'].map(m=>`<label><input name="mode" type="radio" value="${m}" ${p.menu_mode===m?'checked':''}>${ui(m)}</label>`).join('')}</div>
    <div class="menu-groups">${groups}</div><div class="actions">
    <button class="primary" id="pref-save">${ui('save')}</button><button class="secondary" id="pref-cancel">${ui('cancel')}</button>
    <button class="secondary" id="pref-defaults">${ui('reset')}</button></div></section>`;
}
function refreshEditor(){
  const el=$('personalization');if(el)el.outerHTML=personalization();
}
document.addEventListener('change',e=>{
  const el=e.target;if(!el.closest('#personalization'))return;
  const editor=$('personalization');
  draft={preferred_design:editor.querySelector('[name=design]:checked').value,
    menu_mode:el.name==='item'?'custom':editor.querySelector('[name=mode]:checked').value,
    visible_menu_items:[...editor.querySelectorAll('[name=item]:checked')].map(i=>i.value)};
  if(el.name==='mode'&&el.value==='custom')draft.visible_menu_items=state.visible_menu_items||available();
  refreshEditor();
  $('personalization').querySelector(`[name="${el.name}"][value="${el.value}"]`)?.focus({preventScroll:true});
});
document.addEventListener('click',async e=>{
  const b=e.target.closest('#personalization button');if(!b||applying)return;
  if(b.id==='pref-defaults'){draft={menu_mode:'full',visible_menu_items:available(),preferred_design:'classic'};refreshEditor();return}
  if(b.id==='pref-cancel'){draft=null;refreshEditor();return}
  if(!draft||!personalReady)return;
  const active=session,previous=visibleMenu(state),submitted=draft;
  applying=true;$('personalization').inert=true;
  try{
    const response=await postJSON('/personal',{preferences:submitted});
    if(active!==session)return;
    for(const k of Object.keys(submitted))state[k]=personalBase[k]=response.preferences[k];
    save(key+'user:'+scope,state);draft=null;applyDesign(state.preferred_design);reconcileView(previous);
    render();syncPlayer();toast(ui('saved'));
  }catch{if(session===active)toast(ui('failed'))}
  finally{applying=false;if($('personalization'))$('personalization').inert=false}
});
