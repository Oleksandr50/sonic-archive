"""Keep the four offline help pages in sync with the shipped Markdown guides."""
from pathlib import Path
import argparse
import json
import re

ROOT = Path(__file__).resolve().parents[1]

def generate():
    guides = {}
    for lang in ('en', 'pl', 'ru', 'uk'):
        text = (ROOT / f'docs/GUIDE.{lang}.md').read_text(encoding='utf-8').strip()
        head, *parts = text.split('\n\n## ')
        title, intro = head.split('\n\n')
        sections = [p.split('\n\n') for p in parts]
        if not title.startswith('# ') or len(parts) < 10 or any(len(p) != 2 for p in sections):
            raise ValueError(f'Invalid Markdown structure: {lang}')
        guides[lang] = dict(title=title[2:], intro=intro, sections=sections)
    if len({len(v['sections']) for v in guides.values()}) != 1:
        raise ValueError('Help section count differs by language')
    return 'window.sonicHelp = ' + json.dumps(guides, ensure_ascii=False) + ';\n'

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = ROOT / 'dist/translations.js'
    old = path.read_text(encoding='utf-8')
    keep = [line for line in old.split('\n') if not re.match(r'^window\.sonicHelp\s*=', line)]
    updated = '\n'.join(keep).rstrip() + '\n' + generate()
    if args.check:
        if old != updated:
            raise SystemExit('Run python3 scripts/sync_help.py to update the bundled help')
    elif updated != old:
        path.write_text(updated, encoding='utf-8')
