"""Interactive setup helpers. No changes without confirmation."""
import ipaddress,socket,subprocess,getpass
from pathlib import Path

def probe_url(host,port):
    return 'http://{}:{}/catalog'.format('127.0.0.1' if host in ('','0.0.0.0') else host,port)

def lan(addresses):
    for subnet in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12'):
        for addr in addresses:
            if ipaddress.ip_address(addr) in ipaddress.ip_network(subnet):return addr

def choose(a):
    lang=input('English / Polski / Українська / Русский [en/pl/uk/ru]: ').strip().lower() or 'en'
    if lang not in ('en','pl','uk','ru'):raise SystemExit('en/pl/uk/ru')
    def ask(labels,default):
        label=labels.split('|')[('en','pl','uk','ru').index(lang)]
        return input(f'{label} [{default}]: ').strip() or default
    a.directory=Path(ask('Install folder|Katalog instalacji|Каталог встановлення|Папка установки',a.directory or Path.home()/'sonic-archive-app'))
    folder=ask('Music folder or - for built-in|Muzyka lub - dla wbudowanej|Папка музики або - для вбудованої|Папка музыки или - для встроенной',a.archive or '-')
    a.archive=None if folder=='-' else Path(folder)
    net=ask('1 Local only, 2 LAN (HTTP, trusted networks only)|1 Lokalnie, 2 LAN (HTTP, zaufana sieć)|1 Локально, 2 LAN (HTTP, довірена мережа)|1 Локально, 2 LAN (HTTP, доверенная сеть)','1')
    if net not in ('1','2'):raise SystemExit('1/2')
    a.host='127.0.0.1'
    if net=='2':
        addresses=subprocess.check_output(['hostname','-I'],text=True).split()
        a.host=ask('Server LAN IPv4|IPv4 serwera|IPv4 сервера|IPv4 сервера',lan(addresses) or '')
        if a.host not in addresses or not lan([a.host]):raise SystemExit('Invalid LAN IP')
    a.url_host=a.host
    a.port=int(ask('Port|Port|Порт|Порт',a.port))
    mode=ask('0 manual, 1 at login, 2 at boot (linger)|0 ręcznie, 1 po zalogowaniu, 2 po starcie (linger)|0 вручну, 1 після входу, 2 під час запуску (linger)|0 вручную, 1 после входа, 2 при загрузке (linger)','1')
    if mode not in ('0','1','2'):raise SystemExit('0/1/2')
    a.manual=mode=='0';a.boot=mode=='2'
    print(a.directory, a.archive or 'music/', f'http://{a.host}:{a.port}/')
    if ask('Install? 1=yes|Instalować? 1=tak|Встановити? 1=так|Установить? 1=да','0')!='1':raise SystemExit('Cancelled')
    return lang

def check_boot():
    user=getpass.getuser()
    def enabled():return subprocess.run(['loginctl','show-user',user,'-p','Linger','--value'],capture_output=True,text=True).stdout.strip()=='yes'
    if not enabled():subprocess.run(['loginctl','enable-linger',user],check=False)
    if not enabled():print('Linger OFF. Run: sudo loginctl enable-linger "$USER"')
    else:print('Linger: yes')
