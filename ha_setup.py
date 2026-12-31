"""Local-only linking. Never paste the API credential into chat or YAML."""
import argparse,sys,json,os,socket,ipaddress,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'server'))
import api_v1 as api

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--login',default='HomeAssistant');p.add_argument('--days',type=int,default=90)
    p.add_argument('--personal',action='store_true',help='Include private favorites and history')
    p.add_argument('--restart',action='store_true',help='Restart this installation if enabling the API')
    a=p.parse_args();os.umask(0o077)
    config=root/'instance.json';data=root/'data'
    row=json.loads((data/'users.json').read_text()).get(a.login,{})
    if row.get('role')!='user' or not api.active(row):p.error('Create an active non-admin account in Profiles and finish password change first.')
    if not (0<=a.days<=90 or a.days==365):p.error('1–90, 365 or 0 (no expiry)')
    if row.get('network',True) is not True:p.error('Enable network playback in Profiles first.')
    c=json.loads(config.read_text());host=c['host']
    if c.get('installer')!='sonic-archive-1':p.error('Invalid installation')
    if host in ('0.0.0.0','localhost'):host='127.0.0.1'
    elif ipaddress.ip_address(host).is_loopback:pass
    elif ipaddress.ip_address(host) not in ipaddress.ip_network('100.64.0.0/10'):
        print('HTTP sends the token in cleartext. Only allow private LAN addresses on a trusted network.')
    if not c.get('api_v1'):
        from sonic import write_private
        backup=config.with_suffix('.before-ha.json')
        if backup.exists():p.error('Backup exists; inspect instance.before-ha.json')
        write_private(backup,c);c['api_v1']=True;write_private(config,c)
        if a.restart:subprocess.run(['systemctl','--user','restart',c['service']+'.service'],check=True)
        else:print('Restart: systemctl --user restart '+c['service']+'.service')
    if host:print('HA URL: http://'+host+':'+str(c['port']))
    scopes=['library','stream','covers','playlists','audiobooks','visualize']
    if a.personal:scopes+=['favorites','history']
    token=api.issue(data,row,scopes,a.days)
    print('ID:',api.digest(token)[:16]);print('Bearer (shown once):',token)
if __name__=='__main__':main()
