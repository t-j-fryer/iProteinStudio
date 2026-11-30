# ESMFold2 predictors

Full can use a target MSA. Fast and Fast-600M are sequence-only predictors. Fast-600M uses a distinct checkpoint and encoder. Choose it explicitly when testing a smaller model. Full, Fast and Fast-600M belong to the same predictor family.

All three use 3 loops and 50 requested diffusion steps in the Studio defaults. Full accepts up to 128 supplied MSA rows. Full and Fast default to an unchunked transition and a 4,096 MiB allocator cache. Fast-600M defaults to unchunked with a 512 MiB cache. Its low-memory profile uses chunk size 32 and the same 512 MiB cache. Some published measurements labelled “standard” used 4,096 MiB; keep that distinction when comparing results.

Choose an installed model in **Predict** or a compatible refinement or verification stage. Full also supports the fixed-framework, CDR-only X-token route. The models lack a ligand affinity head. Boltz binding probability and a sequence–ligand model score are separate objectives. Check the specific workflow’s supported inputs before selecting a model for a ligand complex.

[Model settings](PREDICTION_PROFILES.md) · [Measured memory](reference/MEMORY_BENCHMARK.md) · [Model attribution](MODELS.md)

## Plan storage before installing

All three variants share the **0.349 GB** Apple-silicon runtime download (macOS **26.2** or later). Its verified package inventory contains **1.238 GB** of regular-file payload before model downloads. Sizes here use decimal GB. The head and encoder files are stored separately and shared assets are installed once.

| Predictor | Encoder weights | Folding weights | Target MSA |
| --- | ---: | ---: | --- |
| Full | 25.41 GB shared ESMC-6B | 0.940 GB | Yes |
| Fast | Same ESMC-6B | 0.755 GB | No |
| Fast-600M | 2.300 GB separate encoder | 0.716 GB | No |

Allow another **0.417 GB** for the shared chemical component dictionary, plus configuration files, download staging and your results. Runtime archive bytes come from the [release manifest](../Sources/iProteinStudio/Resources/pipeline/scripts/runtime_releases.json). Weight sizes are the installed lengths of the files listed in the [asset manifest](../Sources/iProteinStudio/Resources/pipeline/scripts/runtime_assets.json). Disk space differs from peak running memory. Compare the [measurements on three protein sizes](reference/MEMORY_BENCHMARK.md) before choosing a profile.
