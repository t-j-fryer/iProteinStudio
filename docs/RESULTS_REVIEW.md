# Results review

The Overview chooses **ipSAE(min)** when available for protein designs.
Small-molecule designs choose **Boltz combined score**:
`P(bind) + ligand pLDDT/100` (0–2, higher is better). The two components must
belong to the same assessment. If this score is unavailable, choose another
recorded metric in the picker; missing components are never treated as zero.
Protein predictions without ipSAE use another available confidence metric.

Select one or more bars in the score distribution, then choose **View in Hits**
to open a custom review of those score ranges. Use **Score ranges** to select
bars from the menu. The range control beside **Filters** clears the chart
selection. You can add further score or spatial criteria in **Filters**.

Below the score distribution, the cycle chart shows the **median of all scored
candidates in each recorded cycle**. It includes proposals that were not
selected for the next generation. Duplicate files do not add extra weight.
Unoptimized starting structures are excluded. Lines keep score sources and
assessment types separate. The stage/source/framework filters above apply to
both plots. NISE additionally keeps phases separate using its phase selector.
Runs without recorded cycle identity have no cycle plot.

In **Hits** (or **Filter & export** for predictions), select a candidate in the
left list to see its structure and scores in the main pane. Drag any viewer
corner to resize it and double-click a corner to fill the pane. The list has
its own page controls. Open **Details** for paired structures, sequence and
spatial measurements. Choosing a related structure there returns you to the viewer.

The **Backbones** list groups hits by starting family. Select the family row to
see cycle means and individual scores. Click a dot to open the structure that
supplied that score. Fit on the binder in **Compare & Diversity** to measure
changes in backbone conformation, or fit on the target to measure changes in
binder pose. Both require matching author Cα residue IDs on the selected chains.

The read-profile tools `results_backbone_progression` and
`results_structure_compare` expose those analyses through MCP and `studioctl`.
Use `candidates_list` for snapshot identity, candidate IDs and artifact indices.
The comparison can include the original sealed RFD4 start via
`starting_group_id`. It reports positional sequence identity, Cα coverage,
pairwise RMSD and optional cutoff groups. The CPU helper uses the installed
Boltz analysis environment for Gemmi and NumPy.

Open **Filters** and choose **Saved hits** to review the run’s saved passes, or
**Custom review** to choose your own metrics and cutoffs. With no custom score
rules, the review includes scored candidates. Every rule must pass. A missing or
nonfinite score fails that rule. **Apply Filters** updates the review and keeps
the selected candidate if it still matches. **Cancel** discards edits.

Scores are associated with a single cycle or sequence derivative. When that
design has a complex reprediction, its available scores take precedence over
the design structure; binder-alone values supply metrics absent from both.
Use the stage and score-source selectors to review one assessment type or engine
at a time. Original verdicts and raw scientific files are unchanged. Review
settings are remembered per run, separately in public and Beta preferences.

Choose the sort metric and **Highest first** or **Lowest first**. Missing scores
sort last. **Maximum per family** is applied after ranking, so it keeps the best
X designs under the chosen sort order. Zero or blank means unlimited.

**Export CSV…** saves the displayed selection in its current order. Columns
include design name, recorded design sequence, family/design identifiers,
recorded cycle, original saved verdict, selection mode, score sources and all
available scores. Missing values and unrecorded sequences are blank. pLDDT columns use 0–100, pocket
fractions use percent, and distances use Å. Text is quoted and spreadsheet
formula prefixes are escaped. Selecting an export destination does not change
the original results.

Large datasets use 25-item pages for families, candidates and hits. Rules, sorting,
family limits and CSV export operate on the entire matching set. Artifact cards
load the chosen structure in one interactive viewer instead of creating a
renderer per card. Overview/Hits calculations and CSV writes run in the
background; superseded filter requests cannot overwrite a newer selection.

Live refresh reuses unchanged checked snapshots. Coordinate/score metadata and
live chunk receipts invalidate the cache; the Refresh button forces a reread.
The scientific job's saved decisions and resume validation are independent of
this display cache.

The selected structure's **External viewer** menu lets you choose an installed
ChimeraX or other compatible viewer application. Studio remembers the app and
hands it the local PDB/CIF through macOS. Installation of a third-party viewer is
optional. Original structures remain in their run directories.

Protein/ligand proximity, burial and exact recorded geometry review are described
in [Spatial review and manuscript-style opening](RESULTS_SPATIAL_REVIEW.md). The
ChimeraX manuscript preset and script export are also available from prediction
results, the Predict pane and reusable prediction-library entries.

## Backbones, cycle progression and shortlist

