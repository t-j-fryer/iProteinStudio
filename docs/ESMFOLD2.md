# ESMFold2 predictors

Full can use a target MSA. Fast and Fast-600M are sequence-only predictors. Fast-600M uses a distinct checkpoint and encoder. Choose it explicitly when testing a smaller model. Full, Fast and Fast-600M belong to the same predictor family.

All three use 3 loops and 50 requested diffusion steps in the Studio defaults. Full accepts up to 128 supplied MSA rows. Full and Fast default to an unchunked transition and a 4,096 MiB allocator cache. Fast-600M defaults to unchunked with a 512 MiB cache. Its low-memory profile uses chunk size 32 and the same 512 MiB cache. Some published measurements labelled “standard” used 4,096 MiB; keep that distinction when comparing results.

Choose an installed model in **Predict** or a compatible refinement or verification stage. Full also supports the fixed-framework, CDR-only X-token route. The models lack a ligand affinity head. Boltz binding probability and a sequence–ligand model score are separate objectives. Check the specific workflow’s supported inputs before selecting a model for a ligand complex.

[Model settings](PREDICTION_PROFILES.md) · [Measured memory](reference/MEMORY_BENCHMARK.md) · [Model attribution](MODELS.md)
