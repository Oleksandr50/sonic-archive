"""Protocol registry; only discovered LAN devices may be saved by an admin."""
import sys,secrets,os
import hashlib,ipaddress,json,mimetypes,socket,threading,time,urllib.request,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from arylic import Arylic
import tv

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
  try:return [{'id':'cast:'+str(x.uuid),'protocol':'cast','name':x.friendly_name,'type':x.model_name,'cast_type':getattr(x,'cast_type',None),'host':x.host,'port':x.port} for x in infos if x.host and lan(x.host)]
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

class CastEvents:
 # Socket callbacks must not take player.lock: disconnect joins the socket thread.
 def __init__(self,player):
  self.player=player;self.finished=None
 def new_media_status(self,status):
  url=status.content_id
  if url and url==self.player.expected:
   self.finished=url if status.player_state=='IDLE' and status.idle_reason=='FINISHED' else None
  elif url or status.idle_reason:self.finished=None
 def load_media_failed(self,item,error_code):
  if getattr(self.player,'events',None) is self:
   self.player.event('receiver_failed',code=error_code if type(error_code) is int else None)

class CastPlayer(Arylic):
 def __init__(self,lib,config,record):
  self.record=record
  self.trace=secrets.token_hex(4);self.seq=0;self.gap_since=None;self.last_event=None
  self.cast=self.media=self.expected=None
  self.previous_url=self.previous_session=self.previous_time=None
  super().__init__(lib,config)
  with self.lock:
   bookmark=self.state.get('cast_pause')
   if self.valid_pause(bookmark):
    self.status.update(position=bookmark['position'],duration=bookmark['duration'],status='pause')
    self.state['active']=True  # logical queue only: no ticket or transport
 def event(self,event,**fields):
  # Fixed event labels only. No URLs, IDs, exception text, IP or metadata.
  try:
   print('cast_v1',json.dumps(dict(event=event,trace=self.trace,seq=self.seq,
         item=self.state['index']+1,count=len(self.state['queue']),
         pos=round(self.status['position'],2),**fields),separators=(',',':')),
         file=sys.stderr,flush=True)
  except Exception:pass  # Diagnostics must not stop audio.
 def valid_pause(self,b):
  q=self.state['queue'];i=self.state['index']
  return (isinstance(b,dict) and 0<=i<len(q) and b.get('id')==q[i]
          and all(type(b.get(k)) in (int,float) and 0<=b[k]<=1e8 for k in ('position','duration')))
 def save_pause(self):
  self.state['cast_pause']=dict(id=self.state['queue'][self.state['index']],
                                position=self.status['position'],duration=self.status['duration'])
  self.save()
 def start(self,offset=0):
  # Keep a resume checkpoint until this LOAD is confirmed by PLAYING.
  if not self.valid_pause(self.state.get('cast_pause')):self.state.pop('cast_pause',None)
  self.resuming='cast_pause' in self.state
  self.seq+=1;self.gap_since=None;self.last_event=None
  self.event('load',offset=round(offset,2))
  try:super().start(offset)
  except Exception as exc:
   self.event('load_failed',error=type(exc).__name__);raise
 def finish(self):
  b=self.state.pop('cast_pause',None)
  if getattr(self,'resuming',False) and not getattr(self,'retired',False) and self.valid_pause(b):
   self.status.update(position=b['position'],duration=b['duration'])
   self.state['active']=True;self.suspend();return
  self.event('end');super().finish()
 def poll(self):
  if not self.state['active'] or self.status['status']=='pause':return
  try:super().poll()
  except Exception as exc:
   self.event('poll_failed',error=type(exc).__name__);raise
  state=self.status['status']
  if state!=self.last_event or time.monotonic()>=getattr(self,'report_due',0):
   self.last_event=state;self.report_due=time.monotonic()+60
   self.event('state',state=state,elapsed=round(time.monotonic()-self.started,1),
              duration=round(self.status['duration'],2),failed=bool(self.status['error']))
  if self.status['status']=='play' and getattr(self,'resuming',False):
   self.resuming=False;self.state.pop('cast_pause',None);self.save()
 def connect(self):
  import pychromecast
  from uuid import UUID
  d=self.record
  self.cast=pychromecast.get_chromecast_from_host((d['host'],d['port'],UUID(d['id'].split(':',1)[1]),d['type'],d['name']),tries=1,timeout=4)
  self.cast.wait(timeout=6)
  if self.cast.status is None:raise TimeoutError()
  self.media=self.cast.media_controller
 def release(self):
  super().release()
  self.seek_until=self.volume_until=0
  self.drop_connection()
 def drop_connection(self):
  self.events=self.previous_url=self.previous_session=self.previous_time=None
  cast=getattr(self,'cast',None)
  self.cast=self.media=self.expected=None
  if cast is not None:
   try:cast.disconnect(timeout=2)
   except Exception:pass
 def suspend(self):
  # Resume is an explicit new LOAD at the saved offset, not a held socket.
  self.resuming=False
  super().suspend();self.release();self.save_pause();self.event('pause')
 def can_seek(self):
  if not self.state['active'] or self.status['duration']<=0:return False
  if self.status['status']=='pause':return True
  if getattr(self,'video_mode',None):return False
  s=self.media.status if self.media is not None else None
  return bool(s and self.expected and s.content_id==self.expected and s.media_session_id is not None
              and s.player_state=='PLAYING' and getattr(s,'supports_seek',True))
 def snapshot(self):
  with self.lock:return dict(super().snapshot(),seekable=self.can_seek())
 def action(self,data):
  with self.lock:
   op=data.get('action')
   if op in ('stop','resume','select','play','pause','next','prev','seek'):self.event('command',op=op)
   if op=='stop':self.resuming=False
   if op in ('select','play') and self.status['status']=='pause' and self.state['queue']:
    q=self.state['queue'];same=op=='select' or data.get('ids') in (q,self.state.get('original'))
    if same and data.get('id')==q[self.state['index']] and data.get('position',0)==0:
     return super().action({'action':'resume'})
   if op!='seek':
    try:return super().action(data)
    except Exception as exc:
     self.event('command_failed',error=type(exc).__name__);raise
   position=data.get('position')
   if getattr(self,'retired',False) or not self.can_seek():raise ValueError('Устройство недоступно')
   if type(position) not in (int,float) or not 0<=position<=self.status['duration']:raise ValueError('Invalid position')
   if self.status['status']!='pause':
    self.media.send_message_nocheck({'type':'SEEK','currentTime':position,'mediaSessionId':self.media.status.media_session_id,
                                    'resumeState':'PLAYBACK_START'},inc_session_id=True)
    self.previous_time=None;self.seek_until=time.monotonic()+2
   self.status['position']=position
   if self.status['status']=='pause':self.save_pause()
   return self.snapshot()
 def cast_volume(self):
  status=self.cast.status
  if status is None:return self.status['volume']
  level=0 if getattr(status,'volume_muted',False) is True else round((status.volume_level or 0)*100)
  # SET_VOLUME is asynchronous; do not jump back on the preceding report.
  if time.monotonic()<getattr(self,'volume_until',0) and level!=self.status['volume']:
   return self.status['volume']
  self.volume_until=0
  return level
 def probe(self,interval):
  # This is a read on an already-open namespace, never another launch or LOAD.
  now=time.monotonic()
  if now<self.next_probe:return
  self.next_probe=now+interval
  namespaces=getattr(self.cast.socket_client,'app_namespaces',None)
  if isinstance(namespaces,(tuple,list,set,frozenset)) and self.media.namespace in namespaces:
   try:self.media.send_message_nocheck({'type':'GET_STATUS'})
   except Exception as exc:self.event('probe_failed',error=type(exc).__name__)
 def handoff(self,s,ours):
  # PyChromecast merges partial updates: a new contentId may still carry
  # the previous mediaSessionId, playback time and terminal state.
  now=time.monotonic()
  old_url=bool(self.previous_url and s.content_id==self.previous_url)
  old_id=self.previous_session is not None and s.media_session_id==self.previous_session
  # Before the first poll, an explicit FINISHED for the new URL can be a
  # short track with a reused session ID. Never let a retired ID end a
  # different session after the new PLAYING has been confirmed.
  terminal=s.player_state=='IDLE' and (self.seen_play or s.idle_reason!='FINISHED')
  stale=old_url or (ours and old_id and (terminal or s.player_state=='PAUSED'))
  if self.seen_play:
   if not stale:return None
   if now>=self.transition_until:
    self.event('handoff_timeout');return dict(status='stop',finished=False)
   phase='late_previous'
   if self.last_transition!=phase:self.next_probe=0
  else:
   if now-self.started>=30:
    if stale:
     self.event('handoff_timeout');return dict(status='stop',finished=False)
    return None
   # A receiver switching tracks can report the new URL with INTERRUPTED
   # before its LOAD reply, even after reconnect (no previous session ID).
   # Keep the ticket briefly, but never replay or infer PLAYING from HTTP.
   if (ours and s.player_state=='IDLE' and s.idle_reason=='INTERRUPTED'
       and now-self.started<5):
    phase='interrupted'
    if self.last_transition!=phase:self.next_probe=0
   elif stale:phase='previous'
   elif not ours:
    if s.content_id:return None  # never probe another sender
    phase='no_status'
   elif s.player_state in ('UNKNOWN','IDLE',None) and not s.idle_reason:phase='loading'
   elif s.player_state=='BUFFERING':phase='buffering'
   else:return None
  if self.last_transition!=phase:
   self.event('handoff',phase=phase);self.last_transition=phase
  self.probe(2)
  return dict(status='play' if self.seen_play else 'load',curpos=int(self.status['position']*1000),
              vol=self.cast_volume(),finished=False)
 def command(self,command):
  if command=='getPlayerStatus':
   # Never use update_status: it may launch an app without a media namespace.
   s=self.media.status
   if getattr(self,'expected',None):
    client=self.cast.socket_client
    if not client.is_alive():
     self.event('socket_closed');raise ValueError('Устройство недоступно')
    namespaces=getattr(client,'app_namespaces',None)
    known=isinstance(namespaces,(tuple,list,set,frozenset))
    # FINISHED may be replaced by an empty status between two polls. Never
    # relaunch a closed app or advance when another sender has taken over.
    if (client.is_connected and not s.content_id and not s.idle_reason
        and self.events and self.events.finished==self.expected
        and known and self.media.namespace in namespaces):
     self.event('latched_finish');self.seen_play=True;self.resuming=False
     return dict(status='stop',finished=True,vol=self.cast_volume())
    # Let the existing transport recover briefly; never reconnect or issue LOAD here.
    if not client.is_connected or (self.seen_play and not s.content_id and not s.idle_reason):
     if self.gap_since is None:
      self.gap_since=time.monotonic();self.event('gap')
     if time.monotonic()-self.gap_since<5:
      return dict(status='load',curpos=int(self.status['position']*1000),vol=self.status['volume'],finished=False)
     self.event('gap_timeout');raise ValueError('Устройство недоступно')
    if self.gap_since is not None:self.event('recovered');self.gap_since=None
    # PyChromecast maps extendedStatus.LOADING to IDLE + contentId.
    # Do not invalidate the URL while the receiver still needs its first Range.
    ours=s.content_id==self.expected
    transition=self.handoff(s,ours)
    if transition is not None:return transition
    if ours and s.player_state=='PLAYING' and not self.seen_play:
     self.transition_until=time.monotonic()+5
     if s.media_session_id==self.previous_session:self.previous_session=None
    if ours and s.player_state=='IDLE' and s.idle_reason=='FINISHED':
     self.resuming=False
     # A unique per-LOAD capability identifies even a track shorter than a poll.
     if known and self.media.namespace not in namespaces:
      self.event('channel_closed');return dict(status='stop',finished=False)
     self.seen_play=True
    if ours and s.player_state=='BUFFERING' and self.seen_play:
     self.clock_anchor=None;self.probe(3)
    if not self.seen_play and not ours and time.monotonic()-self.started<30:
     return dict(status='load',curpos=int(self.status['position']*1000),vol=self.cast_volume(),finished=False)
    if not ours:
     self.event('foreign' if s.content_id else 'no_media');return dict(status='stop',finished=False)
    if s.player_state=='IDLE':
     reason=s.idle_reason if s.idle_reason in ('FINISHED','CANCELLED','INTERRUPTED','ERROR') else 'UNKNOWN'
     self.event('idle',reason=reason)
   status={'PLAYING':'play','PAUSED':'pause','BUFFERING':'load','IDLE':'stop'}.get(s.player_state,'stop')
   duration=float(s.duration or 0);pos=float(s.adjusted_current_time or 0)
   if getattr(self,'video_mode',None):
    duration=self.status['duration'] or duration+self.video_offset
    pos+=self.video_offset
   if status=='play' and getattr(self,'previous_url',None):
    # Missing currentTime/duration are silently carried over by MediaStatus.
    # Do not request the new file's spectrum at an offset in the old file.
    if duration==self.previous_length and self.status['duration']:
     duration=self.status['duration']
    if self.previous_time is not None and getattr(s,'current_time',None)==self.previous_time:
     now=time.monotonic()
     if self.clock_anchor is None:
      self.clock_anchor=(now,self.status['position'])
      self.event('handoff',phase='inherited_clock');self.next_probe=0
     start,offset=self.clock_anchor
     pos=offset+max(0,now-start)
     if duration>0:pos=min(pos,duration)
     self.probe(2 if now-start<10 else 12)
    else:self.previous_time=None
   if status=='play' and getattr(self,'expected',None):self.probe(12)
   if status=='load' and not pos:pos=self.status['position']
   if time.monotonic()<getattr(self,'seek_until',0):
    if abs(pos-self.status['position'])>2:pos=self.status['position']
    else:self.seek_until=0
   if s.player_state=='IDLE' and s.idle_reason=='FINISHED':pos=duration
   return {'status':status,'finished':s.player_state=='IDLE' and s.idle_reason=='FINISHED','curpos':int(pos*1000),'totlen':int(duration*1000),'vol':self.cast_volume()}
  if command=='setPlayerCmd:loopmode:4':return 'OK'
  if command.startswith('setPlayerCmd:play:'):
   identifier=self.state['queue'][self.state['index']];path=self.lib.files[identifier];url=command.split('setPlayerCmd:play:',1)[1]
   mime='audio/mp4' if path.suffix.lower()=='.m4b' else mimetypes.guess_type(path.name)[0] or 'audio/mpeg'
   if self.media is None:
    # Retry a failed handshake once, never an ambiguous LOAD (could be playing).
    try:self.connect()
    except Exception as exc:
     if not isinstance(exc,OSError) and type(exc).__name__ not in ('ChromecastConnectionError','NotConnected'):raise
     self.event('connect_retry',error=type(exc).__name__);self.drop_connection();self.connect()
   self.next_probe=time.monotonic()+1
   if self.media is None:raise ValueError('Устройство недоступно')
   self.seek_until=0
   self.status['volume']=self.cast_volume()
   if not getattr(self,'events',None):
    self.events=CastEvents(self)
    self.media.register_status_listener(self.events)
   self.events.finished=None
   previous=self.media.status
   self.previous_url=self.expected
   self.previous_time=getattr(previous,'current_time',None) if self.previous_url else None
   self.previous_length=getattr(previous,'duration',None) if self.previous_url else None
   self.clock_anchor=None
   self.previous_session=previous.media_session_id if self.expected and previous.content_id==self.expected else None
   self.expected=url
   self.transition_until=0;self.last_transition=None
   # The first range request also needs player.lock. Poll passively after LOAD.
   seq=self.seq
   def ack(response):
    kind=response.get('type') if isinstance(response,dict) else None
    if seq==self.seq and self.expected==url:
     self.event('ack',result=kind if kind in ('MEDIA_STATUS','LOAD_FAILED','LOAD_CANCELLED','INVALID_REQUEST') else 'unknown')
   self.video_mode=None;self.video_offset=0
   record=getattr(self,'record',{});mode=record.get('visual')
   if mode and tv.capable(record) and mode in tv.available():
    entry=self.tickets[url.rsplit('?t=',1)[1]]
    self.video_mode=mode;self.video_offset=self.seek_pending
    length=next((float(t['duration']) for t in self.lib.tracks if t['id']==identifier),0)
    if length>self.video_offset:
     entry.update(visual=mode,offset=self.video_offset,duration=length);mime='video/mp4'
    else:self.video_mode=None;self.video_offset=0
   self.media.play_media(url,mime,title=path.stem,current_time=None if self.video_mode else self.seek_pending or None,stream_type='BUFFERED',callback_function=ack)
   self.seek_pending=0
  elif command in ('setPlayerCmd:pause','setPlayerCmd:stop'):
   s=self.media.status
   if s.content_id==self.expected and s.media_session_id is not None:
    if (command.endswith(':pause') and time.monotonic()>=getattr(self,'seek_until',0)
        and not (self.previous_time is not None and getattr(s,'current_time',None)==self.previous_time)):
     self.status['position']=max(0,float(s.adjusted_current_time)+getattr(self,'video_offset',0)) if s.adjusted_current_time is not None else self.status['position']
    # End only this media session. Never launch an app or quit another sender.
    self.media.send_message_nocheck({'type':'STOP','mediaSessionId':s.media_session_id},inc_session_id=True)
  elif command.startswith('setPlayerCmd:vol:'):
   temporary=self.cast is None
   try:
    if temporary:self.connect()
    level=int(command.rsplit(':',1)[1])
    self.cast.set_volume(level/100)
    if level and getattr(self.cast.status,'volume_muted',False) is True:self.cast.set_volume_muted(False)
    self.volume_until=time.monotonic()+1.8
   finally:
    if temporary:self.release()
  else:raise ValueError('Неподдерживаемая команда Cast')
  return 'OK'

