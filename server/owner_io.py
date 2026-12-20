"""Local owner service. No ambient RPC, absolute paths or permanent delete in the protocol."""
import json,os,re,secrets,socket,socketserver,stat,struct,threading,time
from pathlib import Path
from types import SimpleNamespace
from filemanager import FileManager,regular_tree,rename_new
from intake import Intake,ManagedFiles,check_alias
from safe_import import directory
from sonic import EXTENSIONS,write_private

LIMIT=4000000

def receive(stream):
    line=stream.readline(LIMIT+1)
    if len(line)>LIMIT or not line.endswith(b'\n'):raise ValueError()
    return json.loads(line)

def encode(data):
    line=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()+b'\n'
    if len(line)>LIMIT:raise ValueError()
    return line

class Bridge:
    c={'shared':True}
    expected=None
    def __init__(self,address,lib,books,root):
        self.address=str(address);self.lib=lib;self.books=books;self.alias=self.music_root=root
    def call(self,op,**kw):
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(300);s.connect(self.address);s.sendall(encode(dict(op=op,**kw)))
            with s.makefile('rb') as f:reply=receive(f)
        if 'result' not in reply:raise ValueError('Operation refused')
        return reply['result']
    def request(self,user,body):
        result=self.call('import',user=user,body=body)
        if body.get('action')=='finish':(self.books if result['target']=='books' else self.lib).scan()
        return result
    def snapshot(self):
        try:return self.call('snapshot')
        except (ValueError,OSError):return {'jobs':{},'shared':True,'rpc':False,'limits':{}}
    def action(self,body):return self.call('queue',body=body)
    def watch(self):
        prev=None
        while True:
            try:
                current=self.call('revision')
                if current!=prev:
                    for key,obj in [('books',self.books),('music',self.lib)]:
                        if current.get(key) and (prev or {}).get(key)!=current[key]:obj.scan()
                    prev=current
            except (OSError,ValueError):pass
            time.sleep(20)

class RemoteFiles(ManagedFiles):
    def __init__(self,bridge,data,enabled):
        super().__init__(bridge,data,bridge,enabled);self.bridge=bridge
    def move(self,rel):return self.bridge.call('trash',rel=rel)
    def restore(self,entry):return self.bridge.call('restore',entry=entry)
    def list_trash(self):return self.bridge.call('list')

class Owner:
    def __init__(self,music,books,state,queue,expected):
        self.music=music;self.books=books;self.state=state;self.queue=queue;self.expected=expected
        self.lock=threading.RLock();self.records=state/'trash';self.records.mkdir(mode=0o700,exist_ok=True)
        null=SimpleNamespace(scan=lambda:None)
        self.intake=Intake(null,null,state,music,expected,books)
    def dispatch(self,r):
        op=r['op']
        if op=='health':
            return dict(rpc=bool(self.queue and self.queue.ready()),music=os.access(self.music,os.W_OK),books=os.access(self.books,os.W_OK))
        if op=='revision':return dict(self.queue.revision)
        if op=='snapshot':return self.queue.snapshot()
        if op=='queue':return self.queue.action(r['body'])
        if op=='import':return self.intake.request(r['user'],r['body'])
        with self.lock:
            if op=='list':
                rows=[]
                for file in self.records.glob('*.json'):
                    row=json.loads(file.read_text())
                    if row['state']=='restored':continue
                    hidden=self.music/Path(row['relative']).parent/('.sonic-delete-'+row['id'])
                    if hidden.exists():rows.append(row)
                return rows
            if op=='restore':
                entry=r['entry']
                if not re.fullmatch('[a-f0-9]{32}',entry):raise ValueError()
                row=json.loads((self.records/(entry+'.json')).read_text())
                if row['state']=='restored' or row['id']!=entry:raise ValueError()
                return self.move(row,True)
            if op=='trash':return self.move(dict(id=secrets.token_hex(16),relative=r['rel'],created=time.time()),False)
            raise ValueError()
    def move(self,row,restore):
        name=row['relative'];p=Path(name)
        if (p.is_absolute() or not p.parts or name!=p.as_posix() or '\\' in name or ':' in name or
            any(x.startswith('.') for x in p.parts) or FileManager.protected(self,name.casefold())
            or p.parts[0].casefold()=='audiobooks' or (len(p.parts)==1 and p.name.lower()=='imports')):raise ValueError()
        if p.parts[0].lower()=='torrents':
            if len(p.parts)<3 or not self.queue or not self.queue.safe(p.parts[1].lower()):raise ValueError()
        if self.expected and check_alias(self.music,self.music)!=self.expected:raise PermissionError()
        fd=directory(self.music/p.parent);hidden='.sonic-delete-'+row['id'];manifest=self.records/(row['id']+'.json')
        try:
            if restore:
                st=os.stat(hidden,dir_fd=fd,follow_symlinks=False)
                if not (stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode)):raise ValueError()
                rename_new(fd,hidden,fd,p.name);row['state']='restored'
            else:
                size=regular_tree(fd,p.name)
                if stat.S_ISDIR(os.stat(p.name,dir_fd=fd,follow_symlinks=False).st_mode):
                    if not any(f.suffix.lower() in EXTENSIONS and f.is_file() for f in (self.music/p).rglob('*')):raise ValueError()
                elif p.suffix.lower() not in EXTENSIONS:raise ValueError()
                row.update(state='prepared',size=size);write_private(manifest,row)
                rename_new(fd,p.name,fd,hidden);row['state']='trashed'
            write_private(manifest,row)
            return dict(ok=True,path=name,trash_id=row['id'])
        finally:os.close(fd)

