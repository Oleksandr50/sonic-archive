"""Independent, folder-ordered audiobook catalog. Never decorate music metadata."""
import hashlib,json,os,re,threading,time
from pathlib import Path
from collections import ChainMap
from sonic import EXTENSIONS,write_private

BOOK_TYPES=EXTENSIONS|{'.m4b'}
def natural(s):return [int(x) if x.isdecimal() else x.casefold() for x in re.split(r'(\d+)',s)]

class Shelf:
    def __init__(self,lib,root,data):
        self.lib=lib;lib.shelf=self; self.root=Path(root);self.data=Path(data);self.cache=self.data/'books-index.json'
        self.tracks=[];self.files={};self.lock=lib.lock;self.guard=threading.RLock()
        self.running=False;self.error=False;self.again=False;self.ready=False

    def scan(self):
        with self.guard:
            if self.running:self.again=True;return
            self.running=True
        def worker():
            while True:
                try:self.index();self.error=False
                except Exception:self.error=True
                with self.guard:
                    if not self.again:self.running=False;return
                    self.again=False
        threading.Thread(target=worker,daemon=True).start()

    def source_ok(self,row):
        try:
            a=self.lib.locations;p=a.checked(row['path'])
            return a.validate(row)['mount_identity']==row['mount_identity'] and p.stat().st_ino==row['inode']
        except (OSError,ValueError,KeyError,StopIteration):return False

    def index(self):
        import copy
        primary=copy.copy(self);primary._one('');files=dict(primary.files);tracks=list(primary.tracks);extra={};ready=primary.ready
        if hasattr(self.lib,'locations'):
            for row in self.lib.locations.secondary():
                if row.get('drop') or row.get('media')!='books' or not self.source_ok(row):continue
                part=copy.copy(self);part.root=Path(row['path']);part.cache=self.data/('books-'+row['id']+'.json')
                part._one(row['id']+'/');files.update(part.files);extra.update({v:row for v in part.files.values()});tracks.extend(part.tracks);ready=True
        with self.lock:self.files=files;self.tracks=tracks;self.extra_files=extra;self.ready=ready

    def _one(self,prefix):
        files={};tracks=[];entries={};old={}
        if hasattr(self.lib,'archive') and not self.lib.archive.available():raise PermissionError()
        if self.root.is_symlink() or self.root.resolve()!=self.root:raise PermissionError()
        if self.cache.exists():
            saved=json.loads(self.cache.read_text())
            if saved.get('root')==str(self.root):old=saved['entries']
        def fail(exc):raise exc
        if self.root.is_dir():
            for parent,dirs,names in os.walk(self.root,onerror=fail):
                dirs[:]=[d for d in dirs if not d.startswith('.') and not Path(parent,d).is_symlink()]
                for name in names:
                    p=Path(parent,name)
                    if name.startswith('.') or p.suffix.lower() not in BOOK_TYPES or p.is_symlink() or not p.is_file():continue
                    if p.resolve()!=p:continue
                    rel=p.relative_to(self.root).as_posix();folder=str(Path(rel).parent)
                    if prefix:folder=self.root.name+' ['+prefix[-7:-1]+']/'+folder
                    key='b-'+hashlib.sha256((prefix+rel).encode()).hexdigest()[:32]
                    st=p.stat();stamp=[st.st_size,st.st_mtime_ns]
                    if old.get(rel,{}).get('stamp')==stamp:t=old[rel]['track']
                    else:
                        meta=self.lib.metadata(p,rel,key)
                        t={k:meta[k] for k in ('codec','duration','rate','bits','bitrate','channels')}
                        t.update(id=key,folder=folder,title=p.stem,artist=meta['artist'] or Path(folder).name,
                                 album=Path(folder).name,book=True)
                    entries[rel]=dict(stamp=stamp,track=t);files[key]=p;tracks.append(t)
        tracks.sort(key=lambda t:(natural(t['folder']),natural(t['title']),t['id']))
        write_private(self.cache,dict(root=str(self.root),entries=entries))
        with self.lock:self.files=files;self.tracks=tracks;self.ready=self.root.is_dir()

    def snapshot(self,user,body=None):
        record=self.data/'bookmarks'/(hashlib.sha256(user.encode()).hexdigest()+'.json')
        with self.guard:
            marks=json.loads(record.read_text()) if record.exists() else {}
            with self.lock:tracks=self.tracks
            if body is not None:
                t=next((t for t in tracks if t['id']==body.get('id')),None);pos=body.get('position')
                if not t or type(pos) not in (int,float) or not 0<=pos<=1e8:raise ValueError()
                marks[t['folder']]=dict(id=t['id'],position=min(pos,t['duration'] or pos),at=time.time())
                write_private(record,marks);return {'ok':True}
            return dict(tracks=tracks,marks=marks,running=self.running,error=self.error,ready=self.ready)

class Playback:
    """Combined lookup ONLY for tickets, metering and streaming to a speaker."""
    def __init__(self,lib,books):self.lib=lib;self.books=books;self.lock=lib.lock
    @property
    def files(self):return ChainMap(self.lib.files,self.books.files)
    @property
    def tracks(self):return self.lib.tracks+self.books.tracks
    def allowed_audio(self,path):return self.lib.allowed_audio(path)