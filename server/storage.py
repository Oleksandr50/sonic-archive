"""Installed profile only. No shell, mount or system service privileges."""
import hashlib,json,os,re,threading
from pathlib import Path
from mounts import directory_mount
from safe_import import directory
from intake import Intake,ManagedFiles
from filemanager import FileManager
from downloads import Downloads
from sonic import write_private

RIGHTS=('upload','torrent','manage','trash','restore','purge')

def check_policy(archive,details,raw):
    if not isinstance(raw,dict):raise ValueError()
    mode=raw.get('mode','read')
    if mode=='read':return {}
    if (archive.data.parent/'instance.json').is_file() and Path(details['path']).is_relative_to(archive.data.parent) and not Path(details['path']).is_relative_to(archive.default):raise ValueError()
    if archive.managed or mode not in ('write','advanced'):raise ValueError()
    root=Path(details['path']);info=directory_mount(root)
    if 'ro' in info['options'].split(',') or not os.access(root,os.W_OK):raise ValueError()
    flags=raw.get('flags',[]) if mode=='advanced' else ['upload','trash','restore']
    if not isinstance(flags,list) or any(x not in RIGHTS for x in flags):raise ValueError()
    tx=raw.get('transmission',False)
    if type(tx)!=bool:raise ValueError()
    if mode=='write' and tx:flags+=['torrent','manage']
    if not tx:flags=[x for x in flags if x not in ('torrent','manage')]
    result=dict(mode=mode,flags=sorted(set(flags)),transmission=tx)
    names={'audiobooks'}
    for key,default in [('imports','Uploads'),('torrents','Torrents')]:
        name=raw.get(key,default)
        if not isinstance(name,str) or not re.fullmatch(r'[\w-][\w -]{0,62}',name) or name.strip()!=name or name.casefold() in names:raise ValueError()
        names.add(name.casefold());result[key]=name
    for folder in (root,root/'Audiobooks'):
        for p in (folder,folder/result['imports'],folder/result['torrents']):
            if p.is_symlink() or (p.exists() and (not p.is_dir() or directory_mount(p)['mount_id']!=info['mount_id'] or not os.access(p,os.W_OK))):raise ValueError()
    if tx:
        port=raw.get('port',9091)
        if type(port)!=int or not 1024<=port<=65535:raise ValueError()
        result['port']=port
    result['inode']=root.stat().st_ino
    if tx and not ({'torrent','manage'} & set(flags)):raise ValueError()
    return result

def allowed(server,user,action):
    admin=user.get('role')=='admin'
    flags=getattr(server,'storage_flags',None)
    if flags is None:return admin and action!='purge'
    return action in flags and (admin or action in user.get('permissions',[]))

class Files(ManagedFiles):
    def relocate(self,rel,dest):
        import stat
        from filemanager import rename_new
        if not isinstance(dest,str) or not dest or len(dest)>1024 or any(not x or x.startswith('.') or '\\' in x or any(ord(c)<32 for c in x) for x in dest.split('/')) or self.protected(dest):raise ValueError('Unsafe destination')
        self.active(rel);root,sub=self.write_root(rel);src=dst=None
        def mount(fd):return next(s.split()[1] for s in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if s.startswith('mnt_id:'))
        try:
            src=directory(sub.parent,base_fd=root);dst=directory(dest,base_fd=root)
            if mount(src)!=mount(root) or mount(dst)!=mount(root) or not stat.S_ISREG(os.stat(sub.name,dir_fd=src,follow_symlinks=False).st_mode):raise ValueError('Invalid source or destination')
            rename_new(src,sub.name,dst,sub.name)
            return dict(ok=True,path=dest+'/'+sub.name)
        finally:
            for fd in (src,dst,root):
                if fd is not None:os.close(fd)
    def submit(self,body):return FileManager.submit(self,body)
    def resolve(self,item):
        rel=super().resolve(item)
        # Never route a secondary source or a nested mount into the primary trash.
        if item.get('kind')=='folder':
            with self.catalog.lock:
                if not any(path.is_relative_to(self.root/rel) for path in self.catalog.files.values()):raise ValueError('Not a primary folder')
        return rel
    def protected(self,rel):
        return super().protected(rel) or rel.split('/')[0].casefold()==self.reserved.casefold()