class Devices:
 def __init__(self,lib,root,port,legacy=None,interface=None):
  self.interface=interface
  if os.getenv('SONIC_LAN'):
   self.interface=ipaddress.IPv4Interface(os.environ['SONIC_LAN']);port=int(os.environ['SONIC_LAN_PORT'])
  self.lib=lib;self.root=Path(root);self.path=self.root/'devices.json';self.port=port;self.legacy=legacy;self.lock=threading.RLock();self.found={};self.players={};self.scanning=False;self.errors=[]
  self.saved=json.loads(self.path.read_text()) if self.path.exists() else {}
  # Normalize older TV preferences without rewriting the device file at startup.
  for record in self.saved.values():
   record.pop('quality',None)
   if record.get('visual') in ('wave','winter'):record['visual']='off'
  self.providers=[CastProvider(),ArylicProvider(legacy)]
  if os.getenv('SONIC_LAN'):
   import lan_bridge
   from types import SimpleNamespace
   self.providers=[SimpleNamespace(protocol='LAN',discover=lan_bridge.discover)]
 def persist(self):
  from sonic import write_private
  write_private(self.path,self.saved)
 def snapshot(self):
  from local_audio import sinks
  with self.lock:return {'saved':[tv.describe(d) for d in [*self.saved.values(),*sinks().values()]],'found':list(self.found.values()),'scanning':self.scanning,'errors':list(self.errors)}
 def search(self):
  with self.lock:
   if self.scanning:return self.snapshot()
   self.scanning=True;self.errors=[]
  threading.Thread(target=self.scan,daemon=True).start();return self.snapshot()
 def scan(self):
  results={};errors=[]
  for provider in self.providers:
   try:
    for d in provider.discover():
     if self.interface and ipaddress.ip_address(d['host']) not in self.interface.network:continue
     d['available']=reachable(d);results[d['id']]=d
   except Exception as e:errors.append(provider.protocol+': '+type(e).__name__)
  with self.lock:
   self.found=results;self.errors=errors
   for key,d in results.items():
    if key in self.saved:
     self.saved[key].update(d)
     p=self.players.get(key)
     if p and p.host!=d['host']:
      with p.lock:
       p.retired=p.closed=True;p.finish();self.players.pop(key,None)
   self.persist();self.scanning=False
 def action(self,d):
  if d.get('action')=='search':return self.search()
  key=d.get('id')
  with self.lock:
   if d.get('action')=='add':
    if key not in self.found:raise ValueError('Повторите поиск: устройство не найдено')
    self.saved[key]=dict(self.found[key]);self.persist()
   elif d.get('action')=='visual':
    mode=d.get('mode');record=self.saved.get(key)
    if not record or not isinstance(mode,str) or (mode!='off' and (not tv.capable(record) or mode not in tv.available())):raise ValueError('TV')
    self.saved[key]=dict(record,visual=mode)
    try:self.persist()
    except OSError:
     self.saved[key]=record;raise ValueError('TV')
    player=self.players.get(key)
    if player:
     with player.lock:player.record=dict(self.saved[key])
   elif d.get('action')=='remove':
    player=self.players.get(key)
    if player:
     with player.lock:
      if player.state['active']:player.action({'action':'stop'})
      player.retired=player.closed=True;player.release()
      self.players.pop(key,None)
    self.saved.pop(key,None);self.persist()
   else:raise ValueError('Неизвестное действие')
   return self.snapshot()
 def player(self,key):
  with self.lock:
   from local_audio import sinks,LocalPlayer
   if key in sinks():
    if key not in self.players:
     from sonic import write_private
     stem=hashlib.sha256(key.encode()).hexdigest();config=self.root/('device-'+stem+'.json')
     write_private(config,dict(host='127.0.0.1',lan_url='http://127.0.0.1',state=str(self.root/('queue-'+stem+'.json'))))
     self.players[key]=LocalPlayer(self.lib,config,sinks()[key]['sink'])
    return self.players[key]
   if key not in self.saved:raise ValueError('Устройство не добавлено')
   d=dict(self.saved[key])
   if self.legacy and d['protocol']=='arylic' and d['host']==self.legacy.host:return self.legacy
   if key in self.players:return self.players[key]
   if self.interface:local=str(self.interface.ip)
   else:
    # Route lookup only; no datagram is sent.
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
     s.connect((d['host'],d['port']));local=s.getsockname()[0]
   if not lan(local) or (self.interface and (local!=str(self.interface.ip) or ipaddress.ip_address(d['host']) not in self.interface.network)):raise ValueError('Не найден LAN-адрес Ubuntu')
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
