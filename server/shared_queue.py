"""Shared Transmission. No session changes. Never take ownership of an existing torrent."""
import base64,http.client,json,os,re,secrets,shutil,threading,time
from pathlib import Path
from urllib.parse import urlsplit
from books import BOOK_TYPES
from sonic import EXTENSIONS,write_private
from safe_import import directory,copy_audio

class Loopback:
    def __init__(self,config):
        c=json.loads(config.read_text());url=urlsplit(c['rpc'])
        if url.scheme!='http' or url.hostname not in ('127.0.0.1','localhost') or not url.port or url.username or url.query or url.fragment:raise ValueError()
        self.port=url.port;self.path=url.path;self.headers={'Content-Type':'application/json'}
        if c.get('credentials'):
            raw=Path(c['credentials']).read_bytes().strip()
            self.headers['Authorization']='Basic '+base64.b64encode(raw).decode()
    def __call__(self,op,args):
        if op not in ('torrent-get','torrent-add','torrent-set','torrent-start','torrent-stop','torrent-remove'):raise ValueError()
        if op not in ('torrent-get','torrent-add') and not (len(args['ids'])==1 and re.fullmatch('[a-f0-9]{40}',args['ids'][0])):raise ValueError()
        if op=='torrent-remove' and args.get('delete-local-data') is not False:raise ValueError()
        for attempt in range(2):
            c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=8)
            try:
                c.request('POST',self.path,json.dumps(dict(method=op,arguments=args)),dict(self.headers))
                resp=c.getresponse()
                if resp.status==409 and not attempt:
                    self.headers['X-Transmission-Session-Id']=resp.getheader('X-Transmission-Session-Id');continue
                if resp.status!=200:raise ValueError()
                data=json.loads(resp.read(16000000))
                if data.get('result')!='success':raise ValueError()
                return data.get('arguments',{})
            finally:c.close()

