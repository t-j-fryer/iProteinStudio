# Models and attribution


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
| RFD4 | [RFD4-Proteina](https://github.com/RosettaCommons/RFD4-Proteina), the Institute for Protein Design, RosettaCommons and collaborators; [RFD4-Proteina-prep](https://huggingface.co/nvidia/RFD4-Proteina-prep), NVIDIA and contributors; [Diffusers](https://github.com/huggingface/diffusers), Hugging Face and contributors |
| Protein and ligand-conditioned sequence design | [ProteinMPNN](https://github.com/dauparas/ProteinMPNN), [LigandMPNN](https://github.com/dauparas/LigandMPNN), Justas Dauparas and collaborators; [LASErMPNN](https://github.com/polizzilab/LASErMPNN), the Polizzi laboratory and contributors |
| Antibody sequence design | [AbMPNN](https://zenodo.org/records/8164693), Frédéric A. Dreyer, Daniel Cutting, Constantin Schneider, Henry Kenlay and Charlotte M. Deane; [AntiFold](https://github.com/oxpig/AntiFold), the Oxford Protein Informatics Group and collaborators; equivalent AbMPNN serialisation from [Mosaic](https://github.com/escalante-bio/mosaic) |
| Sequence–ligand scoring | [NESSO](https://github.com/recursionpharma/nesso), Recursion and contributors; [PSICHIC](https://github.com/huankoh/PSICHIC), Huan Koh and collaborators; ESM-2 features build on [Meta ESM](https://github.com/facebookresearch/esm) |
| Interface scoring | [ipSAE](https://github.com/DunbrackLab/IPSAE), Roland Dunbrack's laboratory |
| Atomic motif benchmark inputs | [RFdiffusion2 AME benchmark](https://github.com/RosettaCommons/RFdiffusion2), the Institute for Protein Design, RosettaCommons and collaborators |

We also thank the maintainers of [PyTorch](https://github.com/pytorch/pytorch), [MLX](https://github.com/ml-explore/mlx), [MLX-LM](https://github.com/ml-explore/mlx-lm), [Transformers](https://github.com/huggingface/transformers), [NumPy](https://numpy.org/), [SciPy](https://scipy.org/), [Biopython](https://biopython.org/), [Biotite](https://www.biotite-python.org/), [Gemmi](https://gemmi.readthedocs.io/), [RDKit](https://www.rdkit.org/), [ColabFold](https://github.com/sokrypton/ColabFold), [MMseqs2](https://github.com/soedinglab/MMseqs2), [Kalign](https://github.com/TimoLassmann/kalign), [DSSP](https://github.com/PDB-REDO/dssp), [wwPDB](https://www.wwpdb.org/) and [RCSB PDB](https://www.rcsb.org/) for the numerical, structural, chemical and alignment infrastructure.

The offline [Molart viewer](https://martin-steinegger.github.io/molart/) credits Martin Steinegger and contributors. The app uses [Sparkle](https://github.com/sparkle-project/Sparkle), [py2Dmol](https://github.com/sokrypton/py2Dmol), [3Dmol.js](https://github.com/3dmol/3Dmol.js), RDKit MinimalLib and [uv](https://github.com/astral-sh/uv), as well as Apple Swift, SwiftUI and Metal and the [Model Context Protocol](https://modelcontextprotocol.io/).

Our contributions include the native application, portable installation, workflow integration, the search extensions, the job execution and recovery system, and tools for inspecting and exporting designs. Acknowledgement does not imply endorsement by the upstream developers. See the [third-party notices](../THIRD_PARTY_NOTICES.md), [pipeline notices](../Sources/iProteinStudio/Resources/pipeline/THIRD_PARTY_NOTICES.md) and runtime/model manifests for the precise versions, adaptations and licence terms.
