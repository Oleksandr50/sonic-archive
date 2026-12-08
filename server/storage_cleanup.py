"""Remove local torrent payload only after verified NAS copies; retain unfinished data."""
import hashlib,json,os,re,secrets,stat,time
from pathlib import Path,PurePosixPath
from safe_import import directory,digest
from filemanager import rename_new,purge

def pinned_nas(path,source):
 os.stat(path)
 with os.scandir(path) as it:next(it,None)
 fd=directory(path)
 try:
  mid=next(x.split()[1] for x in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if x.startswith('mnt_id:'))
  line=next(x for x in Path('/proc/self/mountinfo').read_text().splitlines() if x.split()[0]==mid);a,b=line.split(' - ',1);fs,src,opts=b.split()[:3]
  if fs!='cifs' or src!=source or 'rw' not in opts.split(','):raise ValueError('Ожидаемое NAS-монтирование недоступно')
  return fd
 except BaseException:os.close(fd);raise

def inventory(root,name):
 rows=[]
 def visit(fd,leaf,rel):
  if leaf.startswith('.sonic-cleanup-'):raise ValueError('Есть незавершённая очистка; сначала восстановите её по журналу')
  s=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
  if stat.S_ISDIR(s.st_mode):
   child=os.open(leaf,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
   try:
    for n in sorted(os.listdir(child)):visit(child,n,rel/n)
   finally:os.close(child)
  elif stat.S_ISREG(s.st_mode):rows.append((rel,[s.st_ino,s.st_size,s.st_mtime_ns],s.st_blocks*512))
  else:raise ValueError('Символические ссылки и специальные файлы не очищаются')
 visit(root,name,PurePosixPath(name));return rows

def open_file(root,path):
 parent=directory(path.parent,base_fd=root)
 try:return os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
 finally:os.close(parent)

class Cleaner:
 def __init__(self,downloads,audit=None):self.d=downloads;self.c=downloads.c;self.audit=Path(audit) if audit else None;self.results=[]
 def recover(self,local):
  if not self.audit or not self.audit.exists():return
  try:previous=json.loads(self.audit.read_text()).get('results',[])
  except (OSError,ValueError):return
  pending={}
  for r in previous:
   q=r.get('local_quarantine') or r.get('quarantine')
   if q:pending[q]=r
  for q,r in pending.items():
   if r.get('state')!='verified':continue
   original=PurePosixPath(r['name']);hidden=PurePosixPath(q)
   if original.is_absolute() or hidden.is_absolute() or '..' in original.parts or '..' in hidden.parts or hidden.parent!=original.parent or not re.fullmatch(r'\.sonic-cleanup-[a-f0-9]{32}',hidden.name):continue
   try:parent=directory(original.parent,base_fd=local)
   except FileNotFoundError:continue
   try:
    try:os.stat(hidden.name,dir_fd=parent,follow_symlinks=False)
    except FileNotFoundError:continue
    try:os.stat(original.name,dir_fd=parent,follow_symlinks=False)
    except FileNotFoundError:rename_new(parent,hidden.name,parent,original.name)
   finally:os.close(parent)
 def torrents(self):return self.d.rpc('torrent-get',{'fields':['hashString','name','percentDone','status','downloadDir','files']})['torrents']
 def related(self,records,name):
  result=[]
  for t in records:
   if Path(t['downloadDir']).resolve()!=Path(self.c['staging']).resolve():continue
   tops={PurePosixPath(f['name']).parts[0] for f in t['files'] if PurePosixPath(f['name']).parts}
   if name in tops or (not tops and t['name']==name):result.append(t)
  return result
 def log(self,row):
  self.results.append(row)
  if self.audit:
   from sonic import write_private
   write_private(self.audit,{'updated':time.time(),'results':self.results})
 def run(self,only_hash=None,names=None):
  from sonic import EXTENSIONS
  nas=pinned_nas(Path(self.c['destination']),self.c['expected_source']);local=directory(Path(self.c['staging']))
  try:
   self.recover(local)
   records=self.torrents();candidates={}
   hashes=[only_hash] if only_hash else [n for n in os.listdir(nas) if re.fullmatch('[a-f0-9]{40}',n)]
   for h in hashes:
    try:fd=directory(PurePosixPath(h),base_fd=nas)
    except OSError:continue
    try:
     for name in os.listdir(fd):candidates.setdefault(name,[]).append(h)
    finally:os.close(fd)
   for name in (names if names is not None else os.listdir(local)):
    if not isinstance(name,str) or '/' in name or name in ('.','..') or name.startswith('.'):continue
    try:
     related=self.related(records,name)
     if any(t['percentDone']<1 or t['status'] in (1,2,3,4) for t in related):raise ValueError('Незавершённая загрузка сохранена локально')
     try:os.stat(name,dir_fd=local,follow_symlinks=False)
     except FileNotFoundError:
      ids=[t['hashString'] for t in related]
      if ids:self.d.rpc('torrent-stop',{'ids':ids});self.d.rpc('torrent-remove',{'ids':ids,'delete-local-data':False})
      self.log({'name':name,'removed_bytes':0,'already_absent':True});continue
     rows=inventory(local,name);audio=[r for r in rows if r[0].suffix.lower() in EXTENSIONS]
     if not audio:raise ValueError('Нет музыки для сверки; локальные данные сохранены')
     hashes_local={};match=None
     for h in candidates.get(name,[]):
      valid=True
      for rel,fingerprint,_ in audio:
       source=open_file(local,rel);target=None
       try:
        target=open_file(nas,PurePosixPath(h)/rel);s=os.fstat(source);t=os.fstat(target)
        if not stat.S_ISREG(t.st_mode) or t.st_size!=s.st_size:valid=False;break
        if rel not in hashes_local:hashes_local[rel]=digest(source)
        if hashes_local[rel]!=digest(target):valid=False;break
        after=os.fstat(source)
        if [after.st_ino,after.st_size,after.st_mtime_ns]!=fingerprint:raise ValueError('Локальный файл изменился во время проверки')
       except FileNotFoundError:valid=False;break
       finally:
        os.close(source)
        if target is not None:os.close(target)
      if valid:match=h;break
     if not match:raise ValueError('Полная совпадающая копия на NAS не найдена; данные сохранены')
     # Recheck before stopping/removing only completed matching local jobs.
     related=self.related(self.torrents(),name)
     if any(t['percentDone']<1 or t['status'] in (1,2,3,4) for t in related):raise ValueError('Загрузка возобновилась; очистка отменена')
     if inventory(local,name)!=rows:raise ValueError('Состав файлов изменился; очистка отменена')
     ids=[t['hashString'] for t in related]
     if ids:self.d.rpc('torrent-stop',{'ids':ids});self.d.rpc('torrent-remove',{'ids':ids,'delete-local-data':False})
     quarantine='.sonic-cleanup-'+secrets.token_hex(16);rename_new(local,name,local,quarantine)
     receipt={'name':name,'nas_hash':match,'verified_audio_files':len(audio),'bytes':sum(r[2] for r in rows),'local_quarantine':quarantine,'state':'verified','audio_sha256':{str(k):v.hex() for k,v in hashes_local.items()}}
     self.log(dict(receipt))
     purge(local,quarantine);receipt.update(state='removed',removed_bytes=receipt['bytes']);self.log(receipt)
     print('Verified NAS; removed local:',name,receipt['bytes'],flush=True)
    except Exception as e:self.log({'name':name,'state':'retained','error':str(e) if isinstance(e,ValueError) else type(e).__name__});print('Retained local:',name,self.results[-1]['error'],flush=True)
  finally:os.close(local);os.close(nas)
  return self.results

 def partial(self,name,trash_root=None):
  """Recover matching files even when a user already moved one disc to trash."""
  from sonic import EXTENSIONS
  if not isinstance(name,str) or not name or Path(name).name!=name or name in ('.','..') or name.startswith('.'):raise ValueError('Недопустимый каталог очистки')
  nas=pinned_nas(Path(self.c['destination']),self.c['expected_source']);local=directory(Path(self.c['staging']));trash=None
  try:
   self.recover(local)
   related=self.related(self.torrents(),name)
   if any(t['percentDone']<1 or t['status'] in (1,2,3,4) for t in related):return []
   rows=inventory(local,name);audio=[r for r in rows if r[0].suffix.lower() in EXTENSIONS];saved=[]
   if trash_root:
    trash=directory(Path(trash_root));st=os.fstat(trash)
    if st.st_uid!=os.getuid() or st.st_mode&0o077:raise ValueError('Небезопасная корзина')
    for entry in os.listdir(trash):
     if not re.fullmatch('[a-f0-9]{32}',entry):continue
     fd=directory(PurePosixPath(entry),base_fd=trash)
     try:
      mf=os.open('manifest.json',os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
      with os.fdopen(mf) as f:record=json.load(f)
      rel=PurePosixPath(record['relative'])
      if record.get('state')=='trashed' and record.get('payload_complete') and record.get('library_root')==str(self.d.lib.root) and not rel.is_absolute() and '..' not in rel.parts:saved.append((entry,rel))
     finally:os.close(fd)
   hashes=[]
   for h in os.listdir(nas):
    if not re.fullmatch('[a-f0-9]{40}',h):continue
    fd=None
    try:
     fd=directory(PurePosixPath(h),base_fd=nas);os.stat(name,dir_fd=fd,follow_symlinks=False);hashes.append(h)
    except (FileNotFoundError,NotADirectoryError):pass
    finally:
     if fd is not None:os.close(fd)
   removed=[];stopped=False
   for rel,fingerprint,blocks in audio:
    source=open_file(local,rel);proof=None
    try:
     source_hash=None
     for h in hashes:
      target=None
      try:
       target=open_file(nas,PurePosixPath(h)/rel)
       if os.fstat(target).st_size!=fingerprint[1]:continue
       if source_hash is None:source_hash=digest(source)
       if digest(target)==source_hash:proof={'kind':'nas','hash':h};break
      except (FileNotFoundError,NotADirectoryError):pass
      finally:
       if target is not None:os.close(target)
     if not proof and trash is not None:
      for entry,old in saved:
       if len(old.parts)<3 or old.parts[0]!='Torrents' or not re.fullmatch('[a-f0-9]{40}',old.parts[1]):continue
       expected=PurePosixPath('Torrents')/old.parts[1]/rel
       try:tail=expected.relative_to(old)
       except ValueError:continue
       target=None
       try:
        target=open_file(trash,PurePosixPath(entry)/'payload'/tail)
        if not stat.S_ISREG(os.fstat(target).st_mode) or os.fstat(target).st_size!=fingerprint[1]:continue
        if source_hash is None:source_hash=digest(source)
        if digest(target)==source_hash:proof={'kind':'trash','id':entry};break
       except (FileNotFoundError,NotADirectoryError):pass
       finally:
        if target is not None:os.close(target)
     after=os.fstat(source)
     if [after.st_ino,after.st_size,after.st_mtime_ns]!=fingerprint:raise ValueError('Файл изменился во время проверки')
    finally:os.close(source)
    if not proof:continue
    current=self.related(self.torrents(),name)
    if any(t['percentDone']<1 or t['status'] in (1,2,3,4) for t in current):raise ValueError('Загрузка возобновилась')
    if not stopped:
     ids=[t['hashString'] for t in current]
     if ids:self.d.rpc('torrent-stop',{'ids':ids});self.d.rpc('torrent-remove',{'ids':ids,'delete-local-data':False})
     stopped=True
    parent=directory(rel.parent,base_fd=local)
    try:
     s=os.stat(rel.name,dir_fd=parent,follow_symlinks=False)
     if [s.st_ino,s.st_size,s.st_mtime_ns]!=fingerprint:raise ValueError('Файл изменился')
     q='.sonic-cleanup-'+secrets.token_hex(16);rename_new(parent,rel.name,parent,q)
     self.log({'name':str(rel),'state':'verified','proof':proof,'quarantine':str(rel.parent/q)});purge(parent,q)
     row={'name':str(rel),'state':'removed','removed_bytes':blocks,'proof':proof,'sha256':source_hash.hex(),'quarantine':str(rel.parent/q)};self.log(row);removed.append(row)
    finally:os.close(parent)
   try:remaining=inventory(local,name);exists=True
   except FileNotFoundError:remaining=[];exists=False
   if exists and audio and not any(r[0].suffix.lower() in EXTENSIONS for r in remaining):
    current=self.related(self.torrents(),name)
    if not any(t['percentDone']<1 or t['status'] in (1,2,3,4) for t in current):
     q='.sonic-cleanup-'+secrets.token_hex(16);rename_new(local,name,local,q);purge(local,q)
     self.log({'name':name,'state':'removed','removed_bytes':sum(r[2] for r in remaining),'non_audio_only':True})
   print('Partial verified cleanup:',name,'files',len(removed),'remaining audio',sum(r[0].suffix.lower() in EXTENSIONS for r in remaining),flush=True)
   return removed
  finally:
   os.close(local);os.close(nas)
   if trash is not None:os.close(trash)
