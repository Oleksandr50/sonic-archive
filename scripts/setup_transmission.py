"""Create a private user profile. Does not install packages or start services."""
import argparse,json,os,secrets,shutil,socket,re
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('installation',type=Path)
parser.add_argument('port',type=int,nargs='?',default=19091)
a=parser.parse_args();os.umask(0o077)
root=a.installation.expanduser().resolve(strict=True);data=root/'data';cfg=data/'tx-profile'
unit=Path.home()/'.config/systemd/user/sonic-transmission-user.service'
auth=data/f'transmission-{a.port}.auth';daemon=shutil.which('transmission-daemon')
if os.getuid()==0 or not daemon or not 1024<=a.port<=65535 or not re.fullmatch(r'/[A-Za-z0-9_./-]+',str(root)) or not re.fullmatch(r'/[A-Za-z0-9_./-]+',daemon):parser.error('Use a regular login, simple absolute paths, installed daemon and a free port >= 1024')
if not (root/'instance.json').is_file() or data.is_symlink() or not data.is_dir() or data.stat().st_uid!=os.getuid() or any(p.exists() or p.is_symlink() for p in (cfg,auth,unit)):parser.error('Invalid installation or existing configuration; nothing overwritten')
with socket.socket() as sock:sock.bind(('127.0.0.1',a.port))
stage=data/'incomplete';stage.mkdir(mode=0o700,exist_ok=True)
if stage.is_symlink() or stage.stat().st_mode&0o077:parser.error('Private staging directory required')
cfg.mkdir();unit.parent.mkdir(parents=True,exist_ok=True)
secret=secrets.token_urlsafe(36)
settings={'rpc-bind-address':'127.0.0.1','rpc-port':a.port,'rpc-enabled':True,'rpc-authentication-required':True,'rpc-username':'sonic','rpc-password':secret,'rpc-whitelist-enabled':True,'rpc-whitelist':'127.0.0.1','download-dir':str(stage),'port-forwarding-enabled':False,'peer-port-random-on-start':True,'start-added-torrents':False}
with (cfg/'settings.json').open('x') as out:json.dump(settings,out)
with auth.open('x') as out:out.write('sonic:'+secret+'\n')
with unit.open('x') as out:out.write(f"""[Unit]
Description=Sonic Archive private Transmission
After=network.target
[Service]
ExecStart={daemon} -f -g {cfg} -r 127.0.0.1 -p {a.port} -t -a 127.0.0.1 -M
Restart=on-failure
UMask=0077
NoNewPrivileges=yes
[Install]
WantedBy=default.target
""")
print('Profile created. RPC: 127.0.0.1:%d. Start sonic-transmission-user.service manually.'%a.port)
