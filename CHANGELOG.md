# iProteinStudio release notes

## 0.2.50 (build 126)

- Simplifies the guided RFD4 motif editor. It shows the new protein length as residues are selected and explains how backbone, individual side-chain atoms and binding partners affect the request.
- Moves length ranges, 3D geometry and sequence placement into separate expandable panels. Defaults and saved requests retain the same scientific settings.
- Continues to bundle CLI/MCP bridge 68 and workflow generation 2026120301.

## 0.2.49 (build 123)

- Adds a terminal walkthrough with lightweight setup, engine management, FASTA prediction, design and optimisation previews, and per-job memory confirmation.
- Adds job monitoring, completion waits, full-snapshot ranking and filtering, CSV review and shortlist ZIP export. The existing JSON commands and MCP schemas retain their contracts.
- Fixes design submission from campaign directories and restores saved RFdiffusion3 prediction structures in CLI and MCP results.
- All ten prediction cases and 23 of 25 workflow smoke cases passed on Apple GPU. The two other NISE cases ran GPU inference and stopped at their configured structural gate. Engine packages, checkpoints and memory policy retain their pins.
- Ships CLI/MCP bridge 68 and workflow generation 2026120301.

## 0.2.48 (build 122)

- Ships CLI/MCP bridge 67 and workflow generation 2026113002 with updated guidance for assistants on planning jobs and reviewing results.
- Adds five worked CLI requests to the source distribution. The minibinder and nanobody examples are tested through planning and queue registration with offline fixtures.
- Updates the public workflow guides, model requirements and benchmark documentation. The scientific engine versions and model weights keep their existing pins.

## 0.2.47 (build120)

- Show matching three-size memory observations in the app, CLI and MCP. The reference includes the default Fast-600M preset and single native RFD4 monomers.
- Use the measured BF16 admission profiles for supported ESMFold2 settings, including cold loading and explicit headroom. Count sequential predictor stages once at their peak for single-worker Protein Hunter plans.
- Add a software citation, examples and public benchmark index. Update the README and standalone CLI/MCP guidance.
- Bundle CLI/MCP bridge 66. Scientific engine packages, weights and default settings retain their existing pins.

## 0.2.46 (build117)

- Build, edit and share settings-only workflows through the form or drag-and-drop canvas. Open saved recipes with explicit project inputs.
- Configure greedy or beam search from completed RFD3 and Protein Hunter complexes. Expose guided RFD4 motif input and apo/holo assessment, and select catalog benchmark policies individually.
- Offer AntiFold alongside AbMPNN and LigandMPNN alongside LASErMPNN on compatible RFD4 sequence searches.
- Keep a resizable structure viewer in focus while reviewing hits. Group hits by backbone, see cycle progression, select from plots, and shortlist or compare filtered structures in bulk.
- CLI/MCP bridge65 adds named local commands for workflow plans, result review, alignment and clustering, progression, and selective export. The CLI runs without a desktop or MCP connection.
- Preserve pinned model runtimes and the optimized ESMFold2/RFD4 adapters. New plans record bridge65 and its workflow snapshot; previous jobs retain their bindings.

## 0.2.45 (build105)

- Add the offline Molart renderer to prediction and design structure viewers, with 21 upstream protein illustration styles, per-chain choices, Science/Art modes, lighting and PNG export.
- Keep one Molart option in Image style; select its presets through Chain style. Remove routine style descriptions, counts and parser/attribution paragraphs from the viewer controls; retain bundled licence notices.
- Preserve Illustration and Paper pocket for ligands, nucleic acids, atom/residue selections and recorded cones. Molart styling does not change source coordinates, scores or saved run results.
- Pin and bundle MIT-licensed Molart and Three.js with reproducible build tools and native offline viewer qualification. No runtime downloads or additional installations.
- CLI/MCP bridge61, server1.21.1, bundled skills and optimized scientific adapters remain unchanged.

## 0.2.44 (build102)

- Promote qualified Beta96–100 features: per-run memory review/consent, managed CLI-workspace discovery and automatic optimized GPU defaults. Existing frozen jobs retain their settings.
- Add context-aware result defaults, cycle medians, retrospective metric filters, sort direction, family caps and scored-sequence CSV export.
- Keep large results responsive with bounded rendering, background cached analysis, unchanged-result reuse and one selected 3D viewer.
- Add explicit CPU epitope/ligand-atom proximity, whole-ligand SASA burial and original geometry-receipt review without changing raw run verdicts.
- Promote the Paper pocket viewer preset, cutaway/opacity controls, PNG export and recorded cone overlays; add optional manuscript-style ChimeraX opening/script export throughout prediction and design results.
- Bridge61/server1.21.1 adds result review/export, portable viewer scripts, queued spatial analysis, fitted memory reports and schema-complete read/run CLI calls; update the bundled operating skill and public documentation.
- Preserve explicit memory-policy choices through composed CLI/MCP plans; retain the choice in the exact immutable plan.
- Preserve the qualified ESMFold2 BF16 and RFD4 tiled/fused adapters; no engine package, weights or scientific default precision changes in this release.

## 0.2.42 (build95)

- Ship the qualified ESMFold2 BF16 folding trunk and RFD4 tiled-layout/fused-pair adapters in app, CLI and MCP workflows. Record actual ESMFold2 trunk precision in prediction confidence files.
- Verify the optimized adapter hashes during packaging, staging and new-job snapshot creation; retain the workflow release manifest in immutable job snapshots.
- Refuse workflow downgrades in updated apps and headless installers. CLI doctor and MCP engine detection report the installed workflow implementation (bridge59).
- Existing jobs retain their frozen scientific code. BF16 can slightly change confidence and coordinates; the explicit FP32 environment override remains available.



## 0.2.41 (build94)

