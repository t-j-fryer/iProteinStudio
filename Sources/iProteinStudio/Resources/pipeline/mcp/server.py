#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import json
import os
import sys

# Entry points may run directly from a sealed application bundle.
# Never create Python caches beside the signed resources.
sys.dont_write_bytecode = True
from pathlib import Path
from typing import Any, Callable, Dict, List

from iprotein_mcp import __version__
from iprotein_mcp.broker import cancel_job, list_jobs, load_state, resume_job, start_job, wait_job
from iprotein_mcp.catalog import detect_engines, list_projects, list_runs, query_results, read_resource, results_overview, run_status, workflow_guide
from iprotein_mcp.common import StudioError, append_audit, import_artifact, validate_schema
from iprotein_mcp.inspect import inspect_target
from iprotein_mcp.nise import nise_plan
from iprotein_mcp.rfd4 import plan as rfd4_plan
from iprotein_mcp.motif_beta import plan as motif_beta_plan, catalog as motif_beta_catalog
from iprotein_mcp.plans import admin_plan, iterative_plan, load_plan, prediction_plan, rfd3_plan, target_prepare_plan
from iprotein_mcp import exports, research, composition, review, portable_recipe
from iprotein_mcp.recipes import SCHEMA as RECIPE_SCHEMA, recipe_catalog, recipe_check, recipe_compare


SCHEMAS = Path(__file__).resolve().parent / "schemas"


def schema(name: str) -> Dict[str, Any]:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


EMPTY = {"type": "object", "additionalProperties": False, "properties": {}}
PROJECT_OPTIONAL = {"type": "object", "additionalProperties": False, "properties": {"project": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 500}}}
RUN_ID = {"type": "object", "additionalProperties": False, "required": ["run_id"], "properties": {"run_id": {"type": "string"}}}
JOB_ID = {"type": "object", "additionalProperties": False, "required": ["job_id"], "properties": {"job_id": {"type": "string"}}}
WORKFLOW_GUIDE = {
    "type": "object", "additionalProperties": False, "required": ["workflow"],
    "properties": {"workflow": {"enum": ["nise", "prediction", "iterative_design", "rfd3_protein_binder", "rfd3_partial_diffusion", "rfd3_motif_scaffolding", "rfd4", "motif_beta"]}},
}

SERVER_INSTRUCTIONS = (
    "Before planning scientific work call workflow_guide for that workflow. For protein de-novo binders use "
    "SolubleMPNN by default, never LASErMPNN/LigandMPNN, and omit contig so Studio derives it. When no epitope "
    "is known use binding_site_mode=surface_scan; never substitute the fixed protein's centre of mass. Complete a "
    "1-5-backbone end-to-end smoke run before a new campaign over 10 backbones. Use immutable plan then "
    "job_start; poll job_wait/job_status. On failure read message, error and pipeline_log_tail before changing "
    "settings; managed run logs never require arbitrary folder or shell access. After results exist, call "
    "results_overview before results_query: iterative results are run→cycle→artifacts and RFdiffusion3 results "
    "are backbone→MPNN derivative→complex/binder-alone validation. A hit belongs to the checked cycle or "
    "derivative, not automatically to its parent. Read iprotein://skills/studio for the portable operating "
    "instructions. Use pipeline_catalog for supported executable v2 recipes; workshop v1 recipes are not plans. "
    "Use candidates_list and candidate_export to preserve exact identities, and export_read to deliver files "
    "to remote clients. Use results_review for retrospective filters/medians and results_review_export for CSV; "
    "viewer_script_export provides manuscript-style ChimeraX handoff. Use results_backbone_progression for "
    "family cycles and results_structure_compare for exact saved Cα comparisons. Spatial analysis requires "
    "results_spatial_plan then job_start; apply completed spatial_job_id in results_review. RCSB queries contact public services; select an explicit biological assembly and map "
    "residue numbering before translating hotspots."
)


def rfd3_schema(mode: str) -> Dict[str, Any]:
    value = schema("rfd3-v1.json")
    value["properties"]["request"]["properties"]["design_mode"] = {"const": mode}
    return value


def tool(description: str, input_schema: Dict[str, Any]) -> Dict[str, Any]:
    return {"description": description, "inputSchema": input_schema}


