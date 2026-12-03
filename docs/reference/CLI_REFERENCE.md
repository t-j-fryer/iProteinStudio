# Command reference

Generated with `python3 -B tools/build_cli_reference.py`. See the [terminal walkthrough](../CLI.md) for examples.

## doctor

```text
usage: studioctl doctor [-h]

Check the staged bridge, managed root and packaged schemas. Outputs JSON.

options:
  -h, --help  show this help message and exit
```

## tools

```text
usage: studioctl tools [-h] [--profile {read,run}]

options:
  -h, --help            show this help message and exit
  --profile {read,run}
```

## call

```text
usage: studioctl call [-h] [--profile {read,run}] tool request_json

positional arguments:
  tool
  request_json          JSON request file or - for stdin

options:
  -h, --help            show this help message and exit
  --profile {read,run}
```

## recipe-inspect

```text
usage: studioctl recipe-inspect [-h] recipe

positional arguments:
  recipe

options:
  -h, --help  show this help message and exit
```

## motif-catalog

```text
usage: studioctl motif-catalog [-h]

options:
  -h, --help  show this help message and exit
```

## evidence

```text
usage: studioctl evidence [-h]

options:
  -h, --help  show this help message and exit
```

## guide

```text
usage: studioctl guide [-h] workflow

positional arguments:
  workflow

options:
  -h, --help  show this help message and exit
```

## detect

```text
usage: studioctl detect [-h]

options:
  -h, --help  show this help message and exit
```

## projects

```text
usage: studioctl projects [-h]

options:
  -h, --help  show this help message and exit
```

## project-create

```text
usage: studioctl project-create [-h] project

positional arguments:
  project

options:
  -h, --help  show this help message and exit
```

## runs

```text
usage: studioctl runs [-h] [--project PROJECT]

options:
  -h, --help         show this help message and exit
  --project PROJECT
```

## status

```text
usage: studioctl status [-h] run_id

positional arguments:
  run_id

options:
  -h, --help  show this help message and exit
```

## jobs

```text
usage: studioctl jobs [-h] [--table]

List active and recent jobs. Outputs JSON unless --table is selected.

options:
  -h, --help  show this help message and exit
  --table     Show a concise job table
```

## jobs-cleanup

```text
usage: studioctl jobs-cleanup [-h]

options:
  -h, --help  show this help message and exit
```

## job-status

```text
usage: studioctl job-status [-h] job_id

positional arguments:
  job_id

options:
  -h, --help  show this help message and exit
```

## results

```text
usage: studioctl results [-h] [--metric METRIC] [--hit-only] [--ascending]
                         [--max-per-family MAX_PER_FAMILY] [--predictor PREDICTOR]
                         [--role ROLE] [--rule METRIC COMPARISON THRESHOLD]
                         [--dataset DATASET] [--limit LIMIT] [--rank] [--summary]
                         [--format {json,table,csv}]
                         run_id

Preview recorded rows or review an entire candidate snapshot.

positional arguments:
  run_id                Managed run ID from studioctl runs

options:
  -h, --help            show this help message and exit
  --metric METRIC       Metric to summarize in the bounded legacy query, or to rank by
                        in review mode
  --hit-only            Use saved hit verdicts
  --ascending           Rank lowest scores first in review mode
  --max-per-family MAX_PER_FAMILY
                        Keep at most N ranked candidates per starting family
  --predictor PREDICTOR
                        Restrict review to the indicated predictor
  --role ROLE           Restrict review to the indicated assessment role
  --rule METRIC COMPARISON THRESHOLD
                        Keep candidates passing a score rule, e.g. --rule ipsae_min
                        '>=' 0.8. Repeat to require all rules.
  --dataset DATASET     Result dataset for the bounded legacy preview
  --limit LIMIT         Rows to return (default: 100). CSV and summary use the full
                        selection.
  --rank                Rank across the entire snapshot and return the first page
  --summary             Show counts, metrics and cycle medians for the full snapshot
  --format {json,table,csv}
                        Ranked review output format. CSV includes all matches.

Example: studioctl results PROJECT/WORKFLOW/RUN --rank --metric ipsae_min --limit 20
```

