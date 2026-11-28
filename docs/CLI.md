# Run iProteinStudio from the command line

Install and run workflows in Terminal or over SSH. The installed `studioctl`
uses the same validated requests, shared queue and saved results as the app.
It runs locally without an app session or a connected MCP client.
[Headless installation](HEADLESS_INSTALL.md)

## Start with the installed CLI

From the extracted source archive or checkout, install only the components you
want. The example below uses Boltz-2 and the bundled T4 lysozyme sequence.

```bash
bash install.sh --with-boltz
studio="$HOME/.iproteinstudio/bin/studioctl"
"$studio" doctor
"$studio" detect
"$studio" project-create demo
"$studio" guide prediction

sequence=$(awk '!/^>/ { printf "%s", $0 }' Sources/iProteinStudio/Resources/examples/t4_lysozyme/target.fasta)
cat > t4-prediction.json <<EOF
{
  "project": "demo",
  "request": {
    "predictors": ["boltz"],
    "jobs": [{"name": "t4-lysozyme", "chains": [
      {"id": "A", "kind": "protein", "sequence": "$sequence", "msa": "empty"}
    ]}],
    "num_seeds": 1,
    "diffusion_samples": 1,
    "max_parallel": 1,
    "batch_size": 1,
    "offline_only": true
  }
}
EOF
"$studio" plan-prediction t4-prediction.json > t4-plan.json
cat t4-plan.json
```

Review the returned settings, `id`, and `sha256`. Replace the placeholders
below with those exact values and then the job ID returned by `start`.

```bash
"$studio" start PLAN_ID PLAN_SHA256
"$studio" wait JOB_ID --timeout 30
"$studio" job-status JOB_ID
"$studio" runs --project demo
```

The example uses single-sequence prediction. Change the request to choose an
alignment before planning if the workflow needs one. An unavailable required
engine or input produces an error. Supported resumes use the saved job ID and
its original runtime and inputs.

### Command map

| Action | Installed commands |
| --- | --- |
| Plan prediction or prepare a target | `plan-prediction`, `plan-target` |
| Plan Protein Hunter, RFD3, or RFD4 | `plan-iterative`, `plan-rfd3-denovo`, `plan-rfd3-partial`, `plan-rfd3-motif`, `plan-rfd4` |
| Plan ligand NISE or the catalog motif benchmark | `plan-nise`, `plan-motif-beta` |
| Inspect or plan a recipe and engine batch | `recipe-inspect`, `plan-recipe`, `plan-engine-batch` |
| Inspect predicted memory and manage jobs | `memory-estimate`, `start`, `jobs`, `job-status`, `job-log`, `wait`, `cancel`, `resume` |
| Review scores, filters, and saved poses | `list-candidates`, `review-results`, `backbone-progression`, `compare-structures`, `plan-spatial-review` |
| Save portable outputs | `export-results`, `export-run-record`, `export-viewer-script` |

Named request commands accept a JSON file or `-` for JSON on standard input.
For full request schemas, run `studioctl tools --profile run` and locate the
underlying tool. `studioctl call TOOL request.json --profile run` also invokes
any supported run tool locally. For example, use
`studioctl call results_overview overview.json` with
`{"run_id":"PROJECT/WORKFLOW_FOLDER/RUN"}` to read the saved result groups.
Then use `list-candidates` to obtain exact artifact IDs and a snapshot digest
for review, comparison and export. These exports return a local ZIP path.

To search from an existing RFD3 or X-token result, inspect its saved complex,
then use `plan-rfd4` with one `starting_structures` file per family and
`search` set to `greedy` or `beam`. Set the exact chain roles, predictor,
ranking metric, and search budget as described in the RFD4 request reference.
Generation and search use separate plans. Interactive picking, charts and
viewer gestures are app controls. Their saved inputs and computed results have
CLI equivalents where the command map lists them.
[RFD4 requests](RFD4.md) · [Result review examples](RESULTS_REVIEW.md)

Throughout, `$ROOT` is the managed installation:

```bash
export ROOT="$HOME/.iproteinstudio"        # created by Setup or install.sh
export NANOHUNTER_ROOT="$ROOT"             # the pipeline reads this
```

Portable runtimes live in versioned `$ROOT/components/` directories. Compatibility
links under `$ROOT/venvs/`, `$ROOT/src/` and `$ROOT/rfd3/` resolve the selected
versions; weights live under `$ROOT/models/`. Jobs retain exact runtime and code
bindings for resume. The managed control Python below is installed by Setup;
normal use does not depend on Apple's `/usr/bin/python3` or developer tools.

## AI agents: Model Context Protocol

For first use, examples and the portable operating skill, start with
[AI assistants](AI_ASSISTANTS.md). This section documents the underlying
configuration and execution contracts.

iProteinStudio ships one dependency-free MCP implementation with three
least-privilege profiles. Codex and Claude Code use the same server and schemas;
only their configuration file formats differ.

| Profile | Intended access |
|---|---|
| `read` | Installed engines, projects, runs, manifests, bounded logs and normalized result tables |
| `run` | Content-addressed input import, target inspection, immutable preflight plans, scientific jobs, cancellation and resume |
| `admin` | Engine installation/repair and verified storage maintenance; disabled by default |

Install with Setup or the headless installer to stage the bridge at `$ROOT/mcp/`.

End users do not need these commands. The workspace toolbar's **AI** button and
**Settings → AI assistants** install/remove user-level Codex and Claude Desktop
registration after the user chooses `read` or `read + run`. The configuration
utility remains the reproducible automation and troubleshooting route.

```bash
# Preview both changes first.
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/configure.py" \
  --client both --scope project --project-root /path/to/trusted/project

# Apply after review.
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/configure.py" \
  --client both --scope project --project-root /path/to/trusted/project --write
```

The normal configuration advertises `read` and `run`. Administration requires
both an explicit profile and an environment opt-in:

```bash
IPROTEINSTUDIO_ENABLE_ADMIN_MCP=1 \
  "$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/configure.py" \
  --client codex --scope project --project-root /path/to/trusted/project \
  --profiles read,run,admin --write
```

The configuration writer preserves unrelated Codex TOML and Claude MCP entries.
It writes resolved paths only into the user's generated configuration; no
machine-specific path is part of shipped source.

### Execution contract

Long tool calls do not hold an MCP request open. A workflow uses:

1. Call `workflow_guide` for the intended workflow. This returns Studio's
   model-routing rules, defaults, smoke-test policy and common scientific traps
   inside the protocol, so the advice is identical in Codex, Claude Code and
   desktop clients.
2. Call `prediction_plan`, `target_prepare_plan`, `iterative_design_plan`, `nise_plan`, or one of
   `rfd4_plan`, `motif_beta_plan`, or the three mode-specific RFD3 plan tools.
3. Review the normalized request, exact command preview, input/script hashes and
   output location.
4. Pass both returned `plan_id` and `plan_sha256` to `job_start`.
5. Poll with `job_status` or the bounded `job_wait`; use `job_resume` after an
   interruption.
6. Call `results_overview` to recover scientific parentage and saved verdicts,
   then use `results_query` only when raw table columns or a numeric
   distribution are needed.

For any new target/settings combination, first complete a 1–5-backbone
end-to-end smoke campaign with the same sequence designer and predictors. A
failed job returns the actionable message plus `pipeline_log_tail` and
`worker_log_tail`; `run_status` also returns the newest RFdiffusion3 stage logs.
Read those fields before changing scientific parameters, and do not ask the user
for arbitrary folder access to diagnose a managed run.

Plans are immutable. `job_start` recalculates the plan digest and verifies the
recorded code snapshot and runtime bindings before launching. An app update does
not silently replace a queued job's scientific code. Missing or altered pinned
files fail verification; resume preserves the original plan.

Each MCP client has its own local stdio server process, but every scientific or
administration worker uses `$ROOT/agent/execution.lock`. Codex, Claude and the
direct `studioctl.py` route therefore cannot launch overlapping Apple-GPU jobs.
The lock serializes jobs conservatively; scheduling *within* an iterative or
RFD3 verification campaign remains the validated resident/cycle-wave policy of
the underlying runner.

The native GUI submits through the same broker and execution lock. GUI, CLI and
MCP requests can be queued together; scientific execution remains serialized.
The Activity view and `studioctl.py jobs` show the shared registry.

The detached worker, plan, status, logs and audit records live under
`$ROOT/agent/`. Closing the MCP client does not stop the job. Cancellation sends
SIGTERM to the worker process group, not just its immediate model process.

