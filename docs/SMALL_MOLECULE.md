# Design a small-molecule binder

Start with the molecule as it will be presented in the experiment. A site that encloses free ligand may obstruct a linker when the same molecule is immobilised. Studio can preserve the ligand identity, condition a generator on selected atoms and check the predicted pocket after redesign.

## Specify the molecule and pocket

In **Small-molecule binder**, review the molecule, its stereochemistry and the atom names in the viewer. Inspect the available conformers and suggested hydrogen-bond donors and acceptors. Choose the atoms that should contact the protein, remain exposed or provide a linker exit. Confirm the assignments against the intended chemistry. A generator restraint and a geometry filter on the resulting complex answer different questions.

## Choose a workflow

**RFD4** can generate a ligand-conditioned design with a native sequence. Compatible redesign routes use a ligand-aware sequence designer and a structural or sequence–ligand score. Check the proposed stages before submitting.

**NISE** searches by selecting promising candidates, proposing sequence changes and reassessing the resulting population. Its dedicated form has two sections. Under **1 · Initial backbone generation**, choose the molecule, its atom requirements, and either a Protein Hunter X-token start or an RFdiffusion3 ligand-conditioned backbone. **Small trial** reduces the starting budget. Under **2 · NISE optimisation**, choose the objective, proposal budget, number of survivors and stopping rule. These are distinct workflows; choosing RFD4 on the Design page does not change the generators available in the dedicated NISE form.

## Interpret selection and geometry

The Boltz objective adds predicted binding probability to ligand pLDDT divided by 100. Both components come from the same assessment, giving a score from 0 to 2. It measures model confidence. It does not measure affinity. Geometry checks can reject a high-scoring pose when the specified contacts or exposed region are missing. For eligible free biotin, the carboxamide exit check accepts open and restricted exits and rejects blocked and unresolved exits. It tests the saved pose and depends on the specified chemistry.

Optional NESSO and PSICHIC sequence screens have their own score scales and installation requirements. A prefilter selects sequences for subsequent structural assessment. An optimisation objective ranks proposals during search. A sequence-only score cannot establish a contact or linker exit. Keep track of which candidates received a structural check and which were screened only.

## Review the campaign

Open **Run Results**, select the phase and compare candidates scored with the same objective. Follow each starting family through its saved rounds. Export the specific scored sequence, predicted complex and filter verdict together. Supported resumes retain the starting cohort, settings and completed proposals.

[Inspect and export results](RESULTS.md) · [Benchmark evidence](../benchmarks/README.md) · [RFD4](reference/RFD4.md)
