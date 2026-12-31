"""Opt-in external API. Local administration only; never log bearer material."""

import argparse
import fcntl
import hashlib
import json
import os
import re
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

SCOPES = {"visualize", "audiobooks", "favorites", "history", "library", "stream", "playlists", "covers"}
PREFIX = "/api/v1/"


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()


def records(root):
    try:
        return json.loads((root / "api-v1.json").read_text())
    except FileNotFoundError:
        return {}


def update(root, change):
    from sonic import write_private

    with (root / "api-v1.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = records(root)
        change(data)
        write_private(root / "api-v1.json", data)


def active(row):
    return (
        row.get("id")
        and row.get("role") in ("user", "admin")
        and not (row.get("disabled") or row.get("must_change"))
    )


def issue(root, row, scopes, days):
    if not active(row) or not scopes or set(scopes) - SCOPES or type(days) is not int or not (0 <= days <= 90 or days == 365):
        raise ValueError("Invalid account, scopes or lifetime")
    key = secrets.token_urlsafe(32)
    entry = dict(
        uid=row["id"],
        role=row["role"],
        scopes=sorted(set(scopes)),
        expires=int(time.time()) + days * 86400 if days else None,
    )
    update(root, lambda data: data.update({digest(key): entry}))
    return key


def discovery_info(ip,port):
    import ipaddress
    addr=ipaddress.IPv4Address(ip)
    if not any(addr in ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):return None
    from zeroconf import ServiceInfo
    kind='_sonicarchive._tcp.local.'
    name=f'sonic-{int(addr):08x}-{port}'
    return ServiceInfo(kind,'Sonic Archive '+name+'.'+kind,addresses=[addr.packed],port=port,server=name+'.local.')


def advertise(server):
    import threading
    if not getattr(server,'installed',False) or getattr(server,'mdns_started',False):return
    host,port=server.server_address[:2]
    if host.startswith('127.'):return
    server.mdns_started=True
    def start():
        try:
            from zeroconf import Zeroconf
            import ifaddr
            ips={item.ip for adapter in ifaddr.get_adapters() for item in adapter.ips if isinstance(item.ip,str) and host in ('0.0.0.0',item.ip)}
            for ip in ips:
                info=discovery_info(ip,port)
                if not info:continue
                z=Zeroconf(interfaces=[ip])
                try:z.register_service(info)
                except Exception:
                    z.close();continue
                server.mdns_handles.append(z)
        except Exception:
            print('Sonic discovery unavailable; use manual URL',flush=True)
    threading.Thread(target=start,daemon=True).start()


def manage(server, actor, data):
    from accounts import network_allowed
    from sonic import write_private
    if actor.get('role')!='admin' or not active(actor):raise ValueError()
    root=server.accounts.root
    op=data.get('action')
    if op=='list':
        return dict(items=[dict(id=k[:16],uid=v['uid'],scopes=v['scopes'],expires=v['expires'],last=v.get('last')) for k,v in records(root).items()])
    if op=='revoke':
        revoke(root,data.get('id'));return {'ok':True}
    target=next((r for r in server.library.users.values() if r['id']==data.get('uid')),None)
    scopes=data.get('scopes');days=data.get('days')
    if (op!='issue' or not target or target.get('role')!='user' or not active(target)
        or not network_allowed(target) or type(days)!=int or days not in (0,30,90,365)
        or not isinstance(scopes,list) or not all(isinstance(s,str) for s in scopes)
        or not {'library','stream'}<=set(scopes)<=SCOPES):raise ValueError()
    if not getattr(server,'api_root',None):
        write_private(root/'ha-enabled.json',{'enabled':True})
        server.api_instance=secrets.token_hex(8)
        server.api_root=root
    key=issue(root,target,scopes,days)
    advertise(server)
    return dict(token=key,id=digest(key)[:16])


def revoke(root, identifier):
    def remove(data):
        matches = [k for k in data if k[:16] == identifier]
        if len(matches) != 1:
            raise ValueError("Unknown or ambiguous token ID")
        del data[matches[0]]

    update(root, remove)


def lookup(root, users, key, now=None):
    entry = records(root).get(digest(key))
    if entry and (entry["expires"] is None or entry["expires"] > (time.time() if now is None else now)):
        for row in users.values():
            if (
                active(row)
                and row["id"] == entry["uid"]
                and row["role"] == entry["role"]
            ):
                return entry
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    sub = parser.add_subparsers(required=True, dest="action")
    create = sub.add_parser("issue")
    create.add_argument("login")
    create.add_argument("days", type=int)
    create.add_argument("scopes", nargs="+", choices=sorted(SCOPES))
    sub.add_parser("list")
    sub.add_parser("revoke").add_argument("identifier")
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == "issue":
        users = json.loads((args.root / "users.json").read_text())
        print(issue(args.root, users.get(args.login, {}), args.scopes, args.days))
    elif args.action == "list":
        for k, r in records(args.root).items():
            print(k[:16], r["uid"], r["expires"], ",".join(r["scopes"]))
    else:
        revoke(args.root, args.identifier)


FIELDS = "id title artist album albumartist release_id genre year disc track duration codec bitrate rate channels".split()
REQUIRED = {"visualizations":"visualize", "folders":"library", "favorites":"favorites", "history":"history", "audiobooks":"audiobooks",
    "tracks": "library",
    "stream": "stream",
    "covers": "covers",
    "playlists": "playlists",
}


def params(query):
    if len(query) > 1024 or re.search(r"%(?![a-fA-F0-9]{2})", query):
        raise ValueError()
    pairs = (
        parse_qsl(
            query,
            keep_blank_values=True,
            strict_parsing=True,
            errors="strict",
            max_num_fields=3,
        )
        if query
        else []
    )
    opts = dict(pairs)
    if len(opts) != len(pairs) or opts.keys() - {"q", "offset", "limit"}:
        raise ValueError()
    term = opts.get("q", "")
    limit = opts.get("limit", "50")
    offset = opts.get("offset", "0")
    if (
        len(term) > 128
        or not re.fullmatch("[0-9]{1,3}", limit)
        or not re.fullmatch("[0-9]{1,9}", offset)
        or not 1 <= int(limit) <= 200
    ):
        raise ValueError()
    return term.casefold(), int(offset), int(limit)


import threading
VIDEO_SLOT = threading.BoundedSemaphore(1)


def visual_modes(scopes):
    if not {"library", "stream", "visualize"}.issubset(scopes):return []
    import tv
    return list(tv.available())


def visual_request(h, lib, entry, bearer, route, query, fail):
    import tv
    from accounts import network_allowed
    modes=visual_modes(entry["scopes"])
    if route=="visualizations":
        if query:return fail(400,"bad_query")
        return h.respond(200,dict(items=modes, mime="video/mp4", audio=[0,1],
                    seek="reload_offset",range=False, max_concurrent=1))
    m=re.fullmatch(r"visualizations/([a-z]+)/([0-9a-f]{32})",route)
    if not m or m[1] not in modes:return fail(404,"not_found")
    try:
        if len(query)>80:raise ValueError()
        pairs=parse_qsl(query,keep_blank_values=True,strict_parsing=True,max_num_fields=2) if query else []
        opts=dict(pairs)
        if len(opts)!=len(pairs) or set(opts)-{'audio','offset'}:raise ValueError()
        audio=opts.get('audio','1');raw=opts.get('offset','0')
        if audio not in ('0','1') or not re.fullmatch(r'[0-9]{1,6}(?:[.][0-9]{1,3})?',raw):raise ValueError()
        offset=float(raw)
    except ValueError:return fail(400,'bad_query')
    if h.headers.get_all('Range',[]) not in ([],['bytes=0-']):return fail(416,'reload_offset')
    with lib.lock:
        path=lib.files.get(m[2]);row=next((t for t in lib.tracks if t['id']==m[2]),None)
    if not row or not path or not lib.allowed_audio(path) or not path.is_file():return fail(404,'not_found')
    duration=float(row.get('duration') or 0)
    if offset and offset>=duration:return fail(416,'reload_offset')
    if not VIDEO_SLOT.acquire(False):return fail(503,'busy')
    try:
        state=dict(visual=m[1],audio=audio=='1',offset=offset,duration=duration,
            expires=time.monotonic()+(43200 if entry['expires'] is None else min(43200,entry['expires']-time.time())))
        class Lease:
            check_at=0
            @property
            def tickets(self):return self
            def get(self,_):
                if time.monotonic()>=self.check_at:
                    try:
                        if not lookup(h.server.api_root,lib.users,bearer) or not any(r['id']==entry['uid'] and network_allowed(r) for r in lib.users.values()):return None
                    except (ValueError,OSError):return None
                    self.check_at=time.monotonic()+3
                return state
        return tv.serve(h,path,Lease(),None,state)
    finally:VIDEO_SLOT.release()


def dispatch(h):
    try:
        return serve(h)
    except (OSError, ValueError, KeyError, TypeError):
        return h.respond(503, {"error": "unavailable"})


def serve(h):
    server, lib = h.server, h.lib

    def fail(code, reason):
        return h.respond(code, {"error": reason})

    if not getattr(server, "api_root", None):
        return fail(404, "not_found")
    if h.command not in ("HEAD", "GET"):
        return fail(405, "method")
    auth = h.headers.get_all("Authorization", [])
    match = (
        re.fullmatch(r"Bearer ([A-Za-z0-9_-]{43})", auth[0], re.I)
        if len(auth) == 1
        else None
    )
    entry = lookup(server.api_root, lib.users, match[1]) if match else None
    if not entry:
        return fail(401, "unauthorized")
    from accounts import network_allowed
    user, scopes = entry["uid"], entry["scopes"]
    if not any(r['id']==user and network_allowed(r) for r in lib.users.values()):
        scopes=[s for s in scopes if s not in ('stream','visualize')]
    now=int(time.time())
    if now-entry.get('last',0)>=300:
        ident=digest(match[1])
        def touch(rows):
            if ident in rows:rows[ident]['last']=now
        try:update(server.api_root,touch)
        except OSError:pass
    url = urlsplit(h.path)
    route = url.path[len(PREFIX) :]
    kind, sep, key = route.partition("/")
    if url.query and route != "tracks" and kind not in ("visualizations", "folders", "audiobooks", "favorites", "history"):
        return fail(400, "bad_query")
    if kind in REQUIRED and REQUIRED[kind] not in scopes:
        return fail(403, "scope")
    artwork = getattr(server, "artwork", None)
    if route == "capabilities":
        return h.respond(
            200,
            dict(
                version="1", api_version="1.1", folder_navigation="library" in scopes,
                visualizations=visual_modes(scopes),
                scopes=scopes,
                collections=[k for k in ("folders", "favorites", "history", "audiobooks") if REQUIRED[k] in scopes and (k != "audiobooks" or hasattr(server,"books"))],
                playback="client",
                events="poll",
                range=True,
                covers=artwork is not None,
                max_limit=200,
            ),
        )
    if kind == "visualizations":
        if not {"library", "stream", "visualize"}.issubset(scopes):
            return fail(403,"scope")
        return visual_request(h, lib, entry, match[1], route, url.query, fail)
    if route == "status":
        with lib.lock:
            status = dict(
                count=len(lib.tracks),
                scanning=bool(lib.status["running"]),
                revision=lib.catalog_revision,
                instance=server.api_instance,
                degraded=bool(lib.status.get("error")),
            )
        return h.respond(200, status)
    if route == "openapi.json":
        return h.respond(
            200,
            json.loads(
                (
                    Path(__file__).resolve().parents[1] / "docs/api-v1/openapi.json"
                ).read_text()
            ),
        )
    if kind in ("folders", "audiobooks", "history", "favorites"):
        try:
            term, offset, limit = params(url.query)
            if term:
                raise ValueError()
        except ValueError:
            return fail(400, "bad_query")
        def page(rows):
            return h.respond(200, dict(total=len(rows), offset=offset, items=rows[offset:offset+limit]))
        def track(t):
            return {k:t[k] for k in FIELDS if k in t}
        with lib.lock:
            tracks = list(lib.tracks)
        if kind in ("favorites", "history"):
            if sep:
                return fail(404,"not_found")
            if "library" not in scopes:
                return fail(403,"scope")
            index = {t["id"]:t for t in tracks}
            if kind == "favorites":
                return page([track(index[i]) for i in server.favorites.sync(user)["likes"] if i in index])
            login = next((name for name,row in lib.users.items() if row.get("id")==user),None)
            if login is None or server.accounts.identity(login)!=user:
                return fail(403,"scope")
            events=server.accounts.personal(login)["history"]
            return page([dict(track(index[e["id"]]),at=e["at"]) for e in events if e["id"] in index])
        if kind == "audiobooks":
            if not hasattr(server,"books"):
                return fail(404,"not_found")
            with lib.lock:
                books = list(server.books.tracks)
            groups = {}
            for t in books:
                ident=digest("book:"+t["folder"])
                groups.setdefault(ident,[]).append(t)
            if not sep:
                return page([dict(id=i,title=g[0]["album"],count=len(g)) for i,g in groups.items()])
            ident,_,suffix=key.partition("/")
            if suffix!="chapters" or ident not in groups:
                return fail(404,"not_found")
            return page([track(t) for t in groups[ident]])
        wrappers={'torrent','torrents'}
        custom=getattr(getattr(server,'filemanager',None),'reserved',None)
        if isinstance(custom,str):wrappers.add(custom.casefold())
        children={}
        crumbs=[]
        parent=key if sep else "root"
        if sep and not re.fullmatch("[0-9a-f]{64}",key):
            return fail(404,"not_found")
        for t in tracks:
            parts=Path(t.get("source_relative") or t["id"]).parts[:-1]
            if t.get("source_id", "primary") != "primary":
                parts=(t.get("source_name") or t["source_id"],)+parts
            node="root"
            trail=[]
            hidden=''
            for depth,part in enumerate(parts):
                if depth and parts[depth-1].casefold() in wrappers and re.fullmatch('[a-fA-F0-9]{40}',part):
                    # Keep the original child identity, but skip this navigation level.
                    hidden=digest(node+':'+part)
                    continue
                anchor = ("source:"+t["source_id"]) if not depth and t.get("source_id", "primary") != "primary" else (hidden or node)+":"+part
                hidden=""
                child=digest(anchor)
                trail.append(dict(id=child,title=part))
                if child==parent:crumbs=trail.copy()
                if node==parent:
                    children[child]=dict(type="folder",id=child,title=part)
                    break
                node=child
            else:
                if node==parent:
                    children[t["id"]]=dict(track(t),type="track")
        if sep and not children:
            return fail(404,"not_found")
        rows=sorted(children.values(),key=lambda r:(r["type"],r.get("title","").casefold(),r["id"]))
        return h.respond(200,dict(total=len(rows),offset=offset,items=rows[offset:offset+limit],
                        folder_id=key or None,parent_id=crumbs[-2]['id'] if len(crumbs)>1 else None,breadcrumbs=crumbs))
    if route == "playlists":
        items = server.playlists.sync(user)["lists"]
        return h.respond(200, dict(items=items))
    if kind in ("stream", "covers") and sep:
        if (
            len(h.headers.get_all("Range", [])) > 1
            or len(h.headers.get("Range", "")) > 128
        ):
            return fail(400, "bad_range")
        if kind == "stream":
            with lib.lock:
                path = lib.files.get(key)
                if not path and "audiobooks" in scopes and hasattr(server,"books"):
                    path = server.books.files.get(key)
            if not path or not lib.allowed_audio(path) or not path.is_file():
                return fail(404, "not_found")
        else:
            path = artwork.image_for(user, key) if artwork else None
            if not path:
                return fail(404, "not_found")
        return h.send_file(path, private=True)
    if kind == "tracks":
        try:
            term, offset, limit = params(url.query)
        except ValueError:
            return fail(400, "bad_query")
        with lib.lock:
            tracks = list(lib.tracks)
        images = (
            artwork.snapshot(user)["album"] if artwork and "covers" in scopes else {}
        )

        def card(row):
            result = {k: row[k] for k in FIELDS if k in row}
            result["cover_id"] = images.get(row.get("release_id"))
            return result

        if sep:
            for row in tracks:
                if row["id"] == key:
                    return h.respond(200, card(row))
            return fail(404, "not_found")
        if term:
            tracks = [
                t
                for t in tracks
                if any(
                    term in str(t.get(k, "")).casefold()
                    for k in ("title", "artist", "album", "albumartist", "genre")
                )
            ]
        return h.respond(
            200,
            dict(
                total=len(tracks),
                offset=offset,
                items=[card(t) for t in tracks[offset : offset + limit]],
            ),
        )
    return fail(404, "not_found")
