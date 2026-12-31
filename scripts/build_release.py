"""Build the source-only Linux installer from an explicit runtime inventory."""
from io import BytesIO
from pathlib import Path
import argparse
import gzip
import hashlib
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def build(output):
    version = (ROOT / 'VERSION').read_text().strip()
    top = 'sonic-archive-' + version
    names = ['CHANGELOG.md', 'LICENSE', 'README.md', 'RELEASE_NOTES.md', 'THIRD_PARTY_NOTICES.md',
             'VERSION', 'ha_setup.py', 'easy.py', 'install.py', 'recover-admin.py', 'run.py',
             'requirements.txt', 'requirements-cast.txt', 'docs/CONFIGURATION.md',
             'migrations/README.md', 'schemas/README.md', 'schemas/users.schema.json']
    names += [f'docs/{kind}.{lang}.md' for kind in ('INSTALL', 'GUIDE', 'CONFIGURATION', 'MARKETPLACE') for lang in ('en', 'pl', 'uk', 'ru')]
    names += ['docs/screenshots/' + name for name in (
        'appearance.png', 'menu.png', 'cast-tv.png', 'trust.png', 'archive.png', 'mobile-player.jpg', 'mobile-library.jpg')]
    names += ['docs/development/' + name + '.md' for name in (
        'ARCHITECTURE', 'BOOKS_AND_IMPORT', 'DATABASE_MIGRATION', 'KNOWN_ISSUES', 'THEME_DEVELOPMENT', 'ROLLBACK')]
    names += ['docs/publication-checks.md']
    names += ['config/instance.example.json','config/online-services.example.json','config/sonic-archive.service.example']
    names += ['dist/'+name for name in ('archive.js','app.js','index.html','classic.png','modern.png','modern.js','modern.css',
              'personalization.css','presentation.js','style.css','translations.js')]
    names += ['server/'+name+'.py' for name in (
        'tv','browser_trust','archive_setup','accounts','arylic','books','catalog_model','catalog_services','autoart','covers','devices','downloads','favorites',
        'filemanager','intake','meter','mounts','owner_io','owner_service','playlists','releases',
        'safe_import','shared_queue','sonic','sources','storage','storage_cleanup')]
    scenes = ('retro','fluid','mandala','analog','galaxy')
    names += ['server/scenes/'+s+'.jpg' for s in scenes]
    names += ['server/scenes/circle.png','server/scenes/needles.png']
    names += ['dist/art/'+s+'.jpg' for s in ('spectrum',*scenes)]
    files = {}
    names += ['server/api_v1.py','docs/api-v1/openapi.json','scripts/api_client.py','scripts/setup_transmission.py','docs/screenshots/ha.png','docs/screenshots/storage.png']
    names += ['docs/HA.'+lang+'.md' for lang in ('en','pl','ru','uk')]
    for name in sorted(names):
        source = ROOT / name
        if source.is_symlink() or not source.is_file():
            raise ValueError('Missing or unsafe source: ' + name)
        files[name] = source.read_bytes()
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    archive = output / (top + '.tar.gz')
    with archive.open('xb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as gz, tarfile.open(fileobj=gz, mode='w') as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(top + '/' + name)
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, BytesIO(data))
    with tarfile.open(archive) as tar:
        assert {m.name.removeprefix(top + '/'): tar.extractfile(m).read() for m in tar.getmembers()} == files
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_name(archive.name + '.sha256').write_text(digest + '  ' + archive.name + '\n')
    print(f'{archive.name}: {len(files)} source files; SHA-256 {digest}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    build(parser.parse_args().output)
