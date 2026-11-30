# Try a workflow from the terminal

These requests use the bundled T4 lysozyme structure or fluorescein derivative. Start in the source checkout after [installing the CLI](../docs/CLI.md). Create the demo workspace once. Copy the target into the managed workspace and run the examples from that directory so the relative input is available to the planner.

```sh
checkout="$PWD"
studio="$HOME/.iproteinstudio/bin/studioctl"
"$studio" project-create demo
cd "$HOME/.iproteinstudio/projects/demo"
cp "$checkout/Sources/iProteinStudio/Resources/examples/t4_lysozyme/target.pdb" target.pdb
```

| Task and request | Plan command | Required components |
| --- | --- | --- |
| [Predict T4 lysozyme](prediction/request.json) from its sequence | `plan-prediction` | Boltz structure predictor |
| [Design a minibinder](minibinder/request.json) against chain B | `plan-rfd4` | RFD4, SolubleMPNN and ESMFold2-Full |
| [Redesign nanobody CDRs](nanobody/request.json) against the same site | `plan-rfd4` | RFD4, the supplied VHH framework, AbMPNN and ESMFold2-Full |
| [Search for a fluorescein binder](small_molecule/request.json) with dedicated NISE | `plan-nise` | Boltz with affinity assets and LASErMPNN |
| [Review saved designs](results_review/request.json) by minimum directional ipSAE | `review-results` | A completed local run with interface scores |

For example, prepare the minibinder plan:

```sh
"$studio" plan-rfd4 "$checkout/examples/minibinder/request.json"
```

Inspect the normalised inputs, memory decision, required engines and prediction budget. To submit, use the actual plan ID and SHA-256 in `studioctl start PLAN_ID PLAN_SHA256`. Use `studioctl job-status JOB_ID` for the returned job and `studioctl runs --project demo` to find completed runs. The request files use the default enforced memory policy. An unmatched profile can require explicit memory review before admission.

For the [review request](results_review/request.json), replace the example fixture run ID with your completed run ID. Run `studioctl list-candidates` with a JSON file containing just that run ID, then add the returned `snapshot_sha256` to your review request. Use the same request with `review-results` and `export-results` to filter and export the same snapshot. The examples are tested against the packaged schemas and the scientific request normalisers; a completed fixture exercises review and export without a model download.
