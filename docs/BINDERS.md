# Design a protein binder

Choose **Minibinder** in **Design**, select a workspace and supply the target structure or complete target sequence. For sequence input, Studio prepares a target structure before design. Check chain identities and, where the generator supports them, identify the intended surface residues using the source structure’s numbering.

## Choose what the model should generate

RFD4 can generate both a backbone and its sequence. RFdiffusion3 generates a backbone for a sequence designer such as SolubleMPNN. Protein Hunter can initialise a backbone by supplying unknown-residue tokens to a compatible predictor. Starting and refinement models can differ. The available combinations depend on the target and installed engines.

## Choose what to advance

| Search | What happens to each starting family |
| --- | --- |
| Native | Assess the sequence produced by the generator. |
| Fixed backbone | Sample sequences against the original structure. |
| Iterative | Redesign the most recent predicted structure and advance one child. |
| Greedy | Score multiple children and advance the best. |
| Beam | Score children from several parents and retain several candidates for the next round. |

In the RFD4 form, choose a length or a range and review the number of families. Use the custom allocation when you want particular lengths represented more often. Search scores determine which parents advance. Saved hit filters determine which candidates qualify under your criteria. A child can pass a filter even if it did not advance.

Inspect the target-aligned complex and the contacts at the intended site. An independent assessment can test whether a different predictor recovers the pose. Both results are computational evidence.

[RFD4 capabilities](reference/RFD4.md) · [Nanobodies](NANOBODY_DESIGN.md) · [Results and export](RESULTS.md)
