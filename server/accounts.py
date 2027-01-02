"""Account administration and server-side personal listening state."""
import copy,hashlib,json,re,secrets,threading,time
from pathlib import Path
from sonic import derive,write_private

MENU = ('home','albums','artists','folders','books','downloads','queue','playlists','favorites',
        'history','smart','organize','devices','settings','profiles','help')
ADMIN_MENU = ('downloads','organize')
MODES = ('full','simple','custom')
DESIGNS = ('classic','modern','nordic','industrial')


def network_allowed(user):
    # Preserve pre-0.2.5 accounts. New listeners explicitly start local-only.
    return user.get('role')=='admin' or user.get('network',True) is True

def presentation(user, prefs, strict=False):
    permitted=[k for k in MENU if user.get('role')=='admin' or k not in ADMIN_MENU or (k=='downloads' and set(user.get('permissions',[])) & {'torrent','manage','upload'})]
    result={}
    for key, choices in [('menu_mode',MODES),('preferred_design',DESIGNS),('album_view',('grid','list')),('folder_view',('grid','list'))]:
        value=prefs.get(key,choices[0])
        if strict and value not in choices:
            raise ValueError('Некорректные предпочтения')
        result[key]=value if value in choices else choices[0]
    items=prefs.get('visible_menu_items',permitted)
    if not isinstance(items,list) or len(items)>len(MENU) or any(k not in permitted for k in items):
        if strict:raise ValueError('Некорректные предпочтения')
        items=permitted if not isinstance(items,list) else items
    result['visible_menu_items']=[k for k in permitted if k=='profiles' or k in items]
    return result


