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
        self.active=self.read();self.root=Path(self.active.get('path',self.default))
        self.custom=self.root!=self.default
        self.online=self.available()

    def available(self):
        if not self.custom:return True
        try:return self.validate(self.active)['mount_identity']==self.active['mount_identity']
        except (ValueError,OSError,KeyError,StopIteration,RuntimeError):return False

    def read(self):
        return json.loads(self.config.read_text()) if self.config.exists() else {}

    def checked(self,value):
        if not isinstance(value,str) or len(value)>2048 or any(ord(c)<32 for c in value):raise ValueError()
        p=Path(value)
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

    def snapshot(self):
        pending=self.read()
        return dict(policy=pending.get('policy',{}),path=str(self.root),default=str(self.default),managed=self.managed,online=self.available(),
                    kind=pending.get('kind','local'),source=pending.get('source',''),pending=str(pending.get('path',self.default)),roots=[str(r) for r in dict.fromkeys(self.roots) if r.is_dir() and not r.is_symlink()])

    def action(self,body):
        with self.lock:
            op=body.get('action')
            if op=='browse':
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
            if op=='reset':write_private(self.config,{});return self.snapshot()
            if op not in ('save','check'):raise ValueError()
            details=self.validate(body)
            from storage import check_policy,probe
            policy=check_policy(self,details,body.get('policy',{}))
            if policy:details['policy']=policy
            if policy.get('transmission'):
                try:probe(self.data,policy)
                except Exception:raise ValueError('Transmission unavailable') from None
            if op=='check':return {'path':details['path'],'fs':details['mount_identity']['fstype']}
            write_private(self.config,details if policy or Path(details['path'])!=self.default else {})
            return self.snapshot()
