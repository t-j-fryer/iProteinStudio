# Using iProteinStudio

## Get started

Install the [Mac app](INSTALL_UNSIGNED_BETA.md), then [open the example or make your first prediction](QUICKSTART.md). For a machine you access over SSH, use the [headless installer](reference/HEADLESS_INSTALL.md).

## Scientific workflows

| Task | Guide |
| --- | --- |
| Predict an existing sequence or assembly | [Structure prediction](PREDICTION.md), [model settings](PREDICTION_PROFILES.md) and [ESMFold2 variants](ESMFOLD2.md) |
| Design a protein interface | [Minibinders and search strategies](BINDERS.md) |
| Preserve a framework while designing its loops | [Nanobodies](NANOBODY_DESIGN.md) |
| Design around a ligand or retain a linker exit | [Small-molecule binders and NISE](SMALL_MOLECULE.md) |
| Preserve part of a known structure | [Motif scaffolding](MOTIF_BETA.md) |

## Run and interpret work

- [Jobs and troubleshooting](JOBS.md) covers progress, interruption and recovery.
- [Memory and performance](PERFORMANCE.md) explains the run-specific memory review and its measured limits.
- [Results and export](RESULTS.md) describes confidence, contacts, families and shortlists.
- [Command line](CLI.md) and [AI assistants](AI_ASSISTANTS.md) describe two other ways to use Studio.

## Models and implementation

[Model attribution](MODELS.md) · [Benchmark evidence](../benchmarks/README.md) · [RFD4 reference](reference/RFD4.md) · [Architecture](developer/ARCHITECTURE.md) · [Contributing](../CONTRIBUTING.md)

For implementation details, see [runtime installation](developer/PORTABLE_RUNTIME_IMPLEMENTATION.md), [adapter identity](developer/ENGINE_IMPLEMENTATIONS.md), [resident inference](developer/RESIDENT_INFERENCE.md), [test coverage](developer/TESTING.md) and [updates](developer/UPDATES_AND_RELEASES.md).
