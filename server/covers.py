"""Private on-disk artwork cache, local-first background resolution and review."""
import base64,difflib,hashlib,json,queue,re,subprocess,threading,time,urllib.parse,urllib.request
from pathlib import Path
from sonic import write_private

def jpeg(raw,*,local=False):
    if not raw or len(raw)>8*1024*1024:raise ValueError('Обложка должна быть не более 8 МиБ')
    if not (raw.startswith(b'\xff\xd8') or raw.startswith(b'\x89PNG\r\n\x1a\n') or raw.startswith(b'RIFF') and raw[8:12]==b'WEBP'):raise ValueError('Разрешены только JPEG, PNG и WebP')
    # Decode and re-encode: no SVG, executable contents or remote URLs reach a browser.
    r=subprocess.run(['ffmpeg','-v','error','-protocol_whitelist','pipe','-threads','1','-max_pixels','24000000','-i','pipe:0','-frames:v','1','-vf','scale=800:800:force_original_aspect_ratio=decrease','-f','image2pipe','-vcodec','mjpeg','pipe:1'],input=raw,capture_output=True,timeout=15)
    if local and raw.startswith(b'\xff\xd8') and (r.returncode or not r.stdout):
        # Large embedded scans: allow the source geometry only with 1/8 MJPEG decoding.
        r=subprocess.run(['ffmpeg','-v','error','-protocol_whitelist','pipe','-threads','1',
            '-max_alloc','33554432','-f','mjpeg','-c:v','mjpeg','-lowres','3','-max_pixels','68000000',
            '-i','pipe:0','-frames:v','1','-vf','scale=800:800:force_original_aspect_ratio=decrease',
            '-threads','1','-f','image2pipe','-vcodec','mjpeg','pipe:1'],input=raw,capture_output=True,timeout=15)
    if r.returncode or not r.stdout.startswith(b'\xff\xd8'):raise ValueError('Не удалось прочитать изображение')
    return r.stdout

def store_image(images,raw,*,local=False):
    import tempfile
    data=jpeg(raw,local=local)
    name=hashlib.sha256(data).hexdigest()+'.jpg';p=images/name
    if not p.is_file() or p.is_symlink():
        with tempfile.NamedTemporaryFile(dir=images,delete=False) as tmp:
            tmp.write(data)
        Path(tmp.name).replace(p)
    return '/covers/'+name

