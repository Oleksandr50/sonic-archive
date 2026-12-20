"""Owner-side entrypoint, started as the mount owner only. Fail closed and redact errors."""
import json,os,stat,sys,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import check_alias
from owner_io import Owner,Listener,probe
from shared_queue import Loopback,Queue


def main():
    mode,root,config,state,address,uid=sys.argv[1:]
    if os.getuid()==0 or int(uid)==os.getuid():raise PermissionError()
    root=Path(root);books=root.parent/'Audiobooks';cfg=Path(config);sock=Path(address)
    expected=check_alias(root,root)
    if mode=='prepare':
        raw=json.loads(cfg.read_text());paths=[str(cfg)]
        if raw.get('credentials'):paths.append(str(Path(raw['credentials'])))
        for path in paths:
            if not Path(path).is_file() or Path(path).resolve()!=Path(path):raise PermissionError()
        if not isinstance(Loopback(cfg)('torrent-get',{'fields':['hashString']})['torrents'],list):raise ValueError()
        if not books.exists():books.mkdir(mode=0o755)
        if check_alias(books,books)!=expected:raise PermissionError()
        for path in (root,books):probe(path)
        # Only the installer consumes these file paths; never print settings or queue details.
        print(json.dumps(paths));return
    if mode!='serve' or check_alias(books,books)!=expected:raise PermissionError()
    state=Path(state);q=Queue(state,root,books,Loopback(cfg),expected)
    owner=Owner(root,books,state,q,expected)
    if sock.exists():
        if not stat.S_ISSOCK(sock.lstat().st_mode):raise PermissionError()
        sock.unlink()
    with Listener(str(sock),owner,int(uid)) as server:
        threading.Thread(target=q.loop,daemon=True).start()
        server.serve_forever()

if __name__=='__main__':
    try:main()
    except Exception as error:
        print('Owner check failed:',type(error).__name__,getattr(error,'errno',None),file=sys.stderr)
        sys.exit(1)