Use **Backbones** in the Hits list to group matching designs by their recorded
family. Click a backbone name to show its scores and cycle progression in the
right pane. Use the chevron to expand or collapse its children without changing
the selection. Select a child to view its structure in the same pane. The list
pages by family and the expanded family pages by design.

Choose an assessment and score to see one dot per scored design and a line
through the mean for each cycle. Teal dots passed the recorded checks. An indigo
ring marks a design the search retained. The starting backbone is shown
separately when it has a comparable score. Expand **Design scores for cycle**
for the full table, including rows with missing scores. The summaries use all
recorded results for the selected backbone, including designs outside the
current Hit filters. RFD4 uses saved decision files and NISE uses recorded
optimisation advancement. Older records show **Unrecorded** when a decision is
unavailable.

Open **Design evidence** for the selected candidate’s recorded parent, search
decision, separate assessment verdicts and reasons for failed filters. Where
the archived starting backbone or parent is available, compare its shape or
target-relative placement with the current pose. The comparison reports Cα
coverage and substitutions at matched standard protein residues.

**Compare campaigns** in a completed RFD4 run compares same-target protein
campaigns with a common ipSAE(min) cutoff and compatible design-stage scores.
Sequence counts deduplicate within each run. Family counts count starting
families with at least one qualifying design. Rates need sealed active-time
records. Unknown time stays unavailable. The PD-L1 example uses a separate
matched-start dataset with specific epitope and held-out AF3 criteria.

Open **Shortlist** to add all matching designs or a chosen number of top
matches at once, ordered by the current sort and family cap. The flag beside
**Design evidence** still adds individual designs. **Shortlist** also opens
notes and ZIP export. In **Compare & Diversity**, choose filtered matches or
your shortlist and enter how many structures to include.
The archive contains the sequence/score CSV, available assessment coordinates
with SHA-256 digests, per-score provenance, notes and the filter policy at
export. A named **Saved filter** loads into the filter editor as a draft.
**Run record…** offers individual choices for sequences, selected coordinates,
review decisions, saved settings and files captured under the run’s Imports
folder. Settings and coordinates can contain target information. A run record
is a portable review archive. Reproducing the scientific run also requires
complete original inputs and compatible engines; archived settings can contain
local paths.

Compare two selected structures side by side, or enter the author chain IDs
to fit the second pose to the first. The fitted view uses the frame slider and
Illustration overlay. **Diversity** analyzes 2–24 poses. Fit and measure
the binder Cα atoms for backbone shape, or fit the target chains and measure the
binder Cα atoms for pose diversity. Chain IDs and residue numbering must match
across each measured pair. Incomparable poses and missing matches are reported.
Groups follow review rank, admitting a structure only when its RMSD is within
the cutoff for every current member. Export one representative per group
with chain choices, cutoff, coverage, cohort and memberships in the manifest.

## CLI and MCP

Bridge61 exposes `results_review` with the current run ID, optional metric,
`mode` (`all`, `saved`, `custom`), AND `rules` (`metric`, `comparison` from
`>=`, `<=`, `>`, `<`, numeric `threshold`), sort direction and `max_per_family`.
Missing/nonfinite scores fail rules and sort last. The first page returns a
`snapshot_sha256`; supply it on later pages (`offset`, `limit`, maximum100) so
changed results cannot silently change the selection. Source-specific metrics
are retained; optional `predictor` and `role` restrict the assessments. Cycle
medians include all recorded proposals before retrospective thresholds/caps,
separated by predictor, artifact role and context.

`results_review_export` applies the same selection to the whole bounded index,
not only the current page, and creates a ZIP containing `designs.csv` and
`review.json`. The CSV has design name, recorded sequence, stable IDs, cycle,
saved verdict and measured scores; JSON retains metric source and spatial
provenance. Blank sequences/scores remain blank. Text cells are protected against
spreadsheet formula interpretation. Use `export_read` to retrieve the archive.
The existing20,000-candidate bound fails explicitly rather than truncating.
A source scan beyond the bound must be narrowed to a child campaign.

Bridge63 adds `results_run_record_export` to the run profile. Select candidate
IDs from a current snapshot and explicitly choose `include_inputs`,
`include_structures`, `include_sequences`, `include_settings` and
`include_review`. Retrieve the ZIP with `export_read`. The manifest lists
captured file digests and runs without captured Imports files.

`memory_estimate(plan_id, plan_sha256)` reads the fitted report for a saved plan;
it never starts work or changes admission. Use `studioctl tools --profile run`
for the exact deployed schemas and `studioctl call` for CLI access.
