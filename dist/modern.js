"use strict";
// One permanent transport. The meters never route, pause or duplicate audio.
window.deck=(()=>{
  const get=id=>document.getElementById(id),bar=document.querySelector('footer'),media=get('audio');
  let frame=0,last=0,meterKey='',generation=0;
  const blocks=new Map(),pending=new Set(),retries=new Set();
  function button(id,text){const b=document.createElement('button');b.type='button';b.id=id;b.className='hi';b.textContent=text;return b}
  const play=button('start','▶');get('toggle').before(play);play.onclick=()=>{if(output!=='phone')return toggleRemote(true);if(media.paused)get('toggle').click()};
  const fold=button('fold','⌄'),pause=button('pause','Ⅱ'),halt=button('halt','■');
  const quality=document.createElement('small');quality.id='quality';quality.className='hi';quality.dataset.metadata='';
  get('now-artist').after(quality);get('now-like').after(fold);get('toggle').after(pause,halt);
  const panel=(name,w)=>{const canvas=document.createElement('canvas');canvas.width=w;canvas.height=100;canvas.id=name;canvas.className='hi readout';canvas.setAttribute('aria-hidden','true');return canvas};
  const stereo=panel('stereo',480),spectrum=panel('spectrum',460);
  bar.querySelector('.now').after(stereo);bar.querySelector('.transport').after(spectrum);
  const lcd=document.createElement('div');lcd.className='hi readout lcd';lcd.innerHTML='<b></b><span>/</span><b></b>';bar.append(lcd);
  const update=()=>{
    const stamp=id=>get(id).textContent.padStart(5,'0');
    const a=stamp('elapsed'),b=stamp('duration');
    if(lcd.firstChild.textContent!==a)lcd.firstChild.textContent=a;
    if(lcd.lastChild.textContent!==b)lcd.lastChild.textContent=b;
    bar.style.setProperty('--pos',get('seek').value+'%');
    bar.style.setProperty('--vol',((output==='phone'&&media.muted)?0:100*get('volume').value)+'%');
  };
  new MutationObserver(()=>{if(active())update()}).observe(bar.querySelector('.timeline'),{childList:true,subtree:true});
  bar.addEventListener('input',()=>{if(active())update()});media.addEventListener('volumechange',()=>{if(active())update()});
  fold.onclick=()=>{const folded=bar.classList.toggle('folded');fold.textContent=folded?'⌃':'⌄';fold.setAttribute('aria-expanded',!folded);run()};
  pause.onclick=()=>{if(output==='phone')pausePhone();else if(remoteState?.active)remoteAction('pause')};
  halt.onclick=()=>{if(output!=='phone'){if(remoteState?.active)remoteAction('stop');return}pausePhone();if(media.readyState)media.currentTime=0};
  const active=()=>['modern','nordic','industrial'].includes(document.documentElement.dataset.design);
  // The phone always uses the native audio path. Only the meter follows the page lifecycle.
  const playing=()=>active()&&session&&current&&!String(current).startsWith('local-')&&(output==='phone'?!media.paused:remoteState?.active&&remoteState.status==='play');
  function readBlock(start){
    if(blocks.has(start)||pending.has(start)||!playing()||document.hidden)return;
    const epoch=generation;
    pending.add(start);
    api('/meter?id='+encodeURIComponent(current)+'&start='+start).then(data=>{
      if(epoch!==generation||!data?.frames?.length)return;
      retries.delete(start);
      if(blocks.size>=3)blocks.delete(blocks.keys().next().value);
      blocks.set(start,data);
    }).catch(()=>{}).finally(()=>{
      if(epoch===generation){
        if(blocks.has(start))pending.delete(start);
        else {
          const wait=retries.has(start)?3000:450;
          if(retries.size>4)retries.clear();
          retries.add(start);
          setTimeout(()=>{if(epoch===generation)pending.delete(start)},wait);
        }
      }
    });
  }
  function sample(now){
    const position=output==='phone'?media.currentTime:remotePosition(now);
    if(!Number.isFinite(position)||position<0)return null;
    const start=Math.floor(position/8)*8;
    readBlock(start);
    if(position-start>6 && position+2<(output==='phone'?media.duration:remoteState.duration))readBlock(start+8);
    const data=blocks.get(start);
    return data?.frames[Math.floor((position-start)*data.fps)];
  }
  function draw(values){
    const design=document.documentElement.dataset.design, light=design==='nordic', studio=design==='industrial';
    const color=x=>light?(x>.8?'#d54638':'#333633'):studio?(x>.66?'#ff5919':'#39d8de'):x>.87?'#ff536b':x>.5?'#56f399':'#39dbff';
    const g=spectrum.getContext('2d');g.clearRect(0,0,460,100);
    let peak=0;
    for(let i=0;i<32;i++){
      const value=values?.[i+2]||0;
      peak=Math.max(peak,value);
      if(light){
        const h=Math.round(value*90/255);
        g.fillStyle=h?'#343531':'#b9b8b2';g.fillRect(7+i*14,94-h,6,h+3);
      }else for(let j=0;j<10;j++){g.fillStyle=value>j*25?color(j/10):studio?'#363b40':'#192935';g.fillRect(7+i*14,87-j*9,11,6)}
    }
    spectrum.dataset.signal=peak?'yes':'no';
    const m=stereo.getContext('2d');m.clearRect(0,0,480,100);m.font='17px monospace';
    [0,1].forEach(k=>{
      const db=values?.[k]??-80;const y=9+k*59;
      m.fillStyle=light?'#333330':studio?'#cbcdd0':'#92bfd4';m.fillText(k?'R':'L',9,y+19);
      for(let i=0;i<38;i++){m.fillStyle=i/38<(db+54)/54?(studio?'#ff5919':color(i/38)):light?'#cecdc7':studio?'#383c41':'#1e2d38';m.fillRect(30+10*i,y,7,23)}
      m.fillStyle=light?'#3a3937':studio?'#f2eee8':'#80e5d6';m.fillText(db<=-80?'–∞':Math.round(db)+'dB',418,y+18);
    });
    m.fillStyle=light?'#55554f':studio?'#aab0b5':'#8095a1';m.font='14px monospace';m.fillText('−54   −45    −36    −27    −18    −9     0   dB',29,55);
  }
  function tick(now){
    frame=0;
    if(!playing()||document.hidden||!spectrum.offsetWidth)return;
    if(now-last>50){draw(sample(now));last=now}
    frame=requestAnimationFrame(tick);
  }
  function idle(){
    if(!meterKey&&!frame)return;
    cancelAnimationFrame(frame);frame=0;generation++;blocks.clear();pending.clear();retries.clear();meterKey='';draw(null);
  }
  function run(){
    const key=output+':'+current;
    if(!playing()||document.hidden||!spectrum.offsetWidth){idle();return}
    if(key!==meterKey){idle();meterKey=key}
    if(!frame)frame=requestAnimationFrame(tick);
  }
  document.addEventListener('visibilitychange',run);window.addEventListener('resize',run);
  function sync(t,paused){
    if(!active())return;
    const codec=t?.codec?.toUpperCase().replace(/^PCM_.*/,'PCM');
    quality.textContent=[codec,t?.bits?`${t.bits}-bit`:'',t?.bitrate&&!t?.bits?`${Math.round(t.bitrate/1000)} kbps`:'',t?.rate?`${t.rate/1000} kHz`:''].filter(Boolean).join(' · ');
    play.setAttribute('aria-label',translateUiMessage('Воспроизвести'));pause.setAttribute('aria-label',translateUiMessage('Пауза'));halt.setAttribute('aria-label',ui('halt'));fold.setAttribute('aria-label',ui('fold'));
    bar.classList.toggle('playing',!paused);update();run();
  }
  return {mount(){if(!get('spectrum'))throw Error();bar.classList.remove('folded');fold.textContent='⌄';fold.setAttribute('aria-expanded','true');queueMicrotask(()=>{if(['nordic','industrial'].includes(document.documentElement.dataset.design))draw(null);syncPlayer()})},sync,idle,update};
})();