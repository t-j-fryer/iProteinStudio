# Design a nanobody

Choose **Nanobody** in Design, supply the target and select a supported framework. RFD4 loads the scaffold-specific CDR boundaries. Verify them against the input scaffold before changing any advanced overrides. RFdiffusion3 fixed-framework generation is unavailable.

For downstream sequence redesign select AbMPNN or AntiFold where offered. Fixed-backbone sampling explores sequence choices on one structure. Iterative or beam search can carry a newly predicted structure into the next redesign. Inspect the saved CDR positions, chain assignments and target contacts when reviewing a hit.

## Allocate trajectories across frameworks

**Total trajectories per engine** is shared among the selected scaffolds.
Every selected design engine receives that same allocation. With 70 trajectories,
seven scaffolds and two engines, each scaffold gets 10 trajectories from each
engine: 140 trajectories overall. Selecting more engines adds work.

**Split trajectories equally** is on by default. If the total does not divide
evenly, the first scaffolds selected receive one extra trajectory. For example,
72 across seven scaffolds gives 11, 11, 10, 10, 10, 10, 10. Adding scaffolds raises
the total only when necessary to give each at least one trajectory.

Turn off equal splitting to edit the trajectory count beside each selected
scaffold. The total updates automatically; it is the sum of those rows. Switching
back to equal splitting redistributes that total. Clearing every scaffold blocks
Start. Existing workspaces retain their previous single scaffold and full budget.


Each engine–scaffold pair retains its own inputs, results and resume checkpoints. Target and scaffold alignment policies are separate. [Minibinder search strategies](BINDERS.md) · [Results by family](RESULTS.md)

## Frameworks and designable positions

RFD4 can condition framework-based generation on an antigen epitope. The alternative X-token route masks the selected CDR sequence positions and asks a compatible structure predictor to initialise the loops in the target context. The scaffold sequence outside these positions remains specified. With a framework alignment, mask the designable CDR columns so that the input does not reveal their original identities. Target and scaffold alignments are selected independently. Select single sequence explicitly when that is the intended experiment.

The catalogue uses **one-based, inclusive positions in the supplied scaffold sequence**. These are distinct from antibody numbering schemes and author residue IDs. For entries without a PDB accession, the catalogue specifies the source framework definition. The 3EAK ranges are alignment-derived. In the RFD4 interface the catalogue supplies the ranges automatically; change them only to run a different experiment.

| Framework | Source | CDR1 | CDR2 | CDR3 |
| --- | --- | ---: | ---: | ---: |
| Vobarilizumab VHH | 7XL0 chain A | 26-33 | 51-57 | 97-110 |
| Caplacizumab VHH | 7EOW chain B | 26-34 | 52-59 | 98-118 |
| TPP-3444 / Gefurulimab VHH | 8COH chain A | 26-33 | 51-58 | 97-115 |
| Ozoralizumab ALB8 VHH | 8Z8V chain B | 26-33 | 51-58 | 98-108 |
| Gontivimab VHH | BoltzGen framework | 26-32 | 52-57 | 100-116 |
| Isecarosmab VHH | BoltzGen framework | 26-32 | 52-57 | 99-108 |
| Sonelokimab VHH | BoltzGen framework | 26-30 | 50-55 | 97-111 |
| 3EAK NbBCII10-FGLA VHH | 3EAK chain A | 27-37 | 55-62 | 100-117 |

[Framework catalogue and source links](../Sources/iProteinStudio/Resources/pipeline/examples/nanobody_scaffolds/catalog.tsv) · [Worked nanobody request](../examples/nanobody/request.json)