- Install CLI/MCP and selected engines from a source checkout/archive or extracted public app bundle without opening the app or installing developer tools.
- Add transactional resource staging, active-job protection, rollback/recovery and asset receipts while preserving models, projects and job snapshots.
- Add installed CLI/MCP launchers and `studioctl project-create` for headless onboarding.
- Keep scientific settings and MCP58 request schemas unchanged.


## 0.2.40 (build93)

- Add a shared Mac power-mode button across workflow execution screens and the
  main toolbar, plus a Power settings tab. Show the active source and mode.
- Offer explicit High Power and Automatic choices for the power adapter, using
  macOS administrator authorization and readback verification. Battery settings
  stay unchanged. Open Power Settings when support cannot be confirmed.
- No automatic host-mode changes on launch or job start. Existing scientific
  settings, keep-awake behavior and CLI/MCP58 remain unchanged.


## 0.2.39 (build91)

- Clear and replace numbers normally across workflow forms, prediction settings,
  motif cutoffs and geometry controls. Unfinished required values stay visible
  and block Start; clearing an optional cutoff turns that filter off.
- Edit exact binder-length lists without trailing commas being replaced by zero.
- Missing-engine warnings name the install entries and unavailable dependencies
  in Engines, including recommended workflows and target preparation.
- Scientific settings, models and the CLI/MCP58 contract are unchanged.


## 0.2.38 (build89)

Fix false ligand-geometry preflight rejection after Boltz standardization when
temporary atom-map labels changed stereochemical ranking. Atom identity and
stereochemistry are checked after removing those annotations. Genuine chemical
mismatches and ambiguous selections still fail. The app and portable CLI/MCP58
share the correction. Start a new run to use it; existing jobs keep their frozen
workflow code. Qualified with declared public/synthetic CPU fixtures, without
reading user molecules or run outputs.

## 0.2.37 — Geometry selections through native Boltz standardization

- Fix ligand geometry preflight when Boltz affinity standardizes the input chemical state. Trace input atoms through the pinned native standardizer; retain connectivity, isotope, stereochemistry and selection-ambiguity checks. Record the verified mapping in geometry receipts.
- Explain the behavior in the geometry form and report expected validation errors without a Python traceback. App, CLI and MCP57 share the correction.

## 0.2.36 — Refresh ligand workflow assets on upgrade

- Refresh the staged RFdiffusion3 campaign wrapper so the optional ligand geometry gate reaches existing CLI/MCP installations. Verify overlay content hashes during release packaging.

## 0.2.35 — Ligand geometry and interactive molecule views

- Keep the molecule-view heading on one line; resize the panel in both dimensions from its bottom-right grip, with remembered dimensions and double-click reset.

- Add optional contact/accessibility and Figure 4 biotin linker-exit hit filters across small-molecule binder workflows, with matching CLI/MCP56 settings and recorded geometry verdicts.
- Show sampled linker-exit cones over the tested structure, including read-only inspection of existing NISE receipts.
- Add rotatable 3D molecule previews, zoom/pan/reset controls and 2D navigation while retaining atom identity and condition labels.

## 0.2.34 — Motif partner assessment

- Retain selected protein/ligand partners during native motif scaffolding.
- Add final apo/holo structure prediction and explicit source-motif shape/placement RMSD hit criteria across app, CLI and MCP55.

## 0.2.33 — Native motif authoring

- Sample motif segment lengths from each design seed and explain native free-placement length accounting and geometry conditioning.
- Select motif residues and coordinate atoms from a structure or a separately predicted sequence structure. Expose native geometry, identity, indexing and scaffold-length controls.
- Highlight selected motif atoms, retain native residue numbering and reject changed inspected inputs.
- Default new RFD4 jobs to optimized kernels, with an explicit opt-out; preserve saved choices. Shared app, CLI and MCP 54 contract.

## 0.2.32 — Unified backbone design and explicit objectives

- Use T4 lysozyme (2LZM) as the built-in protein example, with verified PDB/CIF and explicit template guidance.
- Make RFD4 family budgets typeable, explain measured Metal speed/output checks, and combine Prediction setup controls in one form.

- Configure RFdiffusion3 and RFD4 in one form with an in-form generator selector.
- Allocate nanobody starts across multiple frameworks with adjustable weights.
- Select supported ranking metrics for sequence and native rollout searches; expose ESMFold2 ligand-confidence routes alongside Boltz.
- Share molecule analysis, conformer choices and atom conditions. Explain each action, preview suggestions and clear all conditions. Show labelled colour rings for every selected atom role.
- Add clickable RFD4 epitopes and clarify target/framework sequence alignments.
- Ship matching CLI/MCP 53 schemas, guidance, result objectives and retained preflight/execution code, including bundled ligand helpers.
- Show full workflow configuration directly and explain prediction concurrency versus sequential model reuse.
- Remove automatic standard-reference generation from optimized RFD4 jobs; retain output-integrity and resume checks. Exact comparisons remain in developer validation.
- Correct ESMFold2 ligand atom identity and controller routing without changing the supplied molecule or installing extra predictor dependencies.
- Native rollout search retains one framework/conformer per run. Computational scores are not experimental binding validation.

## 0.2.31 — Clearer design configuration

- Keep parameter names visible across design forms. Explain sampling temperature, amino-acid exclusions, chain roles and the optional reference-checked Metal operations.
- Offer all eight bundled nanobody frameworks with their own CDR ranges; add target preparation from protein sequences to the detailed RFD4 form.
- Add balanced length ranges, custom length counts, family-grouped predictor choices and saved protein hit filters. Preserve every candidate and its lineage.
- Preserve noncovalent ligand chemistry and atom identities throughout RFD4 protein/nanobody generation and refinement. Check complete assemblies separately from protein-interface confidence; covalently linked assemblies remain excluded.
- Deliver matching CLI, MCP 51, operating guidance and README documentation. New RFD4 jobs retain job-scoped sleep protection; existing jobs keep their saved code and settings.

## 0.2.30 — Correct RFD4 installation descriptions

