# Three-size memory measurements

Audited cells: 51. Sizes are SUMO (96 aa), T4 lysozyme (164 aa), and MBP (370 aa) for prediction and sequence design. RFD3 and RFD4 use independent unconditioned monomers of the same lengths. Sampled process-tree physical footprint (GiB) on the 64 GiB M4 Max. The prediction table uses the larger observed cold-load and first-request peak. One independent cell per engine and length. A dash means no audited observation.

## Prediction

| Engine or preset | 96 aa | 164 aa | 370 aa |
|---|---:|---:|---:|
| boltz | 4.79 | 4.76 | 9.69 |
| esm600_default_bf16 | 5.89 | 5.95 | 6.74 |
| esm600_low_memory_bf16 | 5.94 | 5.89 | 6.48 |
| esm600_standard_bf16 | 6.69 | 7.35 | 9.60 |
| esm_fast_bf16 | 18.92 | 19.36 | 20.07 |
| esm_full_bf16 | 19.90 | 19.67 | 22.30 |
| intellifold_flash | 4.31 | 4.34 | 7.44 |
| intellifold_full | 7.75 | 8.31 | 15.32 |
| openfold3 | 7.70 | 7.72 | 16.02 |
| protenix_constraint | 6.85 | 6.83 | 9.80 |
| protenix_mini | 4.85 | 4.91 | 7.90 |
| protenix_v2 | 7.61 | 7.62 | 16.72 |

## Backbone

| Engine or preset | 96 aa | 164 aa | 370 aa |
|---|---:|---:|---:|
| rfd3 | 4.42 | 10.65 | 42.58 |
| rfd4 | 4.66 | 4.65 | 6.73 |

## Sequence

| Engine or preset | 96 aa | 164 aa | 370 aa |
|---|---:|---:|---:|
| ligand_mpnn | 0.22 | 0.22 | 0.94 |
| protein_mpnn | 0.22 | 0.29 | 0.36 |
| soluble_mpnn | 0.26 | 0.30 | 0.23 |

Footprint and allocator counters are recorded separately. Three lengths and one request per cell do not establish a portable scaling curve or a safe RAM limit.

The app, CLI, and MCP use matching single-run references within 96–370 residues. For an intermediate size the review identifies the next measured size. Existing fitted admission policies retain their settings and ranges. The RFD3 and MPNN rows document isolated stages only. [RAM review](MEMORY_ESTIMATES.md) · [Admission rules](MEMORY_SAFETY.md)
