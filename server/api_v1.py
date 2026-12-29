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

SCOPES = {"audiobooks", "favorites", "history", "library", "stream", "playlists", "covers"}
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
    if not active(row) or not scopes or set(scopes) - SCOPES or not 1 <= days <= 90:
        raise ValueError("Invalid account, scopes or lifetime")
    key = secrets.token_urlsafe(32)
    entry = dict(
        uid=row["id"],
        role=row["role"],
        scopes=sorted(set(scopes)),
        expires=int(time.time()) + days * 86400,
    )
    update(root, lambda data: data.update({digest(key): entry}))
    return key


def revoke(root, identifier):
    def remove(data):
        matches = [k for k in data if k[:16] == identifier]
        if len(matches) != 1:
            raise ValueError("Unknown or ambiguous token ID")
        del data[matches[0]]

    update(root, remove)


def lookup(root, users, key, now=None):
    entry = records(root).get(digest(key))
    if entry and entry["expires"] > (time.time() if now is None else now):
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
REQUIRED = {"folders":"library", "favorites":"favorites", "history":"history", "audiobooks":"audiobooks",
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
    user, scopes = entry["uid"], entry["scopes"]
    url = urlsplit(h.path)
    route = url.path[len(PREFIX) :]
    kind, sep, key = route.partition("/")
    if url.query and route != "tracks" and kind not in ("folders", "audiobooks", "favorites", "history"):
        return fail(400, "bad_query")
    if kind in REQUIRED and REQUIRED[kind] not in scopes:
        return fail(403, "scope")
    artwork = getattr(server, "artwork", None)
    if route == "capabilities":
        return h.respond(
            200,
            dict(
                version="1",
                scopes=scopes,
                collections=[k for k in ("folders", "favorites", "history", "audiobooks") if REQUIRED[k] in scopes and (k != "audiobooks" or hasattr(server,"books"))],
                playback="client",
                events="poll",
                range=True,
                covers=artwork is not None,
                max_limit=200,
            ),
        )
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
        children={}
        parent=key if sep else "root"
        if sep and not re.fullmatch("[0-9a-f]{64}",key):
            return fail(404,"not_found")
        for t in tracks:
            parts=Path(t.get("source_relative") or t["id"]).parts[:-1]
            node="root"
            for part in parts:
                child=digest(node+":"+part)
                if node==parent:
                    children[child]=dict(type="folder",id=child,title=part)
                    break
                node=child
            else:
                if node==parent:
                    children[t["id"]]=dict(track(t),type="track")
        if sep and not children:
            return fail(404,"not_found")
        return page(sorted(children.values(),key=lambda r:(r["type"],r.get("title","").casefold(),r["id"])))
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