### Scientific tools

- `target_inspect` uses the same exact target/RFD3 atom vocabulary as the GUI.
- `prediction_plan` preserves per-chain `auto`, `empty`, or exact imported MSA
  policy and never silently converts an alignment failure to single-sequence.
- `iterative_design_plan` accepts only an allowlisted scientific argument set.
  Studio supplies output paths, snapshots, `--resume`, memory policy, and the
  measured resident/cycle-wave scheduler. Optional `target_template_path`
  accepts PDB/CIF/mmCIF and `target_template_mode` is `guide`. Guide mode
  supports Boltz-2, Protenix v2, and IntelliFold v2 Flash/full. The broker
  stages the imported structure before launch and never templates binder A or
  independent validation predictions.
- `rfd3_denovo_plan`, `rfd3_partial_diffusion_plan`, and
  `rfd3_motif_scaffolding_plan` are separate so their incompatible semantics
  cannot be mixed. Partial diffusion constrains `partial_t` to 0.1–15 Å and
  removes de-novo origin overrides. Motif scaffolding requires a non-empty atom
  selection for every source motif residue.
- Protein de-novo campaigns default to SolubleMPNN, not LASErMPNN or
  LigandMPNN. Clients should omit `contig`; Studio derives the pinned adapter's
  binder-first comma-delimited form from the binder-length bin and normalized
  target chains. Every candidate is sequence-designed and independently
  predicted before ranking; RFdiffusion3 internal scores are not a prefilter.
- `results_overview` mirrors the native result hierarchy. Iterative results are
  run → ordered cycle → design/complex-reprediction/binder-alone artifacts;
  its trajectory contains only design-stage cycles and records the GUI's
  target-chain Cα alignment contract. RFdiffusion3 results are generated
  backbone → MPNN derivative → complex/binder-alone validation. Saved hits
  belong to checked cycles or derivatives, never automatically to the parent.
  Returned structure paths are verified relative to the managed run.
- `results_query` follows the overview when an agent needs a recognized raw
  table, hit-only rows, or a bounded numeric distribution. It does not invent
  missing metrics.

There is deliberately no arbitrary shell, Python, executable, environment,
RFD3-YAML, file deletion, or raw engine-argument tool. External inputs are
copied into checksum-addressed managed storage. Additional import roots must be
added explicitly to `$ROOT/agent/policy.json`.

The same implementation has a direct JSON CLI for diagnostics and automation:

```bash
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" doctor
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" detect
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" projects
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" runs --project my-project
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" jobs
```

`doctor` is offline and checks that all three privilege profiles and every
versioned request schema can load. `detect` then checks the managed engines.

### ChatGPT, remote clients and phone delegation

ChatGPT cannot start the laptop's local stdio server from OpenAI's infrastructure.
iProteinStudio therefore ships a separate opt-in Streamable-HTTP boundary. The
AI settings screen can start or stop it; the gateway remains loopback-only,
capability-authenticated, limited to `read` or `run`, and keeps the Mac awake
while active. It never exposes administration.

That local listener is not a public endpoint. A trusted HTTPS tunnel or hosted
relay must forward its port before ChatGPT can connect. Enter the resulting
public HTTPS base in the app to copy a complete capability-bearing MCP URL, then
add that URL in ChatGPT using the documented custom-app flow. Treat the URL like
a password: its path is the credential and may otherwise leak through proxy
access logs. Stopping the gateway revokes the live listener; rotating its token
invalidates the old URL.

Starting the gateway also rotates its capability URL, including when switching
from read-only to run access. An old read-only URL can never silently gain write
privileges.

The application intentionally does not choose, install or authorize a tunnel
provider. That action changes external network state and needs a separate user
choice. A future hosted Studio relay could remove this last infrastructure step
while retaining account authentication and revocation.

---

## Install

From a checkout or extracted GitHub source archive, `bash install.sh --base`
stages the complete resources and installs the standard engines without opening
the app. `--stage-only` installs just CLI/MCP and assets; `--with-*` selects engines.
Use `--root` for a custom managed directory. See [headless installation](HEADLESS_INSTALL.md)
for verification and source/app-bundle routes. The installed `bin/studioctl` and
`bin/studio-mcp` launchers select their own managed root and pinned control Python.
`studioctl project-create NAME` creates a project without app preferences.

The default route downloads checksum-verified portable packages from GitHub
Releases, then separate model assets from their providers. It requires no Xcode,
Command Line Tools, Git, Homebrew or system Python. Start with `--detect`.
The [runtime guide](PORTABLE_RUNTIME_IMPLEMENTATION.md) records platform minimums,
activation recovery and exact-runtime preservation. These are minimum macOS
versions, not exact-version requirements.

```bash
# Everything
bash "$ROOT/setup_pipeline.sh" --all

# Or pick engines individually
bash "$ROOT/setup_pipeline.sh" --with-boltz --with-intellifold --with-rfd3

# Add only optional checkpoints to their shared runtimes
bash "$ROOT/setup_pipeline.sh" --with-boltz-affinity \
  --with-intellifold-full --with-protenix-mini

# Add the experimental, design-only protein-epitope checkpoint
bash "$ROOT/setup_pipeline.sh" --with-protenix-constraint

# What is present
bash "$ROOT/setup_pipeline.sh" --detect

# List every supported component and its scope
bash "$ROOT/setup_pipeline.sh" --help

# Consolidate only checksum-verified duplicate managed assets
bash "$ROOT/setup_pipeline.sh" --minimize-storage
```

AlphaFold 3 and `intellifold-jax` are retired. Setup and run entry points reject
their old flags explicitly; IntelliFold's supported backend is PyTorch/Metal.

### Apple compiler setup errors

This section applies only to the explicit developer source-build route:
`IPROTEINSTUDIO_BUILD_FROM_SOURCE=1 bash "$ROOT/setup_pipeline.sh" …`.
Portable installation does not compile dependencies and does not request Apple
Tools. Do not enable source builds to repair a normal download failure.

Source builds compile, link and execute a C++ preflight through `xcrun` and the
selected macOS SDK. A missing `cmath` usually indicates mismatched compiler/SDK
headers. Select a compatible developer toolchain, retain the setup log, and use
Apple's [Command Line Tools guidance](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools).
Studio does not change the system's global Xcode selection. Legacy
`--link-existing`, `--link-rfd3` and `--materialise` options remain migration tools,
not the normal installation path.

### Engine installation details

`--with-boltz` installs structure prediction without the optional affinity
checkpoint. `--with-intellifold` installs v2 Flash without full v2.
`--with-protenix-v2` and `--with-protenix-mini` independently add those
checkpoints over one shared Protenix runtime; the legacy `--with-protenix`
selects both.
`--with-protenix-constraint` is deliberately separate: it creates
`venvs/NanoHunter_protenix_constraint`, `src/ProtenixConstraint` and
`models/protenix_constraint`, downloads and SHA-256 verifies
`protenix_base_constraint_v0.5.0.pt`, and writes an install receipt recording the
pinned source, patch, dependencies, checkpoint and native-MPS/no-fallback policy.
It does not install ESM weights. `--all` includes both Protenix components.

Setup is serialized by `$ROOT/.install.lock`: a second app copy or CLI setup
fails before changing an environment, while a lock whose recorded process no
longer exists is recovered automatically. The installer keeps macOS awake.
Every managed checkpoint transfer, including IntelliFold and OpenFold, retains a
resumable `.part` and goes through the same timeout-aware SHA-256 verifier. No
final checkpoint is exposed before its pinned digest passes. GUI installs write complete logs under
`$ROOT/logs/installer/`; the Engines screen can reveal the current log. Detection
distinguishes an absent component from an incomplete install or broken link, and
reports a runtime-contract update where a component has a comprehensive receipt.

Portable archives contain pinned Python, resolved dependencies, native libraries,
validated upstream patches, notices and receipts. Setup verifies archive hashes,
checks platform requirements and stages each version under
`$ROOT/components/<engine>/versions/` before activation. Interrupted activation
is recoverable, and previous versions are retained. Model files remain separate,
verified downloads. The runtime catalog is shipped with the app; Studio never
selects arbitrary newer dependency versions during installation.

The explicit developer source-build route uses pinned toolchains and managed
caches. See the runtime guide for package construction and qualification. Storage
maintenance removes only verified duplicates; unknown or modified files remain.

