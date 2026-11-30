"""Offline navigation, published reference paths and prediction/CLI documentation contracts."""
import argparse
from functools import lru_cache
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / 'Sources/iProteinStudio/Resources/pipeline/mcp'
PROFILES = BRIDGE.parent / 'scripts/prediction_profiles.json'
LINK = re.compile(r'''\]\((?:<([^>]+)>|([^\s)]+))(?:\s+"[^"]*")?\)|<(?:img|a)\b[^>]*?\b(?:src|href)=["']([^"']+)''', re.I)
FENCE = re.compile(r'^`{3,}[^\n]*\n.*?^`{3,}[ \t]*$', re.M | re.S)


def guides():
    files = set(ROOT.glob('*.md'))
    for directory in ('docs', 'Validation', 'benchmarks', '.claude/skills',
                      'Sources/iProteinStudio/Resources/examples'):
        files.update((ROOT / directory).rglob('*.md'))
    return sorted(files | set(BRIDGE.rglob('*.md')))


@lru_cache(maxsize=None)
def headings(path):
    text = FENCE.sub('', path.read_text())
    found = set(re.findall(r'<a\s+(?:id|name)="([^"]+)"', text))
    for title in re.findall(r'^#{1,6}\s+(.+)$', text, re.M):
        title = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', title)
        slug = re.sub(r'[^\w -]', '', title.strip().lower()).replace(' ', '-')
        suffix = 0
        unique = slug
        while unique in found:
            suffix += 1
            unique = f'{slug}-{suffix}'
        found.add(unique)
    return found


def audit(require_tags=False):
    errors, count, pins = [], 0, set()
    for source in guides():
        for match in LINK.finditer(FENCE.sub('', source.read_text())):
            url = next(x for x in match.groups() if x is not None)
            parsed = urlsplit(url)
            path = unquote(parsed.path)
            if parsed.netloc.lower() == 'github.com' and path.startswith('/t-j-fryer/iProteinStudio/'):
                refpath = re.fullmatch(r'/t-j-fryer/iProteinStudio/(?:blob|tree)/([^/]+)/(.+)', path)
                if not refpath:
                    continue
                ref, path = refpath.groups()
                if ref != 'main':
                    pins.add((ref, path))
                    continue
                target = ROOT / path
            elif parsed.scheme or parsed.netloc:
                continue
            else:
                target = (source.parent / path).resolve() if path else source
            count += 1
            if not target.is_relative_to(ROOT) or not target.exists():
                errors.append(f'{source.relative_to(ROOT)} → {url}')
            elif parsed.fragment and target.suffix.lower() == '.md' and unquote(parsed.fragment) not in headings(target):
                errors.append(f'{source.relative_to(ROOT)} → {url} (heading)')
    for ref, path in sorted(pins):
        if not require_tags and subprocess.run(['git','rev-parse','--verify','--quiet',ref], cwd=ROOT, stdout=subprocess.DEVNULL).returncode:
            continue  # A shallow CI checkout may omit historical tags.
        if subprocess.run(['git','cat-file','-e',f'{ref}:{path}'], cwd=ROOT, stderr=subprocess.DEVNULL).returncode:
            errors.append(f'{ref}:{path}')
    if errors:
        raise SystemExit('Broken documentation links:\n' + '\n'.join(errors))
    print(f'{count} links across {len(guides())} guides; {len(pins)} pinned paths.')


def check_reference_tables():
    controls = json.loads(PROFILES.read_text())
    rows = re.findall(r'^\| `([\w.-]+)` \| (\d+) \| (\d+) \| (\d+) \|$', (ROOT/'docs/PREDICTION_PROFILES.md').read_text(), re.M)
    assert {engine:tuple(map(int, values)) for engine,*values in rows} == {
        engine:tuple(settings[key] for key in ('msa_depth','diffusion_steps','recycles'))
        for engine,settings in controls.items()}
    subprocess.run([sys.executable, 'tools/build_cli_reference.py', '--check'], cwd=ROOT, check=True)
    reference = (ROOT/'docs/reference/CLI_REFERENCE.md').read_text()
    for command in re.findall(r'(?:^"\$studio" |\bstudioctl )([a-z][\w-]*)', (ROOT/'docs/CLI.md').read_text(), re.M):
        assert f'\n## {command}\n' in reference, command


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-tags', action='store_true')
    audit(parser.parse_args().require_tags)
    check_reference_tables()