class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(30)
        if struct.unpack('3i',self.request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]!=self.server.uid:return
        try:reply=encode(dict(result=self.server.owner.dispatch(receive(self.rfile))))
        except Exception:reply=b'{}\n'
        self.wfile.write(reply)

class Listener(socketserver.ThreadingUnixStreamServer):
    daemon_threads=True
    def __init__(self,addr,owner,uid):
        self.owner=owner;self.uid=uid
        super().__init__(addr,Handler);os.chmod(addr,0o660)
    def handle_error(self,*args):pass

def probe(root):
    """Exercise no-clobber and restoration on two private, exclusively-created sentinels."""
    fd=directory(root);owned=set()
    try:
        prefix='.sonic-probe-'+secrets.token_hex(16)
        a,b,c=[prefix+x for x in 'abc']
        for name in (a,b):
            out=os.open(name,os.O_EXCL|os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600,dir_fd=fd)
            owned.add(name)
            try:os.write(out,b'probe');os.fsync(out)
            finally:os.close(out)
        try:rename_new(fd,a,fd,b)
        except FileExistsError:pass
        else:raise ValueError('Replacement unsafe')
        rename_new(fd,a,fd,c);owned.remove(a);owned.add(c)
        rename_new(fd,c,fd,a);owned.remove(c);owned.add(a)
    finally:
        try:
            for name in owned:
                try:os.unlink(name,dir_fd=fd)
                except FileNotFoundError:pass
        finally:os.close(fd)

class InstalledBridge(Bridge):
    """Use the same restricted operations when service and NAS owner coincide."""
    def __init__(self,owner,lib,books):
        super().__init__('',lib,books,lib.root)
        self.owner=owner
    def call(self,op,**kw):
        try:return self.owner.dispatch(dict(op=op,**kw))
        except Exception:raise ValueError('Operation refused') from None


def installed_bridge(lib,books,data,config):
    from intake import check_alias
    from shared_queue import Loopback,Queue
    if os.geteuid()==0:raise PermissionError()
    expected=check_alias(lib.root,lib.root)
    if check_alias(books.root,books.root)!=expected:raise PermissionError()
    state=data/'managed-v2'
    state.mkdir(mode=0o700,exist_ok=True)
    if state.resolve()!=state or state.stat().st_uid!=os.getuid() or state.stat().st_mode&0o077:raise PermissionError()
    queue=Queue(state,lib.root,books.root,Loopback(config),expected)
    owner=Owner(lib.root,books.root,state,queue,expected)
    bridge=InstalledBridge(owner,lib,books)
    threading.Thread(target=queue.loop,daemon=True).start()
    return bridge
