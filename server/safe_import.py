"""Descriptor-relative, no-follow import. Publish complete files without replacement."""
import os,stat,secrets,hashlib,subprocess,json
from pathlib import PurePosixPath
DIR=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW

def directory(path,create=False,base_fd=None):
    parts=PurePosixPath(path).parts
    fd=os.dup(base_fd) if base_fd is not None else os.open('/' if str(path).startswith('/') else '.',DIR)
    try:
        for part in parts:
            if part in ('/','.'):continue
            if part=='..':raise ValueError('Выход за пределы каталога')
            if create:
                try:os.mkdir(part,mode=0o700,dir_fd=fd)
                except FileExistsError:pass
            new=os.open(part,DIR,dir_fd=fd);os.close(fd);fd=new
        return fd
    except BaseException:os.close(fd);raise

def digest(fd):
    os.lseek(fd,0,0);h=hashlib.sha256()
    while True:
        block=os.read(fd,1024*1024)
        if not block:break
        h.update(block)
    return h.digest()

def copy_audio(staging,dest,rel,expected_source=None):
    rel=PurePosixPath(rel)
    if rel.is_absolute() or '..' in rel.parts or not rel.name:raise ValueError('Небезопасное имя')
    root=directory(dest.parent,create=not expected_source)
    try:
        if expected_source:
            from pathlib import Path
            mount_id=next(line.split()[1] for line in Path(f'/proc/self/fdinfo/{root}').read_text().splitlines() if line.startswith('mnt_id:'))
            record=next(line for line in Path('/proc/self/mountinfo').read_text().splitlines() if line.split()[0]==mount_id)
            before_mount,after_mount=record.split(' - ',1)
            fs,source,options=after_mount.split()[:3]
            if (mount_id!=expected_source.get('mount') if isinstance(expected_source,dict) else fs!='cifs' or source!=expected_source) or 'rw' not in options.split(',') or 'rw' not in before_mount.split()[5].split(','):
                raise ValueError('Дескриптор назначения не принадлежит ожидаемому CIFS rw')
        source_parent=directory(staging/rel.parent)
    except BaseException:
        os.close(root);raise
    src=None;parent=None;temp=None
    try:
        src=os.open(rel.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=source_parent)
        before=os.fstat(src)
        if not stat.S_ISREG(before.st_mode):raise ValueError('Источник не обычный файл')
        probe=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file','-format_whitelist','wav,mp3,flac,ogg,mov,mp4,m4a,3gp,3g2,mj2,aac,matroska,webm','-show_entries','stream=codec_type:stream_disposition=attached_pic','-of','json',f'/proc/self/fd/{src}'],pass_fds=(src,),capture_output=True,timeout=20)
        streams=json.loads(probe.stdout).get('streams',[])
        if probe.returncode or not any(s.get('codec_type')=='audio' for s in streams) or any(s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic') for s in streams):raise ValueError('Файл не является чистым аудио')
        parent=directory(PurePosixPath(dest.name)/rel.parent,create=True,base_fd=root)
        try:
            existing=os.open(rel.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
        except FileNotFoundError:existing=None
        if existing is not None:
            try:
                if not stat.S_ISREG(os.fstat(existing).st_mode) or digest(existing)!=digest(src):raise ValueError('Файл назначения существует и отличается')
                return
            finally:os.close(existing)
        temp='.sonic-'+secrets.token_hex(16)+'.partial'
        out=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=parent)
        try:
            os.lseek(src,0,0)
            with os.fdopen(os.dup(src),'rb') as inp,os.fdopen(out,'wb') as target:
                import shutil
                shutil.copyfileobj(inp,target);target.flush();os.fsync(target.fileno())
            after=os.fstat(src)
            if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Источник изменён во время импорта')
            try:os.link(temp,rel.name,src_dir_fd=parent,dst_dir_fd=parent,follow_symlinks=False)
            except OSError as error:
                import errno
                if error.errno not in (errno.EOPNOTSUPP,errno.ENOSYS,errno.EPERM,errno.EACCES):raise
                from filemanager import rename_new
                rename_new(parent,temp,parent,rel.name);temp=None
        finally:
            if temp is not None:os.unlink(temp,dir_fd=parent)
    finally:
        if src is not None:os.close(src)
        os.close(source_parent)
        os.close(root)
        if parent is not None:os.close(parent)
