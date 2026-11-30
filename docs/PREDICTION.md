# Predict a structure or complex

Use **Predict** to fold existing sequences. Paste chains separately, use a colon to separate chains in a sequence field, or import FASTA or CSV. Check the parsed chain identities, copy counts and total length before choosing a model.

For a natural protein, use an existing alignment or request one from a supported service. An explicit remote request can send the sequence off the Mac. For a designed chain, use single-sequence input. ESMFold2-Full can use an alignment; Fast and Fast-600M use sequence alone. A required alignment must be available for the job to proceed.

Select the engine and, where supported, a template and its chain mapping. A template guides a prediction. Check the resulting structure against the reference rather than assuming that its coordinates were preserved.

**Prediction accuracy & compute** controls the model-specific inference budget. Seeds and samples are separate controls. Use **Review & Run** to confirm the tasks, templates, alignment choices and estimated memory demand. In **Jobs**, open the completed run to inspect its structure, scores and saved profile.

[Model settings](PREDICTION_PROFILES.md) · [ESMFold2 variants](ESMFOLD2.md) · [Template inputs](reference/PREDICTION_TEMPLATES.md) · [Memory review](PERFORMANCE.md) · [Alignment privacy](../PRIVACY.md)

## Which predictor should I start with?

For a protein with a useful target alignment, choose a compatible alignment-aware engine such as ESMFold2-Full. For quick sequence-only protein runs, compare a Fast variant at the same seed and sample budget. Fast-600M also offers a low-memory profile. For a protein–ligand complex requiring the Boltz binding-probability output, select Boltz and enable the supported affinity assessment. Check template and molecule support for the particular workflow before transferring settings between engines. Model confidence is most informative alongside the predicted geometry and, where available, an experimental reference.

## How much storage does the predictor need?

| Runtime package | macOS minimum | Archive download (GB) | Installed payload (GB) |
| --- | --- | ---: | ---: |
| Boltz-2 | 14.0 | 0.302 | 1.143 |
| IntelliFold | 14.0 | 0.283 | 1.071 |
| Protenix v2 / Mini | 26.0 | 0.303 | 0.957 |
| Protenix Constraint | 14.0 | 0.301 | 0.956 |
| OpenFold3 | 26.2 | 0.354 | 1.292 |
| ESMFold2 family | 26.2 | 0.349 | 1.238 |

These are the released Apple-silicon runtime packages, in decimal GB. The installed column sums regular-file lengths from the matching verified package inventory. Model checkpoints, databases, temporary installation space and results are additional. For the much larger ESM encoder downloads, see [ESMFold2 storage](ESMFOLD2.md#plan-storage-before-installing). The [release manifest](../Sources/iProteinStudio/Resources/pipeline/scripts/runtime_releases.json) identifies each package and inventory. See [measured memory use](reference/MEMORY_BENCHMARK.md) for running requirements.
