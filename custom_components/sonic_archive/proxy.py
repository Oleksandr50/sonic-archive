"""Short-lived single-resource capability; no upstream URL supplied by callers."""

import asyncio, re, secrets, time
from aiohttp import web, ClientError
from homeassistant.helpers.http import HomeAssistantView, KEY_HASS
from homeassistant.helpers.network import get_url
from .const import DOMAIN
from .client import Failure, Auth


def grant(s, kind, ident, duration=0):
    if kind not in ("stream", "covers") or not re.fullmatch(
        "(?:b-)?[a-f0-9]{32}" if kind == "stream" else "[a-f0-9]{64}", ident
    ):
        raise ValueError
    if (
        not s.last_update_success
        or kind not in s.caps["scopes"]
        or kind == "covers"
        and not (s.opts["covers"] and s.caps.get("covers"))
    ):
        raise ValueError
    now = time.monotonic()
    ttl = (
        600 if kind == "covers" else min(43200, max(1800, float(duration or 0) + 1200))
    )
    if len(s.tickets) >= 4096:
        s.tickets = {k: v for k, v in s.tickets.items() if v[1] > now}
        if len(s.tickets) >= 4096:
            victim = next(
                (k for k, v in s.tickets.items() if v[0].startswith("covers/")), None
            )
            if not victim:
                raise ValueError
            del s.tickets[victim]
    key = secrets.token_urlsafe(32)
    s.tickets[key] = (kind + "/" + ident, now + ttl)
    return key


def resolve(s, key, now=None):
    t = s.tickets.get(key)
    if (
        t
        and t[1] > (time.monotonic() if now is None else now)
        and s.last_update_success
    ):
        return t
    return None


def link(s, kind, ident, duration=0):
    return (
        "/api/sonic_archive/media/"
        + s.entry.entry_id
        + "?t="
        + grant(s, kind, ident, duration)
    )


def cover(s, t):
    if (
        t.get("cover_id")
        and s.opts["covers"]
        and "covers" in s.caps["scopes"]
        and s.caps.get("covers")
    ):
        return link(s, "covers", t["cover_id"])
    return None


async def stream(s, t, extra=0):
    path = link(s, "stream", t["id"], float(t.get("duration") or 0) + extra)
    async with await s.api.open("stream/" + t["id"], "HEAD") as probe:
        mime = probe.content_type
        if not (
            mime.startswith("audio/")
            or mime in ("application/ogg", "application/octet-stream", "video/mp4")
        ):
            raise Failure
    return get_url(s.hass, allow_external=False, allow_cloud=False) + path, mime


class Relay(HomeAssistantView):
    url = "/api/sonic_archive/media/{entry}"
    name = "api:sonic_archive:media"
    requires_auth = False

    async def get(self, request, entry):
        s = request.app[KEY_HASS].data.get(DOMAIN, {}).get(entry)
        ticket = resolve(s, request.query.get("t")) if s else None
        if not ticket:
            raise web.HTTPNotFound
        rng = request.headers.get("Range")
        if rng is not None and (
            len(request.headers.getall("Range")) != 1
            or not re.fullmatch("bytes=(?:[0-9]{1,18}-[0-9]{0,18}|-[0-9]{1,18})", rng)
        ):
            raise web.HTTPRequestRangeNotSatisfiable
        if len(s.active) >= 12:
            raise web.HTTPTooManyRequests
        task = asyncio.current_task()
        s.active.add(task)
        out = None
        try:
            video = ticket[0].startswith("visualizations/")
            params = ticket[2] if video else None
            async with await s.api.open(
                ticket[0], request.method, rng, **({"params": params} if video else {})
            ) as resp:
                if resp.status != 416:
                    mime = resp.content_type
                    if video:
                        if mime != "video/mp4":
                            raise web.HTTPBadGateway
                    elif ticket[0].startswith("covers/"):
                        if mime != "image/jpeg":
                            raise web.HTTPBadGateway
                    elif not (
                        mime.startswith("audio/")
                        or mime
                        in ("application/octet-stream", "application/ogg", "video/mp4")
                    ):
                        raise web.HTTPBadGateway
                headers = {
                    k: resp.headers[k]
                    for k in (
                        "Content-Type",
                        "Content-Length",
                        "Accept-Ranges",
                        "Content-Range",
                    )
                    if k in resp.headers
                }
                headers.update(
                    {
                        "Cache-Control": "private, no-store",
                        "Referrer-Policy": "no-referrer",
                        "X-Content-Type-Options": "nosniff",
                    }
                )
                out = web.StreamResponse(status=resp.status, headers=headers)
                await out.prepare(request)
                if request.method != "HEAD":
                    async for chunk in resp.content.iter_chunked(65536):
                        if video and not resolve(s, request.query.get("t")):
                            break
                        await asyncio.wait_for(out.write(chunk), 30)
                await out.write_eof()
                return out
        except Auth:
            s.tickets.clear()
            s.entry.async_start_reauth(s.hass)
            raise web.HTTPUnauthorized from None
        except (ClientError, Failure, TimeoutError, ConnectionError):
            if out and out.prepared:
                out.force_close()
                return out
            raise web.HTTPBadGateway from None
        finally:
            s.active.discard(task)

    head = get


def video_path(s, track, mode, audio, position):
    import math

    if (
        mode not in s.caps.get("visualizations", [])
        or "visualize" not in s.caps["scopes"]
        or not re.fullmatch("[a-z]+", mode)
        or not re.fullmatch("[0-9a-f]{32}", track)
        or not math.isfinite(position)
        or not 0 <= position < 1000000
    ):
        raise Failure
    return "visualizations/" + mode + "/" + track, dict(
        audio=str(int(bool(audio))), offset=f"{position:.3f}"
    )


def video_link(s, row, mode, audio, position):
    path, params = video_path(s, row["id"], mode, audio, position)
    token = grant(s, "stream", row["id"], row.get("duration"))
    s.tickets[token] = (path, s.tickets[token][1], params)
    return (
        get_url(s.hass, allow_external=False, allow_cloud=False)
        + "/api/sonic_archive/media/"
        + s.entry.entry_id
        + "?t="
        + token
    )
