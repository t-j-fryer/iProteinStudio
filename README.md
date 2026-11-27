# iProteinStudio

iProteinStudio runs protein structure prediction and design on Apple-silicon
Macs. Use the native app, the standalone command line, or an optional MCP
assistant. All three use the same engines, job queue, and saved results.

**[Download iProteinStudio](https://github.com/t-j-fryer/iProteinStudio/releases)** ·
**[First workflows](docs/QUICKSTART.md)** · **[CLI](docs/CLI.md)** ·
**[MCP setup](docs/AI_ASSISTANTS.md)** · **[Full documentation](docs/README.md)**

Current release **0.2.46 (build 117)** · **CLI/MCP bridge 65**.
[Release notes](CHANGELOG.md#0246-build117)

## Get started

| How you want to work | Start here |
| --- | --- |
| **Native app** | Download the Apple-silicon DMG from the app release, move iProteinStudio to Applications, and select the engines you need. The built-in T4 lysozyme example opens before engine installation. |
| **Command line or SSH** | Download and extract the release source archive. Run `bash install.sh --with-boltz` for a prediction setup, `bash install.sh --base` for the standard design setup, or `bash install.sh --stage-only` for CLI/MCP setup without model weights. |
| **Assistant via MCP** | Use the **AI** toolbar button or the headless setup instructions. Choose **read** for review or **run** for planning and execution. |

[App installation](docs/INSTALL_UNSIGNED_BETA.md) ·
[Headless installation](docs/HEADLESS_INSTALL.md) ·
[Assistant setup](docs/AI_ASSISTANTS.md)

The app requires macOS 14 or later. Engines have separate requirements.
Protenix v2/Mini packages require macOS 26.0 or later. Studio's supported
RFD3, RFD4, OpenFold3 and ESMFold2 packages require macOS 26.2 or later.
The complete base setup uses macOS 26.2 or later. Portable installation
works without developer tools, Homebrew or a separate Python installation.
Engine software and model weights download separately and are checked before
activation. The released app is ad hoc signed. Sparkle verifies the update
archive signature. [macOS support](docs/MACOS_SUPPORT.md) ·
[Update and signing details](docs/UPDATES_AND_RELEASES.md)

## What you can do

| Workflow | What Studio supports |
| --- | --- |
| **Predict structures** | Fold complete sequences and assemblies, use FASTA or CSV batches, and configure alignments and templates for compatible engines. |
| **Design from a backbone** | Choose RFD3 or RFD4 in the same setup. Generator-specific settings include protein and small-molecule binders, partial diffusion and structural motif scaffolding. RFD4 adds fixed-framework nanobodies, inverse folding and native annotated inputs. |
| **Explore sequences** | Run fixed, iterative, greedy or beam search on compatible RFD4 designs. Use completed complexes from RFD3 or Protein Hunter as starts for a separate greedy or beam run. Choose the sequence designer, structure predictor, ranking metric and budget. |
| **Use Protein Hunter** | Select a compatible X-token initializer and complete-sequence refinement engine, or use RFD3 initialization for supported protein designs. |
| **Scaffold a motif** | Select exact residues and atoms in a structure, including one prepared from sequence. For guided RFD4 inputs, retain partners and choose apo, holo or both, with optional mapped RMSD hit gates. The template-guided Boltz benchmark uses catalog motifs. |
| **Design for a small molecule** | Inspect and select ligand atoms, specify conditioning and optional geometry checks, and use compatible predictors. NISE supports iterative selection with Boltz structure and affinity scores or experimental NESSO/PSICHIC scoring. |
| **Reuse a workflow** | Configure stages in a form or visual canvas. Save a workflow button or export a settings-only recipe to share. Attach project inputs before running an imported recipe. |

For RFD4 sequence search, nanobody design offers **AbMPNN and AntiFold**.
Small-molecule design offers **LASErMPNN and LigandMPNN**. Relevant engines,
weights and inputs must be available before a job starts. RFD3 fixed-framework
nanobody generation and general coordinate-template-guided X-token motif
generation are outside the supported routes.
[RFD4](docs/RFD4.md) · [Protein Hunter](docs/PROTEIN_HUNTER_STAGES.md) ·
[NISE](docs/NISE.md) · [Motif benchmark](docs/MOTIF_BETA.md)

Structure predictors include Boltz-2, IntelliFold v2 Flash/full, Protenix v2/Mini,
OpenFold3/MLX, and ESMFold2 Full, Fast and Fast-600M MLX. Fast and Fast-600M
are sequence-only. Full can use supported alignment inputs. Affinity and
template guidance depend on the selected engine and task.
[Engine compatibility and versions](docs/ENGINE_IMPLEMENTATIONS.md) ·
[Prediction profiles](docs/PREDICTION_PROFILES.md) · [ESMFold2](docs/ESMFOLD2.md)

## Review and export results

Review score distributions and cycle medians, filter hits retrospectively,
rank by a chosen metric, and cap matches per starting family. Expand backbone
families to see all, passing and retained candidates per cycle, then open a
candidate directly from the plot. Add filtered candidates to a shortlist in
bulk, compare poses or cluster structures using explicit fit and measurement
chains. Export scored sequences as CSV or choose which inputs, structures,
settings and review records to include in a ZIP.

The app shows scores next to a resizable viewer. Use Illustration, Paper
pocket or Molart for different display needs, and open saved structures in an
optional external viewer. ChimeraX scripts apply the manuscript display style.
Spatial review can filter saved poses by epitope residue or ligand atom
distance, ligand burial and verified geometry receipts.
[Results review](docs/RESULTS_REVIEW.md) ·
[Spatial review](docs/RESULTS_SPATIAL_REVIEW.md) · [Molart](docs/MOLART_VIEWER.md)

## Use the command line on its own

After headless installation, run these commands in Terminal or over SSH.

```bash
studio="$HOME/.iproteinstudio/bin/studioctl"
"$studio" doctor
"$studio" detect
"$studio" project-create demo
"$studio" guide prediction
```

Use a named `plan-*` command with a JSON request, review the frozen inputs and
settings, and pass the returned `id` and `sha256` to `studioctl start`. Use
`job-status` or `wait` to follow it and `resume` where supported. Use
`list-candidates`, `review-results`, `backbone-progression`,
`compare-structures`, and the export commands to work with saved results
without opening the app or starting an MCP server.

`studioctl tools --profile run` prints the installed request schemas.
`studioctl call TOOL request.json --profile run` exposes every supported run
tool. Request files can be replaced by `-` to read JSON from standard input.
The app's interactive controls stay in the app. Workflow inputs, scores,
structure comparisons and portable exports are accessible from the terminal.
[CLI examples and command map](docs/CLI.md#start-with-the-installed-cli)

## Jobs, storage and privacy

Projects, model assets and job records live outside the app under
`~/.iproteinstudio` by default. Jobs keep their frozen inputs and runtime
bindings, and continue when the app closes. Studio discovers CLI-created runs
in History. The GUI can review fitted memory estimates before submission.
The CLI reports memory estimates and admission separately. Some stages still
have uncalibrated admission and require an explicit per-plan decision.

Inference runs locally. Optional remote alignment searches send the relevant
sequence to the configured service. Installing MCP leaves execution permissions
under the selected profile. Confidence, retrospective hit filters and motif RMSD
are computational checks. [Job queue](docs/JOB_QUEUE.md) ·
[Memory estimates](docs/MEMORY_ESTIMATES.md) · [Privacy](PRIVACY.md)

## Acknowledgements and scientific attribution

Studio builds on the work of the researchers and maintainers below. Please cite
the original methods and models used in your runs, as well as Studio when
appropriate. Model authorship, Apple-silicon implementation and workflow
integration are distinct contributions.

| Contribution used in Studio | Original projects and contributors |
| --- | --- |
| X-token hallucination and alternating sequence/structure design | [Protein Hunter](https://github.com/yehlincho/Protein-Hunter), Yehlin Cho, Griffin Rangel, Gaurav Bhardwaj, Sergey Ovchinnikov and contributors |
| Neural iterative selection–expansion | [NISE](https://github.com/polizzilab/NISE), the Polizzi laboratory and contributors; Studio's ligand integration and extensions retain versioned provenance |
| Protein and ligand structure prediction; ligand affinity | [Boltz-2](https://github.com/jwohlwend/boltz), the Boltz authors and contributors |
| IntelliFold v2 Flash/full | [IntelliFold](https://github.com/IntelliGen-AI/IntelliFold), IntelliGen-AI and contributors |
| Protenix v2, Mini and Constraint | [Protenix](https://github.com/bytedance/Protenix), the ByteDance Protenix team and contributors |
| OpenFold3 and its Apple-silicon implementation | [OpenFold3](https://github.com/aqlaboratory/openfold-3), the OpenFold team and contributors; [openfold-3-mlx](https://github.com/latent-spacecraft/openfold-3-mlx), Geoffrey Taghon (latent-spacecraft) and contributors |
| ESMFold2 Fast/Full and ESMC | [Biohub ESM](https://github.com/Biohub/esm), the Biohub model authors; [MLX port](https://github.com/faustomilletari/mlx-lm) by Fausto Milletari and contributors |
| ESMFold2Fast-600M and ESM++ encoder | [Synthyra ESMFold2-600](https://huggingface.co/Synthyra/ESMFold2-600), [ESM++](https://huggingface.co/Synthyra/ESMplusplus_large) and [FastPLMs](https://github.com/Synthyra/FastPLMs), Synthyra and contributors, adapted using the ESMFold2 MLX port above |
| RFdiffusion3 | [RFdiffusion3 / Foundry](https://github.com/RosettaCommons/foundry), the Institute for Protein Design / RosettaCommons and collaborators; [rfd3-mlx](https://github.com/javierbq/rfd3-mlx), javierbq and contributors |
| RFD4 | [RFD4-Proteina](https://github.com/RosettaCommons/RFD4-Proteina), the Institute for Protein Design / RosettaCommons and collaborators; [RFD4-Proteina-prep](https://github.com/NVIDIA/RFD4-Proteina-prep), NVIDIA and contributors; [Diffusers](https://github.com/huggingface/diffusers), Hugging Face and contributors |
| ProteinMPNN, SolubleMPNN and LigandMPNN | [ProteinMPNN](https://github.com/dauparas/ProteinMPNN) and [LigandMPNN](https://github.com/dauparas/LigandMPNN), Justas Dauparas and collaborators |
| Antibody sequence design | [AbMPNN](https://zenodo.org/records/8164693), Frédéric A. Dreyer, Daniel Cutting, Constantin Schneider, Henry Kenlay and Charlotte M. Deane; [AntiFold](https://github.com/oxpig/AntiFold), the Oxford Protein Informatics Group and collaborators. The approved equivalent AbMPNN serialization is credited to [Mosaic](https://github.com/escalante-bio/mosaic) |
| Ligand-conditioned sequence design and packing | [LASErMPNN](https://github.com/polizzilab/LASErMPNN), the Polizzi laboratory and contributors |
| Sequence–ligand screening | [NESSO](https://github.com/recursionpharma/nesso), Recursion and contributors; [PSICHIC](https://github.com/huankoh/PSICHIC), Huan Koh and collaborators; their ESM-2 features build on [Meta's ESM](https://github.com/facebookresearch/esm) |
| Interface scoring | [ipSAE](https://github.com/DunbrackLab/IPSAE), Roland Dunbrack's laboratory |
| Atomic motif benchmark inputs | [RFdiffusion2 AME benchmark](https://github.com/RosettaCommons/RFdiffusion2), the Institute for Protein Design / RosettaCommons and collaborators |

We also thank the maintainers of [PyTorch](https://github.com/pytorch/pytorch),
[MLX](https://github.com/ml-explore/mlx), [MLX-LM](https://github.com/ml-explore/mlx-lm),
[Transformers](https://github.com/huggingface/transformers),
[NumPy](https://numpy.org/), [SciPy](https://scipy.org/),
[Biopython](https://biopython.org/), [Biotite](https://www.biotite-python.org/),
[Gemmi](https://gemmi.readthedocs.io/), [RDKit](https://www.rdkit.org/),
[ColabFold](https://github.com/sokrypton/ColabFold),
[MMseqs2](https://github.com/soedinglab/MMseqs2) and
[Kalign](https://github.com/TimoLassmann/kalign) for the numerical, structural,
chemical and alignment infrastructure. Structure/reference data and optional
discovery use [wwPDB](https://www.wwpdb.org/) and [RCSB PDB](https://www.rcsb.org/),
including the Chemical Component Dictionary. Manuscript secondary-structure
analyses use [DSSP](https://github.com/PDB-REDO/dssp).

The desktop app uses [Sparkle](https://github.com/sparkle-project/Sparkle) for
updates, [py2Dmol](https://github.com/sokrypton/py2Dmol) and
[3Dmol.js](https://github.com/3dmol/3Dmol.js) for molecular views, RDKit MinimalLib
for ligand depiction, and [uv](https://github.com/astral-sh/uv) for runtime setup.
Swift, SwiftUI and Metal are provided by Apple. The
[Model Context Protocol](https://modelcontextprotocol.io/) and its contributors
provide the assistant interoperability standard.

Studio contributes the native interface, portable installation, workflow
integration, scheduling, recovery, provenance and documented search extensions.
Acknowledgement does not imply upstream endorsement. Exact pins, adaptations and
licence notices are retained in [third-party notices](THIRD_PARTY_NOTICES.md),
[the pipeline notices](Sources/iProteinStudio/Resources/pipeline/THIRD_PARTY_NOTICES.md)
and the runtime/model manifests. Model weights remain separate downloads under
their original terms.

## Development

Building Studio from source requires the macOS Swift toolchain and SDK; this is
separate from running a downloaded app or installing portable engines.

```bash
./build_app.sh
open build/iProteinStudio.app
```

Start with [Architecture](ARCHITECTURE.md), [Testing](docs/TESTING.md) and
[CLI/MCP](docs/CLI.md). Scientific implementations originate upstream; Studio
owns integration, reproducible requests, installation, job management and UI.

Measured performance and qualification limits are recorded in the
[Lab Book](LAB_BOOK.md). Memory requirements depend on the model and input size.

[Support](SUPPORT.md) · [Security](SECURITY.md) · [Licensing](LICENSING.md) ·
[Third-party notices](THIRD_PARTY_NOTICES.md)
