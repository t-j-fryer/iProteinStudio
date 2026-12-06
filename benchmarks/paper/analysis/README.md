# Candidate and timing records

The unit is an observation unless indicated below. `design_id` is an anonymous identifier shared for matching sequence digests in the input records. `family_id` identifies an originating backbone or search family within its dataset and grouping. Use the family identifier within one target and route unless the cohort explicitly shares roots (for example the Mac50 run). The same cohort can appear in several tables. Summing rows across files would double-count observations. Blank measurements denote unavailable values.

| Files or filename stem | Population and useful fields | Relevant panels |
| --- | --- | --- |
| `workstation_rfd4`, `workstation_rfd3` | 120-residue RFD4 native, iterative and beam, and RFD3 iterative, greedy and beam. ESM and AF3 score ceilings and recorded threshold flags. RFD4 beam includes all scored proposals. | 2c,d, S1–S4 |
| `length_and_control_arms` | 75- and 150-residue comparisons and selected 120-residue controls, including fixed and from-noise native beam. ESM score, maximum epitope distance in Å and AF3 threshold verdicts. | 2b–d, S2 |
| `comparison_methods`, `comparison_af3_samples` | All eligible 120-residue BindCraft2, BoltzGen and Proteina-Complexa observations, native membership and ESM readouts. Five AF3 samples per target/design, with confidence and epitope verdict for each sample. | 1c, 2c, 3b, S3, S4 |
| `mac50` | The final Mac PD-L1 cohort, including discarded proposals. The 50 family identifiers match across native, iterative and beam. ESM score, epitope flag and AF3 vote counts at both cutoffs. | 1c, 3b |
| `pdl1_nanobodies`, `tnfa_nanobodies` | Nanobody observations and assay-specific ESM and AF3 threshold verdicts. The TNFα table also records retained/discarded status and timing group. Its group hours repeat across observations. | 2e, S6 |
| `toxin_assessed_subset`, `tag_designs`, `mald1` | AF3-assessed toxin subset, tag pLDDT and interchain error filters, or Mal d 1 score and epitope stratum. The toxin table is a selected assessment cohort. Use the whole-source-pool counts and hours indexed at 3c for productivity. | 3c–e, S9, S10 |
| `biotin_boltz`, `biotin_nesso`, `biotin_motif` | Score, geometry verdict and family. The motif table also contains apo RMSD in Å and separate verdicts with and without the geometry requirement. Use the indexed 4d and 4f accounts for time. | 4d–f, S12 |
| `sumo_*` | SUMO surveys and matched comparisons. Candidate tables record scores, families and verdicts. Separate timing tables distinguish generation, design and assessment. | S5 |
| `family_cycle_means`, `predictor_calibration` | Per-family per-cycle population summaries, and separate per-engine experimental calibration records keyed by an anonymous assay ID. Calibration uses strict greater-than thresholds, whereas the design endpoints use inclusive thresholds. | S1b, S8 |
| `timing`, `comparison_timing` | One measured hours account per cohort, target and route. Original number of starts where available. | 1c, 2c,d, 3b, S2–S4 |
| `published_endpoints`, `comparison_endpoints` | Frozen reference counts used to check an independent recount. | 1c, 2c,d, 3b, S2–S4 |

## Scores and filters

For the workstation minibinder series a score ceiling is the highest inclusive threshold passed under that predictor's contact rule. A negative ceiling denotes failure of the contact criterion. A missing ceiling may have a recorded Boolean at a specific cutoff, particularly in the RFD3 TNFα AF3 data. The recount uses those verdicts where present. For comparison methods, a sample passes when the confidence cutoff and epitope check both pass. At least three of five samples must pass. The native-to-AF3 route bypasses the ESM screen.

For biotin, the analysis uses a Boltz score of at least 1.7 or a NESSO score of at least 1.3 for the respective scorer, together with the recorded geometry verdict. The motif panel separately reports binding, apo RMSD at most 2 Å, and both. Geometry verdicts remain available as recorded even though coordinates are outside the release scope.

## Coverage

The figure index is the reference for plotted values. Some plots start from recorded summaries, including predictor time and peak memory, chemical distributions and ligand trajectories. They can be replotted directly. Reconstructing molecular images, reassigning secondary structure, recalculating geometric contact verdicts from coordinates or repeating model inference requires inputs outside this package. The included checks recount selected published endpoints; a linked figure table alone does not imply a candidate-level recount of every statistic in that panel.
