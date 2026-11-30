# Command reference

Generated from the public commands in the Studio CLI parser. Use `studioctl tools --profile run` for the request fields accepted by the installed bridge. See the [terminal walkthrough](../CLI.md) for a complete example.

## doctor

`studioctl doctor [-h]`

## tools

`studioctl tools [-h] [--profile {read,run}]`

## call

`studioctl call [-h] [--profile {read,run}] tool request_json`

## recipe-inspect

`studioctl recipe-inspect [-h] recipe`

## motif-catalog

`studioctl motif-catalog [-h]`

## evidence

`studioctl evidence [-h]`

## guide

`studioctl guide [-h] workflow`

## detect

`studioctl detect [-h]`

## projects

`studioctl projects [-h]`

## project-create

`studioctl project-create [-h] project`

## runs

`studioctl runs [-h] [--project PROJECT]`

## status

`studioctl status [-h] run_id`

## jobs

`studioctl jobs [-h]`

## jobs-cleanup

`studioctl jobs-cleanup [-h]`

## job-status

`studioctl job-status [-h] job_id`

## results

`studioctl results [-h] [--dataset DATASET] [--metric METRIC] [--hit-only] [--limit LIMIT] run_id`

## import

`studioctl import [-h] path`

## plan-nise

`studioctl plan-nise [-h] request_json`

Request schema: `nise_plan`. Pass a JSON file or `-` for standard input.

## plan-prediction

`studioctl plan-prediction [-h] request_json`

Request schema: `prediction_plan`. Pass a JSON file or `-` for standard input.

## plan-target

`studioctl plan-target [-h] request_json`

Request schema: `target_prepare_plan`. Pass a JSON file or `-` for standard input.

## plan-iterative

`studioctl plan-iterative [-h] request_json`

Request schema: `iterative_design_plan`. Pass a JSON file or `-` for standard input.

## plan-rfd3-denovo

`studioctl plan-rfd3-denovo [-h] request_json`

Request schema: `rfd3_denovo_plan`. Pass a JSON file or `-` for standard input.

## plan-rfd3-partial

`studioctl plan-rfd3-partial [-h] request_json`

Request schema: `rfd3_partial_diffusion_plan`. Pass a JSON file or `-` for standard input.

## plan-rfd3-motif

`studioctl plan-rfd3-motif [-h] request_json`

Request schema: `rfd3_motif_scaffolding_plan`. Pass a JSON file or `-` for standard input.

## plan-rfd4

`studioctl plan-rfd4 [-h] request_json`

Request schema: `rfd4_plan`. Pass a JSON file or `-` for standard input.

## plan-motif-beta

`studioctl plan-motif-beta [-h] request_json`

Request schema: `motif_beta_plan`. Pass a JSON file or `-` for standard input.

## plan-recipe

`studioctl plan-recipe [-h] request_json`

Request schema: `pipeline_recipe_plan`. Pass a JSON file or `-` for standard input.

## plan-engine-batch

`studioctl plan-engine-batch [-h] request_json`

Request schema: `iterative_batch_plan`. Pass a JSON file or `-` for standard input.

## plan-spatial-review

`studioctl plan-spatial-review [-h] request_json`

Request schema: `results_spatial_plan`. Pass a JSON file or `-` for standard input.

## list-candidates

`studioctl list-candidates [-h] request_json`

Request schema: `candidates_list`. Pass a JSON file or `-` for standard input.

## review-results

`studioctl review-results [-h] request_json`

Request schema: `results_review`. Pass a JSON file or `-` for standard input.

## compare-structures

`studioctl compare-structures [-h] request_json`

Request schema: `results_structure_compare`. Pass a JSON file or `-` for standard input.

## backbone-progression

`studioctl backbone-progression [-h] request_json`

Request schema: `results_backbone_progression`. Pass a JSON file or `-` for standard input.

## memory-estimate

`studioctl memory-estimate [-h] request_json`

Request schema: `memory_estimate`. Pass a JSON file or `-` for standard input.

## export-results

`studioctl export-results [-h] request_json`

Request schema: `results_review_export`. Pass a JSON file or `-` for standard input.

## export-run-record

`studioctl export-run-record [-h] request_json`

Request schema: `results_run_record_export`. Pass a JSON file or `-` for standard input.

## export-viewer-script

`studioctl export-viewer-script [-h] request_json`

Request schema: `viewer_script_export`. Pass a JSON file or `-` for standard input.

## start

`studioctl start [-h] plan_id plan_sha256`

## wait

`studioctl wait [-h] [--timeout TIMEOUT] job_id`

## cancel

`studioctl cancel [-h] job_id`

## resume

`studioctl resume [-h] job_id`

## job-recovery-check

`studioctl job-recovery-check [-h] job_id`

## job-cleanup

`studioctl job-cleanup [-h] job_id`

## job-log

`studioctl job-log [-h] job_id`
