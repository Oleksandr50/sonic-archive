"""Opt-in file intake. Clients send bytes, never host paths or mount commands."""
import base64,os,secrets,shutil,tempfile,threading,time
from pathlib import Path,PurePosixPath
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from books import BOOK_TYPES
from sonic import EXTENSIONS
from safe_import import copy_audio,directory
from filemanager import FileManager

class Intake:
    def __init__(self,lib,books,data,alias,expected=None,book_alias=None):
        self.lib=lib;self.books=books;self.base=(Path('/media/uploads') if os.getenv('SONIC_PLAN') else Path(data))/'upload';self.expected=expected
        self.book_alias=book_alias or Path(alias)/'Audiobooks';self.alias=Path(alias);self.lock=threading.RLock();self.sessions={}
        if self.alias.resolve()!=self.alias or not self.alias.is_dir():raise ValueError('Invalid write root')
        self.base.mkdir(mode=0o700,exist_ok=True)
        if self.base.is_symlink() or self.base.stat().st_mode&0o077:raise PermissionError()
    def discard(self,key):
        self.sessions.pop(key)['tmp'].cleanup()
    def request(self,user,body):
        with self.lock:
            now=time.monotonic()
            for k,row in list(self.sessions.items()):
                if row['until']<now:self.discard(k)
            if body.get('action')=='begin':
                target=body.get('target');size=body.get('size');name=body.get('path')
                if target not in ('books','music') or not isinstance(name,str) or not name or len(name)>1024:raise ValueError()
                if any(not p or p.startswith('.') or any(ord(c)<32 or c in ':\\' for c in p) for p in name.split('/')):raise ValueError()
                rel=PurePosixPath(name)
                if len(rel.parts)>20 or rel.suffix.lower() not in (BOOK_TYPES if target=='books' else EXTENSIONS):raise ValueError()
                if len(self.sessions)>=4 or type(size)!=int or not 0<size<=4*1024**3 or size+2*1024**3>shutil.disk_usage(self.base).free:raise ValueError()
                tmp=tempfile.TemporaryDirectory(dir=self.base);key=secrets.token_hex(16)
                location=body.get('location','')
                if location:self.lib.locations.output(location,target)
                row=dict(tmp=tmp,user=user,size=size,target=target,rel=rel,until=now+1800,location=location)
                self.sessions[key]=row
                path=Path(tmp.name)/rel;path.parent.mkdir(parents=True,exist_ok=True);path.touch(mode=0o600,exist_ok=False)
                return {'upload':key}
            key=body.get('upload');row=self.sessions.get(key) if isinstance(key,str) else None
            if not row or user!=row['user']:raise ValueError()
            if body.get('action')=='cancel':self.discard(key);return {'ok':True}
            tmp=Path(row['tmp'].name);p=tmp/row['rel'];offset=p.stat().st_size
            if body.get('action')=='chunk':
                if body.get('offset')!=offset or not isinstance(body.get('chunk'),str):raise ValueError()
                buf=base64.b64decode(body['chunk'],validate=True)
                if not buf or len(buf)>1048576 or offset+len(buf)>row['size'] or shutil.disk_usage(self.base).free<2*1024**3:raise ValueError()
                with p.open('ab') as stream:stream.write(buf)
                row['until']=now+1800;return {'offset':offset+len(buf)}
            if body.get('action')!='finish' or row['size']!=offset:raise ValueError()
            self.sessions.pop(key)
        try:
            is_book=row['target']=='books';root=self.book_alias if is_book else self.alias
            # The book root must be provisioned by the administrator, never behind an absent mount.
            if not root.is_dir():raise ValueError()
            pin=self.expected
            if row.get('location'):root,pin=self.lib.locations.output(row['location'],row['target'])
            copy_audio(tmp,root/getattr(self,'imports','Imports'),row['rel'],expected_source=pin)
            (self.books if is_book else self.lib).scan()
            return {'ok':True,'target':row['target']}
        finally:row['tmp'].cleanup()

class ManagedFiles(FileManager):
    """Publish the original folder IDs but map validated selections to the library root."""
    def __init__(self,intake,data,downloads,trash):
        self.catalog=intake.lib;self.downloads=downloads;self.trash=Path(data)/'beta-trash'
        self.root=getattr(intake,'music_root',intake.books.root.parent);self.trash_enabled=trash
        self.lib=SimpleNamespace(root=self.root,scan=self.catalog.scan)
        self.c={'read_only':not trash,'mappings':[dict(prefix='',write=str(intake.alias),expected_source=intake.expected,allow_local=not intake.expected)]}
        self.lock=threading.RLock();self.jobs={};self.pool=ThreadPoolExecutor(max_workers=1)
    def protected(self,rel):
        return super().protected(rel.removeprefix('@sample/')) or rel in ('@sample','@sample/') or rel.casefold().split('/')[0]=='audiobooks'
    def catalogue(self):
        from copy import copy
        reader=copy(self);reader.lib=self.catalog
        return FileManager.catalogue(reader)
    def resolve(self,item):
        if item.get('kind')=='folder':
            rel=next((x['path'] for x in self.catalogue()['folders'] if x['id']==item['id']),None)
            if not rel:raise ValueError('Unknown folder')
            rel=rel.removeprefix('@sample/')
        else:
            with self.catalog.lock:path=self.catalog.files.get(item['id'])
            if not path:raise ValueError('Unknown track')
            rel=path.relative_to(self.root).as_posix()
        if self.protected(rel):raise ValueError('Protected path')
        return rel
    def submit(self,body):
        if body.get('action') not in ('trash','restore'):raise ValueError('No purge')
        return super().submit(body)

def check_alias(root,alias):
    def pin(path):
        fd=directory(path)
        try:
            mid=next(s.split()[1] for s in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if s.startswith('mnt_id:'))
            line=next(s for s in Path('/proc/self/mountinfo').read_text().splitlines() if s.split()[0]==mid)
            left,right=line.split(' - ',1);fs,source,opts=right.split()[:3]
            if fs!='cifs':raise ValueError('Expected CIFS')
            st=os.fstat(fd);return source,st.st_dev,st.st_ino,'rw' in opts.split(',') and 'rw' in left.split()[5].split(',')
        finally:os.close(fd)
    src=pin(root);dst=pin(alias)
    if src[:3]!=dst[:3] or not dst[3] or not os.access(alias,os.W_OK):raise PermissionError('Wrong write alias')
    return src[0]