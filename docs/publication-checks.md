# Publishing a Linux installer

Build from a clean, checked main commit with a free version in VERSION:

```sh
python3 -B tests/check_stream.py
python3 -B scripts/build_release.py --output /absolute/new/output
```

The builder retains the 41-file runtime inventory of the previous installer,
including EN/PL/UK/RU guides, embedded help, MIT license and third-party notices.
It excludes Git metadata, tests, screenshots, runtime data and optional dependencies.
README screenshots link to GitHub so they also work outside the repository.
Archive ownership and timestamps are normalized; no interpreter or binary is bundled.
The same package installs on x86-64 and ARM64 using target-system Python and FFmpeg.
Do not overwrite existing tags or assets. Wait for x86-64 and ARM64 CI before tagging
and publishing. Upload the tar.gz and its .sha256, then download and verify both.

The recorded Raspberry Pi 5 acceptance used Ubuntu 24.04 ARM64,
kernel 6.8.0-1068-raspi and Python 3.12.3. Reuse those results when runtime and
installer behavior are unchanged. Documentation-only changes do not require a
full hardware rerun. Raspberry Pi OS, NAS and USB are outside that Pi acceptance.
