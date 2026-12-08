# Third-party notices and dependencies

The source archive contains application Python, JavaScript, HTML, CSS and documentation, with no vendored packages, font files, images, music or executables identified by the file inventory. Unicode symbols are rendered using fonts supplied by the user's system. No third-party source library is bundled with the application. The project MIT license does not grant rights to third-party components or media.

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
