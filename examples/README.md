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

Inspect the normalised inputs, memory decision, required engines and prediction budget. To submit, use the actual plan ID and SHA-256 in `studioctl start PLAN_ID PLAN_SHA256`. Use `studioctl job-status JOB_ID` for the returned job and `studioctl runs --project demo` to find completed runs. The request files use the default enforced memory policy. The current CLI refuses RFD4 planning under that policy because its design memory requirement is uncalibrated. If you review the workload and choose to proceed, copy the request and add a top-level `"memory_policy": "override"` beside `"project"`. Run the same plan command with your copy. Inspect the recorded override and use the ID and digest from that plan.

For the [review request](results_review/request.json), replace the example fixture run ID with your completed run ID. Run `studioctl list-candidates` with a JSON file containing just that run ID, then add the returned `snapshot_sha256` to your review request. Use the same request with `review-results` and `export-results` to filter and export the same snapshot.

## What the example tests cover

All five request files pass their packaged schemas. For both RFD4 examples, the offline test creates the project, copies the bundled target, runs the actual CLI planner from the project directory and checks the prediction budget. It exercises default memory refusal, explicit override and queue registration with the returned ID and digest. Test assets stand in for the engines, and the test stops before launching a worker. The prediction and NISE requests have input checks; the NISE test also runs its scientific normaliser. The results example reviews and exports a completed fixture. These checks do not run scientific inference or measure binding.
