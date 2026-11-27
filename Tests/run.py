#!/usr/bin/env python3
"""One explicit test entry point. Each Python file runs as a script, never just an import."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FAST_PYTHON = [
    "test_headless_install.py", "test_cli_requests.py",
    "test_workflow_release.py",
    "test_design_workflows.py", "test_rfd4_multichain.py", "test_rfd4_result_filters.py",
    "test_motif_beta_bridge.py",
    "test_memory_confirmation.py", "test_mcp_composition_exports.py",
    "test_memory_admission.py",
    "test_memory_override.py",
    "test_hunter_msa_auto.py",
    "test_geometry_reporting.py", "test_output_reporting.py", "test_ligand_efficiency.py",
    "test_plan_reuse.py", "test_process_tree.py",
    "test_engine_progress.py", "test_job_recovery.py", "test_mcp_bundle_readonly.py", "test_engine_environment.py",
    "test_gpu_storage.py", "test_code_snapshot.py", "test_runtime_bindings.py",
    "test_runtime_package.py", "test_runtime_recovery.py", "test_runtime_view.py",
    "test_portable_installer.py", "test_engine_adapters.py", "test_control_bootstrap.py",
    "test_psichic_screen.py", "test_documentation_links.py",
    "test_runtime_upgrade_selection.py", "test_intellifold_padding.py",
    "test_nesso_ccd_cache.py", "test_nesso_preprocessing_cache.py",
    "test_apple_build_tools.py", "test_install_download_recovery.py",
    "test_framework_batch_results.py", "test_nise_stage_batches.py",
    "test_iterative_engine_batch.py",
    "test_nanobody_scaffold_catalog.py",
    "test_nise_contract.py", "test_rfd3_batch_resume.py",
    "test_nesso_screen.py",
    "test_initialization_refinement.py",
    "test_secondary_structure_control.py", "test_design_cardinality.py",
    "test_runtime_transaction.py", "test_storage_policy.py", "test_mcp_bridge.py",
    "test_desktop_jobs.py", "test_vendor_pipeline.py", "test_verified_downloader.py",
    "test_prediction_engine_safety.py", "test_prediction_msa_reliability.py",
    "test_installer_lock_contract.py", "test_installer_process_guard.py", "test_managed_storage.py",
    "test_rfd3_predictor_scheduling.py", "test_rfd3_weight_provenance.py",
]
FAST_SHELL = [
    "test_mac_power_mode.sh",
    "test_apple_build_tools_ui.sh",
    "test_iterative_cli_contract.sh", "test_iterative_results_ui_contract.sh",
    "test_rfd3_results_ui_contract.sh", "test_ai_integrations_ui_contract.sh",
    "test_unsigned_beta_release_contract.sh", "test_update_release_contract.sh",
    "test_process_runner_cancellation.sh", "test_workspace_organization.sh", "test_pipeline_snapshot.sh",
]
SCIENCE = [
    "test_results_spatial.py", "test_results_review_bridge.py",
    "test_motif_beta.py", "test_motif_beta_native.py", "test_motif_template_features.py",
    "test_hunter_stages.py", "test_hunter_epitope_guidance.py",
    "test_live_iterative_results.py",
    "test_resident_prediction_resume.py", "test_openfold_resident.py", "test_prediction_profiles.py", "test_esmfold2_adapter.py", "test_esmfold2_cdr.py", "test_rfd4.py", "test_rfd4_design_controls.py",
    "test_rfd3_audit_regressions.py",
    "test_prediction_templates.py", "test_ligand_screening.py",
    "test_nise_cohort_transfer.py", "test_nise_objective.py", "test_nise_pool.py",
    "test_nise_science.py", "test_nise_rfd3.py", "test_nise_search_policy.py", "test_nise_partial_noising.py",
    "test_monomer_initialization_pipeline.py",
    "test_workflow_pipelines.py", "test_rfd3_partial_validation.py", "test_rfd3_motif_scoring.py",
    "test_rfd3_worked_examples.py", "test_rfd3_surface_origins.py", "test_rfd3_target_export.py",
    "test_lysozyme_example_integrity.py", "test_ligand_conditioning.py",
]


# Managed engines intentionally have different dependencies. Tests needing
# Biotite can use the existing Protenix environment without modifying Boltz.
BIOTITE_TESTS = {
    "test_motif_beta.py", "test_motif_template_features.py",
    "test_rfd3_audit_regressions.py", "test_prediction_templates.py",
    "test_monomer_initialization_pipeline.py", "test_rfd3_motif_scoring.py",
    "test_rfd3_worked_examples.py", "test_rfd3_surface_origins.py",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=["fast", "science", "all"], default="fast")
    parser.add_argument("--science-python", type=Path)
    parser.add_argument("--biotite-python", type=Path, help="Optional existing Python for Biotite-dependent CPU tests; installs nothing")
    parser.add_argument("--scratch-path", type=Path, default=ROOT / ".build")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    if args.suite != "fast" and not args.science_python:
        parser.error("science/all requires --science-python pointing to a prepared test environment; no engine is installed automatically")
    commands = []
    if args.suite in {"fast", "all"}:
        commands += [[sys.executable, "Tests/" + name] for name in FAST_PYTHON]
        commands += [["bash", "Tests/" + name] for name in FAST_SHELL]
        commands += [["swift", "test", "--scratch-path", str(args.scratch_path)]]
        commands += [[sys.executable, "Tests/run_swift_contracts.py"]]
    if args.suite in {"science", "all"}:
        commands += [[str(args.biotite_python if args.biotite_python and name in BIOTITE_TESTS else args.science_python), "Tests/" + name] for name in SCIENCE]
    if args.list:
        print(json.dumps(commands, indent=2)); return 0
    environment = dict(os.environ)
    cache = Path(tempfile.gettempdir()) / "iproteinstudio-test-modules"
    cache.mkdir(exist_ok=True)
    environment.setdefault("CLANG_MODULE_CACHE_PATH", str(cache))
    environment.setdefault("SWIFTPM_MODULECACHE_OVERRIDE", str(cache))
    environment.setdefault("SWIFT_MODULECACHE_PATH", str(cache))
    results = []
    for command in commands:
        label = " ".join(command)
        print("RUN " + label, flush=True)
        result = subprocess.run(command, cwd=ROOT, env=environment)
        results.append({"command": command, "passed": result.returncode == 0})
    omitted = ["Live network ligand acceptance", "Real-model inference campaigns", "Interactive VoiceOver/GUI acceptance", "Packaged app/Gatekeeper/Sparkle acceptance"]
    if args.suite == "fast": omitted.append("Science fixture suite (use --suite all --science-python PATH)")
    print(json.dumps({"passed": sum(r["passed"] for r in results), "total": len(results),
                      "failed": [r["command"] for r in results if not r["passed"]],
                      "not_run": omitted}, indent=2))
    return int(any(not result["passed"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
