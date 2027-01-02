import os,sys,json,hashlib,secrets
from pathlib import Path
os.umask(0o077)
import socket
for route in Path('/proc/net/route').read_text().splitlines()[1:]:
    fields=route.split()
    if fields[1]=='00000000':
        os.environ['SONIC_INGRESS']=socket.inet_ntoa(bytes.fromhex(fields[2])[::-1]);break
base=Path('/state'); users=base/'users.json'; first=base/'initial-password'
if not users.exists():
    if any(base.iterdir()):sys.exit('Non-empty state without users; restore from backup')
    pw=secrets.token_urlsafe(32); salt=secrets.token_hex(16)
    record=dict(id=secrets.token_hex(16),name='Administrator',role='admin',salt=salt,hash=hashlib.scrypt(pw.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(),must_change=True)
    with first.open('x') as out:out.write(pw+'\n')
    with users.open('x') as out:json.dump({'admin':record},out)
if not json.loads(users.read_text()).get('admin',{}).get('must_change'):first.unlink(missing_ok=True)
os.execv(sys.executable,[sys.executable,'-B','server/sonic.py','--users',str(users),'serve','--installed','--root','/empty','--host','0.0.0.0','--port','8787'])
