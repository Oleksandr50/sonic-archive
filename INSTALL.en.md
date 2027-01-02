[English](INSTALL.en.md) · [Polski](INSTALL.pl.md) · [Українська](INSTALL.uk.md) · [Русский](INSTALL.ru.md)

# Sonic Archive Docker 0.2.7 — play your first song

## 1. Check the server
Use 64-bit Linux (x86-64 or ARM64, including Raspberry Pi 5), internet access for the build and [Docker Engine with Compose](https://docs.docker.com/engine/install/). Open a terminal on the server. From Windows, open PowerShell and enter `ssh alex@192.168.1.20`. Replace alex and the IP with your Linux user and server address, not your phone’s. The password stays invisible as you type. Run each block on the server as that user, without sudo. `$HOME` is your home folder.

```sh
docker info --format '{{.ServerVersion}}'
docker compose version
python3 --version
command -v curl tar sha256sum ip ss
ip -br -4 addr
ss -H -ltn 'sport = :19003'
docker compose ls -a
```

Look for Docker, Compose and Python versions (Python 3.10+), five command paths and your home network address. Omit the `/24` suffix. If a tool is missing or Docker says Permission denied, finish Docker setup first. No output from `ss` means the port is free. Stop if `sonic-archive-docker` already exists: this guide is for a new installation.

## 2. Download and verify
```sh
cd "$HOME" && mkdir sonic-docker && cd sonic-docker &&
base=https://github.com/Oleksandr50/sonic-archive/releases/download/docker-v0.2.7 &&
f=sonic-archive-docker-0.2.7.tar.gz &&
curl -fLO "$base/$f" && curl -fLO "$base/$f.sha256" &&
sha256sum -c "$f.sha256" && tar -xzf "$f"
```

Wait for `OK`. Do not install if verification fails. Never overwrite an existing installation. To resume an interrupted download, run `cd "$HOME/sonic-docker"` and repeat from `base=`.

## 3. Start the server
```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && sh install.sh
```

For multiple addresses or a busy port, **replace** `sh install.sh` above with `BIND_IP=192.168.1.20 WEB_PORT=19007 sh install.sh`, using your own LAN IP and a free port. The first run saves them in `.env`. Wait for both containers to build and the web address to appear. At `Show one-time password`, type `y` and press Enter only in a private terminal. Enter alone hides it. Before you change it, you can display it again:

```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && docker compose exec -T web cat /state/initial-password
```

## 4. Sign in
On a phone or computer on the same network open the address shown, for example `http://192.168.1.20:19003`. HTTP does not encrypt passwords. Use a trusted network only; never expose this port to the internet. Choose a language. Sign in as `admin` with the temporary password, set a unique password of at least 12 characters, save and sign in again. An empty library is normal.

## 5. Prepare four server folders
```sh
mkdir -p "$HOME/Sonic/Music" "$HOME/Sonic/Books" "$HOME/Sonic/Uploads" "$HOME/Sonic/Torrents"
printf '%s\n' "$HOME/Sonic/Music" "$HOME/Sonic/Books" "$HOME/Sonic/Uploads" "$HOME/Sonic/Torrents"
```

Copy an MP3 or FLAC to Music. On Windows, open a **new** PowerShell window in the song folder and run `scp "song.mp3" alex@192.168.1.20:Sonic/Music/` with your own filename, user and IP. Alternatively, use the absolute path of your existing music folder. For a NAS, mount it first and verify the files are visible on Linux.

## 6. Connect the folders
In the browser open **Settings → Music sources → Storage management**. Paste the four printed paths in order, without quotes, `$HOME` or Windows drive letters. Use separate folders, never one inside another.

- Music and Audiobooks: choose **Read** to protect originals. Importing into a library requires **Read and write**.
- Uploads and Torrents: temporary folders, both **Read and write**. Start with an empty Torrents folder. Never use your music library here.

Leave **Create** unchecked because the folders exist. Click **Add**. Back in the server terminal run:

```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && python3 -B storage.py --apply
```

Review all paths and access modes. Only if correct, type `APPLY` in capitals and press Enter. Wait for `Applied`. The page disconnects briefly during restart.

## 7. Check and listen
Sign in again. Click **Check** under storage. All four checks should pass. Click **Update index**, wait, open Folders, select browser playback and press ▶. If nothing appears, check the file, path and read access for the Host UID shown in the terminal. Do not grant everyone write access.

```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && docker compose ps
```

Both containers should show `healthy`. If unreachable, check Wi-Fi, IP and port. From the installation directory use `docker compose stop` to pause and `docker compose start` to resume. Never use `down -v` to restart: it deletes volume data. Back up volumes, `.env`, `storage.json`, `docker-compose.override.yml` and music separately.

**Optional:** No VPN, speaker or Home Assistant is needed. For HA, create a regular user in Profiles, change their temporary password and allow network playback when issuing a key in Home Assistant. Copy the key immediately. If using a separate speaker relay, update its destination whenever you change the server address.

Oleksandr Mazka · [@Oleksandr50](https://github.com/Oleksandr50) · [amazka@gmail.com](mailto:amazka@gmail.com)
