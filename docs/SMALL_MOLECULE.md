# Design a small-molecule binder

Start with the molecule as it will be presented in the experiment. A site that encloses free ligand may obstruct a linker when the same molecule is immobilised. Studio can preserve the ligand identity, condition a generator on selected atoms and check the predicted pocket after redesign.

## Specify the molecule and pocket

In **Small-molecule binder**, review the molecule, its stereochemistry and the atom names in the viewer. Inspect the available conformers and suggested hydrogen-bond donors and acceptors. Choose the atoms that should contact the protein, remain exposed or provide a linker exit. Confirm the assignments against the intended chemistry. A generator restraint and a geometry filter on the resulting complex answer different questions.

## Choose a workflow

**RFD4** can generate a ligand-conditioned design with a native sequence. Compatible redesign routes use a ligand-aware sequence designer and a structural or sequence–ligand score. Check the proposed stages before submitting.

**NISE** searches by selecting promising candidates, proposing sequence changes and reassessing the resulting population. Its dedicated form has two sections. Under **1 · Initial backbone generation**, choose the molecule, its atom requirements, and either a Protein Hunter X-token start or an RFdiffusion3 ligand-conditioned backbone. **Small trial** reduces the starting budget. Under **2 · NISE optimisation**, choose the objective, proposal budget, number of survivors and stopping rule. These are distinct workflows; choosing RFD4 on the Design page does not change the generators available in the dedicated NISE form.

## Interpret selection and geometry

The Boltz objective adds predicted binding probability to ligand pLDDT divided by 100. Both components come from the same assessment, giving a score from 0 to 2. It measures model confidence. It does not measure affinity. Geometry checks can reject a high-scoring pose when the specified contacts or exposed region are missing. For eligible free biotin, the carboxamide exit check accepts open and restricted exits and rejects blocked and unresolved exits. It tests the saved pose and depends on the specified chemistry.

Optional NESSO and PSICHIC sequence screens have their own score scales and installation requirements. Boltz and NESSO thresholds need separate calibration against experimental results before either can be assigned a predictive accuracy. A prefilter selects sequences for subsequent structural assessment. An optimisation objective ranks proposals during search. A sequence-only score cannot establish a contact or linker exit. Keep track of which candidates received a structural check and which were screened only.

## Review the campaign

Open **Run Results**, select the phase and compare candidates scored with the same objective. Follow each starting family through its saved rounds. Export the specific scored sequence, predicted complex and filter verdict together. Supported resumes retain the starting cohort, settings and completed proposals.

[Inspect and export results](RESULTS.md) · [Benchmark evidence](../benchmarks/README.md) · [RFD4](reference/RFD4.md)

## Configure a NISE search

Supply a single SMILES with the intended charge, stereochemistry and chemical form. The bundled fluorescein example specifies a hydroxyethylamide derivative. Load the molecule before assigning atoms. Inspect the generated conformer and its engine-specific atom mapping. Changing the molecular input invalidates the earlier selections. RFD4 additionally supports explicitly supplied conformers in its ligand workflow.

- **Bind** requires a protein heavy atom within the specified distance of every selected ligand atom (default 6 Å). **Expose** tests each selected atom against its unbound solvent accessibility (default minimum fraction 0.5). Relative accessibility and clearance for an attached linker describe different geometric properties.
- LASErMPNN proposes ligand-aware sequences in dedicated NISE. In compatible RFD4 redesign routes, LigandMPNN can also sample sequences using bound ligand coordinates. A saved scaffold without the ligand pose cannot supply that context.
- A NESSO prefilter ranks candidates before structural assessment. Its objective adds the predicted binding probability to one minus normalised pocket-cropped protein–ligand distogram entropy. Studio accepts finite entropy above 0.000001 and at most 1. PSICHIC uses one minus its predicted non-binder probability. Neither score supplies the geometry of a Boltz-predicted pocket.
- Choose the number of initial starts separately from the number of independent optimisation trajectories. The initial gate can leave fewer qualifying lineages than requested. In the standard policy the first cycle samples from its seed; subsequent cycles sample from each retained parent. The beam width limits parents **per trajectory**. A prefilter shortlist limits how many sequences receive the more costly assessment.
- The maximum cycle count caps the search. Patience stops a trajectory after the configured number of cycles without sufficient improvement. Read the actual candidate record for the scorer, sequence, structure and geometry verdict. Candidates scored only in a prefilter may have no structure. Resume a supported interrupted job from its saved checkpoint to preserve earlier decisions.

The [small-molecule CLI example](../examples/small_molecule/request.json) uses the supplied fluorescein derivative with a small budget. It demonstrates the Boltz route; selecting NESSO or PSICHIC as the optimisation objective changes what the survivors are ranked on.
