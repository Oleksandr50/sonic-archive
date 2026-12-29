# Configuration and maintenance · Sonic Archive 0.2.3

## 1. Check the service

These commands assume the standard user installation. Substitute the actual unit, path, host and port throughout. Run as the installer account. Expect active, then HTTP 200 and 401 without cookies. For a custom system service omit --user and consult the operator before any changes.

```sh
cd "$HOME/sonic-archive-app"
systemctl --user is-active sonic-archive.service
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8787/
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8787/catalog
```

No curl? Install `curl` with apt. For a loopback server run the following on the client with your real login and hostname; leave the tunnel open and visit `http://127.0.0.1:18787/` on that client. This does not connect a TV.

```sh
ssh -N -L 127.0.0.1:18787:127.0.0.1:8787 user@server.example
```

## 2. Choose one library

No NAS needed. Use `music/` under the installation or add `--archive "$HOME/Music"` to the initial install command for an existing external folder. Reserve `Audiobooks/` inside it for books. For USB, mount on the server first, check the volume label and use a stable path. Run checks as the service user, not root.

```sh
lsblk -f
LIB=/mnt/sonic-music
findmnt -T "$LIB" -o TARGET,SOURCE,FSTYPE
test -r "$LIB" && test -x "$LIB" && echo OK
```

As administrator open Music sources → archive. Choose a local folder, USB drive or mounted SMB/NFS share. Use Read only for playback, Read and write for imports, or Advanced to choose operations separately. Check, save and restart the service. Switching roots does not move files. The Home Assistant API remains read-only.

```sh
systemctl --user restart sonic-archive.service
```

Allowed parents: original library, `~/Music`, `/mnt`, `/media`, `/run/media`, `/srv/music`. To extend, back up and edit `data/archive-roots.json` as a private array of absolute paths, e.g. `["/srv/audio"]`. Restart. Do not allow a whole home, system folders, symlinks, hidden paths or application data.

## 3. NAS: SMB / NFS

The commands below use `ro` for listening. For imports change `ro` to `rw` before mounting. Give a dedicated NAS account write access only to the library. Match NFS export permissions and UID/GID. Run `findmnt -T /mnt/sonic-music` and `test -w /mnt/sonic-music` as the service user. Avoid chmod 777. Linux mounts the share, not the browser.

Choose **one** example. Use a new empty mount point. Replace nas.example and the share/export. The web form prepares a command; it never mounts anything. For SMB create the file only if absent, then enter two lines in the editor: `username=…` and `password=…`.  Never place secrets in a URL or command.

### SMB

```sh
sudo apt install cifs-utils
sudo test ! -e /etc/sonic-archive.smb && sudo install -m 600 -o root -g root /dev/null /etc/sonic-archive.smb && sudoedit /etc/sonic-archive.smb
sudo mkdir /mnt/sonic-music && sudo mount -t cifs //nas.example/Music /mnt/sonic-music -o ro,nosuid,nodev,noexec,credentials=/etc/sonic-archive.smb,uid="$(id -u)",gid="$(id -g)"
```

### NFS

```sh
sudo apt install nfs-common
sudo mkdir /mnt/sonic-music && sudo mount -t nfs nas.example:/exports/Music /mnt/sonic-music -o ro,nosuid,nodev,noexec
```

Stop on errors. Repeat the checks in §2. For NFS check export access and UID/GID on the NAS. In the form use the exact source shown by findmnt. These mounts last until reboot. For permanent use arrange mounting at boot before the service starts. If the share disappears, restore it before scanning.

## 4. Google Cast · TV · Arylic

For Cast, from the extracted package directory create a virtual environment **before** installation. Use its Python instead of python3 for install.py; set both host options to a private LAN address reachable by the receiver. On an existing standard installation use the service override below instead of reinstalling.

```sh
sudo apt install python3-venv
python3 -m venv "$HOME/sonic-venv"
"$HOME/sonic-venv/bin/python" -m pip install -r requirements-cast.txt
"$HOME/sonic-venv/bin/python" -c 'import pychromecast, zeroconf'
```

