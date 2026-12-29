# Sonic Archive 0.2.3 · From a clean server to your first song

**Start here for a new installation.** This example uses an Ubuntu 22.04 or 24.04 server, a Windows laptop and a phone on the same home network. Install on the server, open the player on the laptop and upload one song. No NAS, Transmission, Docker, Home Assistant or subscription is required.

You need internet on the server, a regular Linux account with `sudo` access and one MP3 or FLAC file. For Debian or 64-bit Raspberry Pi OS check Python 3.10+ and systemd below. **This version has not been installed on physical Raspberry Pi hardware.** If Sonic Archive is already running, skip the wizard and read the last section.

## 1. Open a terminal on the server

**At the Ubuntu desktop:** press Ctrl+Alt+T. **From Windows:** if SSH already runs on the server, open PowerShell. Replace `alex` with your Linux username and `192.168.1.50` with the server address from your router’s device list. On first connection verify the host key fingerprint before accepting. If SSH is not configured, use the Ubuntu terminal and skip this command.

```sh
ssh alex@192.168.1.50
```

**Run all following commands in Linux**, not at a local PowerShell prompt. Copy one block at a time, press Enter and wait for the prompt to return. Stop on errors. `cd` changes directory, `pwd` shows the current directory and `$HOME` means your home folder. Leave these names as written.

```sh
cd "$HOME"
whoami
pwd
hostname -I
df -h "$HOME"
```

Expect your username, for example `alex`, then `/home/alex`. If you see `root`, run `exit` and sign in as a regular user. Note the home network address. Check the `Avail` column for space for your collection.

## 2. Install the required packages

In your home directory refresh the package list. `sudo` may ask for your **Linux account password**. No letters or stars appear as you type. This is normal. Press Enter.

```sh
sudo apt update
```

Now install the packages. Review the list and confirm at the `apt` prompt. Python runs the server, FFmpeg and FFprobe handle audio, curl and certificates download files, tar and gzip unpack them, coreutils verifies the file and iproute2 checks ports. The basic installation needs no `pip`.

```sh
sudo apt install python3 ffmpeg curl ca-certificates tar gzip coreutils iproute2 tzdata
```

```sh
python3 --version
command -v ffmpeg ffprobe curl tar gzip sha256sum ss
systemctl --user list-units --type=service --no-pager
ss -H -ltn 'sport = :8787'
```

Look for Python 3.10 or later, paths to every tool and a service list without a connection error. **No output from the last command is good:** port 8787 is free. If it says `LISTEN`, leave that service running. Check `8788` the same way and use a free port throughout.

## 3. Create a separate download directory

```sh
cd "$HOME" && mkdir sonic-download-0.2.3 && cd sonic-download-0.2.3 && pwd
```

For `alex` the result is `/home/alex/sonic-download-0.2.3`. This is **only for setup files**. `File exists` stops the command. Do not delete the folder. To resume your own interrupted download, run `cd "$HOME/sonic-download-0.2.3"` and inspect it with `ls -lh`. Do not unpack over an existing copy.

## 4. Download and verify the server

Run the entire block in one terminal. It downloads the server archive and checksum from GitHub. Do not select the plugin ZIP or “Source code”.

```sh
cd "$HOME/sonic-download-0.2.3" &&
base=https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.3 &&
curl -fLO "$base/sonic-archive-0.2.3.tar.gz" &&
curl -fLO "$base/sonic-archive-0.2.3.tar.gz.sha256" &&
sha256sum -c sonic-archive-0.2.3.tar.gz.sha256
```

Continue only if you see `sonic-archive-0.2.3.tar.gz: OK` or its local equivalent. `FAILED` means the file is damaged or mismatched. Do not run it. Download both files again.

## 5. Extract the archive and enter the installer directory

```sh
cd "$HOME/sonic-download-0.2.3" &&
tar -xzf sonic-archive-0.2.3.tar.gz &&
cd sonic-archive-0.2.3 && pwd && ls install.py easy.py VERSION
```

You should see `install.py`, `easy.py` and `VERSION`. Do not use `sudo` to run Sonic Archive. The installer will create the application directory **beside the download directory**, not inside it.

## 6. Start the wizard and answer the prompts

```sh
cd "$HOME/sonic-download-0.2.3/sonic-archive-0.2.3" && python3 install.py --wizard
```

Answer one prompt at a time. Enter alone accepts the value in brackets. This example connects a phone and a computer on a **trusted** home network. HTTP does not encrypt passwords. On shared networks use local mode and a secure connection.

1. **Language:** enter `en` and press Enter.
2. **Install folder:** Enter. For `alex` this is `/home/alex/sonic-archive-app`. Do not create it first.
3. **Music:** Enter keeps `-` and creates `music`. For an existing library enter its full path instead, e.g. `/home/alex/Music`, without quotes, `~` or `$HOME`. Check USB or NAS mounts first. Files stay in place.
4. **Access:** `2` for a phone or laptop. `1` is server only and skips the IP question.
5. **IPv4:** compare with step 1. If the suggested address is for Docker or another network, type the server’s home network address. Do not enter the phone or router address.
6. **Port:** Enter for `8787` if free.
7. **Startup:** `2` for a headless home server. `1` starts at Linux login, `0` means manual start after reboot. All options start the service now.
8. **Confirm:** check paths and URL. Type `1` and press Enter. Enter alone cancels installation.