- Remove the stale RFD4 experimental label and the incorrect claim that its portable runtime is unpublished. Keep memory-estimate limits separate from engine status.
- Document the actual macOS dependency requirements, including the RFD4 support-gate discrepancy and Protenix Kalign build requirement. OS gates, runtime archives and scientific settings are unchanged.
- Deliver corrected guidance through bridge 50.

## 0.2.29 — Clearer 600M descriptions and scientific acknowledgements

- Describe ESMFold2Fast-600M by its supported prediction/refinement capabilities across the app, installer, CLI, MCP and operating skill. Remove the blanket experimental label; retain explicit input and measured hardware limits.
- Expand README acknowledgements for the integrated scientific tools, model authors, Apple-silicon ports and supporting libraries; update bundled notices.
- Ship bridge 49 with the corrected guidance. Model weights, scientific algorithms, settings and existing job snapshots are unchanged.

## 0.2.28 — ESMFold2Fast-600M

- Add the separately pinned 600M model and encoder to Engines, Predict, target preparation, compatible sequence refinement, RFD3 checks, RFD4 protein/nanobody search and NISE structural checks. App, CLI, MCP and saved custom workflows retain its exact identity.
- Install the self-contained MLX runtime and 600M assets without downloading the 6B encoder. Expose transition chunking and allocator-cache controls, including a low-memory preset. macOS 26.2+ on Apple silicon is required; memory admission remains explicitly uncalibrated.
- Parse native confidence and interface metrics, retain seed/sample identity and avoid counting representative copies twice or mixing similarly named inputs. RFD4 results expose confidence from their exact prediction.
- Ship evidence-aware skills and Figure 2a benchmark context. 600M is sequence-only and does not support X-token initialization, template guidance or an affinity head. It does not replace the recommended Full/Boltz workflows or establish 16 GB hardware compatibility.


## 0.2.27 — RFD4 and intention-based design

- Add recommended easy/hard workflows, a custom builder organized by design intention, reusable workflow buttons and matching artwork. Protein targets can be structures or sequences, with colon-separated chains and the shared MSA policy.
- Integrate native RFD4 generation and conditions, sequence/refold iteration and beam search, ESMFold2 Full CDR X-token starts, and small-molecule scoring with Boltz binding probability plus ligand confidence.
- Expose the template-guided Boltz atomic-motif beta through the app, CLI and MCP. Preserve explicit source-to-query maps and separate guided proposals from untemplated checks. The unsuccessful RFD3 fixed-framework nanobody route is excluded.
- Publish a weight-free RFD4 portable runtime and the base installer selection. Fix RFD4 retry selection, exclude local cache metadata from model downloads, and repair extraction of directories containing only symlinks; keep model downloads separate and verified.
- Qualify a bounded KSI motif cycle with real pause/resume; fix native ligand identity mapping and frozen-reference replay. Broader design efficacy remains experimental.
- Ship evidence-aware operating skills and updated workflow documentation. Existing jobs retain their immutable code and runtime identities.


## 0.2.26 — ESMFold2 refinement handoff compatibility

- Remove empty and residual Studio epitope metadata from ESMFold2 Fast/Full refinement inputs. RFdiffusion3 generation hotspot choices remain intact in the original inputs; ESMFold2 refinement remains unrestrained.
- Add real-parser regression checks across metadata aliases and both ESMFold2 models. App, MCP 44 and CLI share the fix, alongside the automatic target-MSA correction from 0.2.25.
- No model downloads required. Previously accepted jobs retain frozen scripts and need a newly prepared plan to adopt the corrected handoff.

## 0.2.25 — Automatic target alignments in Protein Hunter

- Fix `msa: auto` being treated as a filename by the shared Protein Hunter runner, including RFdiffusion3 initialization followed by ESMFold2 Full refinement. Automatic alignment requests now reach the existing cache/server resolver; explicit alignment files keep their original behavior.
- App, MCP 43 and CLI share this correction. No model-weight download is needed. Existing accepted jobs retain their frozen scripts; affected failed jobs require a newly prepared plan with the corrected runner.

## 0.2.24 — Consistent workflows and efficient ligand scoring

- Unify Protein Hunter epitope selections across Boltz, Protenix Constraint and RFdiffusion3 initialization; choose whether supported refiners retain guidance. Unsupported engines explain that refinement is unrestrained.
- Preserve prediction-profile overrides through ligand screening and verification, record MCP defaults explicitly, honour zero recycles, and correct engine-setting descriptions.
- Boltz affinity defaults to 50 diffusion steps and one sample. Five affinity recycles and both native heads are unchanged. Advanced controls can restore the upstream 200/5 budget. Qualification on 48 biotin designs found close, non-identical scores; borderline decisions can change. Existing accepted jobs retain their snapshots.
- Reuse native LASErMPNN CPU models in small-molecule workflows. New sampling resets RNGs after loading; recorded sequences remain the source of truth for resume. NISE/RFD3 bound CPU residency to two one-thread workers; Protein Hunter uses one owner-scoped worker.
- NISE refinement and optimization overlap bounded next-parent CPU preparation with independent Boltz prediction chunks. Global NESSO/PSICHIC shortlist selection retains its barrier; geometry and selection criteria are unchanged.
- Reduce CPU output-reporting subprocesses and repeated coordinate parsing. No universal whole-campaign speedup is claimed.
- MCP 42 adds official optional RCSB discovery/import, supported workflow composition, engine/framework batches and portable candidate exports; improves cancellation-state consistency.
- Clarify Protein Hunter region-mode tabs and refresh artwork. Experimental lab compute pool is excluded.


## 0.2.23 — Exact RFdiffusion3 motif conditioning

- Fix atom-specific motif selections that could previously constrain additional, unrequested atoms. Disjoint buried/exposed selections still retain their intended values.
- Keep generated placeholders out of normal motif centring; fixed target and motif coordinates retain their shared placement. Partial diffusion preserves its real scaffold coordinates.
- A corrected portable RFdiffusion3 runtime is available through Engines. Earlier installations show Update; existing model weights are reused and saved jobs retain their recorded runtime.
- App, MCP 41 and CLI share the corrected runtime. No external Python, compiler or terminal setup is required.

