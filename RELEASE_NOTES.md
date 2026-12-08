# Sonic Archive v0.1.0

First public release candidate: an Ubuntu-hosted family music library with EN/PL/UK/RU interface, local indexing and search, browser playback, shared catalogue and private account data. Includes a user systemd installer, random initial admin password, mandatory password change and local recovery command.

Download the installation tar.gz and its SHA-256 file, verify the checksum, and follow [the installation guide](docs/INSTALL.en.md). No API key or paid service is needed for local music. Online metadata enrichment and LiteLLM default to off.

Tested scope: Ubuntu 22.04 / Python 3.10, clean install and rerun, first-password flow, roles, local WAV indexing, UI search and Chromium decoding at desktop/mobile viewport sizes. Physical speaker audibility and iOS Safari are not verified. Other operating systems are not validated.

Optional Cast/Arylic, Transmission (.torrent mode), NAS, safe file management and USB require separate configuration and dependencies. No automatic provisioning or fresh-install end-to-end certification is claimed for these integrations. Browser codec support varies. Update/rollback is manual and requires a private backup. A user systemd session is required; unattended startup may require linger. Do not expose plain HTTP directly to the internet.
