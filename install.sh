#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
if [ ! -e .env ]; then
 python3 - <<'PY'
import ipaddress,os,subprocess,json
addresses=[r['local'] for n in json.loads(subprocess.check_output(['ip','-j','-4','addr','show','up'])) if not n['ifname'].startswith(('docker','br-','veth','tailscale','tun','wg')) for r in n['addr_info'] if r['scope']=='global' and any(ipaddress.ip_address(r['local']) in ipaddress.ip_network(net) for net in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'])]
host=os.getenv('BIND_IP') or (addresses[0] if len(addresses)==1 else '')
if host not in addresses+['127.0.0.1']:raise SystemExit('Specify BIND_IP=<LAN IPv4> sh install.sh')
port=int(os.getenv('WEB_PORT','19003'));assert 1<=port<=65535
with open('.env','x') as f:print(f'BIND_IP={host}\nWEB_PORT={port}',file=f)
PY
fi
docker compose up -d --build --wait
echo 'Sonic Archive: http://'"$(docker compose port web 8787)"'  ·  admin'
if docker compose exec -T web test -s /state/initial-password; then
 if [ -t 1 ] && [ -t 0 ]; then
  printf 'Show one-time password on this private terminal? [y/N] ';read -r answer
  if [ "$answer" = y ]; then docker compose exec -T web cat /state/initial-password;fi
 else echo 'Private terminal: docker compose exec -T web cat /state/initial-password';fi
fi
