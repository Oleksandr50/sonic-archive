"""Optional Cast TV output. A ticket pins the effect and the audio offset for one LOAD."""
from pathlib import Path
import functools
import math
import selectors
import subprocess
import threading
import time

CLASSIC = {
    'spectrum': (
        'showfreqs=s=96x140:mode=bar:fscale=log:ascale=cbrt:colors=0x1ccb88|0x107564:win_size=2048:overlap=0.5,'
        'fps=20,format=yuv420p,split[upper][lower];[lower]vflip,scale=384:70,gblur=sigma=2,'
        'eq=brightness=-0.08:saturation=0.65,scale={panel}:{reflection}[ref];'
        '[upper]scale={panel}:{bars}:flags=neighbor,drawgrid=width={step}:height={grid}:thickness={line}:color=0x071529@0.8[grid];'
        '[grid][ref]vstack,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x050a18'),
}
SCENES = ('retro','fluid','mandala','analog','galaxy')
ART = Path(__file__).resolve().parent / 'scenes'
MAPS = {'mandala':'circle', 'galaxy':'circle', 'analog':'needles'}
EFFECTS = dict.fromkeys((*CLASSIC,*SCENES))
SLOTS=threading.BoundedSemaphore(2)


def capable(d):
    model=(d.get('type') or '').lower()
    return (d.get('protocol')=='cast' and d.get('cast_type') not in ('audio','group')
            and not any(s in model for s in ('speaker','nest mini','nest audio','google home','chromecast audio','soundbar')))

@functools.lru_cache(maxsize=1)
def available_filters():
    try:
        enc=subprocess.check_output(['ffmpeg','-hide_banner','-encoders'],stderr=subprocess.DEVNULL,timeout=4)
        filters=subprocess.check_output(['ffmpeg','-hide_banner','-filters'],stderr=subprocess.DEVNULL,timeout=4)
        if b' libx264 ' in enc and b' aac ' in enc:
            return set(filters.decode(errors='replace').split())
    except (OSError,subprocess.SubprocessError):
        pass
    return set()


def available():
    filters=available_filters()
    if not {'showwaves','showfreqs','gblur'} <= filters:return ()
    modes=list(CLASSIC)
    if {'overlay','loop'} <= filters:
        for mode in SCENES:
            if not (ART / (mode+'.jpg')).is_file():continue
            if mode in MAPS and ('remap' not in filters or not (ART / (MAPS[mode]+'.png')).is_file()):continue
            if mode=='analog' and not {'showvolume','convolution','alphamerge'} <= filters:continue
            if mode in ('retro','mandala','galaxy') and not {'geq','colorkey'} <= filters:continue
            modes.append(mode)
    return tuple(modes)


def describe(d):
    modes=available() if capable(d) else ()
    return dict(d,available=bool(d.get('available')),video=bool(modes),effects=modes)