## 0.2.22 — Clearer design controls

- NISE starts with initial backbone generation. Boltz P(bind) + ligand pLDDT/100 is the default objective; optional NESSO/PSICHIC controls are grouped separately.
- Selective Boltz affinity evaluation and resident model reuse are standard for new runs. Fixed proposal counts remain the default; variable counts are explained in Advanced. Ligand-local X-token controls are removed from the app. Saved-run resume keeps its recorded policy.
- Protein Hunter exposes its existing partial sequence redesign and Boltz sequence motif scaffolding modes, with source sequence/range validation and explicit scheduler and coordinate limitations. Motif placement now uses the recorded random seed.
- RFdiffusion3 Advanced setup adds recycles, precision, exact lengths, seeds, motif atom presets and partial-diffusion structured-region preference. Quick defaults are unchanged.
- MCP 40 and CLI planning support the same native region modes.

## 0.2.21 — Natural workspace and resident OpenFold

- New Terra Loop app icon, warm adaptive colours, sculptural workflow artwork, and a native introduction available from Help → Discover iProteinStudio. Choose System, Light or Dark appearance in Settings.
- Workspaces now group workflows under Predict and Design; Design opens a chooser for Protein Hunter, RFdiffusion3 and NISE. Existing saved runs and queues retain their workflow identities.
- OpenFold3 reuses one loaded model across Protein Hunter cycles and multi-input prediction/checking requests. Per-input receipts validate settings and saved outputs before reuse; structures appear as each prediction completes.
- CPU MPNN keeps imports and checkpoint tensors warm across requests while preserving upstream model construction and per-request random seeds. No additional model download or Python installation is needed for these changes.
- App, MCP 39 and CLI share the resident OpenFold policy. New resident requests honour explicit seeds; historical OpenFold command-line runs could substitute generated seeds. Saved benchmark continuations record their original effective seeds.
- Validation includes a six-wave OpenFold campaign, paired replay, checkpoint reuse and cold/warm MPNN sequence equivalence. No general OpenFold speedup factor is claimed.

## 0.2.20 — ESMFold2 Full 3/50 defaults

- New ESMFold2 Full predictions use 3 refinement loops and 50 requested diffusion steps, with an MSA cap of 128 where MSAs apply. App, MCP and CLI use the shared profile.
- Existing saved jobs and explicit scientific overrides retain their recorded settings. Fast remains sequence-only at 3/50.
- Updated model descriptions distinguish the matched-budget speed comparison from the historical Full 20/100 comparison.
- Incorporates the earlier RFdiffusion3 target preparation and independent Protein Hunter generation/refinement features.

## 0.2.19 — Predict targets for RFdiffusion3

- Predict a target from sequence and automatically use it in RFdiffusion3 or Protein Hunter RFdiffusion3 cycle 00.
- Optional hotspots, automatic target reading, and cached prediction reuse.
- Copy target structures and their saved prediction settings into each run before queueing.

## 0.2.18 — Separate Protein Hunter generation and refinement

- Choose RFdiffusion3 or a separate hallucination engine for cycle-00 backbones.
- Refine complete MPNN sequences with another engine, including resident ESMFold2 Fast/Full.
- Explicit guidance scope, exact target matching, audited seed handoffs, and stage-aware result labels.
- The native app, CLI and MCP share the workflow and reuse installed portable engines/weights.


## 0.2.17 — shared prediction profiles and measured preparation improvements

- New prediction profiles use up to 128 target MSA rows and 25 diffusion steps
  for Boltz2, IntelliFold Flash/Full, Protenix v2/Constraint and OpenFold3.
  Protenix Mini retains native 5 steps/4 recycles; ESMFold2 Full retains native
  100 steps/20 loops, and Fast remains sequence-only with 50 steps/3 loops.
- Per-engine scientific controls are available across Predict, Target Prep,
  Protein Hunter, RFdiffusion3 verification, NISE and MCP 36. Existing accepted
  jobs retain their frozen settings. Guidance, affinity, samples and generation
  controls remain independent.
- Includes exact-token IntelliFold sizing, measured resident preparation/cache
  improvements and the bounded ESMFold2 free-memory cache.
- Removes Protein Hunter's 96-trajectory form limit while retaining bounded
  worker concurrency. Target Prep caches distinguish scientific settings.
- See [settings and limits](docs/PREDICTION_PROFILES.md).

## 0.2.15 — predictable Jobs panel dismissal

- Jobs opens as a centered sheet instead of a large toolbar popover.
- A visible Done button and Escape close the queue; Show run dismisses it before
  navigating to the selected run. No job or engine behavior changes.

## 0.2.14 — clearer submission and one-click job cleanup

- Protein Hunter scaffold batches freeze one shared execution plan instead of
  preparing a full runtime for every scaffold plus the batch. All scaffold,
  input, runtime and provenance checks remain enforced.
- Saved batches that have not started show Prepared. All native submission
  routes show preparation stages and retain errors for diagnosis before Jobs
  registration, including calibration and target preparation.
- Jobs adds “Clean up abandoned jobs” across workspaces. It preserves live and
  waiting workers, results and history, and stops only verified leftovers.
- MCP 35 adds `jobs_cleanup` with the same ownership checks and profile scopes.

## 0.2.13 — ESMFold2 across fresh and upgraded installations

- RFdiffusion3 uses the app's frozen prediction orchestration with retained
  engine runtimes, so upgraded portable installations receive the new predictors.
- Refreshes the overlay staging revision and exposes the same route in MCP 34.
- Includes all ESMFold2 Fast/Full integration from 0.2.12 below.

## 0.2.12 — ESMFold2 Fast and Full MLX

- Experimental Fast/Full structure prediction in Predict, target preparation,
  RFdiffusion3 verification and Protein Hunter completed-sequence checks.
  Protein Hunter X-token hallucination retains the existing engines.
