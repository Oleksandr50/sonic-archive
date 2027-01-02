"""Optional server sink. No shell, no remote URL input or user-defined FFmpeg options."""
import os,re,signal,subprocess,time
from pathlib import Path
from arylic import Arylic

def sinks():
    if os.getenv('SONIC_ALSA')!='1':return {}
    result={}
    for node in Path('/dev/snd').glob('pcmC*D*p'):
        m=re.fullmatch(r'pcmC([0-9]+)D([0-9]+)p',node.name)
        if m and os.access(node,os.R_OK|os.W_OK):
            target='plughw:'+','.join(m.groups());key='alsa:'+node.name
            result[key]=dict(id=key,protocol='alsa',name='Server · '+target,type='ALSA',available=True,host='localhost',sink=target)
    return result

class LocalPlayer(Arylic):
    def __init__(self,lib,config,sink):
        if not re.fullmatch(r'plughw:[0-9]+,[0-9]+|null',sink):raise ValueError()
        self.sink=sink;self.proc=None;self.offset=0
        super().__init__(lib,config);self.status['volume']=30
    def audio(self,*args):return None
    def release(self):
        if self.proc:
            self.proc.terminate()
            try:self.proc.wait(timeout=1)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
            self.proc=None
        self.current_ticket=None
    def start(self,offset=0):
        key=self.state['queue'][self.state['index']]
        with self.lib.lock:
            path=self.lib.files.get(key);track=next((x for x in self.lib.tracks if x['id']==key),None)
        if not path or not track or not self.lib.allowed_audio(path):raise ValueError('Track unavailable')
        self.release();self.offset=offset;self.started=time.monotonic()
        self.proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-re','-ss',str(offset),'-protocol_whitelist','file,pipe','-i',str(path),'-vn','-af','volume='+str(self.status['volume']/100),'-ac','2','-ar','48000','-f','alsa',self.sink],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.current_ticket='local';self.state['active']=True
        self.status.update(status='play',position=offset,duration=float(track['duration']),error=None);self.save()
    def command(self,c):
        if c.startswith('setPlayerCmd:vol:'):
            self.status['volume']=int(c.split(':')[-1]);paused=self.status['status']=='pause'
            if self.state['active']:
                self.start(self.status['position'])
                if paused:self.command('setPlayerCmd:pause');self.suspend()
        elif c=='setPlayerCmd:pause':
            self.offset+=time.monotonic()-self.started;self.status['position']=self.offset;self.release();self.current_ticket='paused'
        elif c=='setPlayerCmd:stop':self.release()
        else:raise ValueError()
    def poll(self):
        if not self.proc:return
        code=self.proc.poll()
        if code is None:self.status['position']=self.offset+time.monotonic()-self.started
        elif code==0:self.advance(1,automatic=True)
        else:self.finish();self.status['error']='ALSA output unavailable'
