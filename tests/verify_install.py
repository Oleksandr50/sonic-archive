#!/usr/bin/env python3
"""Destructive only to the NEW test instance requested by --directory. Prints no secrets."""
import argparse,hashlib,json,os,re,subprocess,sys,time,urllib.request,urllib.error
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--port',type=int,default=18996);p.add_argument('--service-name',default='sonic-archive-release-test');a=p.parse_args()
source=Path(__file__).resolve().parents[1];service=a.service_name;base='http://127.0.0.1:'+str(a.port)
command=[sys.executable,str(source/'install.py'),'--directory',str(a.directory),'--port',str(a.port),'--service-name',service,'--host','127.0.0.1','--url-host','localhost']
r=subprocess.run(command,capture_output=True,text=True);assert r.returncode==0,r.stderr
match=re.search(r'Temporary password: (\S+)',r.stdout);assert match,'Expected fresh install';temporary=match[1];assert len(temporary)>=32
checks=[]
def passed(name):checks.append(name);print('PASS:',name,flush=True)
def api(path,body=None,token=None,expected=200):
    req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+token} if token else {})})
    try:
        with urllib.request.urlopen(req,timeout=15) as response:status=response.status;data=json.load(response)
    except urllib.error.HTTPError as e:status=e.code;data=json.load(e)
    assert status==expected,(path,status,data,expected)
    return data
passed('archive installer started an ordinary-user service with an empty library')
t=api('/login',{'login':'admin','password':temporary})['token']
for path in ('/catalog','/me','/accounts','/favorites','/playlists','/personal'):api(path,token=t,expected=403)
api('/accounts',{'action':'create'},t,403);api('/change-password',{'password':temporary},t,400)
passed('mandatory change blocks protected GET/POST APIs and password reuse')
permanent='Test-'+os.urandom(20).hex()
api('/change-password',{'password':permanent},t);api('/catalog',token=t,expected=401)
api('/login',{'login':'admin','password':temporary},expected=401)
t=api('/login',{'login':'admin','password':permanent})['token']
assert not api('/catalog',token=t)['tracks']
passed('new password works; temporary password and session are invalid')
second='Second-'+os.urandom(20).hex();accounts=api('/accounts',{'action':'create','login':'family','name':'Family','password':second},t)['users'];uid=next(x['id'] for x in accounts if x['login']=='family')
u=api('/login',{'login':'family','password':second})['token'];api('/accounts',token=u,expected=403);api('/accounts',{'action':'role','id':uid,'role':'admin'},u,403)
api('/favorites',{'changes':[{'id':'test-track','liked':True}]},t);assert not api('/favorites',token=u)['likes']
api('/playlists',{'changes':[{'id':'private','name':'Private','ids':['test-track'],'revision':0}]},t);assert not api('/playlists',token=u)['lists']
api('/personal',{'history':[{'id':'test-track','at':time.time()*1000}],'preferences':{'language':'pl'}},t);assert not api('/personal',token=u)['history']
passed('normal role denied admin APIs; favorites, playlists and history isolated')
api('/accounts',{'action':'role','id':uid,'role':'admin'},t);api('/catalog',token=u,expected=401)
u=api('/login',{'login':'family','password':second})['token'];api('/accounts',token=u)
api('/accounts',{'action':'role','id':uid,'role':'user'},t)
adminid=next(x['id'] for x in accounts if x['login']=='admin');api('/accounts',{'action':'role','id':adminid,'role':'user'},t,400)
passed('second administrator promotion works; role change revokes sessions; last admin protected')
protected=[a.directory/'instance.json',a.directory/'data/users.json',*list((a.directory/'data').glob('personal/*.json')),*list((a.directory/'data').glob('playlists/*.json')),*list((a.directory/'data').glob('favorites/*.json'))]
before={str(x):x.read_bytes() for x in protected}
r=subprocess.run(command,capture_output=True,text=True);assert r.returncode==0 and 'Temporary password:' not in r.stdout;assert all(Path(x).read_bytes()==v for x,v in before.items())
passed('repeat installer preserves account hashes, configuration and private data')
conflict=command.copy();conflict[conflict.index('--port')+1]=str(a.port+1);assert subprocess.run(conflict,capture_output=True).returncode!=0
assert all(Path(x).read_bytes()==v for x,v in before.items())
passed('conflicting repeat install refuses without changing data')
for x in a.directory.rglob('*'):
    if x.is_file():assert temporary.encode() not in x.read_bytes(),'Plaintext temporary password persisted'
log=subprocess.check_output(['journalctl','--user','-u',service+'.service','--no-pager'],text=True);assert temporary not in log
assert (a.directory/'data/users.json').stat().st_mode&0o077==0
passed('no plaintext temporary password in installation or journal; account file private')
# Save only test credentials outside the release, mode 0600, for the browser test.
secret=a.directory.parent/(a.directory.name+'-test-access.json');fd=os.open(secret,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as f:json.dump({'login':'admin','password':permanent,'token':t,'base':base},f)
(a.directory.parent/(a.directory.name+'-checks.json')).write_text(json.dumps(checks,indent=2)+'\n')
