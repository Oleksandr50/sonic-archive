"""Resolve the mount backing an opened directory, including automount overlays."""
import os,re
from pathlib import Path
def unescape(s):return re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),s)
def directory_mount(path):
    from safe_import import directory
    fd=directory(path)
    try:
        # Opening/traversing the real directory triggers systemd automount.
        os.fstat(fd)
        mid=next(line.split()[1] for line in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if line.startswith('mnt_id:'))
        line=next(line for line in Path('/proc/self/mountinfo').read_text().splitlines() if line.split()[0]==mid)
        left,right=line.split(' - ',1);before=left.split();after=right.split()
        options=sorted(set(before[5].split(','))|set(after[2].split(',')))
        return {'source':unescape(after[1]),'fstype':after[0],'target':unescape(before[4]),'options':','.join(options),'mount_id':mid}
    finally:os.close(fd)
