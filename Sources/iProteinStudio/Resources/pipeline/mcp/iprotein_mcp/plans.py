from __future__ import annotations

import copy
import fcntl
import json
import math
import re
import secrets
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .common import (
    StudioError,
    agent_root,
    atomic_json,
    canonical_digest,
    file_digest,
    import_artifact,
    project_root,
    runtime_root,
    utc_now,
    validate_slug,
)


PREDICTORS = {"boltz", "intellifold", "protenix-v2", "protenix-mini", "openfold-3-mlx", "esmfold2-full-mlx", "esmfold2-fast-mlx", "esmfold2-600-mlx"}
SEQUENCE_MODELS = {"lasermpnn", "ligandmpnn", "solublempnn", "proteinmpnn"}
RFD3_MODES = {"deNovo", "partialDiffusion", "motifScaffolding"}
BOOLEAN_ITERATIVE_FLAGS = {
    "--motif-scaffolding", "--partial-redesign",
    "--skip-predictor-calibration",
    "--boltz-use-potentials", "--boltz-no-potentials", "--post-binder-alone",
    "--post-no-binder-alone", "--require-target-msa", "--random-binder",
    "--helix-kill",
}
VALUE_ITERATIVE_FLAGS = {
    "--refinement-epitope-guidance",
    "--motif-positions", "--motif-source-seq", "--motif-fixed-positions", "--gap-between-motifs", "--partial-redesign-ranges",
    "--initialization-method", "--initialization-predictor", "--initialization-model", "--initialization-target",
    "--ligand-geometry-json", "--prediction-settings-json", "--workflow", "--predictor", "--sequence-designer", "--num-runs",
    "--num-opt-cycles", "--iptm-threshold", "--predictor-seed", "--predictor-samples",
    "--model", "--post-predictor",
    "--post-mode", "--post-iptm-threshold", "--filter-min-iptm",
    "--filter-min-ipsae", "--filter-max-complex-rmsd",
    "--filter-min-binder-plddt", "--filter-max-binder-rmsd", "--mpnn-seed",
    "--antifold-seed", "--lasermpnn-seed", "--ligand-temp-cycle1",
    "--ligand-temp-other", "--target-msa-mode", "--target-msa-generator",
    "--nanobody-cdrs", "--nanobody-cdr-ranges", "--binder-min-len",
    "--binder-max-len", "--binder-random-seed", "--negative-helix-constant",




    "--binder-percent-x",
}
RESERVED_ITERATIVE_FLAGS = {
    "--template-yaml", "--run-name", "--out-root", "--max-parallel",
    "--design-scheduler", "--wave-batch-size", "--throughput-profile",
    "--mps-memory-reserve-gb", "--mps-mem-fraction", "--resume",
    "--target-template", "--target-template-mode", "--target-template-threshold",
}
INSTALL_COMPONENTS = {
    "esmfold2-full": "--with-esmfold2-full",
    "esmfold2-fast": "--with-esmfold2-fast",
    "esmfold2-600": "--with-esmfold2-600",
    "nesso": "--with-nesso",
    "psichic": "--with-psichic",
    "boltz": "--with-boltz",
    "boltz-affinity": "--with-boltz-affinity",
    "intellifold": "--with-intellifold",
    "intellifold-full": "--with-intellifold-full",
    "protenix-v2": "--with-protenix-v2",
    "protenix-mini": "--with-protenix-mini",
    "protenix-constraint": "--with-protenix-constraint",
    "openfold-3": "--with-openfold3",
    "antifold": "--with-antifold",
    "lasermpnn": "--with-lasermpnn",
    "rfd3": "--with-rfd3",
    "rfd4": "--with-rfd4",
}


from .memory import memory_request, requested_policy

def _bounded_int(value: Any, label: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool):
        raise StudioError(f"{label} must be an integer.")
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise StudioError(f"{label} must be an integer.") from exc
    if number < minimum or number > maximum:
        raise StudioError(f"{label} must be between {minimum} and {maximum}.")
    return number


