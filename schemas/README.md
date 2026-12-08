# Persistent data and migrations

There is no SQL database. The application stores JSON under private `data/`: users.json (scrypt salt/hash, role, disabled, must_change, stable ID), library-index.json (rebuildable cache), sources.json, catalog-model.json, catalogue edits, artwork and per-account personal, playlists and favorites files. Account personal state uses stable account IDs; playlists/favorites use their SHA-256-derived names. Never publish this directory.

On startup `Accounts` adds missing stable IDs/names. Legacy login-keyed playlists and favorites are copied only when the destination stable-ID file does not exist; existing server data wins and legacy files remain intact. Catalogue identities and decisions are applied while cached tracks are hydrated. No destructive migration is required for 0.1.0. Back up the complete stopped installation before any future upgrade. Restoring the full matching code/data backup is the rollback procedure.
