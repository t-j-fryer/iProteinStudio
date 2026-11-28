# Evidence for workflow choices

Reviewed 2026-10-26. This is a curated decision aid, not a live leaderboard.
Read it when choosing a workflow or explaining a recommendation. Preserve explicit
user choices; inspect installed schemas and current completed results before
claiming that a method is available or best for a new target.

## What the evidence supports

| Evidence | Decision it informs | Limits |
| --- | --- | --- |
| Recommended easy/hard workflows, project Lab Book 0572 | Easy protein/nanobody: native RFD4 plus Full scoring. Hard: RFD4 starts, SolubleMPNN/AbMPNN proposals, Full refolding, up to seven beam cycles. Ligands use Boltz binding probability plus ligand confidence. | User-defined presets, not a measured easy/hard classifier or universal success ranking. Design-time caps can stop before seven cycles. |
| Integration acceptance, Lab Books 0559 and 0574; Validation 0256 | RFD4 native/search handoffs, Full CDR-only starts and multichain target preservation have bounded technical evidence. Two-chain SUMO preparation and RFD4 refolding preserved chain sequences and MSA hashes; monomer routes produced the requested cardinality. | Small smoke tests demonstrate functioning software, not affinity, general efficacy or throughput. Multichain nanobody authoring was CPU-tested; no new multichain nanobody inference qualification. |
| Matched ESMFold2 comparison, Lab Book 0214 and docs/ESMFOLD2.md | Fast's model call was about 1.2–1.6× faster than Full at matched 3-loop/50-step settings on M4 Max, 40-core GPU, 64 GB. | Two inputs (96-residue monomer, 194-residue complex), sequence-only. Excludes loading/features/decoding. Not a campaign-speed or accuracy claim; do not reuse the old unequal-budget 4–13× comparison. |
| Motif mapping, Lab Books 0489–0491 and docs/MOTIF_BETA.md | Explicit residue-position maps are essential. Boltz's beta adapter and Protenix/IntelliFold sparse features passed CPU checks on the 41 pinned motifs. Choose the beta only for its supported benchmark inputs. | CPU feature validity does not qualify inference/cycling or enzyme activity. Only Boltz is wired to automatic cycles; Protenix/IntelliFold inference remains unqualified. The exact Artios 38-case subset is unverified. |
| Motif model/recovery smoke, Lab Book 0579; Validation 0259 | One KSI root, both ligand designers, one fixed cycle, four guided/untemplated Boltz predictions and real cancellation/replay passed. Native outputs and explicit ligand-identity receipts are retained. | One case, not all 41 or all search policies. Neither candidate passed the unchanged geometry gates. No independent-family, enzyme-activity or throughput claim; memory estimates remain uncalibrated. |
| Base installation, Lab Book 0579; Validation 0259 | All nine base component receipts and engine detection passed in an initially empty root, using public runtimes and verified model downloads without external developer tools. | One Apple M4 Max development Mac, macOS 26.6.1. Installation acceptance does not calibrate inference memory or substitute for fresh-Mac/update-install acceptance. |
| User's failed RFD3 fixed-framework nanobody trial, 2026-10-26 | Exclude this route. Offer supported RFD4 framework design or CDR X-token workflows instead. | Do not present RFD3 fixed-framework nanobody generation as a pending feature or recommended alternative. |
| ESMFold2Fast-600M initial qualification, Lab Book 0581; Validation 0261 | Explicit CLI/MCP complete-monomer qualification using the separate pinned Synthyra 600M model. At 96 residues, seed42, 3 loops/50 steps, one sample and 512 MiB cache, sampled footprint was 5.0–5.3 GiB versus Full 17.2–17.6 GiB on M4 Max40-core GPU/64 GB. | Bounded n=1 conditions and one repeat; accounted process footprint is not exact physical RAM. No16 GB hardware, accuracy or general speed claim. Larger Figure 2a qualification is separate (0582/0262). Transition chunking did not materially reduce this short-input peak. |

Figure 2a 600M benchmark expansion (Lab Book 0582, Validation 0262):40 measured predictions and
8 warmups passed on M4 Max40-core GPU/64 GB. Whole-session footprint for MBP370 was
11.13→7.31 GiB, with mean warmed requests9.18→13.47s; for the 916-residue citrate
dimer,28.31→18.02 GiB and76.01→84.51s. Arrows compare4096 MiB cache/chunk0 with
512 MiB cache/chunk32, changing both controls. The dimer is research-only;
no general complex route or16 GB certification is implied. Five seeds share one
resident session per condition. Preserve source timing/memory definitions.

## Decision rules that follow

- Protein targets: use SolubleMPNN for de-novo proteins and AbMPNN for supported
  antibody CDR proposals. LASErMPNN/LigandMPNN supply small-molecule context.
- ESMFold2Fast-600M is a separate sequence-only predictor available for complete
  prediction and compatible refinement, never a silent replacement for Full. Its uncalibrated
  memory admission requires a recorded override; do not infer safe lengths on16 GB.