- NISE adds optional final refolds and complete-sequence ESMFold2 folding when
  NESSO or PSICHIC is the optimisation objective. Atom identity, geometry checks,
  per-input checkpoints and live structures are retained; ESMFold2 provides no
  Boltz affinity head or pocket/template guidance.
- Fast is sequence-only; Full accepts alignments in prediction workflows.
  Model details explain the measured speed comparison and different budgets.
- Self-contained runtime for Apple silicon/macOS 26.2+, with shared ESMC-6B and
  separately verified Biohub checkpoints. No external tools or Python installs.
- Credits to Fausto Milletari and contributors for the unofficial MLX port,
  Biohub for ESMFold2/ESMC, and Apple and contributors for MLX/MLX-LM.
- MCP 33 exposes the same engine choices and explicit NISE folding contract.

## 0.2.11 — resilient job monitoring and live Mac resources

- Temporary macOS process-inspection failures no longer abandon a running job.
  Supervision retries while retaining process ownership and the execution lock.
  Pending Stop requests resume safely when process identities can be verified.
- Job progress shows monitoring delays separately from the scientific stage.
  Recovery does not declare cleanup complete when process inspection is unavailable.
- A shared live resource panel shows estimated RAM, memory pressure, compression,
  swap writing, CPU/GPU activity and thermal state. Recent readings are included
  in Copy support report. GPU activity is whole-Mac and optional by OS/driver.
- MCP 32 exposes monitoring-warning/recovery state using the same durable broker.
  Existing jobs retain their frozen code: clean up an affected old job and make
  a new submission to use the supervisor fix. Saved outputs are preserved.

## 0.2.10 — structures appear as inputs finish

- Protein Hunter, Predict, RFdiffusion3 and NISE show finished structures during
  multi-input work, without waiting for a complete cycle, chunk or backbone bin.
  Native save boundaries cover Boltz, IntelliFold, Protenix and OpenFold.
- Live outputs retain their engine, sample, cycle and backbone/lineage identity.
  Structure availability does not imply geometry acceptance, affinity scoring or
  advancement. Completed scientific records replace previews without duplicates.
- Interrupted writes and stale files are excluded. Multiple IntelliFold seeds
  and RFdiffusion3 queues remain distinct. Existing frozen jobs keep their code.
- MCP 31 exposes the same native completion receipts through results_overview
  and the live_predictions dataset in results_query.
- Selecting a Protein Hunter example now starts with ten trajectories per engine.

## 0.2.9 — NISE RFdiffusion3 conditioning

- NISE exposes independent RFD3 generation contacts, buried/partly buried/exposed
  atoms and hydrogen-bond donors/acceptors. Explicit terminal exposure can guide
  biotin generation without reinstating a terminal SASA rejection rule.
- Atom-map identity, chemical donor/acceptor roles and incompatible accessibility
  selections are checked before inference. Generation settings are checkpointed;
  old saved requests retain inherited conditioning.
- Fresh NISE runs can explicitly use one or two resident Boltz workers with
  stage-directory submissions. RFD3 generation completes before those workers
  start. Worker count is recorded in the immutable plan; existing defaults remain.
- MCP 30 includes the same settings and optional NISE run names.

## 0.2.8 — portable engine launches

- Fix Protein Hunter and nanobody launches with downloaded portable Python
  runtimes. These runtimes do not include a virtual-environment activation
  script; Studio now selects the recorded engine interpreter directly and
  restores the caller's environment after each engine invocation.
- MCP engine installation now distinguishes its control Python from active
  prediction processes; real engine workloads still prevent concurrent updates.
- The portable Protenix Constraint installer now records its required memory
  patch contract. Engines correctly offers an update for older incomplete
  receipts instead of reporting them ready and failing at launch.
- Missing engine interpreters fail with an explicit repair message. There is
  no substitution of system Python or a different installed engine.
- RFdiffusion3 ligand requests now treat Boltz consistently as the built-in
  primary scorer. Listing it among extra verifiers no longer causes a late
  failure after prediction; independent extra engines remain selected.
- OpenFold now handles mixed target-MSA / query-only binder requests without
  losing the target alignment or contacting an MSA server for the binder.
- RFdiffusion3 preserves original ligand atom names separately from model
  features. Update RFdiffusion3 from Engines to install its new portable runtime;
  model inputs, coordinates and weights are unchanged by this export fix.
- Jobs allow a short orderly child-process shutdown while retaining the GPU
  lease. Abandoned children are still stopped, and cleanup retains the original
  prediction failure in the job diagnostics.
- MCP 29 ships the same corrected runner. Existing jobs keep their frozen code
  and runtimes: submit a new campaign to adopt this launcher correction.
- Model weights, precision, diffusion/recycle defaults and saved campaign
  settings are unchanged.

## 0.2.7 — NISE objectives and portable Phase 0 cohorts

- Choose whether NESSO/PSICHIC is a prefilter for Boltz or the optimisation
  objective. Objective mode uses Boltz for structures and geometry checks without
  running its affinity head; results identify the score source explicitly.
- New objective-mode cycle01 gates default to NESSO 0.4 (P(bind) + 1 minus
  placement entropy) and PSICHIC 0.2 (1 minus nonbinder). Both are adjustable;
  saved requests retain their settings. These are search cutoffs, not calibrated
  experimental binding probabilities.
- Export/import a portable Phase 0 cohort at the cycle01 pre-affinity boundary,
  preserving structures, sequences, lineage, geometry and cache checksums.
- Preserve explicit two-resident continuation policy and per-input seeding.
  This does not change worker counts or scientific settings of existing runs.
- MCP 28 exposes the same objective controls. Shared runtime staging defers while
  a campaign holds the execution lease; existing jobs retain their recorded code.

## 0.2.6 — preserve the packaged app signature