Before a GUI install starts, Studio shows the aggregate approximate installed
footprint and requires that amount plus a 3 GB operating-system/temporary-file
reserve. Cancel waits for the installer process tree—not merely its parent
shell—to stop before setup controls become available again.

**The install path must not contain a space.** A Python console script carries an
absolute shebang and the kernel splits it on whitespace, so a venv under
`~/Library/Application Support/…` produces `bad interpreter`. The installer
refuses such a path.

---

## Predict a batch of sequences

Two steps: turn sequences into jobs, then fold them.

```bash
# Sequences -> jobs. Modes: monomer | shared | paired
"$ROOT/venvs/NanoHunter_boltz/bin/python" "$ROOT/rfd3_scripts/parse_sequences.py" \
  designs.fasta --mode shared --partner "$TARGET_SEQUENCE" \
  --binder-msa empty --partner-msa auto > jobs.json
```

`--binder-msa empty` is the right choice for anything designed: a de-novo binder
has no homologues, so an alignment costs a server round trip and adds nothing.

```jsonc
// config.json
{
  "root": "…/.iproteinstudio",
  "output": "…/my_batch",
  "predictors": ["boltz"],           // boltz | protenix-v2 | protenix-mini | intellifold | openfold-3-mlx
  "intellifold_model": "v2-flash",  // v2-flash | v2; IntelliFold PyTorch/Metal
  "use_potentials": false,
  "affinity": false,                 // Boltz only, small molecules only
  "max_parallel": 0,                 // 0 = the measured optimum per engine
  "batch_size": 0,
  "msa": {
    "cache_dir": "…/.iproteinstudio/msa_cache",
    "index_roots": ["…/.iproteinstudio/msa_cache", "…/.iproteinstudio/projects"],
    "allow_server": true             // false = fail rather than fetch
  },
  "jobs": [ /* from parse_sequences.py */ ]
}
```

```bash
"$ROOT/venvs/NanoHunter_boltz/bin/python" "$ROOT/rfd3_scripts/predict_batch.py" \
  --config config.json
```

Results land as `predictions.csv`, `run_summary.json` and per-engine folders.

Predict also accepts an optional `template` object with `path`, `chains` (query
protein IDs) and `mode: "guide"`. Boltz-2, IntelliFold and Protenix v2 support it.
The native picker is available in Quick and Advanced views. See
[structure templates in Predict](PREDICTION_TEMPLATES.md) for chain selection,
engine limits, saved artifacts and recovery.

Every alignment on the machine is indexed by the sequence it describes, so a
target aligned once during a design campaign is never aligned again. A Protenix
prediction uses upstream `protenix msa` on a cache miss; other selections use
Boltz's ColabFold client. Neither route needs local genetic databases, and a
failed requested search stops rather than degrading to single-sequence mode.

New GUI batches are stored under
`projects/<slug>/prediction_runs/prediction-<timestamp>/`; the older single
`predictions/` directory is still discovered by run history.

---

## Iterative design

The native Protein Hunter form supports a [design-engine checklist](PROTEIN_HUNTER_ENGINES.md).
Its trajectory count applies to **each** selected engine. Studio saves separate
single-engine campaigns and queues them as one resumable batch. The individual
CLI commands below retain one `--predictor` each.

The design tabs drive `nanohunter_run.sh`. The app prints the exact command it
used into both the live log and the campaign's durable `studio.log`. It also
writes `studio_run.json` beside the output; Activity uses that exact manifest
for Resume rather than rebuilding settings from the current form. New version-2
manifests keep applicable form settings under `request` and the full restoration
state under `savedFormState`. Nanobody scaffold/CDR settings and retired beta
controls therefore do not appear in a minibinder's applicable request. The
`metadataNote` explains this distinction; recorded arguments, environment and
pipeline snapshot define actual execution. Older version-1 manifests still load,
and historical run files are not rewritten by this update. A minimal example:

```bash
"$ROOT/nanohunter_run.sh" \
  --workflow protein --predictor boltz --sequence-designer solublempnn \
  --template-yaml my_target.yaml --run-name my_campaign \
  --target-template known_target_fold.cif --target-template-mode guide \
  --num-runs 20 --num-opt-cycles 5 \
  --iptm-threshold 0.7 \
  --model v2-flash \
  --random-binder --binder-min-len 60 --binder-max-len 120 \
  --post-predictor intellifold --post-mode final-iptm --post-iptm-threshold 0.7 \
  --target-msa-mode auto --target-msa-generator auto --require-target-msa \
  --max-parallel auto --throughput-profile auto --resume
```

Flags worth knowing:

| Flag | Why |
|---|---|
| `--require-target-msa` | an unreachable MSA server otherwise degrades the run to single-sequence silently |
| `--throughput-profile auto` | uses a measured per-machine schedule, and *rejects* one from a different Mac |
| `--resume` | idempotent; reuses completed cycles after an interruption |
| `--design-scheduler cycle-wave` | one directory predictor process per cycle for supported iterative engines |
| `--design-scheduler resident` | one live model across cycles; requires `--max-parallel 1 --wave-batch-size all` |
| `--iptm-threshold 0.7` | defines campaign hits; Studio uses the same value to gate optional checking |
| `--post-mode final-iptm` | independently checks only final-cycle designs that passed the gate; `final` checks every final design |
| `--post-mode iptm` | checks every passing optimized checkpoint from cycle 01 onward; use `all` instead of `iptm` to disable the threshold gate |
| `--post-include-cycle00` | advanced CLI diagnostic opt-in for also checking the unoptimized seed; Studio never emits it |
| `--model v2-flash` | choose `v2-flash` or the larger full `v2` IntelliFold model; omit when IntelliFold is not used |
| `--target-template PATH` | guide target protein chains from an immutable PDB/CIF copy during design cycles; binder and validation refolds remain untemplated |
| `--target-template-mode guide` | ordinary template conditioning; supported by Boltz-2, Protenix v2, and IntelliFold v2 Flash/full |
| `--negative-helix-constant 0..1` | initialization-only helix-kill strength; 0 disables it, 0.5 is moderate, 1 is maximum |
| `--helix-kill` | legacy enable flag, using strength 0.5 unless specified |

Helix kill downweights helix-favoring composition and i→i+4 recurrence only in
the initial sequence. Later MPNN cycles use normal sampling. The original sampler,
mask policy and seed receipts are preserved; predicted secondary structure is
measured from coordinates. Beta/mixed priors, sustained bias, inspection refinement,
loop-kill and global MPNN composition-bias flags are retired and rejected. Historical
run outputs and journals remain readable. Saved app configurations using retired
controls require the explicit migration action shown in the form.

MCP monomer tests use `monomer_control_benchmark: true`, an unconditioned chain A
with empty MSA, and the recorded run scheduler. Calibration and model defaults
remain engine-specific; compare strengths within each engine.

### Experimental Protenix Constraint pocket proposals

Install the separate component above, select target residues in the same chain
notation used by the GUI, and choose the dedicated design engine:

```yaml
nanohunter:
  target_epitope_residues: [B34, B35]
  protenix_pocket_max_distance: 8.0
sequences:
  - protein: {id: A, sequence: GGGGGGGGGG, msa: empty}
  - protein: {id: B, sequence: HIKLMNPQRSTVWY, msa: target.a3m}
version: 1
```

```bash
"$ROOT/nanohunter_run.sh" \
  --workflow protein --predictor protenix-constraint-v0.5 \
  --sequence-designer solublempnn --template-yaml constraint_target.yaml \
  --run-name constraint_campaign --num-runs 20 --num-opt-cycles 5 \
  --target-msa-mode auto --target-msa-generator auto --require-target-msa \
  --post-predictor boltz --post-mode final-iptm --resume
```

This route is protein-only and proposal-only. The adapter strict-loads the
official v0.5 constraint checkpoint with ESM disabled, asserts native MPS, and
uses the validated upstream 10 recycle × 200 sampling-step profile. The 8 Å
value is a learned protein-token-centre (Cα) pocket prior, not the nearest-heavy-
atom cutoff used to describe a physical contact. It is not interchangeable with
Studio's 6 Å Boltz contact setting. The initial paired acceptance produced only
weak alternative-pocket steering, so the engine remains explicitly experimental
and cannot be selected as a post-predictor. Re-fold final designs with an
independent unconstrained engine and inspect the resulting interface geometry.

