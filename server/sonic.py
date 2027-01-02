#!/usr/bin/env python3
"""Serve a mounted music library over HTTP. Put an HTTPS proxy in front for Sites."""
import argparse
import browser_trust
import getpass
import hashlib
import hmac
import json
import mimetypes
import os
from pathlib import Path
from typing import Any
import re
import secrets
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

EXTENSIONS = {'.mp3', '.m4a', '.aac', '.ogg', '.opus', '.flac', '.wav', '.webm'}
RANGE = re.compile(r'bytes=(\d*)-(\d*)\Z')


def write_private(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    with os.fdopen(os.open(temp, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600), 'w') as file:
        json.dump(value, file, ensure_ascii=False)
    temp.replace(path)


def derive(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def upgrade_metadata(track, relative):
    # Only the unedited v3 index is eligible. Never infer absence from a label alone.
    raw=track.get('raw_tags')
    if track.get('metadata_version')!=3 or not isinstance(raw,dict):
        return track
    from releases import release_folder
    rel=Path(relative)
    t=dict(track)
    if not any(raw.get(k) for k in ('artist','album_artist','albumartist')) and t.get('artist')=='Неизвестный исполнитель':
        t['artist']=''
    if not raw.get('title') and t.get('title')==rel.stem:
        t['title']=''
    fallback=release_folder(str(rel.parent)).rsplit('/',1)[-1] or 'Без альбома'
    if not raw.get('album') and t.get('album')==fallback:
        t['album']=''
    t['metadata_version']=4
    return t


BETA_POST=frozenset(('/logout','/change-password','/accounts','/personal','/favorites','/playlists','/stream-ticket'))


def sample_files(root):
    """Bound every dimension of the read-only preview; never walk the NAS."""
    from itertools import islice
    if not os.statvfs(root).f_flag & os.ST_RDONLY:
        raise PermissionError('Read-only mount required')
    remaining=12
    pending=[root]
    for _ in range(32):
        if not pending or not remaining:break
        folder=pending.pop()
        names=[]
        with os.scandir(folder) as entries:
            for e in islice(entries,128):
                if e.name.startswith('.') or e.is_symlink():continue
                if e.is_dir(follow_symlinks=False) and len(folder.relative_to(root).parts)<6:
                    pending.append(Path(e.path))
                elif Path(e.name).suffix.lower() in EXTENSIONS and e.is_file(follow_symlinks=False) and os.access(e.path,os.R_OK):
                    names.append(e.name);remaining-=1
                    if not remaining:break
        if names:yield folder,[],names


class BetaSources:
    def __init__(self,root,sample,full=False):
        self.full=full
        sources=[] if full else [dict(id='primary',name='Studio',path=str(root),enabled=True)]
        if sample:
            if not os.statvfs(sample).f_flag & os.ST_RDONLY:raise PermissionError('Read-only mount required')
            sources.append(dict(id='sample',name='NAS',path=str(sample),enabled=True))
        self.data={'sources':sources}

    def roots(self):
        return [(s,True,'') for s in self.data['sources']]


class Library:
    archive: Any
    sources: Any
    def __init__(self, root, users, origin, cache=None):
        self.root, self.users, self.origin = root, users, origin
        self.catalog_revision=0
        self.catalog_lock=threading.RLock()
        self.files = {}
        self.tracks = []
        self.status = {'count': 0, 'running': False, 'updated': None, 'error': None}
        self.lock = threading.Lock()
        self.sessions = {}
        self.trusted = {}
        self.tickets = {}
        self.attempts = {}
        self.probe = shutil.which('ffprobe')
        self.cache=Path(cache) if cache else None
        self.cached={};self.scan_again=False
        self.edits_path=self.cache.parent/'catalog-edits.json' if self.cache else None
        self.edits=json.loads(self.edits_path.read_text()) if self.edits_path and self.edits_path.exists() else {}
        if self.cache:
            try:
                saved=json.loads(self.cache.read_text())
                if saved.get('root')==str(self.root):
                    for relative,entry in saved.get('entries',{}).items():
                        rel=Path(relative)
                        if rel.is_absolute() or '..' in rel.parts or rel.suffix.lower() not in EXTENSIONS:continue
                        if str(entry['track'].get('source_relative',relative)).split('/')[0].casefold()=='audiobooks':continue
                        track=upgrade_metadata(entry['track'],entry['track'].get('source_relative',relative))
                        entry={**entry,'track':track};identifier=hashlib.sha256(relative.encode()).hexdigest()[:32]
                        if track.get('id')!=identifier and not track.get('source_id'):continue
                        self.cached[relative]=entry;self.tracks.append(track)
                        if not track.get('source_id') or track.get('source_id')=='primary':self.files[track['id']]=self.root/rel
                    self.status.update(count=len(self.tracks),updated=saved.get('updated'))
            except (OSError,ValueError,KeyError,TypeError):pass

    def scan(self,*,coalesce=False):
        with self.lock:
            if self.status['running']:
                if not coalesce:self.scan_again=True
                return
            self.status.update(running=True,error=None)
        threading.Thread(target=self.index,daemon=True).start()

    def index(self):
        # Requests received during a pass coalesce into a subsequent pass.
        with self.lock:self.status['running']=True
        while True:
            try:self.index_pass()
            except Exception:
                with self.lock:self.status['error']='Не удалось обновить индекс; предыдущий каталог сохранён'
            with self.lock:
                if self.scan_again:self.scan_again=False;continue
                self.status['running']=False
                return

    def refresh_cards(self):
        # Called under catalog_lock, without rescanning the NAS or changing track IDs.
        from releases import enrich
        raw=[entry['track'] for entry in self.cached.values()]
        if {t['id'] for t in raw}!={t['id'] for t in self.tracks}:
            raise ValueError('Index not ready')
        cards=enrich([{**t,**self.edits.get(t['id'],{})} for t in raw])
        model=getattr(self,'model')
        model.decorate(cards)
        cards.sort(key=lambda t:(t['album_artist'].casefold(),t['album'].casefold(),t.get('disc',0),t['track'],t['title'].casefold()))
        with self.lock:
            self.tracks=cards;self.catalog_revision+=1
        if hasattr(self,'artwork'):self.artwork.discover(self)

    def allowed_audio(self,path):
        if hasattr(self,'archive') and not self.archive.available():return False
        if path.is_symlink():return False
        resolved=path.resolve()
        if resolved!=path:return False
        shelf=getattr(self,'shelf',None)
        if shelf and resolved in getattr(shelf,'extra_files',{}):
            return shelf.source_ok(shelf.extra_files[resolved])
        if shelf and resolved.is_relative_to(shelf.root):
            with shelf.lock:return resolved in shelf.files.values()
        if hasattr(self,'sources'):
            return any(ok and resolved.is_relative_to(Path(source['path'])) for source,ok,_ in self.sources.roots())
        return resolved.is_relative_to(self.root)

    def index_pass(self):
        with self.catalog_lock:self._index_pass()

    def _index_pass(self):
        from releases import enrich
        files,tracks,cache={},{},{}
        failures=[]
        roots: Any=self.sources.roots() if hasattr(self,'sources') else [({'id':'primary','path':str(self.root),'enabled':True},self.root.is_dir(),'Каталог недоступен')]
        for source,available,reason in roots:
            if not source.get('enabled',True):continue
            if getattr(getattr(self,'sources',None),'full',False) and not os.statvfs(source['path']).f_flag & os.ST_RDONLY:
                raise PermissionError('Read-only mount required')
            root=Path(source['path']);sid=source['id'];prefix='' if sid=='primary' else '@'+sid+'/'
            if hasattr(self,'archive') and not self.archive.available():available=False;reason='Archive unavailable'
            if not available:
                failures.append(reason)
                # Keep offline metadata/IDs, but never publish paths into an empty mount.
                for relative,entry in self.cached.items():
                    if entry['track'].get('source_id','primary')==sid and not entry['track'].get('source_relative','').casefold().startswith('audiobooks/'):
                        t=dict(entry['track']);t['available']=False;tracks[t['id']]=t;cache[relative]=entry
                continue
            errors=[]
            folders=sample_files(root) if sid=='sample' and not getattr(getattr(self,'sources',None),'full',False) else os.walk(root,onerror=errors.append)
            for folder,dirs,names in folders:
                dirs[:]=[name for name in dirs if not (Path(folder)==root and name.casefold()=='audiobooks') and not name.startswith(('.sonic-delete-','.sonic-restore-')) and name!='.sonic-archive-trash' and not Path(folder,name).is_symlink()]
                for name in names:
                    path=Path(folder,name)
                    if path.suffix.lower() not in EXTENSIONS or path.is_symlink():continue
                    try:
                        resolved=path.resolve()
                        if not resolved.is_relative_to(root) or not resolved.is_file():continue
                        relative=resolved.relative_to(root).as_posix();key=prefix+relative;st=resolved.stat()
                        fingerprint=[st.st_size,st.st_mtime_ns]
                        identifier=hashlib.sha256(key.encode()).hexdigest()[:32]
                        old=self.cached.get(key)
                        t=dict(old['track']) if old and 'rate' in old['track'] and old.get('fingerprint')==fingerprint and old['track'].get('metadata_version')==4 else self.metadata(resolved,relative,identifier)
                        t.setdefault('metadata_version',4)
                        t.update(source_id=sid,source_name=source.get('name','Основная библиотека'),source_relative=relative,available=True)
                        if sid!='primary':t['folder']=(Path(prefix)/Path(relative).parent).as_posix()
                        tracks[identifier]=t;files[identifier]=resolved;cache[key]={'fingerprint':fingerprint if t.get('duration',0)>0 else None,'track':dict(t)}
                    except OSError as e:errors.append(e)
            if errors:
                failures.append('Часть источника недоступна')
                for relative,entry in self.cached.items():
                    if entry['track'].get('source_id','primary')==sid and entry['track']['id'] not in tracks and not entry['track'].get('source_relative','').casefold().startswith('audiobooks/'):
                        t=dict(entry['track']);t['available']=False;tracks[t['id']]=t;cache[relative]=entry
        if getattr(getattr(self,'sources',None),'full',False) and (failures or not tracks) and self.tracks:
            raise OSError('Incomplete read-only source')
        # Never bake review decisions into the raw index: undo must work after restart.
        ordered=enrich([{**t,**self.edits.get(t['id'],{})} for t in tracks.values()])
        if hasattr(self,'model'):self.model.decorate(ordered)
        if hasattr(self,'covers'):self.covers.decorate(ordered,files)
        ordered.sort(key=lambda t:(t['album_artist'].casefold(),t['album'].casefold(),t.get('disc',0),t['track'],t['title'].casefold()))
        updated=time.time()
        with self.lock:
            self.tracks,self.files=ordered,files;self.cached=cache;self.catalog_revision+=1
            self.status.update(count=len(ordered),updated=updated,error='; '.join(dict.fromkeys(failures)) or None)
        if hasattr(self,'artwork'):self.artwork.discover(self)
        if self.cache:
            try:write_private(self.cache,{'root':str(self.root),'updated':updated,'entries':cache})
            except OSError:
                with self.lock:self.status['error']='Каталог обновлён, но не удалось сохранить кеш индекса'

    @staticmethod
    def scan_error(error):
        raise error

    def metadata(self, path, relative, identifier):
        metadata, stream = {}, {}
        if self.probe:
            try:
                result = subprocess.run([
                    self.probe, '-v', 'error', '-protocol_whitelist', 'file', '-select_streams', 'a:0',
                    '-show_entries', 'format=duration,bit_rate:format_tags:stream=codec_name,sample_rate,channels,bits_per_sample,bits_per_raw_sample,bit_rate:stream_tags',
                    '-of', 'json', str(path)
                ], capture_output=True, check=True, timeout=5)
                info = json.loads(result.stdout)
                metadata = info.get('format', {})
                stream = (info.get('streams') or [{}])[0]
            except (subprocess.SubprocessError, ValueError, OSError):
                pass
        tags = {k.lower(): v for block in (stream,metadata) for k,v in block.get('tags',{}).items()}
        def number_field(*values):
            for v in values:
                if re.fullmatch(r'[1-9][0-9]{0,9}',str(v)):return int(v)
            return 0
        number = tags.get('track', '').split('/')[0].strip()
        duration = metadata.get('duration', '0')
        try:
            duration = min(1e8, max(0, float(duration)))
        except (TypeError, ValueError):
            duration = 0
        return dict(
            id=identifier, title=tags.get('title') or '',
            artist=tags.get('artist') or tags.get('album_artist') or tags.get('albumartist') or '',
            albumartist=tags.get('albumartist') or tags.get('album_artist') or '',
            compilation=str(tags.get('compilation',tags.get('cpil',''))).lower() in ('1','true','yes'),
            musicbrainz_release=tags.get('musicbrainz_albumid') or tags.get('musicbrainz release id') or '',
            disc=int(str(tags.get('disc',tags.get('discnumber','0'))).split('/')[0]) if ('disc' in tags or 'discnumber' in tags) and str(tags.get('disc',tags.get('discnumber','0'))).split('/')[0].isdigit() else (int(__import__('releases').DISC.match(path.parent.name).group(1)) if __import__('releases').DISC.match(path.parent.name) else 0),
            metadata_version=4,
            raw_tags=tags, codec=stream.get('codec_name',''), rate=number_field(stream.get('sample_rate')),
            bits=number_field(stream.get('bits_per_raw_sample'),stream.get('bits_per_sample')),
            channels=number_field(stream.get('channels')), bitrate=number_field(stream.get('bit_rate'),metadata.get('bit_rate')),
            artist_mbids=[m.strip() for m in re.split(r"[;/]",tags.get("musicbrainz_artistid", "")) if m.strip()],
            album=tags.get('album') or '', genre=tags.get('genre', ''),
            year=tags.get('date', '')[:4], folder=str(Path(relative).parent),
            track=int(number) if re.fullmatch(r'\d{1,6}', number) else 0, duration=duration,
        )

    def login(self, ip, login, password):
        now = time.monotonic()
        with self.lock:
            self.attempts = {k: v for k, v in self.attempts.items() if v[1] > now}
            count, until = self.attempts.get(ip, (0, now + 60))
            if count >= 20:
                return 429, None
            self.attempts[ip] = (count + 1, until)
        record = self.users.get(login, {'salt': '00' * 16, 'hash': '00' * 64})
        hashed = derive(password, record['salt'])
        if login not in self.users or record.get('disabled') or not hmac.compare_digest(record['hash'], hashed):
            return 401, None
        token = secrets.token_urlsafe(32)
        with self.lock:
            if self.users.get(login) != record or record.get('disabled'):
                return 401, None
            self.sessions = {k: v for k, v in self.sessions.items() if v[1] > now}
            self.sessions[token] = (login, now + 12 * 3600)
        return 200, token


class Handler(BaseHTTPRequestHandler):
    server: Any
    # Avoid recording stream tickets, tokens or filesystem paths in request logs.
    def log_message(self, *_):
        pass

    @property
    def lib(self):
        return self.server.library

    def origin_allowed(self):
        return self.headers.get('Origin') in (None, self.lib.origin, f'http://{self.headers.get("Host")}', f'https://{self.headers.get("Host")}')

    def end_headers(self):
        if self.headers.get('Origin') == self.lib.origin and self.lib.origin:
            self.send_header('Access-Control-Allow-Origin', self.lib.origin)
            self.send_header('Vary', 'Origin')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; worker-src 'none'")
        super().end_headers()

    def respond(self, status, data, cookie=None):
        content = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        try:
            self.end_headers()
            if self.command != 'HEAD':self.wfile.write(content)
        except (BrokenPipeError,ConnectionResetError):
            self.close_connection=True  # client navigated away before the response


    def do_OPTIONS(self):
        if not self.origin_allowed():
            return self.respond(403, {'error': 'Источник запроса не разрешён'})
        self.send_response(204)
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Authorization, Content-Type')
        self.end_headers()

    def do_POST(self):
        if self.path.startswith('/api/v1/'):
            from api_v1 import dispatch
            return dispatch(self)
        if not self.origin_allowed():
            return self.respond(403, {'error': 'Источник запроса не разрешён'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 <= size <= 3000000:
                return self.respond(413, {'error': 'Запрос слишком большой'})
            data = json.loads(self.rfile.read(size)) if size else {}
            if not isinstance(data, dict):
                raise ValueError()
        except (ValueError, UnicodeError):
            return self.respond(400, {'error': 'Некорректный JSON'})
        if self.path == '/login/resume':
            return self.respond(*browser_trust.resume(self, data.get('browser')))
        if self.path == '/login':
            end = None
            if 'browser' in data:
                if not browser_trust.allowed(self):
                    return self.respond(403, {})
                if not browser_trust.valid_browser(data['browser']):
                    return self.respond(400, {})
                try:
                    end = browser_trust.next_six(data.get('timezone'), time.time())
                except ValueError:
                    return self.respond(400, {})
            login, password = data.get('login'), data.get('password')
            if not isinstance(login, str) or not isinstance(password, str) or len(password) > 256:
                return self.respond(400, {'error': 'Введите логин и пароль'})
            status, token = self.lib.login(self.client_address[0], login, password)
            if token:
                return self.respond(*browser_trust.issue(self, token, data.get('browser'), end))
            return self.respond(status, {
                'error': 'Слишком много попыток. Подождите минуту.' if status == 429 else 'Неверный логин или пароль'
            })
        token = self.authorize()
        if not token:
            return self.respond(401, {'error': 'Требуется вход'})
        login=self.lib.sessions[token][0]
        installed=getattr(self.server,'installed',False)
        from accounts import network_allowed
        if self.path in ('/device-player','/arylic') and not network_allowed(self.lib.users[login]):return self.respond(403,{})
        if self.path=='/ha-access' and installed:
            from api_v1 import manage
            with self.server.accounts.lock:
                if token not in self.lib.sessions or self.lib.users[login].get('role')!='admin':return self.respond(403,{})
                try:return self.respond(200,manage(self.server,self.lib.users[login],data))
                except (ValueError,TypeError,KeyError,OSError):return self.respond(400,{'error':'Home Assistant: check account and permissions'})
        refresh_nas=self.path=='/scan' and (installed or getattr(self.lib.sources,'full',False))
        if installed and self.path=='/arylic' and self.server.arylic:refresh_nas=True
        local_review=self.path=='/catalog-review' and data.get('action') in (
            'merge','keep','rename','batch','undo','credit','confirm-release','folder-label','track-label')
        writer=getattr(self.server,'intake',None)
        managed=writer and (self.path=='/import' or (self.path=='/files' and self.server.filemanager.trash_enabled and data.get('action') in ('trash','restore','purge','move')) or (self.path=='/downloads' and (self.server.downloads.c.get('beta_isolated') or self.server.downloads.c.get('shared'))))
        if not (installed and self.path in ('/archive','/artwork')) and not managed and self.path not in BETA_POST and self.path not in ('/books',) and not local_review and not refresh_nas and not (getattr(self.server,'renderers',False) and self.path in ('/devices','/device-player')):
            return self.respond(403,{'error':'Read only'})
        if self.path=='/change-password':
            password=data.get('password')
            if not isinstance(password,str) or not 12<=len(password)<=256:return self.respond(400,{'error':'Password must be 12–256 characters'})
            with self.server.accounts.lock:
                import copy
                if token not in self.lib.sessions:return self.respond(401,{'error':'Authentication required'})
                current=self.lib.users[login]
                if hmac.compare_digest(derive(password,current['salt']),current['hash']):return self.respond(400,{'error':'Выберите другой пароль'})
                records=copy.deepcopy(self.lib.users);salt=secrets.token_hex(16)
                records[login].update(salt=salt,hash=derive(password,salt),must_change=False)
                write_private(self.server.accounts.path,records)
                if login=='admin':(self.server.accounts.path.parent/'initial-password').unlink(missing_ok=True)
                with self.lib.lock:
                    self.lib.users=records
                    self.lib.sessions={k:v for k,v in self.lib.sessions.items() if v[0]!=login}
            return self.respond(200,{'ok':True})
        if self.lib.users[login].get('must_change') and self.path!='/logout':return self.respond(403,{'error':'Password change required','must_change':True})
        if self.path=='/artwork' and installed:
            user=self.server.accounts.identity(login)
            admin=self.lib.users[login].get('role')=='admin'
            if not admin and (data.get('kind')!='playlist' or data.get('action')=='lookup'):return self.respond(403,{})
            if data.get('action') in ('rescan','status'):
                if not admin:return self.respond(403,{})
                art=self.server.artwork
                if data['action']=='rescan' and art.idle.is_set():art.discover(self.lib,recheck=True)
                return self.respond(200,art.snapshot(user))
            try:return self.respond(200,self.server.artwork.update(self.server,user,admin,data))
            except (ValueError,OSError,subprocess.SubprocessError):return self.respond(400,{})
        if self.path=='/archive' and installed:
            if self.lib.users[login].get('role')!='admin':return self.respond(403,{})
            if self.server.archive.docker and data.get('action') in ('storage-plan','storage-check'):
                from storage_plan import action
                try:return self.respond(200,action(self.server,data))
                except (ValueError,TypeError,OSError,KeyError):return self.respond(400,{})
            if data.get('action')=='location-files' and self.server.archive.docker:
                from storage import location_files
                try:return self.respond(200,location_files(self.server,data))
                except (OSError,ValueError,TypeError,KeyError,StopIteration,RuntimeError):return self.respond(400,{})
            if data.get('action')=='apply' and self.server.archive.docker:
                if any(not j.get('done') for m in [self.server.filemanager,*getattr(self.server,'location_managers',{}).values()] for j in list(getattr(m,'jobs',{}).values())) or getattr(self.server.downloads,'importing',None):return self.respond(409,{})
                if self.lib.status.get('running') or getattr(self.server.intake,'sessions',None):return self.respond(409,{})
                pending=self.server.archive.read()
                if pending:
                    try:self.server.archive.action(dict(pending,action='check'))
                    except (OSError,ValueError,TypeError,KeyError,StopIteration,RuntimeError):return self.respond(409,{})
                self.server.reapply=True
                threading.Timer(0.7,self.server.shutdown).start()
                return self.respond(200,{'ok':True})
            try:return self.respond(200,self.server.archive.action(data))
            except (OSError,ValueError,TypeError,KeyError,StopIteration,RuntimeError):return self.respond(400,{})
        from storage import allowed
        actor=self.lib.users[login]
        if self.path in ('/import','/files','/downloads') and hasattr(self.server,'storage_flags') and not self.server.archive.available():return self.respond(503,{})
        if self.path=='/import':
            if not allowed(self.server,actor,'upload'):return self.respond(403,{'error':'Admin required'})
            if not writer:return self.respond(403,{})
            try:
                if data.get('action')=='begin' and installed:
                    from routing9 import choose
                    data=choose(self.server.archive,data,actor.get('role')=='admin')
                return self.respond(200,writer.request(self.server.accounts.identity(login),data))
            except Exception:return self.respond(400,{'error':'Import refused'})
        if self.path=='/books':
            if data.get('action')=='scan':
                if self.lib.users[login].get('role')!='admin':return self.respond(403,{'error':'Admin required'})
                self.server.books.scan();return self.respond(202,{'ok':True})
            try:return self.respond(200,self.server.books.snapshot(self.server.accounts.identity(login),data))
            except (ValueError,OSError):return self.respond(400,{'error':'Bookmark unavailable'})
        if self.path=='/catalog-review':
            login=self.lib.sessions[token][0]
            if self.lib.users[login].get('role')!='admin':return self.respond(403,{'error':'Требуется администратор'})
            try:
                with self.lib.catalog_lock:
                    if self.lib.status['running'] or not self.lib.tracks or len(self.lib.cached)!=len(self.lib.tracks):
                        return self.respond(409,{'error':'Index not ready'})
                    result=self.lib.model.action(data,login)
                return self.respond(200,result)
            except (ValueError,OSError) as e:return self.respond(400,{'error':str(e) if isinstance(e,ValueError) else 'Не удалось сохранить решение каталога'})
        if self.path=='/catalog-edits':
            if self.lib.users[self.lib.sessions[token][0]].get('role')!='admin':return self.respond(403,{'error':'Требуется администратор'})
            try:
                changes=data.get('changes')
                if not isinstance(changes,list) or len(changes)>1000:raise ValueError('Некорректные изменения')
                with self.lib.lock:
                    edited=dict(self.lib.edits)
                    for change in changes:
                        if not isinstance(change,dict) or change.get('id') not in self.lib.files:raise ValueError('Трек не найден')
                        values={k:v for k,v in change.items() if k in ('title','artist','album','genre','albumartist','year')}
                        if any(not isinstance(v,str) or len(v)>500 for v in values.values()):raise ValueError('Некорректные теги')
                        edited[change['id']]={**values,**edited.get(change['id'],{})} if data.get('migration') else {**edited.get(change['id'],{}),**values}
                    write_private(self.lib.edits_path,edited);self.lib.edits=edited
                self.lib.scan();return self.respond(200,{'ok':True})
            except (ValueError,OSError) as e:return self.respond(400,{'error':str(e) if isinstance(e,ValueError) else 'Не удалось сохранить правки'})
        if self.path in ('/accounts','/sources','/covers','/personal'):
            login=self.lib.sessions[token][0]
            if self.path!='/personal' and self.lib.users[login].get('role')!='admin':return self.respond(403,{'error':'Требуется администратор'})
            try:
                if self.path=='/accounts':result=self.server.accounts.action(data,login)
                elif self.path=='/sources':result=self.lib.sources.action(data)
                elif self.path=='/covers':result=self.lib.covers.action(data)
                else:result=self.server.accounts.personal(login,data)
                return self.respond(200,result)
            except (ValueError,OSError) as e:return self.respond(400,{'error':str(e) if isinstance(e,ValueError) else 'Не удалось сохранить изменения'})
        if self.path == '/favorites':
            try:return self.respond(200,self.server.favorites.sync(self.server.accounts.identity(self.lib.sessions[token][0]),data))
            except ValueError as e:return self.respond(400,{'error':str(e)})
        if self.path == '/files':
            if data.get('action')=='move':
                if actor.get('role')!='admin' or not all(allowed(self.server,actor,k) for k in ('trash','upload')):return self.respond(403,{})
            elif not allowed(self.server,actor,data.get('action')):return self.respond(403,{'error':'Требуется администратор'})
            if not self.server.filemanager:return self.respond(503,{'error':'Безопасная корзина не настроена'})
            try:return self.respond(202,self.server.filemanager.submit(data))
            except ValueError as e:return self.respond(400,{'error':str(e)})
        if self.path in ('/devices','/device-player'):
            if self.path == '/devices':
                if self.lib.users[self.lib.sessions[token][0]].get('role')!='admin':return self.respond(403,{'error':'Требуется администратор'})
                try:return self.respond(200,self.server.devices.action(data))
                except ValueError as e:return self.respond(400,{'error':str(e)})
            try:return self.respond(200,self.server.devices.player(data.get('device')).action(data))
            except Exception as e:return self.respond(400,{'error':str(e) if isinstance(e,ValueError) else 'Устройство недоступно'})
        if self.path == '/playlists':
            from playlists import Conflict
            try: return self.respond(200,self.server.playlists.sync(self.server.accounts.identity(self.lib.sessions[token][0]),data))
            except Conflict as e: return self.respond(409,{'error':str(e)})
            except ValueError as e: return self.respond(400,{'error':str(e)})
        if self.path == '/arylic':
            if not self.server.arylic: return self.respond(503, {'error':'Arylic не настроен'})
            try: return self.respond(200, self.server.arylic.action(data))
            except Exception as e: return self.respond(400, {'error':str(e) if isinstance(e,ValueError) else 'Arylic недоступен'})
        if self.path == '/downloads':
            if hasattr(self.server,'storage_flags'):
                if not allowed(self.server,actor,'torrent' if data.get('action')=='add' else 'manage'):return self.respond(403,{})
                try:return self.respond(200,self.server.downloads.perform(actor,data))
                except Exception:return self.respond(400,{'error':'Transmission'})
            if self.lib.users[self.lib.sessions[token][0]].get('role') != 'admin':
                return self.respond(403, {'error': 'Требуется администратор'})
            try:
                return self.respond(200, self.server.downloads.action(data))
            except Exception as e:
                return self.respond(400, {'error': str(e) if isinstance(e, ValueError) else 'Ошибка RPC или хранилища'})
        if self.path == '/logout':
            with self.lib.lock:
                self.lib.sessions.pop(token, None)
                trusted = any(v[0] == token for v in self.lib.trusted.values())
                self.lib.trusted = {k: v for k, v in self.lib.trusted.items() if v[0] != token}
            return self.respond(200, {'ok': True}, browser_trust.cookie(self) if trusted else None)
        if self.path == '/scan':
            if self.lib.users[self.lib.sessions[token][0]].get('role')!='admin':return self.respond(403,{'error':'Требуется администратор'})
            if data:return self.respond(400,{'error':'No parameters expected'})
            self.lib.scan(coalesce=True)
            return self.respond(202, {'ok': True})
        if self.path == '/stream-ticket':
            track_id = data.get('id')
            now = time.monotonic()
            with self.lib.lock:
                path = self.server.playback.files.get(track_id) if isinstance(track_id, str) else None
                if path:
                    ticket = secrets.token_urlsafe(32)
                    self.lib.tickets = {k: v for k, v in self.lib.tickets.items() if v[1] > now}
                    self.lib.tickets[ticket] = (path, now + (86400 if str(track_id).startswith('b-') else 3600), token)
            if path:
                return self.respond(200, {'path': '/stream?t=' + ticket})
            return self.respond(404, {'error': 'Трек не найден'})
        return self.respond(404, {'error': 'Запрос не найден'})

    def authorize(self):
        header = self.headers.get('Authorization', '')
        if not header.startswith('Bearer '):
            return None
        token = header[7:]
        with self.lib.lock:
            entry = self.lib.sessions.get(token)
        return token if entry and entry[1] > time.monotonic() and not self.lib.users.get(entry[0],{}).get('disabled') else None

    def do_HEAD(self):
        if self.path.startswith('/api/v1/'):
            from api_v1 import dispatch
            return dispatch(self)
        if urlsplit(self.path).path.startswith('/mobile/v1/stream/'):return self.do_GET()
        if urlsplit(self.path).path not in ('/arylic/audio','/device-audio'): return self.respond(405, {'error':'Метод не разрешён'})
        return self.do_GET()

    def do_GET(self):
        if self.path.startswith('/api/v1/'):
            from api_v1 import dispatch
            return dispatch(self)
        url = urlsplit(self.path)
        if os.getenv('SONIC_DOCKER')=='1':
            if url.path=='/setup-status':
                first=Path('/state/initial-password').is_file() and bool(self.lib.users.get('admin',{}).get('must_change'))
                return self.respond(200,dict(first=first,command=os.getenv('SONIC_BOOTSTRAP_CMD','docker compose exec -T web cat /state/initial-password') if first else ''))
            if url.path=='/ha-component.zip':
                raw=Path('/app/sonic-archive-ha-0.2.7.zip').read_bytes()
                self.send_response(200);self.send_header('Content-Type','application/zip');self.send_header('Content-Disposition','attachment; filename="sonic-archive-ha-0.2.7.zip"');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw);return
        if (url.path=='/device-player'  and not getattr(self.server,'renderers',False)) or url.path in ('/sources','/covers') or (not getattr(self.server,'installed',False) and url.path in ('/arylic','/arylic/audio','/device-audio')) or (url.path in ('/trash','/file-jobs') and not getattr(self.server,'intake',None)) or url.path.startswith('/covers/'):
            return self.respond(403,{'error':'Read only'})
        restricted=self.authorize()
        if restricted and url.path in ('/devices','/device-player','/arylic'):
            from accounts import network_allowed
            if not network_allowed(self.lib.users[self.lib.sessions[restricted][0]]):
                if url.path=='/devices':return self.respond(200,dict(enabled=False,saved=[],found=[],errors=[],arylic_configured=False))
                return self.respond(403,{})
        if restricted and self.lib.users[self.lib.sessions[restricted][0]].get('must_change') and url.path not in ('/','/index.html','/app.js','/style.css','/translations.js'):
            return self.respond(403,{'error':'Password change required','must_change':True})
        if url.path.startswith('/mobile/v1/') and os.getenv('SONIC_DOCKER')=='1':
            if not restricted or not self.origin_allowed():return self.respond(401,{})
            with self.lib.lock:
                current=self.lib.sessions.get(restricted)
                if not current:return self.respond(401,{})
                user=self.lib.users.get(current[0],{})
                if user.get('disabled') or user.get('must_change'):return self.respond(403,{})
                if url.path=='/mobile/v1/capabilities':
                    return self.respond(200,dict(version=1,role=user.get('role','user'),permissions=user.get('permissions',[]),admin=user.get('role')=='admin',range=True,session='web',endpoints=dict(profile='/me',catalog='/catalog',folders='/file-catalog',books='/books',downloads='/downloads',playlists='/playlists',favorites='/favorites',stream='/mobile/v1/stream/{id}')))
                if not url.path.startswith('/mobile/v1/stream/') or url.query:return self.respond(404,{})
                path=self.server.playback.files.get(url.path.split('/mobile/v1/stream/',1)[1])
            if not path or not self.lib.allowed_audio(path):return self.respond(404,{})
            return self.send_file(path,private=True)
        if url.path.startswith('/artwork/') and getattr(self.server,'installed',False):
            if not restricted or not self.origin_allowed():return self.respond(401,{})
            user=self.server.accounts.identity(self.lib.sessions[restricted][0])
            image=self.server.artwork.image_for(user,url.path[len('/artwork/'):])
            return self.send_file(image,private=True) if image else self.respond(404,{})
        if url.path=='/archive' and getattr(self.server,'installed',False):
            if not restricted or not self.origin_allowed() or self.lib.users[self.lib.sessions[restricted][0]].get('role')!='admin':return self.respond(403,{})
            return self.respond(200,self.server.archive.snapshot())
        if url.path=='/books':
            if not restricted or not self.origin_allowed():return self.respond(401,{'error':'Authentication required'})
            return self.respond(200,self.server.books.snapshot(self.server.accounts.identity(self.lib.sessions[restricted][0])))
        if url.path=='/meter':
            if not restricted or not self.origin_allowed():return self.respond(401,{'error':'Authentication required'})
            import meter
            return self.respond(*meter.read(self.server.playback,parse_qs(url.query)))
        if re.fullmatch(r'/covers/[a-f0-9]{64}\.jpg',url.path):
            return self.send_file(self.lib.covers.images/url.path.rsplit('/',1)[1])
        if url.path=='/catalog-review':
            token=self.authorize()
            if not self.origin_allowed() or not token:return self.respond(401,{'error':'Требуется вход'})
            if self.lib.users[self.lib.sessions[token][0]].get('role')!='admin':return self.respond(403,{'error':'Требуется администратор'})
            return self.respond(200,self.lib.model.preview())
        if url.path in ('/accounts','/sources','/covers','/personal','/me'):
            token=self.authorize()
            if not self.origin_allowed() or not token:return self.respond(401,{'error':'Требуется вход'})
            login=self.lib.sessions[token][0];r=self.lib.users[login]
            if url.path=='/me':return self.respond(200,{'id':r['id'],'login':login,'name':r.get('name',login),'role':r.get('role','user'),'permissions':r.get('permissions',[])})
            if url.path!='/personal' and r.get('role')!='admin':return self.respond(403,{'error':'Требуется администратор'})
            try:
                if url.path=='/accounts':result=self.server.accounts.snapshot()
                elif url.path=='/sources':result=self.lib.sources.snapshot()
                elif url.path=='/covers':result=self.lib.covers.snapshot()
                else:result=self.server.accounts.personal(login)
                return self.respond(200,result)
            except (OSError,ValueError):return self.respond(503,{'error':'Хранилище недоступно'})
        if url.path == '/favorites':
            token=self.authorize()
            if not self.origin_allowed() or not token:return self.respond(401,{'error':'Требуется вход'})
            return self.respond(200,self.server.favorites.sync(self.server.accounts.identity(self.lib.sessions[token][0])))
        if url.path in ('/file-catalog','/trash','/file-jobs'):
            token=self.authorize()
            if not self.origin_allowed() or not token:return self.respond(401,{'error':'Требуется вход'})
            admin=self.lib.users[self.lib.sessions[token][0]].get('role')=='admin'
            from storage import allowed
            rights=[k for k in ('trash','restore','purge') if allowed(self.server,self.lib.users[self.lib.sessions[token][0]],k)]
            if url.path!='/file-catalog' and not rights:return self.respond(403,{'error':'Требуется администратор'})
            if not self.server.filemanager:return self.respond(503,{'error':'Управление файлами не настроено'})
            if url.path=='/file-catalog':return self.respond(200,{**self.server.filemanager.catalogue(),'torrent_dir':getattr(self.server.filemanager,'reserved',None),'rights':rights,'admin':bool(rights) and not self.server.filemanager.c.get('read_only'), 'read_only':bool(self.server.filemanager.c.get('read_only'))})
            if self.server.filemanager.c.get('read_only'):return self.respond(503,{'error':'Read-only library: file management is not configured'})
            if url.path=='/trash':
                try:return self.respond(200,{'items':self.server.filemanager.list_trash(),'rights':rights})
                except (OSError,ValueError):return self.respond(400,{'error':'Безопасная корзина недоступна'})
            with self.server.filemanager.lock:return self.respond(200,self.server.filemanager.jobs.get(parse_qs(url.query).get('id',[''])[0],{'error':'Задание не найдено'}))
        if url.path in ('/devices','/device-player'):
            if not self.origin_allowed() or not self.authorize():return self.respond(401,{'error':'Требуется вход'})
            if url.path=='/devices':
                snapshot=self.server.devices.snapshot()
                if self.lib.users[self.lib.sessions[self.authorize()][0]].get('role')!='admin':
                    snapshot.update(found=[],errors=[],saved=[{k:d[k] for k in ('id','name','type','available')} for d in snapshot['saved']])
                return self.respond(200,{**snapshot,'enabled':getattr(self.server,'renderers',False),'arylic_configured':bool(getattr(self.server,'arylic',None))})
            try:return self.respond(200,self.server.devices.player(parse_qs(url.query).get('device',[''])[0]).snapshot())
            except Exception as e:return self.respond(400,{'error':str(e) if isinstance(e,ValueError) else 'Устройство недоступно'})
        if url.path == '/playlists':
            token=self.authorize()
            if not self.origin_allowed() or not token:return self.respond(401,{'error':'Требуется вход'})
            return self.respond(200,self.server.playlists.sync(self.server.accounts.identity(self.lib.sessions[token][0])))
        if url.path == '/arylic':
            if not self.origin_allowed() or not self.authorize(): return self.respond(401, {'error':'Требуется вход'})
            if not self.server.arylic: return self.respond(503, {'error':'Arylic не настроен'})
            return self.respond(200, self.server.arylic.snapshot())
        if url.path in ('/arylic/audio','/device-audio'):
            player=self.server.arylic if url.path=='/arylic/audio' else None
            ticket=parse_qs(url.query).get('t',[''])[0]
            path=player.audio(ticket,self.client_address[0]) if player else None
            if not path and url.path=='/device-audio' and self.server.renderers:
                from lan_bridge import origin
                path,player=self.server.devices.audio(ticket,origin(self.headers,self.path,self.client_address[0]))
            if not path or not player: return self.respond(403, {'error':'Ссылка недоступна'})
            with player.lock:
                if ticket not in player.tickets:return self.respond(403,{'error':'Ссылка недоступна'})
                identifier=player.tickets[ticket]['id']
                player.requests.setdefault(identifier,[]).append({'at':time.time(),'range':self.headers.get('Range'),'method':self.command,'ip':self.client_address[0]})
                player.requests[identifier]=player.requests[identifier][-100:]
                if hasattr(player,'event'):
                    seq=player.seq;started=player.started
                    def report(code,**timings):
                        if code=='first_chunk':
                            player.event('first_chunk',request_seq=seq,
                                         since_load_ms=round((time.monotonic()-started)*1000),**timings)
                            return
                        player.event('stream',request_seq=seq,code=code,head=self.command=='HEAD',
                                     partial=bool(self.headers.get('Range')))
                    self.stream_report=report
                entry=player.tickets[ticket]
            if entry.get('visual'):
                import tv
                return tv.serve(self,path,player,ticket,entry)
            return self.send_file(path, private=True)
        if url.path == '/stream':
            ticket = parse_qs(url.query).get('t', [''])[0]
            now = time.monotonic()
            with self.lib.lock:
                entry = self.lib.tickets.get(ticket)
                session = self.lib.sessions.get(entry[2]) if entry else None
            if not entry or entry[1] <= now or not session or session[1] <= now:
                return self.respond(401, {'error': 'Ссылка истекла'})
            path = entry[0]
            if not self.lib.allowed_audio(path):
                return self.respond(404, {'error': 'Трек не найден'})
            return self.send_file(path, private=True)
        if url.path == '/downloads':
            token = self.authorize()
            if token and hasattr(self.server,'storage_flags'):
                from storage import allowed,Queue
                actor=self.lib.users[self.lib.sessions[token][0]]
                rights=[k for k in ('torrent','manage','upload') if allowed(self.server,actor,k)]
                if not rights and actor.get('role')!='admin':return self.respond(403,{})
                queue=self.server.downloads
                result=queue.snapshot_for(actor) if isinstance(queue,Queue) and ('torrent' in rights or 'manage' in rights) else {'jobs':{},'limits':{}}
                from storage_plan import current
                labels={r['name']:r['path'] for r in current()}
                extra=[dict(id=x['id'],path=(labels.get(x['media'],x['path']) if 'drop' in x else x['path']) if actor.get('role')=='admin' else x['media'],media=x['media']) for x in self.server.archive.secondary() if x.get('writable') and (actor.get('role')=='admin' or 'drop' in x)]
                return self.respond(200,dict(result,locations=extra,external_only=bool(labels) or str(self.server.archive.root)=="/media/library",shared=True,rights=rights,rpc='torrent' in rights,intake='upload' in rights))
            if not token: return self.respond(401, {'error': 'Требуется вход'})
            if self.lib.users[self.lib.sessions[token][0]].get('role') != 'admin':
                return self.respond(403, {'error': 'Требуется администратор'})
            return self.respond(200,{'rpc':bool(self.server.downloads.c.get('beta_isolated')),**self.server.downloads.snapshot(),'intake':bool(self.server.intake)})
        if url.path == '/catalog':
            if not self.origin_allowed() or not self.authorize():
                return self.respond(401, {'error': 'Требуется вход'})
            with self.lib.lock:
                data = {'index': self.lib.status.copy(),'revision':self.lib.catalog_revision,'full_library':getattr(self.server,'installed',False) or getattr(self.lib.sources,'full',False)}
                if parse_qs(url.query).get('since',[''])[0]==str(self.lib.catalog_revision):data['unchanged']=True
                else:
                    data['tracks']=self.lib.tracks
                    if hasattr(self.lib,'model'):data.update(self.lib.model.snapshot())
            if getattr(self.server,'installed',False) and not data.get('unchanged'):
                user=self.server.accounts.identity(self.lib.sessions[restricted][0])
                data['artwork']=self.server.artwork.snapshot(user)
            return self.respond(200, data)
        if url.path in ('/', '/index.html', '/app.js', '/archive.js', '/style.css', '/translations.js', '/presentation.js', '/personalization.css', '/classic.png','/modern.png','/modern.js','/modern.css', '/skins.css','/vault.png','/nordic.png','/industrial.png') or re.fullmatch(r'/(art/[a-z]+\.jpg|audio/\d-\d\.mp3)', url.path):
            path = self.server.static / ('index.html' if url.path == '/' else url.path[1:])
            return self.send_file(path)
        return self.respond(404, {'error': 'Запрос не найден'})

    def send_file(self, path, private=False):
        report=getattr(self,'stream_report',None)
        self.stream_report=None
        try:
            if report:opening=time.monotonic()
            with path.open('rb') as file:
                size = os.fstat(file.fileno()).st_size
                if report:open_ms=round((time.monotonic()-opening)*1000)
                start, end, status = 0, size - 1, 200
                header = self.headers.get('Range')
                if header:
                    match = RANGE.fullmatch(header)
                    if match and any(match.groups()):
                        left, right = match.groups()
                        if left:
                            start, end = int(left), min(end, int(right)) if right else end
                        else:
                            start = max(0, size - int(right))
                    if not match or not any(match.groups()) or start > end:
                        if report:report(416)
                        self.send_response(416)
                        self.send_header('Content-Range', f'bytes */{size}')
                        self.send_header('Content-Length', '0')
                        self.end_headers()
                        return
                    status = 206
                if report:report(status)
                self.send_response(status)
                self.send_header('Content-Type', 'audio/mp4' if path.suffix.lower()=='.m4b' else mimetypes.guess_type(path.name)[0] or 'application/octet-stream')
                self.send_header('Content-Length', str(end - start + 1))
                self.send_header('Accept-Ranges', 'bytes')
                self.send_header('Cache-Control', 'private, no-store')
                if status == 206:
                    self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                self.end_headers()
                if self.command == 'HEAD': return
                first=bool(report)
                if first:reading=time.monotonic()
                file.seek(start)
                remaining = end - start + 1
                while remaining:
                    chunk = file.read(min(remaining, 65536))
                    if not chunk:
                        if report:report('short_read')
                        break
                    if first and report:
                        first=False
                        report('first_chunk',open_ms=open_ms,read_ms=round((time.monotonic()-reading)*1000))
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (FileNotFoundError, PermissionError, IsADirectoryError):
            if report:report(404)
            self.respond(404, {'error': 'Файл недоступен'})
        except (BrokenPipeError, ConnectionResetError):
            if report:report('peer_closed')
        except OSError:
            if not report:raise
            report('io_error');self.close_connection=True


class Receiver(BaseHTTPRequestHandler):
    """Separate LAN transport: no UI, auth, catalogue, cookies or application methods."""
    log_message=Handler.log_message
    send_file=Handler.send_file
    def respond(self,status,*_):
        self.send_response(status);self.send_header('Content-Length','0');self.end_headers()
    def do_GET(self):
        url=urlsplit(self.path)
        if url.path!='/device-audio':return self.respond(404)
        ticket=parse_qs(url.query).get('t',[''])[0]
        path,player=self.server.devices.audio(ticket,self.client_address[0])
        if not path or not self.server.library.allowed_audio(path):return self.respond(403)
        with player.lock:
            entry=player.tickets.get(ticket)
            if not entry:return self.respond(403)
            events=player.requests.setdefault(entry['id'],[])
            events.append({'at':time.time(),'method':self.command});del events[:-100]
        if entry.get('visual'):
            import tv
            return tv.serve(self,path,player,ticket,entry)
        return self.send_file(path,private=True)
    do_HEAD=do_GET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--users', type=Path, default=Path.home() / '.config/sonic-archive/users.json')
    commands = parser.add_subparsers(dest='command', required=True)
    user = commands.add_parser('add-user')
    user.add_argument('login')
    serve = commands.add_parser('serve')
    serve.add_argument('--filemanager-config')
    serve.add_argument('--arylic-config')
    serve.add_argument('--downloads-config')
    serve.add_argument('--api-v1',action='store_true')
    serve.add_argument('--root', required=True, type=Path)
    serve.add_argument('--origin', help='Exact HTTPS origin of the published Sites app')
    serve.add_argument('--host', default='127.0.0.1')
    serve.add_argument('--port', default=8787, type=int)
    serve.add_argument('--static', type=Path, default=Path(__file__).resolve().parents[1] / 'dist')
    serve.add_argument('--managed-nas',action='store_true',help='Opt in to verified owner CIFS imports, sibling books and shared RPC')
    serve.add_argument('--installed',action='store_true',help='Use configured primary sources and existing LAN listener')
    serve.add_argument('--renderer-lan')
    serve.add_argument('--owner-socket',type=Path)
    serve.add_argument('--write-alias',type=Path)
    serve.add_argument('--allow-trash',action='store_true')
    serve.add_argument('--beta-rpc',type=int)
    nas=serve.add_mutually_exclusive_group()
    nas.add_argument('--sample-root',type=Path)
    nas.add_argument('--library-root',type=Path)
    args = parser.parse_args()
    if args.command=='serve':
        if args.managed_nas and not (args.installed and args.downloads_config and args.filemanager_config):
            parser.error('Managed NAS requires installed mode and both private configuration paths')
        if args.installed and (args.downloads_config or args.filemanager_config) and not args.managed_nas:
            parser.error('Review managed NAS migration first; legacy jobs are not auto-adopted')
        if args.installed and any((args.library_root,args.sample_root,args.write_alias,args.beta_rpc,args.renderer_lan,args.owner_socket)):
            parser.error('Installed and sandbox options cannot be combined')
        if not args.installed and any((args.filemanager_config,args.arylic_config,args.downloads_config,args.origin)):
            parser.error('External integrations require --installed')
    users = json.loads(args.users.read_text()) if args.users.exists() else {}
    if args.command == 'add-user':
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', args.login):
            parser.error('Use 1–64 letters, numbers, dots, hyphens or underscores in a login')
        password = getpass.getpass('Password (12–256 characters): ')
        if not 12 <= len(password) <= 256 or password != getpass.getpass('Repeat password: '):
            parser.error('Passwords must match and contain 12–256 characters')
        salt = secrets.token_hex(16)
        users[args.login] = {'salt': salt, 'hash': derive(password, salt)}
        write_private(args.users, users)
        print('User saved. Restart an existing server to reload accounts.')
        return
    if not users:
        parser.error('Create at least one user with add-user')
    with ThreadingHTTPServer((args.host, args.port), Handler) as httpd:
        server: Any=httpd
        root=args.root.resolve()
        if args.installed:
            from covers import Artwork
            server.artwork=Artwork(args.users.parent/'artwork')
            from archive_setup import Archive
            server.archive=Archive(args.users.parent,root,args.managed_nas)
            if server.archive.custom:
                root=server.archive.root
                # Never retarget privileged import, trash or torrent jobs.
                args.managed_nas=False
        server.library = Library(root, users, args.origin, cache=args.users.parent/'library-index.json')
        from accounts import Accounts
        server.accounts=Accounts(server.library,args.users)
        if args.api_v1 or (args.installed and (args.users.parent/'ha-enabled.json').is_file()):
            server.api_root=args.users.parent
            server.api_instance=secrets.token_hex(8)
        server.installed=args.installed
        if args.installed:
            from sources import Sources
            server.library.sources=Sources(server.library,args.users.parent/'sources.json')
            if server.archive.custom:
                server.library.sources.data={'sources':[dict(server.archive.active,id='primary',name=root.name,enabled=True)],'mounted':{}}
                server.library.archive=server.archive
                if not server.archive.online:server.library.files.clear()
            if server.archive.docker:
                server.library.sources.data['sources'].extend(x for x in server.archive.secondary() if x.get('media')!='books' and not x.get('drop'))
                server.library.locations=server.archive
                server.library.sources.archive_guard=server.archive
        else:server.library.sources=BetaSources(server.library.root,args.library_root or args.sample_root,bool(args.library_root))
        if args.library_root:
            # Never serve old demo entries while validating the NAS cache.
            lib=server.library
            lib.tracks=[t for t in lib.tracks if t.get('source_id')=='sample']
            lib.files={};lib.status['count']=len(lib.tracks)
            for t in lib.tracks:
                if t.get('source_id')=='sample':
                    path=args.library_root/t['source_relative']
                    if path.is_relative_to(args.library_root) and '..' not in path.parts:server.library.files[t['id']]=path
        from books import Shelf, Playback
        book_base=args.library_root.parent if args.library_root else server.library.root
        if args.managed_nas:book_base=server.library.root.parent
        server.books=Shelf(server.library,Path('/media/audiobooks') if os.getenv('SONIC_EXTERNAL_BOOKS')=='1' and server.archive.custom else book_base/'Audiobooks',args.users.parent)
        server.playback=Playback(server.library,server.books)
        server.books.scan()
        from catalog_model import CatalogModel
        server.library.model=CatalogModel(server.library,args.users.parent/'catalog-model.json')
        # Only local artwork is discovered in the background.
        if hasattr(server,'artwork'):server.library.artwork=server.artwork
        # Hydrate cached raw tracks with persisted identities/decisions before
        # serving HTTP. Restart must never briefly resurrect unmerged cards.
        if server.library.tracks:
            from releases import enrich
            hydrated=enrich([{**t,**server.library.edits.get(t['id'],{})} for t in server.library.tracks])
            server.library.model.decorate(hydrated)

            server.library.tracks=hydrated;server.library.catalog_revision+=1
        from favorites import Favorites
        server.favorites=Favorites(args.users.parent/'favorites')
        from playlists import Playlists
        server.playlists=Playlists(args.users.parent/'playlists')
        from intake import Intake,ManagedFiles,check_alias
        server.intake=None
        if args.write_alias:
            if args.sample_root:parser.error('No writes in sample mode')
            if args.library_root:expected=check_alias(args.library_root,args.write_alias)
            elif args.host=='127.0.0.1' and args.write_alias==server.library.root and args.write_alias.parent==args.users.parent.parent and not args.beta_rpc:expected=None
            else:parser.error('Requires pinned NAS or loopback fixture')
            server.intake=Intake(server.library,server.books,args.users.parent,args.write_alias,expected)
        if args.beta_rpc:
            if not server.intake or not 10240<=args.beta_rpc<=65535:parser.error('Dedicated private RPC required')
            cfg=args.users.parent/'beta-rpc.json';base=args.write_alias
            write_private(cfg,dict(beta_isolated=True,rpc=f'http://127.0.0.1:{args.beta_rpc}/transmission/rpc',
                state=str(args.users.parent/'beta-jobs.json'),staging=str(args.users.parent/'beta-staging'),
                destination=str(base/'Torrents'),book_destination=str(base/'Audiobooks'/'Torrents'),
                expected_source=server.intake.expected,credentials=str(args.users.parent/'beta-rpc.auth')))
            if not (args.users.parent/'beta-rpc.auth').is_file():parser.error('Dedicated credentials required')
            args.downloads_config=cfg
        from downloads import Downloads
        if args.downloads_config and not args.installed:
            server.downloads = Downloads(server.library, args.downloads_config,server.books)
            if server.downloads.c.get('destination'):server.library.sources.aliases=[Path(server.downloads.c['destination']).resolve()]
        else:
            class DisabledDownloads:
                c={}
                def snapshot(self):return {'jobs':{},'limits':{'down':None,'up':None},'error':'Transmission is not configured'}
                def action(self,data):raise ValueError('Transmission is not configured')
            server.downloads=DisabledDownloads()
        from arylic import Arylic
        server.arylic = Arylic(server.playback, args.arylic_config) if args.arylic_config else None
        class LocalOnly:
            def snapshot(self):return dict(saved=[],found=[],errors=[],scanning=False)
        server.devices=LocalOnly()
        server.renderers=bool(args.renderer_lan)
        if args.installed:
            from devices import Devices
            server.renderers=True
            server.devices=Devices(server.playback,args.users.parent,server.server_port,server.arylic)
        elif server.renderers:
            import ipaddress
            from devices import Devices,lan
            addr=ipaddress.IPv4Interface(args.renderer_lan)
            if not lan(str(addr.ip)) or addr.network.prefixlen<16:parser.error('Private LAN required')
            receiver: Any=ThreadingHTTPServer((str(addr.ip),args.port),Receiver)
            receiver.library=server.library
            receiver.devices=server.devices=Devices(server.playback,args.users.parent,args.port,interface=addr)
            threading.Thread(target=receiver.serve_forever,daemon=True).start()
        server.filemanager=None
        from filemanager import FileManager
        class ReadOnlyCatalogue(FileManager):
            def __init__(self,lib,downloads):
                self.lib=lib;self.downloads=downloads;self.c={'read_only':True};self.lock=threading.RLock();self.jobs={}
            def submit(self,body):raise ValueError('Read-only library: file management is not configured')
        server.filemanager=ReadOnlyCatalogue(server.library,server.downloads)
        if args.managed_nas:
            from owner_io import installed_bridge,RemoteFiles
            legacy=json.loads(Path(args.filemanager_config).read_text())
            if not isinstance(legacy.get('mappings'),list) or not legacy['mappings']:parser.error('Invalid NAS mapping')
            bridge=installed_bridge(server.library,server.books,args.users.parent,Path(args.downloads_config))
            server.intake=server.downloads=bridge
            server.filemanager=RemoteFiles(bridge,args.users.parent,args.allow_trash)
            threading.Thread(target=bridge.watch,daemon=True).start()
        elif args.owner_socket:
            if args.write_alias or args.beta_rpc or args.sample_root or not args.owner_socket.is_absolute():parser.error('Invalid owner mode')
            if not args.library_root and not (args.host=='127.0.0.1' and args.owner_socket.parent.parent==args.users.parent.parent):parser.error('Full NAS or loopback fixture required')
            from owner_io import Bridge,RemoteFiles
            bridge=Bridge(args.owner_socket,server.library,server.books,args.library_root or server.library.root)
            server.intake=server.downloads=bridge
            server.filemanager=RemoteFiles(bridge,args.users.parent,args.allow_trash)
            threading.Thread(target=bridge.watch,daemon=True).start()
        elif server.intake:server.filemanager=ManagedFiles(server.intake,args.users.parent,server.downloads,args.allow_trash)
        if args.installed and not args.managed_nas:
            from storage import activate
            activate(server)
        server.static = args.static
        server.library.scan()
        print(f'Listening on http://{args.host}:{args.port}', flush=True)
        server.mdns_handles=[]
        if getattr(server,'api_root',None):
            from api_v1 import advertise
            advertise(server)
        try:server.serve_forever()
        finally:
            for z in server.mdns_handles:z.close()
    if getattr(server,'reapply',False):
        import sys
        for player in server.devices.players.values():
            if hasattr(player,'proc'):
                with player.lock:player.closed=True;player.release()
        os.execv(sys.executable,[sys.executable,'-B',*sys.argv])


if __name__ == '__main__':
    main()
