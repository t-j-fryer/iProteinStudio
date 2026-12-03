#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="${1:-${ROOT}/build/iProteinStudio.app}"
BUNDLE="${APP}/Contents/Resources/iProteinStudioResources"

fail() { echo "FAIL: $*" >&2; exit 1; }

[[ -d "${APP}" ]] || fail "packaged app does not exist: ${APP}"
cmp -s "${ROOT}/LICENSE" "${APP}/Contents/Resources/LICENSE" \
  || fail "bundled Studio source licence differs from the release source"
[[ -d "${BUNDLE}" ]] \
  || fail "SwiftPM resource payload is missing from Contents/Resources"
for artwork in terra-loop branching-possibilities hunter-trajectories nise backbone predict-object design-object; do
  cmp -s "${BUNDLE}/Brand/${artwork}.png" "${ROOT}/Sources/iProteinStudio/Resources/Brand/${artwork}.png" \
    || fail "brand artwork missing or stale: ${artwork}"
done
cmp -s "${APP}/Contents/Resources/AppIcon.icns" "${ROOT}/Sources/iProteinStudio/Resources/Brand/AppIcon.icns" \
  || fail "app icon missing or stale"
/usr/bin/python3 - "${ROOT}" "${BUNDLE}" <<'PYMOLART'
import hashlib,json,sys
from pathlib import Path
root,bundle=map(Path,sys.argv[1:]);source=root/'Sources/iProteinStudio/Resources/web'
for name in ('py2dmol/viewer.html','py2dmol/studio-molart.js','molart/molart.js','molart/UPSTREAM.json','molart/UPSTREAM.md','molart/LICENSE-Molart.txt','molart/LICENSE-Three.txt'):
    assert (bundle/'web'/name).is_file(), 'Missing Molart asset: '+name
    assert (bundle/'web'/name).read_bytes()==(source/name).read_bytes(), 'Stale Molart asset: '+name
manifest=json.loads((source/'molart/UPSTREAM.json').read_text())
assert hashlib.sha256((source/'molart/molart.js').read_bytes()).hexdigest()==manifest['bundle_sha256']
assert hashlib.sha256((root/'tools/molart/entry.ts').read_bytes()).hexdigest()==manifest['adapter_sha256']
assert hashlib.sha256((root/'tools/molart/build.mjs').read_bytes()).hexdigest()==manifest['build_script_sha256']
print('PASS offline Molart bundle, licences, host and source-adapter identities')
PYMOLART
[[ -s "${BUNDLE}/pipeline/PIPELINE_VERSION" ]] \
  || fail "SwiftPM resource bundle is missing its pipeline sentinel"
for resource in WORKFLOW_RELEASE.json scripts/workflow_release.py scripts/esmfold2_predict.py scripts/rfd4/metal.py scripts/rfd4/triangle_metal.py scripts/rfd4/antifold.py scripts/rfd4/ligand_search.py mcp/schemas/rfd4-v1.json mcp/studioctl.py mcp/iprotein_mcp/terminal.py mcp/iprotein_mcp/submission.py mcp/iprotein_mcp/catalog.py; do
  cmp -s "${BUNDLE}/pipeline/${resource}" "${ROOT}/Sources/iProteinStudio/Resources/pipeline/${resource}" \
    || fail "workflow release resource is missing or stale: ${resource}"
done
/usr/bin/python3 "${BUNDLE}/pipeline/scripts/workflow_release.py" "${BUNDLE}/pipeline" >/dev/null
for resource in viewer.html studio-adapter.js studio-pocket.js; do
  cmp -s "${BUNDLE}/web/py2dmol/${resource}" "${ROOT}/Sources/iProteinStudio/Resources/web/py2dmol/${resource}" \
    || fail "shared structure viewer resource is missing or stale: ${resource}"
done
cmp -s "${BUNDLE}/web/mol/3Dmol-min.js" "${ROOT}/Sources/iProteinStudio/Resources/web/mol/3Dmol-min.js" \
  || fail "surface renderer is missing or stale"
[[ -s "${BUNDLE}/pipeline/scripts/storage_policy.py" ]] \
  || fail "SwiftPM resource bundle is missing the lossless storage policy"
