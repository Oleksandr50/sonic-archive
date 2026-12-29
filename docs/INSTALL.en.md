# Linux · Raspberry Pi installation — Sonic Archive v0.2.2

[⚙ Configuration](CONFIGURATION.en.md) · [User guide · playback, imports and profiles](GUIDE.en.md)

ARM64 hardware checks from earlier versions do not cover this build.

## Before installing: Linux and Raspberry Pi

Use a normal login on the server, not a root shell or a container without user systemd. On a Pi use a 64-bit OS with Python 3.10+ and FFmpeg. Commands below target Ubuntu or Debian with apt. Check free space for data, artwork and optional downloads. The last command should return no listener. If it does, choose another port; never stop an unknown service.

```sh
uname -m
df -h "$HOME"
systemctl --user list-units --type=service --no-pager
ss -H -ltn 'sport = :8787'
```

The example binds to IPv4 loopback. On another computer use SSH forwarding or replace BOTH occurrences of 127.0.0.1 with the server’s private IPv4 address before installation. `--host` controls binding (default 0.0.0.0); `--url-host` only controls the printed link. HTTP is not encrypted. For Cast read the configuration chapter before installation.


## Requirements and download
Tested: Ubuntu 22.04, Python 3.10, FFmpeg and an ordinary user with a user systemd session (for example an SSH login). Download **both** `sonic-archive-0.2.2.tar.gz` and `sonic-archive-0.2.2.tar.gz.sha256` from this repository's v0.2.2 release assets into the same empty download folder. These assets become available when the maintainer publishes the release; no repository address is assumed here. The following commands run from that folder. SHA-256 must report OK before extraction; otherwise stop. A checksum detects corruption, not an untrusted source.

## Verify and install
```sh
sudo apt update
sudo apt install python3 ffmpeg curl tzdata
python3 --version
ffmpeg -version
ffprobe -version
```

```sh
sha256sum -c sonic-archive-0.2.2.tar.gz.sha256 &&
tar -xzf sonic-archive-0.2.2.tar.gz &&
python3 sonic-archive-0.2.2/install.py --directory "$HOME/sonic-archive-app" --port 8787 --host 127.0.0.1 --url-host 127.0.0.1
```

Run Python **without sudo**. Choose a free port; for another instance also set a unique `--service-name sonic-archive-test` and installation directory. The installer refuses occupied ports and unrelated directories. An identical rerun preserves credentials, settings and data; it does not upgrade the application.

## First login and music
The installer prints the URL, login `admin` and a 48-character random temporary password **once in its terminal**. Keep it private. Open the local URL on the server or follow Configuration §1 for remote access. Select a language and sign in. Set a different password (12–256 characters) immediately. Other API operations are blocked until then. The old password and temporary session are invalidated; sign in again with the new password.

The library starts empty. Place audio in `$HOME/sonic-archive-app/music` and books in `music/Audiobooks`. Start indexing, type its title in the search field and play it with “This phone”. In Profiles/Users the administrator can create a regular user and then assign the administrator role; it can also reset passwords and disable accounts. The last active administrator is protected. Personal playlists, favorites and history are separate per account.

## Status and recovery
```sh
systemctl --user status sonic-archive.service
journalctl --user -u sonic-archive.service -n 100 --no-pager
```

If the first password is lost, issue a new temporary password locally after stopping **this instance**:

```sh
systemctl --user stop sonic-archive.service
python3 "$HOME/sonic-archive-app/recover-admin.py" admin
systemctl --user start sonic-archive.service
```

Change it at next login. For a custom service name, substitute it in all service commands. For startup without a logged-in user an administrator can enable linger with `sudo loginctl enable-linger "$USER"`. The installer does not open internet ports; use a trusted LAN, VPN or configured HTTPS. Inspect the journal above for launch failures.

## Optional features and costs
The basic server uses no paid API. Allow for storage, network traffic and CPU for video. No subscriptions are set up by the installer. Review existing sources, pending downloads and old trash before updating. See [configuration](CONFIGURATION.en.md).

## Update and rollback
Stop this instance and privately back up the entire installation and its user unit before updating. Keep `data/`, `instance.json` and `music/`; replace code only after checking migration notes. The installer is not an updater. Restart and check the journal. Roll back by stopping the service and restoring the complete matching backup. Do not publish private backups.

## Archive location

Administrators: Music sources → archive. Choose a readable local or USB folder, or mount SMB/NFS on Linux first. Verify the folder, save and restart the service. Music is indexed in place, not moved. On a replacement root, Audiobooks goes under that folder and managed NAS writes are disabled. Reset and restart to restore the previous source configuration.

`install.py … --archive "$HOME/Music"` · [Linux / Raspberry Pi OS · SMB / NFS](CONFIGURATION.en.md)
