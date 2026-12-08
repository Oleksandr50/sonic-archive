"""Protocol registry; only discovered LAN devices may be saved by an admin."""
import hashlib,ipaddress,json,mimetypes,socket,threading,time,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from arylic import Arylic

def reachable(d):
 try:
  with socket.create_connection((d['host'],d['port']),timeout=.4):return True
 except OSError:return False

def lan(host):
 a=ipaddress.ip_address(host)
 return a.version==4 and a.is_private and not a.is_loopback and not a.is_link_local

class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None

class CastProvider:
 protocol='cast'
 def discover(self):
  import pychromecast.discovery
  infos,b=pychromecast.discovery.discover_chromecasts(timeout=6)
  try:return [{'id':'cast:'+str(x.uuid),'protocol':'cast','name':x.friendly_name,'type':x.model_name,'host':x.host,'port':x.port} for x in infos if x.host and lan(x.host)]
  finally:pychromecast.discovery.stop_discovery(b)

class ArylicProvider:
 protocol='arylic'
 def __init__(self,legacy):self.legacy=legacy
 def discover(self):
  http=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
  result=[];seen=set();sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP);sock.settimeout(.3)
  try:
   sock.sendto(b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: urn:schemas-upnp-org:device:MediaRenderer:1\r\n\r\n',('239.255.255.250',1900));end=time.monotonic()+3
   while time.monotonic()<end:
    try:body,addr=sock.recvfrom(65536)
    except socket.timeout:continue
    headers=dict(line.split(':',1) for line in body.decode(errors='replace').split('\r\n') if ':' in line);url=next((v.strip() for k,v in headers.items() if k.lower()=='location'),None)
    if not url or url in seen:continue
    seen.add(url);u=urlsplit(url)
    if not u.hostname or u.hostname!=addr[0] or not lan(u.hostname) or u.scheme!='http':continue
    try:
     with http.open(url,timeout=1) as r:root=ET.fromstring(r.read(256000))
     values={e.tag.split('}')[-1]:e.text or '' for e in root.iter()}
     # Confirm the supported Linkplay HTTP protocol, not every generic renderer.
     with http.open('http://'+u.hostname+'/httpapi.asp?command=getPlayerStatus',timeout=1) as r:status=json.load(r)
     if 'status' not in status or not values.get('UDN'):continue
     result.append({'id':'arylic:'+values['UDN'],'protocol':'arylic','name':values.get('friendlyName','Arylic'),'type':values.get('modelName','Arylic / Linkplay'),'host':u.hostname,'port':80})
    except Exception:continue
  finally:sock.close()
  if self.legacy and not any(d['host']==self.legacy.host for d in result):
   if reachable({'host':self.legacy.host,'port':80}):result.append({'id':'arylic:legacy','protocol':'arylic','name':'Arylic S10+','type':'Arylic / Linkplay','host':self.legacy.host,'port':80})
  return result

class CastPlayer(Arylic):
 def __init__(self,lib,config,record):
  import pychromecast
  from pychromecast.models import CastInfo
  from uuid import UUID
  # Use the resolved LAN endpoint. Identity remains the mDNS UUID, not the IP.
  self.cast=pychromecast.get_chromecast_from_host((record['host'],record['port'],UUID(str(record['id']).split(':',1)[1]),record['type'],record['name']),tries=1,timeout=4)
  self.cast.wait(timeout=6);self.media=self.cast.media_controller
  super().__init__(lib,config)
 def command(self,command):
  if command=='getPlayerStatus':
   self.media.update_status();s=self.media.status
   status={'PLAYING':'play','PAUSED':'pause','BUFFERING':'load','IDLE':'stop'}.get(s.player_state,'stop')
   duration=float(s.duration or 0);pos=float(s.adjusted_current_time or 0)
   if s.player_state=='IDLE' and s.idle_reason=='FINISHED':pos=duration
   return {'status':status,'curpos':int(pos*1000),'totlen':int(duration*1000),'vol':round((self.cast.status.volume_level or 0)*100)}
  if command=='setPlayerCmd:loopmode:4':return 'OK'
  if command.startswith('setPlayerCmd:play:'):
   identifier=self.state['queue'][self.state['index']];path=self.lib.files[identifier];url=command.split('setPlayerCmd:play:',1)[1]
   self.media.play_media(url,mimetypes.guess_type(path.name)[0] or 'audio/mpeg',title=path.stem);self.media.block_until_active(timeout=8)
  elif command=='setPlayerCmd:pause':self.media.pause()
  elif command=='setPlayerCmd:resume':self.media.play()
  elif command=='setPlayerCmd:stop':self.media.stop()
  elif command.startswith('setPlayerCmd:vol:'):self.cast.set_volume(int(command.rsplit(':',1)[1])/100)
  else:raise ValueError('Неподдерживаемая команда Cast')
  return 'OK'

class Devices:
 def __init__(self,lib,root,port,legacy=None):
  self.lib=lib;self.root=Path(root);self.path=self.root/'devices.json';self.port=port;self.legacy=legacy;self.lock=threading.RLock();self.found={};self.players={};self.scanning=False;self.errors=[]
  self.saved=json.loads(self.path.read_text()) if self.path.exists() else {};self.providers=[CastProvider(),ArylicProvider(legacy)]
  threading.Thread(target=self.monitor,daemon=True).start()
 def persist(self):
  from sonic import write_private
  write_private(self.path,self.saved)
 def snapshot(self):
  with self.lock:return {'saved':[dict(d,available=bool(d.get('available'))) for d in self.saved.values()],'found':list(self.found.values()),'scanning':self.scanning,'errors':list(self.errors)}
 def refresh_availability(self):
  with self.lock:items=list(self.saved.items())
  for key,d in items:
   ok=reachable(d)
   with self.lock:
    if key in self.saved:self.saved[key]['available']=ok
 def monitor(self):
  while True:self.refresh_availability();time.sleep(10)
 def search(self):
  with self.lock:
   if self.scanning:return self.snapshot()
   self.scanning=True;self.errors=[]
  threading.Thread(target=self.scan,daemon=True).start();return self.snapshot()
 def scan(self):
  results={};errors=[]
  for provider in self.providers:
   try:
    for d in provider.discover():d['available']=reachable(d);results[d['id']]=d
   except Exception as e:errors.append(provider.protocol+': '+type(e).__name__)
  with self.lock:
   self.found=results;self.errors=errors
   for key,d in results.items():
    if key in self.saved:self.saved[key].update(d)
   self.persist();self.scanning=False
 def action(self,d):
  if d.get('action')=='search':return self.search()
  key=d.get('id')
  with self.lock:
   if d.get('action')=='add':
    if key not in self.found:raise ValueError('Повторите поиск: устройство не найдено')
    self.saved[key]=dict(self.found[key]);self.persist()
   elif d.get('action')=='remove':
    player=self.players.get(key)
    if player and player.state['active']:player.action({'action':'stop'})
    if player:
     player.tickets.clear();player.closed=True
     if hasattr(player,'cast'):player.cast.disconnect()
     self.players.pop(key,None)
    self.saved.pop(key,None);self.persist()
   else:raise ValueError('Неизвестное действие')
   return self.snapshot()
 def player(self,key):
  with self.lock:
   if key not in self.saved:raise ValueError('Устройство не добавлено')
   d=dict(self.saved[key])
   if self.legacy and d['protocol']=='arylic' and d['host']==self.legacy.host:return self.legacy
   if key in self.players:
    cached=self.players[key]
    if not hasattr(cached,'cast') or (cached.cast.socket_client.is_connected and cached.cast.socket_client.is_alive()):return cached
    cached.closed=True
    # Retire the dead transport; preserve queue contents but do not auto-restart audio.
    with cached.lock:cached.state['active']=False;cached.save()
    try:cached.cast.disconnect()
    except Exception:pass
    self.players.pop(key,None)
   if not reachable(d):raise ValueError('Устройство недоступно')
   s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
   try:s.connect((d['host'],d['port']));local=s.getsockname()[0]
   finally:s.close()
   if not lan(local):raise ValueError('Не найден LAN-адрес Ubuntu')
   stem=hashlib.sha256(key.encode()).hexdigest();config=self.root/('device-'+stem+'.json')
   from sonic import write_private
   write_private(config,{'host':d['host'],'lan_url':f'http://{local}:{self.port}','state':str(self.root/('queue-'+stem+'.json')),'audio_route':'/device-audio'})
   player=CastPlayer(self.lib,config,d) if d['protocol']=='cast' else Arylic(self.lib,config)
   self.players[key]=player;return player
 def audio(self,ticket,ip):
  with self.lock:players=list(self.players.values())
  for p in players:
   path=p.audio(ticket,ip)
   if path:return path,p
  return None,None
