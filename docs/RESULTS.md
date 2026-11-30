# Review and export results

Open a run from **Jobs** or History. **Overview** shows the score distribution. Select a range and choose **View in Hits** to inspect the structures behind it. For protein interfaces the default metric, when available, is the smaller directional ipSAE. For ligand binding, the Boltz composite combines binding probability and normalised ligand confidence from one assessment.

## Follow a family

A family comprises the descendants of one starting structure. In **Backbones**, select a family to inspect its cycles and open the exact candidate represented by a point. The cycle chart summarises all scored candidates, including children that did not advance. When comparing coordinates, align on the binder to inspect changes in its fold, or on the target to inspect changes in binding pose.

## Inspect contacts and select candidates

In **Hits** (or **Filter & export** for predictions), choose **Saved hits** for the original verdicts or **Custom review** for a new set of criteria. Score rules must all pass. Missing scores fail an active rule. Use **Inspect pose IDs** or **Pick sites on pose** for spatial filters. Check chain, residue and ligand atom names on the assessed structure. **Any selected site** and **Every selected site** use different contact requirements.

Select the assessment source and sort metric before applying **Maximum per family**. The same sequence can appear in several files or rounds. A score from one assessment should be reported with the structure and sequence that produced it.

## Export a shortlist

**Export CSV…** saves the displayed candidates in order, with identifiers, sequence where recorded, family, cycle and available scores. A run-record ZIP can include selected structures, settings and provenance. Molart provides local illustrations; a ChimeraX export can reproduce a selected view externally. Keep a copy of the scientific coordinates as well as the image.

**Files & Settings** locates the underlying run. The managed project and its results live outside the application bundle. Deleting an app or changing a review filter does not delete a saved run. Retain inputs and checkpoints for workflows you intend to resume.

[Jobs](JOBS.md) · [CLI and exports](CLI.md)

## Export the subset you inspected

Choose the metric, comparison and threshold in the results filter. Check the number of candidates and families in the displayed subset before using **Export Hits CSV…**. Open a candidate to verify its sequence, score, family and cycle. A CSV is a results table; include the matching coordinate files when handing designs to a colleague for structural review.

![Results filter set to minimum directional ipSAE of at least 0.65](images/results-filter.png)

![Export Hits CSV control](images/results-export.png)

The illustrated cutoff is an example setting. The CLI [results review example](../examples/README.md) shows how to tie an export to a particular snapshot.
