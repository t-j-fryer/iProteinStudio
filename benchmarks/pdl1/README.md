# PD-L1 workflow productivity

Figure 1c uses the [four aggregate observations](figure1c.csv) below. Each distinct passing sequence counts once within its workflow.

| Workflow | Hardware | Passing sequences | Accounted hours |
| --- | --- | ---: | ---: |
| RFD4 beam | M4 Max MacBook Pro, 64 GB | 2,284 | 9.481 |
| RFD4 iterative | Same Mac | 67 | 1.081 |
| BindCraft2 Accepted | RTX 5090 | 28 | 2.997 |
| BoltzGen native filters | RTX 5090 | 29 | 4.604 |

Both Mac routes used the same 50 RFD4 starting families and ESMFold2-Full during search. Iterative search used five rounds. Beam search used seven rounds with four parents and four proposals per parent after the opening round. The numerator requires an on-site ESMFold2-Full pass and held-out AF3 confirmation. For the workstation comparators, Native Pass means the method’s own selections went directly to AF3. The score threshold was ipSAE(min) ≥0.5 with the specified epitope contact requirement. AF3 confirmation required three of five predictions to meet the criteria.

Divide the number of qualifying sequences by accounted hours for each route. The Mac denominator includes generation and search. The workstation denominator is native pipeline time. Each excludes independent AF3 evaluation. Screening **all** workstation outputs with ESMFold2-Full would charge the additional assessment and use a different numerator. The rates describe these runs, hardware and computational screens.

Run the following in the repository root to reproduce the rates, fold comparisons and a standalone SVG from the full-precision CSV:

```sh
python3 benchmarks/pdl1/plot.py --output /tmp/pdl1-figure1c.svg
```

The README image is cropped from the manuscript’s publication rendering of Figure 1c. The [paper data package](../paper/) includes anonymous design and family records for the Mac cohort and the workstation comparisons.
