# Sonic Archive – HA 0.2.7 · Installation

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

## Home Assistant 0.2.7


The server reads music from disk or NAS. Install the integration in an existing Home Assistant (HA). No music needs to be copied into HA. Do not reinstall a working server. Already have the integration? See section 8.

[Ubuntu / Raspberry Pi · Server 0.2.7](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/INSTALL.en.md) · [NAS / SMB / NFS](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/CONFIGURATION.en.md) · [Tailscale](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/HA.en.md)

1. As an HA administrator open Settings → System → Backups. Create and download a backup. Check your HA version under About.
2. Play one song in the Sonic web library. If empty, add a music folder and wait for indexing.
3. Open Settings → Devices & services → Entities. Find the speaker or TV named `media_player.…`. Install its own integration first if missing, e.g. Google Cast.

## 2. Server: create a token

1. In Sonic, open Profiles as administrator. Create a regular HomeAssistant user. Sign in as that user in a private window and change the temporary password. Back as administrator, expand that user’s permissions, enable network playback and save. New listeners start local-only; existing users retain access. Uploads, torrents, moving to trash, restoring and deleting permanently require separate storage and profile permissions. HA playback needs none of these.

2. In Profiles choose Home Assistant → select the user → keep music and visualizations enabled. History and favorites are optional. Choose 30, 90 or 365 days or no expiry and create the key. Copy it now; it appears only once. To rotate it, connect a new key in HA before revoking the old one here.

## 3. Server address

Check the discovered address or enter `http://192.168.1.10:8787` with your server IP. Tick LAN only on a trusted network: HTTP transmits the key unencrypted. Never forward the port to the internet. VPN is optional. For discovery on Ubuntu you can run `sudo apt install python3-zeroconf python3-ifaddr` before starting Sonic.

## 4. Marketplace → Add from link

1. Open Settings → Marketplace → Add from link. Read the community code warning.
2. Paste the repository URL below, not the ZIP or release page. Select Add.
3. If prompted, connect GitHub, review the app and permissions, then return to HA. Repeat Add if needed. Do not use a Sonic token here.
4. Choose Integration if asked. Open Sonic Archive, verify Oleksandr50 and version 0.2.7. Select Install and restart HA when finished.

```text
https://github.com/Oleksandr50/sonic-archive
```

After Marketplace installation restart HA and go to section 6. Do not install the ZIP as well.

## 5. ZIP · HA OS / Container

Alternative to Marketplace. Use one method only. Download and extract the ZIP on your computer. Locate `sonic_archive` inside `custom_components`.

[sonic-archive-ha-0.2.7.zip](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.7/sonic-archive-ha-0.2.7.zip)

```text
SHA-256: 96a4f863931d8ba6d5445ab419a3ff00f3ef8f0e1139f9c548114c6bfb56b4d8
/config/custom_components/sonic_archive/manifest.json
```

**HA OS.** Using Samba or your configured file access, open the folder containing `configuration.yaml`. Create `custom_components` if missing. Copy the entire `sonic_archive` folder inside it. Verify the path above without nesting `custom_components` twice. Settings → System → power menu → Restart Home Assistant.

**Container.** Run the first command on the Docker host with your container name. Copy the component into the directory mapped to `/config` as above. If blank, check mounts before proceeding. Run the second command only after verifying the file.

```sh
docker inspect homeassistant --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}'

docker restart homeassistant
```

## 6. Connect and configure

1. Settings → Devices & services → Add integration → Sonic Archive. Installing files does not connect the server.
2. Enter a name, the URL from section 3 and the token from section 2. Confirm a regular Sonic account and submit.
3. Open Configure. Allow the speaker, select the speaker as audio output and enable the sidebar library.
4. Choose Full or enable Folders, Playlists and Favorites in Custom. Auto follows HA language. Start with Single, volume −1 and 30 s polling. Save.
5. Test as admin. Only enable both sharing switches for a dedicated shared account. Playlist publication is separate.

## 7. Music and folders

1. Open Sonic Archive in the sidebar. Select the speaker, lower its volume, play one song and test pause.
2. Open Folders → an album. Play folder selects direct tracks; Include subfolders adds nested albums. This queue is temporary. Wait for track two: the player must report stream ID and playback state.
3. Optional card: Edit dashboard → Add card → Manual. Replace the speaker ID below and save.

```yaml
type: custom:sonic-player
player: media_player.living_room
```

Allow the TV and speaker in integration options. On the panel choose audio output, TV and effect. Choose the same TV twice for sound and video, or a separate speaker for silent TV visuals. If effects are missing, check network playback and create a key with visualizations. Folders skips torrent hash directories without moving files.

![Sonic Archive · Folders](screenshots/ha.png)

Start a song from a list and open Queue for that player. Select a row to jump to it. ♫ marks the current track. Shuffle keeps it playing. Repeat cycles through all → one → off. This is the Sonic queue, not other apps. Automatic advance requires playback state updates.

## 8. Updates and troubleshooting

- **No audio:** check Settings → System → Network. The speaker needs the internal HA URL, not `127.0.0.1` or the Sonic URL.
- **No panel:** check permissions, sidebar setting, Ctrl+F5 and system logs for `sonic_archive`.
- **401:** use Reconfigure with a new token. Verify playback and sharing, then revoke the old key. **403:** check scopes.
- **Update:** back up HA, use Marketplace Update or replace the entire manually installed folder after saving the old one outside `custom_components`. Keep the config entry. Restart HA and test track two. Restore the old folder and restart to roll back a manual update.
- **Remove:** remove the integration entry, then uninstall via Marketplace or remove only the manual component folder. Restart HA, revoke unused tokens. Keep your music.
