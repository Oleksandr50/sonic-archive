"""Per-account favorite operations; false values prevent stale browser resurrection."""
import hashlib,json,threading
from pathlib import Path
class Favorites:
 def __init__(self,root):self.root=Path(root);self.lock=threading.Lock()
 def sync(self,user,body=None):
  path=self.root/(hashlib.sha256(user.encode()).hexdigest()+'.json')
  with self.lock:
   data=json.loads(path.read_text()) if path.exists() else {'values':{},'revision':0}
   if body is not None:
    changes=body.get('changes')
    if not isinstance(changes,list) or len(changes)>10000:raise ValueError('Некорректные изменения избранного')
    for item in changes:
     if not isinstance(item,dict) or not isinstance(item.get('id'),str) or not 1<=len(item['id'])<=128 or type(item.get('liked'))!=bool:raise ValueError('Некорректный трек избранного')
    values=dict(data['values'])
    for item in changes:values[item['id']]=item['liked']
    if len(values)>100000:raise ValueError('Слишком много записей избранного')
    data={'values':values,'revision':data['revision']+1}
    from sonic import write_private
    write_private(path,data)
   return {'likes':[k for k,v in data['values'].items() if v],'known':list(data['values']),'revision':data['revision']}
