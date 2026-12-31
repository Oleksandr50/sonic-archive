#!/usr/bin/env python3
"""Install an isolated ordinary-user systemd service. No root privileges needed."""
import argparse,hashlib,json,os,re,secrets,shutil,socket,subprocess,sys,time,urllib.request,urllib.error
from pathlib import Path
ap=argparse.ArgumentParser(description=__doc__)
from easy import choose,check_boot,probe_url
ap.add_argument('--no-service',action='store_true',help='Install only; launch python3 run.py manually without systemd')
ap.add_argument('--wizard',action='store_true')
ap.add_argument('--directory',type=Path);ap.add_argument('--port',type=int,default=8787)
ap.add_argument('--host',default='0.0.0.0');ap.add_argument('--url-host',default=socket.gethostname())
ap.add_argument('--archive',type=Path,help='Existing local folder or OS-mounted music share')
ap.add_argument('--service-name',default='sonic-archive');a=ap.parse_args()
def die(s):sys.exit(s)
if os.geteuid()==0:die('Run as the ordinary account that will run Sonic Archive, without sudo.')
if sys.version_info<(3,10):die('Python 3.10 or newer required.')
if a.no_service and a.wizard:die('Use --no-service with --directory, not --wizard')
for tool in (('ffmpeg','ffprobe') if a.no_service else ('ffmpeg','ffprobe','systemctl')):
    if not shutil.which(tool):die('Missing dependency: '+tool+'; install with sudo apt install python3 ffmpeg')
lang=choose(a) if a.wizard or len(sys.argv)==1 else 'en'
if not a.directory:die('--directory required')
if not a.wizard and a.host not in ('0.0.0.0','') and '--url-host' not in sys.argv and not any(x.startswith('--url-host=') for x in sys.argv):a.url_host=a.host
if not 1024<=a.port<=65535 or not re.fullmatch(r'[a-zA-Z0-9_.-]+',a.service_name) or not re.fullmatch(r'[a-zA-Z0-9_.-]+',a.url_host):die('Invalid port, URL hostname or service name.')
def ctl(*args,check=True):return subprocess.run(['systemctl','--user',*args],check=check,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
    if not a.no_service:ctl('show-environment')
except subprocess.CalledProcessError:die('A user systemd session is required. Log in through SSH as the installation user.')
dest=a.directory.expanduser().resolve();source=Path(__file__).resolve().parent
if dest.is_relative_to(source):die('Choose an installation outside the extracted source tree.')
if any(x in str(dest) for x in ('\n','\r','\\')):die('Unsupported installation path.')
unit=Path.home()/'.config/systemd/user'/(a.service_name+'.service')
if dest.exists():
    marker=dest/'instance.json'
    if not marker.is_file():die('Directory already exists; left unchanged.')
    c=json.loads(marker.read_text())
    if c.get('installer')!='sonic-archive-1' or c['port']!=a.port or c['service']!=a.service_name or c['host']!=a.host:die('Existing installation differs; left unchanged.')
    print('Existing installation preserved. No passwords, data, configuration or code were reset.');sys.exit(0)
if not a.no_service and unit.exists():die('Service name already exists; left unchanged.')
with socket.socket() as sock:
    try:sock.bind((a.host,a.port))
    except OSError:die('Port unavailable; existing services left unchanged.')
password=secrets.token_urlsafe(36);salt=secrets.token_hex(16)
hashed=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
created=False
try:
    shutil.copytree(source,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'));created=True
    (dest/'data').mkdir(mode=0o700);(dest/'music').mkdir()
    def private(path,value):
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:json.dump(value,f)
    if a.archive:
        folder=a.archive.expanduser().resolve(strict=True)
        if not folder.is_dir() or not os.access(folder,os.R_OK|os.X_OK) or folder==Path('/') or dest.is_relative_to(folder) or folder.is_relative_to(dest):raise ValueError('Unsafe archive')
        sys.path.insert(0,str(dest/'server'))
        from archive_setup import Archive
        from mounts import directory_mount
        info=directory_mount(folder)
        kind={'nfs':'nfs','nfs4':'nfs','cifs':'smb','smb3':'smb'}.get(info['fstype'],'local')
        private(dest/'data/archive-roots.json',[str(folder)])
        Archive(dest/'data',dest/'music',False).action(dict(action='save',path=str(folder),kind=kind,source=info['source']))
    if lang!='en':
        app=dest/'dist/app.js'
        app.write_text(app.read_text().replace("getItem(key+'language')||'en'","getItem(key+'language')||'"+lang+"'",1))
    private(dest/'instance.json',{'installer':'sonic-archive-1','host':a.host,'port':a.port,'service':a.service_name})
    private(dest/'data/users.json',{'admin':{'id':secrets.token_hex(16),'name':'Administrator','role':'admin','salt':salt,'hash':hashed,'must_change':True}})
    if a.no_service:
        print('Installed without systemd. In the installation directory run: python3 run.py')
        print('Login: admin')
        print('Temporary password: '+password)
        print('Change this password immediately after login. It is displayed only once.')
        sys.exit(0)
    def quote(value):return '"'+str(value).replace('%','%%').replace('\\','\\\\').replace('"','\\"')+'"'
    unit.parent.mkdir(parents=True,exist_ok=True)
    unit.write_text('[Unit]\nDescription=Sonic Archive\nAfter=network.target\n[Service]\nWorkingDirectory='+str(dest).replace('%','%%')+'\nExecStart='+quote(sys.executable)+' '+quote(dest/'run.py')+'\nRestart=on-failure\nUMask=0077\n[Install]\nWantedBy=default.target\n')
    ctl('daemon-reload')
    if getattr(a,'manual',False):ctl('start',a.service_name+'.service')
    else:
        ctl('enable','--now',a.service_name+'.service')
        ctl('is-enabled',a.service_name+'.service')
    probe=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(100):
        try:
            probe.open(probe_url(a.host,a.port),timeout=1).close()
            break
        except urllib.error.HTTPError as e:
            if e.code==401:break
        except (OSError,urllib.error.URLError):pass
        time.sleep(.3)
    else:raise RuntimeError('Service did not become ready; inspect journalctl --user')
except Exception as e:
    if not a.no_service:
        ctl('disable','--now',a.service_name+'.service',check=False)
        if unit.exists():unit.unlink();ctl('daemon-reload',check=False)
    if created:shutil.rmtree(dest)
    die('Installation failed: '+str(e)+((': '+e.stderr.strip()) if isinstance(e,subprocess.CalledProcessError) else ''))
print('URL: http://'+a.url_host+':'+str(a.port)+'/')
print('Login: admin')
print('Temporary password: '+password)
print('Change this password immediately after login. It is displayed only once.')
if getattr(a,'boot',False):check_boot()
print('Status: systemctl --user status '+a.service_name+'.service')
