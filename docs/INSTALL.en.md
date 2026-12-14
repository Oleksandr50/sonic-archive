# Ubuntu installation — Sonic Archive v0.1.1

Raspberry Pi 5 was tested with Ubuntu 24.04 ARM64, Python 3.12.3, FFmpeg 6.1.1 and user systemd. The Linux installer is shared across x86-64 and ARM64. The Pi checks covered installation, first-login password change, permissions, WAV indexing and HTTP 206 streaming. Raspberry Pi OS, NAS, USB, Transmission and audio output devices were outside the hardware test.

## Requirements and download
Tested: Ubuntu 22.04, Python 3.10, FFmpeg and an ordinary user with a user systemd session (for example an SSH login). Download **both** `sonic-archive-0.1.1.tar.gz` and `sonic-archive-0.1.1.tar.gz.sha256` from this repository's v0.1.1 release assets into the same empty download folder. These assets become available when the maintainer publishes the release; no repository address is assumed here. The following commands run from that folder. SHA-256 must report OK before extraction; otherwise stop. A checksum detects corruption, not an untrusted source.

## Verify and install
```sh
sudo apt update
sudo apt install python3 ffmpeg
sha256sum -c sonic-archive-0.1.1.tar.gz.sha256
tar -xzf sonic-archive-0.1.1.tar.gz
python3 sonic-archive-0.1.1/install.py --directory "$HOME/sonic-archive-app" --port 8787 --url-host YOUR_SERVER_ADDRESS
```

Replace YOUR_SERVER_ADDRESS with the actual LAN address or resolvable hostname of your Ubuntu machine. Run Python **without sudo**. Choose a free port; for another instance also set a unique `--service-name sonic-archive-test` and installation directory. The installer refuses occupied ports and unrelated directories. An identical rerun preserves credentials, settings and data; it does not upgrade the application.

## First login and music
The installer prints the URL, login `admin` and a 48-character random temporary password **once in its terminal**. Keep it private. Open the URL on your LAN computer or phone, select a language and sign in. Set a different password (12–256 characters) immediately. Other API operations are blocked until then. The old password and temporary session are invalidated; sign in again with the new password.

The library starts empty. Place your own audio in `$HOME/sonic-archive-app/music`, or use Music sources to add an existing server-readable folder. Start indexing, type its title in the search field and play it with “This phone”. In Profiles/Users the administrator can create a regular user and then assign the administrator role; it can also reset passwords and disable accounts. The last active administrator is protected. Personal playlists, favorites and history are separate per account.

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
Local listening, indexing and search need no keys, accounts with outside providers or paid service. Online enrichment is **off by default**; MusicBrainz/cover lookup needs explicit opt-in and a real maintainer contact. Non-commercial MusicBrainz access needs no key; commercial use requires checking its terms. Cover images have separate rights. LiteLLM is independently off by default; enabling a provider model and authorizing requests may incur charges. Cast needs optional pip dependencies, Transmission a separate local daemon, and Arylic a compatible device. USB/NAS and safe file management require explicit host setup. See [configuration](CONFIGURATION.md) and [external dependencies](../THIRD_PARTY_NOTICES.md).

## Update and rollback
Stop this instance and privately back up the entire installation and its user unit before updating. Keep `data/`, `instance.json` and `music/`; replace code only after checking migration notes. The installer is not an updater. Restart and check the journal. Roll back by stopping the service and restoring the complete matching backup. Do not publish private backups.
