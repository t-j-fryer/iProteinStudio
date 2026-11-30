"""Offline navigation, published reference paths and prediction/CLI documentation contracts."""
import argparse
import csv
import hashlib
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
    for directory in ('docs', 'Validation', 'benchmarks', 'examples', '.claude/skills',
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


def check_worked_examples():
    sys.path.insert(0, str(BRIDGE))
    from iprotein_mcp import nise, rfd4
    from iprotein_mcp.common import validate_schema
    examples = ROOT / 'examples'
    for task, schema in [('prediction', 'prediction'), ('minibinder', 'rfd4'),
                         ('nanobody', 'rfd4'), ('small_molecule', 'nise'),
                         ('results_review', 'results-review')]:
        data = json.loads((examples / task / 'request.json').read_text())
        validate_schema(data, json.loads((BRIDGE / 'schemas' / f'{schema}-v1.json').read_text()))
        if schema == 'rfd4':
            model = rfd4.contract()
            settings = model.normalize(data['request'])
            assert model.prediction_budget(settings) == 2
            source = BRIDGE.parent.parent / 'examples/t4_lysozyme' / settings['source']
            residues = {int(line[22:26]) for line in source.read_text().splitlines()
                        if line.startswith('ATOM  ') and line[21] == settings['source_target_chain']}
            assert set(settings['hotspots']) <= residues
        elif schema == 'nise':
            settings = nise.contract().normalize(data['request'])
            assert settings['smiles'] == (BRIDGE.parent.parent/'examples/fluorescein/ligand.smi').read_text().split()[0]
        elif schema == 'prediction':
            fasta = (BRIDGE.parent.parent/'examples/t4_lysozyme/target.fasta').read_text()
            assert data['request']['jobs'][0]['chains'][0]['sequence'] == ''.join(
                line for line in fasta.splitlines() if not line.startswith('>'))
    catalogue = BRIDGE.parent/'examples/nanobody_scaffolds/catalog.tsv'
    guide = (ROOT/'docs/NANOBODY_DESIGN.md').read_text()
    with catalogue.open() as handle:
        for row in csv.DictReader(handle, delimiter='\t'):
            source = f"{row['pdb_id']} chain {row['source_chain']}" if row['pdb_id'] else 'BoltzGen framework'
            cells = [row['display_name'], source] + [row[f'cdr{i}_range_1based'] for i in (1,2,3)]
            assert ('| ' + ' | '.join(cells) + ' |') in guide
    version = (BRIDGE.parent/'PIPELINE_VERSION').read_text()
    expected = hashlib.sha256((BRIDGE.parent/'nanohunter_run.sh').read_bytes()).hexdigest()
    assert f'runner_sha256: {expected}' in version
    generation = json.loads((BRIDGE.parent/'WORKFLOW_RELEASE.json').read_text())['generation']
    assert f'workflow_generation: {generation}' in version
    print('Five worked requests, two RFD4 budgets, framework catalogue and runner identity verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-tags', action='store_true')
    audit(parser.parse_args().require_tags)
    check_reference_tables()
    check_worked_examples()
