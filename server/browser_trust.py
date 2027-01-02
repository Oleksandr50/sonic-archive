"""Opt-in recovery of an existing session, not a second login mechanism."""
from datetime import datetime, timedelta
from hashlib import sha256
import hmac
from http.cookies import CookieError, SimpleCookie
from ipaddress import ip_address, ip_network
import math, os
import re
import secrets
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def next_six(zone, now):
    if not isinstance(zone, str) or not re.fullmatch(r'[A-Za-z0-9_+/-]{1,80}', zone):
        raise ValueError('timezone')
    try:
        local = datetime.fromtimestamp(now, ZoneInfo(zone))
    except (ZoneInfoNotFoundError, OSError) as exc:
        raise ValueError('timezone') from exc
    cutoff = local.replace(hour=6, minute=0, second=0, microsecond=0, fold=0)
    if cutoff.timestamp() <= now:
        cutoff += timedelta(days=1)
    end = cutoff.timestamp()
    if not 0 < end - now <= 26 * 3600:
        raise ValueError('timezone')
    return end


def valid_browser(value):
    return isinstance(value, str) and bool(re.fullmatch('[a-f0-9]{64}', value))


def allowed(request):
    host = request.headers.get('Host', '')
    origin = request.headers.get('Origin')
    if not host or request.headers.get_content_type() != 'application/json':
        return False
    if origin == 'https://' + host:
        return True
    if origin != 'http://' + host:
        return False
    # HTTP: exact configured private Docker endpoint and same origin only.
    address, port = request.server.server_address[:2]
    if ip_address(address).is_unspecified:
        address, port = request.connection.getsockname()[:2]
    peer = ip_address(request.client_address[0])
    if ip_address(address).is_loopback and peer.is_loopback:
        return host in (f'localhost:{port}', f'{address}:{port}')
    mesh = ip_network('100.64.0.0/10')
    if os.getenv('SONIC_DOCKER')=='1' and host in (os.getenv('SONIC_PUBLIC_ENDPOINT'),os.getenv('SONIC_VPN_ENDPOINT')):
        try:
            public,external=host.rsplit(':',1);ip=ip_address(public)
            lan=any(ip in ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')) and host==os.getenv('SONIC_PUBLIC_ENDPOINT')
            if 0<int(external)<65536 and (ip in mesh or ip.is_loopback or lan) and ((lan and peer.is_private) or str(peer)==os.getenv('SONIC_INGRESS') or (ip in mesh and peer in mesh) or (ip.is_loopback and peer.is_loopback)):return True
        except ValueError:return False
    return ip_address(address) in mesh and peer in mesh and host == f'{address}:{port}'


def name(request):
    endpoint=os.getenv('SONIC_PUBLIC_ENDPOINT','')
    if request.headers.get('Host')==os.getenv('SONIC_VPN_ENDPOINT'):endpoint=os.getenv('SONIC_VPN_ENDPOINT','')
    if os.getenv('SONIC_DOCKER')=='1' and endpoint and request.headers.get('Host')==endpoint and endpoint.split(':')[-1].isdigit():return 'sonic_trust_'+endpoint.split(':')[-1]
    return f'sonic_trust_{request.server.server_port}'


def cookie(request, value='', ttl=0):
    secure = '; Secure' if request.headers.get('Origin', '').startswith('https://') else ''
    return (f'{name(request)}={value}; Max-Age={math.ceil(ttl)}; Path=/login; '
            f'HttpOnly; SameSite=Strict{secure}')


def fingerprint(request):
    try:
        part = SimpleCookie(request.headers.get('Cookie', '')).get(name(request))
    except CookieError:
        return None
    if part and valid_browser(part.value):
        return sha256(part.value.encode()).digest()
    return None


# All updates share the library session lock. Cookie alone cannot restore access:
# cookies ignore ports, whereas the separate browser nonce is scoped to the origin.
def issue(request, token, browser, end):
    lib = request.lib
    previous = fingerprint(request) if allowed(request) else None
    with lib.lock:
        if token not in lib.sessions:
            return 401, {}, None
        user = lib.sessions[token][0]
        required = bool(lib.users[user].get('must_change'))
        result = dict(user=user, token=token, must_change=required)
        old = lib.trusted.pop(previous, None)
        if old:
            lib.sessions.pop(old[0], None)
        lib.trusted = {k: v for k, v in lib.trusted.items() if v[0] in lib.sessions}
        if not end or required:
            return 200, result, cookie(request) if previous else None
        ttl = end - time.time()
        if ttl <= 0:
            lib.sessions.pop(token, None)
            return 401, {}, cookie(request)
        raw = secrets.token_hex(32)
        lib.sessions[token] = (user, time.monotonic() + ttl)
        lib.trusted[sha256(raw.encode()).digest()] = (token, browser, request.headers['Origin'], end)
        result['trustUntil'] = end
        return 200, result, cookie(request, raw, ttl)


def resume(request, browser):
    lib = request.lib
    if not allowed(request):
        return 403, {}
    key = fingerprint(request)
    with lib.lock:
        entry = lib.trusted.get(key)
        if not entry or not valid_browser(browser):
            return 401, {}
        token, expected, origin, end = entry
        if origin != request.headers['Origin'] or not hmac.compare_digest(browser, expected):
            return 401, {}
        active = lib.sessions.get(token)
        account = lib.users.get(active[0]) if active else None
        if (not account or account.get('disabled') or account.get('must_change')
                or active[1] <= time.monotonic() or end <= time.time()):
            lib.trusted.pop(key, None)
            lib.sessions.pop(token, None)
            return 401, {}
        return 200, dict(user=active[0], token=token, trustUntil=end, must_change=False)
