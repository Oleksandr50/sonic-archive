"""Catalogue IDs -> verified write aliases -> reversible local trash. Never follows links."""
import copy,ctypes,errno,hashlib,json,os,re,secrets,stat,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path,PurePosixPath
from safe_import import directory

def ident(path):return hashlib.sha256(('folder:'+path).encode()).hexdigest()[:32]
def rename_new(fd,old,destfd,new):
 libc=ctypes.CDLL(None,use_errno=True)
 if libc.renameat2(fd,os.fsencode(old),destfd,os.fsencode(new),1):
  code=ctypes.get_errno();raise OSError(code,os.strerror(code))
def regular_tree(fd,name):
 if name.lower() in ('backups','.backups','sonic-archive-backups','.sonic-archive-trash') or name.startswith(('.sonic-delete-','.sonic-restore-')):raise ValueError('Папка содержит служебные данные или резервную копию')
 s=os.stat(name,dir_fd=fd,follow_symlinks=False)
 if s.st_dev!=os.fstat(fd).st_dev:raise ValueError('Nested mount')
 if stat.S_ISREG(s.st_mode):return s.st_size
 if not stat.S_ISDIR(s.st_mode):raise ValueError('Символические ссылки и специальные файлы запрещены')
 child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
 try:return sum(regular_tree(child,n) for n in os.listdir(child))
 finally:os.close(child)
