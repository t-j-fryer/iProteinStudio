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

## Choosing a search budget

Native assessment spends one prediction per generated sequence and spreads a budget across many independent starts. Fixed-backbone sampling asks whether a different sequence fits the same starting structure. Iterative refinement spends one prediction per family per cycle and lets the backbone change after redesign. Greedy search compares several children at each step but follows a single parent. Beam search also retains alternatives for the next cycle. Its extra predictions can be worthwhile when few starts produce acceptable designs or when many variants of a successful start are useful.

For **20 starting families**, **seven cycles**, four proposals per parent and a beam width of four, the RFD4 planner gives these nominal counts:

| Route | Candidate assessments | Accounting |
| --- | ---: | --- |
| Native with assessment | 20 | One native sequence per family |
| Fixed backbone, four proposals | 80 | Four sequences per original backbone |
| Iterative | 140 | 20 × 7 |
| Greedy | 560 | 20 × 4 × 7 |
| Beam | 2,000 | 20 × (4 in the first cycle + 16 in each of the next six) |

These counts assume complete families, one assessment per candidate and no independent verification. Generation, MSA preparation and multiple predictor samples add work. A sequence that meets the hit filters counts even when it did not advance. A productive family counts once if any of its sequences passes. Report both rates when diversity of starting structures matters.

Choose a compatible predictor for the feature you need. ESMFold2-Full can use a target alignment. Fast variants use single sequences. Explicit epitope guidance requires support in the selected generation or prediction stage. Inspect the saved contacts separately: a requested hotspot does not establish that a predicted binder contacts it.