RESULT_QUERY = {
    "type": "object",
    "additionalProperties": False,
    "required": ["run_id"],
    "properties": {
        "run_id": {"type": "string"},
        "dataset": {"type": "string"},
        "metric": {"type": "string"},
        "hit_only": {"type": "boolean", "default": False},
        "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
    },
}
RESULT_OVERVIEW = {
    "type": "object",
    "additionalProperties": False,
    "required": ["run_id"],
    "properties": {
        "run_id": {"type": "string"},
        "framework_id": {"type": "string", "description": "Optional scaffold ID for an iterative batch."},
        "design_engine": {"type": "string", "description": "Optional engine ID for an iterative batch."},
        "hit_only": {"type": "boolean", "default": False},
        "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 100},
    },
}
ARTIFACT_IMPORT = {
    "type": "object", "additionalProperties": False, "required": ["path"],
    "properties": {"path": {"type": "string", "minLength": 1}},
}
TARGET_INSPECT = {
    "type": "object", "additionalProperties": False, "required": ["kind"],
    "properties": {
        "kind": {"enum": ["protein", "ligand"]},
        "structure": {"type": "string"}, "smiles": {"type": "string"},
        "resname": {"type": "string"}, "chain": {"type": "string"},
        "chains": {"type": "array", "items": {"type": "string"}},
    },
}
TARGET_PREPARE = schema("target-prepare-v1.json")
JOBS_LIST = {
    "type": "object", "additionalProperties": False,
    "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 500}},
}
JOB_WAIT = {
    "type": "object", "additionalProperties": False, "required": ["job_id"],
    "properties": {
        "job_id": {"type": "string"},
        "timeout_seconds": {"type": "integer", "minimum": 0, "maximum": 55, "default": 30},
    },
}
ENGINE_INSTALL = {
    "type": "object", "additionalProperties": False, "required": ["components"],
    "properties": {
        "components": {
            "type": "array", "minItems": 1, "uniqueItems": True,
            "items": {"enum": ["boltz", "boltz-affinity", "intellifold", "intellifold-full", "protenix-v2", "protenix-mini", "protenix-constraint", "openfold-3", "esmfold2-full", "esmfold2-fast", "antifold", "lasermpnn", "rfd3"]},
        }
    },
}

TOOLS: Dict[str, Dict[str, Any]] = {
    "recipe_catalog": tool("Prototype authoring catalogue and sample recipes. No installation check, plans or execution; read-only.", EMPTY),
    "recipe_check": tool("Check a prototype recipe's typed stage connections and return a review handoff. A valid recipe is NOT executable or a frozen scientific plan.", {
        "type": "object", "additionalProperties": False, "required": ["recipe"], "properties": {"recipe": RECIPE_SCHEMA}}),
    "recipe_compare": tool("Compare two prototype recipes, expose changed controls and propose a review checklist. Does not measure or run anything.", {
        "type": "object", "additionalProperties": False, "required": ["baseline", "variant"],
        "properties": {"baseline": RECIPE_SCHEMA, "variant": RECIPE_SCHEMA, "purpose": {"enum": ["design_strategy", "runtime"]}}}),
    "system_detect": tool("Detect managed engines. Report the returned state exactly; only state=ok is runnable. Read-only.", EMPTY),
    "workflow_guide": tool("Get Studio's workflow order, scientific defaults, routing rules, smoke-test policy, and common failure traps. Call this before creating a scientific plan.", WORKFLOW_GUIDE),
    "projects_list": tool("List managed iProteinStudio projects. Read-only.", EMPTY),
    "runs_list": tool("List recognized prediction, iterative-design and RFdiffusion3 runs.", PROJECT_OPTIONAL),
    "run_status": tool("Read durable run state, result files and bounded log tails.", RUN_ID),
    "results_overview": tool("Read the app-equivalent scientific hierarchy before interpreting results: iterative run→cycle→design/complex/binder artifacts (plus target-aligned trajectory frames), or RFdiffusion3 backbone→MPNN derivative→complex/binder validation. Hit verdicts remain attached to checked variants.", RESULT_OVERVIEW),
    "results_query": tool("After results_overview, read one normalized CSV dataset and optionally summarize a numeric score distribution.", RESULT_QUERY),
    "artifact_import": tool("Copy an explicitly allowed input file into immutable content-addressed Studio storage and return its digest.", ARTIFACT_IMPORT),
    "target_inspect": tool("Inspect exact chains, sequence, canonical target contig, and coarse exposed-residue candidates, or RFD3-compatible ligand atoms. Exposure candidates are not a validated epitope.", TARGET_INSPECT),
    "target_prepare_plan": tool("Validate and freeze a target-only structure prediction with an explicit alignment policy.", TARGET_PREPARE),
    "nise_plan": tool("Freeze a ligand NISE search using LASErMPNN and Boltz structure/affinity scoring. Cross-cycle residency is experimental; apo preorganisation is a final shortlist analysis.", schema("nise-v1.json")),
    "prediction_plan": tool("Validate and freeze a prediction batch without starting GPU work.", schema("prediction-v1.json")),
    "iterative_design_plan": tool("Validate and freeze an iterative-design request; Studio injects its measured scheduling policy. Experimental antihelix/beta/mixed sequence priors are accepted as explicit runner arguments and must be evaluated from predicted coordinates.", schema("iterative-design-v1.json")),
    "motif_beta_catalog": tool("List pinned benchmark motifs and qualification limits for the template-guided Boltz beta.", {"type":"object","additionalProperties":False,"properties":{}}),
    "motif_beta_plan": tool("Freeze a bounded benchmark motif preparation, RFD3 pilot or template-guided Boltz comparison through the existing managed adapter. Does not start inference.", schema("motif-beta-v1.json")),
    "rfd4_plan": tool("Freeze an RFD4 generation or protein search campaign, including inputs, runtime and exact prediction budget. Calls no model during preflight.", schema("rfd4-v1.json")),
    "rfd3_denovo_plan": tool("Validate and freeze an RFD3 campaign. With no protein epitope, omit hotspots and binding_site_mode resolves to whole-surface scanning with multiple outward solvent ORIs—never target COM. Use solublempnn by default, omit contig, and predict every candidate before ranking.", rfd3_schema("deNovo")),
    "rfd3_partial_diffusion_plan": tool("Validate and freeze protein-complex partial diffusion with partial_t in Angstroms and target coordinates fixed upstream.", rfd3_schema("partialDiffusion")),
    "rfd3_motif_scaffolding_plan": tool("Validate and freeze motif scaffolding with explicit non-empty residue atom selections.", rfd3_schema("motifScaffolding")),
    "job_start": tool("Start an immutable plan after checking its digest and exact installed script provenance. Expensive and mutating.", schema("job-start-v1.json")),
    "jobs_list": tool("List durable agent jobs and their bounded log tails.", JOBS_LIST),
    "job_status": tool("Read durable status plus actionable message, error, and bounded pipeline_log_tail. Diagnose these fields before changing settings or requesting filesystem access.", JOB_ID),
    "job_wait": tool("Wait at most 55 seconds for a job state change, then return its current durable status.", JOB_WAIT),
    "job_cancel": tool("Cancel the complete process group for a queued or running job. Mutating.", JOB_ID),
    "jobs_cleanup": tool("Clean up abandoned jobs and identity-verified leftover workers across workspaces. Keeps live jobs and all saved files. Mutating.", EMPTY),
    "job_resume": tool("Resume a failed or cancelled job using its original immutable plan and durable outputs. Mutating.", JOB_ID),
    "engine_install_plan": tool("Freeze an explicit managed-engine installation plan. Does not download or install until job_start.", ENGINE_INSTALL),
    "engine_repair_plan": tool("Freeze a managed virtual-environment repair plan.", EMPTY),
    "storage_minimise_plan": tool("Freeze the existing checksum-constrained storage minimization operation.", EMPTY),
}

