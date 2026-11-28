# iProteinStudio

**Protein design on your own computer.**

We developed iProteinStudio because we want designing a protein to become a routine part of solving problems in biology, medicine and biotechnology. The models available to us are already remarkably powerful, but installing and running them, combining them into workflows and making sense of the resulting designs can still require considerable computational expertise.

With iProteinStudio, you can predict protein structures, design new proteins and optimise existing designs on an Apple-silicon Mac. The app brings the models together in a single graphical interface, manages their installation and lets you specify the properties you want to design for. You do not need to write code. If you prefer to work in a terminal or use an AI assistant, the same workflows and results are accessible through the standalone command line and the Model Context Protocol (MCP).

**[Trusted beta releases](https://github.com/t-j-fryer/iProteinStudio/releases)** · **[Installation](docs/INSTALL_UNSIGNED_BETA.md)** · **[First workflows](docs/QUICKSTART.md)** · **[Documentation](docs/README.md)**

Current beta **0.2.47 (build 120)** · CLI/MCP bridge 66 · [Release notes](CHANGELOG.md#0247-build120)

> **Release status** · The trusted beta uses ad hoc code signing and signed Sparkle updates. [Installation](docs/INSTALL_UNSIGNED_BETA.md) · [Licensing](LICENSING.md)

## What can I do with iProteinStudio?

| What you want to do | How iProteinStudio can help |
| --- | --- |
| Predict a structure | Predict the structure of a protein or complex, or run a batch of predictions from FASTA or CSV files. |
| Design a new binding protein | Generate minibinders or nanobodies against a protein target, with the option of specifying an epitope where the generator supports it. |
| Improve a design | Redesign sequences on a fixed backbone or alternate sequence design and structure prediction, using iterative, greedy or beam search in compatible workflows. |
| Design a small-molecule binder | Specify the atoms that should contact the protein, those that should remain exposed and the attachment site for a linker. |
| Scaffold a functional motif | Select the residues and atoms to preserve and use the supported RFD4 or other motif workflows to build a scaffold around them. |
| Build your own workflow | Choose compatible models and selection criteria, configure the stages using a form or a visual canvas, and save a reusable recipe. |
| Choose designs to test | Inspect structures and confidence scores, follow the progress of individual starting families, compare or cluster designs and export a shortlist. |

The individual capabilities depend on the models and settings you choose. For example, RFD4 supports fixed-framework nanobody generation, whereas this is not exposed for RFD3. See the [workflow documentation](docs/README.md) for the supported combinations.

![The iProteinStudio Design landing page with native and beam-search options for minibinders, nanobodies, and small-molecule binders](docs/images/design-chooser.png)

*The Design landing page in iProteinStudio 0.2.47.*

<details>
<summary>See the custom workflow options</summary>

![Custom workflow options for monomers, minibinders, nanobodies, small-molecule binders, motif scaffolding and structure optimization, with NISE and Protein Hunter shortcuts](docs/images/design-custom-workflows.png)

</details>

## Getting started

### Using the Mac app

For trusted-beta evaluators, the [app installation guide](docs/INSTALL_UNSIGNED_BETA.md) describes how to install the DMG from the official release and approve its first launch on macOS. Once the app is open, you can explore a saved T4 lysozyme structure without downloading any models, or choose to install the engines needed for your first prediction or design.

The app manages the installation of the supported engines and their dependencies. The portable engine packages do not require Xcode, Homebrew or a separate Python installation. Model weights and engine runtimes are downloaded separately, so you can install the models that you need rather than download everything at once.

The [example workflows](docs/EXAMPLES.md) include an offline prediction and a saved structure you can inspect immediately. The [first workflows guide](docs/QUICKSTART.md) explains how to make a prediction, design a protein binder, configure a small-molecule design and inspect the results. We recommend starting with a small test run before committing to a large design campaign.

### Which Mac do I need?

The application requires an M-series Mac running macOS 14 or later. The individual engine packages have their own requirements:

| Engine or component | Minimum supported macOS version |
| --- | --- |
| iProteinStudio application | 14.0 |
| Boltz-2, IntelliFold and several sequence designers | 14.0 |
| Protenix v2 and Mini | 26.0 |
| RFD3, RFD4, OpenFold3 and ESMFold2 | 26.2 |

The complete recommended design setup currently requires macOS 26.2 or later. These are requirements of the supported packages, not necessarily intrinsic requirements of the models. Memory requirements depend on the model, settings and size of the molecular system. We do not claim that every workflow can run on every M-series Mac. Fresh-Mac acceptance testing remains outstanding.

The RAM review shows the predicted workload size and the memory evidence available for that configuration. On our 64 GiB M4 Max, the 370-residue prediction used 6.74 GiB with the default Fast-600M profile and 22.30 GiB with ESMFold2 Full BF16. Each is one sampled run. [macOS support](docs/MACOS_SUPPORT.md) · [Memory benchmarks](docs/MEMORY_BENCHMARK.md) · [RAM review](docs/MEMORY_ESTIMATES.md)

## Combining models for protein design

An idea underlying much of our work is that the different models used in protein design need not be competing solutions to the same problem. We can combine their individual strengths. For example, a generative model can produce a starting backbone and sequence, a sequence designer can propose new sequences, and a structure predictor can help us choose which of those sequences to optimise further.

```mermaid
flowchart LR
    A[Starting backbone] --> B[Sequence design]
    B --> C[Structure prediction]
    C --> D[Score and review]
    D --> E[Shortlist]
    D -->|Next round| B
    A -->|Native assessment| C
```

In compatible workflows, iProteinStudio supports these approaches.

- **Native designs:** assess the sequences generated by the generative model.
- **Fixed-backbone redesign:** design several sequences against the same starting backbone.
- **Iterative refinement:** alternate sequence design and structure prediction, advancing a single candidate at each round.
- **Greedy search:** evaluate several candidates and advance the highest-scoring candidate.
- **Beam search:** advance several of the highest-scoring candidates at each round, allowing different sequence–structure trajectories to be explored within each starting family.

The search uses forward passes through the models. We can therefore change compatible models and the criteria used to score and select candidates without retraining them or differentiating through the structure predictor. For small molecules, for example, the structure predictor and the model used to score predicted binding need not be the same.

You can configure these stages using the graphical interface, save the workflow for future use or share a settings-only recipe with a colleague. See the [RFD4 guide](docs/RFD4.md), [Protein Hunter guide](docs/PROTEIN_HUNTER_STAGES.md) and [NISE guide](docs/NISE.md).

## PD-L1 design benchmark

The paper’s Figure 1c compares RFD4 beam and iterative search on an M4 Max
MacBook Pro with BindCraft2 and BoltzGen on RTX 5090. The two Mac workflows
used the same 50 RFD4 starts. The bars count designs that pass both ESMFold2
Full and AlphaFold 3 checks per accounted design hour. The Mac time includes
generation and search. Separate AlphaFold 3 assessment time is excluded.

<img src="docs/images/pdl1-design-benchmark-figure1c.png" width="560" alt="Figure 1c PD-L1 benchmark. Joint passes per accounted hour were 240.9 for MacBook Pro RFD4 beam, 62.0 for MacBook Pro RFD4 iterative, 7.3 for BindCraft2 accepted designs on RTX 5090, and 6.0 for BoltzGen on RTX 5090.">

## Supported models and methods

| Task | Models and methods |
| --- | --- |
| Backbone generation | RFD3, RFD4-Proteina and compatible Protein Hunter X-token initialisers |
| Structure prediction | Boltz-2, IntelliFold v2 Flash and Full, Protenix v2, Mini and Constraint, OpenFold3/MLX, ESMFold2 Full, Fast and Fast-600M MLX |
| Sequence design | ProteinMPNN, SolubleMPNN, LigandMPNN, AbMPNN, AntiFold and LASErMPNN |
| Small-molecule design and scoring | NISE, Boltz structure and affinity scores, and experimental NESSO and PSICHIC options |

Not every model supports every molecular input, type of conditioning or combination of workflow stages. ESMFold2 Fast and Fast-600M are sequence-only; Full supports compatible alignment inputs. Model-specific options and versions are described in [engine implementations](docs/ENGINE_IMPLEMENTATIONS.md), [prediction profiles](docs/PREDICTION_PROFILES.md) and [ESMFold2](docs/ESMFOLD2.md).

## From a design campaign to a shortlist

We want the process of choosing proteins for experimental testing to be as useful as the process of generating them. During a campaign you can inspect the predicted structures, sequences and confidence scores, and follow how the scores change with each round of redesign.

Beam search can generate many related sequences from the same starting backbone. To help you choose a diverse set of candidates, the app groups designs by their starting family and lets you limit the number selected from each family. You can also compare predicted structures and cluster them using the chains and structural measurements you specify. Family membership describes ancestry, not structural similarity.

You can filter candidates by score, contact with an intended epitope or the geometry of a ligand-binding pocket, and export a shortlist as a CSV or select the structures, inputs and settings to include in a ZIP archive. The original results are preserved when you change your filtering criteria.

For visualisation, the app includes interactive molecular viewers, the Molart renderer and support for exporting structures for external visualisation. See [results review](docs/RESULTS_REVIEW.md), [spatial review](docs/RESULTS_SPATIAL_REVIEW.md) and [Molart](docs/MOLART_VIEWER.md).

A high-confidence prediction is a candidate for experimental testing, not proof of binding or function.

## Working from the command line or with an AI assistant

The graphical interface is not the only way to use iProteinStudio. The standalone CLI can run on its own, including over SSH, and the MCP servers allow compatible AI assistants to prepare design jobs, inspect results and, when given execution permission, submit jobs. Both use the same job execution system and saved results as the app.

For the CLI, follow the [headless installation guide](docs/HEADLESS_INSTALL.md). After installation, you can check your setup with:

```bash
studio="$HOME/.iproteinstudio/bin/studioctl"
"$studio" doctor
"$studio" detect
"$studio" project-create demo
"$studio" guide prediction
```

The [CLI reference](docs/CLI.md) describes how to prepare and review a job, run it and work with the results. For an assistant, choose the AI toolbar button or follow the [MCP setup guide](docs/AI_ASSISTANTS.md). The read profile allows inspection. The run profile also allows planning and execution. You can inspect the results of an assistant-created job in the graphical interface.

## Where are my data stored?

The application runs inference locally on your Mac. By default, your projects, results and model assets are kept under `~/.iproteinstudio`, outside the application itself. Jobs preserve their inputs and settings, and continue when you close the app. Supported interrupted jobs can be resumed using their saved configurations.

Some optional services require an internet connection. In particular, requesting a remote sequence alignment sends the relevant sequence to the selected alignment service. External AI assistants have their own data-handling terms. See [privacy](PRIVACY.md), [job management](docs/JOB_QUEUE.md) and [output storage](docs/OUTPUT_STORAGE.md).

## Research, development and reproducibility

Start with the [public evidence index](docs/EVIDENCE.md) for qualification records and how to identify a run’s versions. The [benchmark index](benchmarks/README.md) points to versioned measurements and reproduction materials. The app’s latest release follows its own schedule. Publication versions and data will be cited alongside the paper.

The public repository includes the native application source code, workflow adapters, installation scripts and tests. To build the app from source on macOS, you need the appropriate Swift toolchain and SDK:

```bash
./build_app.sh
open build/iProteinStudio.app
```

See [architecture](docs/ARCHITECTURE.md), [testing](docs/TESTING.md) and [engine implementations](docs/ENGINE_IMPLEMENTATIONS.md). The automated tests exercise software contracts and do not, on their own, establish performance on a new Mac or the experimental success of a design.

## Acknowledgements and scientific attribution

iProteinStudio would not be possible without the work of the researchers who developed the underlying models and methods, or the developers who made many of them usable on Apple silicon. We are particularly grateful to the contributors to the following projects. Please cite the methods and models used in your work, as well as iProteinStudio when appropriate.

| Contribution | Projects and contributors |
| --- | --- |
| X-token hallucination and sequence–structure cycling | [Protein Hunter](https://github.com/yehlincho/Protein-Hunter), Yehlin Cho, Griffin Rangel, Gaurav Bhardwaj, Sergey Ovchinnikov and contributors |
| Neural iterative selection–expansion | [NISE](https://github.com/polizzilab/NISE), the Polizzi laboratory and contributors |
| Protein and ligand prediction and affinity | [Boltz-2](https://github.com/jwohlwend/boltz), the Boltz authors and contributors |
| IntelliFold | [IntelliFold](https://github.com/IntelliGen-AI/IntelliFold), IntelliGen-AI and contributors |
| Protenix | [Protenix](https://github.com/bytedance/Protenix), the Protenix team and contributors |
| OpenFold3 and Apple-silicon implementation | [OpenFold3](https://github.com/aqlaboratory/openfold-3), the OpenFold team; [openfold-3-mlx](https://github.com/latent-spacecraft/openfold-3-mlx), Geoffrey Taghon and contributors |
| ESMFold2 and ESMC | [Biohub ESM](https://github.com/Biohub/esm), the Biohub model authors; [MLX port](https://github.com/faustomilletari/mlx-lm), Fausto Milletari and contributors |
| ESMFold2Fast-600M and ESM++ | [Synthyra ESMFold2-600](https://huggingface.co/Synthyra/ESMFold2-600), [ESM++](https://huggingface.co/Synthyra/ESMplusplus_large) and [FastPLMs](https://github.com/Synthyra/FastPLMs), Synthyra and contributors, adapted using the ESMFold2 MLX port |
| RFdiffusion3 | [RFdiffusion3 / Foundry](https://github.com/RosettaCommons/foundry), the Institute for Protein Design, RosettaCommons and collaborators; [rfd3-mlx](https://github.com/javierbq/rfd3-mlx), javierbq and contributors |
| RFD4 | [RFD4-Proteina](https://github.com/RosettaCommons/RFD4-Proteina), the Institute for Protein Design, RosettaCommons and collaborators; [RFD4-Proteina-prep](https://github.com/NVIDIA/RFD4-Proteina-prep), NVIDIA and contributors; [Diffusers](https://github.com/huggingface/diffusers), Hugging Face and contributors |
| Protein and ligand-conditioned sequence design | [ProteinMPNN](https://github.com/dauparas/ProteinMPNN), [LigandMPNN](https://github.com/dauparas/LigandMPNN), Justas Dauparas and collaborators; [LASErMPNN](https://github.com/polizzilab/LASErMPNN), the Polizzi laboratory and contributors |
| Antibody sequence design | [AbMPNN](https://zenodo.org/records/8164693), Frédéric A. Dreyer, Daniel Cutting, Constantin Schneider, Henry Kenlay and Charlotte M. Deane; [AntiFold](https://github.com/oxpig/AntiFold), the Oxford Protein Informatics Group and collaborators; equivalent AbMPNN serialisation from [Mosaic](https://github.com/escalante-bio/mosaic) |
| Sequence–ligand scoring | [NESSO](https://github.com/recursionpharma/nesso), Recursion and contributors; [PSICHIC](https://github.com/huankoh/PSICHIC), Huan Koh and collaborators; ESM-2 features build on [Meta ESM](https://github.com/facebookresearch/esm) |
| Interface scoring | [ipSAE](https://github.com/DunbrackLab/IPSAE), Roland Dunbrack's laboratory |
| Atomic motif benchmark inputs | [RFdiffusion2 AME benchmark](https://github.com/RosettaCommons/RFdiffusion2), the Institute for Protein Design, RosettaCommons and collaborators |

We also thank the maintainers of [PyTorch](https://github.com/pytorch/pytorch), [MLX](https://github.com/ml-explore/mlx), [MLX-LM](https://github.com/ml-explore/mlx-lm), [Transformers](https://github.com/huggingface/transformers), [NumPy](https://numpy.org/), [SciPy](https://scipy.org/), [Biopython](https://biopython.org/), [Biotite](https://www.biotite-python.org/), [Gemmi](https://gemmi.readthedocs.io/), [RDKit](https://www.rdkit.org/), [ColabFold](https://github.com/sokrypton/ColabFold), [MMseqs2](https://github.com/soedinglab/MMseqs2), [Kalign](https://github.com/TimoLassmann/kalign), [DSSP](https://github.com/PDB-REDO/dssp), [wwPDB](https://www.wwpdb.org/) and [RCSB PDB](https://www.rcsb.org/) for the numerical, structural, chemical and alignment infrastructure.

The offline [Molart viewer](https://martin-steinegger.github.io/molart/) credits Martin Steinegger and contributors. The app uses [Sparkle](https://github.com/sparkle-project/Sparkle), [py2Dmol](https://github.com/sokrypton/py2Dmol), [3Dmol.js](https://github.com/3dmol/3Dmol.js), RDKit MinimalLib and [uv](https://github.com/astral-sh/uv), as well as Apple Swift, SwiftUI and Metal and the [Model Context Protocol](https://modelcontextprotocol.io/).

Our contributions include the native application, portable installation, workflow integration, the search extensions, the job execution and recovery system, and tools for inspecting and exporting designs. Acknowledgement does not imply endorsement by the upstream developers. See the [third-party notices](THIRD_PARTY_NOTICES.md), [pipeline notices](Sources/iProteinStudio/Resources/pipeline/THIRD_PARTY_NOTICES.md) and runtime/model manifests for the precise versions, adaptations and licence terms.

## Support and licensing

[Support](SUPPORT.md) · [Security](SECURITY.md) · [Privacy](PRIVACY.md) · [Licensing](LICENSING.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

Studio’s source terms and third-party notices are listed separately. Bundled software, downloadable engines and weights carry their own terms. [Studio source terms](LICENSE) · [Third-party licensing](LICENSING.md) · [Cite the software](CITATION.cff)