class Covers:
    def __init__(self,lib,root):
        self.lib=lib;self.root=Path(root);self.images=self.root/'images';self.images.mkdir(parents=True,exist_ok=True)
        self.path=self.root/'catalog.json';self.lock=threading.RLock();self.last_request=0
        try:self.data=json.loads(self.path.read_text())
        except (OSError,ValueError):self.data={}
        self.jobs=queue.Queue();self.pending=set()
        threading.Thread(target=self.worker,daemon=True).start()
    def save(self):write_private(self.path,self.data)
    def image(self,raw):return store_image(self.images,raw)
    def decorate(self,tracks,files):
        releases={}
        for t in tracks:releases.setdefault(t['release_id'],[]).append(t)
        with self.lock:
            for rid,items in releases.items():
                record=self.data.get(rid,{})
                for t in items:t['cover_url']=record.get('override') or record.get('local') or (record.get('automatic') if t.get('confirmed_musicbrainz_release') and record.get('confirmed_mbid')==t.get('confirmed_musicbrainz_release') else None) or ''
                signature=hashlib.sha256(json.dumps([(t['id'],t.get('confirmed_musicbrainz_release'),str(files.get(t['id'],'')),self.lib.cached.get(t.get('source_relative',''),{}).get('fingerprint')) for t in items],sort_keys=True).encode()).hexdigest()
                if not record.get('override') and rid not in self.pending and (record.get('signature')!=signature or (not record.get('local') and time.time()-record.get('checked',0)>7*86400)):
                    self.pending.add(rid);self.jobs.put((rid,[dict(t) for t in items],dict(files),signature))
    def publish(self,rid,record):
        with self.lock:self.data[rid]=record;self.save()
        with self.lib.lock:
            self.lib.catalog_revision=getattr(self.lib,'catalog_revision',0)+1
            for t in self.lib.tracks:
                if t.get('release_id')==rid:t['cover_url']=record.get('override') or record.get('local') or record.get('automatic') or ''
    def local(self,items,files):
        paths=[files[t['id']] for t in items if t['id'] in files]
        for p in paths:
            try:
                r=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-map','0:v:0','-frames:v','1','-f','image2pipe','-vcodec','mjpeg','pipe:1'],capture_output=True,timeout=8)
                if r.returncode==0 and r.stdout:return self.image(r.stdout),'embedded'
            except (OSError,ValueError,subprocess.SubprocessError):continue
        folders=[]
        for t in items:
            p=files.get(t['id'])
            if not p:continue
            for folder in (p.parent,p.parent.parent if re.match(r'^(cd|disc|disk)\s*\d+$',p.parent.name,re.I) else p.parent):
                if folder not in folders:folders.append(folder)
        for folder in folders:
            for name in ('cover.jpg','folder.jpg','Cover.jpg','Folder.jpg'):
                p=folder/name
                try:
                    if p.is_file() and not p.is_symlink() and p.stat().st_size<=8*1024*1024:return self.image(p.read_bytes()),'folder'
                except (OSError,ValueError,subprocess.SubprocessError):continue
        return None,None
    def fetch(self,url,binary=False):
        user_agent=self.lib.model.services.online_user_agent() if hasattr(self.lib,'model') else None
        if not user_agent:raise ValueError('Online artwork disabled: configure maintainer contact')
        delay=1.1-(time.monotonic()-self.last_request)
        if delay>0:time.sleep(delay)
        self.last_request=time.monotonic()
        if url.startswith('https://musicbrainz.org/') and hasattr(self.lib,'model'):return self.lib.model.services.fetch(url)
        req=urllib.request.Request(url,headers={'User-Agent':user_agent,'Accept':'application/json' if not binary else 'image/*'})
        with urllib.request.urlopen(req,timeout=12) as response:
            raw=response.read(8*1024*1024+1)
            if len(raw)>8*1024*1024:raise ValueError('Слишком большой ответ сервиса обложек')
        return raw if binary else json.loads(raw)
    @staticmethod
    def norm(value):return re.sub(r'\W+',' ',str(value).casefold()).strip()
    def online(self,items):
        if not hasattr(self.lib,'model') or not self.lib.model.services.online_user_agent():return []
        first=items[0];title=first['album'];artist=first['album_artist'];year=first.get('year','')
        def quoted(s):return '"'+re.sub(r'["\\]',' ',s)+'"'
        mbid=first.get('confirmed_musicbrainz_release','')
        if not mbid:return []
        if re.fullmatch(r'[a-fA-F0-9-]{36}',mbid):
            releases=[self.fetch('https://musicbrainz.org/ws/2/release/'+mbid+'?inc=artist-credits+recordings&fmt=json')]
        else:
            query='release:'+quoted(title)
            if artist!='Разные исполнители':query+=' AND artist:'+quoted(artist)
            data=self.fetch('https://musicbrainz.org/ws/2/release/?fmt=json&limit=5&query='+urllib.parse.quote(query));releases=data.get('releases',[])
        candidates=[]
        titles={self.norm(t['title']) for t in items}
        for release in releases[:5]:
            rid=release.get('id','')
            if not re.fullmatch(r'[a-f0-9-]{36}',rid):continue
            credit=''.join(c.get('name',c.get('artist',{}).get('name',''))+c.get('joinphrase','') for c in release.get('artist-credit',[]) if isinstance(c,dict))
            score=difflib.SequenceMatcher(None,self.norm(title),self.norm(release.get('title',''))).ratio()
            try:
                detail=release if release.get('media') and any(m.get('tracks') for m in release['media']) else self.fetch('https://musicbrainz.org/ws/2/release/'+rid+'?inc=recordings+artist-credits&fmt=json')
                other={self.norm(t.get('title','')) for m in detail.get('media',[]) for t in m.get('tracks',[])}
                overlap=len(titles&other)/max(len(titles),len(other),1)
                art=self.fetch('https://coverartarchive.org/release/'+rid)
                front=next((a for a in art.get('images',[]) if a.get('front')),None)
                if not front:continue
                url=front.get('thumbnails',{}).get('500') or front.get('image','')
                parsed=urllib.parse.urlsplit(url)
                if parsed.hostname not in ('archive.org','coverartarchive.org') and not (parsed.hostname or '').endswith('.archive.org'):continue
                url=urllib.parse.urlunsplit(('https',parsed.netloc,parsed.path,parsed.query,''))
                cover=self.image(self.fetch(url,True))
                same_artist=self.norm(credit)==self.norm(artist) or artist=='Разные исполнители' and self.norm(credit) in ('various artists','various')
                same_year=bool(year and str(detail.get('date',''))[:4]==year)
                exact=score==1 and same_artist and same_year and overlap>=.9
                candidates.append({'id':rid,'title':release.get('title',''),'artist':credit,'year':detail.get('date','')[:4],'track_match':round(overlap,3),'title_match':round(score,3),'cover_url':cover,'exact':exact})
            except Exception:continue
        return candidates
    def worker(self):
        while True:
            rid,items,files,signature=self.jobs.get()
            try:
                with self.lock:record=dict(self.data.get(rid,{}))
                local,kind=self.local(items,files)
                record.update(signature=signature,checked=time.time(),title=items[0]['album'],artist=items[0]['album_artist'],local=local,local_kind=kind,error=None,confirmed_mbid=items[0].get('confirmed_musicbrainz_release'))
                if not local and not record.get('skipped') and not record.get('override'):
                    try:
                        candidates=self.online(items);record['candidates']=candidates
                        exact=[c for c in candidates if c['exact']]
                        record['automatic']=exact[0]['cover_url'] if len(exact)==1 and len(candidates)==1 else None
                        record['status']='Релиз ещё не подтверждён; доступна ручная обложка' if not items[0].get('confirmed_musicbrainz_release') else 'Нужен выбор' if candidates and not record['automatic'] else 'Обложка найдена' if record['automatic'] else 'Совпадений нет'
                    except Exception:record.update(error='Сервис обложек недоступен; повтор через 7 дней',status='Не удалось выполнить поиск')
                with self.lock:
                    # Preserve manual decisions made while a network job was running.
                    current=self.data.get(rid,{})
                    for k in ('override','skipped'):
                        if k in current:record[k]=current[k]
                    if current.get('skipped'):record.update(candidates=[],automatic=None,status='Пропущено')
                    if current.get('override'):record['status']=current.get('status','Обложка выбрана')
                self.publish(rid,record)
            except Exception:
                pass
            finally:
                with self.lock:self.pending.discard(rid)
                self.jobs.task_done()
    def snapshot(self):
        with self.lock:return {'releases':[{'id':rid,**r} for rid,r in self.data.items()],'pending':len(self.pending)}
    def action(self,body):
        rid=body.get('id');op=body.get('action')
        if not isinstance(rid,str) or not re.fullmatch(r'[a-f0-9]{32}',rid):raise ValueError('Релиз не найден')
        with self.lib.lock:
            if not any(t.get('release_id')==rid for t in self.lib.tracks):raise ValueError('Релиз не найден')
        with self.lock:
            record=dict(self.data.get(rid,{}))
            if op=='apply':
                candidate=next((c for c in record.get('candidates',[]) if c['id']==body.get('candidate')),None)
                if not candidate:raise ValueError('Вариант не найден')
                record['override']=candidate['cover_url'];record['skipped']=False;record['status']='Обложка выбрана'
            elif op=='skip':record['skipped']=True;record['candidates']=[];record['automatic']=None;record['status']='Пропущено'
            elif op=='upload':
                try:raw=base64.b64decode(body.get('data',''),validate=True)
                except (ValueError,TypeError):raise ValueError('Некорректное изображение')
                record['override']=self.image(raw);record['skipped']=False;record['status']='Обложка выбрана вручную'
            else:raise ValueError('Неизвестная операция')
            self.publish(rid,record)
        return {'ok':True}