def object_schema(properties, required=()):
    return {"type": "object", "additionalProperties": False, "properties": properties, "required": list(required)}


DIGEST = {"type": "string", "pattern": "[0-9a-f]{64}"}
TOOLS.update({
    "rcsb_status": tool("Inspect the optional official RCSB MCP installation. No network request.", EMPTY),
    "rcsb_tools": tool("Discover exact upstream RCSB search, metadata and sequence-coordinate mapping tool schemas. Requires the optional RCSB installation.", EMPTY),
    "rcsb_query": tool("Call a discovered official RCSB read tool with its exact arguments. Sends the supplied query to public RCSB services; returns source and retrieval metadata.", object_schema({"tool_name": {"type": "string", "maxLength": 100}, "arguments": {"type": "object"}}, ["tool_name", "arguments"])),
    "rcsb_import_structure": tool("Download an explicitly selected PDB biological assembly into content-addressed input storage, with source/checksum receipt. Then use target_inspect and sequence-coordinate mapping before defining hotspots.", object_schema({"pdb_id": {"type": "string", "pattern": "[A-Za-z0-9]{4}"}, "assembly_id": {"type": "string", "pattern": "[1-9][0-9]{0,3}"}}, ["pdb_id", "assembly_id"])),
    "candidates_list": tool("After results_overview, page exact candidate identities and artifact-specific scores. A changed result snapshot invalidates the cursor.", object_schema({"run_id": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 100}, "cursor": {"type": "string", "maxLength": 4096}}, ["run_id"])),
    "candidate_export": tool("Create a portable ZIP of explicitly selected candidate IDs from a current snapshot: available sequences, structures, confidence files, scores, lineage and checksums. Does not mark designs as experimental hits.", object_schema({"run_id": {"type": "string"}, "candidate_ids": {"type": "array", "minItems": 1, "maxItems": 100, "uniqueItems": True, "items": DIGEST}, "snapshot_sha256": DIGEST}, ["run_id", "candidate_ids", "snapshot_sha256"])),
    "export_read": tool("Retrieve a saved export in bounded base64 chunks; verify the chunk and complete archive checksums.", object_schema({"export_sha256": DIGEST, "offset": {"type": "integer", "minimum": 0}, "length": {"type": "integer", "minimum": 1, "maximum": 196608}}, ["export_sha256"])),
    "candidates_compare": tool("Descriptive metric threshold counts separated by predictor, artifact role and context; explicitly counts missing/ambiguous scores. Does not establish matched experimental comparisons.", object_schema({"run_ids": {"type": "array", "minItems": 1, "maxItems": 20, "uniqueItems": True, "items": {"type": "string"}}, "metric": {"type": "string", "minLength": 1}, "threshold": {"type": "number"}}, ["run_ids", "metric", "threshold"])),
    "pipeline_catalog": tool("Discover executable v2 workflow recipes and their complete parameter schemas. Supported native routes only; v1 workshop recipes remain non-executing prototypes.", EMPTY),
    "pipeline_recipe_plan": tool("Compile a typed v2 recipe through the existing scientific planner and bind its recipe digest into an immutable plan. Call workflow_guide first. Does not start compute; use job_start after reviewing the plan.", object_schema({"recipe": composition.PIPELINE_SCHEMA}, ["recipe"])),
    "iterative_batch_plan": tool("Freeze a ProteinHunter engine/scaffold batch with equal total trajectory budgets per engine and explicit scaffold allocations. Same-family independent checks are excluded; an empty checker set fails preflight. Uses the shared execution lock and resumable child receipts.", schema("iterative-batch-v1.json")),
})
REVIEW_SCHEMA = schema("results-review-v1.json")
PAGE_REVIEW_SCHEMA = copy.deepcopy(REVIEW_SCHEMA)
PAGE_REVIEW_SCHEMA["properties"].update(limit={"type": "integer", "minimum": 1, "maximum": 100}, offset={"type": "integer", "minimum": 0})
TOOLS.update({
    "results_review": tool("Retrospective saved/custom metric filters, ranking, per-family caps and cycle medians. Original verdicts stay unchanged; metric sources and missing values are explicit. Page against snapshot_sha256.", PAGE_REVIEW_SCHEMA),
    "results_review_export": tool("Export every matching retrospective result as a sequence/score CSV plus source-aware review JSON in a portable ZIP. Retrieve with export_read.", REVIEW_SCHEMA),
    "viewer_script_export": tool("Export an exact coordinate artifact plus hash-bound manuscript-style ChimeraX script. Extract together, then open manuscript_style.py in installed ChimeraX. Does not launch an app or upload structures.", object_schema({"run_id": {"type": "string"}, "candidate_id": DIGEST, "snapshot_sha256": DIGEST, "artifact_index": {"type": "integer", "minimum": 0}, "emphasized_chains": {"type": "string"}}, ["run_id", "candidate_id", "snapshot_sha256"])),
    "results_spatial_plan": tool("Preflight explicit CPU review of1–100 exact saved complex poses: target-residue or ligand-atom proximity, whole-ligand SASA burial and verified original geometry receipts. No prediction; uses immutable plan, pinned analysis environment, shared queue, keep-awake and resumable units. Inspect artifact chain numbering first. Start with job_start, then pass completed spatial_job_id into results_review.", schema("results-spatial-v1.json")),
    "memory_estimate": tool("Report fitted memory estimates, profile assumptions and unknowns for an immutable plan. Does not bypass admission or start compute.", object_schema({"plan_id": {"type": "string"}, "plan_sha256": DIGEST}, ["plan_id", "plan_sha256"])),
})
ARTIFACT_REFERENCE = object_schema({"candidate_id": DIGEST, "artifact_index": {"type": "integer", "minimum": 0}},
                                   ["candidate_id", "artifact_index"])
