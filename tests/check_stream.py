"""Loopback-only test with disposable credentials and a synthetic WAV."""
import hashlib, json, os, secrets, socket, subprocess, sys, tempfile, time, wave
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request

root = Path(__file__).resolve().parents[1]
http = build_opener(ProxyHandler({}))
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    music = work / 'music'
    music.mkdir()
    audio = music / 'Test.wav'
    with wave.open(str(audio), 'wb') as out:
        out.setparams((1, 2, 16000, 0, 'NONE', 'NONE'))
        out.writeframes(bytes(range(256)) * 250)
    password, salt = secrets.token_hex(24), secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    users = work / 'users.json'
    users.write_text(json.dumps({'admin': dict(id=secrets.token_hex(16), name='Test',
        role='admin', salt=salt, hash=digest.hex(), must_change=False)}))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    def api(path, body=None, token=None):
        headers = {'Content-Type':'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        req = Request(url+path, json.dumps(body).encode() if body else None, headers)
        with http.open(req, timeout=10) as r:
            return json.load(r)
    proc = subprocess.Popen([os.environ.get('SONIC_TEST_PYTHON', sys.executable), '-B',
        str(root/'server/sonic.py'), '--users', str(users), 'serve', '--root', str(music),
        '--host', '127.0.0.1', '--port', str(port)], cwd=work, stderr=work.joinpath('stderr').open('wb'))
    try:
        for i in range(300):
            if proc.poll() is not None:
                raise RuntimeError((work/'stderr').read_text()[-800:])
            try:
                with http.open(url+'/',timeout=2) as r:
                    if r.status == 200: break
            except OSError:
                time.sleep(.1)
        else: raise TimeoutError('startup')
        token = api('/login',dict(login='admin',password=password))['token']
        for i in range(150):
            tracks = api('/catalog', token=token)['tracks']
            if tracks: break
            time.sleep(.1)
        if len(tracks)!=1: raise RuntimeError('WAV indexing failed')
        path = api('/stream-ticket',dict(id=tracks[0]['id']),token)['path']
        for offset in (0, 2048):
            req = Request(url+path, headers={'Range':f'bytes={offset}-{offset+255}'})
            with http.open(req,timeout=5) as r:
                if r.status!=206 or r.read()!=audio.read_bytes()[offset:offset+256]:
                    raise RuntimeError('Incorrect range')
        print('PASS: web UI, login, WAV indexing, ticket, two HTTP 206 byte ranges')
    finally:
        if proc.poll() is None: proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()
