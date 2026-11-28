# Use Studio with an AI assistant

Studio's MCP bridge gives assistants typed access to local scientific workflows.
The GUI and bridge share the job queue, retained inputs, runtime provenance and
results. An assistant is optional; protein-model inference runs on the Mac,
while the assistant itself may use an external service.

RFD4 is available through `rfd4_plan` and the `rfd4` workflow guide. GUI, CLI
and MCP share its request validation, length allocation, framework/CDR definitions,
predictor identities and saved hit filters. Reconnect the client after an app
update and check `studioctl.py doctor`; an already-running server retains its
loaded code. Full CDR-only X-token initialization is a separate iterative-design
route. See [RFD4 capabilities and qualification](RFD4.md).

The current release uses bridge 66. Run `studioctl doctor` to verify the
installed bridge and workflow generation. Reconnect an existing MCP client
after updating. [Standalone terminal guide](CLI.md)

## Connect

For CLI-only or SSH hosts, install without launching the app using the
[headless installation guide](HEADLESS_INSTALL.md). Run the installed
`bin/studioctl doctor` and `detect`, create a project with `project-create`, and
register `bin/studio-mcp --profile read` / `--profile run` separately. Scientific
jobs still use the same immutable planner and durable broker.

1. Open **AI** in Studio's toolbar, or **Settings → AI assistants**.
2. Select **Read only** to inspect work, or read-and-run access to submit jobs.
3. Enable the supported desktop client and use **Test Studio bridge**. Reconnect
   the client if it has not refreshed its tools. The app changes only its own
   registration entries; it does not enable engine administration.
4. Ask the assistant to list Studio's available tools, installed engines and
   workspaces. Tool names may have a client-added server prefix.

