"""Installed profile: administrator-selected, read-only media roots. No mount privileges."""
import json, os, threading
from pathlib import Path
from mounts import directory_mount
from sonic import write_private

class Archive:
    def __init__(self,data,default,managed,roots=None):
        self.data=Path(data).resolve(); self.default=Path(default).resolve()
        self.config=self.data/'archive-location.json'; self.managed=managed
        self.lock=threading.Lock()
        self.roots=roots or [Path.home()/'Music',Path('/mnt'),Path('/media'),Path('/run/media'),Path('/srv/music'),self.default]
        if roots is None and (self.data/'archive-roots.json').is_file():
            self.roots.extend(Path(p) for p in json.loads((self.data/'archive-roots.json').read_text()) if isinstance(p,str) and Path(p).is_absolute() and p!='/')
        self.docker=os.getenv('SONIC_DOCKER')=='1'
        self.agent=Path('/run/sonic-agent/roots.json')
        if self.docker:
            self.roots=self.allowed_roots()
            from storage_plan import configure
            configure(self)
        self.active=self.read();self.root=Path(self.active.get('path',self.default))
        self.custom=self.root!=self.default
        self.online=self.available()

    def allowed_roots(self):
        import time
        roots=[Path('/media/music'),Path('/media/library'),Path('/media/audiobooks')]
        # Only direct mounts explicitly exported to /media by the owner.
        from mounts import unescape
        for line in Path('/proc/self/mountinfo').read_text().splitlines():
            target=Path(unescape(line.split()[4]))
            if target.parent==Path('/media') and (target.name.startswith('source-') or str(target) in json.loads(os.getenv('SONIC_REUSE','{}')).values()) and target.is_dir() and not target.is_symlink():roots.append(target)
        if self.agent.is_file():
            record=json.loads(self.agent.read_text())
            if abs(time.time()-record['at'])<30:
                for name,row in record['roots'].items():
                    p=Path(name)
                    if p.parent!=Path('/media') or p.name=='downloads' or p.is_symlink():continue
                    try:st=p.stat()
                    except OSError:continue
                    if (st.st_dev,st.st_ino)==(row['dev'],row['inode']) and (row['mode']=='rw' or os.statvfs(p).f_flag & os.ST_RDONLY):roots.append(p)
        return roots

    def available(self):
        if not self.custom:return True
        try:return self.validate(self.active)['mount_identity']==self.active['mount_identity']
        except (ValueError,OSError,KeyError,StopIteration,RuntimeError):return False

    def read(self):
        if hasattr(self,"planned_primary"):return self.planned_primary
        return json.loads(self.config.read_text()) if self.config.exists() else {}

    def checked(self,value):
        if not isinstance(value,str) or len(value)>2048 or any(ord(c)<32 for c in value):raise ValueError()
        p=Path(value)
        if self.docker and not any(p.is_relative_to(r) for r in self.allowed_roots()):raise ValueError()
        if not p.is_absolute() or any(x.startswith('.') for x in p.parts) or p==Path('/') or not any(p.is_relative_to(r) for r in self.roots):raise ValueError()
        if p.is_relative_to(self.data) or self.data.is_relative_to(p) or p in map(Path,('/mnt','/media','/run/media')):raise ValueError()
        if not p.is_dir() or p.resolve(strict=True)!=p or not os.access(p,os.R_OK|os.X_OK):raise ValueError()
        return p

    def validate(self,body):
        p=self.checked(body.get('path'));kind=body.get('kind','local')
        info=directory_mount(p);fs=info['fstype']
        protocol={'cifs':'smb','smb3':'smb','nfs':'nfs','nfs4':'nfs'}.get(fs,'local')
        if kind!=protocol or '@' in info['source']:raise ValueError()
        if kind!='local':
            if not isinstance(body.get('source'),str) or body['source'].rstrip('/')!=info['source'].rstrip('/'):raise ValueError()
        return dict(path=str(p),kind=kind,source=info['source'] if kind!='local' else '',mount_identity={k:info[k] for k in ('target','source','fstype')})

    def secondary(self):
        path=self.data/'secondary.json'
        planned=getattr(self,'planned',[])
        rows=json.loads(path.read_text()) if self.docker and path.is_file() else []
        return [r for r in rows if not any(r['path']==x['path'] for x in planned)]+planned

    def output(self,key,media):
        item=next((x for x in self.secondary() if x['id']==key and x.get('media')==media and x.get('writable')),None)
        if not item:raise ValueError('Unknown destination')
        root=self.checked(item['path']);info=directory_mount(root)
        if any(info[k]!=v for k,v in item['mount_identity'].items()) or root.stat().st_ino!=item['inode'] or not os.access(root,os.W_OK) or os.statvfs(root).f_flag & os.ST_RDONLY:raise ValueError('Storage offline or read only')
        return root,{'mount':info['mount_id']}

    def snapshot(self):
        pending=self.read()
        from storage_plan import pending as draft
        return dict(storageCommand=os.getenv('SONIC_OWNER_COMMAND','python3 -B storage.py --apply'),plan=draft(self) if self.docker else [],locations=[{k:x.get(k) for k in ('id','path','media','writable')} for x in self.secondary()],secondary=[s["path"] for s in self.secondary()],docker=self.docker,policy=pending.get('policy',{}),path=str(self.root),default=str(self.default),managed=self.managed,online=self.available(),
                    kind=pending.get('kind','local'),source=pending.get('source',''),pending=str(pending.get('path',self.default)),roots=[str(r) for r in dict.fromkeys(self.roots) if r.is_dir() and not r.is_symlink()])

    def action(self,body):
        with self.lock:
            op=body.get('action')
            if op=='request-root' and self.docker:
                import re,secrets
                value=body.get('path');mode=body.get('mode');role=body.get('role')
                if not isinstance(value,str) or not value.startswith('/') or not value.isprintable() or '$' in value or len(value)>500 or any(not x or x.startswith('.') for x in value.split('/')[1:]) or mode not in ('ro','rw') or role not in ('media','staging'):raise ValueError()
                if role=='staging' and mode!='rw':raise ValueError()
                ticket=secrets.token_hex(6)
                write_private(self.data/'request-root.json',dict(path=value,mode=mode,role=role,create=body.get("create") is True,ticket=ticket))
                return {'ticket':ticket}
            if op=='browse':
                if any(x['drop'] and Path(body.get('path','')).is_relative_to(x['path']) for x in getattr(self,'planned',[])):raise ValueError()
                value=body.get('path');p=Path(value) if isinstance(value,str) else None
                if p is not None and p in self.roots and p in map(Path,('/mnt','/media','/run/media')):
                    if p.resolve(strict=True)!=p:raise ValueError()
                else:p=self.checked(value)
                with os.scandir(p) as stream:
                    items=[]
                    for d in stream:
                        if not d.name.startswith('.') and d.is_dir(follow_symlinks=False) and Path(d.path)!=self.data:items.append(d.path)
                        if len(items)>=500:break
                info=directory_mount(p)
                kind={'nfs':'nfs','nfs4':'nfs','cifs':'smb','smb3':'smb'}.get(info['fstype'],'local')
                return dict(folders=sorted(items),kind=kind,source=info['source'] if kind!='local' and '@' not in info['source'] else '')
            if self.docker and op in ('attach','detach'):
                import hashlib
                rows=self.secondary();path=body.get('path')
                if op=='detach':rows=[s for s in rows if s['path']!=path]
                else:
                    info=self.validate(body);p=Path(path)
                    if len(rows)>=32:raise ValueError()
                    for entry in rows+[self.read()]:
                        other=Path(entry.get('path',self.default))
                        if p.is_relative_to(other) or other.is_relative_to(p):raise ValueError()
                    media=body.get('media','music');writable=body.get('writable',False)
                    if media not in ('books','music') or type(writable)!=bool:raise ValueError()
                    if writable:
                        import tempfile
                        with tempfile.TemporaryFile(dir=p) as test:
                            test.write(b'sonic');test.flush();os.fsync(test.fileno());test.seek(0)
                            if test.read()!=b'sonic':raise ValueError()
                    info.update(media=media,writable=writable,inode=p.stat().st_ino)
                    rows.append(dict(info,id='extra-'+hashlib.sha256(path.encode()).hexdigest()[:16],name=p.name,enabled=True))
                write_private(self.data/'secondary.json',[x for x in rows if x not in getattr(self,'planned',[])]);return self.snapshot()
            if op=='reset':write_private(self.config,{});return self.snapshot()
            if op not in ('save','check'):raise ValueError()
            details=self.validate(body)
            for entry in self.secondary():
                p=Path(details['path']);other=Path(entry['path'])
                if p.is_relative_to(other) or other.is_relative_to(p):raise ValueError()
            from storage import check_policy,probe
            policy=check_policy(self,details,body.get('policy',{}))
            if policy:details['policy']=policy
            if policy.get('transmission'):
                try:probe(self.data,policy)
                except Exception:raise ValueError('Transmission unavailable') from None
            if policy and self.docker:
                import tempfile
                with tempfile.TemporaryFile(dir=details['path']) as test:
                    test.write(b'sonic');test.flush();os.fsync(test.fileno());test.seek(0)
                    if test.read()!=b'sonic':raise ValueError()
            if op=='check':return {'path':details['path'],'fs':details['mount_identity']['fstype'],'writable':bool(policy)}
            write_private(self.config,details if policy or Path(details['path'])!=self.default else {})
            return self.snapshot()