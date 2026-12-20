# Third-party notices and dependencies

**English** — MIT covers Sonic Archive, not media or external packages. Install Python, systemd and FFmpeg separately. Transmission and Google Cast dependencies are optional. Check the actual build licenses before redistribution. The component table below is shared across languages.

**Polski** — MIT obejmuje Sonic Archive, nie multimedia ani zewnętrzne pakiety. Zainstaluj osobno Python, systemd i FFmpeg. Transmission i zależności Google Cast są opcjonalne. Sprawdź licencje użytych wersji przed redystrybucją. Tabela składników poniżej jest wspólna dla wszystkich języków.

**Русский** — MIT охватывает Sonic Archive, но не медиа и внешние пакеты. Python, systemd и FFmpeg устанавливаются отдельно. Transmission и зависимости Google Cast необязательны. Перед распространением проверьте лицензии конкретных сборок. Таблица компонентов ниже общая для всех языков.

**Українська** — MIT охоплює Sonic Archive, але не медіа та зовнішні пакети. Python, systemd і FFmpeg установлюються окремо. Transmission і залежності Google Cast необов’язкові. Перед поширенням перевірте ліцензії конкретних збірок. Таблиця компонентів нижче спільна для всіх мов.

The source archive contains application Python, JavaScript, HTML, CSS, project-generated Classic and Modern previews and documentation, with no vendored packages, font files, music or compiled executables identified by the file inventory. Unicode symbols are rendered using fonts supplied by the user's system. No third-party source library is bundled with the application. The project MIT license does not grant rights to third-party components or media.

The following components are installed separately, not distributed in this archive. Versions below are observed on the audit host, except the two pinned optional requirements; resolvers may select other transitive versions. Consult the installed package's LICENSE, copyright and NOTICE before redistributing it.

| Component | Observed version | License | Source / supply |
|---|---|---|---|
| Python | 3.10.6 Ubuntu package | PSF License | Ubuntu, https://www.python.org/downloads/ |
| FFmpeg and ffprobe | 4.4.2 Ubuntu package | LGPL-2.1-or-later or GPL depending on build | Ubuntu, https://ffmpeg.org/legal.html |
| systemd | 249 Ubuntu package | LGPL-2.1-or-later, with separately licensed components | Ubuntu, https://github.com/systemd/systemd |
| Transmission daemon | 3.00 Ubuntu package | GPL and MIT components; inspect distribution copyright | Ubuntu, https://github.com/transmission/transmission |
| PyChromecast | 13.1.0 pinned | MIT | Optional pip, https://github.com/home-assistant-libs/pychromecast |
| zeroconf | 0.150.0 pinned | LGPL-2.1-or-later | Optional pip, https://github.com/python-zeroconf/python-zeroconf |
| casttube | 0.2.1 | MIT | Optional transitive pip, https://pypi.org/project/casttube/ |
| protobuf | 7.35.1 | BSD-3-Clause | Optional transitive pip, https://github.com/protocolbuffers/protobuf |
| ifaddr | 0.2.0 | MIT | Optional transitive pip, https://github.com/pydron/ifaddr |
| requests | 2.34.2 | Apache-2.0 | Optional transitive pip, https://github.com/psf/requests |
| urllib3 | 1.26.5 | MIT | Optional transitive pip/Ubuntu, https://github.com/urllib3/urllib3 |
| certifi | 2026.6.17 | MPL-2.0 | Optional transitive pip, https://github.com/certifi/python-certifi |
| idna | 3.3 | BSD-3-Clause | Optional transitive pip/Ubuntu, https://github.com/kjd/idna |
| charset-normalizer | 3.4.9 | MIT | Optional transitive pip, https://github.com/jawah/charset_normalizer |

The exact transitive dependency set is not locked and may differ by platform and resolver. These external packages are not supplied in the archive. Version-specific license and notice checks are required if they are bundled in a future release. Ubuntu package notices can be inspected in `/usr/share/doc/<package>/copyright`; installed Python distribution metadata and LICENSE files are supplied by the respective package. No such component's license is overwritten by the Sonic Archive license. If distributing binaries or vendoring dependencies later, include their required license texts and notices, preserve copyrights and satisfy applicable source/redistribution obligations; follow the exact build's license, including FFmpeg's GPL configuration. Album covers and music remain subject to their respective owners' rights.

## Internal beta development tools

Playwright for Python 1.66.0 (Apache-2.0 per installed package metadata) drives browser tests only. Browser engines and Ubuntu multimedia libraries are separately installed test tools, not runtime dependencies and not redistributed. Classic thumbnail and transport SVGs are generated for this project; synthetic test tones are not bundled. Existing authorship and the MIT license remain unchanged.
The Modern preview and meter graphics are generated locally. Optional LAN playback reuses requirements-cast.txt (PyChromecast 13.1.0 MIT, zeroconf 0.150.0 LGPL-2.1-or-later). Separate installation only, no redistribution. Observed transitives: casttube, ifaddr, charset-normalizer and urllib3 (MIT), requests (Apache-2.0), certifi (MPL-2.0), protobuf and idna (BSD-3-Clause).
