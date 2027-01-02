#!/usr/bin/python3
"""Run only from a reviewed owner-controlled copy with sudo python3 -I. No imports from the installation."""
import os,sys,stat,json,subprocess as sp,hashlib,pwd,re,tempfile,shutil,getpass
from pathlib import Path
os.umask(0o077)
os.environ.clear();os.environ.update(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C.UTF-8')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def check(rows):
    require(isinstance(rows,list) and len(rows)==4,'Four paths required')
    seen=[]
    for r,key in zip(rows,['music','books','uploads','downloads']):
        require(isinstance(r,dict) and set(r)=={'name','mode','path','create'} and r['name']==key and type(r['create']) is bool,'Invalid row')
        require(r['mode'] in (('ro','rw','wo') if key in ('music','books') else ('rw',)),'Bad mode')
        v=r['path'];p=Path(v)
        require(p.is_absolute() and p.anchor=='/' and str(p)==v and len(p.parts)>=3 and len(v)<=500 and v.isprintable() and not any(c in v for c in '$,') and not any(x.startswith('.') for x in p.parts) and p.resolve()==p,'Unsafe path: '+repr(v))
        require(p.parts[1] not in ('dev','boot','etc','proc','sys','root','run','bin','sbin','lib','lib64','usr') and not v.startswith(('/var/lib/','/var/run/','/var/spool/')) and not (p.parts[1]=='home' and len(p.parts)<4),'Protected path')
        require(not any(p.is_relative_to(x) or x.is_relative_to(p) for x in seen),'Nested paths')
        seen.append(p)
    return rows

def local(path,create,uid,mode,owner):
    fd=os.open('/',os.O_DIRECTORY)
    try:
        for name in path.parts[1:]:
            flags=os.O_NOFOLLOW|os.O_DIRECTORY
            try:n=os.open(name,flags,dir_fd=fd)
            except FileNotFoundError:
                require(create,'Missing directory; enable Create')
                os.mkdir(name,0o700,dir_fd=fd);n=os.open(name,flags,dir_fd=fd);os.fchown(n,owner,-1)
            os.close(fd);fd=n
        ref='/proc/self/fd/'+str(fd)
        if os.fstat(fd).st_uid!=uid and mode!='ro':
            perms='rx' if mode=='ro' else 'rwx'
            require(shutil.which('setfacl'),'setfacl not installed')
            existing=sp.check_output(['getfacl','-pcn',ref],pass_fds=(fd,),text=True)
            require('#effective:' not in existing,'Restricted ACL mask: review manually')
            sp.run(['setfacl','-m',f'u:{uid}:{perms},d:u:{uid}:{perms}',ref],pass_fds=(fd,),check=True)
        return os.fstat(fd).st_ino
    finally:os.close(fd)

def filesystem(path):
    while not path.exists():path=path.parent
    res=json.loads(sp.check_output(['findmnt','-J','-T',str(path),'-o','TARGET,SOURCE,FSTYPE']))['filesystems']
    return res[-1]

def alias_dir(key):
    parent=Path('/mnt/sonic-storage');dest=parent/key
    for p in (parent,dest):
        if not p.exists():p.mkdir(mode=0o700);p.chmod(0o711 if p==parent else 0o000)
        st=p.lstat();require(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022,'Unsafe mount directory')
    return dest

def dialect(options):
    value=next((x[5:] for x in options if x.startswith('vers=')),'default')
    value={'3.0.2':'3.02','3.11':'3.1.1'}.get(value,value)
    require(value in ('2.0','2.1','3','3.0','3.02','3.1.1','default'),'Unsupported SMB dialect; SMB1 disabled')
    return 'vers='+value

def smb_args(fs,path,uid,mode):
    source=fs['source'];require(re.fullmatch(r'//[a-zA-Z0-9._-]+/[^/,\\@]+',source) and source.isprintable(),'Unsupported SMB share; mount separately')
    rel=str(path.relative_to(fs['target']));require(rel!='.' and ',' not in rel,'Select a share subdirectory')
    options=sp.check_output(['findmnt','-n','-T',str(path),'-o','OPTIONS'],text=True).splitlines()[-1].split(',')
    vers=dialect(options)
    opts=f'{vers},iocharset=utf8,uid={uid},gid={uid},dir_mode=0755,file_mode=0644,nosuid,nodev,noexec,'+('ro' if mode=='ro' else 'rw')
    for opt in ('seal','sign'):
        if opt in options:opts+=','+opt
    return source+'/'+rel,opts

def smb(fs,path,dest,uid,mode):
    source,opts=smb_args(fs,path,uid,mode)
    print('SMB:',opts.split(',')[0], 'folder:',path.name)
    user=input('NAS user (Enter = guest): ').strip()
    with tempfile.NamedTemporaryFile(dir='/run',mode='w') as f:
        if user:
            require(user.isprintable(),'Invalid username');secret=getpass.getpass('NAS password: ');require(not any(c in secret for c in '\r\n\0'),'Invalid password')
            f.write('username='+user+'\npassword='+secret+'\n');f.flush();del secret;opts+=',credentials='+f.name
        else:opts+=',guest'
        sp.run(['mount','-t','cifs',source,str(dest),'-o',opts],check=True,timeout=45,stdin=sp.DEVNULL)

def main():
    require(os.geteuid()==0 and len(sys.argv)==5,'sudo python3 -I owner.py USER INSTALL_DIR PROJECT CONTEXT')
    user,base,project,context=sys.argv[1:];pw=pwd.getpwnam(user);oid=pw.pw_uid
    require(oid>0 and context in ('rootless','default') and re.fullmatch('[a-z0-9][a-z0-9_-]*',project),'Use a non-root local Docker owner')
    def run(*cmd,data=None):
        return sp.check_output(cmd,user=oid,group=pw.pw_gid,extra_groups=os.getgrouplist(user,pw.pw_gid),env=dict(os.environ,HOME=pw.pw_dir,XDG_RUNTIME_DIR='/run/user/'+str(oid),DOCKER_CONTEXT=context),input=data,text=True,timeout=320)
    web=project+'-web-1'
    def read(code):return run('/usr/bin/docker','exec',web,'python3','-c',code).strip()
    running=run('/usr/bin/docker','inspect','--format','{{.State.Running}}',web).strip()=='true'
    if running:
        uid=int(read("import os;print(next(b+os.getuid()-a for a,b,n in (map(int,l.split()) for l in open('/proc/self/uid_map')) if a<=os.getuid()<a+n))"))
        pid=int(run('/usr/bin/docker','inspect','--format','{{.State.Pid}}',web))
        require(0<uid<2**31 and pid>0 and Path('/proc/'+str(pid)).stat().st_uid==uid,'Cannot verify local Docker UID')
        rows=check(json.loads(read("import os;print(os.read(os.open('/state/storage.json',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),32768).decode())")))
    else:
        print('Recovery: verify the last saved paths and mapped UID before remounting.')
        rows=check(json.loads(run('/usr/bin/cat',str(Path(base)/'storage.json'))))
        uid=int(input('Previously verified host UID: '));require(0<uid<2**31,'Invalid UID')
    print('Local Docker owner:',user,'Container host UID:',uid)
    for r in rows:print(r['name'],repr(r['path']),r['mode'],'CREATE' if r['create'] else '')
    print('Grants directory ACLs or private NAS mounts. No recursion. Containers restart. Verify all paths and UID.')
    require(input('Type APPLY: ')=='APPLY','Cancelled')
    aliases={};errors=[]
    for r in rows:
        name=r['name'];path=Path(r['path']);mode=r['mode'];created=False
        try:
            require(not Path(base).is_relative_to(path) and not path.is_relative_to(Path(base)),'Installation directory overlap')
            fs=filesystem(path);kind=fs['fstype'];require(kind!='autofs','Storage not mounted')
            key=hashlib.sha256(json.dumps([project,oid,uid,str(path),mode]).encode()).hexdigest()[:20]
            dest=Path('/mnt/sonic-storage')/key
            if kind in ('cifs','smb3'):
                require(path.is_dir(),'Create NAS folder on NAS first')
                if not dest.exists() or filesystem(dest)['target']!=str(dest):
                    dest=alias_dir(key);smb(fs,path,dest,uid,mode);created=True
                actual=filesystem(dest);require(actual['fstype'] in ('smb3','cifs') and actual['source'].split('[')[0] in (fs['source'],fs['source']+'/'+str(path.relative_to(fs['target']))),'Wrong SMB mount')
            elif kind in ('nfs','nfs4'):
                require(path.is_dir(),'Missing NFS directory');dest=path
            else:
                require(kind in ('ext4','xfs','btrfs','zfs','ext3','f2fs','overlay','tmpfs'),'Set disk permissions in the host OS for '+kind)
                ino=local(path,r['create'],uid,mode,oid)
                if not dest.exists() or filesystem(dest)['target']!=str(dest):
                    dest=alias_dir(key);sp.run(['mount','--bind',str(path),str(dest)],check=True);created=True
                require(dest.samefile(path) and dest.stat().st_ino==ino,'Unexpected mount')
            sp.run(['/usr/bin/python3','-I','-c',"import os,tempfile,sys;p=sys.argv[1];next(os.scandir(p),None);f=tempfile.NamedTemporaryFile(dir=p) if sys.argv[2]!='ro' else None;f and (f.write(b'ok'),f.flush(),os.fsync(f.fileno()),f.close())",str(dest),mode],user=uid,group=uid,extra_groups=[],check=True,timeout=20,stderr=sp.DEVNULL)
            if running:
                print(name,'checking Docker visibility')
                image=run('/usr/bin/docker','inspect','--format','{{.Image}}',web).strip()
                require(re.fullmatch('sha256:[a-f0-9]{64}',image),'Unknown image')
                run('/usr/bin/docker','run','--rm','--network','none','--cap-drop','ALL','--mount','type=bind,src='+str(dest)+',dst=/probe,readonly',image,'python3','-c',"import os;next(os.scandir('/probe'),None);assert os.stat('/probe').st_ino=="+str(dest.stat().st_ino))
            aliases[name]=str(dest);print(name,'OK')
        except Exception as e:
            if created:sp.run(['umount',str(dest)],check=False)
            errors.append(name);print(name,'FAILED:',type(e).__name__ if isinstance(e,sp.SubprocessError) else str(e),'Check disk, ACL and NAS write permission.')
    require(not errors,'Not applied: '+', '.join(errors))
    if not running:
        run('/usr/bin/docker','start',web);run('/usr/bin/docker','start',project+'-transmission-1');print('Restored. Verify in browser.');return
    payload=json.dumps(dict(rows=rows,aliases=aliases))
    print(run('/usr/bin/python3','-IB',str(Path(base)/'storage.py'),'--apply','--prepared',project,data=payload))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,sp.SubprocessError,EOFError) as e:sys.exit(str(e) if not isinstance(e,sp.SubprocessError) else 'Operation failed; check the preceding error')