ALIGNMENT_CHAINS = {"type": "array", "minItems": 1, "maxItems": 12, "uniqueItems": True,
                    "items": {"type": "string", "minLength": 1, "maxLength": 32}}
TOOLS.update({
    "results_structure_compare": tool("Compare 2–24 exact structures, optionally including the sealed RFD4 start for a family, using explicit author Cα fit and measurement chains. Returns paired RMSD, sequence changes, coverage, failures and optional cutoff groups. Uses the local Boltz analysis environment; no predictor.", object_schema({
        "run_id": {"type": "string"}, "snapshot_sha256": DIGEST,
        "artifacts": {"type": "array", "minItems": 1, "maxItems": 24, "items": ARTIFACT_REFERENCE},
        "starting_group_id": {"type": "string", "minLength": 1},
        "fit_chains": ALIGNMENT_CHAINS, "measure_chains": ALIGNMENT_CHAINS,
        "cutoff_angstrom": {"type": "number", "exclusiveMinimum": 0, "maximum": 1000}},
        ["run_id", "snapshot_sha256", "artifacts", "fit_chains", "measure_chains"])),
    "results_backbone_progression": tool("Read one saved result group's cycle means and individual scores with recorded pass and RFD4 retention cohorts. Keeps predictor and assessment roles separate; missing decisions stay null.", object_schema({
        "run_id": {"type": "string"}, "snapshot_sha256": DIGEST, "group_id": {"type": "string", "minLength": 1},
        "metric": {"type": "string", "minLength": 1}, "predictor": {"type": "string"}, "role": {"type": "string"}},
        ["run_id", "snapshot_sha256", "group_id", "metric"])),
    "workflow_recipe_inspect": tool("Inspect a shared settings-only Studio recipe. Checks the version and portable fields. Attach project inputs and use the appropriate workflow planner to run.", object_schema({
        "recipe": {"type": "object"}
    }, ["recipe"])),
    "results_run_record_export": tool("Bundle explicitly selected records and content. The ZIP may contain private sequences, structures, inputs or saved settings if selected. Uses the active candidate snapshot.", object_schema({
        "run_id": {"type": "string"}, "snapshot_sha256": DIGEST,
        "candidate_ids": {"type": "array", "minItems": 1, "maxItems": 100, "uniqueItems": True, "items": DIGEST},
        "include_inputs": {"type": "boolean"}, "include_structures": {"type": "boolean"},
        "include_sequences": {"type": "boolean"}, "include_settings": {"type": "boolean"},
        "include_review": {"type": "boolean"},
    }, ["run_id", "snapshot_sha256", "candidate_ids", "include_inputs", "include_structures", "include_sequences", "include_settings", "include_review"])),
})
NEW_READ_TOOLS = ["results_review", "results_structure_compare", "results_backbone_progression", "workflow_recipe_inspect", "memory_estimate", "motif_beta_catalog", "rcsb_status", "rcsb_tools", "rcsb_query", "candidates_list", "export_read", "candidates_compare", "pipeline_catalog"]
NEW_RUN_TOOLS = ["results_review_export", "viewer_script_export", "results_spatial_plan", "rcsb_import_structure", "candidate_export", "results_run_record_export", "pipeline_recipe_plan", "iterative_batch_plan"]


