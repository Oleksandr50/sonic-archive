"""Read only indexed locations. Keep derived images separate from manual choices."""
import base64
import time
import urllib.error
import urllib.parse
import urllib.request
import hashlib
import http.client
import json
import logging
import os
import re
import stat
import subprocess
import threading
from collections import defaultdict
from pathlib import Path

from filemanager import ident
from releases import DISC
from sonic import write_private

MAX_BYTES = 8 * 1024 * 1024
PRIORITY = ('cover', 'folder', 'front', 'albumart', 'album', 'artwork', 'обложка', 'обкладинка', 'okładka')


def candidates(folder):
    found = []
    with os.scandir(folder) as entries:
        for entry in entries:
            if entry.name.startswith('.') or not entry.name.casefold().endswith(('.jpg','.jpeg','.png','.webp')):
                continue
            path = Path(entry.path)
            if not entry.is_file(follow_symlinks=False):
                continue
            stem = path.stem.casefold()
            if re.search(r'(?:back|rear|booklet|inside|tray|disc|задн|спинк|tył|small|thumb)',stem):
                continue
            rank = PRIORITY.index(stem) if stem in PRIORITY else 10 if re.search(r'\b(front|cover|folder)\b',stem.replace('_',' ')) else 20
            found.append((rank,path))
    for rank,path in sorted(found):
        if rank==20 and path.stem.casefold()!=folder.name.casefold():
            continue
        s=path.lstat()
        if stat.S_ISREG(s.st_mode) and 0<s.st_size<=MAX_BYTES:
            yield path,s.st_size,s.st_mtime_ns


def read_picture(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK),'rb') as f:
        if stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            return f.read(MAX_BYTES+1)


def has_picture(f,ext):
    # Fast negative path for common ID3/FLAC files. Unknown layouts go to ffprobe.
    header=f.read(10)
    if ext=='.mp3':
        if not header.startswith(b'ID3'):return False
        if len(header)<10 or header[3] not in (3,4) or header[5]:return True
        def syncsafe(b):
            return int.from_bytes(b,'big') if max(b)>127 else sum(v<<(7*i) for i,v in enumerate(reversed(b)))
        end=10+syncsafe(header[6:])
        for _ in range(256):
            if f.tell()+10>end:return False
            frame=f.read(10)
            if not frame or frame[0]==0:return False
            if len(frame)<10 or frame[:4]==b'APIC':return True
            size=syncsafe(frame[4:8]) if header[3]==4 else int.from_bytes(frame[4:8],'big')
            if not size or f.tell()+size>end:return True
            f.seek(size,1)
    if ext=='.flac' and header.startswith(b'fLaC'):
        f.seek(4)
        for _ in range(128):
            block=f.read(4)
            if len(block)!=4 or block[0]&127==6:return True
            if block[0]&128:return False
            f.seek(int.from_bytes(block[1:],'big'),1)
    return True


def embedded(path):
    if path.resolve(strict=True)!=path:return None
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode) or not has_picture(f,path.suffix.lower()):return None
        fd=f.fileno()
        opts=['-v','error','-max_alloc','33554432','-protocol_whitelist','file',
              '-format_whitelist','mp3,flac,mov,ogg,wav,aac,matroska,webm','-i','/proc/self/fd/'+str(fd)]
        def extract(cmd):
            return subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,
                                  check=True,pass_fds=(fd,),stdin=subprocess.DEVNULL).stdout
        data=extract(['ffprobe',*opts,'-select_streams','v','-show_entries',
                      'stream=index,codec_name:stream_disposition=attached_pic:stream_tags=comment,title','-of','json'])
        pictures=[]
        for stream in json.loads(data).get('streams',[]):
            if not stream.get('disposition',{}).get('attached_pic'):continue
            if stream.get('codec_name') not in ('mjpeg','png','webp'):continue
            label=' '.join(stream.get('tags',{}).values()).lower()
            if 'back' in label or 'leaflet' in label:continue
            pictures.append(('front' not in label,stream['index']))
        if not pictures:return None
        return extract(['ffmpeg',*opts,'-map','0:'+str(min(pictures)[1]),'-frames:v','1',
                        '-c:v','copy','-f','image2pipe','pipe:1'])


MBID=re.compile(r'[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}')


class ArchiveRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections=4
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urllib.parse.urlsplit(req.full_url).hostname in ('api.deezer.com','cdn-images.dzcdn.net'):raise ValueError('Unexpected redirect')
        u=urllib.parse.urlsplit(newurl)
        host=u.hostname or ''
        if u.scheme!='https' or u.username is not None or u.port not in (443,None) or not (
                host in ('archive.org','coverartarchive.org','musicbrainz.org') or host.endswith('.archive.org')):
            raise ValueError('Unexpected redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


class Online:
    def request(self,url):
        agent='SonicArchive/0.2.7 (https://github.com/Oleksandr50/sonic-archive)'
        req=urllib.request.Request(url,headers={'User-Agent':agent})
        with urllib.request.build_opener(ArchiveRedirect()).open(req,timeout=7) as response:
            raw=response.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:raise ValueError('Oversize')
            return raw

    def fetch_front(self,kind,mid):
        if kind not in ('release','release-group') or not MBID.fullmatch(mid):raise ValueError()
        return self.request('https://coverartarchive.org/'+kind+'/'+mid+'/front-500')

    def lookup_groups(self,album,artist):
        def quoted(text):return '"'+re.sub(r'["\\\x00-\x1f]',' ',text)+'"'
        query='releasegroup:'+quoted(album)+' AND artist:'+quoted(artist)
        args=urllib.parse.urlencode(dict(fmt='json',limit=5,query=query))
        return json.loads(self.request('https://musicbrainz.org/ws/2/release-group/?'+args))

    def deezer(self,album,artist):
        def quote(text):return '"'+re.sub(r'["\\\x00-\x1f]',' ',text)+'"'
        args=urllib.parse.urlencode(dict(q='artist:'+quote(artist)+' album:'+quote(album),limit=10))
        data=json.loads(self.request('https://api.deezer.com/search/album?'+args))
        if 'error' in data:return {'state':'failed'}
        norm=lambda s:' '.join(s.casefold().split())
        matches=[]
        for entry in data.get('data',[])[:10]:
            title=entry.get('title','')
            if norm(entry.get('artist',{}).get('name',''))!=norm(artist):continue
            exact=norm(title)==norm(album)
            if not exact and not norm(title).startswith(norm(album)+' ('):continue
            url=entry.get('cover_big','')
            if not re.fullmatch(r'https://cdn-images\.dzcdn\.net/images/cover/[a-f0-9]{32}/[0-9x-]+\.jpg',url):continue
            matches.append((exact,title,url))
        if not matches:return {'state':'missing'}
        _,title,url=max(matches,key=lambda m:m[0])
        img=self.preview(self.request(url))
        if len(img)>2000000:return {'state':'failed'}
        return {'state':'found','image':base64.b64encode(img).decode('ascii'),'title':title[:250]}

    def lookup(self,t,provider='musicbrainz'):
        if provider not in ('deezer','musicbrainz'):raise ValueError()
        if not self.network.acquire(blocking=False):return {'state':'busy'}
        try:
            if time.monotonic()<self.next_search:return {'state':'busy'}
            # Never enable unrelated background services or override an explicit opt-out.
            policy=self.path.parent.parent/'online-services.json'
            if policy.exists() and json.loads(policy.read_text()).get('enabled') is not True:
                return {'state':'disabled'}
            self.next_search=time.monotonic()+1.2
            mid=t.get('confirmed_musicbrainz_release') or t.get('musicbrainz_release') or ''
            kind='release'
            if provider=='deezer' or not MBID.fullmatch(mid):
                album,artist=t.get('album','').strip(),t.get('album_artist','').strip()
                if artist=='Разные исполнители':artist='Various Artists'
                if any(not s or len(s)>250 or '://' in s or s.startswith(('/','\\')) for s in (album,artist)):
                    return {'state':'incomplete'}
                if provider=='deezer':return self.deezer(album,artist)
                groups=self.lookup_groups(album,artist)
                norm=lambda s: ' '.join(s.casefold().split())
                options=set()
                for g in groups.get('release-groups',[])[:5]:
                    credit=''.join(c.get('name','')+c.get('joinphrase','') for c in g.get('artist-credit',[]))
                    if (norm(g.get('title',''))==norm(album) and norm(credit)==norm(artist)
                            and MBID.fullmatch(g.get('id',''))):options.add(g['id'])
                if len(options)!=1:return {'state':'missing'}
                kind='release-group';mid=options.pop()
            raw=self.fetch_front(kind,mid)
            img=self.preview(raw)
            if len(img)>2000000:return {'state':'failed'}
            return {'state':'found','image':base64.b64encode(img).decode('ascii'),'type':kind,'mbid':mid}
        except urllib.error.HTTPError as error:
            return {'state':'missing' if error.code==404 else 'failed'}
        except (OSError,ValueError,TypeError,AttributeError,subprocess.SubprocessError,http.client.HTTPException):
            return {'state':'failed'}
        finally:self.network.release()


class Discovery(Online):
    def init_discovery(self):
        self.idle=threading.Event(); self.idle.set()
        self.network=threading.Lock(); self.next_search=0
        self.pending=None
        self.auto_path=self.path.with_name('automatic.json')
        self.auto={'album':{},'folder':{}}
        self.related={}
        self.errors=0

    def discover(self,lib,*,recheck=False):
        # Called after a successful index or re-group. Coalesce bursts; no media I/O here.
        with lib.lock:
            job=(lib,lib.tracks,lib.files,{} if recheck else lib.cached)
        with self.lock:
            self.pending=job
            if not self.idle.is_set():return
            self.idle.clear()
            threading.Thread(target=self._worker,name='local-art',daemon=True).start()

    def _worker(self):
        while True:
            with self.lock:
                job,self.pending=self.pending,None
                if job is None:
                    self.idle.set()
                    break
            lib,tracks,files,cache=job
            try:
                result=self._resolve(lib,tracks,files,cache)
                if result is None:continue
                auto,related,records,errors=result
                with lib.lock:
                    if lib.tracks is not tracks:continue
                    with self.lock:
                        if self.pending:continue
                        self.auto,self.related,self.errors=auto,related,errors
                        lib.catalog_revision+=1
                write_private(self.auto_path,records)
                write_private(self.path.with_name('summary.json'),dict(
                    albums=len(auto['album']),folders=len(auto['folder']),related=len(related),
                    embedded=sum(k=='embedded' for _,k in auto['album'].values()),
                    checked=len(records),errors=errors))
            except Exception as exc:
                self.errors+=1
                logging.warning('Artwork scan incomplete: %s',type(exc).__name__)

        with lib.lock:lib.catalog_revision+=1

    def _resolve(self,lib,tracks,files,cache):
        try:old=json.loads(self.auto_path.read_text())
        except (OSError,ValueError):old={}
        roots={s['id']:Path(s['path']) for s,ok,_ in lib.sources.roots() if ok and s.get('enabled',True)}
        records={};errors=0
        auto={'album':{},'folder':{}}
        titles={t['release_id']:t.get('album','').strip().casefold() for t in tracks}
        by_album=defaultdict(list); by_folder=defaultdict(set); folders={}
        for t in tracks:
            path=files.get(t['id']); root=roots.get(t.get('source_id','primary'))
            if not root or not path or not path.is_relative_to(root) or '..' in path.parts:continue
            rid=t['release_id'];logical=Path(t['folder']);physical=path.parent
            by_album[rid].append((path,logical,t['id']))
            while physical!=root and logical.parts:
                folders[logical]=physical
                by_folder[logical].add(rid)
                physical=physical.parent;logical=logical.parent
            if path.parent==root:
                folders[logical]=root;by_folder[logical].add(rid)
        def cached(key,signature,load):
            nonlocal errors
            sig=hashlib.sha256(json.dumps(signature).encode()).hexdigest()
            prev=old.get(key,{})
            if prev.get('sig')==sig:
                d=prev.get('digest')
                if not d or (self.images/(d+'.jpg')).is_file():
                    records[key]=prev
                    return d
            try:
                raw=load()
                d=self.save_image(raw) if raw else None
                records[key]=dict(sig=sig,digest=d)
                return d
            except (OSError,ValueError,subprocess.SubprocessError):
                errors+=1
                return None
        def image_for_dir(folder):
            nonlocal errors
            try:
                if folder.resolve(strict=True)!=folder:return None
                for p,size,mtime in candidates(folder):
                    key='file:'+hashlib.sha256(os.fsencode(p)).hexdigest()
                    d=cached(key,[size,mtime],lambda: read_picture(p))
                    if d:return d
            except (OSError,RuntimeError):errors+=1
        direct={}
        for folder,path in folders.items():
            if self.pending:return None
            d=image_for_dir(path)
            if d:
                direct[folder]=d
                auto['folder'][ident(str(folder))]=(d,'folder')
        for rid,entries in by_album.items():
            for path,folder,tid in entries:
                d=direct.get(folder)
                if not d and DISC.match(folder.name):d=direct.get(folder.parent)
                if d and (len(by_folder[folder])==1 or len({titles[x] for x in by_folder[folder]})==1 and titles[rid]):
                    auto['album'][rid]=(d,'folder');break
        # Try one track per album first so a long untagged collection cannot block all others.
        fingerprints={v['track']['id']:v.get('fingerprint') for v in cache.values() if 'track' in v}
        todo=[(rid,iter(entries)) for rid,entries in by_album.items() if rid not in auto['album']]
        while todo:
            again=[]
            for rid,it in todo:
                if self.pending:return None
                entry=next(it,None)
                if not entry:continue
                path,folder,tid=entry
                fp=fingerprints.get(tid)
                if not fp:
                    try:
                        s=path.lstat();fp=[s.st_size,s.st_mtime_ns]
                    except OSError:
                        errors+=1;again.append((rid,it));continue
                d=cached('tag:'+tid,[str(path),fp],lambda:embedded(path))
                if d:auto['album'][rid]=(d,'embedded')
                else:again.append((rid,it))
            todo=again
        related={ident(str(f)):next(iter(ids)) for f,ids in by_folder.items() if len(ids)==1}
        return auto,related,records,errors

    def resolved(self,user):
        out={'source':{},'scanning':not self.idle.is_set(),'errors':self.errors}
        for kind in ('album','folder'):
            selected=dict(self.auto[kind])
            if kind=='folder':
                for fid,rid in self.related.items():
                    if rid in out['album']:
                        selected.setdefault(fid,(out['album'][rid],'album'))
            selected.update({k:(v,'manual') for k,v in self.data.get(kind,{}).items()})
            out[kind]={k:v[0] for k,v in selected.items()}
            out['source'][kind]={k:v[1] for k,v in selected.items()}
        out['playlist']=dict(self.data.get('playlist:'+user,{}))
        return out
