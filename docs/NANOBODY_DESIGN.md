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