# Versioned structured contracts for the new result-facing tools. Scientific
# plan records retain their existing shared immutable-plan shape.
OUTPUTS = {
    "candidates_list": {"schema_version": {"const": 1}, "run_id": {"type": "string"}, "snapshot_sha256": DIGEST, "total_count": {"type": "integer"}, "offset": {"type": "integer"}, "candidates": {"type": "array", "items": {"type": "object"}}, "next_cursor": {"type": ["string", "null"]}},
    "candidate_export": {"schema_version": {"const": 1}, "export_sha256": DIGEST, "bytes": {"type": "integer"}, "candidate_count": {"type": "integer"}, "uri": {"type": "string"}, "format": {"const": "zip"}, "local_path": {"type": "string"}, "retrieval": {"type": "string"}},
    "export_read": {"schema_version": {"const": 1}, "export_sha256": DIGEST, "offset": {"type": "integer"}, "total_bytes": {"type": "integer"}, "chunk_sha256": DIGEST, "data_base64": {"type": "string"}, "next_offset": {"type": ["integer", "null"]}},
    "candidates_compare": {"schema_version": {"const": 1}, "metric": {"type": "string"}, "summaries": {"type": "array", "items": {"type": "object"}}, "interpretation": {"type": "string"}},
}
for name in ("results_review_export", "viewer_script_export", "results_run_record_export"):
    OUTPUTS[name] = OUTPUTS["candidate_export"]
for name, properties in OUTPUTS.items():
    TOOLS[name]["outputSchema"] = object_schema(properties, properties)
for name in ("pipeline_recipe_plan", "iterative_batch_plan", "results_spatial_plan"):
    TOOLS[name]["outputSchema"] = {"type": "object", "required": ["id", "sha256", "kind", "normalized_request"], "properties": {"id": {"type": "string"}, "sha256": DIGEST, "kind": {"type": "string"}, "normalized_request": {"type": "object"}}}

# Explicit user choice is bound into each immutable scientific plan.
for name in ('prediction_plan', 'target_prepare_plan', 'iterative_design_plan',
             'rfd3_denovo_plan', 'rfd3_partial_diffusion_plan', 'rfd3_motif_scaffolding_plan',
             'nise_plan', 'pipeline_recipe_plan', 'iterative_batch_plan'):
    TOOLS[name]['inputSchema']['properties']['memory_policy'] = {
        'type': 'string', 'enum': ['enforce', 'override'], 'default': 'enforce',
        'description': 'Override only memory admission; preserve estimates/refusal reasons and record usage. Other checks remain active.'}

