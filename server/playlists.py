"""Per-account playlists, atomic updates and optimistic per-list revisions."""
import copy,hashlib,json,threading
from pathlib import Path
class Conflict(ValueError):pass
class Playlists:
 def __init__(self,root):self.root=Path(root);self.lock=threading.Lock()
 def sync(self,user,body=None):
  path=self.root/(hashlib.sha256(user.encode()).hexdigest()+'.json')
  with self.lock:
   data=json.loads(path.read_text()) if path.exists() else {'lists':{},'deleted':{}}
   if body is not None:
    changes=body.get('changes',[]);deleted=body.get('deleted',[])
    if not isinstance(changes,list) or not isinstance(deleted,list) or len(changes)+len(deleted)>1000:raise ValueError('Слишком много изменений')
    seen=set();new=copy.deepcopy(data)
    for item,remove in [(x,False) for x in changes]+[(x,True) for x in deleted]:
     if not isinstance(item,dict):raise ValueError('Некорректный плейлист')
     identifier=item.get('id');revision=item.get('revision',0)
     if not isinstance(identifier,str) or not 1<=len(identifier)<=128 or identifier in seen or type(revision)!=int:raise ValueError('Некорректный идентификатор')
     seen.add(identifier);old=data['lists'].get(identifier);version=old['revision'] if old else data['deleted'].get(identifier,0)
     if revision!=version:raise Conflict('Плейлист изменён на другом устройстве')
     if remove:new['lists'].pop(identifier,None);new['deleted'][identifier]=version+1
     else:
      name=item.get('name');ids=item.get('ids')
      if not isinstance(name,str) or not name.strip() or len(name)>200 or not isinstance(ids,list) or len(ids)>10000 or any(not isinstance(i,str) or len(i)>128 for i in ids):raise ValueError('Некорректное содержимое плейлиста')
      new['lists'][identifier]={'id':identifier,'name':name.strip(),'ids':list(dict.fromkeys(ids)),'revision':version+1};new['deleted'].pop(identifier,None)
    if len(new['lists'])>1000:raise ValueError('Достигнут лимит плейлистов')
    from sonic import write_private
    write_private(path,new);data=new
   return {'lists':list(data['lists'].values()),'deleted':data['deleted']}
