# Sonic Archive → Home Assistant

**Installation and configuration guide**

Sonic Archive Server 0.2.3 · Integration 0.2.4 · Home Assistant ≥ 2026.12.2

## 1. What goes where

The server reads music from disk or NAS. Install the integration in an existing Home Assistant (HA). No music needs to be copied into HA. Do not reinstall a working server. Already have the integration? See section 8.

[Ubuntu / Raspberry Pi · Server 0.2.3](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/INSTALL.en.md) · [NAS / SMB / NFS](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/CONFIGURATION.en.md) · [Tailscale](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/HA.en.md)

1. As an HA administrator open Settings → System → Backups. Create and download a backup. Check your HA version under About.
2. Play one song in the Sonic web library. If empty, add a music folder and wait for indexing.
3. Open Settings → Devices & services → Entities. Find the speaker or TV named `media_player.…`. Install its own integration first if missing, e.g. Google Cast.

## 2. Server: create a token

Already have a token with `library` and `stream`? Skip to section 3. Otherwise create a regular, non-admin `HomeAssistant` user in Sonic Profiles, sign in and change the temporary password. In an Ubuntu terminal as the owner of a standard 0.2.3 installation run the following. The last command enables the API and may restart Sonic. Arrange downtime first.

```sh
cd "$HOME/sonic-archive-app" &&
ls ha_setup.py instance.json data/users.json &&
python3 ha_setup.py --login HomeAssistant --days 90 --restart
```

If `cd` or `ls` fails, check the directory. Save the ID and one-time display of the token in a password manager. Paste only the value following `Bearer (shown once):`, without Bearer, quotes or spaces. Keep it out of YAML, chats and screenshots. Avoid `--personal` for shared access: it adds history and favorites.

**Why 90 days?** Sonic limits how long a leaked key remains valid. No automatic renewal. Set a reminder for day 85 to rerun the command and update HA (section 8), or playback through HA will stop working.

## 3. Server address

**Which address?** The integration sends a secret key with each request. Plain HTTP over home Wi-Fi does not encrypt that key. Sonic Archive, not HA, therefore rejects some addresses that work in a browser. Choose one option:

- **Same computer:** for host-network HA Container with Sonic listening on loopback, enter `http://127.0.0.1:8787`. No VPN required.
- **Separate devices:** replace `https://music.example.org` with your own HTTPS address with a trusted certificate.
- **No HTTPS:** connect both machines to the same Tailscale network (section 1). Run `tailscale ip -4` on Ubuntu. Substitute that IP in `http://100.101.102.103:8787`. Sonic must listen there. Connecting only the phone is insufficient.

Optional test from HA. Replace the address before `/api`. Port 8123 is for HA, not Sonic.

```sh
curl --max-time 8 -sS -o /dev/null -w "%{http_code}\n" https://music.example.org/api/v1/status
```

Expect **401** without a token. This tests routing, not authorization. **404**: check API and proxy. **000**: check network, port and certificate.

## 4. Marketplace → Add from link

1. Open Settings → Marketplace → Add from link. Read the community code warning.
2. Paste the repository URL below, not the ZIP or release page. Select Add.
3. If prompted, connect GitHub, review the app and permissions, then return to HA. Repeat Add if needed. Do not use a Sonic token here.
4. Choose Integration if asked. Open Sonic Archive, verify Oleksandr50 and version 0.2.4. Select Install and restart HA when finished.

```text
https://github.com/Oleksandr50/sonic-archive
```

After Marketplace installation restart HA and go to section 6. Do not install the ZIP as well.

## 5. ZIP · HA OS / Container

Alternative to Marketplace. Use one method only. Download and extract the ZIP on your computer. Locate `sonic_archive` inside `custom_components`.

[sonic-archive-ha-0.2.4.zip](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.4/sonic-archive-ha-0.2.4.zip)

```text
SHA-256: bcca9f88c0a424018b1ee8f5159cdfc5caf45e3db94e6d9fba103e9778936e84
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

This server version does not provide TV visualizations. No extra setup is needed for music.

![Sonic Archive · Folders](screenshots/ha.png)

## 8. Updates and troubleshooting

- **No audio:** check Settings → System → Network. The speaker needs the internal HA URL, not `127.0.0.1` or the Sonic URL.
- **No panel:** check permissions, sidebar setting, Ctrl+F5 and system logs for `sonic_archive`.
- **401:** use Reconfigure with a new token. Verify playback and sharing, then revoke the old key. **403:** check scopes.
- **Update:** back up HA, use Marketplace Update or replace the entire manually installed folder after saving the old one outside `custom_components`. Keep the config entry. Restart HA and test track two. Restore the old folder and restart to roll back a manual update.
- **Remove:** remove the integration entry, then uninstall via Marketplace or remove only the manual component folder. Restart HA, revoke unused tokens. Keep your music.

Only after testing the new key, replace OLD_ID with the old key ID, not the token.

```sh
cd "$HOME/sonic-archive-app" && python3 server/api_v1.py data revoke OLD_ID
```