## import

```text
usage: studioctl import [-h] path

positional arguments:
  path

options:
  -h, --help  show this help message and exit
```

## plan-nise

```text
usage: studioctl plan-nise [-h] request_json

Freeze a ligand NISE search using LASErMPNN and Boltz structure/affinity scoring.
Cross-cycle residency is experimental; apo preorganisation is a final shortlist
analysis.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-nise to see the exact request contract.
```

## plan-prediction

```text
usage: studioctl plan-prediction [-h] request_json

Validate and freeze a prediction batch without starting GPU work.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-prediction to see the exact request contract.
```

## plan-target

```text
usage: studioctl plan-target [-h] request_json

Validate and freeze a target-only structure prediction with an explicit alignment
policy.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-target to see the exact request contract.
```

## plan-iterative

```text
usage: studioctl plan-iterative [-h] request_json

Validate and freeze an iterative-design request; Studio injects its measured
scheduling policy. Experimental antihelix/beta/mixed sequence priors are accepted as
explicit runner arguments and must be evaluated from predicted coordinates.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-iterative to see the exact request contract.
```

## plan-rfd3-denovo

```text
usage: studioctl plan-rfd3-denovo [-h] request_json

Validate and freeze an RFD3 campaign. With no protein epitope, omit hotspots and
binding_site_mode resolves to whole-surface scanning with multiple outward solvent
ORIs—never target COM. Use solublempnn by default, omit contig, and predict every
candidate before ranking.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-rfd3-denovo to see the exact request contract.
```

## plan-rfd3-partial

```text
usage: studioctl plan-rfd3-partial [-h] request_json

Validate and freeze protein-complex partial diffusion with partial_t in Angstroms and
target coordinates fixed upstream.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-rfd3-partial to see the exact request contract.
```

## plan-rfd3-motif

```text
usage: studioctl plan-rfd3-motif [-h] request_json

Validate and freeze motif scaffolding with explicit non-empty residue atom selections.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-rfd3-motif to see the exact request contract.
```

## plan-rfd4

```text
usage: studioctl plan-rfd4 [-h] request_json

Freeze an RFD4 generation or protein search campaign, including inputs, runtime and
exact prediction budget. Calls no model during preflight.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-rfd4 to see the exact request contract.
```

## plan-motif-beta

```text
usage: studioctl plan-motif-beta [-h] request_json

Freeze a bounded benchmark motif preparation, RFD3 pilot or template-guided Boltz
comparison through the existing managed adapter. Does not start inference.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-motif-beta to see the exact request contract.
```

## plan-recipe

```text
usage: studioctl plan-recipe [-h] request_json

Compile a typed v2 recipe through the existing scientific planner and bind its recipe
digest into an immutable plan. Call workflow_guide first. Does not start compute; use
job_start after reviewing the plan.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-recipe to see the exact request contract.
```

## plan-engine-batch

```text
usage: studioctl plan-engine-batch [-h] request_json

Freeze a ProteinHunter engine/scaffold batch with equal total trajectory budgets per
engine and explicit scaffold allocations. Same-family independent checks are excluded;
an empty checker set fails preflight. Uses the shared execution lock and resumable
child receipts.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-engine-batch to see the exact request contract.
```

## plan-spatial-review

```text
usage: studioctl plan-spatial-review [-h] request_json

Preflight explicit CPU review of1–100 exact saved complex poses: target-residue or
ligand-atom proximity, whole-ligand SASA burial and verified original geometry
receipts. No prediction; uses immutable plan, pinned analysis environment, shared
queue, keep-awake and resumable units. Inspect artifact chain numbering first. Start
with job_start, then pass completed spatial_job_id into results_review.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema plan-spatial-review to see the exact request contract.
```

## list-candidates