The managed patch also recognizes the exactly absent substructure channel used
by pocket-only jobs. Upstream otherwise expands that zero feature into N²
Transformer tokens and N⁴ attention memory. Studio evaluates the single
checkpoint-defined zero-token value and broadcasts it; nonzero substructure
constraints retain the upstream path. The official checkpoint's explicit and
shortcut paths agree within 1e-6 on native-MPS validation cases. Setup hashes
this patch into the install receipt and marks older runtimes as needing repair;
valid weights are kept.

To target specific atoms of a small molecule, get the names Boltz will use —
**they change when the affinity head is on**, because it standardises the SMILES
first:

```bash
"$ROOT/venvs/NanoHunter_boltz/bin/python" "$ROOT/rfd3_scripts/boltz_ligand_atoms.py" \
  'O=C(NCCO)c1ccc…' 1        # 1 = affinity head on
```

then write them into the template as a `pocket` constraint and run with
`--boltz-use-potentials` — without potentials a forced constraint barely steers.

Protein hotspot residues use the same high-level `nanohunter.target_epitope_residues`
field for every binder type. `boltz_contact_mode: auto` resolves to a pocket plus
CDR3-centre contact for nanobodies, and to the generic binder-pocket restraint
for mini-binders and peptides when Boltz is selected. Protenix Constraint v0.5
maps the same residues to its separate learned pocket prior. Other engines design
against the full target: Studio keeps entered hotspots visible but dormant, and
the CLI rejects any request that would silently claim to apply an unsupported
restraint.

---

Target templates are deliberately narrower than generic predictor input. Guide
mode maps only target chains (B/C/...) from the supplied PDB/CIF; chain A, the
designed binder, receives no template. Boltz's upstream strong coordinate
potential is intentionally unavailable because two Apple-GPU acceptance runs
reproducibly generated broken target peptide geometry. Studio
rejects Protenix Mini/Constraint, ligand campaigns, missing files,
and incompatible modes instead of silently ignoring the request. OpenFold-3 is
not part of iterative design. Every accepted template is copied into the
campaign, checksummed, and recorded in `target_template_provenance.json`.
For Boltz, Studio also derives and records a normalized mmCIF prediction input;
this fills missing polymer metadata in atom-only PDBs without changing the
preserved source artifact. For IntelliFold, Studio deterministically matches
each target sequence to a template chain, emits the HMMsearch-style A3M and
normalized mmCIF that upstream requires, and bypasses only the database-search
duplicate/date filters for that checksummed local template. This explicit path
does not download IntelliFold's optional PDB template database.

The app always selects `resident` for Boltz 2, IntelliFold v2-flash,
IntelliFold full v2, Protenix Mini and Protenix Constraint. It selects
`cycle-wave` for full Protenix v2, which was faster than residency in the paired
M4 Max campaign. OpenFold-3 now uses the shared resident worker (Lab Book 0272).
Scheduling is not a GUI preference: direct CLI users can still
pass `--design-scheduler run` explicitly to reproduce or diagnose the historical
per-trajectory route, while an existing campaign Resume reuses its recorded
command unchanged.

Starting with build 35, resident IntelliFold Full and Flash checkpoint each
prediction within a cycle-wave batch. Resume verifies the input YAML, local
MSAs/templates, processed features, weights, runtime and settings, then reuses
completed predictions even if the batch was interrupted before copying results
into trajectory folders. A prediction is complete only after all requested
seeds and samples have usable coordinates and confidence files, with annotation
and lossless compression finished. Only the unfinished prediction is retried;
its partial files are retained under `.prediction_resume/interrupted`. Live logs
show completed/total predictions and how many were reused.

Receipts live in the predictor output's `.prediction_resume/state.json`. Changed
or missing completed files cause an explicit error; they are never silently
overwritten. IntelliFold uses the existing `num_workers=0` default and now resets
feature sampling to the first requested seed before each record, as recorded in
the receipt. This makes feature RNG independent of which earlier records were
reused. Diffusion seeds, recycling, samples and sampling steps remain as requested.
The feature RNG boundary differs from older builds, so old unreceipted outputs
are not automatically adopted by the new worker.

Existing campaigns retain their frozen runtime when resumed. Updating Studio
does **not** retrofit this fix into an already-started campaign. This per-item
receipt applies to resident IntelliFold; it does not add equivalent partial-batch
receipts to the other predictors or IntelliFold's non-resident modes.

For target proteins, Studio's prediction, target-preparation, RFdiffusion3, and
iterative-design workflows all reuse an A3M only when its first record exactly
matches the requested sequence and it contains at least two records. They search
the managed `msa_cache`, bundled examples, projects, and prior outputs before
requesting a new alignment. A newly generated iterative-design alignment is
published back to the managed cache for the other workflows.

The GUI accepts a protein complex as one colon-separated value, for example
`CHAIN_ONE:CHAIN_TWO`. Predict assigns those subunits A/B in input order.
Iterative design and RFdiffusion3 reserve A for the designed binder, so fixed
targets become B/C/D. Every target subunit owns a separate query-matched MSA;
the runner rejects an ambiguous single `--target-msa-path` for a multimer rather
than applying one chain's alignment to every chain. In hand-written iterative
YAML, put the appropriate `msa:` path on each target protein entry.

For protein multimers, Boltz, IntelliFold and Protenix confidence JSONs include
`ipsae_min`, `ipsae_directional` and `ipsae_pairs`. `ipsae_min` is the smaller
directional score for a two-chain interface; with more chains it is the weakest
pairwise minimum. OpenFold-3 does not receive an ipSAE value because it emits
PDE rather than PAE. RFdiffusion3 protein outputs retain per-engine, mean and
minimum ipSAE(min) diagnostics but continue to rank by their established mean
iPTM unless that policy is separately validated and changed.

New IntelliFold predictions use each input's exact token count in Flash and
Full, through both standalone Predict and resident workers. The design runner's
`--intellifold-buckets auto` uses the same policy for each individual prediction,
including variable-length binders. Explicit bucket lists and `length-aware`
remain available for reproducing older experiments. Existing jobs retain their
immutable adapter snapshots. Internal atom/attention-block layouts are retained.

### Experimental Protenix Constraint pocket proposals

Install the separate component above, select target residues in the same chain
notation used by the GUI, and choose the dedicated design engine:

```yaml
nanohunter:
  target_epitope_residues: [B34, B35]
  protenix_pocket_max_distance: 8.0
sequences:
  - protein: {id: A, sequence: GGGGGGGGGG, msa: empty}
  - protein: {id: B, sequence: HIKLMNPQRSTVWY, msa: target.a3m}
version: 1
```

```bash
"$ROOT/nanohunter_run.sh" \
  --workflow protein --predictor protenix-constraint-v0.5 \
  --sequence-designer solublempnn --template-yaml constraint_target.yaml \
  --run-name constraint_campaign --num-runs 20 --num-opt-cycles 5 \
  --target-msa-mode auto --target-msa-generator auto --require-target-msa \
  --post-predictor boltz --post-mode final-iptm --resume
```

This route is protein-only and proposal-only. The adapter strict-loads the
official v0.5 constraint checkpoint with ESM disabled, asserts native MPS, and
uses the validated upstream 10 recycle × 200 sampling-step profile. The 8 Å
value is a learned protein-token-centre (Cα) pocket prior, not the nearest-heavy-
atom cutoff used to describe a physical contact. It is not interchangeable with
Studio's 6 Å Boltz contact setting. The initial paired acceptance produced only
weak alternative-pocket steering, so the engine remains explicitly experimental
and cannot be selected as a post-predictor. Re-fold final designs with an
independent unconstrained engine and inspect the resulting interface geometry.

The managed patch also recognizes the exactly absent substructure channel used
by pocket-only jobs. Upstream otherwise expands that zero feature into N²
Transformer tokens and N⁴ attention memory. Studio evaluates the single
checkpoint-defined zero-token value and broadcasts it; nonzero substructure
constraints retain the upstream path. The official checkpoint's explicit and
shortcut paths agree within 1e-6 on native-MPS validation cases. Setup hashes
this patch into the install receipt and marks older runtimes as needing repair;
valid weights are kept.

To target specific atoms of a small molecule, get the names Boltz will use —
**they change when the affinity head is on**, because it standardises the SMILES
first:

```bash
"$ROOT/venvs/NanoHunter_boltz/bin/python" "$ROOT/rfd3_scripts/boltz_ligand_atoms.py" \
  'O=C(NCCO)c1ccc…' 1        # 1 = affinity head on
```

then write them into the template as a `pocket` constraint and run with
`--boltz-use-potentials` — without potentials a forced constraint barely steers.

