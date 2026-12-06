# iProteinStudio

**Protein design on your own computer.**

We developed iProteinStudio because we want designing a protein to become a routine part of solving problems in biology, medicine and biotechnology. The models available to us are already remarkably powerful, but installing and running them, combining them into workflows and making sense of the resulting designs can still require considerable computational expertise.

With iProteinStudio, you can predict protein structures, design new proteins and optimise existing designs on an Apple-silicon Mac. The app brings the models together in a single graphical interface, manages their installation and lets you specify the properties you want to design for. You do not need to write code. If you prefer to work in a terminal or use an AI assistant, the same workflows and results are accessible through the standalone command line and the Model Context Protocol (MCP).

**[Download the current app (.dmg)](https://github.com/t-j-fryer/iProteinStudio/releases/download/v0.2.50-beta/iProteinStudio-0.2.50-unsigned-beta-apple-silicon.dmg)** · **[Paper software, data and analyses](https://github.com/t-j-fryer/iProteinStudio/releases/tag/paper-v1)** · **[All releases](https://github.com/t-j-fryer/iProteinStudio/releases)** · **[Installation](docs/INSTALL_UNSIGNED_BETA.md)** · **[First workflows](docs/QUICKSTART.md)** · **[Documentation](docs/README.md)**

1. Download the app DMG. Each release also provides `SHA256SUMS.txt` and `BUILD_PROVENANCE.txt` for verification.
2. Open the DMG and drag **iProteinStudio** to **Applications**.
3. Eject the DMG and launch the copy in Applications.
4. If macOS blocks the launch, open **System Settings → Privacy & Security** and choose **Open Anyway** for this app, then confirm **Open**.
5. In Studio, choose the engines needed for your work and review their download and disk-space requirements before installing.

Use the override only for the official release.

The app requires Apple silicon and macOS 14 or later. The recommended RFD4 and ESMFold2 packages require macOS 26.2 or later. Memory use depends on the model, total complex size and prediction settings. Check the [measured footprints and memory review](docs/PERFORMANCE.md). The downloadable [0.2.50 trusted beta](https://github.com/t-j-fryer/iProteinStudio/releases/tag/v0.2.50-beta) is ad hoc signed and uses signed Sparkle updates. [Package requirements](docs/reference/MACOS_SUPPORT.md) · [Distribution and licensing](LICENSING.md)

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

![The iProteinStudio Design landing page with native and beam-search options for minibinders, nanobodies, and small-molecule binders](docs/images/design-chooser.png)

*The Design landing page in iProteinStudio 0.2.47.*

<details>
<summary>See the custom workflow builder</summary>

![Custom workflows in the iProteinStudio Design interface](docs/images/design-custom-workflows.png)

</details>

## Start with a saved structure

Open the bundled T4 lysozyme example to inspect a structure before downloading any models. To run a prediction, install its engine in **Engines**, open **Predict** and review the sequence, alignment and estimated memory. **Design** offers presets and a custom workflow builder. Use **Jobs** to follow progress and **Run Results** to inspect structures and export a shortlist.

[First session](docs/QUICKSTART.md) · [Minibinders](docs/BINDERS.md) · [Nanobodies](docs/NANOBODY_DESIGN.md) · [Small molecules](docs/SMALL_MOLECULE.md) · [Motif scaffolding](docs/MOTIF_BETA.md)

## PD-L1 design benchmark

Using RFD4 to generate backbones and ESMFold2-Full to guide beam search on an M4 Max MacBook Pro yielded **240.9 distinct PD-L1 designs per workflow hour** that passed both ESMFold2-Full and AlphaFold 3 (AF3). This was **25.8 times** the rate for BindCraft2 and **38.2 times** the rate for BoltzGen on an RTX 5090.

The Mac workflows used the same 50 starting families. For BindCraft2 and BoltzGen, AF3 assessed each method’s native selections directly, charging only the original pipeline time. All four rates exclude the separate AF3 assessment. These are computationally qualified candidates awaiting experimental characterisation.

<img src="docs/images/pdl1-design-benchmark-figure1c.png" width="540" alt="PD-L1 designs passing the specified screen per workflow hour. Mac RFD4 beam 240.9 and iterative 62.0, both ESMFold2-Full and AF3. RTX 5090 BindCraft2 Native Pass 9.34 and BoltzGen Native Pass 6.30, direct AF3.">

[Counts, timing and analysis](benchmarks/pdl1/README.md)

## Use Studio in Terminal or over SSH

From a source checkout or archive, stage the CLI and add it to your session.

```bash
bash install.sh --stage-only
export PATH="$HOME/.iproteinstudio/bin:$PATH"
```

Use `studioctl engines list` to check your models, `studioctl predict`
to preview or submit a fold, and `studioctl watch` to follow it. The CLI also
supports saved design requests, per-job memory review, ranked results and export.
[CLI walkthrough](docs/CLI.md) · [Headless install](docs/reference/HEADLESS_INSTALL.md)

## Reproducibility and access

The [Paper v1 release](https://github.com/t-j-fryer/iProteinStudio/releases/tag/paper-v1) brings together the [app cited in the paper (0.2.50)](https://github.com/t-j-fryer/iProteinStudio/releases/tag/v0.2.50-beta) and the [archived numerical data and analysis scripts](https://github.com/t-j-fryer/iProteinStudio/tree/paper-v1/benchmarks/paper) for all main and supplementary figures. [Figure data and Supplementary Tables (ZIP)](https://github.com/t-j-fryer/iProteinStudio/releases/download/paper-v1/Figure_Source_Data_and_Tables.zip) · [Complete reproducibility package (ZIP)](https://github.com/t-j-fryer/iProteinStudio/releases/download/paper-v1/iProteinStudio_Paper_Reproducibility.zip)

[**Paper target structures and inputs (ZIP)**](https://github.com/t-j-fryer/iProteinStudio/releases/download/paper-targets-v1.1/Paper_target_inputs_v1.1.zip) supplies the campaign crops, reference structures and ligand inputs for 13 targets, including the complete supplied α-bungarotoxin predicted complex. [Target inventory and checksums](https://github.com/t-j-fryer/iProteinStudio/releases/tag/paper-targets-v1.1)

Runs preserve their inputs, settings and model provenance. You can work through the graphical interface, the [command line](docs/CLI.md) or a compatible [AI assistant](docs/AI_ASSISTANTS.md). Remote alignment requests and external assistants have distinct data-sharing implications. [Privacy](PRIVACY.md)

Studio integrates published models and methods with local installation, search, assessment and results review. Please cite the engines used in your work and the software release. [Models and contributors](docs/MODELS.md) · [Software citation](CITATION.cff) · [Benchmarks](benchmarks/README.md)

[Support](SUPPORT.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