def scene(mode, width, height):
    # One decoded still, kept in memory. All moving elements come from [s],
    # the same resampled PCM as the AAC track. No shell or user filter strings.
    inputs = ['-framerate','20','-i',str(ART / (mode+'.jpg'))]
    graph = (f'[1:v]scale={width}:{height},format=yuv420p,loop=loop=-1:size=1:start=0,'
             'setpts=N/(20*TB)')
    graph+='[bg];'
    if mode in MAPS:
        inputs+=['-framerate','20','-i',str(ART / (MAPS[mode]+'.png'))]
        # Single lossless gray16 image with X above Y, reused for every frame.
        graph+=('[2:v]format=gray16le,split[xy1][xy2];[xy1]crop=iw:ih/2:0:0[mx];'
                '[xy2]crop=iw:ih/2:0:ih/2[my];')
    if mode=='analog':
        # The edge of each of the two level bars becomes a rotating needle.
        graph+=('[s]asplit[vu][wave];[vu]showvolume=r=20:w=180:h=4:b=0:f=0:t=0:v=0:m=r:ds=log:c=0xffffffff,'
                'format=gray,convolution=0m=0 0 0 1 0 -1 0 0 0:0rdiv=1[edge];'
                '[edge][mx][my]remap=format=gray,format=gray,split[a][b];'
                '[a]lut=y=0,format=yuv420p[black];[black][b]alphamerge,'
                f'scale={width*5//8}:{height*8//27}[hands];'
                f'[bg][hands]overlay=x={width*3//16}:y={height*23//180}:shortest=1[dial];'
                '[wave]showwaves=s=1200x244:mode=p2p:rate=20:draw=full:scale=sqrt:colors=0x44ff99|0xafffcb,'
                f'fps=20,scale={width*17//24}:{height*7//27},format=yuva420p[line];'
                f'[dial][line]overlay=x=(W-w)/2:y={height*592//1080}:shortest=1')
    elif mode=='fluid':
        graph+=('[s]showwaves=s=1200x300:mode=p2p:rate=20:draw=full:colors=0xffdb9b|0x96fff4:scale=sqrt,'
                f'fps=20,scale={width}:{height//3},format=yuva420p[line];'
                '[bg][line]overlay=x=0:y=(H-h)/2+H*0.055*sin(t):shortest=1')
    else:
        graph+=('[s]showfreqs=s=96x240:mode=bar:fscale=log:ascale=log:minamp=0.000001:colors=white|white:'
                'win_size=2048:overlap=0.5,fps=20,crop=96:192:0:0,scale=96:240:flags=neighbor,format=gbrp,')
        if mode=='retro':
            graph+=("geq=r='r(X,Y)*(1-Y/H*0.8)':g='g(X,Y)*Y/H':b='b(X,Y)',"
                     'scale=384:240:flags=neighbor,format=rgba,drawgrid=w=4:h=0:t=1:c=black,'
                    'colorkey=0x000000:0.03:0.03,format=yuva420p,'
                    f'scale={width}:{height*2//5}:flags=neighbor[bars];'
                    '[bg][bars]overlay=x=0:y=H*0.2:shortest=1')
        else:
            palette=("r='r(X,Y)*(0.26+0.74*X/W)':g='g(X,Y)*(0.95-0.46*X/W)':b='b(X,Y)*(1-0.45*X/W)'"
                     if mode=='mandala' else
                     "r='r(X,Y)*(0.5+0.5*X/W)':g='g(X,Y)*0.88':b='b(X,Y)*(1-0.6*X/W)'")
            size=height*8//9
            graph+=(f'geq={palette},format=rgba,colorkey=0x000000:0.03:0.03[color];'
                    '[color][mx][my]remap=fill=black@0,format=rgba,'
                    f'scale={size}:{size},format=yuva420p[ring];'
                    '[bg][ring]overlay=x=(W-w)/2:y=(H-h)/2:shortest=1')
    return inputs,graph+',setsar=1,format=yuv420p[out]'

def command(path,mode,offset,duration=0,*,audio=True):
    width,height=1280,720
    if not isinstance(mode,str) or mode not in EFFECTS or not math.isfinite(offset) or offset<0:raise ValueError('TV mode or position')
    graph='[0:a:0]aresample=48000,aformat=channel_layouts=stereo,asplit=2[s][audio];'
    inputs=[]
    if mode in CLASSIC:
        unit=height//360
        classic=CLASSIC[mode].format(w=width,h=height,panel=576*unit,bars=176*unit,step=6*unit,
                                     grid=5*unit,line=unit,reflection=70*unit)
        graph+=('[s]'+classic+','
                f'format=yuv420p,scale={width}:{height}:flags=bilinear,setsar=1[out]')
    else:
        inputs,overlay=scene(mode,width,height)
        graph+=overlay
    if not audio:graph+=';[audio]anullsink'
    return ['ffmpeg','-nostdin','-loglevel','error','-threads','1','-filter_complex_threads','2',
            '-protocol_whitelist','file,pipe','-ss',str(offset),'-i',str(path),*inputs,'-filter_complex',graph,
            '-map','[out]',*(['-map','[audio]'] if audio else ['-an']),'-c:v','libx264','-threads:v','2','-preset','ultrafast','-tune','zerolatency',
            '-shortest','-g','20','-b:v','3500k','-maxrate','5M','-bufsize','5M','-c:a','aac','-b:a','160k',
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
        proc=subprocess.Popen(command(path,entry['visual'],entry['offset'],entry['duration'],audio=entry.get('audio',True)),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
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