def _bounded_float(value: Any, label: str, minimum: float, maximum: float) -> float:
    if isinstance(value, bool):
        raise StudioError(f"{label} must be a number.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise StudioError(f"{label} must be a number.") from exc
    if number < minimum or number > maximum:
        raise StudioError(f"{label} must be between {minimum} and {maximum}.")
    return number


def _reject_protein_denovo_contig(value: Any) -> None:
    """Keep adapter grammar out of agent-authored scientific requests."""
    if value is None or not str(value).strip():
        return
    raise StudioError(
        "Omit `contig` for protein de-novo design. Studio derives the pinned MLX adapter's "
        "canonical binder-first form from `lengths` and the inspected target chains. "
        "RFdiffusion1-style `A1-236/0 45-75` is incompatible, and even an apparently valid "
        "manual contig is rejected so it cannot silently disagree with the normalized target. "
        "Do not change unrelated potentials, calibration, or length settings to work around "
        "this error."
    )


def _script_provenance(paths: List[Path]) -> List[Dict[str, Any]]:
    result = []
    for path in paths:
        if not path.is_file():
            raise StudioError(f"Required installed script is missing: {path}")
        result.append({"path": str(path.resolve()), "sha256": file_digest(path)})
    return result


def rfd3_runtime_scripts(root: Path) -> List[Path]:
    """Freeze helper and sampler code, not just the two top-level launchers."""
    scripts = []
    for directory in (root / "rfd3_scripts", root / "rfd3/scripts",
                      root / "rfd3/mlx_port", root / "scripts", root / "rfd3_overlay/scripts"):
        scripts.extend(sorted(directory.rglob("*.py")))
    scripts.extend(sorted((root / "rfd3").glob("*.py")))
    return list(dict.fromkeys(scripts))


class MemoryAdmissionError(StudioError):
    """A refusal from memory admission, distinct from input or runtime errors."""


def _persist(kind: str, project: str, normalized: Dict[str, Any], preview: List[str], resource_class: str, provenance: List[Dict[str, Any]]) -> Dict[str, Any]:
    from .memory import check_plan, configs_for_plan
    normalized = {**normalized, 'memory_policy': requested_policy(normalized)}
    try:
        workloads = configs_for_plan(kind, normalized)
    except StudioError as exc:
        if normalized['memory_policy'] != 'override':
            raise MemoryAdmissionError(str(exc)) from exc
        workloads = []
    if workloads:
        normalized = {**normalized, 'memory_workloads': workloads}
    try:
        memory = check_plan(kind, normalized)
    except StudioError as exc:
        raise MemoryAdmissionError(str(exc)) from exc
    if memory is not None:
        normalized = {**normalized, 'memory_admission': memory}
    from .composition import PLAN_CONTEXT
    if PLAN_CONTEXT.get() is not None:
        normalized = {**normalized, "pipeline_recipe": PLAN_CONTEXT.get()}
    from .submission import progress
    progress('runtime', 'Checking engine versions and preserving the execution code…')
    body = {
        "schema_version": 1,
        "kind": kind,
        "project": project,
        "normalized_request": normalized,
        "command_preview": preview,
        "resource_class": resource_class,
        "provenance": provenance,
    }
    if resource_class != "environment_install":
        from .runtime_bindings import capture
        bindings = capture(provenance=provenance, normalized=normalized)
        if bindings: body["runtime_bindings"] = bindings
        from .code_snapshot import capture as capture_code, provenance as code_provenance
        code_root = Path(normalized["pipeline_snapshot"]) if kind in {"desktop_rfd4", "results_spatial"} else runtime_root()
        snapshot = (capture_code(runtime_root(), agent_root() / "code", pipeline=code_root)
                    if kind in {"desktop_rfd4", "results_spatial"} else capture_code(runtime_root(), agent_root() / "code"))
        body["code_snapshot"] = snapshot
        body["provenance"] = code_provenance(code_root, snapshot, provenance)
    # Identity is derived before assigning a view path. A random path here made
    # repeated desktop submissions distinct plans and cloned weights each time.
    request_digest = canonical_digest(body)
    requests = agent_root() / "plan_requests"
    requests.mkdir(exist_ok=True)
    reference = requests / (request_digest + ".json")
    # Serialize only identical preparation, never the global job registry.
    with (requests / (request_digest + ".lock")).open("a+") as lock:
        progress('preparing', 'Preparing the saved runtime; an identical request may already be preparing. Large model files can take time to verify.')
        fcntl.flock(lock, fcntl.LOCK_EX)
        if reference.exists():
            progress('verifying', 'Verifying the existing saved plan and runtime…')
            saved = json.loads(reference.read_text())
            existing = load_plan(saved["id"], saved["sha256"])
            identity_body = {k: v for k, v in existing.items()
                             if k not in {"id", "sha256", "created_at", "prepared_runtime_view"}}
            if canonical_digest(identity_body) != request_digest:
                raise StudioError("Saved preparation identity changed; restore the plan registry.")
            return existing
        if body.get("runtime_bindings"):
            progress('runtime', 'Preserving and verifying model files for this job. Prediction has not started yet.')
            # The saved campaign keeps its first accepted model data. A new
            # output/settings/code/runtime identity creates a separate view.
            snapshot = body["code_snapshot"]
            support = Path(snapshot["path"]) / "mcp/runtime_support"
            sys.path.insert(0, str(support))
            try:
                from runtime_view import build
                view = build(runtime_root(), agent_root() / "runtime_views" / request_digest,
                             body["runtime_bindings"], snapshot)
            finally:
                sys.path.remove(str(support))
            body["prepared_runtime_view"] = dict(path=str(view),
                assets_sha256=file_digest(view / "assets.json"), view_sha256=file_digest(view / "view.json"))
        digest = canonical_digest(body)
        plan_id = f"plan-{digest[:16]}"
        plan = {**body, "id": plan_id, "sha256": digest, "created_at": utc_now()}
        path = agent_root() / "plans" / f"{plan_id}.json"
        if path.exists():
            plan = load_plan(plan_id, digest)
        else:
            atomic_json(path, plan)
        from .runtime_bindings import retain
        retain(plan)
        atomic_json(reference, {"id": plan_id, "sha256": digest})
        return plan


def _prediction_plan(arguments: Dict[str, Any], kind: str, output_folder: str, prefix: str) -> Dict[str, Any]:
    root = runtime_root()
    project = validate_slug(arguments.get("project", ""))
    project_root(project)
    request = copy.deepcopy(arguments.get("request"))
    if not isinstance(request, dict):
        raise StudioError("request must be a prediction JSON object.")
    predictors = request.get("predictors")
    if not isinstance(predictors, list) or not predictors:
        raise StudioError("Select at least one prediction engine.")
    if any(value not in PREDICTORS for value in predictors) or len(set(predictors)) != len(predictors):
        raise StudioError("Prediction engines must be distinct supported engine identifiers.")
    if any(p.startswith("esmfold2-") for p in predictors) and request.get("max_parallel", 0) not in {0, 1}:
        raise StudioError("ESMFold2 uses one loaded model; choose Automatic or 1 worker.")
    jobs = request.get("jobs")
    if not isinstance(jobs, list) or not jobs or len(jobs) > 10_000:
        raise StudioError("jobs must contain between 1 and 10,000 folds.")
    normalized_jobs = []
    seen = set()
    for index, job in enumerate(jobs):
        if not isinstance(job, dict) or not isinstance(job.get("chains"), list) or not job["chains"]:
            raise StudioError(f"Prediction job {index + 1} has no chains.")
        name = validate_slug(job.get("name", f"fold-{index + 1}"), "job name")
        if name in seen:
            raise StudioError(f"Duplicate prediction job name: {name}")
        seen.add(name)
        chains = []
        chain_ids = set()
        for chain in job["chains"]:
            if not isinstance(chain, dict):
                raise StudioError(f"Job {name} contains an invalid chain.")
            chain_id = str(chain.get("id", "")).strip().upper()
            if not re.fullmatch(r"[A-Z0-9]{1,4}", chain_id) or chain_id in chain_ids:
                raise StudioError(f"Job {name} has an invalid or duplicate chain ID.")
            chain_ids.add(chain_id)
            chain_kind = chain.get("kind")
            if chain_kind == "protein":
                sequence = re.sub(r"\s+", "", str(chain.get("sequence", ""))).upper()
                if not sequence or not re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWYX]+", sequence):
                    raise StudioError(f"Job {name}, chain {chain_id} has an invalid protein sequence.")
                if any(p.startswith("esmfold2-") for p in predictors) and "X" in sequence:
                    raise StudioError("ESMFold2 requires complete sequences; X-token hallucination is unavailable.")
                msa = chain.get("msa", "auto")
                if set(predictors) <= {"esmfold2-fast-mlx", "esmfold2-600-mlx"} and msa not in {"auto", "empty"}:
                    raise StudioError("ESMFold2 Fast cannot use imported MSAs. Select Full or use single sequence.")
                if msa not in {"auto", "empty"}:
                    artifact = import_artifact(str(msa))
                    msa = artifact["path"]
                chains.append({"id": chain_id, "kind": chain_kind, "sequence": sequence, "msa": msa})
            elif chain_kind == "ligand":
                smiles = str(chain.get("smiles", "")).strip()
                if not smiles or len(smiles) > 10_000:
                    raise StudioError(f"Job {name}, chain {chain_id} has no usable SMILES string.")
                chains.append({"id": chain_id, "kind": chain_kind, "smiles": smiles})
            else:
                raise StudioError(f"Job {name}, chain {chain_id} must be protein or ligand.")
        normalized_jobs.append({"name": name, "chains": chains})
    contains_ligand = any(chain["kind"] == "ligand" for job in normalized_jobs for chain in job["chains"])
    if request.get("affinity", False) and ("boltz" not in predictors or not contains_ligand):
        raise StudioError("The affinity head requires Boltz and at least one ligand chain.")
    intellifold_model = request.get("intellifold_model", "v2-flash")
    if intellifold_model not in {"v2-flash", "v2"}:
        raise StudioError("intellifold_model must be v2-flash or v2.")
    run_suffix = secrets.token_hex(4)
    output = project_root(project) / output_folder / f"{prefix}-{run_suffix}"
    from .prediction_settings import normalize as normalize_prediction_settings
    config = {
        "prediction_settings": normalize_prediction_settings(request.get('prediction_settings')),
        "root": str(root),
        "output": str(output),
        "predictors": predictors,
        "intellifold_model": intellifold_model if "intellifold" in predictors else None,
        "use_potentials": bool(request.get("use_potentials", False) and "boltz" in predictors),
        "affinity": bool(request.get("affinity", False) and "boltz" in predictors and contains_ligand),
        "num_seeds": _bounded_int(request.get("num_seeds", 1), "num_seeds", 1, 20),
        "diffusion_samples": _bounded_int(request.get("diffusion_samples", 0), "diffusion_samples", 0, 20),
        "max_parallel": _bounded_int(request.get("max_parallel", 0), "max_parallel", 0, 128),
        "batch_size": _bounded_int(request.get("batch_size", 0), "batch_size", 0, 1024),
        "msa": {
            "cache_dir": str(root / "msa_cache"),
            "index_roots": [str(root / "msa_cache"), str(root / "objects" / "sha256"), str(root / "scaffold_msa_cache"), str(root / "projects")],
            "allow_server": not bool(request.get("offline_only", False)),
        },
        "jobs": normalized_jobs,
    }
    template_inputs = []
    if request.get("template") is not None:
        import importlib.util
        metadata = copy.deepcopy(request["template"])
        if not isinstance(metadata, dict) or not isinstance(metadata.get("path"), str):
            raise StudioError("Template settings require a structure path and protein chains.")
        artifact = import_artifact(metadata["path"])
        metadata["path"] = artifact["path"]
        config["template"] = metadata
        helper = root / "scripts/prediction_templates.py"
        spec = importlib.util.spec_from_file_location("studio_prediction_templates", helper)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        try:
            module.validate(config)
        except ValueError as exc:
            raise StudioError(str(exc)) from exc
        template_inputs = [Path(metadata["path"])] + sorted((root / "scripts").glob("*.py"))
    script = root / "rfd3_scripts" / "predict_batch.py"
    preview = ["/usr/bin/caffeinate", "-dimsu", sys.executable, str(script), "--config", str(output / "prediction_config.json")]
    return _persist(kind, project, {"config": config, "output": str(output)}, preview, "apple_gpu_exclusive", _script_provenance([script] + template_inputs))


