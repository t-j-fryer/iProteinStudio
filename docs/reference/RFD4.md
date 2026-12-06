# RFD4 in Studio

RFD4 generates both structure and sequence. Use **Design** to choose native sampling, redesign of a generated structure or refinement of an existing structure. The available stages depend on the target and design format. Review the planned family count, sequence proposals and predictions before starting.

| Input or task | What to specify |
| --- | --- |
| Protein target | Supply a structure and target chains, or prepare a complete sequence assembly. Check residue numbering when specifying hotspots. |
| Nanobody | Select the framework and review its CDR ranges. Use the advanced override for a deliberately different set of designable positions. |
| Ligand | Keep the chemical identity and atom names with the bound pose. Specify desired contacts and exposure where supported. |
| Motif | Specify the residues and atoms to retain, insertion constraints and any required partner chains. |
| Existing structure | Choose partial diffusion or inverse folding according to whether coordinates or sequence should change. |

### Guided motif settings

The editor starts with backbone atoms, original residue identities and the input
structure's coordinate frame. It shows the calculated scaffold length using
the same rules as form validation. With fixed sequence placement, the length
adds the selected motif residues to the prefix, suffix and one linker per gap
between selected stretches. With free placement enabled, motif residues occupy
positions within the generated length. The editor labels these values as
contributions to length. Selecting any side-chain atom requires keeping that
residue's identity. See the [motif guide](../MOTIF_BETA.md) for the app controls.

Native rollout search branches during generation. Downstream iterative, greedy and beam searches propose sequences and assess predicted structures after generation. These stages have different objectives and costs. Choose a sequence designer compatible with the interface. Saved hit filters are applied to assessed candidates independently of which parents advance.

For a mixed protein target with a noncovalent ligand, retain the source chemistry and atom identities through prediction. Check the saved assembly audit and filter verdict for each candidate. A protein-interface score assesses the protein chains. It cannot establish ligand affinity. Covalently linked partners and missing chemistry require separate treatment and are rejected by this route.

Use the [RFD4 request schema](../../Sources/iProteinStudio/Resources/pipeline/mcp/schemas/rfd4-v1.json) and the installed `rfd4` workflow guide for exact enum names and supported combinations. The [workflow evidence](../../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/references/evidence.md) distinguishes input and mapping checks from bounded inference tests.
