"""LAN-only capability streams and Ubuntu-owned queue for one configured Arylic."""
import ipaddress,json,secrets,threading,time,urllib.request
from pathlib import Path
from urllib.parse import urlencode,urlsplit

class Arylic:
    def __init__(self,lib,config):
        self.lib=lib;self.c=json.loads(Path(config).read_text());self.host=str(ipaddress.IPv4Address(self.c['host']))
        u=urlsplit(self.c['lan_url'])
        if u.scheme!='http' or not ipaddress.ip_address(u.hostname).is_private or u.username or u.password or u.path not in ('','/') or u.query or u.fragment:raise ValueError('Нужен LAN HTTP адрес Ubuntu')
        self.base=self.c['lan_url'].rstrip('/');self.state_path=Path(self.c['state']);self.lock=threading.RLock()
        self.state=json.loads(self.state_path.read_text()) if self.state_path.exists() else {'queue':[],'index':0,'active':False}
        self.tickets={};self.current_ticket=None;self.seen_play=False;self.started=0;self.pending=bool(self.state.get('active'))
        self.status={'status':'stop','volume':0,'position':0,'duration':0,'error':None};self.requests={}
        self.http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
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
        with self.lock:return {**self.status,'queue':list(self.state['queue']),'index':self.state['index'],'active':self.state['active'],'stream_requests':len(self.requests.get(self.state['queue'][self.state['index']],[])) if self.state['queue'] else 0}
    def start(self):
        identifier=self.state['queue'][self.state['index']]
        with self.lib.lock:
            path=self.lib.files.get(identifier);track=next((t for t in self.lib.tracks if t['id']==identifier),None)
        if not path or not track:raise ValueError('Трек недоступен в каталоге')
        duration=float(track['duration']);token=secrets.token_urlsafe(32)
        self.tickets={k:v for k,v in self.tickets.items() if v['expires']>time.monotonic()}
        self.tickets[token]={'path':path,'id':identifier,'expires':time.monotonic()+max(86400,duration+7200)}
        try:
            self.command('setPlayerCmd:loopmode:4')
            self.command('setPlayerCmd:play:'+self.base+self.c.get('audio_route','/arylic/audio')+'?t='+token)
        except Exception:
            self.tickets.pop(token,None);raise
        self.current_ticket=token;self.seen_play=False;self.started=time.monotonic();self.pending=False
        self.status.update(status='load',position=0,duration=duration,error=None);self.state['active']=True;self.save()
    def action(self,data):
        with self.lock:
            op=data.get('action')
            if op=='play':
                ids=data.get('ids') or [data.get('id')]
                if not isinstance(ids,list) or not 1<=len(ids)<=1000 or any(not isinstance(i,str) for i in ids):raise ValueError('Некорректная очередь')
                with self.lib.lock:
                    if any(i not in self.lib.files for i in ids):raise ValueError('Трек отсутствует в каталоге')
                self.state.update(queue=list(ids),index=0);self.start()
            elif op=='enqueue':
                ids=data.get('ids')
                if not isinstance(ids,list) or not ids or len(ids)>1000:raise ValueError('Некорректная очередь')
                with self.lib.lock:
                    if any(not isinstance(i,str) or i not in self.lib.files for i in ids):raise ValueError('Трек отсутствует в каталоге')
                combined=list(dict.fromkeys(self.state['queue']+ids))
                if len(combined)>1000:raise ValueError('Очередь слишком длинная')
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
                if position<self.state['index']:self.state['index']-=1
                self.save()
            elif op in ('pause','resume'):
                if not self.state['active']:raise ValueError('Нет активного воспроизведения Arylic')
                self.command('setPlayerCmd:'+op);self.status['status']='pause' if op=='pause' else 'play'
            elif op=='stop':
                self.command('setPlayerCmd:stop');self.state['active']=False;self.pending=False;self.save();self.status['status']='stop'
            elif op in ('next','prev'):
                n=self.state['index']+(1 if op=='next' else -1)
                if not 0<=n<len(self.state['queue']):raise ValueError('Конец очереди')
                self.state['index']=n;self.start()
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
    def loop(self):
        while not getattr(self,'closed',False):
            try:
                with self.lock:
                    if self.pending:
                        if self.lib.files:self.start()
                    raw=self.command('getPlayerStatus')
                    position=max(0,int(raw.get('curpos',0)))/1000;duration=max(0,int(raw.get('totlen',0)))/1000
                    self.status.update(status=raw.get('status','unknown'),volume=int(raw.get('vol',0)),position=position,error=None)
                    if duration>0:self.status['duration']=duration
                    if self.current_ticket in self.tickets and self.state['active']:
                        self.tickets[self.current_ticket]['expires']=time.monotonic()+max(86400,self.status['duration']+7200)
                    if self.state['active']:
                        if raw.get('status')=='play':self.seen_play=True
                        if self.seen_play and raw.get('status')=='stop' and position>=max(0,self.status['duration']-2):
                            if self.state['index']+1<len(self.state['queue']):self.state['index']+=1;self.start()
                            else:self.state['active']=False;self.save()
                        elif self.seen_play and raw.get('status')=='stop':
                            self.state['active']=False;self.save();self.status['error']='Воспроизведение остановлено до конца; очередь сохранена'
                        elif not self.seen_play and time.monotonic()-self.started>30 and not self.pending:
                            self.state['active']=False;self.save();self.status['error']='Arylic не начал воспроизведение; очередь сохранена'
            except Exception as e:
                with self.lock:self.status['error']=str(e) if isinstance(e,ValueError) else 'Arylic недоступен; проверьте питание и LAN'
            time.sleep(1)