for resource in prediction_profiles.json prediction_profiles.py inference_optimizations.py openfold_mps.py openfold_session.py mpnn_worker.py openfold_positions.py prediction_resume.py resident_predictor.py validate_prediction_geometry.py prediction_output_reporting.py laser_sampling.py run_lasermpnn_seeded.py nise/proposal_pipeline.py runtime_package.py runtime_view.py engine_registry.py engine_registry.json engine_adapters.py engine_progress.py progress_bootstrap/sitecustomize.py setup_portable.py runtime_releases.json runtime_assets.json; do
  cmp -s "${BUNDLE}/pipeline/scripts/${resource}" "${ROOT}/Sources/iProteinStudio/Resources/pipeline/scripts/${resource}" \
    || fail "prediction resume resource is missing or differs from source: ${resource}"
done
[[ -s "${BUNDLE}/pipeline/examples/nanobody_scaffolds/sources/3eak_provenance.json" ]] \
  || fail "resource bundle is missing the 3EAK scaffold provenance"
rg -q '^3eak_nbbcii10_fgla' "${BUNDLE}/pipeline/examples/nanobody_scaffolds/catalog.tsv" \
  || fail "resource bundle is missing the 3EAK scaffold catalog entry"
[[ -s "${BUNDLE}/pipeline/scripts/prepare_boltz_template.py" ]] \
  || fail "resource bundle is missing the Boltz target-template normalizer"
for resource in download_verified.py install_components.sh abmpnn_sources.json; do
  [[ -s "${BUNDLE}/pipeline/scripts/${resource}" ]] || fail "missing installer recovery resource: ${resource}"
  cmp -s "${BUNDLE}/pipeline/scripts/${resource}" "${ROOT}/Sources/iProteinStudio/Resources/pipeline/scripts/${resource}" \
    || fail "installer recovery resource differs from the current source: ${resource}"
done

for resource in install_cli.sh bin/studioctl bin/studio-mcp scripts/stage_assets.py; do
  cmp -s "${BUNDLE}/pipeline/${resource}" "${ROOT}/Sources/iProteinStudio/Resources/pipeline/${resource}" \
    || fail "headless installer resource is missing or stale: ${resource}"
done
[[ -s "${BUNDLE}/pipeline/scripts/apple_build_tools.sh" ]] \
  || fail "resource bundle is missing the Apple compiler preflight"
[[ -s "${BUNDLE}/pipeline/scripts/prediction_templates.py" ]] \
  || fail "resource bundle is missing the Predict template adapter"
[[ -s "${BUNDLE}/pipeline/scripts/prepare_intellifold_template.py" ]] \
  || fail "resource bundle is missing the IntelliFold target-template adapter"
[[ -s "${BUNDLE}/pipeline/scripts/intellifold_user_template.py" ]] \
  || fail "resource bundle is missing the IntelliFold local-template policy"
[[ -s "${BUNDLE}/pipeline/scripts/secondary_structure_control.py" ]] \
  || fail "resource bundle is missing the iterative secondary-structure prior helper"
[[ -s "${BUNDLE}/pipeline/scripts/nise/campaign.py" ]] \
  || fail "resource bundle is missing the ligand NISE campaign"
for resource in partial_noising.py search_policy.py contract.py nise_run.py psichic_screen.py psichic_worker.py psichic_contract.py psichic_esm.py psichic_assets.json screening_registry.py; do
  cmp -s "${BUNDLE}/pipeline/scripts/nise/${resource}" "${ROOT}/Sources/iProteinStudio/Resources/pipeline/scripts/nise/${resource}" \
    || fail "NISE sampling resource is missing or differs from source: ${resource}"
done
[[ -s "${BUNDLE}/pipeline/mcp/schemas/nise-v1.json" ]] \
  || fail "resource bundle is missing the ligand NISE request schema"
[[ -s "${BUNDLE}/pipeline/scripts/nise/rfd3_initial.py" ]] \
  || fail "resource bundle is missing the NISE RFdiffusion3 adapter"
[[ -s "${BUNDLE}/rfd3_overlay/scripts/rfd3_resume.py" ]] \
  || fail "resource bundle is missing the audited RFdiffusion3 batch helper"
for resource in ligand_atoms.py atom_geometry.py nesso_worker.py nesso_screen.py nesso_contract.py setup_nesso.py ligand_screening.py \
                nesso_assets/protocol.json nesso_assets/requirements.lock nesso_assets/nesso_mps.patch nesso_assets/LICENSE; do
  [[ -s "${BUNDLE}/pipeline/scripts/nise/${resource}" ]] || fail "missing NESSO resource: ${resource}"
