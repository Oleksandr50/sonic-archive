"""Read-only catalog sources; removable devices are selected by filesystem UUID."""
import json,os,socket,subprocess,threading,hashlib
from pathlib import Path
from sonic import write_private
BROKER_SOCKET=Path('/run/sonic-usb.sock')

class Sources:
    def __init__(self,lib,path):
        self.aliases=[];self.lib=lib;self.path=Path(path);self.lock=threading.RLock()
        self.data=json.loads(self.path.read_text()) if self.path.exists() else {'sources':[{'id':'primary','name':'Основная библиотека','path':str(lib.root),'enabled':True,'expected_source':None}],'mounted':{}}
    def save(self):write_private(self.path,self.data)
    def partitions(self):
        try:r=subprocess.run(['lsblk','-J','-b','-o','NAME,PATH,TYPE,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINTS,TRAN,RM'],capture_output=True,text=True,check=True,timeout=8)
        except (OSError,subprocess.SubprocessError):raise ValueError('Не удалось получить список USB-носителей')
        result=[]
        def visit(nodes,usb=False):
            for d in nodes:
                removable=usb or d.get('tran')=='usb' or d.get('rm',False)
                if removable and d.get('uuid') and d.get('fstype') not in (None,'swap','LVM2_member','crypto_LUKS'):
                    result.append({'id':d['uuid'],'device':d['path'],'label':d.get('label') or d['name'],'size':d['size'],'filesystem':d['fstype'],'mounts':[p for p in d.get('mountpoints',[]) if p]})
                visit(d.get('children',[]),removable)
        visit(json.loads(r.stdout)['blockdevices']);return result
    def mount_info(self,path):
        try:
            from mounts import directory_mount
            return directory_mount(path)
        except (OSError,ValueError,StopIteration,KeyError):return None
    def locations(self):
        roots=[Path('/mnt'),Path.home()];result=[];mounted={}
        from mounts import unescape
        for line in Path('/proc/self/mountinfo').read_text().splitlines():
            before,after=line.split(' - ',1);a=before.split();b=after.split();mounted[unescape(a[4])]={'fstype':b[0],'source':unescape(b[1])}
        for base in roots:
            if base.is_symlink() or not base.is_dir():continue
            result.append({'id':str(base),'name':str(base),'path':str(base)})
            try:
                for p in sorted(base.iterdir()):
                    if not p.name.startswith('.') and p.is_dir() and not p.is_symlink():
                        info=mounted.get(str(p)) if base==Path('/mnt') else None
                        result.append({'id':str(p),'name':p.name,'path':str(p),'filesystem':info.get('fstype') if info else None,'source':info.get('source') if info else None})
            except OSError:continue
        return result
    def status(self,s,devices=None):
        path=Path(s['path'])
        if hasattr(self,'archive_guard') and s.get('id','').startswith('extra-'):
            try:self.archive_guard.checked(str(path))
            except (ValueError,OSError):return False,'Unavailable'
        if s.get('device_id'):
            d=next((d for d in (devices if devices is not None else self.partitions()) if d['id']==s['device_id']),None)
            if not d or not d['mounts']:return False,'Носитель недоступен'
            base=Path(d['mounts'][0]);path=base/s.get('relative','')
            s['path']=str(path)
            info=self.mount_info(path)
            if not info or info['target']!=str(base):return False,'Ожидаемый раздел не смонтирован'
            if s.get('app_mounted') and 'ro' not in info['options'].split(','):return False,'Источник должен быть подключён только для чтения'
        elif s.get('expected_source'):
            info=self.mount_info(path)
            if not info or info.get('fstype')!='cifs' or info.get('source')!=s['expected_source']:return False,'Ожидаемое CIFS-монтирование недоступно: '+str(s['expected_source'])+'; фактически '+(str(info.get('source'))+' ('+str(info.get('fstype'))+')' if info else 'каталог не открылся')
        if s.get('mount_identity') and not s.get('device_id'):
            info=self.mount_info(path);expected=s['mount_identity']
            if not info or any(info.get(k)!=expected.get(k) for k in ('source','target','fstype')):return False,'Ожидаемое монтирование источника недоступно'
        if not path.is_dir() or not os.access(path,os.R_OK|os.X_OK):return False,'Папка недоступна для чтения'
        return True,'Доступен'
    def roots(self):
        with self.lock:
            try:devices=self.partitions()
            except ValueError:devices=[]
            roots=[]
            for s in self.data['sources']:
                ok,reason=self.status(s,devices)
                roots.append(({**s},bool(ok and s.get('enabled',True)),reason))
            return roots
    def snapshot(self):
        return {'sources':[{**s,'available':ok,'status':reason if s.get('enabled',True) else 'Отключён от каталога'} for s,ok,reason in self.roots()],'partitions':self.partitions(),'locations':self.locations()}
    def browse(self,body):
        s=next((s for s in self.data['sources'] if s['id']==body.get('source')),None)
        if body.get('partition'):
            d=next((d for d in self.partitions() if d['id']==body['partition']),None)
            if not d or not d['mounts']:raise ValueError('Сначала подключите раздел')
            base=Path(d['mounts'][0])
        elif s:base=Path(s['path'])
        elif body.get('location'):
            location=body['location'];entry=next((r for r in self.locations() if r['id']==location),None)
            if not entry:raise ValueError('Разрешены доступные папки /mnt и домашнего каталога')
            base=Path(entry['path'])
        else:raise ValueError('Источник не найден')
        rel=body.get('relative','')
        if not isinstance(rel,str) or Path(rel).is_absolute() or '..' in Path(rel).parts:raise ValueError('Некорректная папка')
        p=base
        for part in Path(rel).parts:
            p=p/part
            if p.is_symlink():raise ValueError('Символические ссылки запрещены')
        try:folders=sorted(e.name for e in os.scandir(p) if e.is_dir(follow_symlinks=False))[:1000]
        except OSError:raise ValueError('Папка недоступна')
        return {'relative':rel,'folders':folders}
    def action(self,body):
        op=body.get('action')
        with self.lock:
            if op=='browse':return self.browse(body)
            if op in ('mount','unmount'):
                identifier=body.get('id');d=next((d for d in self.partitions() if d['id']==identifier),None)
                if not d:raise ValueError('USB-раздел недоступен')
                if op=='unmount':
                    if identifier not in self.data['mounted']:raise ValueError('Раздел подключён не приложением')
                    if any(s.get('device_id')==identifier and s.get('enabled',True) for s in self.data['sources']):raise ValueError('Сначала отключите все источники на разделе')
                    with self.lib.lock:
                        if self.lib.status['running']:raise ValueError('Дождитесь завершения индексации')
                    # An open stream keeps the filesystem busy; UDisks never uses force.
                elif d['mounts']:raise ValueError('Раздел уже подключён; выберите папку')
                if op=='mount':
                    # UDisks ignores supplied ro options for entries in fstab.
                    try:
                        fstab=subprocess.run(['findmnt','--fstab','--evaluate','--json','--source',d['device']],capture_output=True,text=True,timeout=8)
                    except (OSError,subprocess.SubprocessError):raise ValueError('Не удалось проверить fstab; подключение отменено')
                    if fstab.returncode==0:raise ValueError('Этот раздел управляется через fstab; приложение не меняет его монтирование')
                    if fstab.returncode!=1:raise ValueError('Не удалось проверить fstab; подключение отменено')
                if BROKER_SOCKET.exists():
                    try:
                        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
                            client.settimeout(35);client.connect(str(BROKER_SOCKET))
                            client.sendall(json.dumps({'action':op,'id':identifier}).encode()+b'\n')
                            raw=b''
                            while b'\n' not in raw and len(raw)<=8192:
                                part=client.recv(8192)
                                if not part:break
                                raw+=part
                            result=json.loads(raw)
                        if result.get('error'):raise ValueError(result['error'])
                        if result.get('ok') is not True:raise ValueError('Не подтверждена операция USB-сервиса')
                    except (OSError,ValueError) as e:
                        raise ValueError(str(e) if isinstance(e,ValueError) else 'USB-сервис недоступен; проверьте sonic-usb-broker.service')
                else:
                    args=['udisksctl',op,'--block-device',d['device'],'--no-user-interaction']
                    if op=='mount':args+=['--options','ro,nosuid,nodev,noexec']
                    try:r=subprocess.run(args,capture_output=True,text=True,timeout=30)
                    except (OSError,subprocess.SubprocessError):raise ValueError('UDisks2 недоступен')
                    if r.returncode:raise ValueError('UDisks2 отказал: требуется ограниченное разрешение для USB-разделов. Установите sonic-usb-broker.service. '+r.stderr.strip()[:200])
                if op=='mount':
                    found=next((p for p in self.partitions() if p['id']==identifier),None)
                    if not found or not found['mounts']:raise ValueError('Не найдена точка монтирования')
                    info=self.mount_info(found['mounts'][0])
                    if not info or 'ro' not in info['options'].split(','):raise ValueError('Не подтверждён режим только для чтения')
                    self.data['mounted'][identifier]=True
                else:self.data['mounted'].pop(identifier,None)
            elif op=='add':
                if body.get('partition'):
                    d=next((d for d in self.partitions() if d['id']==body['partition']),None)
                    if not d or not d['mounts']:raise ValueError('Сначала подключите раздел')
                    rel=body.get('relative','');self.browse({'partition':d['id'],'relative':rel})
                    p=Path(d['mounts'][0])/rel;device=d['id']
                    identity=device+':'+str(Path(rel))
                    source={'device_id':device,'relative':rel,'app_mounted':device in self.data['mounted']}
                else:
                    p=Path(body.get('path',''))
                    if not p.is_absolute() or p.is_symlink() or not p.is_dir():raise ValueError('Нужна существующая абсолютная папка')
                    p=p.resolve();source={};identity=str(p)
                    # A manually entered USB folder must retain its device UUID,
                    # not become an ordinary directory when the device is removed.
                    for d in self.partitions():
                        base=next((Path(m) for m in d['mounts'] if p.is_relative_to(Path(m))),None)
                        if base is not None:
                            rel=p.relative_to(base).as_posix();source={'device_id':d['id'],'relative':rel,'app_mounted':d['id'] in self.data['mounted']};identity=d['id']+':'+rel;break
                    if p==Path('/') or any(p==q or p.is_relative_to(q) for q in (Path('/etc'),Path('/proc'),Path('/sys'),Path('/dev'),Path.home()/'.config',Path.home()/'sonic-archive-backups')):raise ValueError('Служебный каталог нельзя добавлять в библиотеку')
                if any(p==q or p.is_relative_to(q) for q in self.aliases):raise ValueError('Эта папка уже индексируется через Torrents основной библиотеки')
                for old in self.data['sources']:
                    q=Path(old['path'])
                    if p==q or p.is_relative_to(q) or q.is_relative_to(p):raise ValueError('Эта папка уже входит в источник; перекрывающиеся источники запрещены')
                identifier=hashlib.sha256(identity.encode()).hexdigest()[:32]
                if any(old['id']==identifier for old in self.data['sources']):raise ValueError('Источник уже добавлен; включите его в списке')
                s={**source,'id':identifier,'name':str(body.get('name') or p.name)[:150],'path':str(p),'enabled':True}
                ok,reason=self.status(s)
                if not ok:raise ValueError(reason)
                if not source:
                    info=self.mount_info(p)
                    if info and info.get('target')!='/':s['mount_identity']={k:info.get(k) for k in ('source','target','fstype')}
                    if info and info.get('fstype')=='cifs':s['expected_source']=info['source']
                self.data['sources'].append(s)
            elif op=='enable':
                s=next((s for s in self.data['sources'] if s['id']==body.get('id')),None)
                if not s or s['id']=='primary':raise ValueError('Основной источник сохраняется')
                if type(body.get('enabled'))!=bool:raise ValueError('Некорректное состояние')
                s['enabled']=body['enabled']
            else:raise ValueError('Неизвестная операция')
            self.save();self.lib.scan();return self.snapshot()
