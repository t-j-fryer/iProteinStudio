# Run iProteinStudio from the command line

Install and run workflows in Terminal or over SSH. The installed `studioctl`
uses the same validated requests, shared queue and saved results as the app.
It runs locally without an app session or a connected MCP client.
[Headless installation](reference/HEADLESS_INSTALL.md)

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

## Plan a design and review its results

Use `studioctl guide rfd4` to inspect the workflow and `studioctl tools --profile run` for the request schema. Save the request as JSON and run `studioctl plan-rfd4 request.json`. Review the planned stages and inputs before submitting the returned ID and digest with `start`. Use `results RUN_ID` to inspect the saved datasets. For candidate-level exports, obtain the candidate IDs and snapshot from `list-candidates`.

[Complete command reference](reference/CLI_REFERENCE.md) · [Assistant access](AI_ASSISTANTS.md) · [Jobs](JOBS.md)

[Runnable example requests](../examples/README.md) cover prediction, minibinders, framework nanobodies, small-molecule NISE and review of a completed run. Each lists its required components.