@memory_request
def prediction_plan(arguments: Dict[str, Any]) -> Dict[str, Any]:
    return _prediction_plan(arguments, "prediction", "prediction_runs", "prediction-mcp")


@memory_request
def target_prepare_plan(arguments: Dict[str, Any]) -> Dict[str, Any]:
    sequences = arguments.get("sequences")
    if not isinstance(sequences, list) or not sequences:
        raise StudioError("sequences must contain at least one target protein chain.")
    chains = []
    for index, record in enumerate(sequences):
        if not isinstance(record, dict):
            raise StudioError("Each target sequence must contain an id and sequence.")
        chains.append({"id": record.get("id", chr(ord("A") + index)), "kind": "protein", "sequence": record.get("sequence", ""), "msa": "auto"})
    request = {
        "prediction_settings": arguments.get("prediction_settings", {}),
        "predictors": arguments.get("predictors"),
        "intellifold_model": arguments.get("intellifold_model", "v2-flash"),
        "offline_only": bool(arguments.get("offline_only", False)),
        "num_seeds": arguments.get("num_seeds", 1),
        "diffusion_samples": arguments.get("diffusion_samples", 0),
        "max_parallel": arguments.get("max_parallel", 0),
        "batch_size": arguments.get("batch_size", 0),
        "jobs": [{"name": arguments.get("name", "prepared-target"), "chains": chains}],
    }
    return _prediction_plan({"project": arguments.get("project"), "request": request}, "target_prepare", "target_runs", "target-mcp")


