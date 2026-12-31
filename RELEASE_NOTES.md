# Sonic Archive v0.2.7 — Live Queue

**Matched release: Linux server 0.2.7 + Home Assistant integration 0.2.7.** Install both separately. The HA integration alone does not install or upgrade the server. Minimum tested HA Core: 2026.12.2.

- Server: Profiles → Home Assistant for revocable access, optional trusted LAN HTTP, optional discovery, API 1.1 folders and six TV effects. Separate profile permissions for network playback and library operations. Torrent hash folders are hidden, not moved.
- HA: start at any song, browse and jump within your current Sonic queue, see the active song, shuffle, repeat and control playback. Automatic transitions require player state updates. Queue does not read unrelated device queues.
- Existing users: back up the server application, data and configuration and HA before updating. Use a new directory for the server installer; it does not overwrite existing installations. Old keys do not gain new scopes. For TV, grant network playback and issue a key with visualizations. Never expose plain HTTP to the internet.
- Choose the HA integration from the repository link or install `sonic-archive-ha-0.2.7.zip` manually. The manuals ZIP is not a plugin. For manual server startup without systemd use `python3 install.py --no-service --directory "$HOME/sonic-manual" --host 127.0.0.1`, then `cd "$HOME/sonic-manual" && python3 run.py`.

[EN](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.en.md) · [PL](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.pl.md) · [RU](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.ru.md) · [UK](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.uk.md)
