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
            stage=data/'incomplete';stage.mkdir(mode=0o700,exist_ok=True)
            if stage.is_symlink() or stage.stat().st_mode&0o077:raise ValueError()
            cfg=rpc_config(data,policy);suffix=ident+'-'+str(policy['port'])
            cfg.update(state=str(data/('queue-'+suffix+'.json')),staging=str(stage),destination=str(root/policy['torrents']),book_destination=str(root/'Audiobooks'/policy['torrents']),expected_source=pin,beta_isolated=True)
            target=data/'queue-settings.json';write_private(target,cfg)
            server.downloads=files.downloads=Queue(server.library,target,server.books)
        server.intake=writer;server.filemanager=files;server.storage_flags=policy['flags']
    except (OSError,ValueError,TypeError,KeyError,StopIteration,RuntimeError):
        print('Storage validation failed: write access disabled',flush=True)