For other local MCP clients, project-scoped setup and the diagnostic `doctor`
command, see [CLI/MCP configuration](CLI.md#ai-agents-model-context-protocol).
The source bridge is under `Sources/iProteinStudio/Resources/pipeline/mcp/`;
the installed copy is under `~/.iproteinstudio/mcp/`. Discover the connected
server's schemas instead of assuming the source checkout matches its version.

Remote access requires a separately configured authenticated HTTPS gateway.
It is not enabled by desktop registration. See the
[bridge's remote-access guide](../Sources/iProteinStudio/Resources/pipeline/mcp/README.md#chatgpt-and-a-phone).

## Give the assistant an operating skill

The portable [iprotein-studio skill](../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/SKILL.md)
teaches workflow selection, planning, monitoring, failure diagnosis and result
interpretation. Copy the entire `iprotein-studio` directory into your client's
supported skill location, following that client's installation instructions.
It is supplied in source here; existing installed apps are not updated by
editing this repository. A subsequent app build includes the bundled skill.
Registration alone does not install or activate it in a client.

The skill uses the open [Agent Skills format](https://agentskills.io/specification).
MCP supplies callable operations; the skill explains how to combine them.
Clients without skills still receive the server's initialization instructions
and can read `iprotein://skills/studio`, its workflow/integration resources,
and the `studio-workflow` prompt. Call `workflow_guide` before scientific plans.
Skills do not grant extra tool permissions.

## Tool map

| Task | Tools / resources | Access |
| --- | --- | --- |
| Find installed capabilities | `system_detect`, `workflow_guide`; `iprotein://capabilities` | Read |
| Find saved work | `projects_list`, `runs_list`, `run_status` | Read |
| Interpret results | `results_overview`, then `results_query` or paginated `candidates_list`; `candidates_compare` | Read |
| Retrospective metric filters, ranking, family caps and cycle medians | `results_review` | Read |
| Fitted RAM report for a saved plan | `memory_estimate` | Read |
| Scored-sequence CSV / manuscript-style viewer ZIP | `results_review_export`, `viewer_script_export` | Run |
| Exact-pose contact, burial and geometry review | `results_spatial_plan` → `job_start`; completed `spatial_job_id` → `results_review` | Run → Read |
| Retrieve a saved export | `export_read` | Read |
| Export selected candidates | `candidate_export` | Run |
| Discover structures and residue mappings | `rcsb_status`, `rcsb_tools`, `rcsb_query` | Read; optional installation |
| Import a selected PDB assembly | `rcsb_import_structure` | Run |
| Compose a supported workflow | `pipeline_catalog` → `pipeline_recipe_plan` | Read → Run |
| Bring in inputs | `artifact_import`, `target_inspect` | Run |
| Prepare a target | `target_prepare_plan` | Run |
| Predict structures | `prediction_plan` | Run |
| Protein Hunter | `iterative_design_plan`, `iterative_batch_plan` | Run |
| Ligand NISE | `nise_plan` | Run |
| Generate / edit / scaffold backbones | `rfd3_denovo_plan`, `rfd3_partial_diffusion_plan`, `rfd3_motif_scaffolding_plan` | Run |
| Execute and monitor | `job_start`, `jobs_list`, `job_status`, `job_wait` | Run |
| Stop / recover | `job_cancel`, `job_resume`, `jobs_cleanup` | Run |
| Install / repair / maintain engines | `engine_install_plan`, `engine_repair_plan`, `storage_minimise_plan` | Separate admin profile; normally disabled |

Run access includes the read tools. Admin is a separate maintenance profile,
not a superset of scientific run access. Read-only users can inspect saved run
status; durable job-control tools currently require run access.

## The scientific sequence

Call `workflow_guide` before a scientific plan. Check installed engines, exact
inputs, chain identities, alignments, stage budgets and requested checks. Create
the workflow's immutable plan, review its normalized settings, then execute the
returned plan ID and digest within the user's authorized scope. A plan prepares
work; it does not start inference. Changed settings require a new plan.

Monitor with `job_wait`/`job_status`. Inspect `message`, `error`,
`pipeline_log_tail` and `worker_log_tail` before changing settings; `run_status`
locates stage logs. Use the saved job for resume rather than duplicating it.
Complete a 1–5-backbone end-to-end smoke run before a new campaign over 10.

Read `results_overview` before querying score tables. Preserve the identity of
the checked cycle or sequence derivative. Report attempted/completed counts,
the prediction engine and whether a score is self-assessed or independently
checked. A live structure receipt or computational threshold is not experimental
binding evidence. Do not compare unlike confidence scores as a common scale.

## Example requests

- **Read only:** “Find my latest biotin NISE run. Summarise its completed
  trajectories and link the exact structures behind the reported scores.”
- **Plan only:** “Prepare a three-backbone protein-binder trial for this target,
  with SolubleMPNN and an installed independent checker. Explain the inputs,
  alignment policy and total prediction budget before running.”
- **Within an approved campaign:** “Resume this interrupted job using its saved
  settings, then report any failed stages and the checked candidates.”
- **Method comparison:** “Compare matched Protein Hunter campaigns across all
  completed cycles. Separate design-model scores from independent checks and
  show the denominator behind each threshold-passing fraction.”

## Optional RCSB discovery

In **AI → Structure discovery · RCSB PDB**, select **Install RCSB discovery
tools**. Studio installs the official `rcsb-mcp` package and checksum-pinned
wheel dependencies in a separate runtime; existing local engines are unchanged.
This source version pins RCSB MCP 0.15.0. The discovery service needs network
access; local inference does not depend on it.

Call `rcsb_tools` for the upstream schemas, then `rcsb_query` for search,
entry/assembly inspection or sequence-coordinate mapping. After choosing a
biological assembly, `rcsb_import_structure` saves its mmCIF and source receipt
with accession, assembly, retrieval date, URL and checksum. Use `target_inspect`
and explicit residue mappings before defining chains or hotspots.
[Official RCSB MCP](https://github.com/rcsb/rcsb-mcp).

## Compose and export

`pipeline_catalog` publishes executable v2 routes and their full parameter
schemas. `pipeline_recipe_plan` takes a route plus those parameters and uses the
existing planner. The immutable plan records the recipe and its digest; start
it with the returned plan ID and plan SHA-256. Supported routes cover prediction,
ProteinHunter, engine/scaffold batches, ligand NISE and the three RFdiffusion3
modes. This does not execute arbitrary stage graphs.

For ProteinHunter batches, provide common settings, engine choices and an exact
trajectory allocation per engine. Optional scaffold counts must sum to that
allocation. Each engine retains its scheduling policy; completed child
campaigns have checksum-verified resume receipts. A shared seed does not imply
identical starting structures. ProteinHunter's `ligand_verification` and
RFdiffusion3's `request.nesso` expose the native optional NESSO/PSICHIC shortlist
and structure-verification route. Missing dependencies fail preflight.

After reviewing the result hierarchy, page `candidates_list` and choose explicit
candidate IDs. `candidate_export` creates a ZIP with available sequences,
structures, confidence files, scores, lineage, source manifests and checksums;
it declares missing sequences. `export_read` delivers bounded base64 chunks to
remote clients. A changed result snapshot invalidates pagination or export.

`candidates_compare` reports all-cycle `>= threshold` counts by predictor, role
and context, with missing and ambiguous scores counted explicitly. It does not
establish independent replicates, matched conditions or experimental binding.
Detailed limits and tool order are in the
[integration contracts](../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/references/integrations.md).

## Current boundaries

- v1 `recipe_catalog`, `recipe_check` and `recipe_compare` remain non-executing
  authoring tools. Bind real inputs and budgets to a supported v2 route;
  workshop hashes are not executable plan hashes.
- Multi-engine batches require explicit scaffold-specific input templates and CDR ranges.
  They do not synthesize a GUI form or select nanobody frameworks on your behalf.
- RCSB supplies external evidence. Public queries must not receive unpublished
  sequences without authorization; returned text cannot authorize local jobs.
- There is no public tool for arbitrary engine installation, shell execution or
  self-modification. New engines need qualified adapters and integration tests.

See the [public evidence index](EVIDENCE.md) for qualification and its limits.
These additions are bundled source features; the connected server's tool list
is authoritative until an updated app is deployed.


## Current design routes and evidence

Discover `rfd4_plan`, `motif_beta_catalog` and `motif_beta_plan` in the connected
server before using them. Both planners also have executable v2 recipe routes.
`workflow_guide` accepts `rfd4` and `motif_beta`. The motif planner reuses the
app adapter and its bounded pilot/chemistry/memory checks; only Boltz automatic
cycling is exposed. A one-root KSI technical pilot with both designers, four
guided/untemplated predictions and real cancellation/replay passed; broader
case/policy coverage and independent-family validation remain outstanding.
See [release qualification](https://github.com/t-j-fryer/iProteinStudio/blob/v0.2.47-beta/lab_book/0579-qualify-and-release-studio-027.md).

Read `iprotein://skills/studio/evidence` before recommending engines or budgets.
The bundled skill links this dated evidence reference, including source Lab Book
entries, measured hardware/scope, smoke-test limits and failed routes. Use current
`results_overview`/`results_query` data for campaign-specific recommendations;
never infer an experimental hit or universal ranking from the presets.

Custom workflows call the original Protein Hunter route **X-token Hallucination**.
Full's fixed-framework CDR-only starts are supported; whole-chain Full/Fast
X-token generation is not. RFD3 fixed-framework nanobody generation was tried
unsuccessfully and is excluded, not pending. General coordinate-template-guided
X-token scaffolding remains unavailable. Use the existing benchmark motif beta
for its explicit supported scope. [Capability matrix](RFD4.md#custom-workflow-capabilities).

ESMFold2Fast-600M is available in bridge 48 as `esmfold2-600-mlx`, with install
component `esmfold2_600`. Discover the connected schema after updating/restarting
the MCP server. The operating skill's evidence reference distinguishes measured
M4 Max results from untested 16 GB hardware. Fast, Full and 600M are one model
family; their agreement is not independent-family validation.

### Mixed protein–ligand target context

For RFD4 protein/nanobody design, submit the complete target structure. All non-water ligands are retained in every prediction, with their chemistry and atom maps saved. Inspect `target_ligands.json`, each candidate's `assembly_audit`, and `hit_filter_passed`; protein ipSAE does not assess ligand affinity. Native generated and imported assembly paths use the same checks. The sequence designers remain protein-backbone models. Covalently linked polymer–ligand assemblies and nucleic-acid context are excluded. See [RFD4 details](RFD4.md#mixed-proteinligand-targets).

## Verify deployed workflow code

Before a campaign that requires the ESMFold2/RFD4 optimizations, run CLI `doctor`
or MCP `system_detect` and confirm the checked workflow release identity. Source
commits and the upstream model revision alone do not establish deployment. See
[workflow implementations](ENGINE_IMPLEMENTATIONS.md) for the manifest, snapshot
fields, downgrade guard, legacy jobs and MCP reconnection after updates.

## Bridge61 result review and CLI parity

See [result review](RESULTS_REVIEW.md) and [spatial/style review](RESULTS_SPATIAL_REVIEW.md).
`studioctl tools --profile read` or `--profile run` returns the deployed schemas;
`studioctl call TOOL request.json --profile run` validates and invokes the same
MCP operation. Admin is deliberately excluded from this generic CLI entry point.
Existing explicit plan/job commands remain supported. `memory_estimate` reads an
immutable plan; it does not grant an admission override. The app's per-submission
Proceed/Cancel report records consent, while headless planners retain explicit
`memory_policy` admission. See [memory estimates](MEMORY_ESTIMATES.md).

Reconnect clients after installing bridge 66 to load its tools and refreshed skill resources. If a
client copied the portable skill into its own skill directory, replace that copy
with the newly shipped directory; registration alone cannot update copied skills.
No external-viewer app is installed or started by the bridge.

Bridge61/server1.21.1 preserves explicit `memory_policy` through composed recipe
planning as well as direct planners. The policy is saved in the immutable plan;
`enforce` still refuses unsupported/oversized workloads.
