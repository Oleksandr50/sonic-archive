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
    names = ['LICENSE', 'README.md', 'RELEASE_NOTES.md', 'THIRD_PARTY_NOTICES.md',
             'VERSION', 'install.py', 'recover-admin.py', 'run.py',
             'requirements.txt', 'requirements-cast.txt', 'docs/CONFIGURATION.md',
             'migrations/README.md', 'schemas/README.md', 'schemas/users.schema.json']
    names += ['docs/INSTALL.' + lang + '.md' for lang in ('en', 'pl', 'uk', 'ru')]
    names += [p.relative_to(ROOT).as_posix() for folder in ('config', 'dist', 'server')
              for p in (ROOT / folder).iterdir() if p.suffix in ('.py', '.json', '.example', '.js', '.html', '.css')]
    files = {}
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
