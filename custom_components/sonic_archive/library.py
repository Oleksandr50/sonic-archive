"""Bounded volatile index and group pagination; never persist user metadata."""

from hashlib import sha256
import time
from .client import Failure, Denied, Missing
from .proxy import cover


def ident(x):
    return sha256(x.encode()).hexdigest()[:32]


def group(t, kind):
    label = (
        t.get({"albums": "album", "artists": "artist", "genres": "genre"}[kind]) or "—"
    )
    return (t.get("release_id") if kind == "albums" else None) or ident(label), label


EXTRA = {
    "folders": "folders",
    "audiobooks": "audiobooks",
    "history": "history",
    "sonic_likes": "favorites",
}


def extra(s):
    return [
        k
        for k, path in EXTRA.items()
        if path in s.caps.get("collections", [])
        and (
            k in ("folders", "audiobooks")
            or not (s.opts.get("shared") and s.opts.get("publish"))
        )
    ]


def sections(s, public=False):
    return ([] if public else extra(s)) + [
        k
        for k in ("artists", "albums", "genres", "tracks", "playlists")
        if (not public and k != "playlists" or s.opts.get(k, True))
        and (
            k != "playlists"
            or (
                "playlists" in s.caps["scopes"]
                and (not public or s.opts["shared"] and s.opts["publish"])
            )
        )
    ]


async def index(s):
    async with s.lock:
        cache = s.cache
        if "tracks" in cache:
            return cache["tracks"]
        rows = []
        rev = (s.instance, s.data["revision"])
        while True:
            data = await s.api.get("tracks", limit=200, offset=len(rows))
            rows.extend(data["items"])
            if len(rows) > 20000:
                raise Failure
            if len(rows) >= data["total"]:
                break
            if not data["items"]:
                raise Failure
        if rev != (s.instance, s.data["revision"]):
            raise Failure
        if s.opts["cache"]:
            cache["tracks"] = rows
        return rows


async def playlists(s):
    if "playlists" not in sections(s):
        raise Denied
    if s.cache.get("until", 0) < time.monotonic():
        items = (await s.api.get("playlists"))["items"]
        if not s.opts["cache"]:
            return items
        s.cache.update(lists=items, until=time.monotonic() + s.opts["playlist_poll"])
    return s.cache["lists"]


async def members(s, kind, key):
    if kind not in sections(s):
        raise Denied
    if kind == "playlists":
        pl = next((x for x in await playlists(s) if ident(x["id"]) == key), None)
        if pl is None:
            raise Missing
        lookup = {r["id"]: r for r in await index(s)}
        return [lookup[k] for k in pl["ids"] if k in lookup]
    rows = await index(s)
    if kind == "tracks":
        return sorted(rows, key=lambda t: (t.get(s.opts["sort"]) or "").casefold())
    return sorted(
        [t for t in rows if group(t, kind)[0] == key],
        key=lambda t: (t.get("album", ""), t.get("disc", 0), t.get("track", 0)),
    )


async def browse(s, kind="tracks", key="", offset=0, q="", public=False, queue=False):
    if not s.last_update_success:
        raise Failure
    if kind not in sections(s, public) or offset < 0 or len(q) > 128:
        raise Denied
    limit = s.opts["page"]
    folders = kind != "tracks" and not key
    if kind in EXTRA:
        route = EXTRA[kind]
        if key:
            if kind not in ("folders", "audiobooks") or len(key) != 64:
                raise Denied
            route += "/" + key + ("/chapters" if kind == "audiobooks" else "")
        d = await s.api.get(route, limit=limit, offset=offset)
        page, total = d["items"], d["total"]
        folders = kind == "audiobooks" and not key
        if kind == "audiobooks" and key:
            chapters = s.cache.setdefault("chapters", {})
            chapters.update({t["id"]: t for t in page})
            while len(chapters) > 600:
                chapters.pop(next(iter(chapters)))
    elif q and kind == "tracks":
        d = await s.api.get("tracks", limit=limit, offset=offset, q=q)
        page, total = d["items"], d["total"]
    else:
        if not folders:
            rows = await members(s, kind, key)
        elif kind == "playlists":
            rows = [
                dict(id=ident(p["id"]), title=p["name"]) for p in await playlists(s)
            ]
        else:
            groups = {}
            for t in await index(s):
                gid, label = group(t, kind)
                groups.setdefault(
                    gid, dict(id=gid, title=label, cover_id=t.get("cover_id"))
                )
            rows = sorted(groups.values(), key=lambda g: g["title"].casefold())
        page, total = rows[offset : offset + limit], len(rows)
    return dict(
        total=total,
        offset=offset,
        folders=folders,
        breadcrumbs=d.get("breadcrumbs", []) if kind == "folders" else [],
        items=page if queue else [{**t, "thumbnail": cover(s, t)} for t in page],
    )


