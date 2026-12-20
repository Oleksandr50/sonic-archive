"""Optional Cast TV output. A ticket pins the effect and the audio offset for one LOAD."""
import functools
import math
import selectors
import subprocess
import threading
import time

EFFECTS = {
    'spectrum': (
        'showfreqs=s=96x140:mode=bar:fscale=log:ascale=cbrt:colors=0x1ccb88|0x107564:win_size=2048:overlap=0.5,'
        'fps=20,scale=576:176:flags=neighbor,format=rgb24,drawgrid=width=6:height=5:thickness=1:color=0x071529@0.8,'
        'split[upper][lower];[lower]vflip,scale=576:70,gblur=sigma=2,lutrgb=r=val*0.35:g=val*0.35:b=val*0.5[ref];'
        '[upper][ref]vstack,pad=640:360:32:58'),
    'wave': (
        'showwaves=s=600x280:mode=cline:rate=20:draw=full:colors=0xff4b91|0x48deff:scale=sqrt,'
        'fps=20,format=gbrp,gblur=sigma=0.65,pad=640:360:20:40'),
    'winter': (
        'showfreqs=s=96x136:mode=bar:fscale=log:ascale=log:colors=0x0fa969|0x29389f:win_size=2048:overlap=0.5,'
        'fps=20,scale=320:160,gblur=sigma=2:steps=2,split[sky][ice];[ice]vflip,scale=320:60[reflection];'
        '[sky][reflection]vstack,scale=640:360,hue=h=52*sin(t/3),format=rgb24,'
        + ','.join('drawbox=x=%d:y=%d:w=2:h=2:color=white@0.65:t=fill' % ((i*131)%640,(i*i*31+17)%132) for i in range(28)))
}
SLOTS=threading.BoundedSemaphore(2)

def capable(d):
    model=(d.get('type') or '').lower()
    return (d.get('protocol')=='cast' and d.get('cast_type') not in ('audio','group')
            and not any(s in model for s in ('speaker','nest mini','nest audio','google home','chromecast audio','soundbar')))

@functools.lru_cache(maxsize=1)
def supported():
    try:
        enc=subprocess.check_output(['ffmpeg','-hide_banner','-encoders'],stderr=subprocess.DEVNULL,timeout=4)
        filters=subprocess.check_output(['ffmpeg','-hide_banner','-filters'],stderr=subprocess.DEVNULL,timeout=4)
        return b' libx264 ' in enc and b' aac ' in enc and all(x in filters for x in (b' showwaves ',b' showfreqs ',b' gblur '))
    except (OSError,subprocess.SubprocessError):return False

def command(path,mode,offset,duration=0):
    if mode not in EFFECTS or not math.isfinite(offset) or offset<0:raise ValueError('TV mode or position')
    graph=('[0:a:0]aresample=48000,aformat=channel_layouts=stereo,asplit=2[s][audio];[s]'+EFFECTS[mode]
           +',format=rgb24,lutrgb=r=val+5:g=val+10:b=val+24,format=yuv420p[out]')
    return ['ffmpeg','-nostdin','-loglevel','error','-threads','1','-filter_complex_threads','1',
            '-protocol_whitelist','file,pipe','-ss',str(offset),'-i',str(path),'-filter_complex',graph,
            '-map','[out]','-map','[audio]','-c:v','libx264','-threads:v','2','-preset','ultrafast','-tune','zerolatency',
            '-shortest','-g','20','-b:v','1000k','-maxrate','1500k','-bufsize','2M','-c:a','aac','-b:a','160k',
            *(['-t',str(duration-offset)] if duration>offset else []),
            '-movflags','+empty_moov+frag_keyframe+default_base_moof','-f','mp4','pipe:1']

def serve(handler,path,player,ticket,entry):
    def headers():
        handler.send_response(200)
        for k,v in [('Content-Type','video/mp4'),('Accept-Ranges','none'),('Cache-Control','no-store'),
                    ('Connection','close'),('Access-Control-Allow-Origin','*')]:handler.send_header(k,v)
        handler.end_headers();handler.close_connection=True
    if handler.command=='HEAD':return headers()
    if not SLOTS.acquire(False):return handler.send_error(503)
    proc=None
    try:
        proc=subprocess.Popen(command(path,entry['visual'],entry['offset'],entry['duration']),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
        handler.connection.settimeout(12)
        started=False;last=time.monotonic()
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout,selectors.EVENT_READ)
            while player.tickets.get(ticket) is entry and time.monotonic()<entry['expires']:
                if not selector.select(1):
                    if time.monotonic()-last>15:break
                    continue
                block=proc.stdout.read(65536)
                if not block:break
                last=time.monotonic()
                if not started:headers();started=True
                handler.wfile.write(block)
        if not started:handler.send_error(503)
    except OSError:
        if proc is None:handler.send_error(503)
    finally:
        try:
            if proc is not None:
                proc.stdout.close()
                if proc.poll() is None:proc.terminate()
                try:proc.wait(timeout=2)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
        finally:SLOTS.release()
