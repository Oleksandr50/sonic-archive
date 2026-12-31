"""Read-only Sonic v1 transport. Never follow redirects with credentials."""

import json, ipaddress, re
import aiohttp
from yarl import URL


class Failure(Exception):
    pass


class Auth(Failure):
    pass


class Denied(Failure):
    pass


class Version(Failure):
    pass


class Offline(Failure):
    pass


class Missing(Failure):
    pass


def normalize(raw, lan=False):
    u = URL(raw.strip())
    if (
        not u.host
        or u.user is not None
        or u.password is not None
        or u.query_string
        or u.fragment
        or u.path.rstrip("/") not in ("", "/api/v1")
        or u.scheme not in ("http", "https")
    ):
        raise ValueError
    if u.scheme == "http":
        addr = ipaddress.ip_address(u.host)
        private = any(addr in ipaddress.ip_network(net) for net in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12"))
        if not (addr.is_loopback or addr in ipaddress.ip_network("100.64.0.0/10") or (lan is True and private)):
            raise ValueError
    return str(u.origin()).rstrip("/")


class Client:
    def __init__(self, session, base, key, connect=5, timeout=15, lan=False):
        self.session = session
        self.base = normalize(base, lan)
        self._key = key.strip()
        self.connect = connect
        self.timeout = timeout
        if not re.fullmatch("[A-Za-z0-9_-]{43}", self._key):
            raise Auth

    async def open(self, path, method="GET", byte_range=None, params=None):
        if not re.fullmatch(
            r"(?:capabilities|status|playlists|openapi[.]json|folders(?:/[a-f0-9]{64})?|audiobooks(?:/[a-f0-9]{64}/chapters)?|history|favorites|visualizations|visualizations/[a-z]+/[a-f0-9]{32}|stream/b-[a-f0-9]{32}|tracks|(?:tracks|stream)/[a-f0-9]{32}|covers/[a-f0-9]{64})",
            path,
        ):
            raise Missing
        binary = path.startswith(("stream/", "covers/", "visualizations/"))
        headers = {
            "Authorization": "Bearer " + self._key,
            "Accept-Encoding": "identity",
        }
        if byte_range:
            headers["Range"] = byte_range
        try:
            resp = await self.session.request(
                method,
                self.base + "/api/v1/" + path,
                params=params,
                headers=headers,
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(
                    total=None if binary else self.timeout,
                    connect=self.connect,
                    sock_read=45 if binary else self.timeout,
                ),
            )
        except (aiohttp.ClientError, TimeoutError):
            raise Offline from None
        if resp.status in (200, 206) or (binary and resp.status == 416):
            return resp
        resp.close()
        raise {401: Auth, 403: Denied, 404: Missing}.get(resp.status, Offline)()

    async def get(self, path, **query):
        try:
            async with await self.open(path, params=query) as res:
                data = bytearray()
                async for part in res.content.iter_chunked(65536):
                    data.extend(part)
                    if len(data) > 16 * 1024 * 1024:
                        raise Offline
                result = json.loads(data)
                if not isinstance(result, dict):
                    raise Offline
                return result
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise Offline from None

    async def probe(self):
        caps = await self.get("capabilities")
        if caps.get("version") != "1":
            raise Version
        if not {"library", "stream"}.issubset(caps.get("scopes", [])):
            raise Denied
        if "visualize" in caps["scopes"] and caps.get("visualizations"):
            try:
                offered = (await self.get("visualizations")).get("items", [])
                caps["visualizations"] = [
                    m for m in caps["visualizations"] if m in offered
                ]
            except Failure:
                caps["visualizations"] = []
        else:
            caps["visualizations"] = []
        status = await self.get("status")
        if not all(
            k in status
            for k in ("instance", "revision", "count", "scanning", "degraded")
        ):
            raise Version
        return caps, status