`systemctl --user edit sonic-archive.service` →

```ini
[Service]
ExecStart=
ExecStart=%h/sonic-venv/bin/python %h/sonic-archive-app/run.py
```

```sh
systemctl --user daemon-reload
systemctl --user restart sonic-archive.service
```

Search manually as admin, save the receiver, select it and press Play. If missing, check multicast discovery and client isolation. If silent, check the return route to the HTTP port. Try audio first. For a Cast display enable one effect and start another track. FFmpeg needs libx264, AAC, showfreqs, showwaves and gblur. Additional effects use overlay, loop, geq, colorkey, remap, showvolume, convolution, alphamerge. Video: HD 1280×720, 20 fps, up to two simultaneous streams; fragmented MP4, no byte seeking. If a Pi overheats or playback stutters, turn effects off. Not for DLNA-only devices or speakers.

For one Arylic audio player, add `arylic_config` to instance.json with the absolute path of a private JSON file like this. Replace player IP, server URL and queue path. Each installation needs a separate writable state path.

```json
{"host":"192.168.50.20","lan_url":"http://192.168.50.10:8787","state":"/home/music/sonic-archive-app/data/arylic.json"}
```

## 5. Transmission · NAS

Manual uploads need no Transmission. In Downloads choose music or books, files or folder, then copy. Browser indexing is temporary. Maximum 4 GiB per file plus 2 GiB free staging space. Set separate `Uploads` and `Torrents` subfolder names, not absolute paths. Books use `Audiobooks` under the root. Trash lives outside the library in `data/trash`. Existing `managed_nas` installations need backup and separate migration before switching.

![Storage](screenshots/storage.png)

In Profiles expand Permissions. Grant upload, add torrent, manage own jobs, trash, restore and permanent deletion separately. Users must sign in again after saving. Only operations also enabled for storage are available. Purge is irreversible and applies to the shared trash. Grant it only to trusted people. Test on a copy: Folders → Edit → Delete → Trash → Restore. Never test on originals.

### 5.1. Ubuntu / Debian · systemd

New Ubuntu/Debian instance. Check the version and ports. Skip apt if installed. The package may automatically start a system daemon; review it before proceeding, never disable an existing service in use. The helper creates a separate password-protected profile without replacing existing queues. Run as the Sonic user, not root. Adjust the installation path and use a free port, here 19091.

```sh
command -v transmission-daemon
ss -ltn | grep -E ':(9091|19091|19092) '
sudo apt update
sudo apt install transmission-daemon
systemctl is-active transmission-daemon.service
transmission-daemon --version
cd "$HOME/sonic-archive-app"
python3 scripts/setup_transmission.py "$PWD" 19091
systemctl --user daemon-reload
systemctl --user enable --now sonic-transmission-user.service
systemctl --user status sonic-transmission-user.service
ss -ltn 'sport = :19091'
```

### 5.2. Transmission · 127.0.0.1:9091

Existing Transmission: skip profile creation. Use a trusted dedicated daemon on loopback with `/transmission/rpc` and the same user accessing `data/incomplete`. Stop only your daemon before editing settings.json. Set `rpc-enabled=true`, `rpc-bind-address=127.0.0.1`, `rpc-authentication-required=true`, username, password and port. Restart it. Save one `username:password` line in the private file below. Its number is the local RPC port. Do not put credentials on the command line.

```sh
cd "$HOME/sonic-archive-app"
umask 077
touch data/transmission-9091.auth
chmod 600 data/transmission-9091.auth
nano data/transmission-9091.auth
```

### 5.3. NAS / SSH

