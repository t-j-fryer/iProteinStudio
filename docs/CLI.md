# Run iProteinStudio from the command line

Install and run workflows in Terminal or over SSH. The installed `studioctl`
uses the same validated requests, shared queue and saved results as the app.
It runs locally without an app session or a connected MCP client.
[Headless installation](reference/HEADLESS_INSTALL.md)

## Start with the installed CLI

From an extracted source archive or checkout, install the CLI and control
runtime, then choose the optional engines you need.

```bash
bash install.sh --stage-only
export PATH="$HOME/.iproteinstudio/bin:$PATH"
studioctl setup
studioctl engines list
studioctl engines install boltz
```

The installer command shows the selected components and asks before queuing
downloads. Follow the returned job ID with `studioctl watch JOB_ID`. Once
installation completes, try the bundled T4 lysozyme sample.

```bash
studioctl predict Sources/iProteinStudio/Resources/examples/t4_lysozyme/target.fasta \
  --model boltz --project demo
studioctl jobs --table
studioctl watch JOB_ID
studioctl runs --project demo
studioctl results RUN_ID --summary
```

The FASTA shortcut creates one monomer prediction per record, uses Boltz by
default, and disables remote alignment by default. Choose `--msa auto` to
allow the selected engine's normal MSA policy, or use `--config REQUEST.json`
for complexes, templates, imported alignments or explicit model settings.

### Preview and submit a saved workflow

```bash
studioctl project-create demo
studioctl config new minibinder > campaign.json
studioctl schema design
studioctl design minibinder --config campaign.json --preview
```

Fill in the draft's target path and project before previewing. Use
`design nanobody`, `design ligand`, `design motif` or `optimise` for the
other intentions. The default request contract is RFD4. To use an existing
request for another planner, pass `--planner` with the matching name, such
as `rfd3-denovo`, `rfd3-motif`, or `protein-hunter`. Executable v2 recipes can
be passed directly as `--config`. For an app-exported settings-only RFD4 recipe,
pass `--recipe RECIPE.json` alongside the config with project and input
material. Explicit request fields take precedence over recipe settings.
`recipe-inspect` validates settings-only recipes for any supported app route.
[Command reference](reference/CLI_REFERENCE.md) · [RFD4 request fields](reference/RFD4.md)

A preview validates and saves the exact plan and its memory review. Running the
command without `--preview` in a terminal displays that run's review and asks
before queueing it. If admission requires an override, the prompt names the
override, applies to that plan only, and defaults to No. In scripts, pass
`--yes` to submit. If an override is needed, review the stated reason and
supply both `--yes` and `--allow-memory-override` for that specific job.
Without interactive or explicit approval the command exits after preview.
`--json` writes the plan or job to stdout and keeps review text on stderr.

### Follow and export results

```bash
studioctl watch JOB_ID
studioctl wait JOB_ID --until-complete --timeout 3600
studioctl results RUN_ID --rank --metric ipsae_min --limit 20
studioctl results RUN_ID --format csv > designs.csv
studioctl export RUN_ID --output results.zip
studioctl export RUN_ID --include-structures 20 --output shortlist.zip
```

Ctrl+C closes the monitor. Manage the job independently with `job-status`,
`cancel`, and `resume`. `wait --until-complete` emits the final or timed-out
state as JSON and exits with 0 for completion, 1 for failure or cancellation,
2 for a command error, 124 for timeout, and 130 if interrupted. Omit the
timeout to wait indefinitely. The original `wait` is a bounded poll that
can also return on a status change, with a 30-second default and a 55-second cap.

The original `results RUN_ID --metric METRIC` performs a bounded row scan and
summarizes that metric. Use `--rank` or `--format table` to rank across the
whole managed snapshot and show up to 100 rows. Use `--summary` for counts,
available metrics and cycle medians, or `--format csv` to export the full
selection subject to the existing archive size limit. Review and export can use
`--hit-only` for saved verdicts, or repeated `--rule METRIC COMPARISON THRESHOLD`
filters. `--ascending`, `--max-per-family`, `--predictor` and `--role` control
the review scope and order. The default ZIP includes sequences and scores in
CSV plus source-aware review JSON. `--include-structures N` saves a bounded
ranked shortlist with candidate coordinates, sequences and score provenance.
Exports require a new output path.

## Automation and worked examples

The existing JSON commands accept a request file or `-` for standard input. Use `studioctl schema COMMAND` for one contract, `studioctl tools --profile run` for the complete registry, and `studioctl call TOOL request.json --profile run` for direct calls. Named plan commands return the ID and complete digest used by `start`.

[Complete command reference](reference/CLI_REFERENCE.md) · [Assistant access](AI_ASSISTANTS.md) · [Jobs](JOBS.md)

[Runnable example requests](../examples/README.md) cover prediction, minibinders, framework nanobodies, small-molecule NISE and review of a completed run. Each lists its required components.
