# Scaffold a structural motif

Use a motif workflow when a new scaffold must preserve an existing arrangement of residues or atoms. Specify the source coordinates, residue numbering and atoms to keep. When a ligand or protein partner defines the desired geometry, review its identity and coordinate frame as well.

RFD4 supports guided motif authoring and partner-aware assessment. RFdiffusion3 can generate backbones around structural constraints. Choose the generator first and check which constraints its form accepts. A successful input check confirms that the mapping is interpretable. To assess recovery, compare the predicted structure against the original mapped motif.

## Pick a motif in RFD4

Open **Design → Motif scaffolding** and choose a source structure. Click
residues in the viewer or choose them in the list. Studio selects backbone
atoms by default. Choose **All heavy atoms** or tick individual side-chain
atoms when their positions matter. **Keep binding partners** is optional.

**New protein length** updates as you select residues. **Edit length settings**
lets you change the defaults of 20 new residues before the motif, 10 per gap
between separate stretches and 20 after. Equal minimum and maximum values set
an exact length. Open **Advanced motif options** to change whether the original
amino acids are kept, how the motif sits in 3D, or who chooses its position in the
new sequence. By default, Studio keeps the original amino acids and uses the
input coordinates. The segment lengths determine where the motif sits.

## Atomic motif beta

**Design → Motif scaffolding → Atomic motif beta** uses the pinned AME catalogue and explicit residue maps. Choose a case and inspect its atoms before starting. The preparation stage writes files. Backbone and cycle stages perform inference. The planner permits one to five roots. Templates can use original benchmark residue geometry or mapped RFD3 residues. Boltz supplies the guided prediction and a separate untemplated assessment. Protenix and IntelliFold template feature exports have CPU qualification only.

Review missing residues, backbone and side-chain geometry, ligand placement and coverage along with the score. Geometric recovery alone cannot demonstrate catalytic activity. [RFD4 reference](reference/RFD4.md) · [Workflow evidence](../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/references/evidence.md)

## Choose the constraint and the assessment

| What should be preserved? | What to specify and check |
| --- | --- |
| Sequence motif | Fix the residue identities at mapped positions. Compare sequence identity after redesign. This alone does not constrain their relative geometry. |
| Coordinate-conditioned backbone | Supply mapped residue coordinates or an annotated structural input. Check the generated insertion map and backbone alignment. |
| Selected side-chain atoms | Use the case’s atom names and residue mapping. Atom selection may constrain fewer atoms than are present in the source residue. Report RMSD on the declared atoms. |
| Ligand-associated motif | Keep each ligand or cofactor instance and atom identity with its protein constraints. Evaluate the predicted holo pose and check partner identity. |
| Pocket preorganisation | Use an untemplated apo prediction for motif recovery and a separate holo prediction for the complex. Record the fit and atom selection for each measurement. |

In the atomic motif beta, generated RFD3 residues and the original benchmark residues are different template choices. Both require an explicit map to the query and enough backbone atoms to define local frames. The 41-case CPU checks establish that input mappings can be prepared. A one-root KSI test exercised guided and untemplated Boltz inference and resume; neither candidate passed the geometry gates in that test. Activity and general benchmark performance require separate evidence.