Remote server or NAS: use an SSH tunnel and a shared private `data/incomplete` directory at the identical absolute path with access on both hosts. Otherwise RPC may work but imports cannot. Never expose RPC publicly. Keep the tunnel open and use local port 19092 with `transmission-19092.auth`. Do not share the entire data directory.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:19092:127.0.0.1:9091 user@nas.example
```

### 5.4. Sonic Archive

Enable Transmission in the web form, enter the local port and check. In Advanced enable add and manage. Save and restart Sonic. In Downloads select a destination and add a permitted audio .torrent. No magnet links. Check the indexed track. The original stays in `data/incomplete`; budget for two copies. Removing a job leaves files intact. Set speed limits in Transmission.

```sh
systemctl --user restart sonic-archive.service
systemctl --user is-active sonic-archive.service
df -h "$HOME/sonic-archive-app/data"
```

On failure check service, port, auth filename, disk space and mount. Revalidate and save after changing disks. To disable, uncheck Transmission, save and restart Sonic; running daemon jobs continue. Use the last command only for the separate service created here. Tested locally with Transmission 3.00. Other versions, remote daemon and real NAS require local verification.

```sh
systemctl --user disable --now sonic-transmission-user.service
```

## 6. Backup, upgrade and rollback

Finish imports, check shared tasks and old trash, stop playback, record song counts and save playlists. Back up media and external configuration separately. This example saves standard application state and code, **not music**, to a new private directory. Check available space first and stop if any command fails. Keep an encrypted copy off the server.

```sh
(
set -eu
umask 077
cd "$HOME/sonic-archive-app"
b=$(mktemp -d "$HOME/sonic-backup.XXXXXXXX")
printf '%s\n' "$b"
systemctl --user cat sonic-archive.service > "$b/unit.txt"
systemctl --user stop sonic-archive.service
tar --exclude=./music -czf "$b/app.tar.gz" .
tar -tzf "$b/app.tar.gz" >/dev/null
)
```

From 0.1.x or 0.2.0–0.2.2 verify the new package in a clean folder. Do not run install.py over the old one. Compare local changes. Preserve `music/`, `data/` including users, sources, artwork and preferences, and `instance.json`. Replace complete packaged `server/`, `dist/`, launch scripts, version, requirements and documentation as a set; keep the old set apart. Do not mix test and live data. Recheck optional dependencies in the service interpreter. For a backup-only run skip replacement.

```sh
cd "$HOME/sonic-archive-app"
python3 -m json.tool instance.json >/dev/null && systemctl --user start sonic-archive.service
journalctl --user -u sonic-archive.service -n 40 --no-pager
```

Repeat §1. Sign in again, refresh Help, compare counts, playlists, artwork and history, seek in a track. On failure stop the service, preserve the new state separately, extract the backup to an empty folder and restore matching code, data, unit and overrides at the original paths. Review file moves separately. Never extract over live data. After unit changes run daemon-reload before starting.

## 7. Troubleshooting

No user bus: log in directly via SSH as the installer. Site unavailable: check the service and port locally before investigating the LAN. Login rejected: check the address and profile, then follow password recovery in the installation chapter. Empty archive: verify the mount, allowlist and folder permissions before indexing. No sound: test a local MP3 first. For startup failures review the journal locally; never share raw logs, signed URLs or configuration.

## 8. Local artwork and optional online search

Local discovery requires read access to the archive and both `ffmpeg` and `ffprobe`. It does not need internet access. Files such as `cover.jpg` take priority over embedded images. Hidden files, rear covers and unrelated photos are skipped. Keep `data/artwork/` in backups, especially `choices.json` and the saved images. Do not copy this folder from a test installation.

Internet search is started by an administrator. The selected provider receives the release identifier or album title and artist, not your audio. To disable online matching, set `enabled` to `false` in `data/online-services.json` while preserving other keys. Without this file, lookup is available on request. No results? Check the tags and service availability; preview each edition. Saving a cover changes the shared catalog, not the audio tags.

## 9. Browser trust

The checkbox is off by default. Use HTTPS, localhost or a direct Tailscale IPv4 address. It is hidden on ordinary LAN HTTP. Do not use a private tab. Install `tzdata` on the server. An HTTPS proxy must preserve the original Host and Origin. Each login uses the browser time zone. Restarting the service ends trust.