def location_files(server,body):
    from types import SimpleNamespace
    ar=server.archive; key=body['location'];op=body['operation']
    row=next((x for x in ar.secondary() if x['id']==key and not x.get('drop') and x.get('writable')),None)
    if not row or not server.intake:raise ValueError()
    root,pin=ar.output(key,row['media']);catalog=server.books if row['media']=='books' else server.library
    lock=server.intake.lock
    with lock:
        if not hasattr(server,'location_managers'):server.location_managers={}
        if key not in server.location_managers:
            proxy=SimpleNamespace(lib=catalog,music_root=root,alias=root,books=server.books,expected=pin)
            manager=Files(proxy,ar.data,server.downloads,True);manager.reserved=ar.active['policy']['torrents']
            manager.trash=ar.data/'trash'/key;server.location_managers[key]=manager
        m=server.location_managers[key]
        if m.root!=root or m.c['mappings'][0]['expected_source']!=pin:raise ValueError()
    if op=='list':
        with catalog.lock:
            entries=[dict(id=k,path=v.relative_to(root).as_posix()) for k,v in catalog.files.items() if v.is_relative_to(root) and not m.protected(v.relative_to(root).as_posix())]
        return dict(entries=entries,trash=[dict(id=x['id'],path=x['relative']) for x in m.list_trash()])
    if op=='job':
        with m.lock:return m.jobs[body['job']]
    if op not in ('move','trash','restore','purge') or not allowed(server,{'role':'admin'},'trash' if op=='move' else op):raise ValueError()
    if op=='move' and 'upload' not in server.storage_flags:raise ValueError()
    item=dict(kind='track',id=body['id'],destination=body.get('destination'))
    return m.submit(dict(action=op,confirm=body.get('confirm'),items=[item]))

class Queue(Downloads):
    def limits(self):pass  # Never change daemon-wide limits.
    def snapshot_for(self,user):
        result=self.snapshot()
        result['jobs']={h:{k:v for k,v in row.items() if k not in ('owner','cleanup_files')} for h,row in result['jobs'].items() if user.get('role')=='admin' or row.get('owner')==user['id']}
        return result
    def perform(self,user,body):
        with self.lock:
            op=body.get('action')
            if op not in ('add','resume','pause','remove','cancel'):raise ValueError()
            if op=='add' and hasattr(self.lib,'locations'):
                from routing9 import choose
                body=choose(self.lib.locations,body,user.get('role')=='admin')
            elif body.get('location') and user.get('role')!='admin':raise ValueError()
            if op!='add' and user.get('role')!='admin' and self.data['jobs'].get(body.get('id'),{}).get('owner')!=user['id']:raise ValueError()
            if op!='add':
                jobs=self.rpc('torrent-get',{'fields':['hashString','downloadDir'],'ids':[body['id']]})['torrents']
                if len(jobs)!=1 or jobs[0].get('downloadDir')!=self.c['staging']:raise ValueError()
            self.actor=user['id']
            try:self.action(body)
            finally:self.actor=None
            return self.snapshot_for(user)

def rpc_config(data,policy):
    c={'rpc':'http://127.0.0.1:%d/transmission/rpc'%policy['port']}
    auth=data/('transmission-%d.auth'%policy['port'])
    if auth.is_symlink():raise ValueError()
    if auth.exists():
        if not auth.is_file() or auth.stat().st_uid!=os.getuid() or auth.stat().st_mode&0o077:raise ValueError()
        c['credentials']=str(auth)
    return c

def probe(data,policy):
    q=object.__new__(Queue);q.c=rpc_config(data,policy);q.sid=''
    if not q.rpc('session-get').get('version'):raise ValueError()
    if 'torrents' not in q.rpc('torrent-get',{'fields':['hashString'],'ids':[]}):raise ValueError()

def activate(server):
    ar=server.archive;policy=ar.active.get('policy')
    if not policy or ar.managed:return
    server.storage_flags=[]
    try:
        details=ar.validate(ar.active)
        if details['mount_identity']!=ar.active['mount_identity'] or check_policy(ar,details,policy)!=policy:raise ValueError()
        root=ar.root;data=ar.data;pin={'mount':directory_mount(root)['mount_id']}
        ident=hashlib.sha256(json.dumps([details,policy['inode']],sort_keys=True).encode()).hexdigest()[:24]
        if not (root/'Audiobooks').exists() and ('upload' in policy['flags'] or 'torrent' in policy['flags']):
            fd=directory(root)
            try:
                if next(l.split()[1] for l in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if l.startswith('mnt_id:'))!=pin['mount']:raise ValueError()
                os.mkdir('Audiobooks',mode=0o700,dir_fd=fd)
            finally:os.close(fd)
        writer=Intake(server.library,server.books,data,root,pin)
        writer.music_root=root;writer.imports=policy['imports']
        files=Files(writer,data,server.downloads,any(k in policy['flags'] for k in ('trash','restore','purge')))
        files.trash=data/'trash'/ident;files.reserved=policy['torrents']
        if policy['transmission'] and ('torrent' in policy['flags'] or 'manage' in policy['flags']):
            stage=Path('/media/downloads/incomplete');stage.mkdir(mode=0o700,exist_ok=True)
            if stage.is_symlink() or stage.stat().st_mode&0o077:raise ValueError()
            cfg=rpc_config(data,policy);suffix=ident+'-'+str(policy['port'])
            cfg.update(state=str(data/('queue-'+suffix+'.json')),staging=str(stage),destination=str(root/policy['torrents']),book_destination=str(root/'Audiobooks'/policy['torrents']),expected_source=pin,beta_isolated=True)
            target=data/'queue-settings.json';write_private(target,cfg)
            server.downloads=files.downloads=Queue(server.library,target,server.books)
        server.intake=writer;server.filemanager=files;server.storage_flags=policy['flags']
    except (OSError,ValueError,TypeError,KeyError,StopIteration,RuntimeError):
        print('Storage validation failed: write access disabled',flush=True)