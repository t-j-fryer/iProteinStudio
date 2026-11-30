# Scaffold a structural motif

Use a motif workflow when a new scaffold must preserve an existing arrangement of residues or atoms. Specify the source coordinates, residue numbering and atoms to keep. When a ligand or protein partner defines the desired geometry, review its identity and coordinate frame as well.

RFD4 supports guided motif authoring and partner-aware assessment. RFdiffusion3 can generate backbones around structural constraints. Choose the generator first and check which constraints its form accepts. A successful input check confirms that the mapping is interpretable. To assess recovery, compare the predicted structure against the original mapped motif.

## Atomic motif beta

**Design → Motif scaffolding → Atomic motif beta** uses the pinned AME catalogue and explicit residue maps. Choose a case and inspect its atoms before starting. The preparation stage writes files. Backbone and cycle stages perform inference. The planner permits one to five roots. Templates can use original benchmark residue geometry or mapped RFD3 residues. Boltz supplies the guided prediction and a separate untemplated assessment. Protenix and IntelliFold template feature exports have CPU qualification only.

Review missing residues, backbone and side-chain geometry, ligand placement and coverage along with the score. Geometric recovery alone cannot demonstrate catalytic activity. [RFD4 reference](reference/RFD4.md) · [Workflow evidence](../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/references/evidence.md)
