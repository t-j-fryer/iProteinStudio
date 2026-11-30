# Identify the code used for a job

Every new Studio job records the model/runtime revision and the Studio workflow release. The model revision identifies the upstream dependency. The workflow manifest records the release generation, numerical defaults and SHA-256 checksums of the three optimised adapters. App jobs store the identity in `snapshot.json`. CLI and MCP plans retain it in `code_snapshot.workflow_release`.

## Inspect an installation

Run `studioctl doctor` to see both the executable bridge’s workflow release and the shared installed release. The MCP tool `system_detect` reports the installed identity. Missing metadata indicates an unversioned installation. A checksum mismatch fails verification. Reconnect long-lived assistant sessions after updating their bridge.

## Numerical settings

ESMFold2 Full, Fast and Fast-600M use BF16 folding-trunk weights. Confidence records expose `trunk_weight_dtype` and `trunk_modules`. The explicit setting `IPROTEINSTUDIO_ESMFOLD2_TRUNK_DTYPE=float32` selects the older precision. Small confidence differences can change a borderline filter result. RFD4’s tiled gate and layout transpose, fused triangle output gate, transition-mask removal and in-place ReLU passed exact-output comparisons under the tested conditions.

## Reproduce a previous run

Accepted plans retain their scripts, runtimes and completed outputs. Updated app and headless installers check for older or conflicting generations before staging shared files. A new plan uses the new implementation. Compare timings across releases only after checking their recorded identities and settings.

When changing an adapter, increment the workflow generation, update the checksums and verify a fresh snapshot and packaged bundle. [Testing](TESTING.md) · [Qualification receipts](../../Validation/README.md)
