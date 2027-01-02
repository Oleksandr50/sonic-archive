"""Optional Linux user relay. No admin endpoints or credentials on LAN."""
import http.client,http.server,ipaddress,socket,socketserver,threading,os,sys,json,secrets,re,time,hmac,hashlib,shutil
from pathlib import Path

def sign(key,ip,path):return hmac.new(key,(ip+' '+path).encode(),hashlib.sha256).hexdigest()

def origin(headers,path,peer):
    addr=headers.get('X-Sonic-Peer','');sig=headers.get('X-Sonic-Relay','')
    if not sig or not os.getenv('SONIC_LAN'):return peer
    try:
        net=ipaddress.ip_interface(os.environ['SONIC_LAN']).network
        if ipaddress.ip_address(addr) not in net:return peer
        key=Path('/run/sonic-lan/key').read_bytes()
        if len(key)==32 and hmac.compare_digest(sign(key,addr,path),sig):return addr
    except (OSError,ValueError,TypeError):pass
    return peer

class Relay(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        ip=self.client_address[0]
        if ipaddress.ip_address(ip) not in self.server.net:return self.send_error(403)
        if not re.fullmatch(r'/device-audio[?]t=[A-Za-z0-9_-]{20,128}',self.path):return self.send_error(404)
        hdr={'X-Sonic-Peer':ip,'X-Sonic-Relay':sign(self.server.key,ip,self.path)}
        if 'Range' in self.headers:
            if not re.fullmatch(r'bytes=[0-9]{0,20}-[0-9]{0,20}',self.headers['Range']):return self.send_error(416)
            hdr['Range']=self.headers['Range']
        c=http.client.HTTPConnection(*self.server.upstream,timeout=45)
        try:
            c.request(self.command,self.path,headers=hdr);r=c.getresponse()
            self.send_response(r.status)
            for k in ('Content-Length','Content-Type','Content-Range','Accept-Ranges','Cache-Control','Access-Control-Allow-Origin'):
                if r.getheader(k):self.send_header(k,r.getheader(k))
            self.end_headers()
            if self.command!='HEAD':shutil.copyfileobj(r,self.wfile,65536)
        except (OSError,http.client.HTTPException):self.close_connection=True
        finally:c.close()
    do_HEAD=do_GET

class Scan(socketserver.BaseRequestHandler):
    def handle(self):
        from devices import ArylicProvider,CastProvider
        if time.monotonic()-self.server.last>12:
            self.server.last=time.monotonic();self.server.result=[]
            for provider in [CastProvider(),ArylicProvider(None)]:
                try:
                    for row in provider.discover():
                        if ipaddress.ip_address(row['host']) in self.server.net:self.server.result.append(row)
                except Exception:print('Discovery unavailable:',provider.protocol,flush=True)
        self.request.sendall(json.dumps(self.server.result[:100]).encode())

def discover():
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(30);s.connect('/run/sonic-lan/scan')
        with s.makefile('rb') as r:return json.loads(r.read(512000))

if __name__=='__main__':
    if not os.getuid():raise SystemExit('non-root required')
    here=Path(__file__).resolve().parent;sys.path[:0]=[str(here),str(here.parent/'cast-deps')]
    addr=ipaddress.IPv4Interface(sys.argv[1]);port=int(sys.argv[2]);upstream=(str(ipaddress.IPv4Address(sys.argv[3])),int(sys.argv[4]))
    if not addr.ip.is_private or addr.network.prefixlen<16 or addr.ip.is_unspecified:raise ValueError()
    base=here.parent/'lan-runtime';base.mkdir(exist_ok=True);base.chmod(0o755)
    key=base/'key';key.write_bytes(secrets.token_bytes(32));key.chmod(0o644)
    sock=base/'scan'
    if sock.is_socket():sock.unlink()
    with socketserver.UnixStreamServer(str(sock),Scan) as scan,http.server.ThreadingHTTPServer((str(addr.ip),port),Relay) as web:
        sock.chmod(0o666);web.key=key.read_bytes();web.upstream=upstream;scan.net=web.net=addr.network;scan.last=-100;scan.result=[]
        threading.Thread(target=scan.serve_forever,daemon=True).start();web.serve_forever()