done
# Verify the full bridge/skill/template payload, not only its version sentinel.
/usr/bin/python3 - "${ROOT}/Sources/iProteinStudio/Resources/pipeline" "${BUNDLE}/pipeline" <<'PYRESOURCES'
import hashlib, sys
from pathlib import Path
source, bundle = map(Path, sys.argv[1:])
files = [source/'scripts/results_spatial.py', source/'scripts/results_alignment.py'] + sorted((source/'mcp').rglob('*'))
checked = 0
for path in files:
    if not path.is_file() or '__pycache__' in path.parts or path.suffix == '.pyc': continue
    relative = path.relative_to(source)
    target = bundle/relative
    if not target.is_file() or hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(target.read_bytes()).digest():
        raise SystemExit('FAIL bridge/review resource missing or stale: '+str(relative))
    checked += 1
print('PASS complete packaged bridge/review resource inventory:',checked,'files')
PYRESOURCES
[[ -s "${BUNDLE}/pipeline/mcp/server.py" ]] \
  || fail "resource bundle is missing the MCP server"
[[ "$(tr -d '[:space:]' < "${BUNDLE}/pipeline/mcp/MCP_VERSION")" == "$(tr -d '[:space:]' < "${ROOT}/Sources/iProteinStudio/Resources/pipeline/mcp/MCP_VERSION")" ]] \
  || fail "resource bundle MCP contract differs from the release source"
[[ -s "${BUNDLE}/pipeline/mcp/remote_server.py" ]] \
  || fail "resource bundle is missing the authenticated remote MCP transport"
[[ -s "${BUNDLE}/pipeline/mcp/remote_gateway.py" ]] \
  || fail "resource bundle is missing the remote MCP lifecycle controller"
[[ -s "${BUNDLE}/pipeline/mcp/schemas/prediction-v1.json" ]] \
  || fail "resource bundle is missing the MCP request schemas"
[[ -s "${BUNDLE}/pipeline/mcp/schemas/target-prepare-v1.json" ]] \
  || fail "resource bundle is missing the MCP target-preparation schema"
[[ -s "${BUNDLE}/examples/p53_mdm2/1YCR.pdb" ]] \
  || fail "resource bundle is missing the p53-MDM2 RFdiffusion3 example"
[[ -s "${BUNDLE}/rfd3_overlay/OVERLAY_VERSION" ]] \
  || fail "resource bundle is missing the RFdiffusion3 overlay receipt"
/usr/bin/python3 - "${ROOT}/Sources/iProteinStudio/Resources/rfd3_overlay" "${BUNDLE}/rfd3_overlay" <<'PY'
import hashlib
from pathlib import Path
import sys

for directory in map(Path, sys.argv[1:]):
    receipt = dict(line.split(':', 1) for line in (directory / 'OVERLAY_VERSION').read_text().splitlines()
                   if line and not line.startswith('#'))
    files = sorted(directory.rglob('*.py'), key=lambda path: path.relative_to(directory).as_posix())
    lines = ''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' +
                    path.relative_to(directory).as_posix() + '\n' for path in files)
    actual = hashlib.sha256(lines.encode()).hexdigest()
    if actual != receipt['checksum'].strip() or len(files) != int(receipt['files']):
        raise SystemExit('FAIL RFdiffusion3 overlay receipt is stale: ' + str(directory))
PY
[[ ! -d "${APP}/iProteinStudio_iProteinStudio.bundle" ]] \
  || fail "resource bundle is incorrectly placed at the sealed app root"

rg -q 'bundledResource\("pipeline"\)' "${ROOT}/Sources/iProteinStudio/Core/AppPaths.swift" \
  || fail "AppPaths does not use the packaged-resource resolver"

if strings "${APP}/Contents/MacOS/iProteinStudio" | grep -F "${ROOT}" >/dev/null; then
  fail "packaged executable contains the build machine's absolute repository path"
fi

codesign --verify --deep --strict "${APP}" \
  || fail "packaged app signature is invalid"

[[ -f "${BUNDLE}/pipeline/mcp/iprotein_mcp/gpu_storage.py" ]] || fail "Missing optional GPU storage support diagnostic"

for resource in broker.py plans.py process_tree.py recovery.py; do
  cmp -s "${BUNDLE}/pipeline/mcp/iprotein_mcp/${resource}" "${ROOT}/Sources/iProteinStudio/Resources/pipeline/mcp/iprotein_mcp/${resource}" \
    || fail "job supervision resource is missing or differs from source: ${resource}"
done

echo "PASS packaged SwiftPM resource bundle contract"