from autoart import Discovery

class Artwork(Discovery):
    """Private choices override read-only local artwork."""
    def __init__(self,root):
        self.images=Path(root)/'images'
        self.images.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.path=Path(root)/'choices.json'
        self.lock=threading.RLock()
        self.data=json.loads(self.path.read_text()) if self.path.is_file() else {}

        self.init_discovery()

    preview=staticmethod(jpeg)

    def save_image(self,raw):
        return Path(store_image(self.images,raw,local=True)).stem

    def snapshot(self,user):
        with self.lock:return self.resolved(user)

    def image_for(self,user,digest):
        if not re.fullmatch('[0-9a-f]{64}',digest):return None
        visible=self.snapshot(user)
        if not any(digest in visible[k].values() for k in ('album','folder','playlist')):return None
        path=self.images/(digest+'.jpg')
        return path if path.is_file() and not path.is_symlink() else None

    def update(self,server,user,admin,body):
        kind=body.get('kind');key=body.get('id');action=body.get('action')
        if not isinstance(key,str) or not key or len(key)>128:raise ValueError()
        if action=='lookup':
            if not admin:raise PermissionError()
            if kind!='album' or body.get('consent') is not True:raise ValueError()
            with server.library.lock:
                track=next((t for t in server.library.tracks if t.get('release_id')==key),None)
            if not track:raise ValueError()
            if body.get('missingOnly') is True:
                with self.lock:
                    if not self.idle.is_set():return {'state':'busy'}
                    if key in self.auto['album'] or key in self.data.get('album',{}):return {'state':'present'}
            return self.lookup(track,body.get('provider','musicbrainz'))
        if kind=='playlist':items=server.playlists.sync(user)['lists']
        elif admin and kind=='folder':items=server.filemanager.catalogue()['folders']
        elif admin and kind=='album':items=({'id':t.get('release_id')} for t in server.library.tracks)
        else:raise PermissionError()
        if not any(x['id']==key for x in items):raise ValueError()
        scope='playlist:'+user if kind=='playlist' else kind
        with self.lock:
            choices=dict(self.data.get(scope,{}))
            # Recheck under the same lock as the write, including simultaneous local discovery.
            if action=='upload' and kind=='album' and body.get('missingOnly') is True:
                if not self.idle.is_set():raise ValueError()
                if key in choices or key in self.auto['album']:
                    return {**self.resolved(user),'skipped':True}
            if action=='reset':choices.pop(key,None)
            elif action=='choose':
                digest=body.get('digest')
                if not isinstance(digest,str) or not self.image_for(user,digest):raise ValueError()
                choices[key]=digest
            elif action=='upload':
                raw=body.get('data')
                if not isinstance(raw,str) or len(raw)>2800000:raise ValueError()
                url=store_image(self.images,base64.b64decode(raw,validate=True))
                choices[key]=Path(url).stem
            else:raise ValueError()
            updated={**self.data,scope:choices}
            write_private(self.path,updated);self.data=updated
        with server.library.lock:server.library.catalog_revision+=1
        return self.snapshot(user)
