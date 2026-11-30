# Prediction settings

Open **Prediction accuracy & compute** to review per-engine settings. Seeds and samples are separate controls. A supplied MSA depth includes the query. Full uses an alignment where requested; the Fast variants are sequence-only. The job records the resolved profile. Resuming a job uses its saved settings.

| Engine ID | MSA depth | Requested steps | Recycles or loops |
| --- | ---: | ---: | ---: |
| `boltz` | 128 | 25 | 3 |
| `intellifold` | 128 | 25 | 10 |
| `intellifold-full` | 128 | 25 | 10 |
| `protenix-v2` | 128 | 25 | 10 |
| `protenix-mini` | 128 | 5 | 4 |
| `protenix-constraint-v0.5` | 128 | 25 | 10 |
| `openfold-3-mlx` | 128 | 25 | 3 |
| `esmfold2-full-mlx` | 128 | 50 | 3 |
| `esmfold2-fast-mlx` | 0 | 50 | 3 |
| `esmfold2-600-mlx` | 0 | 50 | 3 |

Boltz affinity has a separate budget of 50 requested steps and one sample. For ESMFold2, the requested steps identify the sampler budget; they do not count individual model calls. [Source defaults](../Sources/iProteinStudio/Resources/pipeline/scripts/prediction_profiles.json) · [ESMFold2 memory controls](ESMFOLD2.md) · [Templates](reference/PREDICTION_TEMPLATES.md)
