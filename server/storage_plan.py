import json,os,hashlib,tempfile,base64
from pathlib import Path
from mounts import directory_mount
from sonic import write_private

roles=('music','books','uploads','downloads')
def validate(rows):
    if not isinstance(rows,list) or len(rows)!=4:raise ValueError()
    seen=[]
    for key,r in zip(roles,rows):
        if not isinstance(r,dict) or set(r)!={'name','mode','path','create'} or r['name']!=key or type(r['create'])!=bool:raise ValueError()
        if r['mode'] not in (('ro','wo','rw') if key in roles[:2] else ('rw',)):raise ValueError()
        path=r['path'].rstrip('/') if isinstance(r['path'],str) else ''
        r['path']=path;p=Path(path)
        if not p.is_absolute() or p.anchor!='/' or len(p.parts)<2 or str(p)!=path or len(path)>500 or not path.isprintable() or '$' in path or ',' in path or any(x.startswith('.') for x in p.parts):raise ValueError()
        if any(p.is_relative_to(v) or v.is_relative_to(p) for v in seen):raise ValueError()
        seen.append(p)
    return rows

def current():return json.loads(base64.b64decode(os.environ['SONIC_PLAN'])) if os.getenv('SONIC_PLAN') else []
def pending(ar):
    path=ar.data/'storage.json'
    return json.loads(path.read_text()) if path.exists() else current()
def mount(r):
    aliases=json.loads(os.getenv('SONIC_REUSE','{}'))
    if r['name'] in aliases:return aliases[r['name']]
    return '/media/'+(r['name'] if r['name'] in roles[2:] else 'source-'+r['name']+'-'+hashlib.sha256(r['path'].encode()).hexdigest()[:10])
def configure(ar):
    rows=current();ar.planned=[]
    if not rows:return
    from storage import check_policy
    base=ar.read() or ar.validate(dict(path='/media/library',kind='local'))
    raw=dict(base.get('policy',{}))
    if raw.get('mode')=='advanced':raw['flags']=sorted(set(raw.get('flags',[]))|{'torrent','manage','upload'})
    else:raw['mode']='write'
    raw.update(transmission=True,port=9091)
    ar.planned_primary=dict(base,policy=check_policy(ar,base,raw))
    for r in validate(rows)[:2]:
        path=mount(r);m=directory_mount(Path(path));kind={'cifs':'smb','smb3':'smb','nfs':'nfs','nfs4':'nfs'}.get(m['fstype'],'local')
        info=ar.validate(dict(path=path,kind=kind,source=m['source']))
        ar.planned.append(dict(info,id='extra-'+hashlib.sha256(path.encode()).hexdigest()[:16],name=r['name'],media=r['name'],writable=r['mode']!='ro',drop=r['mode']=='wo',inode=Path(path).stat().st_ino,enabled=True))

def action(server,data):
    ar=server.archive
    if data['action']=='storage-plan':
        rows=validate(data['rows']);write_private(ar.data/'storage.json',rows)
        return {'saved':True}
    rows=pending(ar)
    if not rows or rows!=current() or rows!=data.get('rows'):return {'ok':[False]*4,'pending':True}
    results=[]
    for r in rows:
        try:
            p=Path(mount(r));m=directory_mount(p)
            if m['target']!=str(p) or bool(os.statvfs(p).f_flag&1)!=(r['mode']=='ro'):raise ValueError()
            next(os.scandir(p),None)
            if r['mode']!='ro':
                with tempfile.NamedTemporaryFile(dir=p) as f:
                    f.write(b'sonic');f.flush();os.fsync(f.fileno());f.seek(0)
                    if f.read()!=b'sonic':raise ValueError()
            if r['name']=='uploads':
                if 'upload' not in server.storage_flags or server.intake.base.parent!=p:raise ValueError()
            elif r['name']=='downloads':
                from storage import probe
                if 'torrent' not in server.storage_flags or Path(server.downloads.c['staging']).parent!=p:raise ValueError()
                probe(ar.data,ar.active['policy'])
            else:
                x=next(x for x in ar.planned if x['path']==str(p))
                if x['writable']:ar.output(x['id'],x['media'])
                if x['media']=='music' and not x['drop'] and not any(t['id']==x['id'] for t in server.library.sources.data['sources']):raise ValueError()
            results.append(True)
        except Exception:results.append(False)
    return {'ok':results}