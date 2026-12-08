#!/usr/bin/env python3
import hashlib,json,os,secrets,socket,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent;c=json.loads((root/'instance.json').read_text())
if subprocess.run(['systemctl','--user','is-active','--quiet',c['service']+'.service']).returncode==0:sys.exit('Stop this installation service before recovery.')
login=sys.argv[1] if len(sys.argv)>1 else 'admin';path=root/'data/users.json';users=json.loads(path.read_text())
if login not in users or users[login].get('role')!='admin':sys.exit('Administrator not found.')
password=secrets.token_urlsafe(36);salt=secrets.token_hex(16)
users[login].update(salt=salt,hash=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(),must_change=True,disabled=False)
tmp=path.with_suffix('.tmp');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as f:json.dump(users,f)
os.replace(tmp,path)
print('Temporary password: '+password)