- Includes the job progress viewer, logging and safe recovery from 0.2.5.
- Bundled Python entry points suppress bytecode caches before importing bridge
  modules. Opening Jobs or using the bridge therefore leaves the signed app
  resources unchanged. The native job service also launches Python with `-B`.
- MCP 27 carries this correction; runtime packages and scientific settings are
  unchanged. This supersedes 0.2.5, whose post-download smoke check exposed the
  writable-bundle cache issue before local deployment.

## 0.2.5 — job progress viewer and safe recovery

- Open **Progress & logs** from Jobs or Activity to follow engine stages, elapsed
  time and live logs, or copy a privacy-filtered support report.
- New managed jobs record engine milestones and 30-second heartbeats. Heartbeats
  report elapsed time, not proof of GPU progress or an estimated completion time.
- **Check & clean up** can stop a live job or recover recorded child processes
  after its worker crashes. Process identities are verified; saved results,
  retained runtimes and shared lock files are preserved.
- Prepared, waiting, running and stopping campaigns now have distinct labels.
- MCP 26 includes the same broker logging and recovery implementation. Existing
  saved jobs keep their frozen code; submit a new job to adopt the new logging
  and process-identity receipts. Older unidentifiable leftovers may require a
  Mac restart; cleanup never guesses ownership from process names.
- Model weights, runtime packages, scientific settings and numerical precision
  are unchanged. Full-engine inference and fresh-Mac acceptance remain separate.

## 0.2.4 — reliable submission retries and cancellation

- Retrying the same saved submission reuses its plan and retained runtime rather
  than creating a new randomly named copy. Concurrent retries share preparation.
- Expensive pre-start verification no longer holds the global job registry lock.
- Stop tracks owned child processes across process-group changes and waits for
  their exit before releasing the GPU lease. Crash-protection lock inheritance
  remains enabled.
- Existing jobs keep their frozen workers and results. Create a new submission
  after updating to use the corrected worker; restart an already affected Mac
  first if an older orphaned process is holding the lease.
- No engine, model, scientific setting or numerical precision changed.

## 0.2.3 — simpler startup and current distribution guides

- Normal job startup no longer probes macOS's shared GPU temporary folder. The
  bounded diagnostic is available only when explicitly requested for support.
- Portable-install, runtime recovery, experimental screening and update guides
  now describe the released behavior. Dated acceleration proposals are archived
  separately from current instructions.
- Fixed a Python import-scope error in native Predict submission.
- Expanded regression coverage checks job dispatch without the probe, portable
  runtime preservation, experimental PSICHIC and documentation links.
- Engine packages, models and scientific settings are unchanged.

## 0.2.2 — GPU startup reliability

- Managed GPU jobs check macOS temporary-storage access before starting models.
  If the filesystem is unresponsive, Studio stops with a recoverable message
  and preserves completed results instead of leaving the prediction hanging.
- The check is bounded and never clears or resets shared GPU files. Model
  settings, runtime packages and numerical precision are unchanged.

## 0.2.1 — portable engines and experimental PSICHIC

- Engines install from versioned, checksum-verified GitHub runtime archives.
  Released profiles need no Xcode, Command Line Tools, Git or package builds on
  the user's Mac. Model weights download separately from their original providers.
- Experimental PSICHIC is available beside NESSO for ligand screening. It reports
  affinity and three class probabilities, ranks by 1 − predicted nonbinder, and
  retains Boltz structural verification. Existing saved settings still use NESSO.
- Interrupted runtime switches recover; earlier versions remain available for
  rollback. Managed jobs pin their runtime and retain private model-data copies.
- Shared adapters preserve existing engine settings, including the qualified
  Torch2.14 Boltz/IntelliFold profiles, NESSO caches and Flash padding optimization.
- These OpenFold3 and RFdiffusion3 runtime profiles require macOS26.2 or newer;
  Protenix v2/Mini requires26.0 or newer. These are minimums;26.6.1 qualifies.
- Current-machine qualification only. Fresh-Mac and cross-chip acceptance testing
  remain deferred. This uses the existing Sparkle-signed trusted-beta channel;
  the app and runtimes are not Developer ID signed or Apple notarized.

## 0.2.0 — updater foundation

- Build 42 pins PyTorch 2.14.0 for Boltz2 and shared IntelliFold Flash/Full,
  with hash-locked dependencies and versioned environments retaining rollback
  copies. Existing installations are prompted to update incompatible runtimes.
  IntelliFold random draws can differ from older Torch versions for the same seed;
  preserve the recorded runtime when reproducing an older run.
- NESSO reuses exact upstream ligand conformers and cloned amino-acid data within
  its resident session. Flash avoids excess padding for inputs of at most128 tokens.
  Neither change reduces model size, steps, recycles, precision or guidance.
- Installer recovery now checks the requested runtime version before reusing a
  committed environment.

- Build 41 audits results across all workflows: NISE exposes NESSO sequence
  scores before folding and reads committed Boltz affinity-head results with
  structure-receipt matching. Screening scores remain separate from Boltz scores.
- Predict results stay live, read completed chunk receipts before the final CSV,
  and group engine/model samples by input. Template-conditioned results are
  labelled, and per-sample confidences cannot be borrowed from another model.
- RFdiffusion3 retains completed predictions outside its ranked shortlist.
  Shared result views add search, stage and score-source filters; completed work
  remains accessible while campaigns run and after failures or restarts.

- Build 40 shows live NISE structures during Phase 0, directly from completed
  prediction checkpoints. Separate Phase 0 preparation, Phase 1 optimisation
  and final-check views retain earlier work, with stage progress, lineage/trajectory
  search, check-status filters and score distributions. Pending checks and absent
  affinity values remain explicit; saved beam selection is distinct from passing
  geometry. NISE progress is accessible from history before scoring starts.

- Build 39 makes nanobody budgets explicit: total across frameworks, the same
  number for each framework, or custom counts. Valid numeric edits apply
  immediately; invalid Protein Hunter fields block Start/Queue. The launch
  summary distinguishes independent trajectories from optimisation-cycle outputs.
