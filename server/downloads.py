import copy
from concurrent.futures import ThreadPoolExecutor
import base64, json, os, shutil, stat, subprocess, threading, time, urllib.request, urllib.error
from pathlib import Path, PurePosixPath

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

class Downloads:
    def __init__(self, lib, config, books=None):
        self.books=books
        self.lib, self.c = lib, json.loads(Path(config).read_text())
        self.state = Path(self.c['state'])
        self.lock = threading.RLock()
        self.data = json.loads(self.state.read_text()) if self.state.exists() else {'jobs': {}, 'limits': {'down': None, 'up': None}}
        from urllib.parse import urlsplit
        u=urlsplit(self.c['rpc'])
        if u.scheme != 'http' or u.hostname not in ('127.0.0.1','localhost','::1'): raise ValueError('RPC должен быть локальным')
        self.sid = ''
        self.importing=set();self.cancelled=set();self.retry_cleanup={}
        self.import_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='sonic-import')
        self.view=copy.deepcopy(self.data)
        threading.Thread(target=self.loop, daemon=True).start()
    def snapshot(self):
        return copy.deepcopy(self.view)
    def save(self):
        from sonic import write_private
        self.view=copy.deepcopy(self.data)
        write_private(self.state, self.data)
    def rpc(self, method, arguments=None):
        payload=json.dumps({'method':method,'arguments':arguments or {}}).encode()
        for _ in range(2):
            headers={'X-Transmission-Session-Id':self.sid,'Content-Type':'application/json'}
            if self.c.get('credentials'):
                headers['Authorization']='Basic '+base64.b64encode(Path(self.c['credentials']).read_bytes().strip()).decode()
            req=urllib.request.Request(self.c['rpc'],payload,headers)
            try:
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
                with opener.open(req,timeout=10) as r: result=json.loads(r.read(16*1024*1024))
                if result['result']!='success': raise ValueError('Ошибка торрент-клиента')
                return result['arguments']
            except urllib.error.HTTPError as e:
                if e.code!=409: raise ValueError('RPC недоступен')
                self.sid=e.headers['X-Transmission-Session-Id']
        raise ValueError('RPC недоступен')
    def limits(self):
        a={}
        for key, direction in [('down','down'),('up','up')]:
            v=self.data['limits'][key]
            a['speed-limit-'+direction+'-enabled']=v is not None
            if v is not None: a['speed-limit-'+direction]=v
        self.rpc('session-set',a)
    def action(self, d):
        with self.lock:
            op=d.get('action')
            if op=='limits':
                values={k:d.get(k) for k in ('down','up')}
                if any(v is not None and (type(v)!=int or not 1<=v<=100000000) for v in values.values()): raise ValueError('Лимит должен быть положительным целым числом')
                self.data['limits']=values; self.save(); self.limits()
            elif op=='add':
                target=d.get('target','music')
                if target not in ('music','books') or (target=='books' and not self.c.get('book_destination')):raise ValueError('Invalid destination')
                location=d.get('location','')
                if location:self.lib.locations.output(location,target)
                a={'paused':True,'download-dir':self.c['staging']}
                if d.get('magnet'): raise ValueError('Magnet отключён: Transmission 3.00 не гарантирует отбор до загрузки содержимого')
                elif d.get('torrent'): 
                    raw=base64.b64decode(d['torrent'],validate=True)
                    if len(raw)>2000000: raise ValueError('Слишком большой torrent')
                    a['metainfo']=d['torrent']
                else: raise ValueError('Нужен magnet или torrent')
                r=self.rpc('torrent-add',a)
                t=r.get('torrent-added') or r.get('torrent-duplicate')
                h=t['hashString']
                if r.get('torrent-added') and h in self.importing:
                    self.rpc('torrent-remove',{'ids':[h],'delete-local-data':False});return self.snapshot()
                fresh={'target':target,'location':location,'status':'Ожидание списка файлов','selected':False,'imported':False}
                if getattr(self,'actor',None):fresh['owner']=self.actor
                if r.get('torrent-added'):self.data['jobs'][h]=fresh
                elif h not in self.data['jobs'] or self.target(h)!=target:raise ValueError('Duplicate torrent')
                self.save()
            elif op in ('pause','resume','remove','cancel'):
                h=d.get('id')
                if h not in self.data['jobs']: raise ValueError('Задание не найдено')
                if op in ('remove','cancel') and h in self.importing:self.cancelled.add(h)
                self.data['jobs'][h]['paused'] = op == 'pause'
                if op == 'resume' and not self.data['jobs'][h]['selected']:
                    self.save(); return self.snapshot()
                self.rpc({'pause':'torrent-stop','resume':'torrent-start','remove':'torrent-remove','cancel':'torrent-remove'}[op],{'ids':[h],**({'delete-local-data':False} if op in ('remove','cancel') else {})})
                if op in ('remove','cancel'): del self.data['jobs'][h]
                self.save()
            else: raise ValueError('Неизвестное действие')
            return self.snapshot()
    def target(self,h):return self.data['jobs'][h].get('target','music')
    def destination(self,h):
        p=Path(self.c['book_destination' if self.target(h)=='books' else 'destination'])
        loc=self.data['jobs'][h].get('location')
        if loc:p=self.lib.locations.output(loc,self.target(h))[0]/p.name
        mount=self.c.get('expected_mount')
        if mount:
            # Access first: a bare findmnt does not trigger systemd automount.
            try:
                os.stat(mount)
                with os.scandir(mount) as entries:
                    next(entries, None)
            except OSError:
                raise ValueError('NAS недоступен; готовая загрузка сохранена локально')
            r=subprocess.run(['findmnt','-rn','-M',mount,'-t','cifs','-o','SOURCE,FSTYPE,OPTIONS'],capture_output=True,text=True)
            if r.returncode or not r.stdout.strip(): raise ValueError('NAS не смонтирован')
            if self.c.get('expected_source') and r.stdout.split()[0]!=self.c['expected_source']: raise ValueError('Подключено другое хранилище')
            if 'rw' not in r.stdout.split()[-1].split(','): raise ValueError('NAS доступен только для чтения')
        if not p.parent.is_dir(): raise ValueError('Каталог назначения недоступен')
        return p
    def import_files(self,h,t):
        import re
        if not re.fullmatch('[a-f0-9]{40}',h):raise ValueError('Invalid job')
        books=self.target(h)=='books'
        base=self.destination(h)
        pin=self.c.get('expected_source')
        loc=self.data['jobs'][h].get('location')
        if loc:pin=self.lib.locations.output(loc,self.target(h))[1]
        if isinstance(pin,dict):
            from safe_import import directory
            fd=directory(base.parent)
            try:
                if next(l.split()[1] for l in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if l.startswith('mnt_id:'))!=pin['mount']:raise ValueError()
                sub=directory(base.name,create=True,base_fd=fd);os.close(sub)
            finally:os.close(fd)
        dest=base/h
        staging=Path(self.c['staging']).resolve()
        for f in t['files']:
            if h in self.cancelled:raise ValueError('Импорт отменён')
            rel=PurePosixPath(f['name'])
            if rel.is_absolute() or '..' in rel.parts: raise ValueError('Небезопасное имя файла')
            if Path(f['name']).suffix.lower() not in (self.lib_extensions|({'.m4b'} if books else set())): continue
            from safe_import import copy_audio
            copy_audio(staging, dest, rel, expected_source=pin)
        (self.books if books else self.lib).scan()
    def finish_import(self,h,t,cleanup_only=False):
        try:
            with self.lock:
                if h not in self.data['jobs'] or h in self.cancelled:return
                self.data['jobs'][h]['status']='Проверка копии на NAS' if cleanup_only else 'Импорт на NAS';self.save()
            if not cleanup_only:self.import_files(h,t)
            with self.lock:
                j=self.data['jobs'].get(h)
                if j is None or h in self.cancelled:return
                j.update(imported=True,status='Проверка копии на NAS',cleanup_files=[f['name'] for f in t['files']]);self.save()
            if self.c.get('beta_isolated'):
                with self.lock:
                    j.update(status='Импортировано; локальная копия сохранена',retained=True)
                return
            from storage_cleanup import Cleaner
            names=sorted({PurePosixPath(f['name']).parts[0] for f in t['files'] if PurePosixPath(f['name']).parts})
            cleaner=Cleaner(self,self.state.with_name('cleanup-'+h+'.json'))
            results=cleaner.run(only_hash=h,names=names)
            retained=[r for r in results if r.get('state')=='retained']
            for r in retained:
                cleaner.partial(r['name'],getattr(self,'trash_root',None))
            still_retained=[]
            for r in retained:
                try:os.lstat(Path(self.c['staging'])/r['name']);still_retained.append(r)
                except FileNotFoundError:pass
            retained=still_retained
            with self.lock:
                j=self.data['jobs'].get(h)
                if j is not None:
                    if retained:j.update(status='Импортировано; локальная копия сохранена',error=retained[0]['error']);self.retry_cleanup[h]=time.monotonic()+300
                    else:j.update(imported=True,local_cleaned=True,status='Импортировано',down=0,up=0);j.pop('error',None)
        except Exception as e:
            import errno
            with self.lock:
                j=self.data['jobs'].get(h)
                if j is not None:
                    j['status']='Ожидание обработки'
                    if isinstance(e,ValueError):j['error']=str(e)
                    elif isinstance(e,OSError) and e.errno in (errno.ENOSPC,errno.EDQUOT):j['error']='Недостаточно места; локальная загрузка сохранена'
                    else:j['error']='NAS или импорт недоступен; локальная загрузка сохранена'
                    self.retry_cleanup[h]=time.monotonic()+300
        finally:
            # Only the selected library is scanned by import_files.
            with self.lock:self.importing.discard(h);self.cancelled.discard(h);self.save()
    def loop(self):
        from sonic import EXTENSIONS
        self.lib_extensions=EXTENSIONS
        while True:
            try:
                with self.lock:
                    self.limits()
                    ts=self.rpc('torrent-get',{'fields':['hashString','name','files','metadataPercentComplete','percentDone','rateDownload','rateUpload','status','errorString','downloadDir']})['torrents']
                    for t in ts:
                        h=t['hashString']; j=self.data['jobs'].get(h)
                        if j is None: continue
                        if isinstance(self.c.get('expected_source'),dict) and t.get('downloadDir')!=self.c['staging']:continue
                        j.update(name=t['name'],percent=t['percentDone']*100,down=t['rateDownload'],up=t['rateUpload'])
                        try:
                            if j.get('retained'):continue
                            if j['imported']:
                                if not j.get('local_cleaned') and h not in self.importing and time.monotonic()>=self.retry_cleanup.get(h,0):
                                    self.importing.add(h);self.import_pool.submit(self.finish_import,h,copy.deepcopy(t),True)
                                continue
                            if h in self.importing:continue
                            if j.get('paused'):
                                j['status']='Пауза'; continue
                            if not t['files']:
                                self.rpc('torrent-stop',{'ids':[h]})
                                j['status']='Ожидание списка файлов'; j['error']='Magnet отключён; добавьте .torrent'; continue
                            allowed=EXTENSIONS|({'.m4b'} if j.get('target')=='books' else set())
                            if not j['selected']:
                                self.rpc('torrent-stop',{'ids':[h]})
                                wanted=[i for i,f in enumerate(t['files']) if Path(f['name']).suffix.lower() in allowed and not PurePosixPath(f['name']).is_absolute() and '..' not in PurePosixPath(f['name']).parts]
                                if not wanted:
                                    j['paused']=True
                                    raise ValueError('Нет подходящих аудиофайлов')
                                from safe_import import directory
                                for f in t['files']:
                                    rel=PurePosixPath(f['name'])
                                    if rel.is_absolute() or '..' in rel.parts: raise ValueError('Небезопасный путь torrent')
                                    fd=directory(Path(self.c['staging'])/rel.parent,create=True); os.close(fd)
                                self.rpc('torrent-set',{'ids':[h],'files-unwanted':list(range(len(t['files']))),'files-wanted':wanted})
                                j['selected']=True; self.rpc('torrent-start',{'ids':[h]})
                            if t['percentDone']==1:
                                self.importing.add(h);j['status']='Ожидание импорта';self.import_pool.submit(self.finish_import,h,copy.deepcopy(t),False)
                            else: j['status']=t['errorString'] or ('Пауза' if t['status']==0 else 'Загрузка')
                            j.pop('error',None)
                        except Exception as e:
                            import errno
                            if isinstance(e, ValueError): j['error']=str(e)
                            elif isinstance(e,OSError) and e.errno in (errno.ENOSPC,errno.EDQUOT): j['error']='Недостаточно места или превышена квота; локальная загрузка сохранена'
                            elif isinstance(e,OSError) and e.errno in (errno.EACCES,errno.EPERM,errno.EROFS): j['error']='Нет доступа на запись в назначение; локальная загрузка сохранена'
                            else: j['error']='Ошибка импорта: проверьте доступность NAS; локальная загрузка сохранена'
                    remote_ids={t['hashString'] for t in ts}
                    for h,j in self.data['jobs'].items():
                        if j.get('retained'):continue
                        name=j.get('name','')
                        if j.get('imported') and not j.get('local_cleaned') and h not in remote_ids and j.get('cleanup_files') and h not in self.importing and time.monotonic()>=self.retry_cleanup.get(h,0):
                            self.importing.add(h);self.import_pool.submit(self.finish_import,h,{'files':[{'name':n} for n in j['cleanup_files']]},True);continue
                        if j.get('imported') and h not in remote_ids and name and Path(name).name==name:
                            try:os.lstat(Path(self.c['staging'])/name)
                            except FileNotFoundError:j.update(local_cleaned=True,down=0,up=0,status='Импортировано');j.pop('error',None)
                            except OSError:pass
                    self.data.pop('error',None); self.save()
            except Exception:
                with self.lock:self.data['error']='Торрент-клиент недоступен';self.view=copy.deepcopy(self.data)
            time.sleep(2)
