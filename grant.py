"""Local owner approval only. Never run from a container, never collect a password."""
import hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
from agent import export,validate_path,create_folder
base=Path(__file__).resolve().parent
file=base/'compose.grants.yml'

def apply(project,ticket):
    if not re.fullmatch('[a-z0-9][a-z0-9_-]*',project) or not re.fullmatch('[0-9a-f]{12}',ticket):raise ValueError('Bad request id')
    compose=['docker','compose','-p',project,'-f','docker-compose.yml']
    overlays=(base/'grant-overlays').read_text().split() if (base/'grant-overlays').exists() else os.environ.get('SONIC_OVERLAYS','').split(',')
    for name in ['compose.agent.yml','compose.lan.yml','compose.alsa.yml']:
        if (base/name).is_file() and name in overlays:compose+=['-f',name]
    def run(*args):return subprocess.check_output(compose+list(args),cwd=base,timeout=120,stdin=subprocess.DEVNULL)
    request=json.loads(run('exec','-T','web','python3','-c',"import os;print(os.read(os.open('/state/request-root.json',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),4096).decode())"))
    if ticket!=request['ticket']:raise ValueError('Request expired')
    role=request['role'];path=request['path'];mode=request['mode']
    if role not in ('media','staging') or mode not in ('ro','rw') or not isinstance(path,str):raise ValueError('Bad path')
    alias='source-'+hashlib.sha256(path.encode()).hexdigest()[:10]
    validate_path(path);target='/media/'+alias;root=Path(path);create=request.get('create') is True
    if create and root.exists():raise ValueError('Choose an unused path for creation')
    if root.is_relative_to(base) or base.is_relative_to(root) or root.is_relative_to(Path.home()/'.local'):raise ValueError('Not a media folder')
    if role=='staging':
        if mode!='rw' or (not create and any(root.iterdir())):raise ValueError('Use an empty dedicated writable staging folder')
        run('exec','-T','transmission','python3','-c',"from pathlib import Path;import sys;sys.exit(int(any(Path('/tx/torrents').glob('*')) or any(x.is_file() for x in Path('/media/downloads').rglob('*'))))")
        target='/media/downloads'
    old=file.read_bytes() if file.exists() else None
    plan=json.loads(old) if old else {'services':{}}
    if old:compose.extend(['-f',file.name])
    current=json.loads(run('config','--format','json'))['services']['web']['volumes']
    for mount in current:
        if mount['type']!='bind':continue
        other=Path(mount['source']).resolve()
        if root.is_relative_to(other) or other.is_relative_to(root):raise ValueError('Overlapping bind; choose a different directory')
    print('CREATE + grant:' if create else 'Grant:',ascii(path),'->',target,mode,'project:',project,'; containers will restart. Verify the whole directory and nested mounts.')
    if input('Confirm by retyping the 12-character request id: ').strip()!=ticket:raise SystemExit('Not approved')
    if create:
        uid=int(run('exec','-T','web','python3','-c',"import os;print(next(b+os.getuid()-a for a,b,n in (map(int,l.split()) for l in open('/proc/self/uid_map')) if a<=os.getuid()<a+n))"))
        create_folder(path,uid,mode)
    row=export(alias,path,mode);row['target']=target
    for service in (['web','transmission'] if role=='staging' else ['web']):
        items=plan['services'].setdefault(service,{'volumes':[]})['volumes']
        items[:]=[v for v in items if v['target']!=target]+[row]
    def store(content):
        with tempfile.NamedTemporaryFile(dir=base,delete=False) as out:out.write(content)
        os.replace(out.name,file)
    store(json.dumps(plan,indent=2).encode())
    if not old:compose.extend(['-f',file.name])
    try:
        run('config','-q')
        run('up','-d','--no-build','--force-recreate','--wait','--wait-timeout','50')
        run('exec','-T','web','python3','-c',"import os,sys,tempfile;p=sys.argv[1];next(os.scandir(p),None);f=tempfile.TemporaryFile(dir=p) if sys.argv[2]=='rw' else None",target,mode)
    except BaseException:
        if old:store(old)
        else:file.unlink();del compose[-2:]
        run('up','-d','--no-build','--force-recreate','--wait','--wait-timeout','50');raise
    print('Granted:',target,mode,'; keep compose.grants.yml in subsequent deployments.')
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python3 grant.py PROJECT REQUEST_ID')
    apply(*sys.argv[1:])