- Combined Protein Hunter results retain earlier framework/engine campaigns,
  with framework and design-engine filters, unique trajectory identities, and a
  combined entry in run history. Existing saved batches work without rerunning.
- MCP contract 20 exposes batch parents and matching result filters and budget
  guidance. The optional NISE stage-directory continuation preserves per-input
  checkpoints and original scientific settings; default scheduling is unchanged.

- Build 38 adds NISE's optional ligand-local masking and MPNN repair branch,
  with two ordinary sampling parents plus one reserved repaired winner at the
  default total beam of three. New defaults are 1,000 starts, 64 proposals in
  the first optimisation cycle, 32 per parent later, 30 cycles and four-cycle
  patience. Geometry-first selective affinity, explicit budgets and replayable
  sampling receipts are shared by the app and MCP. Partial noising remains
  experimental and off by default.
- Hardens RFdiffusion3 atom conditioning, output qualification and resume checks;
  corrects OpenFold-3 Protein Hunter scheduling to its supported per-trajectory
  mode. MCP version 19 includes the updated workflow guidance and contracts.

- Adds in-app Apple Command Line Tools installation guidance to Setup and Engines.
  Open Apple's installer or Software Update directly, then retry the saved engine
  selection after the compiler check succeeds; Terminal and full Xcode are not required.

- Adds a nanobody scaffold checklist with equal or custom trajectory budgets per
  scaffold, repeated for each selected design engine. Adds the 128-residue 3EAK
  NbBCII10-FGLA VHH with the requested purification-tail removal and recorded CDR
  boundary provenance. Each engine–scaffold campaign has independent resume checkpoints.

- Adds optional NESSO screening of completed Protein Hunter ligand campaigns
  and RFdiffusion3 MPNN sequences, with a top-X shortlist and chosen structural
  verifier, durable checkpoints and separate score/result reporting.

- Corrects NESSO ranking to P(bind) + (1 − pocket-cropped protein–ligand
  placement entropy), following the upstream interface-confidence guidance. Rejects missing, invalid and near-zero placement entropy
  before shortlisting; records score components, rejection reasons and policy
  provenance in reports and displays the combined score in results.

- Adds independent initial-stage NESSO screening: per-lineage refinement shortlists,
  an unchanged unscreened structural gate, and a total expansion shortlist capped
  at one candidate per original lineage. Adds advanced stage-specific counts and
  RMSD controls, calculated budgets and resumable screening reports.
- Separates applicable Protein Hunter run settings from inactive UI restoration
  state in new manifests, while preserving older manifest loading.

- Adds NISE hotspot/exposed-atom selection with verified Boltz affinity labels,
  matching chemical states across engines, RFdiffusion3 atom translation and
  conditioning, and audited per-atom contact/SASA requirements before advancement.
  Fixes the missing initial contact helper and ligand RMSD sensitivity to row order.

- Makes workspace names single-click navigation buttons; Rename stays in the
  actions menu. Resets temporary detail-view state when changing workspaces.
- Configures matching Apple compilers and macOS SDK/libc++ headers for package
  builds, with a compile/link/run preflight before downloads and actionable
  Command Line Tools errors. Checks ProDy's native extension before activating
  the sequence-designer runtime.

- Adds OpenFold-3 and separate IntelliFold v2 Flash/Full design choices in
  Protein Hunter. Both checkpoints can run in one batch with full per-engine
  budgets, explicit saved model flags and independent checking-model controls.

- Changes Protein Hunter's design engine selector to a checklist, with the full
  trajectory budget per engine, per-campaign independent checking and separate
  results. Saves all engine campaigns before queueing; Stop/Resume operates on
  the durable batch and completed engines have verified artifact receipts.

- Adds optional structure templates to Predict, with explicit protein-chain
  selection and Guide mode for Boltz-2, IntelliFold and Protenix v2. Preserves
  run-owned inputs, checksummed preparation and directory batching.

- Adds a NISE initial-backbone selector: existing Protein Hunter hallucination
  or experimental RFdiffusion3, with shared downstream refinement/optimisation,
  visible length groups, audited diffusion batches and separate work budgets.
- Clarifies that installing NESSO also installs its ESM-2 650M dependency, and
  reuses exact checksum-verified ESM assets from existing Hugging Face caches.

- Separates NISE's initial backbone funnel from optimisation, adds typed budgets
  and explicit sequences-to-advance controls. The default is now 100 starts,
  matching the original fluorescein starting population.
- Adds optional experimental NESSO screening with a per-trajectory shortlist
  before Boltz, durable scores and rejection records, and an isolated optional
  engine install. Screening accuracy and throughput remain unvalidated in Studio.

- Adds a dedicated small-molecule NISE tab with the fluorescein example, atomic
  sequence/prediction checkpoints, optional final apo preorganisation, shared
  native/MCP jobs and trajectory/candidate results. Cross-cycle Boltz structure
  and affinity residency is available experimentally; no ligand speedup is claimed.
- Renames the existing iterative-design tab to Protein Hunter while preserving
  its saved workflow identity and previous campaigns.

- Adds recoverable workspace saving and reversible Archive/Restore.
- Routes native workflows through the durable shared job service, with queued
  status, confirmed stopping, restart reattachment and saved-input verification.
- Keeps dashboards attached to their originating workspace and saved thresholds.
- Adds named controls, reduced-motion support and previewable support reports.
- Moves live result/history loading off the UI thread and adds a documented
  contract runner, core test target, CI and reviewed upstream vendoring.

- Adds explicit experimental secondary-structure sequence priors to iterative
  de-novo design: natural, anti-helix, β-oriented, and combined modes.
- Separates cycle-00-only sequence bias from sustained MPNN-cycle bias, allowing
  matched-seed comparisons with identical starting sequences and strand/turn
  plans.
- Saves each β-oriented strand/turn plan with the trajectory, including
  solvent-friendly strand edges, alternating faces, and localized turn bias.