def _normalize_iterative_arguments(values: Any) -> Tuple[List[str], str]:
    if not isinstance(values, list) or not values or not all(isinstance(item, str) for item in values):
        raise StudioError("arguments must be a non-empty array of command argument strings.")
    normalized: List[str] = []
    seen = set()
    option_values: Dict[str, str] = {}
    index = 0
    predictor = None
    while index < len(values):
        flag = values[index]
        if flag in RESERVED_ITERATIVE_FLAGS:
            raise StudioError(f"{flag} is controlled by Studio for reproducibility and scheduling.")
        if flag in BOOLEAN_ITERATIVE_FLAGS:
            if flag in seen:
                raise StudioError(f"Duplicate iterative argument: {flag}")
            normalized.append(flag)
            seen.add(flag)
            index += 1
            continue
        if flag not in VALUE_ITERATIVE_FLAGS or index + 1 >= len(values):
            raise StudioError(f"Unsupported or valueless iterative argument: {flag}")
        if flag in seen:
            raise StudioError(f"Duplicate iterative argument: {flag}")
        value = values[index + 1]
        if value.startswith("--") or "\x00" in value or len(value) > 20_000:
            raise StudioError(f"Invalid value for {flag}.")
        if flag == "--predictor":
            predictor = value
        if flag == "--secondary-bias" and value not in {"none", "antihelix", "beta", "mixed"}:
            raise StudioError("--secondary-bias must be none, antihelix, beta, or mixed.")
        if flag == "--secondary-bias-scope" and value not in {"seed-only", "seed-and-cycles"}:
            raise StudioError("--secondary-bias-scope must be seed-only or seed-and-cycles.")
        if flag == "--seed-sampling-order" and value not in {"mask-first", "sample-then-mask"}:
            raise StudioError("--seed-sampling-order must be mask-first or sample-then-mask.")
        if flag == '--ligand-geometry-json':
            import importlib.util
            helper=Path(__file__).resolve().parents[2]/'scripts/ligand_geometry_policy.py'
            spec=importlib.util.spec_from_file_location('studio_geometry_policy',helper)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            try:value=json.dumps(module.normalize(json.loads(value)),sort_keys=True)
            except (TypeError,ValueError) as exc:raise StudioError('Invalid ligand geometry policy: '+str(exc)) from exc
        if flag == '--prediction-settings-json':
            from .prediction_settings import normalize as normalize_prediction_settings
            try:
                value = json.dumps(normalize_prediction_settings(json.loads(value)), sort_keys=True)
            except (ValueError, TypeError) as exc:
                raise StudioError('Invalid --prediction-settings-json: ' + str(exc)) from exc
        if flag == "--predictor-seed" and (not value.isdigit() or int(value) < 0):
            raise StudioError("--predictor-seed must be a non-negative integer.")
        if flag == "--predictor-samples" and value != "auto" and (not value.isdigit() or int(value) < 1):
            raise StudioError("--predictor-samples must be auto or a positive integer.")
        if flag == "--negative-helix-constant":
            _bounded_float(value, flag, 0.0, 1.0)
            if not math.isfinite(float(value)):
                raise StudioError(f"{flag} must be finite.")
        if flag in {"--binder-percent-x", "--loopkill"}:
            number = _bounded_float(value, flag, 0.0, 100.0 if flag == "--binder-percent-x" else 1.0)
            if not math.isfinite(number):
                raise StudioError(f"{flag} must be finite.")
        if flag in {"--mpnn-bias-aa-cycle1", "--mpnn-bias-aa-other"}:
            seen_amino_acids = set()
            for item in value.split(","):
                try:
                    aa, bias = item.split(":")
                    number = float(bias)
                except ValueError as exc:
                    raise StudioError(f"{flag} requires comma-separated AA:finite-number entries.") from exc
                if aa not in "ACDEFGHIKLMNPQRSTVWY" or len(aa) != 1 or aa in seen_amino_acids or not math.isfinite(number):
                    raise StudioError(f"{flag} requires distinct standard amino acids and finite biases.")
                seen_amino_acids.add(aa)
        if flag == "--refinement-epitope-guidance" and value not in {"auto", "off"}:
            raise StudioError("--refinement-epitope-guidance must be auto or off.")
        normalized.extend([flag, value])
        seen.add(flag)
        option_values[flag] = value
        index += 2
    required = {"--workflow", "--predictor", "--sequence-designer", "--num-runs", "--num-opt-cycles", "--iptm-threshold"}
    missing = sorted(required - seen)
    if missing:
        raise StudioError(f"Missing required iterative arguments: {', '.join(missing)}")
    assert predictor is not None
    native_modes = seen & {"--partial-redesign", "--motif-scaffolding"}
    if native_modes:
        if len(native_modes) > 1 or "--random-binder" in seen:
            raise StudioError("Choose one native binder mode; do not combine it with --random-binder.")
        if option_values.get("--workflow") not in {"minibinder", "peptide"}:
            raise StudioError("Native region design requires the minibinder or peptide workflow.")
        if any(flag.startswith("--initialization-") for flag in seen):
            raise StudioError("Native region design uses the same folding engine for cycle 00 and refinement.")
        if "--motif-scaffolding" in seen:
            if predictor != "boltz" or option_values.get("--sequence-designer") in {"lasermpnn", "antifold"}:
                raise StudioError("Native sequence motif scaffolding requires Boltz and a ProteinMPNN-family designer without side-chain packing.")
            if not {"--motif-source-seq", "--motif-positions"}.issubset(seen):
                raise StudioError("Sequence motif scaffolding requires its source sequence and motif positions.")
        elif "--partial-redesign-ranges" not in seen:
            raise StudioError("Partial sequence redesign requires --partial-redesign-ranges.")
    if any(flag.startswith('--initialization-') and flag != '--initialization-max-attempts' for flag in seen) and '--initialization-max-attempts' not in seen:
        import importlib.util
        helper = runtime_root() / 'scripts/hunter_stages.py'
        spec = importlib.util.spec_from_file_location('studio_hunter_stages', helper)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        try: module.validate(normalized)
        except ValueError as exc: raise StudioError(str(exc)) from exc
    elif predictor.startswith('esmfold2-') and not (predictor == 'esmfold2-full-mlx' and option_values.get('--workflow') == 'nanobody'):
        raise StudioError('ESMFold2 refinement needs --initialization-method hallucination with a starting predictor, or rfd3.')
    return normalized, predictor