def copy_node(srcfd,name,dstfd,target):
 before=os.stat(name,dir_fd=srcfd,follow_symlinks=False)
 if stat.S_ISDIR(before.st_mode):
  os.mkdir(target,0o700,dir_fd=dstfd);a=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=srcfd);b=os.open(target,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=dstfd)
  try:
   names=sorted(os.listdir(a))
   for n in names:copy_node(a,n,b,n)
   if sorted(os.listdir(a))!=names:raise ValueError('Папка изменилась во время операции')
  finally:os.close(a);os.close(b)
 elif stat.S_ISREG(before.st_mode):
  a=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=srcfd);b=os.open(target,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=dstfd)
  try:
   source=hashlib.sha256()
   while True:
    block=os.read(a,1024*1024)
    if not block:break
    source.update(block);view=memoryview(block)
    while view:view=view[os.write(b,view):]
   os.fsync(b);os.lseek(b,0,0);dest=hashlib.sha256()
   while True:
    block=os.read(b,1024*1024)
    if not block:break
    dest.update(block)
   after=os.fstat(a)
   if source.digest()!=dest.digest() or (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError('Файл изменился во время копирования')
  finally:os.close(a);os.close(b)
 else:raise ValueError('Неподдерживаемый тип файла')
def purge(fd,name):
 s=os.stat(name,dir_fd=fd,follow_symlinks=False)
 if stat.S_ISDIR(s.st_mode):
  child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
  try:
   for n in os.listdir(child):purge(child,n)
  finally:os.close(child)
  os.rmdir(name,dir_fd=fd)
 else:os.unlink(name,dir_fd=fd)

class FileManager:
 def __init__(self,lib,downloads,config):
  self.lib=lib;self.downloads=downloads;self.c=json.loads(Path(config).read_text());self.trash=Path(self.c['trash']);self.jobs={};self.lock=threading.RLock();self.pool=ThreadPoolExecutor(max_workers=1)
  if self.trash.resolve().is_relative_to(self.lib.root.resolve()):raise ValueError('Корзина должна быть вне библиотеки')
 def catalogue(self):
  with self.lib.lock:tracks=list(self.lib.tracks);paths={i:p.relative_to(self.lib.root).as_posix() for i,p in self.lib.files.items() if p.is_relative_to(self.lib.root)}
  titles={}
  try:
   saved=json.loads(self.downloads.state.read_text())
   titles={h:j.get('name') for h,j in saved['jobs'].items()}
  except (OSError,ValueError,AttributeError):pass
  folders={}
  for t in tracks:
   rel=t['folder'];parts=PurePosixPath(rel).parts
   for i in range(1,len(parts)+1):
    path='/'.join(parts[:i])
    if path in ('.','Torrents'):continue
    folders.setdefault(path,{'id':ident(path),'path':path,'label':self.label(path,t,titles),'count':0,'protected':self.protected(path)})['count']+=1
  for f in folders.values():
   if f['path'].startswith('@'):
    sid,_,tail=f['path'][1:].partition('/');source=next((s for s in getattr(self.lib,'sources',None).data['sources'] if s['id']==sid),None) if hasattr(self.lib,'sources') else None
    f['full_path']=str(Path(source['path'])/tail) if source else f['path']
   else:f['full_path']=str(self.lib.root/f['path'])
  return {'root':str(self.lib.root),'folders':list(folders.values()),'tracks':[{'id':t['id'],'folder':t['folder'],'title':t['title'],'path':paths.get(t['id']),'full_path':str(self.lib.files[t['id']]) if t['id'] in self.lib.files else None} for t in tracks]}
 def label(self,rel,t,titles):
  p=rel.split('/')
  if p[0].startswith('@'):return t.get('source_name','Дополнительный источник')+(' / '+' / '.join(p[1:]) if len(p)>1 else '')
  if len(p)>=2 and p[0]=='Torrents' and re.fullmatch('[a-fA-F0-9]{40}',p[1]):
   return ' / '.join(p[2:]) or titles.get(p[1]) or (t.get('album') if t.get('album')!='Без альбома' else None) or 'Импортированный альбом'
  return ' / '.join(p)
 def protected(self,rel):
  p=PurePosixPath(rel)
  return str(p).startswith('@') or str(p) in ('.','Torrents') or (len(p.parts)==2 and p.parts[0]=='Torrents' and bool(re.fullmatch('[a-fA-F0-9]{40}',p.parts[1]))) or any(n.lower() in ('backups','.backups','sonic-archive-backups','.sonic-archive-trash') or n.startswith(('.sonic-delete-','.sonic-restore-')) for n in p.parts)
 def resolve(self,item):
  if not isinstance(item,dict):raise ValueError('Нужен идентификатор каталога')
  if item.get('kind')=='folder':
   record=next((f for f in self.catalogue()['folders'] if f['id']==item.get('id')),None)
   if not record:raise ValueError('Папка отсутствует в каталоге')
   rel=record['path']
  elif item.get('kind')=='track':
   with self.lib.lock:p=self.lib.files.get(item.get('id'))
   if p is None:raise ValueError('Файл отсутствует в каталоге')
   
   if not p.is_relative_to(self.lib.root):raise ValueError('Для дополнительного источника не настроен безопасный путь записи')
   rel=p.relative_to(self.lib.root).as_posix()
  else:raise ValueError('Неизвестный тип элемента')
  if self.protected(rel):raise ValueError('Удаление служебного корня запрещено')
  return rel
 def active(self,rel):
  p=PurePosixPath(rel).parts
  if len(p)<2 or p[0]!='Torrents':return
  h=p[1]
  try:
   current=self.downloads.rpc('torrent-get',{'fields':['hashString','percentDone','status']})['torrents']
   if any(t['hashString']==h and (t['percentDone']<1 or t['status'] in [1,2,3,4]) for t in current):raise ValueError('Файлы активной загрузки изменять нельзя')
   saved=json.loads(self.downloads.state.read_text())
   if h in saved['jobs'] and not saved['jobs'][h].get('imported'):raise ValueError('Импорт загрузки ещё не завершён')
  except ValueError:raise
  except Exception:raise ValueError('Не удалось проверить активные загрузки; изменение отменено')
 def write_root(self,rel):
  parts=PurePosixPath(rel)
  if parts.is_absolute() or '..' in parts.parts:raise ValueError('Небезопасный путь')
  matches=[m for m in self.c['mappings'] if not m['prefix'] or rel.startswith(m['prefix']+'/')]
  if not matches:raise ValueError('Для этого пути не настроена безопасная запись')
  m=max(matches,key=lambda x:len(x['prefix']));root=Path(m['write'])
  # stat/scandir triggers automount before verifying the pinned descriptor.
  os.stat(root)
  with os.scandir(root) as entries:next(entries,None)
  fd=directory(root)
  try:
   if m.get('expected_source'):
    mountid=next(s.split()[1] for s in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if s.startswith('mnt_id:'))
    line=next(s for s in Path('/proc/self/mountinfo').read_text().splitlines() if s.split()[0]==mountid);a,b=line.split(' - ',1);fs,source,opts=b.split()[:3]
    if (mountid!=m['expected_source'].get('mount') if isinstance(m['expected_source'],dict) else fs!='cifs' or source!=m['expected_source']) or 'rw' not in opts.split(',') or 'rw' not in a.split()[5].split(','):raise ValueError('Ожидаемое CIFS-монтирование недоступно для записи')
   elif not m.get('allow_local'):raise ValueError('Путь записи не проверен')
   sub=rel[len(m['prefix']):].lstrip('/') if m['prefix'] else rel
   if not sub:raise ValueError('Корень записи защищён')
   return fd,PurePosixPath(sub)
  except BaseException:os.close(fd);raise
 def local_trash(self):
  fd=directory(self.trash,create=True)
  if os.fstat(fd).st_uid!=os.getuid() or os.fstat(fd).st_mode&0o077:os.close(fd);raise ValueError('Корзина должна принадлежать службе и иметь права 0700')
  return fd
 def manifest(self,entry,record):
  root=self.local_trash();fd=None;temp='.manifest-'+secrets.token_hex(12)
  try:
   fd=os.open(entry,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=root)
   out=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
   with os.fdopen(out,'w') as f:json.dump(record,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
   os.replace(temp,'manifest.json',src_dir_fd=fd,dst_dir_fd=fd);os.fsync(fd)
  finally:
   if fd is not None:os.close(fd)
   os.close(root)
 def move(self,rel):
  self.active(rel);root,sub=self.write_root(rel);parent=None;local=None;box=None;quarantine='.sonic-delete-'+secrets.token_hex(16);entry=secrets.token_hex(16);moved=False
  try:
   parent=directory(sub.parent,base_fd=root);size=regular_tree(parent,sub.name)
   local=self.local_trash();v=os.fstatvfs(local)
   if size>v.f_bavail*v.f_frsize:raise ValueError('Недостаточно места в корзине Ubuntu')
   os.mkdir(entry,0o700,dir_fd=local);box=os.open(entry,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=local)
   record={'id':entry,'library_root':str(self.lib.root),'relative':rel,'quarantine':str(sub.parent/quarantine),'state':'prepared','created':time.time(),'size':size}
   self.manifest(entry,record);rename_new(parent,sub.name,parent,quarantine);moved=True
   record['state']='copying';self.manifest(entry,record)
   copy_node(parent,quarantine,box,'payload');record['state']='copied';record['payload_complete']=True;self.manifest(entry,record)
   try:purge(parent,quarantine);record['state']='trashed'
   except OSError:record['warning']='Копия в корзине полная; служебный остаток на NAS сохранён'
   self.manifest(entry,record)
   return {'path':rel,'ok':True,'trash_id':entry,'warning':record.get('warning')}
  except BaseException as error:
   returned=not moved
   if moved and not record.get('payload_complete'):
    try:rename_new(parent,quarantine,parent,sub.name);returned=True
    except OSError:pass
   if box is not None:
    record['state']='returned' if returned else 'error';record['error']='Операция не завершена; доступно восстановление';self.manifest(entry,record)
    if returned:
     try:purge(box,'payload')
     except FileNotFoundError:pass
     except OSError:pass
   raise error
  finally:
   for fd in [box,local,parent,root]:
    if fd is not None:os.close(fd)
 def restore(self,entry):
  if not isinstance(entry,str) or not re.fullmatch('[a-f0-9]{32}',entry):raise ValueError('Некорректный идентификатор корзины')
  local=self.local_trash();box=os.open(entry,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=local);root=None;parent=None
  try:
   mf=os.open('manifest.json',os.O_RDONLY|os.O_NOFOLLOW,dir_fd=box)
   with os.fdopen(mf) as f:record=json.load(f)
   if record.get('library_root')!=str(self.lib.root):raise ValueError('Запись относится к другой музыкальной библиотеке')
   rel=record['relative']
   if self.protected(rel):raise ValueError('Защищённый путь')
   self.active(rel);root,sub=self.write_root(rel);parent=directory(sub.parent,create=True,base_fd=root)
   try:os.stat(sub.name,dir_fd=parent,follow_symlinks=False)
   except FileNotFoundError:pass
   else:raise ValueError('Исходный путь уже занят; перезапись запрещена')
   q=PurePosixPath(record['quarantine'])
   if q.parent!=sub.parent or not re.fullmatch(r'\.sonic-delete-[a-f0-9]{32}',q.name):raise ValueError('Некорректная запись восстановления')
   if not record.get('payload_complete') and record['state'] in ('copying','copied','error','prepared'):
    try:
     original_parent=directory(q.parent,base_fd=root)
     try:rename_new(original_parent,q.name,parent,sub.name)
     finally:os.close(original_parent)
     record['state']='restored';self.manifest(entry,record);return {'path':rel,'ok':True}
    except FileNotFoundError:pass
   temp='.sonic-restore-'+secrets.token_hex(16);copy_node(box,'payload',parent,temp);rename_new(parent,temp,parent,sub.name)
   record['state']='restored';self.manifest(entry,record);return {'path':rel,'ok':True}
  finally:
   for fd in [parent,root,box,local]:
    if fd is not None:os.close(fd)
 def erase(self,entry):
  if not isinstance(entry,str) or not re.fullmatch('[a-f0-9]{32}',entry):raise ValueError('Некорректный идентификатор корзины')
  root=self.local_trash();box=None
  try:
   try:box=os.open(entry,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=root)
   except FileNotFoundError:return {'path':entry,'ok':True,'permanent':True,'already_absent':True}
   mf=os.open('manifest.json',os.O_RDONLY|os.O_NOFOLLOW,dir_fd=box)
   with os.fdopen(mf) as f:record=json.load(f)
   if record.get('library_root')!=str(self.lib.root):raise ValueError('Другая библиотека')
   if record['state'] not in ('trashed','restored','returned'):raise ValueError('Незавершённую операцию сначала нужно восстановить')
   # Permanent removal is restricted to the private local trash entry.
   os.close(box);box=None;purge(root,entry)
   return {'path':record['relative'],'ok':True,'permanent':True}
  finally:
   if box is not None:os.close(box)
   os.close(root)
 def list_trash(self):
  result=[]
  if not self.trash.exists():return result
  fd=self.local_trash()
  try:
   for name in os.listdir(fd):
    if not re.fullmatch('[a-f0-9]{32}',name):continue
    box=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
    try:
     mf=os.open('manifest.json',os.O_RDONLY|os.O_NOFOLLOW,dir_fd=box)
     with os.fdopen(mf) as f:r=json.load(f)
     if r.get('library_root')==str(self.lib.root) and r['state'] not in ('restored','returned'):result.append(r)
    except (OSError,ValueError,KeyError):continue
    finally:os.close(box)
  finally:os.close(fd)
  return result
 def submit(self,body):
  if self.c.get('read_only'):raise ValueError('Тестовая библиотека открыта только для чтения')
  if body.get('confirm') is not True:raise ValueError('Требуется подтверждение')
  action=body.get('action');items=body.get('items',[])
  if action=='move' and (not hasattr(self,'relocate') or not isinstance(items,list) or any(not isinstance(i,dict) or i.get('kind')!='track' for i in items)):raise ValueError('Select tracks')
  if action not in ('trash','restore','purge','move') or not isinstance(items,list) or not 1<=len(items)<=100 or any(not isinstance(x,dict) or not isinstance(x.get('id'),str) or not re.fullmatch(r'(?:b-)?[a-f0-9]{32}' if action in ('move','trash') and x.get('kind')=='track' else '[a-f0-9]{32}',x['id']) or (action=='trash' and x.get('kind') not in ('track','folder')) for x in items):raise ValueError('Некорректный выбор')
  job=secrets.token_hex(16)
  with self.lock:self.jobs[job]={'done':False,'results':[]}
  self.pool.submit(self.run,job,action,copy.deepcopy(items));return {'job':job}
 def run(self,job,action,items):
  successful=[]
  try:
   for item in items:
    rel=None
    try:
     if action=='restore':result=self.restore(item['id'])
     elif action=='purge':result=self.erase(item['id'])
     elif action=='move':result=self.relocate(self.resolve(item),item.get('destination'))
     else:
      rel=self.resolve(item)
      if any(rel==p or rel.startswith(p+'/') for p in successful):result={'path':rel,'ok':True,'included':True}
      else:result=self.move(rel);successful.append(rel)
    except Exception as e:result={'id':item.get('id'),'path':rel or item.get('label',item.get('id')),'ok':False,'error':str(e) if isinstance(e,ValueError) else 'Нет безопасной записи или NAS недоступен; элемент оставлен на месте'}
    with self.lock:self.jobs[job]['results'].append(result)
  finally:
   if action!='purge' and any(r['ok'] for r in self.jobs[job]['results']):
    self.lib.scan();retry=threading.Timer(2.5,self.lib.scan);retry.daemon=True;retry.start()
   with self.lock:self.jobs[job]['done']=True
