"""Independent smoke client, stdlib only. Never follow redirects."""

import argparse
import getpass
import http.client
import json
from urllib.parse import urlsplit


def request(base, key, path, method="GET", chunk=None):
    url = urlsplit(base)
    if url.scheme == "https":
        kind = http.client.HTTPSConnection
    elif url.scheme == "http" and url.hostname == "127.0.0.1":
        kind = http.client.HTTPConnection
    else:
        raise ValueError("Use HTTPS, configured tailnet address or loopback")
    conn = kind(url.hostname, url.port, timeout=8)
    headers = {"Authorization": "Bearer " + key} if key else {}
    if chunk:
        headers["Range"] = chunk
    try:
        conn.request(method, "/api/v1/" + path, headers=headers)
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read(1048576)
    finally:
        conn.close()


def smoke(base, key):
    def fetch(path):
        status, _, data = request(base, key, path)
        if status != 200:
            raise RuntimeError(f'{path.split("/")[0]}: HTTP {status}')
        return json.loads(data)

    caps = fetch("capabilities")
    if caps["version"] != "1":
        raise RuntimeError("Unsupported version")
    status = fetch("status")
    if "playlists" in caps["scopes"]:
        fetch("playlists")
    if "library" in caps["scopes"]:
        rows = fetch("tracks?limit=1")["items"]
        if rows:
            track = fetch("tracks/" + rows[0]["id"])
            if "stream" in caps["scopes"]:
                for part in ("bytes=0-31", "bytes=-32"):
                    code, headers, data = request(
                        base, key, "stream/" + track["id"], chunk=part
                    )
                    if code != 206 or not data or "Content-Range" not in headers:
                        raise RuntimeError("Stream/seek unavailable")
    return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    args = parser.parse_args()
    print(smoke(args.base, getpass.getpass("Bearer: ")))