Protein hotspot residues use the same high-level `nanohunter.target_epitope_residues`
field for every binder type. `boltz_contact_mode: auto` resolves to a pocket plus
CDR3-centre contact for nanobodies, and to the generic binder-pocket restraint
for mini-binders and peptides when Boltz is selected. Protenix Constraint v0.5
maps the same residues to its separate learned pocket prior. Other engines design
against the full target: Studio keeps entered hotspots visible but dormant, and
the CLI rejects any request that would silently claim to apply an unsupported
restraint.

---

## RFdiffusion3

Studio separates RFdiffusion3 into three input contracts: **De novo design**,
**Partial diffusion**, and **Motif scaffolding**. The latter two accept an
existing complex, normalize the diffused/source chain to A and keep target
chains fixed as B/C/D…. In the app, each has a one-click p53–MDM2 worked
example based on the bundled 1YCR coordinates. Partial diffusion uses
`partial_t` as coordinate-noise standard deviation in Å. Motif scaffolding
requires an explicit atom list for every unindexed motif residue; Studio does
not rely on Foundry's broader default atom mask.

Protein de-novo placement has four explicit modes. `surface_scan` is the
default when no binding site is known: Studio calculates solvent-accessible
patches, places outward `ori_token` centres, and divides the exact backbone
quota across immutable per-ORI fixtures. `surface_patch` calculates one outward
centre from broad user-selected residues but does not turn those residues into
hotspots. `targeted_epitope` uses reviewed residues as real Foundry hotspots.
`manual` exposes exact XYZ coordinates as a collapsed expert control. A fixed
protein's centre of mass is never used as the unspecified-site fallback.

```bash
cd "$ROOT/rfd3"

# Understand the ligand first: chemistry checks, which shapes it adopts,
# how the design budget should be split
"$ROOT/rfd3/.venv/bin/python" "$ROOT/rfd3_scripts/ligand_intelligence.py" request.json

# Prepare a campaign from a Studio request (fast, no GPU; runs the atom preflight)
.venv/bin/python "$ROOT/rfd3_scripts/prepare_campaign.py" studio_request.json

# Launch detached under caffeinate, and watch it
.venv/bin/python scripts/launch_rfd3_nise_campaign.py --config campaign.json
.venv/bin/python scripts/status_rfd3_nise_campaign.py --config campaign.json
```

Backbones alone, from a design YAML:

```bash
.venv/bin/python scripts/design_from_yaml.py spec.yaml \
  --lengths 65,84,103,122,150 --num-designs 1000 \
  --batch-size 4 --queues-per-bin 2 --precision bf16
```

`--lengths` means *binder* residues. Foundry's own `length` is the total
component count, so a fixed motif in the contig is added on — `design_from_yaml`
does that for you, which is why you should not write `length` into the spec.

Design across several ligand conformers, splitting the budget:

```bash
.venv/bin/python scripts/design_from_yaml.py spec.yaml \
  --conformers A.pdb:0.5:A,B.pdb:0.3:B,C.pdb:0.2:C --lengths 65,100,150
```

For a conjugated ligand, `request.json` records a *directed bond*, not one
ambiguous attachment atom:

```json
{
  "smiles": "...",
  "attachment_atom": 9,
  "attachment_linker_atom": 8,
  "search_pdb": true,
  "output_dir": ".../conformers"
}
```

Both numbers are zero-based indices in the submitted SMILES atom order. The
first endpoint remains in the recognition core; the directly bonded second
endpoint identifies the linker side to exclude from shape clustering. Studio's
annotated drawing shows these indices before inspection and the exact RFD3 atom
names after inspection, so the two numbering systems are never conflated.

Ligand conditioning follows Foundry's target-atom semantics:

- **Bury / expose** controls relative solvent accessibility (RASA). Bury asks
  for pocket packing; expose keeps a linker or handle solvent-accessible.
- **Hotspot** asks for a designed heavy atom near the selected target atom
  (typically within 4.5 Å); it does not require enclosing that atom.
- **Ligand donor / acceptor** describes the selected ligand atom. RFdiffusion3
  places the complementary protein acceptor / donor respectively.

Studio derives donor and acceptor proposals with RDKit for the exact tautomer
and protonation supplied, proposes burial only for neutral carbon/halogen core
atoms, never guesses hotspots, and shows a preview before replacing the current
conditions. Experimental PDB evidence is accepted only when the full InChIKey
matches, including stereochemistry and protonation.

New GUI campaigns live under
`projects/<slug>/rfd3_runs/rfd3-<timestamp>/`. Protein-target campaigns write
`campaign_progress.json` and accept `--resume`; the Activity panel detects the
PID, checkpoints and final `analysis/top100.csv`. Existing `projects/<slug>/rfd3`
campaigns remain visible as legacy history.

RFdiffusion3 resume now checks the saved request and output hashes at each stage;
`campaign_progress.json` is a progress display, not permission to skip verification.
Unchanged completed fixtures, backbone batches, sequence batches and prediction
outputs are reused. An interrupted backbone batch resumes from its committed seed
cursor; incomplete files are preserved separately. Sequence-design retries retain
completed per-backbone FASTAs. Changed inputs or damaged committed output stop with
an error instead of silently mixing work from different requests.

Use a new output directory for a changed request. Legacy fixtures/backbone results
without verification receipts cannot be adopted by the new runner; existing Studio
campaigns retain their frozen runtime. The historical `--overwrite` route for
fixtures/backbones is rejected to protect audited outputs. No migration or automatic
restart of old campaigns occurs when the app is updated.

Optional buried/exposed atom selections may be empty. Their unavailable minimum
distances are recorded as null, with zero selected contacts. Hotspot contact does
not imply burial. Non-finite scores cannot enter ranking, and an enabled final hit
criterion requires a finite result from every selected checking engine. Sampling
requires at least two diffusion steps; zero recycles remains supported.

The RFdiffusion3 results sheet is live. It discovers each append-only accepted
backbone checkpoint and each successful verification structure without waiting
for final ranking, refreshes while the run is active, and provides Overview,
Structures and Hits views. Overview plots distributions of whichever saved
metric is selected. Motif rows display the source → designed residue mapping;
independent predictions are globally fitted on the explicitly constrained motif
atoms before overall and per-residue motif RMSDs are calculated. The generated
backbone's pre-copy insertion-assignment RMSD is shown separately and is not
mistaken for post-prediction motif recovery.

---

## Where things go

```
$ROOT/
  setup_pipeline.sh          installer
  nanohunter_run.sh          design runner
  scripts/                   pipeline helpers
  rfd3_scripts/              prediction, ligand analysis, campaign preparation
  rfd3/                      RFdiffusion3 + its script overlay
  venvs/  src/  models/      environments, code, weights
  toolchains/                 checksum-pinned uv and exact managed CPython builds
  components/*/versions/     staged/versioned engine environments
  receipts/                  verified package/source/artifact/device manifests
  shared/protenix-common/     one verified chemical-data copy for Protenix products
  cache/{uv,pip}/             Studio-owned download/build caches (safe to clear)
  objects/sha256/             immutable content-addressed A3Ms
  objects/pipeline/sha256/    exact app policy snapshots, stored once per version
  msa_cache/                 shared alignments, indexed by sequence
  scaffold_msa_cache/        bundled deep MSAs for all seven nanobody scaffolds
  logs/installer/            durable setup and repair logs
  projects/<slug>/           durable, separately timestamped run outputs
```

Protenix Constraint uses the explicit `_protenix_constraint`,
`ProtenixConstraint` and `protenix_constraint` entries under `venvs/`, `src/`
and `models/`, respectively. Removing that component from the Engines screen
deletes only those managed runtime assets; workspaces, results and cached MSAs
are retained.

New iterative campaigns APFS-clone the small app-owned runner/policy layer from
its content-addressed object into `<campaign>/.studio_runtime/pipeline` and
record that path in `studio_run.json`. The clone is independently mutable but
shares physical blocks until changed. Resume therefore uses the exact code
snapshot that started the campaign and fails loudly if it is missing, instead
of silently adopting a later app update. Detailed output retention and sampling
provenance are specified in [Output storage and retention](OUTPUT_STORAGE.md).


### Native app job lifecycle

New jobs in Protein Hunter, Predict, RFdiffusion3 and NISE publish finished
structures during multi-input work. Boltz, IntelliFold, Protenix and OpenFold
publish after their native writer closes the structure and confidence files;
RFdiffusion3 publishes each accepted backbone. Existing UI polling normally
picks these up within its next refresh (two to three seconds), without waiting
for a cycle, input chunk or length bin. Outputs produced together by one native
writer appear together; this does not stream unfinished diffusion coordinates.

