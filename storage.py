"""Owner-operated storage configuration for a running local Linux Compose installation."""
import base64,hashlib,os,sys,json,subprocess as sp, tempfile,fcntl,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from agent import create_folder,validate_path,export
base=Path(__file__).resolve().parent
os.chdir(base)
os.umask(0o077)
out=base/'docker-compose.override.yml'
marker='x-sonic-storage'
def check(ok,msg):
    if not ok:raise ValueError(msg)
def call(*args):return sp.check_output(args,timeout=150,text=True).strip()
def store(data):
    with tempfile.NamedTemporaryFile(dir=base,delete=False) as f:f.write(data)
    os.replace(f.name,out)
def apply():
    lock=open('.storage.lock','a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    prepared=None
    if '--prepared' in sys.argv:
        sys.argv.remove('--prepared');prepared=json.load(sys.stdin)
    wizard="--apply" in sys.argv
    if wizard:sys.argv.remove("--apply")
    project=sys.argv[1] if len(sys.argv)==2 else json.loads(call('docker','compose','config','--format','json'))['name']
    check(len(sys.argv)<=2 and re.fullmatch('[a-z0-9][a-z0-9_-]*',project),'storage.py [project]')
    web=project+'-web-1'
    info=json.loads(call('docker','inspect',web))[0];labels=info['Config']['Labels']
    check(Path(labels['com.docker.compose.project.working_dir']).resolve()==base and info['State']['Running'],'Run from the active installation')
    dc=['docker','compose','-p',project]; files=labels['com.docker.compose.project.config_files'].split(',')
    for name in files:
        f=Path(name).resolve();check(f.parent==base and f.is_file(),'Missing or external Compose file')
        if f!=out:dc+=['-f',str(f)]
    old=out.read_bytes() if out.exists() else None
    check(old is None or json.loads(old).get(marker)==1,'Do not overwrite a custom override')
    previous=json.loads(old)['services']['web']['volumes'] if old else []
    cfg=json.loads(call(*dc,'config','--format','json'))['services']['web']
    check(cfg.get('environment',{}).items() <= dict(x.split('=',1) for x in info['Config']['Env']).items(),'Restore launch environment in .env')
    used=[Path(v['source']).resolve() for v in cfg['volumes'] if v['type']=='bind']
    targets={v['target'] for v in cfg['volumes']}; rows=[];tx=[]
    mapping=call('docker','exec',web,'python3','-c',"import os;print(next(b+os.getuid()-a for a,b,n in (map(int,l.split()) for l in open('/proc/self/uid_map')) if a<=os.getuid()<a+n))")
    print('Host UID:',mapping,flush=True)
    if wizard:
        raw=call('docker','exec',web,'python3','-c',"import os;print(os.read(os.open('/state/storage.json',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),32768).decode())")
        config=json.loads(raw)
        check(isinstance(config,list) and len(config)==4 and [x['name'] for x in config]==['music','books','uploads','downloads'],'Invalid plan')
        for r in config:
            check(type(r['create']) is bool and r['mode'] in (('ro','rw','wo') if r['name'] in ('music','books') else ('rw',)),'Bad mode')
            validate_path(r['path']);print(r['name'],repr(r['path']),r['mode'],'CREATE' if r['create'] else '')
        print('Check paths, permissions and mounted disks. Enables uploads and Transmission. Containers restart.')
        if prepared:check(prepared['rows']==config,'Plan changed; run again')
        else:check(input('Type APPLY to approve: ')=='APPLY','Cancelled')
        encoded=base64.b64encode(json.dumps(config,sort_keys=True).encode()).decode()
    else:
        check(not any(x.startswith('SONIC_PLAN=') for x in info['Config']['Env']),'Use --apply for web-managed storage')
        config=json.loads(Path('storage.json').read_text());check(isinstance(config,list),'Expected array')
    reused={}
    for item in config:
        check(set(item)<= {'name','path','mode','create'},'Unknown setting')
        name=item['name'];path=item['path'];mode=item['mode'];root=Path(path)
        if wizard and mode=='wo':mode='rw'
        check(re.fullmatch('[a-z][a-z0-9_-]{0,23}',name) and mode in ('rw','ro') and ',' not in path,'Invalid name, mode or path')
        validate_path(path);stage=name=='downloads';target='/media/downloads' if stage else '/media/source-'+name
        if wizard:target='/media/'+(name if name in ('uploads','downloads') else 'source-'+name+'-'+hashlib.sha256(path.encode()).hexdigest()[:10])
        existing=next((v for v in cfg['volumes'] if v['type']=='bind' and Path(v['source']).resolve()==root),None)
        if wizard and existing and name in ('music','books'):
            target=existing['target']
            check(target.startswith('/media/source-') or target.startswith('/media/nas-'),'Not an eligible legacy mount')
            reused[name]=target;targets.discard(target);used.remove(root)
            print('Reusing',target,'for',name)
        check((not stage and target not in targets) or (stage and mode=='rw' and not tx),'Duplicate name or invalid downloads mode')
        check(not any(root.is_relative_to(x) or x.is_relative_to(root) for x in used),'Overlapping paths')
        used.append(root);targets.add(target)
        if prepared:
            path=prepared['aliases'][name];root=Path(path)
            check(root.is_dir(),'Prepared directory unavailable: '+name)
        if not root.exists() and item.get('create') is True:
            check(not any(x['source']==path for x in previous),'Missing mounted storage; check disk')
            create_folder(path,int(mapping),mode)
        row=export('source-'+name,path,mode);row['target']=target;rows.append(row)
        if stage:tx.append(row)
        print(path,'->',target,mode,flush=True)
        call('docker','run','--rm','--network','none','--cap-drop','ALL','--security-opt','no-new-privileges','--mount','type=bind,src='+path+',dst=/probe'+(',readonly' if mode=='ro' else ''),info['Image'],'python3','-c',"import base64,hashlib,os,sys,tempfile;next(os.scandir('/probe'),None);assert bool(os.statvfs('/probe').f_flag&1)==(sys.argv[1]=='ro');f=tempfile.NamedTemporaryFile(dir='/probe') if sys.argv[1]=='rw' else None;f and (f.write(b'ok'),f.flush(),os.fsync(f.fileno()),f.close())",mode)
    changed=[v['target'] for v in previous if v not in rows]
    if changed:
        call('docker','exec',web,'python3','-c',"from pathlib import Path;import sys,json;p=Path('/state');v=[json.loads((p/n).read_text()) for n in ('secondary.json','archive-location.json') if (p/n).exists()];assert not any(t in str(v) for t in sys.argv[1:]),'Detach sources first'",*changed)
    if tx!=[v for v in previous if v['target']=='/media/downloads']:
        call('docker','exec',project+'-transmission-1','python3','-c',"from pathlib import Path;assert not any(Path('/tx/torrents').glob('*')) and not any(x.name!='incomplete' or x.is_symlink() or not x.is_dir() or any(x.iterdir()) for x in Path('/media/downloads').iterdir()),'Downloads not empty'")
        check(not tx or not any(Path(tx[0]['source']).iterdir()),'New downloads directory must be empty')
    if rows==previous and (not wizard or 'SONIC_PLAN='+encoded in info['Config']['Env']):print('Verified; no changes');return
    plan={marker:1,'services':{'web':{'volumes':rows},'transmission':{'volumes':tx}}}
    if wizard:plan['services']['web']['environment']={'SONIC_PLAN':encoded,'SONIC_REUSE':json.dumps(reused)}
    store(json.dumps(plan,indent=2).encode());new=dc+['-f',str(out)]
    up=['up','-d','--no-build','--force-recreate','--wait','--wait-timeout','60']
    started=False
    try:
        call(*new,'config','-q');started=True;call(*new,*up)
        if wizard:call('docker','exec',project+'-transmission-1','python3','-c',"import tempfile;f=tempfile.NamedTemporaryFile(dir='/media/downloads/incomplete');f.write(b'ok');f.close()")
        call('docker','exec',web,'python3','-c',"import socket;socket.create_connection(('127.0.0.1',9091),3)")
    except BaseException:
        if old:store(old)
        else:out.unlink()
        if started:call(*(new if old else dc),*up)
        raise
    if wizard:
        with tempfile.NamedTemporaryFile(dir=base,delete=False) as f:f.write(json.dumps(config,ensure_ascii=False,indent=2).encode())
        os.replace(f.name,'storage.json')
    print('Applied')
if __name__=='__main__':
    try:apply()
    except (ValueError,OSError,KeyError,TypeError,sp.SubprocessError) as e:sys.exit(str(e))