class Queue:
    def __init__(self,state,music,books,rpc,expected):
        self.roots={'music':music,'books':books};self.rpc=rpc;self.expected=expected
        self.file=state/'queue.json';self.stage=state/'staging';self.stage.mkdir(mode=0o700,exist_ok=True)
        self.lock=threading.RLock();self.jobs=json.loads(self.file.read_text()) if self.file.exists() else {}
        self.revision={k:max((j.get('done',0) for j in self.jobs.values() if j['target']==k),default=0) for k in self.roots}
    def save(self):
        # Never persist an in-flight lock. An interrupted copy is idempotent on restart.
        write_private(self.file,{h:{k:v for k,v in j.items() if k!='busy'} for h,j in self.jobs.items()})
    def rows(self,h=None):
        args=dict(fields=['hashString','downloadDir','name','status','percentDone','rateDownload','rateUpload','error','errorString','peersSendingToUs','peersConnected'])
        if h:
            if not re.fullmatch('[a-f0-9]{40}',h):raise ValueError()
            args['ids']=[h];args['fields'].append('files')
        return self.rpc('torrent-get',args)['torrents']
    def ready(self):
        try:self.rows();return True
        except Exception:return False
    def safe(self,h):
        with self.lock:
            if h in self.jobs and not self.jobs[h].get('done'):return False
            return all(t['percentDone']==1 and t['status'] in (0,5,6) for t in self.rows(h))
    def owned(self,t):
        j=self.jobs.get(t['hashString'])
        return j if j and Path(t['downloadDir'])==self.stage/j['dir'] else None
    def one(self,h):
        if not h or h not in self.jobs:raise ValueError()
        t,=self.rows(h)
        if t['hashString']!=h or not self.owned(t):raise ValueError()
        return t
    @staticmethod
    def reason(t,j):
        # Never pass tracker URLs, paths or opaque daemon messages to clients.
        if j.get('failed'):return 'importFailed'
        code=t.get('error',0);msg=t.get('errorString','').lower()
        if code in (1,2):return 'tracker'
        if code:
            if 'permission' in msg or 'read-only' in msg or 'access denied' in msg:return 'permissions'
            if 'no space' in msg or 'quota' in msg:return 'diskFull'
            if 'too long' in msg:return 'longPath'
            if 'no such file' in msg or 'not found' in msg or 'local data' in msg:return 'missingData'
            return 'storage'
        if j and not j.get('names'):return j.get('selection_error','selection')
        if t['status']==4 and t.get('peersSendingToUs')==0 and not t.get('rateDownload'):return 'waitingPeers'
        return ''
    def snapshot(self):
        with self.lock:
            result={}
            for t in self.rows():
                j=self.owned(t) or {};paused=t['status']==0
                status='done' if j.get('done') else 'paused' if paused else 'running'
                if not j.get('done'):
                    if t['status'] in (1,2):status='checking'
                    if t['status']==3:status='queued'
                    if t['status'] in (5,6):status='seeding'
                    if j.get('busy'):status='importing'
                    if t.get('error')==3 or j.get('failed'):status='error'
                result[t['hashString']]=dict(reason=self.reason(t,j),peers=t.get('peersConnected',0),name=t['name'],target=j.get('target'),shared=not j,paused=paused,status=status,
                   percent=t['percentDone']*100,down=t.get('rateDownload',0),up=t.get('rateUpload',0))
            return dict(jobs=result,limits={},shared=True,rpc=True,detach=True)
    def select(self,h,t):
        j=self.jobs[h];wanted=[];skip=[];size=0
        for i,f in enumerate(t['files']):
            name=f['name']
            if any(not x or x in ('.','..') or ':' in x or '\\' in x for x in name.split('/')):raise ValueError()
            if any(x.startswith('.') for x in name.split('/')):skip.append(i);continue
            if Path(name).suffix.lower() in (BOOK_TYPES if j['target']=='books' else EXTENSIONS):
                wanted.append(i);size+=f['length']
            else:skip.append(i)
        reserved=sum(x.get('size',0) for key,x in self.jobs.items() if key!=h and not x.get('done'))
        if not wanted or size+reserved+10*1024**3>shutil.disk_usage(self.stage).free:
            j['selection_error']='diskFull' if wanted else 'noAudio';self.save();raise ValueError()
        j.pop('selection_error',None)
        j['size']=size
        args={'ids':[h],'files-wanted':wanted}
        if skip:args['files-unwanted']=skip
        self.rpc('torrent-set',args);j['names']=[t['files'][i]['name'] for i in wanted];self.save()
    def action(self,d):
        with self.lock:
            op=d.get('action')
            if op=='detach':
                h=d.get('id')
                if d.get('confirm') is not True or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{40}',h):raise ValueError()
                t,=self.rows(h)
                if t['hashString']!=h or self.jobs.get(h,{}).get('busy'):raise ValueError()
                self.rpc('torrent-remove',{'ids':[h],'delete-local-data':False})
                if self.rows(h):raise ValueError()
                if h in self.jobs:del self.jobs[h];self.save()
                return {'ok':True}
            if op=='add':
                target=d.get('target');data=d.get('torrent')
                if target not in self.roots or not data or len(base64.b64decode(data,validate=True))>2000000:raise ValueError()
                key=secrets.token_hex(16);folder=self.stage/key;folder.mkdir(mode=0o700)
                r=self.rpc('torrent-add',{'paused':True,'download-dir':str(folder),'metainfo':data})
                if 'torrent-added' not in r:
                    folder.rmdir()
                    if 'torrent-duplicate' in r:return {'ok':False,'reason':'duplicateJob'}
                    raise ValueError()
                h=r['torrent-added']['hashString']
                if not re.fullmatch('[a-f0-9]{40}',h):raise ValueError()
                self.jobs[h]=dict(dir=key,target=target);self.save();op='resume'
            elif op in ('pause','resume','remove'):h=d['id']
            else:raise ValueError()
            t=self.one(h);j=self.jobs[h]
            if j.get('busy'):raise ValueError()
            if op=='resume':
                if not j.get('names'):
                    try:self.select(h,t)
                    except ValueError:return {'ok':False,'reason':j.get('selection_error','selection')}
                # Pre-create the audio tree on the owner's filesystem, including on retry.
                for name in j['names']:
                    rel=Path(name)
                    if rel.is_absolute() or '..' in rel.parts:raise ValueError()
                    os.close(directory(self.stage/j['dir']/rel.parent,create=True))
                self.rpc('torrent-start',{'ids':[h]});j.pop('failed',None);j['paused']=False
            elif op=='pause':self.rpc('torrent-stop',{'ids':[h]});j['paused']=True
            else:
                self.rpc('torrent-remove',{'ids':[h],'delete-local-data':False});del self.jobs[h]
            self.save();return {'ok':True}
    def tick(self):
        with self.lock:pending=[h for h,j in self.jobs.items() if j.get('names') and not any(j.get(k) for k in ('done','paused','busy','failed'))]
        if not pending:return
        available={t['hashString'] for t in self.rows() if t['percentDone']==1 and t['status'] in (0,5,6) and t.get('error')!=3}
        for h in pending:
            if h not in available:continue
            with self.lock:
                if h not in self.jobs:continue
                t=self.one(h);j=self.jobs[h]
                if j.get('paused') or t['percentDone']!=1:continue
                complete={f['name'] for f in t['files'] if f['bytesCompleted']==f['length']}
                if not set(j['names']).issubset(complete):continue
                j['busy']=True
            try:
                target=j['target'];root=self.roots[target]
                if self.expected:
                    from intake import check_alias
                    if check_alias(root,root)!=self.expected:raise ValueError()
                fd=directory(root/'Torrents',True);os.close(fd)
                for name in j['names']:copy_audio(self.stage/j['dir'],root/'Torrents'/h,Path(name),self.expected)
                with self.lock:j['done']=self.revision[target]=time.time_ns()
            except Exception:
                with self.lock:j['failed']=True
            finally:
                with self.lock:j.pop('busy',None);self.save()
    def loop(self):
        while True:
            try:self.tick()
            except Exception:pass
            time.sleep(20)