Atomic `.studio_live_results/*.json` display receipts retain exact output,
engine and sample identities, and reject changed or missing structures. Protein
Hunter also retains its per-cycle Boltz display CSV. Completed workflow records
supersede previews. Phase-0 NISE RFD3 backbones retain stable lineage IDs across
parallel queues and final flattening; NESSO/PSICHIC scores join the existing NISE
fold records. Shortlist verification is also visible while its folds finish.

A visible structure is **not** an accepted design: geometry, affinity and selection
remain pending until their own authoritative records exist. Display receipts do
not authorize scientific resume. MCP `results_overview` includes `live_structures`
and `live_structure_count`; `results_query(dataset="live_predictions")` reads
these display records directly. `hit_only` never promotes a live receipt to a hit.

Older frozen campaign snapshots keep their recorded publication behavior. The app
can display their existing committed output while an update waits for the shared
execution lease; new hooks apply to newly prepared jobs. Selecting a Protein
Hunter example sets ten trajectories per engine; users can increase this budget.

Native iterative, prediction, target preparation, calibration and RFdiffusion3
workflows now register with the same durable worker used by MCP. The private
`_desktop-submit` CLI adapter is an implementation boundary, not an additional
MCP tool or a replacement for MCP preflight plans. Saved native settings and
script/input provenance are checked before execution; existing scientific argv,
MSA policy and scheduler choices are preserved.

`job_status` can return `stopping`: Stop has been requested but children have not
yet exited. Resume is available after failure/cancellation, once the old worker
has exited. New workers keep a copied bridge in their job directory. Jobs already
running under an older worker must be stopped through their original client;
new cancellation semantics cannot safely be retrofitted to a live worker.

The native Activity view reads this registry across workspaces. Runtime staging
and maintenance use its execution lock. See [Architecture](ARCHITECTURE.md)
and [Testing](TESTING.md) for recovery, archive and acceptance boundaries.


## Ligand NISE

The GUI's NISE tab and `nise_plan` MCP tool share a versioned ligand request,
immutable code snapshot, checkpointed execution and the existing shared job
broker. The prior iterative tab is now labeled Protein Hunter; its CLI and
saved `iterative` identity are unchanged. Read [NISE](NISE.md) for the source
audit, scientific defaults, optional final apo analysis and residency limits.

Call `workflow_guide` with `workflow=nise`, then `system_detect`, before planning.
The run profile exposes `nise_plan`; the read and admin profiles do not.

```bash
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" plan-nise request.json
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" start PLAN_ID PLAN_SHA256
"$ROOT/components/control/current/python/bin/python3" "$ROOT/mcp/studioctl.py" job-status JOB_ID
```

`request.json` contains `project` and `request` (with at least `smiles`). Optional
fields are `num_starts`, `trajectories`, `nise_seqs`, `max_cycles`, `patience`,
`binder_min_len`, `binder_max_len`, `seed`, `preorganisation`, `top_x` and
`scheduler`. `cycle-wave` reuses models within each wave; `resident` retains the
separate structure and affinity models across later MPNN-generated inputs and
is experimental for this ligand workload. A missing requested checkpoint or
affinity score fails. Use `results_overview` before `results_query`; do not
interpret self-consistency as a binding hit. Resume uses the original plan.

### Prediction geometry diagnostics

Backbone C–N and Cα–Cα distance violations are recorded without rejecting a
prediction or stopping optimization. Each iterative cycle (including cycle00
and the final cycle) writes `pred_min/geometry_report.json` with the coordinate
SHA256, affected residues, measured distances and diagnostic thresholds.
`policy: record_only` applies equally to all installed iterative predictors.
Unreadable, empty or non-finite coordinates still fail as unusable inputs.
MCP `results_overview` exposes the report path and violation/error counts on each
cycle. A geometry warning does not change the saved hit verdict. Inspect final
violations when reviewing results; they are not evidence of experimental folding.

### Combined Protein Hunter batches

