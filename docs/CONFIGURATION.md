# Optional integrations

The basic installation deliberately configures no torrent engine, network speaker, USB helper or writable NAS mapping. First verify local playback.

`instance.json` supports optional absolute paths `downloads_config`, `arylic_config` and `filemanager_config`, passed to the existing backend. Keep these private (0600), outside release archives. Restart only the instance user service after changing these file paths. UI settings supported by the backend persist without a restart.

Transmission must run separately with RPC bound to loopback, authentication enabled and credentials server-side only. Use local staging outside every indexed source. A destination backed by a NAS must validate its expected real mount/source and write access before importing audio. Transmission 3.00 safe preselection supports .torrent; magnets remain disabled in that mode. Do not reuse a film-download daemon without deliberate isolation.

Network speakers need server-reachable LAN addresses; temporary audio URLs must use an Ubuntu LAN address rather than a VPN browser URL. Cast also needs multicast discovery and optional Python dependencies in requirements-cast.txt. Install them in a virtual environment and adjust the user unit Python executable accordingly. Arylic and Cast control remain server-side.

USB requires a separately authorized limited mounting helper; the web process must never run as root. Existing mounted folders can be added through Music sources. File deletion is disabled without an explicitly configured safe writable mapping and trash outside indexed roots. Do not broaden NAS permissions.

These integrations are preserved from the working code but not automatically provisioned by the core installer. Review their backend configuration fields before enabling them; examples are intentionally not populated with a private network or credentials.