for name, definition in TOOLS.items():
    read_only = name in NEW_READ_TOOLS or name in {"motif_beta_catalog", "recipe_catalog", "recipe_check", "recipe_compare", "system_detect", "workflow_guide", "projects_list", "runs_list", "run_status", "results_overview", "results_query", "jobs_list", "job_status", "job_wait"}
    definition["annotations"] = {
        "readOnlyHint": read_only,
        "destructiveHint": name in {"job_start", "job_cancel", "jobs_cleanup", "storage_minimise_plan"},
        "idempotentHint": read_only or name in {"job_start", "job_cancel"},
        "openWorldHint": name in {"rcsb_tools", "rcsb_query", "rcsb_import_structure", "pipeline_recipe_plan", "iterative_batch_plan","target_prepare_plan", "prediction_plan", "nise_plan", "iterative_design_plan", "rfd3_denovo_plan", "rfd3_partial_diffusion_plan", "rfd3_motif_scaffolding_plan", "rfd4_plan", "motif_beta_plan", "job_start", "job_resume", "engine_install_plan", "engine_repair_plan"},
    }

READ_TOOLS = ["motif_beta_catalog", "recipe_catalog", "recipe_check", "recipe_compare", "system_detect", "workflow_guide", "projects_list", "runs_list", "run_status", "results_overview", "results_query"]
READ_TOOLS += NEW_READ_TOOLS
RUN_TOOLS = READ_TOOLS + NEW_RUN_TOOLS + ["artifact_import", "target_inspect", "target_prepare_plan", "prediction_plan", "nise_plan", "iterative_design_plan", "rfd3_denovo_plan", "rfd3_partial_diffusion_plan", "rfd3_motif_scaffolding_plan", "rfd4_plan", "motif_beta_plan", "job_start", "jobs_list", "job_status", "job_wait", "job_cancel", "job_resume", "jobs_cleanup"]
ADMIN_TOOLS = ["system_detect", "engine_install_plan", "engine_repair_plan", "storage_minimise_plan", "job_start", "jobs_list", "job_status", "job_wait", "job_cancel", "job_resume", "jobs_cleanup"]
ADMIN_KINDS = {"engine_install", "engine_repair", "storage_minimise"}