- Full accepts complete sequences and supported fixed-framework CDR-only X-token
  starts. Fast and whole-chain Full X-token generation remain unsupported.
- Structural motif conditioning, sequence-motif preservation and sparse template
  guidance are different interventions. A target template never silently becomes
  a template for the designed chain. ESMFold2 supplies no template/pocket guidance.
- Guidance/search scores are optimization feedback. Keep untemplated checks and
  different-family assessment distinct; Fast and Full are the same family.
- Boltz P(bind) + ligand pLDDT/100 is the combined ligand objective. NESSO/PSICHIC
  screening and their optional optimization objectives are distinct; do not mix
  their scores or claim validated affinity for designed binders.
- Multichain RFD4 defaults to the existing minimum directional ipSAE across all protein
  chain pairs, including target–target pairs. Do not describe it as binder-only.
- Memory estimates are admission estimates, not measured peaks. RFD4/guided beta
  profiles remain uncalibrated; explicit overrides are recorded and do not imply
  accuracy, reliability or a machine-independent memory guarantee.

## Find the underlying data

Use the public evidence index to locate qualifying results and the versioned
release snapshots for older numbered entries. Released skill copies can use
the repository sources:

- [ESMFold2 comparison](https://github.com/t-j-fryer/iProteinStudio/blob/main/docs/ESMFOLD2.md)
- [RFD4 acceptance and capabilities](https://github.com/t-j-fryer/iProteinStudio/blob/main/docs/RFD4.md)
- [Motif beta qualification](https://github.com/t-j-fryer/iProteinStudio/blob/main/docs/MOTIF_BETA.md)
- [Public evidence index](https://github.com/t-j-fryer/iProteinStudio/blob/main/docs/EVIDENCE.md)
- [Historical Lab Book at 0.2.47](https://github.com/t-j-fryer/iProteinStudio/blob/v0.2.47-beta/LAB_BOOK.md)

For the user's current data, use projects_list → runs_list → run_status →
results_overview before results_query. Report attempted/completed counts, exact
cycle or derivative, engine and score role, cutoff, hardware and timing scope.
Cycle 00 is not an optimized design. Include failures and avoid choosing a
favorable cycle per arm without declaring it. Unequal budgets, target subsets
or different checking models do not establish a universal engine ranking.
Local raw campaign data is not bundled with this skill or automatically uploaded.

## ESMFold2Fast-600M

Lab0581/Validation0261 establish strict pinned loading and bounded Mac inference;
Lab0582/Validation0262 record the four-target Figure 2a benchmark (M4 Max, 40 GPU
cores, 64 GB, macOS 26.6.1; five measured seeds plus one warmup per target/profile).
For 370-residue MBP, standard/low-memory mean warmed request times were
9.18/13.47 s and whole-session accounted footprints 11.13/7.31 GiB. For the
916-residue citrate synthase dimer they were 76.01/84.51 s and 28.31/18.02 GiB.
Low memory used transition chunk 32/cache 512 MiB; the benchmark standard used
chunk 0/cache 4096 MiB (distinct from the app's conservative 512 MiB cache default).
Accounted footprint is not exact physical RAM. The dimer exceeds 16 GiB even in
the low-memory setting. These are source benchmark results, not measurements on
the user's machine. No actual 16 GB Mac, general accuracy, binding efficacy or
whole-model CUDA parity is qualified.

Lab0586/Validation0263 cover app/CLI/MCP integration, installation and output
contracts. Confidence is model-specific: pTM for monomers, ipTM for complexes,
protein ipSAE when available, pLDDT and PAE; none is an affinity head. Read actual
completed output receipts before reporting a workflow as successful.


## Design configuration candidate (Lab Book 0719)

Weighted framework/conformer preparation, explicit sequence/native objectives,
and shared atom-condition mapping have CPU/input/contract checks. The ESMFold2
ligand-confidence route reuses the existing complete-sequence ligand adapter.
These checks do not establish end-to-end GPU search performance, binding efficacy,
or score comparability between predictors. Native ligand rollouts still use
Boltz; multi-framework/conformer allocation excludes native rollout search.

## Deployed adapter identity (0.2.42 / bridge59)

ESMFold2 Full, Fast and Fast-600M now default to BF16 folding-trunk weights; each
prediction confidence record identifies its actual trunk precision and module
count. Small numerical changes can move a borderline gate. RFD4's optimized
path contains the qualified tiled layout and fused pair operations. Do not
interpret a kernel microbenchmark as a whole-campaign speedup.

Before a campaign requiring these implementations, check `system_detect`'s
verified `workflow_release` (generation2026111001 or a qualified newer release),
and the immutable plan's `code_snapshot.workflow_release`. The unchanged
upstream model revision does not identify these adapter changes. Source commits
alone do not deploy them. Existing jobs keep their accepted code; create a new
plan/campaign to use updated workflows.