class Accounts:
    def __init__(self,lib,path):
        self.lib=lib;self.path=Path(path);self.root=self.path.parent;self.lock=threading.RLock()
        changed=False
        for login,r in lib.users.items():
            if not r.get('id'):r['id']=secrets.token_hex(16);changed=True
            if not r.get('name'):r['name']=login;changed=True
        if changed:write_private(self.path,lib.users)
        # Move legacy per-login files only when there is no stable-ID file.
        # Existing stable-ID data always wins; legacy files remain as a backup.
        for login,r in lib.users.items():
            for kind in ('playlists','favorites'):
                old=self.root/kind/(hashlib.sha256(login.encode()).hexdigest()+'.json')
                new=self.root/kind/(hashlib.sha256(r['id'].encode()).hexdigest()+'.json')
                if not r.get('skip_legacy') and old.exists() and not new.exists():write_private(new,json.loads(old.read_text()))
    def identity(self,login):return self.lib.users[login]['id']
    def snapshot(self):
        return {'users':[{'id':r['id'],'login':l,'name':r['name'],'role':r.get('role','user'),'permissions':r.get('permissions',[]),'network':network_allowed(r),'must_change':bool(r.get('must_change')),'disabled':bool(r.get('disabled'))} for l,r in self.lib.users.items()]}
    def action(self,body,actor):
        with self.lock:
            records=copy.deepcopy(self.lib.users);op=body.get('action')
            if op=='create':
                login=body.get('login','');name=body.get('name','')
                if not isinstance(name,str):raise ValueError('Некорректное имя')
                name=name.strip()
                if not isinstance(login,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',login) or any(l.casefold()==login.casefold() for l in records):raise ValueError('Введите уникальный логин: буквы, цифры, точка, дефис')
                if not name or len(name)>100:raise ValueError('Введите имя до 100 символов')
                records[login]={'id':secrets.token_hex(16),'name':name,'role':'user','network':False,'skip_legacy':True}
            else:
                login=next((l for l,r in records.items() if r['id']==body.get('id')),None)
                if not login:raise ValueError('Аккаунт не найден')
            if op in ('create','reset'):
                password=body.get('password')
                if not isinstance(password,str) or not 12<=len(password)<=256:raise ValueError('Пароль должен содержать 12–256 символов')
                salt=secrets.token_hex(16);records[login].update(salt=salt,hash=derive(password,salt),must_change=(op=='reset'))
            elif op=='permissions':
                allowed=('upload','torrent','manage','trash','restore','purge')
                rights=body.get('permissions')
                if not isinstance(rights,list) or any(x not in allowed for x in rights) or records[login].get('role')=='admin':raise ValueError('Invalid permissions')
                if 'network' in body:
                    if type(body['network']) is not bool:raise ValueError('Invalid network permission')
                    records[login]['network']=body['network']
                records[login]['permissions']=sorted(set(rights))
            elif op=='role':
                role=body.get('role')
                if role not in ('admin','user'):raise ValueError('Invalid role')
                records[login]['role']=role
                records[login].pop('permissions',None)
                records[login]['network']=False
                if not any(r.get('role')=='admin' and not r.get('disabled') for r in records.values()):raise ValueError('At least one active administrator is required')
            elif op=='delete':
                if login==actor or records[login].get('role')=='admin' or records.get(actor,{}).get('role')!='admin':raise ValueError('Admin protected')
                del records[login]
            elif op=='disable':
                if type(body.get('disabled'))!=bool:raise ValueError('Укажите состояние аккаунта')
                if login==actor and body['disabled']:raise ValueError('Нельзя отключить свой аккаунт')
                records[login]['disabled']=body['disabled']
                if not any(r.get('role')=='admin' and not r.get('disabled') for r in records.values()):raise ValueError('Нужен хотя бы один активный администратор')
            else:raise ValueError('Неизвестная операция')
            write_private(self.path,records)
            with self.lib.lock:
                self.lib.users=records
                if op!='create':self.lib.sessions={k:v for k,v in self.lib.sessions.items() if v[0]!=login}
            return self.snapshot()
    def personal(self,login,body=None):
        path=self.root/'personal'/(self.identity(login)+'.json')
        with self.lock:
            state=json.loads(path.read_text()) if path.exists() else {'history':[],'preferences':{},'revision':0}
            if body is not None:
                events=body.get('history',[]);prefs=body.get('preferences',{})
                if not isinstance(events,list) or len(events)>500 or not isinstance(prefs,dict):raise ValueError('Некорректные личные данные')
                for e in events:
                    if not isinstance(e,dict) or not isinstance(e.get('id'),str) or len(e['id'])>128 or type(e.get('at')) not in (int,float) or not 0<=e['at']<=time.time()*1000+86400000:raise ValueError('Некорректная история')
                ui=presentation(self.lib.users[login],prefs,strict=True)
                allowed={'taste','dismissed','shuffle','repeat','volume','language',*ui}
                prefs={k:ui.get(k,v) for k,v in prefs.items()}
                if 'language' in prefs and prefs['language'] not in ('en','ru','pl','uk'):raise ValueError('Unsupported language')
                if set(prefs)-allowed or len(json.dumps(prefs))>100000:raise ValueError('Некорректные предпочтения')
                if 'volume' in prefs and (type(prefs['volume']) not in (int,float) or not 0<=prefs['volume']<=1):raise ValueError('Некорректная громкость')
                if any(k in prefs and type(prefs[k])!=bool for k in ('shuffle','repeat')):raise ValueError('Некорректный режим воспроизведения')
                if 'taste' in prefs and (not isinstance(prefs['taste'],str) or len(prefs['taste'])>200):raise ValueError('Некорректный жанр')
                if 'dismissed' in prefs and (not isinstance(prefs['dismissed'],list) or len(prefs['dismissed'])>10000 or any(not isinstance(x,str) or len(x)>128 for x in prefs['dismissed'])):raise ValueError('Некорректные скрытые треки')
                merged={(e['id'],e['at']):e for e in state['history']+events}
                state['history']=sorted(merged.values(),key=lambda e:e['at'],reverse=True)[:500]
                if body.get('migration'):
                    for k,v in prefs.items():state['preferences'].setdefault(k,v)
                else:state['preferences'].update(prefs)
                state['revision']+=1;write_private(path,state)
            state['preferences'].update(presentation(self.lib.users[login],state['preferences']))
            return state
