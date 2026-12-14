# Sonic Archive

**Your music, always with you.**

Turn your own music collection into a personal streaming library.
Run Sonic Archive on Ubuntu, connect a local music folder or a mounted NAS
share, and listen from your phone or computer.

![Sonic Archive on desktop](https://raw.githubusercontent.com/Oleksandr50/sonic-archive/main/docs/screenshots/2.png)

- Browse by album, artist, or folder, and search for tracks.
- Share one library with your family while keeping playlists, favorites,
  and listening history separate for each account.
- Listen in your browser without a subscription or API key for local playback.

<details>
<summary>More screenshots</summary>

<p>
  <img src="https://raw.githubusercontent.com/Oleksandr50/sonic-archive/main/docs/screenshots/1.jpg" width="300" alt="Sonic Archive on a phone">
</p>

![Sonic Archive desktop screenshot](https://raw.githubusercontent.com/Oleksandr50/sonic-archive/main/docs/screenshots/3.png)

![Another view of Sonic Archive](https://raw.githubusercontent.com/Oleksandr50/sonic-archive/main/docs/screenshots/4.png)

</details>

## Install v0.1.1

Tested on Ubuntu 22.04 with Python 3.10 and on a physical Raspberry Pi 5 running Ubuntu 24.04 ARM64 with Python 3.12.3, FFmpeg 6.1.1 and user systemd. The Raspberry Pi test covered installation, first-login password change, authorization, WAV indexing and HTTP Range playback. The same Linux package supports both tested architectures. The interface supports English, Polish, Ukrainian and Russian.

1. Download `sonic-archive-0.1.1.tar.gz` and `sonic-archive-0.1.1.tar.gz.sha256` from this repository's v0.1.1 release assets.
2. Follow the installation guide: [EN](docs/INSTALL.en.md) · [PL](docs/INSTALL.pl.md) · [UK](docs/INSTALL.uk.md) · [RU](docs/INSTALL.ru.md).

```sh
sha256sum -c sonic-archive-0.1.1.tar.gz.sha256
tar -xzf sonic-archive-0.1.1.tar.gz
python3 sonic-archive-0.1.1/install.py --directory "$HOME/sonic-archive-app" --port 8787 --url-host YOUR_SERVER_ADDRESS
```

Run the installer as your ordinary account, without sudo. It prints the initial administrator login and random temporary password once in the terminal. The first login requires a new password. No default password is shipped. Repeat installation preserves data; it is not an automatic updater.

The first installation has an empty library and needs no API keys or paid service for local indexing, search or browser playback. Online metadata enrichment and LiteLLM are disabled by default. Optional integrations and possible costs are described in [configuration](docs/CONFIGURATION.md).

## Scope and limitations

Core installation, mandatory password change, account roles, repeat installation, local WAV indexing, UI search and browser decoding have been tested. Desktop and mobile Chromium viewports were used; physical speaker audibility and iOS Safari are not certified by these tests. Audio format support depends on browser codecs. Other Linux distributions, Windows and macOS are not validated installation targets.

Transmission 3.00 integration uses .torrent mode for safe file selection; magnet mode is disabled there. Cast, Arylic, NAS, deletion/trash and USB require separate configuration and are not provisioned or validated by the clean installer. A user systemd session is required; unattended startup may require enabling linger. The installer does not change firewall or router settings. Use a trusted LAN, VPN or configured HTTPS reverse proxy.

See [release notes](RELEASE_NOTES.md), [MIT License](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md). Copyright (c) 2026 Oleksandr Mazka.