- Adds a target-aligned iterative-design trajectory to Structures: cycle 00
  through the final design cycle can be scrubbed, autoplayed and speed-adjusted
  using py2Dmol's frame controls. Independent validation folds are excluded
  from the optimization trajectory.
- Organizes RFdiffusion3 results as generated backbone → MPNN sequence
  derivative → paired complex/binder-alone validation, and iterative results as
  run → cycle → design/complex/binder artifacts.
- Makes no-epitope protein RFdiffusion3 design use reproducible whole-surface
  scanning with multiple solvent-accessible outward origins. It never silently
  falls back to the fixed target's centre of mass or invents hotspots.
- Requires the verified RFdiffusion3 EMA checkpoint provenance across managed
  installation, GUI and MCP runs.
- Updates the client-neutral MCP bridge to v8. `results_overview` now exposes
  the app-equivalent result hierarchy, saved child-level hit verdicts and
  iterative trajectory frames before agents query raw score tables. MCP's
  schema and workflow guidance also enforce whole-surface scanning whenever a
  protein epitope is omitted.
- Groups each iterative-design or RFdiffusion3 result with its generated/design
  structure, independent complex reprediction and binder-alone fold, showing the
  corresponding scores together in Browse Results and the live Structures/Hits
  tabs.
- Fixes the live iterative Hits parser silently dropping current post-check rows,
  and uses the saved multi-metric verdict consistently across summaries and hit
  galleries.
- Keeps moved/shared campaign folders browseable by resolving durable artifacts
  relative to the campaign while preserving their original recorded provenance.
- Adds optional checksummed target-fold guidance to iterative design for Boltz,
  Protenix v2 and IntelliFold v2 Flash/full. Independent validation and binder
  folding remain untemplated.
- Adds separate RFdiffusion3 de-novo, partial-diffusion and motif-scaffolding
  workflows, including bundled p53–MDM2 examples.
- Adds a live RFdiffusion3 results dashboard: accepted backbones and verification
  structures appear during the run with structure browsing, score histograms,
  summary statistics and saved hit-filter verdicts.
- Preserves exact source-motif → designed-residue correspondence through
  generation, MPNN and prediction, and scores recovery of every explicitly
  constrained motif atom after one global alignment.
- Fixes the MLX adapter dropping residue-specific motif side-chain atoms, and
  fails motif scoring when any requested atom is absent rather than scoring a
  misleading partial intersection.
- Fixes RFdiffusion3 score distributions appearing empty after a live campaign
  changes from backbone metrics to predictor metrics.
- Reuses one resident Boltz, IntelliFold or Protenix Mini model across every
  complex or binder-only RFdiffusion3 verification stage; full Protenix v2 uses
  its faster measured directory-wave policy instead of reloading per design.

- Adds cryptographically verified Sparkle updates for trusted betas and future
  Developer ID releases, with a visible **Check for Updates…** command.
- Adds update preferences for automatic checks and automatic app downloads.
- Keeps application updates separate from scientific engines and checkpoints.
- Adds a final, size-aware confirmation before any selected engine is installed.
- Preserves projects, results, alignments, environments and model weights when the app is updated.
- Fixes a clean-Mac launch crash caused by SwiftPM's generated resource accessor
  falling back to an absolute development-build path.
- Fixes fresh AntiFold installation by removing an unnecessary `wheel` entry
  whose newly introduced, unhashed dependency made the locked install abort.
- Fixes Protenix installation aborting after package installation because a
  shared-data path was expanded before its local variable was initialized.
- Corrects the published `filelock` hashes used by LASErMPNN's build bootstrap.
- Lets deliberately pip-free RFdiffusion3 environments write and verify their
  installation receipts after successful GPU/checkpoint validation.
- Shows ProteinMPNN, SolubleMPNN, LigandMPNN and AbMPNN explicitly as the
  automatically installed core sequence-design suite in Engines.
- Retries transient MSA-service failures in Predict and reports the actual
  provider/network cause plus a durable diagnostic log instead of the generic
  and often misleading “MSA server could not be reached” message.
- Isolates every ColabFold retry so a truncated or non-archive server response
  cannot be mistaken for a cached MSA download and poison all later attempts.
- Runs Boltz-2 in full FP32 on Apple GPUs and resets unused PyTorch MPS allocator
  blocks immediately before each prediction batch. This addresses a reported
  allocator-state-dependent silent-numerics defect in PyTorch 2.13 that can vary
  by Apple GPU and macOS build.
- Replaces IntelliFold v2/v2-flash's three failing Apple `GatherND` formulations
  (pair lookup, atom compaction and atom-count repeat) with equivalent
  order-preserving indexed lookups, retaining native MPS and forbidding a silent
  CPU fallback.
- Validates protein backbone geometry before any Boltz or IntelliFold output is
  accepted or marked resumable, with a useful failure instead of a corrupted
  structure in the library.
- Prevents Boltz from redownloading its 1.8 GB chemical-component archive when
  the verified extracted component library is already installed.
- Stores Protenix and IntelliFold detailed confidence arrays as lossless,
  SHA-256-verified gzip files after scoring and geometry checks.
- Keeps one canonical copy of structures and batch logs while galleries,
  selected results and per-trajectory views use durable relative references.
- Shares exact MSAs and independently resumable pipeline snapshots through a
  content-addressed APFS store, without changing or deleting older projects.
- Correctly reports that automatic Protenix v2/Mini prediction uses five
  diffusion samples while the other supported engines use one.
- Fixes successful IntelliFold predictions being rejected after inference when
  their canonical output followed upstream's `_inputs/predictions` directory
  layout; staged coordinate inputs remain excluded from geometry acceptance.

Trusted beta update archives are signed with the project's Sparkle EdDSA key,
but the beta application itself is not Developer ID signed or notarized by Apple.

This release does **not** download a model or checkpoint as part of the app
update. New scientific components remain explicit choices in **Engines**.
