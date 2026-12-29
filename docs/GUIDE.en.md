# Help · Sonic Archive 0.2.3

Choose a profile and an output, then press Play. Available controls depend on your permissions and the server configuration.

## Signing in and profiles

Change the temporary password at first sign-in and sign in again. Language, favorites, history and playlists belong to your profile. Wait for changes to save before signing out. Ask an administrator to create new accounts.

## Stay signed in on your phone

On a personal device, check “Trust this browser until 06:00” when signing in. Reopen the same address in the same browser or home screen app. The next 06:00 in the time zone used at sign-in is a fixed deadline, not extended by listening. Sign out in Profiles to cancel trust for all tabs in this browser. Clearing site data, changing the password or restarting the server requires a new sign-in. Leave the box unchecked on shared devices. The checkbox is off by default. Use HTTPS, localhost or a direct Tailscale IPv4 address. It is hidden on ordinary LAN HTTP. Do not use a private tab.

## Menu and appearance

Open Profiles → Personalization. Choose Full, Simple or Custom, select sections and save. Profiles always stays available. Switching between Classic and Modern keeps the audio playing and does not change permissions.

## Search and folders

Search by title, artist or album. Switch between grid and list. Play a folder or a single track. If newly added files are missing, ask an administrator to refresh the index and wait for the scan to finish.

## Queue and playlists

Add tracks to the queue or save a selection as a playlist. Select the heart to add a favorite. Each output has its own queue, shuffle and repeat. A browser playback position is not a permanent playlist. Mixes reflect your listening history.

## Audiobooks

Use one folder per book. Chapters follow file names without shuffle or repeat. Choose Resume to return to your profile bookmark. Pause before closing the tab. A closed tab cannot track speaker progress.

## TV and speakers

An administrator searches for and saves a device. Select the output, then press ▶. Pausing in Sonic ends the Cast media session and saves the position. Press ▶ in Sonic to reconnect. Stopping ends background polling. Search again to refresh availability. If a device wakes up, check other apps and older servers.

## Phone and volume

If your browser locks the volume control, use your phone buttons. After a call or screen lock, press ▶ if necessary. Refreshing stops local playback. Seeking depends on the format and receiver.

## Local files and USB

In Downloads, choose the destination and select files or a folder through your browser. Indexing without copying plays them on this device in the current tab only. Keep the drive connected. Select the files again after reloading or signing out. Permanent import requires write access.

## Torrents and Transmission

Select music or books, then a .torrent file. If progress stalls, check the message, seeders and free space. Adding a duplicate does not create a second job. Confirming removal affects other clients of the shared queue but does not delete files.

## Catalog and trash

Catalog renames and merges are shared and do not rewrite file tags. Undo mistakes in the decision log. Moving an item to trash, when enabled, moves the original. Make sure the original name is free before restoring. Keep the NAS connected during operations.

## Installation and updates

A new installation needs Python, FFmpeg and user systemd. Administrators: see docs/INSTALL.en.md and docs/CONFIGURATION.en.md in the package. Before upgrading, back up code, the service and a private copy of stopped instance data. The installer does not upgrade existing directories. Never migrate test accounts to production.

## Archive location

As administrator open Music sources → archive. Choose a local folder, USB drive or mounted SMB/NFS share. Use Read only for playback, Read and write for imports, or Advanced to choose operations separately. Check, save and restart the service. Switching roots does not move files. The Home Assistant API remains read-only.

## Cover art

Open Organize library → Covers. Album and folder covers are shared. The server first looks for cover, folder or front images (JPEG, PNG or WebP), then checks embedded artwork in the album tracks. A folder with one album can inherit its cover. Rescan covers after adding an image. Manual choices take priority; reset returns to automatic selection. To preview a match online, select an album and click Find online: only the release ID or album title and artist are sent to Deezer or MusicBrainz / Cover Art Archive. Save only after reviewing. You can also choose an existing cover or upload an image up to 2 MB. Playlist artwork is private. No music files are modified. As administrator, choose a provider under Missing album covers and click Find missing covers online. Check the previews, select the matching editions and save before continuing to the next batch (up to 25 albums). Stop prevents further requests; leaving the panel discards unsaved previews.

## Local artwork and optional online search

Put cover.jpg, folder.png or front.webp next to the tracks, then rescan covers. The first pass may take longer on a Raspberry Pi. If an album stays blank, check the album title and album artist, try another service or upload the correct artwork. For a folder with several albums choose a folder image manually. Reset removes the manual choice, not the file.

## Cast TV effects

As an administrator, open Playback devices and choose a saved Cast display. Under TV visualization, choose Mirror spectrum, Neon retrowave, Fluid ribbons, Geometric kaleidoscope, Analog oscilloscope or Spiral galaxy. Check the preview and start the next track. Each screen remembers its theme. All effects use HD (1280 × 720). Pause before seeking. To play only the audio, select Off. Speakers do not have a visualization menu.

## First album in five steps

1. Sign in as administrator. 2. Open Music sources and check the active path on the server. 3. Put a small test album there, refresh the index and wait for the scan to finish. 4. In Albums, search for the artist and open the album. 5. Choose the local output and start the first track. Check the order in Queue before switching to a speaker.

## A shared computer

Create a separate listener account in Profiles for each person. Use Full to bring back hidden sections. If a feature is still missing, check the account role and server options. Cancel discards unsaved menu changes; save after resetting defaults. Sign out before giving someone else the device.

## Reopen the player

Pause and wait a moment before closing. Reopen the same server address and port in the same browser and profile. Look for your track and time, then press Play. Clearing site storage, private browsing or opening a different address can hide the saved queue. For use on another device, save a playlist first.

## Playing in order

If a song repeats, turn repeat off. If the order changes, turn shuffle off and start the album again. To find yesterday’s song, open History, locate the title and mark it as a favorite. A mix is a suggestion, not a backup of your queue.

## Bluetooth and screen lock

The buffer setting is in Profiles on this device. Pair the headset in the phone settings. Use local playback, not Cast. If streaming pauses, try the phone buffer option before starting the album. Small tracks can load in advance; large files still stream. Check one full transition with the screen locked. Calls, battery policies and browser suspension may interrupt sound.

## Waiting for a Cast device

After pressing Next once, wait for the loading indicator to clear. Pressing again may skip another song. If sound and position disagree, note the time, stop in Sonic, check the selected output and restart once. If audio works but video does not, switch effects off and test the next track.

## Before reporting a problem

Open Profiles → Playback diagnostics. Before reloading, copy Playback diagnostics. Include browser, output, UTC time and steps. Compare pos_s (position) with ahead_s (seconds buffered). A stalled event alone does not mean playback stopped. Redact personal data. Never send passwords, cookies or media links.

## About Sonic Archive

Developer: Oleksandr Mazka (GitHub: Oleksandr50). Contact: amazka@gmail.com

## Permissions · Transmission

In Profiles expand Permissions. Grant upload, add torrent, manage own jobs, trash, restore and permanent deletion separately. Users must sign in again after saving. Only operations also enabled for storage are available. Purge is irreversible and applies to the shared trash. Grant it only to trusted people. Test on a copy: Folders → Edit → Delete → Trash → Restore. Never test on originals. Enable Transmission in the web form, enter the local port and check. In Advanced enable add and manage. Save and restart Sonic. In Downloads select a destination and add a permitted audio .torrent. No magnet links. Check the indexed track. The original stays in `data/incomplete`; budget for two copies. Removing a job leaves files intact. Set speed limits in Transmission.
