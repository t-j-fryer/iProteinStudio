# Supporting data for the iProteinStudio paper

[Panel index](figures/Panel_Index.csv) · [Supplementary Tables workbook](Supplementary_Tables.xlsx) · [Analysis data guide](analysis/README.md)

The panel index covers Figures 1–4 and Supplementary Figures S1–S12. Each row names the plotted quantity, the source tables and any panel-specific selection. File paths in the index are relative to its directory. Larger tables are gzip-compressed CSVs. Where several panels draw on the same large table, the index points them to a single copy. Seven panels consist of illustrations, screenshots or molecular views and have an empty numerical-file field. For panels combining graphics with measurements, the tables supply the measurements. For example, S11c includes the conformer allocations and energies, and S11d includes the sampled angles, clearances and classifications.

The analysis layer provides anonymous design and starting-family identifiers, predictor scores or threshold verdicts, and measured timing accounts. Readers can recompute rates, distinguish unique designs from productive families and compare selection by one predictor with confirmation by another. The separate [target structures and inputs archive](https://github.com/t-j-fryer/iProteinStudio/releases/download/paper-targets-v1.1/Paper_target_inputs_v1.1.zip) provides the available campaign crops, target sequences, reference complexes and ligand inputs. Its [versioned release page](https://github.com/t-j-fryer/iProteinStudio/releases/tag/paper-targets-v1.1) lists the 13 targets and provides checksums. The numerical archives retain anonymous candidate identifiers.

## Reproduce the analyses

From this directory, with Python 3.12 and the packages in `requirements.txt`, run the following commands.

```sh
python3 -B scripts/verify.py
python3 -B scripts/reanalyse.py --output /tmp/iproteinstudio-rates.csv
python3 -B scripts/check_analysis.py
python3 -B scripts/plot_examples.py /tmp/iproteinstudio-plots
```

The first command checks the package inventory, checksums, file contents and panel links. The second recomputes counts and rates at 0.50 and 0.65 and reports the geometric-mean improvements over native selections. Zero-yield target comparisons are retained in the tables and excluded from geometric means. The third checks the Figure 1c headline, AF3 votes, calibration and ligand endpoints. The fourth renders numerical versions of Figures 1c, 2d (TNFα), 3a, 4f and S8b. These example plots use the source values; the composited manuscript illustrations have a separate layout.

## Interpret the efficiency comparisons

A design counts once per route and target if at least one eligible occurrence passes. A family counts once if any of its eligible occurrences passes. An observation may belong to a different family or workflow even when its design identifier is the same.

| Evaluation route | How a design qualifies for the AF3 endpoint | Hours charged |
| --- | --- | --- |
| BindCraft2, BoltzGen or Proteina-Complexa, native selection | The method selects it and AF3 confirms it. ESM is an independent readout on the same native selection. | The native pipeline |
| Same methods, all eligible designs | Both ESMFold2-Full and AF3 pass on the specified epitope. | Generation plus common ESM assessment |
| RFD4 with ESMFold2-Full refinement or beam search | Both predictors pass on the specified epitope. The ESM score comes from the design workflow. | Generation and the measured search workflow |

Held-out AF3 time is excluded throughout these comparisons. Native RFD4 has a separate ESM assessment charge where recorded. Use each route’s timing account once. Rows at different thresholds can refer to exactly the same hours. The counts measure computational qualification. The predictor-calibration dataset separately records experimental labels.