```text
usage: studioctl list-candidates [-h] request_json

After results_overview, page exact candidate identities and artifact-specific scores.
A changed result snapshot invalidates the cursor.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema list-candidates to see the exact request contract.
```

## review-results

```text
usage: studioctl review-results [-h] request_json

Retrospective saved/custom metric filters, ranking, per-family caps and cycle medians.
Original verdicts stay unchanged; metric sources and missing values are explicit. Page
against snapshot_sha256.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema review-results to see the exact request contract.
```

## compare-structures

```text
usage: studioctl compare-structures [-h] request_json

Compare 2–24 exact structures, optionally including the sealed RFD4 start for a
family, using explicit author Cα fit and measurement chains. Returns paired RMSD,
sequence changes, coverage, failures and optional cutoff groups. Uses the local Boltz
analysis environment; no predictor.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema compare-structures to see the exact request contract.
```

## backbone-progression

```text
usage: studioctl backbone-progression [-h] request_json

Read one saved result group's cycle means and individual scores with recorded pass and
RFD4 retention cohorts. Keeps predictor and assessment roles separate; missing
decisions stay null.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema backbone-progression to see the exact request contract.
```

## memory-estimate

```text
usage: studioctl memory-estimate [-h] request_json

Report fitted memory estimates, profile assumptions and unknowns for an immutable
plan. Does not bypass admission or start compute.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema memory-estimate to see the exact request contract.
```

## export-results

```text
usage: studioctl export-results [-h] request_json

Export every matching retrospective result as a sequence/score CSV plus source-aware
review JSON in a portable ZIP. Retrieve with export_read.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema export-results to see the exact request contract.
```

## export-run-record

```text
usage: studioctl export-run-record [-h] request_json

Bundle explicitly selected records and content. The ZIP may contain private sequences,
structures, inputs or saved settings if selected. Uses the active candidate snapshot.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema export-run-record to see the exact request contract.
```

## export-viewer-script

```text
usage: studioctl export-viewer-script [-h] request_json

Export an exact coordinate artifact plus hash-bound manuscript-style ChimeraX script.
Extract together, then open manuscript_style.py in installed ChimeraX. Does not launch
an app or upload structures.

positional arguments:
  request_json  JSON request file or - for stdin

options:
  -h, --help    show this help message and exit

Run studioctl schema export-viewer-script to see the exact request contract.
```

## start

```text
usage: studioctl start [-h] plan_id plan_sha256

positional arguments:
  plan_id
  plan_sha256

options:
  -h, --help   show this help message and exit
```

## wait

```text
usage: studioctl wait [-h] [--timeout TIMEOUT] [--until-complete] job_id

Poll the shared queue, or block until the job completes.

positional arguments:
  job_id             Job ID from submission or studioctl jobs

options:
  -h, --help         show this help message and exit
  --timeout TIMEOUT  Poll seconds (default: 30, max: 55) or total deadline with
                     --until-complete (default: none)
  --until-complete   Return only at a terminal state or the supplied deadline

Completion exit codes: 0 completed, 1 failed/cancelled, 2 error, 124 timeout, 130
interrupted.
```

## cancel

```text
usage: studioctl cancel [-h] job_id

positional arguments:
  job_id

options:
  -h, --help  show this help message and exit
```

## resume

```text
usage: studioctl resume [-h] job_id

positional arguments:
  job_id

options:
  -h, --help  show this help message and exit
```

## job-recovery-check

```text
usage: studioctl job-recovery-check [-h] job_id

positional arguments:
  job_id

options:
  -h, --help  show this help message and exit
```

## job-cleanup

```text
usage: studioctl job-cleanup [-h] job_id

positional arguments:
  job_id

options:
  -h, --help  show this help message and exit
```

## job-log

```text
usage: studioctl job-log [-h] job_id

positional arguments:
  job_id

options:
  -h, --help  show this help message and exit
```

## setup

```text
usage: studioctl setup [-h] [--json]

Check an installed CLI. Bootstrap from source with bash install.sh --stage-only.

options:
  -h, --help  show this help message and exit
  --json      Write detection results as JSON
```