`runs_list` includes saved engine/framework batches (`workflow=iterative_batch`).
`results_overview(run_id, framework_id?, design_engine?)` preserves campaign →
trajectory → cycle identities and reports requested trajectories separately from
expected optimized cycle outputs. Each group carries `campaign_run_id` for raw
queries and `artifact_run_id` for resolving its relative artifacts. Filters do
not alter saved runs. See [framework budgets](NANOBODY_DESIGN.md#framework-budgets-and-combined-results-build-39).

Experimental PSICHIC screening uses `screening_engine: "psichic"` in a NISE
request, retaining the existing `nesso_screen` / `phase0_nesso_screen` switches
for saved-request compatibility. The default engine remains `"nesso"`. Optional
native Protein Hunter/RFdiffusion3 ligand-screening payloads use `engine: "psichic"`;
these controls are not yet exposed by their public MCP request schemas.
PSICHIC requires its managed package and hashed model assets; it never silently
falls back to NESSO or CPU ESM. Use the usual preflight/job-start path.

The managed control Python can be bootstrapped without compiler tools using
`bash "$NANOHUNTER_ROOT/setup_pipeline.sh" --bootstrap-control`. Portable runtime
release/rollback details and remaining qualification gates are documented in
[PORTABLE_RUNTIME_IMPLEMENTATION.md](PORTABLE_RUNTIME_IMPLEMENTATION.md).

## Shared prediction profiles

See [Prediction settings](PREDICTION_PROFILES.md) for the current per-engine MSA,
diffusion and recycling defaults and native Mini/ESMFold2 exceptions. Iterative
runs accept `--prediction-settings-json`; prediction, target-preparation, NISE
and RFdiffusion3 MCP requests accept `prediction_settings`. Accepted jobs retain
their original frozen profiles.

## Separate Protein Hunter stages

Protein Hunter now accepts RFdiffusion3 or a separate hallucination engine for
cycle 00, followed by another refinement engine, including ESMFold2 Fast/Full.
See [stage controls, input requirements and CLI/MCP options](PROTEIN_HUNTER_STAGES.md).


### OpenFold resident execution

Protein Hunter and RFdiffusion3 verification use one resident OpenFold3 worker.
Predict sends its input directory to one loaded model. Requests remain sequential;
this does not add GPU concurrency or change the selected recycles, diffusion steps,
MSA depth or sample count. The resident adapter uses the requested model seeds
exactly. The older upstream CLI generated model seeds from base42 when passed
`--num_model_seeds`; a query seed42 could therefore produce model seed2746317213.
Historical campaigns retain their recorded effective seed in benchmark continuation. The worker uses the validated zero-worker feature
preparation and scoped Lightning device-residency handling from the Figure 2
benchmark. Each input commits only after all requested seeds and samples have
finite structures and confidence files. Resume rejects changed inputs/settings or
missing artifacts; incomplete inputs are preserved separately and retried.

Use prediction settings for OpenFold budgets. Arbitrary `--openfold-extra` flags
are rejected by the resident Hunter route; the explicit historical `run` scheduler
remains available for direct CLI compatibility. Templates remain unsupported.

Hunter's CPU MPNN interpreter reuses imports and checkpoint tensors while executing
upstream sampling with the original per-proposal RNG resets, initialization,
temperature and residue masks. It is owned by the campaign process and exits when
the campaign stops. `IPROTEINSTUDIO_MPNN_PERSISTENT=0` selects the original separate
processes for diagnostics. This is startup amortization, not a new design algorithm.
Validation and measurement limits: [Lab Book 0272](https://github.com/t-j-fryer/iProteinStudio/blob/v0.2.47-beta/lab_book/0272-openfold-residency-and-figure3-scheduling.md).


## Native Protein Hunter region design

The app's **Binder design mode** offers de novo, **Partial sequence redesign**, and
**Sequence motif scaffolding · Boltz** for minibinders/peptides. These use the existing
Protein Hunter algorithms, not RFdiffusion3 coordinate diffusion. Source positions are
1-based inclusive ranges, e.g. `10-20,35-40`, ordered and non-overlapping.

- Partial redesign: put the full source binder on chain A of the input YAML, pass
  `--partial-redesign --partial-redesign-ranges 10-20,35-40 --binder-percent-x 50`.
  Cycle 00 seeds only those regions; MPNN redesigns only those positions in later cycles.
  Outside-region identities are retained but coordinates may move. The random seed is
  sampled across the full chain and sliced into regions; 50% is not an exact regional mask.
- Sequence motifs: pass `--motif-scaffolding --motif-source-seq SEQUENCE
  --motif-positions 10-20,35-40 --gap-between-motifs 8` plus scaffold length bounds.
  Motifs are placed in sequence order among X-token gaps; their residues stay fixed in
  MPNN. No motif coordinates are fixed. This native mode requires Boltz and a
  ProteinMPNN-family designer without side-chain packing.

Both use the upstream `--design-scheduler run` path, without a separate cycle-00
engine. The app and MCP enforce these compatibility constraints. `--binder-random-seed`
now also deterministically seeds motif placement; saved `motif_bundle.json` remains the
resume authority. Historical requests default to de novo.

RFdiffusion3 **Advanced setup** exposes diffusion steps, input recycles, batch/queue
counts, BF16/FP32 precision, seed and explicit length lists. Exact lengths override
length bins; partial diffusion retains source length. Motif atom presets (`TIP`, `BKBN`,
`SIDECHAIN`, `ALL`) complement explicit atom lists. Partial diffusion exposes its existing
sequence-preservation and structured-region preference controls. Quick setup keeps its
existing defaults. These are forwarded to the existing validated adapter and Foundry
preflight; larger step/recycle counts or FP32 are not promises of better designs.

### Ligand efficiency (0.2.24)

New shared Boltz profiles add `affinity_steps` (50) and `affinity_samples` (1).
For the upstream budget supply `--prediction-settings-json
'{"boltz":{"affinity_steps":200,"affinity_samples":5}}'` on a single shell line.
Five affinity recycles and both heads remain unchanged. Small-molecule LASErMPNN
routes use owner-scoped CPU residency and post-load seed resets; NISE Phase1 has
bounded CPU prefetch for independent Boltz units. See docs/NISE.md and
PREDICTION_PROFILES.md for qualification limits and saved-job behaviour.


## Current intention workflows and motif beta

`studioctl.py plan-rfd4 request.json` freezes the RFD4 generation/search route.
`studioctl.py motif-catalog`, `guide motif_beta` and `plan-motif-beta request.json`
expose the same benchmark-motif beta as the app. Use `start PLAN_ID SHA256` only
after reviewing the returned immutable plan. The `prepare` stage is file-only;
`backbones` and `cycles` perform compute. See [motif beta](MOTIF_BETA.md) for the
request and its qualification limits. `studioctl.py evidence` prints the bundled
method-selection evidence; this is a dated reference, not a live result query.

Recommended sequence targets, multichain identities, seven-cycle presets and
custom intention routes are documented in [RFD4](RFD4.md). Base installation
selection is `setup_pipeline.sh --base`; public runtime/fresh-machine limits are
in [Install](INSTALL_UNSIGNED_BETA.md). RFD3 fixed-framework nanobody generation
was tried unsuccessfully and is excluded from the supported routes.

### ESMFold2Fast-600M

Install with `setup_pipeline.sh --with-esmfold2-600` or repair only that component
with `--retry-components esmfold2_600`. Select `esmfold2-600-mlx` in supported
Predict, target preparation, refinement/checking, RFD3, protein/nanobody RFD4
search and NISE plans. NISE folding needs a sequence-screening objective; Boltz
remains required for affinity objectives. A separate initialization stage must
produce complete sequences before 600M refinement. No X-token, MSA or template
guidance is supported by this checkpoint.

The 600M prediction profile accepts `chunk_size` (0 disables; low-memory 32) and
`cache_limit_mib` (default/low-memory 512), plus the existing loops/steps controls.
These do not impose a total RAM cap. Memory admission is uncalibrated: use the
normal explicit `memory_policy: "override"` only after reviewing the preflight.
Plans, queue, resume and metrics use the same contracts as other predictors.
See [capabilities and qualification](ESMFOLD2.md#memory-controls-and-esmfold2fast-600m).

For per-sample confidence through the CLI, call `results RUN_ID --dataset
live_predictions`; MCP clients use `results_overview` before `results_query`.
PAE and per-residue pLDDT arrays remain alongside each structure, while timing,
MLX counters and model/encoder revisions are in its exact confidence JSON.


### RFD4 configuration shared with the app

Use `plan-rfd4` (or MCP `rfd4_plan`) with the `project`, `run_name` and `request`
fields. `request` follows the bundled `rfd4-v1.json` schema. Existing requests
without the optional fields retain their original fixed-length/no-filter behavior.

- `length_plan: {"minimum": 75, "maximum": 120}` distributes the `count` starts
  evenly across that range. If fewer starts than lengths are requested, the
  allocation spans the range; one start uses the midpoint. Optional
  `counts: {"75": 5, "120": 5}` specifies exact per-length counts, which must sum
  to `count`. Native rollout search and imported starts keep their fixed lengths.
- `hit_filters: {"ipsae_min": 0.5, "iptm": 0.5, "complex_plddt": 0.7}` records optional
  conjunctive cutoffs on the 0–1 scale. Missing/nonfinite scores fail the relevant
  gate. pLDDT here is mean complex pLDDT. All candidates remain saved; these gates
  do not change parent selection or constitute independent validation.
- `scaffold_id` selects one of the eight catalogue frameworks. Omit `cdr_ranges`
  to use its catalogue boundaries; explicit ranges override them. Positions are
  one-based, inclusive, and refer to the nanobody sequence. Set `scaffold_msa: "auto"` for the app’s automatic policy; a missing required alignment never becomes single-sequence
  silently. The 3EAK boundaries have alignment-derived provenance.
- For downstream sequence search, set `sequence_model` to `abmpnn` or
  `antifold` for CDR-only nanobody redesign, and to `lasermpnn` or
  `ligandmpnn` for small-molecule binders. LigandMPNN reads bound ligand
  `HETATM` coordinates from the parent PDB and accepts `omit_amino_acids`.
  Native RFD4 generates its own sequences.
- Protein/nanobody `predictor` choices are `esmfold2-full-mlx`,
  `esmfold2-fast-mlx`, `esmfold2-600-mlx`, `boltz`, `intellifold`,
  `intellifold-full`, `protenix-v2`, `protenix-mini`,
  `protenix-constraint-v0.5` and `openfold-3-mlx`. Each uses its own installed
  runtime and Studio profile; no checkpoint is substituted. Ligand scoring
  remains Boltz.

Prepare sequence targets with `plan-target` / `target_prepare_plan` first, then
pass the returned completed structure to the design plan. For mixed protein–ligand targets, supply the complete source assembly: all non-water ligand instances are retained, chemically fingerprinted and included in each prediction. See [molecular context and audit outputs](RFD4.md#mixed-proteinligand-targets). Dedicated free-ligand binder design remains a separate task.

After inspecting the normalized request and prediction budget, submit with
`start PLAN_ID SHA256`. This retains the shared queue, runtime/code snapshots,
keep-awake protection and checkpoint/resume behavior. `optimized_kernels` is true by default for new requests; set it to false to use
standard operations. Developer validation checks reference equivalence. Normal
jobs generate each requested design once, with output-integrity and resume checks.
This does not select a higher-accuracy model.

### Explicit RFD4 selection and allocation

The shared `rfd4_cli.py validate` request and MCP `rfd4_plan` request accept
optional `selection_metric`, `scaffold_weights`, `ligand_conformers` and
`ligand_atom_conditions`. These pass through the same normalization and immutable
plan/provenance checks used by the app. Omitted fields preserve the task defaults.

```json
{
  "task": "nanobody",
  "source": "target.pdb",
  "count": 12,
  "search": "beam",
  "sequence_model": "abmpnn",
  "predictor": "esmfold2-full-mlx",
  "target_msa": "auto",
  "scaffold_msa": "auto",
  "scaffold_weights": {"7xl0_vobarilizumab": 2, "7eow_caplacizumab": 1},
  "selection_metric": "iptm"
}
```

Framework weights allocate **starting families**, not search beam slots or
adaptive per-framework compute time. CDRs are loaded separately from each
catalogue entry. A ligand conformer row is `{ "label": "A", "path": "shape.sdf",
"weight": 1 }`; selected shapes must preserve the exact scoring SMILES chemistry.
Ligand atom-condition keys are canonical names returned by molecule inspection;
values are arrays drawn from `buried`, `exposed`, `hotspot`, `hbondDonor` and
`hbondAcceptor`. Source atom identities and the translation to native RFD4 names
are saved with preparation output. See [configuration and current qualification
limits](RFD4.md#shared-backbone-configuration-local-candidate).

The built-in protein example is now T4 lysozyme: the default protein YAML is
`examples/t4_lysozyme_bind.yaml` (164-residue 2LZM sequence). The app bundles both
original RCSB PDB/CIF files and a target-chain PDB. Existing explicitly supplied
YAMLs and saved run snapshots retain their own inputs. No T4 MSA or validated
binder hotspot is implied by this example.

### Guided RFD4 motif authoring

Choose Motif scaffolding and supply a PDB/CIF, or use Predict from sequence to
prepare a saved structure through the normal queue. Choose motif residues in the
viewer/list and their exact finite coordinate atoms; amber spheres mark those
atoms. Input labels are the pinned native parser’s chain IDs and residue numbers.
The inspected source hash is retained and checked before authoring.

Geometry maps to native `C_CRD` (absolute) or `C_CRDGRP` (one relative group).
Sequence identity maps to `C_SEQ`; sidechain coordinate selection requires fixed
identity. Free sequence placement uses `C_IDX=false`, grouping either contiguous
segments or individual residues. Prefix/linker/suffix minimum/maximum lengths
compile to native expandable contig segments; 0–0 omits a segment. The guided
form scaffolds one protein chain. Multi-chain/non-protein motifs and other native
conditions remain available through annotated CIFs and the explicit condition editor.

CLI/MCP use the same typed `motif` object. Example request (ordinary 2LZM chain A):

```json
{"task":"motif","source":"2LZM.pdb","motif":{"residues":[{"chain":"A","residue":10,"atoms":["N","CA","C","O"]}],"coordinate_mode":"absolute","fix_sequence":true,"unindexed":false,"group_segments":true,"prefix":[30,35],"linker":[5,10],"suffix":[30,35]}}
```

`rfd4_cli.py inspect-motif --root ROOT --config source.json --output INSPECTION`
reads `{ "source": "2LZM.pdb" }` and saves the native inventory, normalized viewer
CIF and source fingerprint. Sequence inputs use `target_prepare_plan` first;
then pass its completed structure into the motif plan. Annotated CIFs retain
their existing settings; typed motifs cannot silently override them.

Native syntax: [upstream input preparation](https://rfd4-proteina.org/latest/how-to/input_prep/yaml-json.html).

For indexed motifs, final scaffold length includes the selected motif residues
plus the generated segments. Unindexed motifs occupy generated positions: final
length is the sum of the generated segments, without adding motif residues again.
Lengths sample from each design seed. Coordinate conditioning is a model input,
not an exact output guarantee; assess generated motif RMSD and refolding before
interpreting a design as successful. Upstream exposes motif-adherence metrics:
https://rfd4-proteina.org/latest/reference/metrics.html


### RFD4 motif apo/holo assessment (beta)

Use the normal `plan-rfd4` → immutable plan → `start` sequence. Extend a complete
`request.motif` with optional `partner_chains: ["B"]` and `ligand_ids` from
`rfd4_cli.py inspect-motif`. All entities must be in the source-complex frame.
Add `motif_assessment: {"apo": true, "holo": true, "rmsd_max": 2.0,
"placement_rmsd_max": 2.0}` for final untemplated predictions. Cutoffs are Å,
optional/null disables that gate, and all requested modes must pass. Keep
`search: "native"`, `assess_native: false`, and `native_search: false`. Choose
`predictor` and an explicit retained-protein `target_msa` policy. Ligand holo
checks use Boltz or ESMFold2. These gates do not imply experimental activity.
The plan counts every apo/holo call. Each prediction has its own durable receipt;
results preserve native motif correspondence and source-reference fingerprints.


## Optional ligand geometry hit filter

The small-molecule forms in Protein Hunter, RFdiffusion3, RFD4 and ligand NISE
share an optional `ligand_geometry` policy (MCP57). RFD4 motif scaffolding also
supports it when one explicit ligand is retained; inspect the source first so
its exact SMILES order is known. This adds a geometry gate to the saved holo
structure. It never turns an apo structure or another derivative into a hit.
NISE applies the requested gate before candidates advance; the other routes
retain their search objective and apply the gate to completed outputs.

```json
{
  "schema": 1,
  "mode": "biotin-carboxamide-v1",
  "contact_atoms": [7, 8, 9, 10, 11, 12, 13, 14, 15],
  "exposed_atoms": [],
  "contact_distance": 6.0,
  "exposure_min_fraction": 0.5
}
```

Those indices are the Figure 4 preset **only for** the exact SMILES
`O=C(O)CCCC[C@@H]1SC[C@@H]2NC(=O)N[C@@H]21`. The app generates the matching
preset for the current input order. Do not reuse indices with another SMILES.
Every selected contact atom must be within the cutoff of a binder heavy atom.
The versioned free-biotin classifier passes open/restricted exits and fails
blocked/unresolved exits; it replaces terminal acid-oxygen SASA. For other
molecules use `mode: "sasa"` and explicit contact/exposed atom indices. Exposure
is bound/isolated-ligand SASA in the same conformation, measured with the existing
heavy-atom RDKit FreeSASA protocol. A selected linker bond can populate the two
atom sets, but selecting the bond alone does not enable the filter.

RFdiffusion3/RFD4/NISE planners accept this object inside `request`.
Protein Hunter accepts `--ligand-geometry-json '<JSON object>'` in its recorded
CLI arguments. Omitting it disables the added gate. Exact chemical state,
atom mapping and input validity are checked before generation. Boltz affinity
may standardize the chemical state: input atom labels are traced through the
pinned native Boltz standardizer, and the unlabelled output must equal the
actual scoring state. Every atom, isotope, bond connection and specified
stereochemistry must survive. Symmetry-ambiguous selected sets remain blocked.
Other predictor state differences remain errors. The receipt records the
verified mapping and whether standardization changed the state; missing or changed
geometry evidence cannot satisfy an enabled gate. Result browsing and MCP
`results_query`/`results_overview` read the separate hash-bound geometry receipt.
The original confidence scores and coordinate files remain the source outputs.

In Results, **Show linker-exit cone** overlays the recorded discrete nominal
amide samples on the tested pose. Teal means standard fit with a wide direct
exit, amber standard fit with lower clearance, and red standard overlap failure.
The complete classifier also checks permissive/curved routes; the coloured
samples alone do not replace its verdict. Older NISE exit receipts can be
inspected with **Inspect recorded linker-exit cone**, without reclassification.
Cones are idealized sampled hypotheses, not a continuous accessible region or a
binding probability. The molecule selector offers 2D atom picking and an offline
3D input conformer: drag rotates, scroll/pinch or +/− zooms, Control-drag pans,
and Reset view refits. The preview is not a predicted bound pose.

## Complete read/run tool access

```bash
"$ROOT/bin/studioctl" tools --profile run
"$ROOT/bin/studioctl" call results_review review.json --profile read
"$ROOT/bin/studioctl" call results_backbone_progression progression.json --profile read
"$ROOT/bin/studioctl" call results_structure_compare comparison.json --profile read
"$ROOT/bin/studioctl" recipe-inspect shared.studio-recipe.json
"$ROOT/bin/studioctl" call results_run_record_export run-record.json --profile run
"$ROOT/bin/studioctl" call results_review_export review.json --profile run
```

`tools` returns names and full deployed schemas. `call` takes an object from a
JSON file and uses the MCP server's validation, profile boundaries and auditing.
Its default profile is read; run must be explicit. Admin is separate and is not
accepted by this generic entry point. Existing plan/start/status/resume commands
are unchanged. New spatial work uses `results_spatial_plan`, review of its frozen
plan, then `job_start`; use its completed job ID as `spatial_job_id` in result
review. No predictor runs during that CPU analysis. All exports are retrieved
with `export_read`, including CSV/review and portable ChimeraX ZIPs.
See [review contracts](RESULTS_REVIEW.md) and [spatial semantics](RESULTS_SPATIAL_REVIEW.md).

Bridge63 inspects the same settings-only JSON shared by a Design workflow
button. Inspection returns the portable settings for review. Supply actual
inputs to the scientific workflow planner and review its immutable plan
before submitting. The recipe is distinct from the executable v2 pipeline
recipe schema.

Bridge61 forwards an explicit `memory_policy` from `pipeline_recipe_plan` into
the recipe planner and its saved plan. This also applies through `studioctl call`;
otherwise headless admission continues to default to `enforce`.