@memory_request
def iterative_plan(arguments: Dict[str, Any]) -> Dict[str, Any]:
    root = runtime_root()
    project = validate_slug(arguments.get("project", ""))
    destination = project_root(project)
    template = import_artifact(str(arguments.get("template_path", "")))
    user_args, predictor = _normalize_iterative_arguments(arguments.get("arguments"))
    # Freeze defaults even when an MCP caller omits overrides; a later worker
    # must not inherit unrelated profile settings from the launching process.
    from .prediction_settings import normalize as normalize_prediction_settings
    if '--prediction-settings-json' not in user_args:
        user_args += ['--prediction-settings-json', json.dumps(normalize_prediction_settings(), sort_keys=True)]
    prediction_settings = json.loads(user_args[user_args.index('--prediction-settings-json') + 1])
    run_name = validate_slug(arguments.get("run_name", f"mcp-{secrets.token_hex(4)}"), "run name")
    campaign = destination / run_name
    if campaign.exists():
        raise StudioError(f"Run directory already exists: {campaign}")
    initialization_target = None
    if '--initialization-target' in user_args:
        index = user_args.index('--initialization-target') + 1
        initialization_target = import_artifact(user_args[index])
        if Path(initialization_target['path']).suffix.lower() not in {'.pdb', '.cif', '.mmcif'}:
            raise StudioError('RFdiffusion3 target must be a PDB/CIF structure.')
        user_args[index] = initialization_target['path']
    targeting_predictor = (user_args[user_args.index('--initialization-predictor') + 1]
                          if '--initialization-predictor' in user_args else predictor)
    target_template = None
    target_template_args: List[str] = []
    supplied_template = str(arguments.get("target_template_path", "")).strip()
    if supplied_template:
        target_template = import_artifact(supplied_template)
        extension = Path(target_template["path"]).suffix.lower()
        if extension not in {".pdb", ".cif", ".mmcif"}:
            raise StudioError("target_template_path must be a PDB, CIF, or mmCIF artifact.")
        mode = str(arguments.get("target_template_mode", "guide"))
        if mode == "strong":
            raise StudioError("Strong target-coordinate restraint is disabled because Apple-GPU acceptance tests reproducibly produced broken target geometry; use guide mode.")
        if mode != "guide":
            raise StudioError("target_template_mode must be guide.")
        if targeting_predictor in {"boltz", "protenix-v2", "intellifold"}:
            pass
        else:
            raise StudioError("Target-fold guidance is supported only by Boltz-2, Protenix v2, and IntelliFold v2 Flash/full.")
        staged = campaign / "inputs" / f"target_template{extension}"
        target_template_args = ["--target-template", str(staged),
                                "--target-template-mode", mode]
        if "target_template_threshold" in arguments:
            raise StudioError("target_template_threshold is unavailable because strong target restraint is disabled.")
    elif "target_template_mode" in arguments or "target_template_threshold" in arguments:
        raise StudioError("target_template_mode/threshold require target_template_path.")
    scheduler = ["--max-parallel", "1", "--mps-memory-reserve-gb", "2", "--mps-mem-fraction", "0.8", "--throughput-profile", "auto"]
    refinement = "--initialization-max-attempts" in user_args
    monomer_benchmark = arguments.get("monomer_control_benchmark", False)
    if type(monomer_benchmark) is not bool:
        raise StudioError("monomer_control_benchmark must be boolean.")
    if refinement or monomer_benchmark:
        if supplied_template:
            raise StudioError("Initialization refinement and monomer benchmarks accept unconditioned monomers only.")
        if monomer_benchmark and ("--random-binder" not in user_args or
                                 user_args[user_args.index("--workflow") + 1] != "protein"):
            raise StudioError("A monomer control benchmark requires --workflow protein --random-binder.")
        checker = root / "scripts" / "initialization_refinement.py"
        interpreter = root / "venvs" / "NanoHunter_protenix" / "bin" / "python"
        check = [str(interpreter), str(checker), "check" if refinement else "check-template", "--input-yaml", template["path"]]
        check += ["--minimum-length", user_args[user_args.index("--binder-min-len") + 1]
                  if "--binder-min-len" in user_args else "65"]
        for flag, option in (("--initialization-max-attempts", "--max-attempts"),
                             ("--initialization-min-coil-length", "--min-uncertain-coil-length"),
                             ("--initialization-confidence-threshold", "--confidence-threshold")):
            if refinement:
                check += [option, user_args[user_args.index(flag) + 1]]
        try:
            result = subprocess.run(check, capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise StudioError("Initialization assessment requires the managed Protenix/Biotite environment and refinement helpers.") from exc
        if result.returncode:
            raise StudioError("Monomer initialization preflight failed: " + result.stderr[-3000:])
        scheduler += ["--design-scheduler", "run"]
    elif any(flag in user_args for flag in ("--motif-scaffolding", "--partial-redesign")):
        scheduler += ["--design-scheduler", "run"]
    elif predictor == "protenix-v2":
        scheduler += ["--design-scheduler", "cycle-wave"]
    else:
        scheduler += ["--design-scheduler", "resident", "--wave-batch-size", "all"]
    final_args = user_args + target_template_args + ["--template-yaml", str(campaign / "input_template.yaml"), "--run-name", run_name, "--out-root", str(destination)] + scheduler + ["--resume"]
    overrides = arguments.get("environment_overrides", {})
    if not isinstance(overrides, dict):
        raise StudioError("environment_overrides must be an object.")
    runner = root / "nanohunter_run.sh"
    preview = ["/usr/bin/caffeinate", "-dimsu", str(runner)] + final_args
    normalized = {"arguments": final_args, "environment_overrides": overrides,
                  "template_artifact": template, "target_template_artifact": target_template,
                  "initialization_target_artifact": initialization_target,
                  "supporting_engines": ["boltz"] if ("--initialization-method" in user_args or predictor == "esmfold2-full-mlx") else [],
                  "campaign": str(campaign), "run_name": run_name}
    if monomer_benchmark:
        normalized["monomer_control_benchmark"] = {"scope": "unconditioned-monomer",
            "scheduler": "run", "reason": "hold scheduler constant across monomer controls"}
    if refinement:
        normalized["initialization_refinement"] = {"scope": "unconditioned-monomer",
            "scheduler": "run", "scientific_status": "experimental-unvalidated-criteria",
            "assessment_environment": "managed-protenix", "max_attempts_includes_original": True}
    scripts = [runner, Path(template['path'])]
    if any(flag in user_args for flag in ['--initialization-method', '--initialization-predictor']):
        scripts += [root / 'scripts/hunter_stages.py', root / 'scripts/hunter_initialization_io.py', Path(template['path'])]
        if initialization_target: scripts.append(Path(initialization_target['path']))
    prior_mode = user_args[user_args.index("--secondary-bias") + 1] if "--secondary-bias" in user_args else "none"
    prior_flags = {"--helix-kill", "--anti-helix-strength", "--negative-helix-constant",
                   "--beta-strength", "--beta-pattern-strength", "--turn-strength"}
    if monomer_benchmark or refinement or prior_mode != "none" or prior_flags.intersection(user_args):
        scripts.append(root / "scripts" / "secondary_structure_control.py")
    if refinement or monomer_benchmark:
        scripts += [root / "scripts" / "initialization_refinement.py",
                    root / "scripts" / "initialization_assessment.py"]
    if '--ligand-geometry-json' in user_args:
        normalized.setdefault('supporting_engines',[]).append('boltz')
        scripts += sorted((root/'scripts').rglob('*.py'))
    if arguments.get('ligand_verification'):
        from .ligand_screening import frozen_preparation, template_smiles
        smiles = template_smiles(root, template['path'])
        prepared, assets = frozen_preparation(root, campaign, 'iterative', arguments['ligand_verification'], smiles, prediction_settings=prediction_settings, ligand_geometry=json.loads(user_args[user_args.index('--ligand-geometry-json')+1]) if '--ligand-geometry-json' in user_args else None)
        normalized['ligand_verification'] = prepared
        scripts += assets
    return _persist("iterative_design", project, normalized, preview, "apple_gpu_exclusive", _script_provenance(scripts))


@memory_request
def rfd3_plan(arguments: Dict[str, Any], expected_mode: str) -> Dict[str, Any]:
    if expected_mode not in RFD3_MODES:
        raise StudioError(f"Internal unsupported RFD3 mode: {expected_mode}")
    root = runtime_root()
    input_artifacts = []
    project = validate_slug(arguments.get("project", ""))
    destination = project_root(project)
    request = copy.deepcopy(arguments.get("request"))
    if not isinstance(request, dict):
        raise StudioError("request must be an RFD3 Studio request object.")
    supplied_mode = request.get("design_mode", expected_mode)
    if supplied_mode != expected_mode:
        raise StudioError(f"This tool only accepts design_mode={expected_mode}.")
    target_kind = request.get("target_kind")
    if target_kind not in {"protein", "small_molecule"}:
        raise StudioError("target_kind must be protein or small_molecule.")
    if expected_mode != "deNovo" and target_kind != "protein":
        raise StudioError("Partial diffusion and motif scaffolding require a protein binder-target complex.")
    defaults = {
        "conditions": {}, "is_non_loopy": True, "lengths": [65], "num_backbones": 100,
        "timesteps": 200, "recycles": 2, "batch_size": 4,
        "queues_per_bin": 2, "precision": "bf16", "seed_base": 0,
        "sequences_per_backbone": 4, "sequence_temperature": 0.10,
        "first_shell_temperature": 1.00, "use_potentials": True,
        "run_affinity": target_kind == "small_molecule", "run_apo": True,
        "hit_filters": {}, "extra_predictors": [], "intellifold_model": "v2-flash",
        "conformers": [], "mpnn_max_parallel": 2, "boltz_chunk_size": 50,
        "boltz_calibrate_n": 12, "preserve_partial_sequence": True,
        "source_binder_chain": "A",
    }
    if target_kind == "small_molecule":
        defaults.update({"component_id": "LG1", "ligand_source": "smiles"})
    else:
        # Match the GUI's visible, literature-informed starting filters. They
        # remain editable and are persisted with the plan.
        defaults["hit_filters"] = {
            "minimum_iptm": 0.50,
            "minimum_ipsae_min": 0.50,
            "maximum_complex_rmsd": 2.5,
            "minimum_binder_plddt": 0.80,
            "maximum_binder_rmsd": 2.0,
            **({"maximum_motif_rmsd": 1.0} if expected_mode == "motifScaffolding" else {}),
        }
    for key, value in defaults.items():
        request.setdefault(key, value)
    from .prediction_settings import normalize as normalize_prediction_settings
    request['prediction_settings'] = normalize_prediction_settings(request.get('prediction_settings'))
    request.setdefault("sequence_model", "solublempnn" if target_kind == "protein" else "lasermpnn")
    run_name = validate_slug(arguments.get("run_name", f"rfd3-mcp-{secrets.token_hex(4)}"), "run name")
    campaign = destination / "rfd3_runs" / run_name
    if campaign.exists():
        raise StudioError(f"Run directory already exists: {campaign}")
    if target_kind == "protein":
        artifact = import_artifact(str(request.get("target_structure", "")))
        input_artifacts.append(Path(artifact["path"]))
        request["target_structure"] = artifact["path"]
        chains = request.get("target_chains") or [part.strip() for part in str(request.get("target_chain", "B")).split(",") if part.strip()]
        if not chains or len(chains) > 25 or not all(re.fullmatch(r"[^\d\s]", str(chain)) for chain in chains):
            raise StudioError("target_chains must contain between 1 and 25 single-character structure chain IDs.")
        request["target_chains"] = chains
        sequence_parts = [re.sub(r"\s+", "", part).upper() for part in str(request.get("target_sequence", "")).split(":")]
        if any(not part or not re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWYXBZJUO]+", part) for part in sequence_parts):
            raise StudioError("A valid target_sequence is required for every selected protein chain.")
        if len(sequence_parts) != len(chains):
            raise StudioError("Colon-separated target_sequence parts must match target_chains.")
        request["target_sequence"] = ":".join(sequence_parts)
        if request["sequence_model"] not in {"solublempnn", "proteinmpnn"}:
            raise StudioError(
                "Protein campaigns require SolubleMPNN or ProteinMPNN. Use solublempnn by "
                "default for soluble protein binders; LASErMPNN and LigandMPNN are for "
                "small-molecule interfaces."
            )
        if not request.get("extra_predictors"):
            raise StudioError("Protein campaigns require at least one explicit verification predictor.")
        if expected_mode == "deNovo":
            _reject_protein_denovo_contig(request.get("contig"))
    else:
        source = request.get("ligand_source", "smiles")
        if source == "structure_file":
            artifact = import_artifact(str(request.get("ligand_structure", "")))
            input_artifacts.append(Path(artifact["path"]))
            request["ligand_structure"] = artifact["path"]
        elif source != "smiles" or not str(request.get("smiles", "")).strip():
            raise StudioError("A small-molecule request needs a SMILES string or a ligand structure file.")
        component = str(request.get("component_id", "")).strip().upper()
        if not (1 <= len(component) <= 3 and component.isalnum()) or component == "LIG":
            raise StudioError("Use a 1–3 character ligand component code other than LIG.")
        request["component_id"] = component
        if not str(request.get("smiles", "")).strip():
            raise StudioError("A ligand SMILES is required by sequence design and affinity validation even when a structure supplies the pose.")
        if request["sequence_model"] not in {"lasermpnn", "ligandmpnn"}:
            raise StudioError("Small-molecule campaigns require LASErMPNN or LigandMPNN.")
    lengths = request.get("lengths", [65])
    if not isinstance(lengths, list) or not lengths or len(lengths) > 100:
        raise StudioError("lengths must contain between 1 and 100 binder lengths.")
    request["lengths"] = sorted(set(_bounded_int(value, "binder length", 5, 1000) for value in lengths))
    request["num_backbones"] = _bounded_int(request.get("num_backbones", 100), "num_backbones", 1, 100_000)
    request["timesteps"] = _bounded_int(request.get("timesteps", 200), "timesteps", 2, 1000)
    request["recycles"] = _bounded_int(request.get("recycles", 2), "recycles", 0, 20)
    request["batch_size"] = _bounded_int(request.get("batch_size", 4), "batch_size", 1, 64)
    request["queues_per_bin"] = _bounded_int(request.get("queues_per_bin", 2), "queues_per_bin", 1, 4)
    request["sequences_per_backbone"] = _bounded_int(request.get("sequences_per_backbone", 4), "sequences_per_backbone", 1, 1000)
    if expected_mode == "partialDiffusion" and bool(request.get("preserve_partial_sequence", True)):
        request["sequences_per_backbone"] = 1
    request.setdefault("top_n", min(100, request["num_backbones"] * request["sequences_per_backbone"]))
    request["top_n"] = _bounded_int(request["top_n"], "top_n", 1, 100_000)
    if request["top_n"] > request["num_backbones"] * request["sequences_per_backbone"]:
        raise StudioError("top_n exceeds the number of sequences the campaign will create.")
    if request.get("precision", "bf16") not in {"bf16", "fp32"}:
        raise StudioError("precision must be bf16 or fp32.")
    if request.get("sequence_model", "lasermpnn") not in SEQUENCE_MODELS:
        raise StudioError("Unsupported inverse-folding model.")
    extras = request.get("extra_predictors", [])
    if not isinstance(extras, list) or any(value not in PREDICTORS for value in extras):
        raise StudioError("extra_predictors contains an unsupported engine.")
    request["extra_predictors"] = list(dict.fromkeys(extras))
    if target_kind == "small_molecule":
        # Match the native app: Boltz is already the mandatory primary scorer.
        # It must not be passed to the independent-second-opinion adapter.
        request["extra_predictors"] = [p for p in request["extra_predictors"] if p != "boltz"]
    if sum(value.startswith("protenix-") for value in request["extra_predictors"]) > 1:
        raise StudioError("Choose either Protenix v2 or Mini, not both.")
    allowed_conditions = {"buried", "exposed", "hbondDonor", "hbondAcceptor", "hotspot"}
    conditions = request.get("conditions", {})
    if not isinstance(conditions, dict):
        raise StudioError("conditions must map explicit atom/residue names to condition arrays.")
    for site, values in conditions.items():
        if not isinstance(values, list) or any(value not in allowed_conditions for value in values):
            raise StudioError(f"Condition site {site} contains an unsupported conditioning class.")
        if "buried" in values and "exposed" in values:
            raise StudioError(f"Condition site {site} cannot be both buried and exposed.")
    if target_kind == "protein" and expected_mode == "deNovo":
        hotspots = sorted(site for site, values in conditions.items() if "hotspot" in values)
        mode = request.get("binding_site_mode")
        if mode is None:
            if request.get("ori_token") is not None:
                mode = "manual"
            elif hotspots or request.get("infer_ori_strategy") == "hotspots":
                mode = "targeted_epitope"
            elif request.get("infer_ori_strategy") == "com":
                raise StudioError(
                    "Target-centre ORI is unsafe for a fixed protein. Choose surface_scan, "
                    "surface_patch, targeted_epitope, or manual."
                )
            else:
                mode = "surface_scan"
        if mode not in {"surface_scan", "surface_patch", "targeted_epitope", "manual"}:
            raise StudioError(
                "binding_site_mode must be surface_scan, surface_patch, targeted_epitope, or manual."
            )
        patch = request.get("surface_patch_residues", [])
        if not isinstance(patch, list) or any(not isinstance(value, str) for value in patch):
            raise StudioError("surface_patch_residues must be an array of residues such as B42.")
        if mode == "surface_scan":
            if hotspots or patch or request.get("ori_token") is not None:
                raise StudioError(
                    "surface_scan cannot also include hotspots, broad-region residues, or ori_token."
                )
            request.pop("infer_ori_strategy", None)
            request.pop("ori_token", None)
        elif mode == "surface_patch":
            if hotspots:
                raise StudioError(
                    "surface_patch is positioning only. Remove hotspot conditions or choose targeted_epitope."
                )
            if not patch or any(not re.fullmatch(r"[^\d\s]-?\d+", value.strip()) for value in patch):
                raise StudioError("surface_patch requires target residues such as B42.")
            if any(value.strip()[0] not in request["target_chains"] for value in patch):
                raise StudioError("Every broad-region residue must belong to a selected target chain.")
            request["surface_patch_residues"] = sorted(set(value.strip() for value in patch))
            request.pop("infer_ori_strategy", None)
            request.pop("ori_token", None)
        elif mode == "targeted_epitope":
            if not hotspots:
                raise StudioError("targeted_epitope requires at least one explicit hotspot condition.")
            if patch or request.get("ori_token") is not None:
                raise StudioError("targeted_epitope cannot also use broad-region residues or ori_token.")
            request["infer_ori_strategy"] = "hotspots"
            request.pop("ori_token", None)
        else:
            xyz = request.get("ori_token")
            if (not isinstance(xyz, list) or len(xyz) != 3
                    or any(not isinstance(value, (int, float)) or not math.isfinite(value)
                           for value in xyz)):
                raise StudioError("manual placement requires a finite three-number ori_token.")
            if hotspots or patch:
                raise StudioError("manual placement cannot also include hotspots or broad-region residues.")
            request.pop("infer_ori_strategy", None)
        request["binding_site_mode"] = mode
    filters = request.get("hit_filters", {})
    if not isinstance(filters, dict):
        raise StudioError("hit_filters must be an object.")
    for key in ("minimum_iptm", "minimum_ipsae_min", "minimum_binder_plddt"):
        if filters.get(key) is not None:
            filters[key] = _bounded_float(filters[key], key, 0.0, 1.0)
    for key in ("maximum_complex_rmsd", "maximum_binder_rmsd", "maximum_motif_rmsd"):
        if filters.get(key) is not None:
            filters[key] = _bounded_float(filters[key], key, 0.0, 100.0)
    conformers = request.get("conformers", [])
    if not isinstance(conformers, list):
        raise StudioError("conformers must be an array.")
    staged_conformers = []
    for entry in conformers:
        if not isinstance(entry, dict) or not entry.get("path"):
            raise StudioError("Each conformer needs a path, label and positive weight.")
        artifact = import_artifact(str(entry["path"]))
        input_artifacts.append(Path(artifact["path"]))
        weight = _bounded_float(entry.get("weight", 1.0), "conformer weight", 0.000001, 1_000_000)
        staged_conformers.append({"path": artifact["path"], "label": str(entry.get("label", Path(artifact["name"]).stem)), "weight": weight})
    request["conformers"] = staged_conformers
    if expected_mode == "partialDiffusion":
        request["partial_t"] = _bounded_float(request.get("partial_t", 2.0), "partial_t (Å)", 0.1, 15.0)
        binder = str(request.get("source_binder_chain", "A")).strip().upper()
        if not re.fullmatch(r"[A-Z]", binder) or binder in request["target_chains"]:
            raise StudioError("Choose one source binder chain that is not a target chain.")
        request["source_binder_chain"] = binder
        request["motif_sites"] = {}
        request.pop("infer_ori_strategy", None)
        request.pop("ori_token", None)
        request.pop("binding_site_mode", None)
        request.pop("surface_patch_residues", None)
    elif expected_mode == "motifScaffolding":
        binder = str(request.get("source_binder_chain", "A")).strip().upper()
        if not re.fullmatch(r"[A-Z]", binder) or binder in request["target_chains"]:
            raise StudioError("Choose one source motif chain that is not a target chain.")
        request["source_binder_chain"] = binder
        sites = request.get("motif_sites")
        if not isinstance(sites, dict) or not sites:
            raise StudioError("Motif scaffolding requires explicit motif_sites.")
        normalized_sites = {}
        for residue, atoms in sites.items():
            residue = str(residue).strip().upper()
            atoms = str(atoms).strip().upper()
            if not re.fullmatch(r"[^\d\s]-?\d+", residue):
                raise StudioError(f"Invalid motif residue: {residue}")
            if not residue.startswith(binder):
                raise StudioError(f"Motif residue {residue} is not on source motif chain {binder}.")
            if not atoms or not re.fullmatch(r"[A-Z0-9',*]+(?:,[A-Z0-9',*]+)*|BKBN|TIP|ALL", atoms):
                raise StudioError(f"Motif residue {residue} needs an explicit non-empty atom selection.")
            normalized_sites[residue] = atoms
        request["motif_sites"] = normalized_sites
        request.pop("partial_t", None)
        request.pop("infer_ori_strategy", None)
        request.pop("ori_token", None)
        request.pop("binding_site_mode", None)
        request.pop("surface_patch_residues", None)
    else:
        request.pop("partial_t", None)
        request["motif_sites"] = {}
    request.update({"rfd3_root": str(root / "rfd3"), "campaign_dir": str(campaign), "design_name": project, "nanohunter_root": str(root), "design_mode": expected_mode})
    prepare = root / "rfd3_scripts" / "prepare_campaign.py"
    scripts = [prepare] + input_artifacts
    if target_kind == "small_molecule":
        runner = root / "rfd3_overlay" / "scripts" / "run_rfd3_nise_campaign.py"
    else:
        runner = root / "rfd3_scripts" / "rfd3_protein_campaign.py"
    scripts.append(runner)
    scripts = list(dict.fromkeys(scripts + rfd3_runtime_scripts(root)))
    preview = [str(root / "rfd3" / ".venv" / "bin" / "python"), str(prepare), str(campaign / "config" / "studio_request.json"), "&&", "/usr/bin/caffeinate", "-dimsu", str(root / "rfd3" / ".venv" / "bin" / "python"), str(runner), "--config", str(campaign / "config" / "campaign.json")]
    generated = request["num_backbones"] * request["sequences_per_backbone"]
    normalized = {
        "request": request,
        "campaign": str(campaign),
        "target_kind": target_kind,
        "operator_guidance": {
            "start_all_candidates": True,
            "ranking_stage": "Rank after independent structure prediction, not from RFD3 backbone scores alone.",
            "binding_site": (
                "Whole-target surface coverage: Studio will calculate outward solvent-surface ORIs and split the exact backbone quota across them."
                if request.get("binding_site_mode") == "surface_scan" else
                "Broad-region placement only: selected residues position the ORI but are not contact hotspots."
                if request.get("binding_site_mode") == "surface_patch" else
                "Targeted epitope: the reviewed residues are real RFdiffusion3 hotspot constraints."
                if request.get("binding_site_mode") == "targeted_epitope" else
                "Manual expert ORI coordinates."
                if request.get("binding_site_mode") == "manual" else
                "Small-molecule or existing-complex placement policy."
            ),
            "smoke_test_recommended": request["num_backbones"] > 10,
            "smoke_test_size": min(5, request["num_backbones"]),
            "candidate_count": generated,
            "next_action": (
                "For a new target/settings combination, first run 1-5 backbones through every requested "
                "stage. Re-plan the full campaign only after that job completes."
                if request["num_backbones"] > 10 else
                "Review this normalized request and then call job_start with both plan identifiers."
            ),
        },
    }
    if request.get('nesso'):
        if target_kind != 'small_molecule':
            raise StudioError('Ligand verification is restricted to small-molecule campaigns.')
        from .ligand_screening import frozen_preparation
        prepared, assets = frozen_preparation(root, campaign, 'rfdiffusion3', request['nesso'], request['smiles'], prediction_settings=request['prediction_settings'], ligand_geometry=request.get('ligand_geometry'))
        normalized['ligand_verification'] = prepared
        scripts += assets
    return _persist(f"rfd3_{expected_mode}", project, normalized, preview, "apple_gpu_exclusive", _script_provenance(scripts))


def admin_plan(arguments: Dict[str, Any], kind: str) -> Dict[str, Any]:
    root = runtime_root()
    setup = root / "setup_pipeline.sh"
    if kind == "engine_install":
        components = arguments.get("components")
        if not isinstance(components, list) or not components or any(value not in INSTALL_COMPONENTS for value in components):
            raise StudioError(f"components must use supported identifiers: {', '.join(sorted(INSTALL_COMPONENTS))}")
        flags = [INSTALL_COMPONENTS[value] for value in dict.fromkeys(components)]
    elif kind == "engine_repair":
        flags = ["--repair-venvs"]
    elif kind == "storage_minimise":
        flags = ["--minimize-storage"]
    else:
        raise StudioError(f"Unknown administration plan kind: {kind}")
    normalized = {"arguments": flags, "root": str(root)}
    preview = ["/usr/bin/caffeinate", "-dimsu", "/bin/bash", str(setup)] + flags
    return _persist(kind, "_admin", normalized, preview, "environment_install", _script_provenance([setup]))


def load_plan(plan_id: str, expected_sha256: str) -> Dict[str, Any]:
    validate_slug(plan_id, "plan ID")
    path = agent_root() / "plans" / f"{plan_id}.json"
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StudioError(f"Unknown or unreadable plan: {plan_id}") from exc
    stored_sha = plan.get("sha256")
    body = {key: value for key, value in plan.items() if key not in {"id", "sha256", "created_at"}}
    actual_sha = canonical_digest(body)
    if stored_sha != actual_sha or expected_sha256 != stored_sha:
        raise StudioError("Plan digest mismatch; re-run preflight instead of executing changed settings.")
    if plan.get("code_snapshot"):
        from .code_snapshot import verify as verify_code
        verify_code(plan["code_snapshot"])
    for item in plan.get("provenance", []):
        path = Path(item.get("path", ""))
        if not path.is_file() or file_digest(path) != item.get("sha256"):
            raise StudioError(f"Installed workflow code changed after preflight: {path}. Create a new plan.")
    return plan
