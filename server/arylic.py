"""LAN-only capability streams and Ubuntu-owned queue for one configured Arylic."""
import ipaddress,json,random,secrets,threading,time,urllib.request
from pathlib import Path
from urllib.parse import urlencode,urlsplit

class Arylic:
    def __init__(self,lib,config):
        self.lib=lib;self.c=json.loads(Path(config).read_text());self.host=str(ipaddress.IPv4Address(self.c['host']))
        u=urlsplit(self.c['lan_url'])
        if u.scheme!='http' or not ipaddress.ip_address(u.hostname).is_private or u.username or u.password or u.path not in ('','/') or u.query or u.fragment:raise ValueError('Нужен LAN HTTP адрес Ubuntu')
        self.base=self.c['lan_url'].rstrip('/');self.state_path=Path(self.c['state']);self.lock=threading.RLock()
        self.state:dict=json.loads(self.state_path.read_text()) if self.state_path.exists() else {'queue':[],'index':0,'active':False}
        self.state.setdefault('shuffle',False)
        self.state.setdefault('repeat',False)
        self.tickets={};self.current_ticket=None;self.seen_play=False;self.started=0;self.pending=False
        self.state['active']=False  # Never take over a speaker on reconnect.
        self.status:dict={'status':'stop','volume':0,'position':0,'duration':0,'error':None};self.requests={}
        from devices import NoRedirect
        self.http=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        threading.Thread(target=self.loop,daemon=True).start()
    def command(self,command):
        with self.http.open('http://'+self.host+'/httpapi.asp?'+urlencode({'command':command}),timeout=4) as r:
            body=r.read(65536).decode()
        if command=='getPlayerStatus':return json.loads(body)
        if body.strip()!='OK':raise ValueError('Arylic отклонил команду')
    def save(self):
        from sonic import write_private
        write_private(self.state_path,self.state)
    def snapshot(self):
        with self.lock:return {**self.status,'shuffle':self.state['shuffle'],'repeat':self.state['repeat'],'queue':list(self.state['queue']),'index':self.state['index'],'active':self.state['active'],'stream_requests':len(self.requests.get(self.state['queue'][self.state['index']],[])) if self.state['queue'] else 0}
    def release(self):
        self.tickets.clear();self.current_ticket=None
    def finish(self):
        self.state['active']=False;self.pending=False;self.status['status']='stop'
        self.release();self.save()
    def suspend(self):
        self.status['status']='pause'
    def start(self,offset=0):
        identifier=self.state['queue'][self.state['index']]
        with self.lib.lock:
            path=self.lib.files.get(identifier);track=next((t for t in self.lib.tracks if t['id']==identifier),None)
        if not path or not track:raise ValueError('Трек недоступен в каталоге')
        duration=float(track['duration']);token=secrets.token_urlsafe(32)
        self.seek_pending=offset if not duration or offset<duration else 0
        self.tickets.clear()
        self.tickets[token]={'path':path,'id':identifier,'expires':time.monotonic()+max(600,duration+300)}
        try:
            self.command('setPlayerCmd:loopmode:4')
            self.command('setPlayerCmd:play:'+self.base+self.c.get('audio_route','/arylic/audio')+'?t='+token)
        except Exception:
            self.finish();raise
        self.current_ticket=token;self.seen_play=False;self.started=time.monotonic();self.pending=False
        self.status.update(status='load',position=offset,duration=duration,error=None);self.state['active']=True;self.save()
    def reorder(self,keep_current=True):
        s=self.state
        if not s['queue']:return
        current=s['queue'][s['index']]
        if not s['shuffle']:
            s['queue']=s.pop('original',s['queue'])
            s['index']=s['queue'].index(current)
            return
        rest=s.setdefault('original',s['queue'][:])[:]
        rest.remove(current)
        random.shuffle(rest)
        # A new cycle may contain the last track, but never start with it twice.
        rest.insert(0 if keep_current or not rest else random.randint(1,len(rest)),current)
        s.update(queue=rest,index=0)

    def advance(self,step,automatic=False):
        s=self.state
        if not s['queue']:raise ValueError('Очередь пуста')
        n=s['index']+step
        if n>=len(s['queue']) and automatic and (s.get('book') or not s['repeat']):
            self.finish();return
        if s.get('book') and not 0<=n<len(s['queue']):return
        if n>=len(s['queue']) and s['shuffle']:
            self.reorder(keep_current=False)
        else:s['index']=n%len(s['queue'])
        self.start()

    def action(self,data):
        with self.lock:
            if getattr(self,'retired',False):raise ValueError('Устройство недоступно')
            op=data.get('action')
            if self.state.get('book') and op in ('mode','enqueue','dequeue'):raise ValueError('Folder queue')
            if op=='mode':
                name,value=data.get('name'),data.get('value')
                if name not in ('shuffle','repeat') or type(value) is not bool:raise ValueError('Некорректный режим')
                if self.state[name]!=value:
                    self.state[name]=value
                    if name=='shuffle':self.reorder()
                    self.save()
            elif op=='play':
                ids=data.get('ids') or [data.get('id')]
                if not isinstance(ids,list) or not 1<=len(ids)<=5000 or any(not isinstance(i,str) for i in ids):raise ValueError('Некорректная очередь')
                with self.lib.lock:
                    if any(i not in self.lib.files for i in ids):raise ValueError('Трек отсутствует в каталоге')
                    book=any(i.startswith('b-') for i in ids)
                    if book:
                        selected=set(ids);items=[t for t in self.lib.tracks if t['id'] in selected]
                        if any(not t.get('book') for t in items) or len({t['folder'] for t in items})!=1:raise ValueError('Folder queue')
                        ids=[t['id'] for t in items]
                offset=data.get('position',0)
                if type(offset) not in (int,float) or not 0<=offset<=1e8:raise ValueError('Invalid position')
                ids=list(dict.fromkeys(ids))
                selected=data.get('id',ids[0])
                if selected not in ids:raise ValueError('Трек отсутствует в очереди')
                self.state.pop('original',None)
                self.state.update(queue=ids,index=ids.index(selected),book=book)
                if not book and self.state['shuffle']:self.reorder()
                self.start(offset)
            elif op=='enqueue':
                ids=data.get('ids')
                if not isinstance(ids,list) or not ids or len(ids)>5000:raise ValueError('Некорректная очередь')
                with self.lib.lock:
                    if any(not isinstance(i,str) or i.startswith('b-') or i not in self.lib.files for i in ids):raise ValueError('Трек отсутствует в каталоге')
                combined=list(dict.fromkeys(self.state['queue']+ids))
                if len(combined)>5000:raise ValueError('Очередь слишком длинная')
                if 'original' in self.state:self.state['original']=list(dict.fromkeys(self.state['original']+ids))
                self.state['queue']=combined;self.save()
            elif op=='select':
                if data.get('id') not in self.state['queue']:raise ValueError('Трек отсутствует в очереди')
                self.state['index']=self.state['queue'].index(data['id']);self.start()
            elif op=='dequeue':
                identifier=data.get('id')
                if identifier not in self.state['queue']:raise ValueError('Трек отсутствует в очереди')
                position=self.state['queue'].index(identifier)
                if position==self.state['index']:raise ValueError('Нельзя убрать текущий трек: сначала переключите его')
                self.state['queue'].pop(position)
                if 'original' in self.state:self.state['original'].remove(identifier)
                if position<self.state['index']:self.state['index']-=1
                self.save()
            elif op in ('pause','resume'):
                if not self.state['active']:raise ValueError('Нет активного воспроизведения Arylic')
                if op=='pause':
                    if self.status['status']!='pause':
                        try:self.command('setPlayerCmd:pause')
                        finally:self.suspend()
                elif self.status['status']=='pause':
                    ticket=self.tickets.get(self.current_ticket)
                    if not ticket or ticket['expires']<=time.monotonic():self.start(self.status['position'])
                    else:
                        self.command('setPlayerCmd:resume');self.status['status']='play'
            elif op=='stop':
                try:
                    if self.state['active'] and self.current_ticket:self.command('setPlayerCmd:stop')
                finally:self.finish()
            elif op in ('next','prev'):
                self.advance(1 if op=='next' else -1)
            elif op=='volume':
                v=data.get('value')
                if type(v)!=int or not 0<=v<=100:raise ValueError('Громкость: 0–100')
                self.command('setPlayerCmd:vol:'+str(v));self.status['volume']=v
            else:raise ValueError('Неизвестная команда')
            return self.snapshot()
    def audio(self,token,ip):
        with self.lock:
            if ip!=self.host:return None
            t=self.tickets.get(token)
            if not t or t['expires']<=time.monotonic():return None
            path=t['path']
            if not self.lib.allowed_audio(path):return None
            return path
    def poll(self):
        if not self.state['active'] or self.status['status']=='pause':return
        raw=self.command('getPlayerStatus')
        position=max(0,int(raw.get('curpos',0)))/1000;duration=max(0,int(raw.get('totlen',0)))/1000
        previous=self.status['position'] if self.status['status']=='play' else 0
        self.status.update(status=raw.get('status','unknown'),volume=int(raw.get('vol',0)),position=position,error=None)
        if duration>0:self.status['duration']=duration
        if self.current_ticket in self.tickets and self.state['active']:
            self.tickets[self.current_ticket]['expires']=time.monotonic()+max(600,self.status['duration']+300)
        if self.state['active']:
            if raw.get('status')=='pause':self.suspend();return
            if raw.get('status')=='play':
                self.seen_play=True
                if self.seek_pending:
                    seek=self.seek_pending;self.seek_pending=0
                    self.command('setPlayerCmd:seek:'+str(int(seek)))
                    self.status['position']=seek
            length=self.status['duration']
            ended=raw.get('finished')
            if ended is None:ended=length>0 and max(position,previous)>=max(length*.75,length-2)
            if self.seen_play and raw.get('status')=='stop' and ended:
                self.advance(1,automatic=True)
            elif raw.get('status')=='stop' and (self.seen_play or ended is False):
                self.finish();self.status['error']='Воспроизведение остановлено до конца; очередь сохранена'
            elif not self.seen_play and time.monotonic()-self.started>30 and not self.pending:
                self.finish();self.status['error']='Arylic не начал воспроизведение; очередь сохранена'
    def loop(self):
        while not getattr(self,'closed',False):
            try:
                with self.lock:
                    try:self.poll()
                    except Exception:
                        self.finish();raise
            except Exception:
                with self.lock:self.status['error']='Arylic недоступен; проверьте питание и LAN'
            time.sleep(1)