## engines

```text
usage: studioctl engines [-h] {list,install} ...

Manage optional engines using Studio's existing installer.

positional arguments:
  {list,install}
    list          Show detected components and their status
    install       Queue a verified installer operation

options:
  -h, --help      show this help message and exit
```

## engines list

```text
usage: studioctl engines list [-h] [--json]

options:
  -h, --help  show this help message and exit
  --json      Write the detection payload as JSON
```

## engines install

```text
usage: studioctl engines install [-h] [--preview] [--yes] [--json]
                                 {antifold,boltz,boltz-affinity,esmfold2-600,esmfold2-fast,esmfold2-full,intellifold,intellifold-full,lasermpnn,nesso,openfold-3,protenix-constraint,protenix-mini,protenix-v2,psichic,rfd3,rfd4}
                                 [{antifold,boltz,boltz-affinity,esmfold2-600,esmfold2-fast,esmfold2-full,intellifold,intellifold-full,lasermpnn,nesso,openfold-3,protenix-constraint,protenix-mini,protenix-v2,psichic,rfd3,rfd4} ...]

positional arguments:
  {antifold,boltz,boltz-affinity,esmfold2-600,esmfold2-fast,esmfold2-full,intellifold,intellifold-full,lasermpnn,nesso,openfold-3,protenix-constraint,protenix-mini,protenix-v2,psichic,rfd3,rfd4}
                        One or more managed components

options:
  -h, --help            show this help message and exit
  --preview             Show the installer plan without starting it
  --yes                 Approve downloads and installation
  --json                Write structured output to stdout
```

## schema

```text
usage: studioctl schema [-h] [--profile {read,run}] tool

Print the exact schema and description of a deployed tool.

positional arguments:
  tool                  MCP tool name, named JSON command or workflow alias

options:
  -h, --help            show this help message and exit
  --profile {read,run}  Tool profile (default: run)

Example: studioctl schema predict
```

## predict

```text
usage: studioctl predict [-h] [--config CONFIG] [--project PROJECT]
                         [--model {boltz,esmfold2-600,esmfold2-600-mlx,esmfold2-fast,esmfold2-fast-mlx,esmfold2-full,esmfold2-full-mlx,intellifold,openfold-3,openfold-3-mlx,protenix-mini,protenix-v2}]
                         [--msa {empty,auto}] [--preview] [--yes]
                         [--allow-memory-override] [--json]
                         [fasta]

Prepare one monomer per FASTA record. Use JSON for complexes or advanced settings.

positional arguments:
  fasta                 Protein FASTA file (default: None)

options:
  -h, --help            show this help message and exit
  --config CONFIG       Existing prediction JSON request or executable recipe
                        (default: None)
  --project PROJECT     Project for FASTA inputs (default: default) (default: None)
  --model {boltz,esmfold2-600,esmfold2-600-mlx,esmfold2-fast,esmfold2-fast-mlx,esmfold2-full,esmfold2-full-mlx,intellifold,openfold-3,openfold-3-mlx,protenix-mini,protenix-v2}
                        Predictor for FASTA inputs (default: boltz) (default: None)
  --msa {empty,auto}    Alignment for FASTA inputs (default: empty) (default: None)
  --preview             Prepare and review the exact plan without queueing it
                        (default: False)
  --yes                 Approve submission without a prompt (default: False)
  --allow-memory-override
                        Explicitly approve a per-job memory override when used with
                        --yes (default: False)
  --json                Write structured output to stdout (default: False)

Example: studioctl predict target.fasta --model boltz --preview
```

## design