class MCPServer:
    def __init__(self, profile: str):
        self.profile = profile
        self.allowed = READ_TOOLS if profile == "read" else RUN_TOOLS if profile == "run" else ADMIN_TOOLS
        self.protocol_version = "2025-06-18"

    def tool_call(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name not in self.allowed:
            raise StudioError(f"Tool '{name}' is not available in the {self.profile} profile.")
        if not isinstance(arguments, dict):
            raise StudioError("Tool arguments must be a JSON object.")
        validate_schema(arguments, TOOLS[name]["inputSchema"])
        if name == "results_review": result = review.results_review(**arguments)
        elif name == "results_review_export": result = review.results_review_export(**arguments)
        elif name == "viewer_script_export": result = review.viewer_script_export(**arguments)
        elif name == "results_structure_compare": result = review.results_structure_compare(**arguments)
        elif name == "results_backbone_progression": result = review.results_backbone_progression(**arguments)
        elif name == "workflow_recipe_inspect": result = portable_recipe.inspect(**arguments)
        elif name == "results_spatial_plan": result = review.results_spatial_plan(**arguments)
        elif name == "memory_estimate": result = review.memory_estimate(**arguments)
        elif name == "rcsb_status": result = research.status()
        elif name == "rcsb_tools": result = research.tools_list()
        elif name == "rcsb_query": result = research.query(**arguments)
        elif name == "rcsb_import_structure": result = research.import_structure(**arguments)
        elif name == "candidates_list": result = exports.candidates_list(**arguments)
        elif name == "candidate_export": result = exports.candidate_export(**arguments)
        elif name == "results_run_record_export": result = exports.candidate_export(**arguments, include_content_manifest=True)
        elif name == "export_read": result = exports.export_read(**arguments)
        elif name == "candidates_compare": result = exports.candidates_compare(**arguments)
        elif name == "pipeline_catalog": result = composition.pipeline_catalog()
        elif name == "pipeline_recipe_plan":
            recipe = dict(arguments["recipe"])
            if "memory_policy" in arguments:
                recipe["memory_policy"] = arguments["memory_policy"]
            result = composition.recipe_plan(recipe)
        elif name == "iterative_batch_plan": result = composition.iterative_batch_plan(arguments)
        elif name == "recipe_catalog": result = recipe_catalog()
        elif name == "recipe_check": result = recipe_check(arguments["recipe"])
        elif name == "recipe_compare": result = recipe_compare(arguments["baseline"], arguments["variant"], arguments.get("purpose", "design_strategy"))
        elif name == "system_detect": result = detect_engines()
        elif name == "workflow_guide": result = workflow_guide(arguments["workflow"])
        elif name == "projects_list": result = {"projects": list_projects()}
        elif name == "runs_list": result = {"runs": list_runs(arguments.get("project"), arguments.get("limit", 100))}
        elif name == "run_status": result = run_status(arguments["run_id"])
        elif name == "results_overview": result = results_overview(arguments["run_id"], bool(arguments.get("hit_only", False)), int(arguments.get("limit", 100)), arguments.get("framework_id"), arguments.get("design_engine"))
        elif name == "results_query": result = query_results(arguments["run_id"], arguments.get("dataset"), arguments.get("metric"), bool(arguments.get("hit_only", False)), int(arguments.get("limit", 100)))
        elif name == "artifact_import": result = import_artifact(arguments["path"])
        elif name == "target_inspect": result = inspect_target(arguments)
        elif name == "target_prepare_plan": result = target_prepare_plan(arguments)
        elif name == "nise_plan": result = nise_plan(arguments)
        elif name == "prediction_plan": result = prediction_plan(arguments)
        elif name == "iterative_design_plan": result = iterative_plan(arguments)
        elif name == "motif_beta_catalog": result = motif_beta_catalog()
        elif name == "motif_beta_plan": result = motif_beta_plan(arguments)
        elif name == "rfd4_plan": result = rfd4_plan(arguments)
        elif name == "rfd3_denovo_plan": result = rfd3_plan(arguments, "deNovo")
        elif name == "rfd3_partial_diffusion_plan": result = rfd3_plan(arguments, "partialDiffusion")
        elif name == "rfd3_motif_scaffolding_plan": result = rfd3_plan(arguments, "motifScaffolding")
        elif name == "engine_install_plan": result = admin_plan(arguments, "engine_install")
        elif name == "engine_repair_plan": result = admin_plan(arguments, "engine_repair")
        elif name == "storage_minimise_plan": result = admin_plan(arguments, "storage_minimise")
        elif name == "jobs_list": result = {"jobs": list_jobs(int(arguments.get("limit", 100)))}
        elif name == "job_status": result = load_state(arguments["job_id"])
        elif name == "job_wait": result = wait_job(arguments["job_id"], int(arguments.get("timeout_seconds", 30)))
        elif name == "job_cancel":
            self.ensure_job_scope(arguments["job_id"])
            result = cancel_job(arguments["job_id"])
        elif name == "jobs_cleanup":
            from iprotein_mcp.recovery import cleanup_all_jobs
            result = cleanup_all_jobs(check_scope=self.ensure_job_scope)
        elif name == "job_resume":
            self.ensure_job_scope(arguments["job_id"])
            result = resume_job(arguments["job_id"])
        elif name == "job_start":
            plan = load_plan(arguments["plan_id"], arguments["plan_sha256"])
            if self.profile == "admin" and plan["kind"] not in ADMIN_KINDS:
                raise StudioError("The admin profile may start only administration plans.")
            if self.profile == "run" and plan["kind"] in ADMIN_KINDS:
                raise StudioError("The scientific run profile cannot start administration plans.")
            result = start_job(arguments["plan_id"], arguments["plan_sha256"])
        else:
            raise StudioError(f"Unimplemented tool: {name}")
        if "outputSchema" in TOOLS[name]: validate_schema(result, TOOLS[name]["outputSchema"], "result")
        append_audit(name, arguments, {"ok": True, "id": result.get("id") if isinstance(result, dict) else None})
        return result

    def ensure_job_scope(self, job_id: str) -> None:
        state = load_state(job_id)
        is_admin = state.get("kind") in ADMIN_KINDS
        if self.profile == "admin" and not is_admin:
            raise StudioError("The admin profile cannot mutate a scientific job.")
        if self.profile == "run" and is_admin:
            raise StudioError("The scientific run profile cannot mutate an administration job.")

    def dispatch(self, request: Dict[str, Any]) -> Dict[str, Any]:
        method = request.get("method")
        params = request.get("params") or {}
        if method == "initialize":
            requested = params.get("protocolVersion")
            if isinstance(requested, str) and requested:
                self.protocol_version = requested
            return {"protocolVersion": self.protocol_version, "capabilities": {"tools": {"listChanged": False}, "resources": {"subscribe": False, "listChanged": False}, "prompts": {"listChanged": False}}, "serverInfo": {"name": f"iproteinstudio-{self.profile}", "version": __version__}, "instructions": SERVER_INSTRUCTIONS}
        if method == "ping": return {}
        if method == "tools/list": return {"tools": [{"name": name, **TOOLS[name]} for name in self.allowed]}
        if method == "tools/call":
            name = params.get("name", "")
            arguments = params.get("arguments") or {}
            try:
                value = self.tool_call(name, arguments)
                text = json.dumps(value, indent=2, sort_keys=True)
                if len(text.encode("utf-8")) > 2_000_000:
                    raise StudioError("Tool result exceeds the 2 MB context safety limit; request fewer rows or use an artifact resource.")
                return {"content": [{"type": "text", "text": text}], "structuredContent": value, "isError": False}
            except (StudioError, KeyError, TypeError, ValueError) as exc:
                append_audit(name, arguments if isinstance(arguments, dict) else {}, {"ok": False, "error": str(exc)})
                return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        if method == "resources/list":
            return {"resources": [{"uri": "iprotein://skills/studio/results", "name": "Retrospective result and viewer review", "mimeType": "text/markdown"}, {"uri": "iprotein://skills/studio/evidence", "name": "Workflow evidence and qualification", "mimeType": "text/markdown"}, {"uri": "iprotein://skills/studio/workflows", "name": "Workflow routing", "mimeType": "text/markdown"}, {"uri": "iprotein://skills/studio/integrations", "name": "Discovery, composition and export", "mimeType": "text/markdown"}, {"uri": "iprotein://skills/studio", "name": "Studio assistant skill", "mimeType": "text/markdown"}, {"uri": "iprotein://capabilities", "name": "Capabilities", "mimeType": "application/json"}, {"uri": "iprotein://engines", "name": "Installed engines", "mimeType": "application/json"}, {"uri": "iprotein://projects", "name": "Projects", "mimeType": "application/json"}]}
        if method == "resources/templates/list":
            return {"resourceTemplates": [{"uriTemplate": "iprotein://exports/{export_sha256}", "name": "Export first chunk (continue with export_read)", "mimeType": "application/json"}, {"uriTemplate": "iprotein://runs/{run_id}/status", "name": "Run status", "mimeType": "application/json"}, {"uriTemplate": "iprotein://runs/{run_id}/manifest", "name": "Run manifest", "mimeType": "application/json"}, {"uriTemplate": "iprotein://runs/{run_id}/overview", "name": "Grouped run results", "mimeType": "application/json"}, {"uriTemplate": "iprotein://runs/{run_id}/metrics", "name": "Run metrics", "mimeType": "application/json"}, {"uriTemplate": "iprotein://runs/{run_id}/artifacts", "name": "Run artifacts", "mimeType": "application/json"}]}
        if method == "resources/read":
            uri = params.get("uri", "")
            skill_resources = {"iprotein://skills/studio/results": "references/results-review.md", "iprotein://skills/studio/evidence": "references/evidence.md", "iprotein://skills/studio": "SKILL.md", "iprotein://skills/studio/workflows": "references/workflows.md", "iprotein://skills/studio/integrations": "references/integrations.md"}
            if uri in skill_resources:
                return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": (SCHEMAS.parent / "skills/iprotein-studio" / skill_resources[uri]).read_text()}]}
            value = exports.export_read(uri.removeprefix("iprotein://exports/")) if uri.startswith("iprotein://exports/") else read_resource(uri)
            return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(value, indent=2, sort_keys=True)}]}
        if method == "prompts/list":
            return {"prompts": [{"name": "studio-workflow", "description": "Plan, run and review a reproducible Studio workflow", "arguments": [{"name": "objective", "description": "The scientific objective", "required": True}]}]}
        if method == "prompts/get":
            if params.get("name") != "studio-workflow": raise StudioError("Unknown prompt.")
            objective = params.get("arguments", {}).get("objective")
            if not isinstance(objective, str) or not objective.strip() or len(objective) > 4000: raise StudioError("Supply a concise scientific objective.")
            return {"description": "Studio workflow planning", "messages": [{"role": "user", "content": {"type": "text", "text": "Objective: " + objective + "\nRead iprotein://skills/studio, system_detect, and workflow_guide. Use pipeline_catalog to choose a supported route. Resolve target chains and residue mappings before planning. Review the frozen plan and use job_start within the user's authorized scope. Review results_overview, then candidates_list; retain exact candidate identities in exports. Separate computational scores from experimental validation."}}]}
        raise StudioError(f"Unsupported MCP method: {method}")

    def serve(self) -> int:
        for line in sys.stdin:
            try:
                request = json.loads(line)
                if not isinstance(request, dict):
                    raise ValueError("request must be an object")
                if "id" not in request:
                    continue
                try:
                    result = self.dispatch(request)
                    response = {"jsonrpc": "2.0", "id": request["id"], "result": result}
                except StudioError as exc:
                    response = {"jsonrpc": "2.0", "id": request["id"], "error": {"code": -32601, "message": str(exc)}}
            except Exception as exc:
                response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Invalid MCP JSON: {exc}"}}
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="iProteinStudio MCP server")
    parser.add_argument("--profile", choices=["read", "run", "admin"], required=True)
    args = parser.parse_args()
    if args.profile == "admin" and os.environ.get("IPROTEINSTUDIO_ENABLE_ADMIN_MCP") != "1":
        parser.error("the admin profile requires IPROTEINSTUDIO_ENABLE_ADMIN_MCP=1")
    return MCPServer(args.profile).serve()


if __name__ == "__main__":
    raise SystemExit(main())
