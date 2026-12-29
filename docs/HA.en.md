# Sonic Archive – HA 0.2.3 · Installation

[Linux / Raspberry Pi](INSTALL.en.md) · [SMB / NFS](CONFIGURATION.en.md) · [Sonic Archive](GUIDE.en.md)

## 1. Storage

As administrator open Music sources → archive. Choose a local folder, USB drive or mounted SMB/NFS share. Use Read only for playback, Read and write for imports, or Advanced to choose operations separately. Check, save and restart the service. Switching roots does not move files. The Home Assistant API remains read-only.

The commands below use `ro` for listening. For imports change `ro` to `rw` before mounting. Give a dedicated NAS account write access only to the library. Match NFS export permissions and UID/GID. Run `findmnt -T /mnt/sonic-music` and `test -w /mnt/sonic-music` as the service user. Avoid chmod 777. Linux mounts the share, not the browser.

[Transmission · NAS · §5](CONFIGURATION.en.md)

```sh
findmnt -T /mnt/sonic-music
ls -ld /mnt/sonic-music
# install.py … --archive /mnt/sonic-music
```

## 2. Tailscale · Optional VPN

On Linux download and inspect the official installer, then run it. Follow the sign-in link. Join the HA host and phone to the same tailnet. Limit access to authorized clients and TCP 8787. Use the server IPv4 reported below for both --host and --url-host during installation. Test from the HA host. No public forwarding.

```sh
curl -fsSLo tailscale-install.sh https://tailscale.com/install.sh
less tailscale-install.sh
sudo sh tailscale-install.sh
sudo tailscale up
tailscale ip -4
tailscale status
```

[Tailscale Linux](https://tailscale.com/kb/1031/install-linux) · [Access](https://tailscale.com/kb/1018/acls)

## Home Assistant · 90

Shortcut instead of manual setup below. Create a regular HomeAssistant user and finish password change. This enables API, restarts the service if necessary and shows the token once. Add --personal only for private history and favorites. Never post tokens. Plain LAN HTTP needs an HTTPS proxy or Tailscale.

```sh
cd "$HOME/sonic-archive-app"
python3 ha_setup.py --restart
```

## 3. API v1

Create a regular HomeAssistant user in Profiles. Back up instance.json, set api_v1 to true at the top level, preserving all other fields. Restart the user service. Issue a private token in a trusted terminal; remove unneeded scopes.

```sh
cd "$HOME/sonic-archive-app"
cp -n instance.json instance.json.pre-ha
nano instance.json  # "api_v1": true
python3 -m json.tool instance.json >/dev/null && systemctl --user restart sonic-archive.service
python3 server/api_v1.py data issue HomeAssistant 90 library stream covers playlists audiobooks favorites history
```

## 4. Home Assistant Container

Extract the ZIP into the HA configuration directory. Restart HA. Under Settings → Devices & services → Add integration choose Sonic Archive. Enter name, base URL and token. HTTP only on loopback or a Tailscale IPv4; otherwise use trusted HTTPS. With host networking on the same host use loopback if Sonic listens there.

```sh
# /config → custom_components/sonic_archive/manifest.json
unzip sonic-archive-ha-0.2.3.zip -d /path/to/ha-config
docker restart homeassistant
```

`http://127.0.0.1:8787` · `http://100.x.y.z:8787` · `https://music.example.org`

Configure allowed players and select the default. Make sure the speaker can reach the HA internal URL. Choose Full, Simple or Custom and select sections. Auto follows HA, otherwise select EN/PL/UK/RU. Unsupported languages fall back to English. Use + and ♥ for personal HA lists. Sonic lists are read-only; a new account starts empty. Shared access may expose playlists; keep it off for private accounts.

![Sonic Archive](screenshots/menu.png)

![Home Assistant](screenshots/ha.png)

## 5. HTTP 401 / 403

A 401 means renew the token and reauthenticate; 403 means check scopes. Tokens last 1–90 days. Revoke the old ID after testing. For upgrades back up /config and replace the component directory, not the entire configuration. To undo, restore the previous component, restart, and revoke unused tokens.

```sh
python3 server/api_v1.py data list
# python3 server/api_v1.py data revoke TOKEN_ID
```