```text
usage: studioctl design [-h] --config CONFIG
                        [--planner {rfd4,rfd3-denovo,rfd3-partial,rfd3-motif,protein-hunter,nise,motif-beta,recipe}]
                        [--recipe RECIPE] [--preview] [--yes]
                        [--allow-memory-override] [--json]
                        {minibinder,nanobody,ligand,motif}

Review and submit a saved request through its existing Studio planner.

positional arguments:
  {minibinder,nanobody,ligand,motif}
                        Design goal

options:
  -h, --help            show this help message and exit
  --config CONFIG       JSON request or executable recipe, or - for stdin
  --planner {rfd4,rfd3-denovo,rfd3-partial,rfd3-motif,protein-hunter,nise,motif-beta,recipe}
                        Request contract (default: rfd4)
  --recipe RECIPE       App-exported RFD4 settings-only recipe to apply to the
                        supplied inputs
  --preview             Prepare and review the exact plan without queueing it
  --yes                 Approve submission without a prompt
  --allow-memory-override
                        Explicitly approve a per-job memory override when used with
                        --yes
  --json                Write structured output to stdout

Example: studioctl design minibinder --config campaign.json --preview
```

## optimise

```text
usage: studioctl optimise [-h] --config CONFIG
                          [--planner {rfd4,rfd3-denovo,rfd3-partial,rfd3-motif,protein-hunter,nise,motif-beta,recipe}]
                          [--recipe RECIPE] [--preview] [--yes]
                          [--allow-memory-override] [--json]

Review and submit a saved request through its existing Studio planner.

options:
  -h, --help            show this help message and exit
  --config CONFIG       JSON request or executable recipe, or - for stdin
  --planner {rfd4,rfd3-denovo,rfd3-partial,rfd3-motif,protein-hunter,nise,motif-beta,recipe}
                        Request contract (default: rfd4)
  --recipe RECIPE       App-exported RFD4 settings-only recipe to apply to the
                        supplied inputs
  --preview             Prepare and review the exact plan without queueing it
  --yes                 Approve submission without a prompt
  --allow-memory-override
                        Explicitly approve a per-job memory override when used with
                        --yes
  --json                Write structured output to stdout

Example: studioctl optimise --config campaign.json --preview
```

## config

```text
usage: studioctl config [-h] {new} ...

Generate a JSON starting point for an editable request.

positional arguments:
  {new}
    new       Write a draft request to stdout

options:
  -h, --help  show this help message and exit
```

## config new

```text
usage: studioctl config new [-h] {minibinder,nanobody,ligand,motif,optimise}

positional arguments:
  {minibinder,nanobody,ligand,motif,optimise}

options:
  -h, --help            show this help message and exit
```

## watch

```text
usage: studioctl watch [-h] [--timeout TIMEOUT] job_id

Follow job state, completed work and recorded telemetry. Ctrl+C only closes the
monitor.

positional arguments:
  job_id

options:
  -h, --help         show this help message and exit
  --timeout TIMEOUT  Maximum time in seconds (default: no deadline)
```

## export

```text
usage: studioctl export [-h] [--metric METRIC] [--hit-only] [--ascending]
                        [--max-per-family MAX_PER_FAMILY] [--predictor PREDICTOR]
                        [--role ROLE] [--rule METRIC COMPARISON THRESHOLD] --output
                        OUTPUT [--include-structures N] [--json]
                        run_id

Save an exact retrospective review or candidate archive.

positional arguments:
  run_id                Managed run ID from studioctl runs

options:
  -h, --help            show this help message and exit
  --metric METRIC       Metric to rank by (default: run's default score)
  --hit-only            Use saved hit verdicts
  --ascending           Rank lowest scores first in review mode
  --max-per-family MAX_PER_FAMILY
                        Keep at most N ranked candidates per starting family
  --predictor PREDICTOR
                        Restrict review to the indicated predictor
  --role ROLE           Restrict review to the indicated assessment role
  --rule METRIC COMPARISON THRESHOLD
                        Keep candidates passing a score rule, e.g. --rule ipsae_min
                        '>=' 0.8. Repeat to require all rules.
  --output OUTPUT       New ZIP path
  --include-structures N
                        Export the first N ranked candidates, with available
                        structures and sequences (1–100)
  --json                Write export receipt as JSON
```
