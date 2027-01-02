"""Owner-controlled bind list. No web-supplied paths, shell or daemon API."""
import json,os,re,sys,time,tempfile
from pathlib import Path

def validate_path(path):
    p=Path(path)
    if not p.is_absolute() or p.anchor!='/' or len(p.parts)<2 or str(p)!=path or p.resolve()!=p or '$' in path or not path.isprintable():raise ValueError('Use a canonical path')
    if p.parts[1] in ('etc','proc','sys','dev','boot','root','bin','sbin','lib','lib64') or p in [Path('/'+x) for x in ('home','usr','var','run','tmp','mnt','media','srv','opt')] or any(x.startswith('.') for x in p.parts):raise ValueError('Protected path')
    for private in (Path.home(),Path(__file__).resolve().parent,Path('/var/run'),Path('/var/lib/docker'),Path('/run/docker'),Path('/run/user')):
        if private.is_relative_to(p) or (private!=Path.home() and p.is_relative_to(private)):raise ValueError('Protected directory')

def create_folder(path,uid,mode):
    import subprocess
    validate_path(path)
    fd=os.open('/',os.O_DIRECTORY)
    try:
        parts=Path(path).parts[1:]
        for i,name in enumerate(parts):
            last=i==len(parts)-1
            try:os.mkdir(name,0o700 if last else 0o750,dir_fd=fd)
            except FileExistsError:
                if last:raise
            child=os.open(name,os.O_NOFOLLOW|os.O_DIRECTORY,dir_fd=fd);os.close(fd);fd=child
        if uid!=os.getuid():
            perms='rwx' if mode=='rw' else 'rx'
            subprocess.run(['setfacl','-m',f'u:{uid}:{perms},d:u:{uid}:{perms},d:u:{os.getuid()}:rwx',f'/proc/self/fd/{fd}'],pass_fds=(fd,),check=True)
    finally:os.close(fd)

def export(name,path,mode):
    p=Path(path)
    if not re.fullmatch('[a-z][a-z0-9_-]{0,31}',name) or mode not in ('ro','rw'):raise ValueError(name)
    validate_path(path)
    if not p.is_dir():raise ValueError(path)
    return dict(type='bind',source=str(p),target='/media/'+name,read_only=mode=='ro',bind=dict(create_host_path=False,propagation='rprivate'))

def atomic(file,value):
    with tempfile.NamedTemporaryFile('w',dir=file.parent,delete=False) as f:
        json.dump(value,f);f.flush();os.fchmod(f.fileno(),0o644)
    os.replace(f.name,file)

def main():
    if not os.getuid():sys.exit('Run as owner, not root')
    base=Path(__file__).resolve().parent
    roots=json.loads((base/'approved.json').read_text());status=base/'agent-status';status.mkdir(mode=0o755,exist_ok=True)
    if sys.argv[1:]==['prepare']:
        mounts=[export(k,*v) for k,v in roots.items()]
        if set(roots)&{'downloads','music','audiobooks','library'}:raise ValueError('reserved name')
        mounts.append(dict(type='bind',source=str(status),target='/run/sonic-agent',read_only=True,bind=dict(create_host_path=False)))
        atomic(base/'compose.agent.yml',dict(services=dict(web=dict(volumes=mounts))))
        return
    if sys.argv[1:]!=['watch']:raise SystemExit('prepare | watch')
    while True:
        rows={}
        for k,(path,mode) in roots.items():
            try:
                m=export(k,path,mode);st=os.stat(path)
                rows[m['target']]=dict(mode=mode,inode=st.st_ino,dev=st.st_dev)
            except (OSError,ValueError):continue
        atomic(status/'roots.json',dict(at=time.time(),roots=rows));time.sleep(5)
if __name__=='__main__':main()