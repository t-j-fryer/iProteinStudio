# Software and benchmark evidence

| Start here | What it covers |
| --- | --- |
| [Memory benchmark](MEMORY_BENCHMARK.md) | 51 audited cells at 96, 164 and 370 residues on the reference M4 Max |
| [Engine implementations](ENGINE_IMPLEMENTATIONS.md) | Current package references, settings and runtime identity |
| [Workflow evidence](../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/references/evidence.md) | Workflow qualification and the limits of each test |
| [Automated tests](TESTING.md) | Offline contracts, native build and reproducibility checks |
| [Runtime qualification](../Validation/README.md) | Version-specific package, relocation and numerical-equivalence records |
| [Benchmarks and reproduction](../benchmarks/README.md) | Versioned measurements, analysis entry points and historical protocols |

For a run created in the app, open **Files & Settings** in Run Results. For
headless work, save the plan ID and digest and export the run record with
`studioctl export-run-record`. Record the framework and version for each
scientific stage as well as the Studio release tag. An application build date
alone does not identify the engine runtime or weights. [CLI reference](CLI.md)

The software citation uses the project name. Use the paper’s version and data
citations when reproducing a published result. [Software citation](../CITATION.cff)
