"""Read small, time-aligned analysis windows. No dependency on playback or device control."""
import array, cmath, functools, math, subprocess, sys, threading

FPS, SECONDS, RATE, N = 16, 8, 16000, 256
LIMIT = threading.BoundedSemaphore(2)
STEP = RATE // FPS
WINDOW = [0.5-0.5*math.cos(2*math.pi*i/N) for i in range(N)]
REVERSE = [int(f'{i:08b}'[::-1],2) for i in range(N)]
TWIDDLES = [[cmath.exp(-1j*math.pi*i/w) for i in range(w)] for w in (1,2,4,8,16,32,64,128)]
BINS = [round(128**(i/32)) for i in range(33)]


def rms(samples):
    power=sum(v*v for v in samples)/(len(samples)*32768**2)
    return round(10*math.log10(max(1e-8,power)),1)


def spectrum(samples):
    # Window the strongest channel, so a phase-inverted stereo track doesn't disappear.
    start=(len(samples)-N)//2
    a=[samples[start+i]*WINDOW[i] for i in REVERSE]
    for coeff in TWIDDLES:
        w=len(coeff)
        for k in range(0,N,2*w):
            for i,c in enumerate(coeff):
                j=k+i;u=a[j];v=c*a[j+w]
                a[j],a[j+w]=u+v,u-v
    channels=[]
    for i,lo in enumerate(BINS[:-1]):
        peak=max(map(abs,a[lo:max(lo+1,BINS[i+1])]))/(32768*N/4)
        channels.append(min(255,round(255*max(0,1+math.log10(max(1e-5,peak))/4))))
    return channels


def frames(path,start):
    raw=subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1',
        '-protocol_whitelist','file','-ss',str(start),'-i',str(path),'-map','0:a:0','-vn',
        '-t',str(SECONDS),'-ac','2','-ar',str(RATE),'-f','s16le','pipe:1'],
        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=5,check=True).stdout
    samples=array.array('h',raw)
    if sys.byteorder!='little':samples.byteswap()
    result=[]
    for offset in range(0,len(samples)-2*N+1,2*STEP):
        left=samples[offset:offset+2*STEP:2];right=samples[offset+1:offset+2*STEP:2]
        l,r=rms(left),rms(right)
        result.append([l,r,*spectrum(left if l>=r else right)])
    return result


@functools.lru_cache(maxsize=48)
def cached(path,start,mtime,size):
    return frames(path,start)


def read(lib,query):
    key=query.get('id',[''])[0];sec=query.get('start',[''])[0]
    if not sec.isascii() or not sec.isdecimal() or len(sec)>6 or int(sec)%SECONDS:return 400,{}
    with lib.lock:path=lib.files.get(key)
    if not path or not lib.allowed_audio(path):return 404,{}
    if not LIMIT.acquire(blocking=False):return 503,{}
    try:
        stat=path.stat();start=int(sec)
        return 200,dict(start=start,fps=FPS,frames=cached(path,start,stat.st_mtime_ns,stat.st_size))
    except (OSError,subprocess.SubprocessError):return 503,{}
    finally:LIMIT.release()