from .const import LIBRARY, MUSIC
import secrets


def menu(s):
    o = s.opts
    mode = o.get("menu_mode", "full")
    allowed = LIBRARY + MUSIC
    if mode == "custom":
        allowed = o["menu_library"] + o["menu_music"]
    elif mode == "simple":
        allowed = ["home", "albums", "tracks", "playlists", "favorites"]
    return [
        k for k in LIBRARY + MUSIC if k in allowed and (k not in EXTRA or k in extra(s))
    ] or ["tracks"]


async def personal(s, user, op, key="", track="", name="", offset=0, queue=False):
    if not s.last_update_success or not user:
        raise Denied
    rows = await index(s) if track or op == "read" else []
    by_id = {t["id"]: t for t in rows}
    if track and track not in by_id:
        raise Missing
    async with s.personal_lock:
        db = await s.store.async_load() or {}
        mine = db.setdefault(user, {"favorites": [], "lists": {}})
        lists = mine["lists"]
        fav = mine["favorites"]
        name = name.strip()
        if (
            op in ("delete", "rename", "toggle", "read")
            and key not in lists
            and not (op == "read" and key == "favorites")
        ):
            raise Missing
        if op in ("create", "rename") and not 0 < len(name) <= 100:
            raise Denied
        if op == "create":
            if len(lists) >= 100:
                raise Denied
            lists[secrets.token_hex(16)] = {
                "name": name,
                "ids": [track] if track else [],
            }
        elif op == "delete":
            del lists[key]
        elif op == "rename":
            lists[key]["name"] = name
        elif op in ("favorite", "toggle"):
            if not track:
                raise Missing
            ids = fav if op == "favorite" else lists[key]["ids"]
            if track in ids:
                ids.remove(track)
            elif len(ids) < 2000:
                ids.append(track)
            else:
                raise Denied
        elif op == "read":
            ids = fav if key == "favorites" else lists[key]["ids"]
            valid = [by_id[k] for k in ids if k in by_id]
            return dict(
                total=len(valid),
                offset=offset,
                folders=False,
                items=valid[offset : offset + s.opts["page"]]
                if queue
                else [
                    dict(t, thumbnail=cover(s, t))
                    for t in valid[offset : offset + s.opts["page"]]
                ],
            )
        elif op != "list":
            raise Denied
        if op != "list":
            await s.store.async_save(db)
        return dict(
            favorites=fav,
            lists=[
                dict(
                    id=k,
                    title=v["name"],
                    count=len(v["ids"]),
                    selected=track in v["ids"],
                )
                for k, v in lists.items()
            ],
        )


async def folder_tracks(s, key, recursive=False):
    """Resolve the complete selection before starting any device."""
    import re

    if "folders" not in sections(s):
        raise Denied
    pending = [key]
    visited = set()
    result = []
    ids = set()
    pages = 0
    revision = (s.instance, s.data["revision"])
    while pending:
        k = pending.pop()
        if k in visited or (k and not re.fullmatch("[a-f0-9]{64}", k)):
            raise Failure
        visited.add(k)
        offset = 0
        children = []
        rows = []
        while True:
            pages += 1
            if pages > 2000:
                raise Failure
            page = await s.api.get(
                "folders" + ("/" + k if k else ""), limit=200, offset=offset
            )
            for row in page["items"]:
                if row["type"] == "folder":
                    if recursive:
                        children.append(row["id"])
                elif row["type"] == "track" and row["id"] not in ids:
                    if not re.fullmatch("[a-f0-9]{32}", row["id"]):
                        raise Failure
                    ids.add(row["id"])
                    rows.append(row)
            offset += len(page["items"])
            if len(ids) > 20000 or len(children) + len(pending) > 2000:
                raise Failure
            if offset >= page["total"]:
                break
            if not page["items"]:
                raise Failure
        result.extend(
            sorted(
                rows,
                key=lambda t: (
                    (t.get("album") or "").casefold(),
                    t.get("disc") or 0,
                    t.get("track") or 0,
                    (t.get("title") or "").casefold(),
                ),
            )
        )
        pending.extend(reversed(children))
    if revision != (s.instance, s.data["revision"]):
        raise Failure
    return result