## 7. Save your sign-in details and check the service

Keep the terminal open. Find `URL:`, `Login: admin` and `Temporary password:`. Save the temporary password in a password manager. It appears only once. Never send it in chat or post a screenshot. It is not your Linux password. If these lines are missing, read the installer message before trying anything else.

```sh
cd "$HOME/sonic-archive-app" && pwd
systemctl --user is-active sonic-archive.service
systemctl --user is-enabled sonic-archive.service
loginctl show-user "$USER" -p Linger
```

For option 2 expect `active`, `enabled`, `Linger=yes`. Option 0 normally shows `disabled` while running. Only if you chose 2 and see `Linger=no`, use the next command to allow user services to run before login. This affects all services for this account. Get administrator approval first. Confirm `Linger=yes` afterward.

```sh
sudo loginctl enable-linger "$USER"
loginctl show-user "$USER" -p Linger
```

## 8. Open the player on your phone or Windows PC

1. Join the same home network, not guest Wi-Fi. Type the **exact URL from step 7** into your browser address bar, for example `http://192.168.1.50:8787/`. Do not search for it or forward the port on your router.
2. In mode 1 open `http://127.0.0.1:8787/` on the server itself. On a phone that address means the phone. For Windows access in mode 1 see below.
3. Select your language. Enter `admin` and the temporary password. Set a unique password of 12–256 characters and sign in again using the new password. An empty library at this point is normal.

**Only for mode 1 with SSH:** on Windows open a second PowerShell window and change the name and IP as in step 1. Keep the window open and visit `http://127.0.0.1:18787/` on this PC. If you picked another server port, change only the `8787` on the right.

```sh
ssh -N -L 127.0.0.1:18787:127.0.0.1:8787 alex@192.168.1.50
```

## 9. Upload one song from Windows in your browser

1. In the first-folder assistant click **Choose folder**. If dismissed, open **Music sources** as `admin`.
2. For the built-in library keep the current `music` folder. For `alex` the default is `/home/alex/sonic-archive-app/music`. **Do not enter `C:\Music`**: the server sees Linux folders, not Windows drives.
3. For browser uploads select **Read and write**. This also allows trash and restore. For uploads alone choose Advanced and select only upload. Leave Transmission off. Click Check, wait for success and then Save.
4. Return to the Linux terminal from step 1. These commands restart only Sonic Archive and interrupt current playback.

```sh
systemctl --user restart sonic-archive.service &&
systemctl --user is-active sonic-archive.service
```

After `active`, reload the page and sign in again if asked. In Downloads choose music, copy to server and select one MP3 on Windows. Wait for import to finish. **Index without copying** works only in the current tab. For a regular account also grant upload in Profiles and sign in again with that account.

## 10. Verify the music was saved

In Music sources click Scan library and wait for indexing. Lower the volume, choose playback on this device and click Test first track. Then search for your song by title. Close the tab, reopen the site and check that the song remains. You can now add the rest of your albums.

## 11. If your music is already on USB or NAS

Instead of uploading, select the existing folder. Linux must see the drive before Sonic starts. In the terminal replace the example path with yours. `findmnt` should show the expected drive or share and `ls` should show familiar albums. If you see only the system disk or an empty directory instead of your collection, do not save or scan. Mount the share first using the SMB/NFS guide below.

```sh
folder=/mnt/sonic-music
findmnt -T "$folder"
ls -la "$folder"
```

Choose a local folder for USB or SMB/NFS for a network drive. Check the path and start in read-only mode. Save, restart as in step 9 and repeat step 10. Changing the path does not move your files. Uploads require write access on the NAS, an `rw` mount, Linux service account permissions and application permissions. Do not use `chmod 777`.

## 12. If something goes wrong

- `Failed to connect to bus`: log in directly over SSH as a regular user, not via `sudo su`. Never run the installer as root.
- `No such file or directory`: check `pwd` and revisit step 5. Downloads contain the archive, the extracted folder contains `install.py`, and the working folder contains `run.py` and your data.
- Site unreachable: check `active`, IP and port. If the IP changed after reboot, reserve the original address for the server in your router. Do not disable your firewall.
- For manual startup after reboot run `systemctl --user start sonic-archive.service`. For diagnostics use the commands below. Remove private details before sharing logs.

```sh
systemctl --user status sonic-archive.service --no-pager
journalctl --user -u sonic-archive.service -n 40 --no-pager
```

**Only if you lost the admin password.** As the installation owner, stop the service, generate a temporary password and start the service again. This interrupts playback and replaces the old password. Save the new password and repeat step 8.

```sh
cd "$HOME/sonic-archive-app" &&
systemctl --user stop sonic-archive.service &&
python3 recover-admin.py admin
systemctl --user start sonic-archive.service
```

## 13. What to keep and where to go next

**The installer is not an updater.** Keep `~/sonic-archive-app`. Before upgrading, stop the service and privately back up the entire directory, including `data`, `instance.json`, `music`, and the unit file `~/.config/systemd/user/sonic-archive.service`. Back up external music separately. Verify your backup before replacing code. Rollback requires matching code and data from the same version.

[USB / SMB / NFS · Transmission §5](CONFIGURATION.en.md) · [Home Assistant / Tailscale](HA.en.md) · [User guide](GUIDE.en.md)
