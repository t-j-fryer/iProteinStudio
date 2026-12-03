from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from .live_results import records as live_records, iterative_rows as live_iterative_rows
from .common import StudioError, csv_rows, load_json, process_alive, project_root, projects_root, runtime_root, safe_managed_path, tail_text


KNOWN_RESULTS = (
    "comparison_results.json",
    "results.json",
    "live_predictions",
    "nesso_verification/nesso_screening.csv",
    "nesso_verification/psichic_screening.csv",
    "psichic_screening.csv",
    "trajectory.csv",
    "predictions.csv",
    "comparison_scores_long.csv",
    "summary_all_runs.csv",
    "analysis/top100.csv",
    "analysis/scored_designs.csv",
    "analysis/design_metrics.csv",
    "analysis/rmsd_metrics.csv",
    "rfd3/backbone_metrics.csv",
    "mpnn/sequences.csv",
    "predictions/holo/prediction_metrics.csv",
    "predictions/apo/prediction_metrics.csv",
    "predictions/complex/prediction_metrics.csv",
    "predictions/binder/prediction_metrics.csv",
    "predictions/monomer/prediction_metrics.csv",
)

RESULT_METRICS = (
    "iptm",
    "ipsae_min",
    "complex_plddt",
    "binder_plddt",
    "complex_rmsd",
    "binder_backbone_rmsd",
    "binder_rmsd",
    "score",
    "ranking_score",
    "ca_valid_pct",
    "motif_insertion_rmsd",
    "motif_prediction_rmsd",
    "maximum_motif_input_rmsd",
    "motif_input_rmsd",
    "motif_candidate_rmsd_to_input",
    "motif_max_drift",
)


def _result_context(dataset: str, row: Dict[str, str]) -> Optional[str]:
    explicit = str(row.get("prediction_context", "")).strip()
    if explicit:
        return explicit
    if dataset == "trajectory.csv":
        return "design_complex"
    if dataset == "rfd3/backbone_metrics.csv":
        return "generated_backbone"
    if dataset == "analysis/rmsd_metrics.csv":
        return "complex_and_binder_alone_comparison"
    if "/holo/" in dataset or "/complex/" in dataset:
        return "complex"
    if any(token in dataset for token in ("/apo/", "/binder/", "/monomer/")):
        return "binder_alone"
    evidence = " ".join(str(row.get(key, "")) for key in ("pdb", "yaml", "name")).lower()
    if any(token in evidence for token in ("/holo/", "/complex/")):
        return "complex"
    if any(token in evidence for token in ("/apo/", "/binder/", "/monomer/")):
        return "binder_alone"
    return None


def _result_predictor(dataset: str, row: Dict[str, str]) -> Optional[str]:
    explicit = str(row.get("predictor", "")).strip()
    if explicit:
        return explicit
    if dataset == "trajectory.csv":
        return "boltz"
    if dataset == "rfd3/backbone_metrics.csv":
        return "rfd3-mlx"
    evidence = " ".join(str(value) for value in row.values()).lower()
    for token, predictor in (
        ("intellifold", "intellifold"),
        ("protenix", "protenix"),
        ("openfold", "openfold-3"),
        ("boltz", "boltz"),
    ):
        if token in evidence:
            return predictor
    return None


def _normalize_result_rows(dataset: str, rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Add durable semantic labels without rewriting completed user runs.

    New runners write these fields directly. The inference below is deliberately
    limited to Studio-owned dataset paths and well-known predictor output names,
    allowing older campaigns to remain intelligible through MCP.
    """
    normalized: List[Dict[str, str]] = []
    for source in rows:
        row = dict(source)
        context = _result_context(dataset, row)
        predictor = _result_predictor(dataset, row)
        if context and not str(row.get("prediction_context", "")).strip():
            row["prediction_context"] = context
        if predictor and not str(row.get("predictor", "")).strip():
            row["predictor"] = predictor
        normalized.append(row)
    return normalized


def detect_engines() -> Dict[str, Any]:
    from .common import workflow_release
    root = runtime_root()
    setup = root / "setup_pipeline.sh"
    if not setup.is_file():
        return {"runtime_root": str(root), "staged": False, "engines": {}, "message": "Install Studio's workflow assets through the app or bash install.sh --stage-only."}
    try:
        completed = subprocess.run(
            ["/bin/bash", str(setup), "--detect"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=120,
            env={**os.environ, "NANOHUNTER_ROOT": str(root)},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StudioError(f"Engine detection failed: {exc}") from exc
    engines: Dict[str, Dict[str, str]] = {}
    for line in (completed.stdout + "\n" + completed.stderr).splitlines():
        parts = line.split("|", 3)
        if len(parts) >= 3 and parts[0] == "NHSTATE":
            engines[parts[1]] = {"state": parts[2], "detail": parts[3] if len(parts) > 3 else ""}
    return {
        "runtime_root": str(root),
        "staged": True,
        "exit_code": completed.returncode,
        "engines": engines,
        "workflow_release": workflow_release(root),
    }


def classify_run(path: Path) -> Optional[str]:
    if (path / "motif_beta_request.json").is_file():
        return "motif_beta"
    if (path / "rfd4_config.json").is_file() or (path / "studio_rfd4_request.json").is_file():
        return "rfd4"
    if (path / "studio_engine_batch.json").is_file():
        return "iterative_batch"
    if (path / "nise_config.json").is_file():
        return "nise"
    if (path / "prediction_config.json").exists() or (path / "predictions.csv").exists():
        return "prediction"
    if (path / "config" / "campaign.json").exists() or (path / "campaign_progress.json").exists():
        return "rfdiffusion3"
    if (path / "studio_run.json").exists():
        return "iterative"
    return None


def run_record(path: Path, project: str) -> Dict[str, Any]:
    workflow = classify_run(path) or "unknown"
    manifest = {}
    for relative in ("studio_engine_batch.json", "studio_run.json", "run_summary.json", "campaign_progress.json", "summary.json", "progress.json", "status.json"):
        candidate = path / relative
        if candidate.is_file():
            try:
                manifest[relative] = load_json(candidate)
            except StudioError:
                manifest[relative] = {"unreadable": True}
    pid = None
    pid_file = path / "campaign.pid"
    if pid_file.is_file():
        try:
            pid = int(pid_file.read_text().strip())
        except (OSError, ValueError):
            pass
    result_files = [relative for relative in KNOWN_RESULTS if (path / relative).is_file()]
    if live_records(path): result_files.append("live_predictions")
    return {
        "id": f"{project}/{path.relative_to(project_root(project)).as_posix()}",
        "project": project,
        "name": path.name,
        "path": str(path),
        "workflow": workflow,
        "process_alive": process_alive(pid),
        "pid": pid,
        "result_files": result_files,
        "summary": manifest,
        "modified_at": path.stat().st_mtime,
    }


def list_projects() -> List[Dict[str, Any]]:
    records = []
    for path in sorted(projects_root().iterdir()) if projects_root().exists() else []:
        if path.is_dir() and not path.name.startswith("."):
            records.append({"id": path.name, "path": str(path), "modified_at": path.stat().st_mtime})
    return records


def list_runs(project: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
    roots = [project_root(project)] if project else [Path(item["path"]) for item in list_projects()]
    records: List[Dict[str, Any]] = []
    for root in roots:
        for current, directories, _files in os.walk(root):
            directories[:] = [name for name in directories if not name.startswith(".") and name not in {"inputs", "assets", "logs"}]
            path = Path(current)
            if path == root:
                continue
            workflow = classify_run(path)
            if workflow:
                records.append(run_record(path, root.name))
                directories[:] = []
    records.sort(key=lambda item: item["modified_at"], reverse=True)
    return records[: max(1, min(limit, 500))]


def resolve_run(run_id: str) -> Path:
    parts = Path(run_id).parts
    if len(parts) < 2:
        raise StudioError("run_id must be '<project>/<relative-run-path>'.")
    root = project_root(parts[0])
    path = (root / Path(*parts[1:])).resolve()
    if root not in path.parents or not path.is_dir():
        raise StudioError(f"Unknown or unsafe run_id: {run_id}")
    if not classify_run(path):
        raise StudioError(f"Directory is not a recognized iProteinStudio run: {run_id}")
    return path


def run_status(run_id: str) -> Dict[str, Any]:
    path = resolve_run(run_id)
    record = run_record(path, Path(run_id).parts[0])
    logs = []
    seen = set()
    for relative in ("studio.log", "campaign.stdout.log", "logs/prediction.log"):
        candidate = path / relative
        if candidate.is_file():
            logs.append({"path": relative, "tail": tail_text(candidate, 30)})
            seen.add(relative)
    # RFdiffusion campaigns write one log per resumable stage. Surface the most
    # recently modified stage logs so an agent never needs arbitrary folder
    # access merely to learn why a managed run failed.
    stage_logs = sorted((path / "logs").glob("*.log"),
                        key=lambda item: item.stat().st_mtime, reverse=True)
    for candidate in stage_logs[:8]:
        relative = candidate.relative_to(path).as_posix()
        if relative not in seen:
            logs.append({"path": relative, "tail": tail_text(candidate, 30)})
    record["logs"] = logs
    return record


def query_results(run_id: str, dataset: Optional[str], metric: Optional[str], hit_only: bool, limit: int) -> Dict[str, Any]:
    path = resolve_run(run_id)
    available = [relative for relative in KNOWN_RESULTS if (path / relative).is_file()]
    live = live_records(path)
    if live: available.append("live_predictions")
    if dataset:
        if dataset not in KNOWN_RESULTS:
            raise StudioError(f"Unknown result dataset '{dataset}'.")
        selected = dataset
    elif available:
        selected = available[0]
    else:
        return {"run_id": run_id, "available": [], "rows": [], "columns": []}
    rows = (_motif_beta_rows(path) if selected == "comparison_results.json" and classify_run(path) == "motif_beta" else
            _rfd4_rows(path) if selected == "results.json" and classify_run(path) == "rfd4" else
            live if selected == "live_predictions" else
            _normalize_result_rows(selected, csv_rows(path / selected, limit=1000)))
    from .ligand_geometry import apply as geometry_verdict
    rows=[geometry_verdict(path,row,_run_artifact_reference(path,row.get('structure_path') or row.get('structure') or row.get('pdb'))) for row in rows]
    if hit_only:
        rows = [row for row in rows if str(row.get("hit_filter_passed", row.get("hit", row.get("passes_filters", row.get("hit_filter_passed", ""))))).lower() in {"1", "true", "yes", "pass"}]
    if metric:
        rows = [row for row in rows if row.get(metric, "") not in {"", None}]
        def numeric(row: Dict[str, str]) -> float:
            try:
                return float(row.get(metric, "nan"))
            except (TypeError, ValueError):
                return float("nan")
        values = [numeric(row) for row in rows]
        values = [value for value in values if value == value]
        distribution = {
            "metric": metric,
            "count": len(values),
            "minimum": min(values) if values else None,
            "maximum": max(values) if values else None,
            "mean": sum(values) / len(values) if values else None,
        }
    else:
        distribution = None
    rows = rows[: max(1, min(limit, 500))]
    columns = list(rows[0]) if rows else []
    for row in rows[1:]:
        for column in row:
            if column not in columns:
                columns.append(column)
    return {
        "run_id": run_id,
        "dataset": selected,
        "available": available,
        "columns": columns,
        "distribution": distribution,
        "rows": rows,
    }


def _boolean(value: Any) -> Optional[bool]:
    if type(value) is bool: return value
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "pass"}:
        return True
    if text in {"0", "false", "no", "fail"}:
        return False
    return None


def _filters(value: Any) -> List[str]:
    return sorted({item.strip() for item in str(value or "").split(";") if item.strip()})


def _metrics(row: Dict[str, str]) -> Dict[str, float]:
    result: Dict[str, float] = {}
    row = {**(row.get("metrics") or {}), **row}
    # Preserve all measured scalar columns, including optional ligand/geometry
    # metrics. Identifiers and scheduling inputs are not scientific scores.
    metadata = {'run', 'cycle', 'seed', 'sample', 'model', 'id', 'index',
                'trajectory', 'family', 'is_hit', 'hit', 'passed', 'metrics'}
    for key in sorted(set(RESULT_METRICS) | (set(row) - metadata)):
        if isinstance(row.get(key), bool): continue
        try:
            value = float(row.get(key, ""))
        except (TypeError, ValueError):
            continue
        if value == value and value not in {float("inf"), float("-inf")}:
            result[key] = value
    return result


def _json_map(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value
    try:
        parsed = json.loads(str(value or ""))
    except (TypeError, ValueError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _run_artifact_reference(root: Path, value: Any) -> Optional[str]:
    """Return only a verified path relative to the managed run.

    CSV files intentionally retain their original absolute provenance. A copied
    campaign may therefore mention another Mac. Match the GUI's relocation
    behavior, but never expose or follow an arbitrary external path through MCP.
    """
    text = str(value or "").strip()
    if not text:
        return None
    source = Path(text)
    candidates: List[Path] = []
    if source.is_absolute():
        candidates.append(source)
        parts = source.parts
        positions = [index for index, part in enumerate(parts) if part == root.name]
        if positions:
            suffix = parts[positions[-1] + 1 :]
            if suffix:
                candidates.append(root.joinpath(*suffix))
    else:
        candidates.append(root / source)
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved == root or root not in resolved.parents or not resolved.is_file():
            continue
        return resolved.relative_to(root).as_posix()
    return None


def _verdict(values: List[Optional[bool]]) -> Optional[bool]:
    known = [value for value in values if value is not None]
    if not known:
        return None
    return any(known)


def _artifact(root: Path, row: Dict[str, str], role: str, path_key: str,
              predictor: Optional[str], context: str) -> Optional[Dict[str, Any]]:
    relative = _run_artifact_reference(root, row.get(path_key))
    if relative is None:
        return None
    from .ligand_geometry import apply as geometry_verdict
    row=geometry_verdict(root,row,relative) if context not in ("binder_alone","apo") else row
    return {
        "ligand_geometry": row.get('ligand_geometry'),
        "role": role,
        "path": relative,
        "predictor": predictor,
        "prediction_context": context,
        "metrics": _metrics(row),
        "confidence_json": _run_artifact_reference(root, row.get("confidence_json")),
        "is_hit": _boolean(row.get("is_hit", row.get("hit"))),
        "failed_filters": _filters(row.get("failed_filters")),
    }


def _iterative_design_predictor(root: Path) -> Optional[str]:
    manifest = root / "studio_run.json"
    if not manifest.is_file():
        return None
    try:
        arguments = load_json(manifest).get("arguments", [])
    except StudioError:
        return None
    if not isinstance(arguments, list) or "--predictor" not in arguments:
        return None
    index = arguments.index("--predictor")
    return str(arguments[index + 1]) if index + 1 < len(arguments) else None


def _iterative_rows(root: Path) -> List[Dict[str, str]]:
    comparison = csv_rows(root / "comparison_scores_long.csv", limit=10000)
    if comparison:
        return comparison
    rows: List[Dict[str, str]] = []
    predictor = _iterative_design_predictor(root) or "unknown"
    for run_root in sorted(root.glob("run_*")):
        if not run_root.is_dir():
            continue
        try:
            run_number = str(int(run_root.name.removeprefix("run_")))
        except ValueError:
            continue
        design_rows = csv_rows(run_root / "metrics_per_cycle.csv", limit=10000)
        recorded_cycles = {int(row["cycle"]) for row in design_rows if str(row.get("cycle", "")).isdigit()}
        for checkpoint in sorted(run_root.glob("cycle_*/live_prediction.csv")):
            live = csv_rows(checkpoint, limit=2)
            try:
                cycle = int(checkpoint.parent.name.removeprefix("cycle_"))
                if (len(live) == 1 and int(live[0]["cycle"]) == cycle and cycle not in recorded_cycles
                        and (root / live[0]["structure_path"]).is_file()
                        and (root / live[0]["confidence_json"]).is_file()):
                    design_rows.extend(live)
            except (KeyError, ValueError):
                continue
        for raw in design_rows:
            row = dict(raw)
            row.update({"stage": "design", "predictor": predictor, "run": run_number})
            rows.append(row)
        for checkpoint in sorted(run_root.glob("post_*/cycle_*/post_metrics_row.csv")):
            for raw in csv_rows(checkpoint, limit=1000):
                row = dict(raw)
                row.setdefault("run", run_number)
                row["stage"] = "post"
                row["predictor"] = checkpoint.parents[1].name.removeprefix("post_")
                rows.append(row)
    existing = {(str(r.get("run")), str(r.get("cycle")), r.get("stage"), r.get("predictor")) for r in rows}
    for row in live_iterative_rows(root):
        key = (row['run'], row['cycle'], row['stage'], row['predictor'])
        if key not in existing:
            rows.append(row)
            if row['stage'] == 'design': existing.add(key)
    return rows


def _iterative_overview(root: Path, limit: int, hit_only: bool = False) -> Dict[str, Any]:
    grouped: Dict[int, Dict[int, List[Dict[str, Any]]]] = {}
    for row in _iterative_rows(root):
        try:
            run_number = int(row.get("run", "0"))
            cycle = int(row.get("cycle", "0"))
        except ValueError:
            continue
        stage = str(row.get("stage", "design")).lower()
        predictor = str(row.get("predictor") or _iterative_design_predictor(root) or "unknown")
        if stage != 'post' and row.get('structure_path'):
            structure = Path(row['structure_path'])
            if not structure.is_absolute(): structure = root / structure
            marker = structure.parent / 'predictor.txt'
            if marker.is_file() and marker.resolve().is_relative_to(root.resolve()):
                predictor = marker.read_text().strip() or predictor
        role = "binder_alone" if row.get("binder_only") else "complex_reprediction" if stage == "post" else (
            "starting_structure" if cycle == 0 else "designed_complex"
        )
        artifact = _artifact(root, row, role, "structure_path", predictor,
                             "complex" if stage == "post" else "design_stage")
        artifacts = grouped.setdefault(run_number, {}).setdefault(cycle, [])
        if artifact:
            artifacts.append(artifact)
        if stage == "post":
            binder = _artifact(root, row, "binder_alone", "binder_structure_path",
                               predictor, "binder_alone")
            if binder:
                # A binder-only card must not imply that complex scores belong
                # to the monomer prediction.
                binder["metrics"] = {
                    key: value for key, value in binder["metrics"].items()
                    if key in {"binder_plddt", "binder_rmsd"}
                }
                artifacts.append(binder)

    groups: List[Dict[str, Any]] = []
    for run_number in sorted(grouped):
        variants: List[Dict[str, Any]] = []
        trajectory: List[Dict[str, Any]] = []
        for cycle in sorted(grouped[run_number]):
            artifacts = grouped[run_number][cycle]
            verdicts = [item["is_hit"] for item in artifacts]
            failed = sorted({name for item in artifacts for name in item["failed_filters"]})
            title = "Starting structure" if cycle == 0 else f"Cycle {cycle:02d}"
            variant = {
                "id": f"cycle|{cycle}", "title": title, "cycle": cycle,
                "is_hit": _verdict(verdicts), "failed_filters": failed,
                "artifacts": artifacts,
            }
            report_path = root / f"run_{run_number:03d}/cycle_{cycle:02d}/pred_min/geometry_report.json"
            report_reference = _run_artifact_reference(root, report_path)
            if report_reference:
                report = load_json(root / report_reference)
                variant["geometry_diagnostics"] = {
                    "path": report_reference,
                    "policy": report.get("policy"),
                    "violation_count": report.get("violation_count"),
                    "error_count": report.get("error_count"),
                }
            variants.append(variant)
            design = next((item for item in artifacts if item["role"] in {
                "starting_structure", "designed_complex"
            }), None)
            if design:
                trajectory.append({"id": variant["id"], "label": title, "path": design["path"]})
        groups.append({
            "id": f"iterative|{run_number}", "title": f"Run {run_number:02d}",
            "is_hit": _verdict([item["is_hit"] for item in variants]),
            "variants": variants,
            "trajectory": {
                "frames": trajectory,
                "reference": trajectory[0]["id"] if trajectory else None,
                "alignment": "matching target-chain C-alpha atoms (chains B onward)",
                "excludes": "independent complex and binder-alone validation structures",
            },
        })
    if hit_only:
        groups = [group for group in groups if group.get("is_hit") is True]
    return {
        "organization": "run -> cycle -> design/complex-reprediction/binder-alone",
        "groups": groups[:limit], "truncated": len(groups) > limit,
    }


def _rfd3_backbone_rows(root: Path) -> List[Dict[str, str]]:
    rows = csv_rows(root / "rfd3/backbone_metrics.csv", limit=10000)
    if rows:
        return rows
    live = [{"design": r['job'], "backbone_pdb": r['structure_path']} for r in live_records(root) if r['generation']]
    if live: return live
    recovered: List[Dict[str, str]] = []
    for result in sorted((root / "rfd3").glob("**/results/design_*.json")):
        try:
            raw = load_json(result)
        except StudioError:
            continue
        row = {key: str(value) for key, value in raw.items() if not isinstance(value, (dict, list))}
        for key in ("diffused_index_map", "motif_fixed_atoms", "motif_insertion_rmsd_by_token",
                    "motif_reference_atoms", "motif_candidate_rmsd_by_residue"):
            if key in raw:
                row[key] = json.dumps(raw[key], sort_keys=True)
        design = result.stem
        row["design"] = design
        row["backbone_pdb"] = str(result.parent.parent / "backbones" / f"{design}.pdb")
        recovered.append(row)
    return recovered


def _rfd3_overview(root: Path, limit: int) -> Dict[str, Any]:
    backbone_rows = _rfd3_backbone_rows(root)
    backbone_names = {
        str(row.get("design") or Path(str(row.get("backbone_pdb", ""))).stem)
        for row in backbone_rows
    }
    derivative_parent: Dict[str, str] = {}
    sequence_by_derivative: Dict[str, str] = {}
    for row in csv_rows(root / "mpnn/sequences.csv", limit=10000):
        parent = Path(str(row.get("backbone_pdb", ""))).stem or str(row.get("design", ""))
        base = str(row.get("design") or parent)
        index = str(row.get("seq_index", "")).strip()
        derivative = str(row.get("name") or (f"{base}_{index}" if index else base))
        derivative_parent[derivative] = parent
        if row.get("sequence"):
            sequence_by_derivative[derivative] = row["sequence"]

    verdict_rows: Dict[str, Dict[str, str]] = {}
    for relative in ("analysis/top100.csv", "analysis/scored_designs.csv", "analysis/design_metrics.csv"):
        for row in csv_rows(root / relative, limit=10000):
            key = str(row.get("name") or row.get("design") or "")
            if key:
                verdict_rows[key] = {**verdict_rows.get(key, {}), **row}
    rmsd_rows = {
        str(row.get("name") or row.get("design") or ""): row
        for row in csv_rows(root / "analysis/rmsd_metrics.csv", limit=10000)
    }

    def parent_for(derivative: str, row: Dict[str, str]) -> str:
        explicit = Path(str(row.get("backbone_pdb", ""))).stem
        if explicit:
            return explicit
        if derivative in derivative_parent:
            return derivative_parent[derivative]
        matches = [name for name in backbone_names if derivative == name or derivative.startswith(name + "_")]
        return max(matches, key=len) if matches else derivative

    groups: Dict[str, Dict[str, Any]] = {}
    for row in backbone_rows:
        parent = str(row.get("design") or Path(str(row.get("backbone_pdb", ""))).stem)
        if not parent:
            continue
        group = groups.setdefault(parent, {"primary_artifacts": [], "variants": {}})
        artifact = _artifact(root, row, "generated_backbone", "backbone_pdb",
                             "rfd3-mlx", "generated_backbone")
        if artifact:
            artifact["motif_mapping"] = _json_map(row.get("diffused_index_map"))
            group["primary_artifacts"].append(artifact)

    prediction_sets = (
        ("predictions/holo/prediction_metrics.csv", "complex_reprediction", "complex"),
        ("predictions/complex/prediction_metrics.csv", "complex_reprediction", "complex"),
        ("predictions/apo/prediction_metrics.csv", "binder_alone", "binder_alone"),
        ("predictions/monomer/prediction_metrics.csv", "binder_alone", "binder_alone"),
        ("predictions/binder/prediction_metrics.csv", "binder_alone", "binder_alone"),
    )
    for dataset, role, context in prediction_sets:
        saved = csv_rows(root / dataset, limit=10000)
        keys = {(r.get('name') or r.get('design'), r.get('predictor', 'boltz')) for r in saved}
        pending = [dict(r, name=r['job'], pdb=r['structure_path']) for r in live_records(root)
                   if r['structure_path'].startswith(str(Path(dataset).parent) + '/')
                   and (r['job'], r['predictor']) not in keys]
        for raw in saved + pending:
            derivative = str(raw.get("name") or raw.get("design") or "")
            if not derivative:
                continue
            row = {**raw, **rmsd_rows.get(derivative, {}), **verdict_rows.get(derivative, {})}
            structure = raw.get('pdb') or raw.get('structure') or raw.get('structure_path')
            if structure:
                row['pdb'] = structure
            parent = parent_for(derivative, row)
            group = groups.setdefault(parent, {"primary_artifacts": [], "variants": {}})
            variant = group["variants"].setdefault(derivative, {
                "id": derivative,
                "title": (f"MPNN sequence {derivative[len(parent) + 1:]}"
                          if derivative.startswith(parent + "_") else derivative),
                "sequence": sequence_by_derivative.get(derivative),
                "artifacts": [],
            })
            predictor = _result_predictor(dataset, row) or "unknown"
            if role == "binder_alone" and not str(row.get("binder_plddt", "")).strip():
                row["binder_plddt"] = str(row.get("complex_plddt", ""))
            artifact = _artifact(root, row, role, "pdb", predictor, context)
            if artifact:
                if role == "binder_alone":
                    artifact["metrics"] = {
                        key: value for key, value in artifact["metrics"].items()
                        if key in {"binder_plddt", "binder_rmsd"}
                    }
                variant["artifacts"].append(artifact)

    result_groups: List[Dict[str, Any]] = []
    for parent in sorted(groups)[:limit]:
        group = groups[parent]
        variants: List[Dict[str, Any]] = []
        for derivative in sorted(group["variants"]):
            variant = group["variants"][derivative]
            verdicts = [item["is_hit"] for item in variant["artifacts"]]
            variant["is_hit"] = _verdict(verdicts)
            variant["failed_filters"] = sorted({
                name for item in variant["artifacts"] for name in item["failed_filters"]
            })
            variants.append(variant)
        result_groups.append({
            "id": f"rfd3|{parent}", "title": parent,
            "is_hit": _verdict([item["is_hit"] for item in variants]),
            "primary_artifacts": group["primary_artifacts"],
            "variants": variants,
        })
    return {
        "organization": "RFdiffusion3 backbone -> MPNN derivative -> complex/binder-alone validation",
        "groups": result_groups,
    }


def _nise_overview(root, limit):
    groups = {}
    count = 0
    checks = {r["name"]: r for r in load_json(root / "preorg.json").get("ranked", [])} if (root / "preorg.json").is_file() else {}
    truncated = False
    rows = {}
    for phase in [root / 'phase0', *sorted(root.glob('cycle*'))]:
        for path in sorted(phase.glob('**/completed.json')):
            try:
                receipt = load_json(path)
                prediction = receipt.get('result', {}).get('prediction')
                if not prediction: continue
                row = dict(prediction, sequence=receipt.get('input', {}).get('sequence'),
                           passed=None, score_status='awaiting_checks', folding_engine=receipt.get('input', {}).get('folding_engine', 'boltz'))
                cycles = [part[5:] for part in path.relative_to(root).parts if part.startswith('cycle') and part[5:].isdigit()]
                row['cycle'] = int(cycles[-1]) if cycles else 0
                tid = re.search(r'(?:^|_)t(\d+)(?:_|$)', row['name'])
                if tid and phase.name != 'phase0': row['trajectory'] = int(tid[1])
                rows[row['name']] = row
            except (StudioError, KeyError, TypeError, ValueError): continue
    initial = root / 'phase0/cycle00/initial_backbones.json'
    for native in live_records(root):
        if native['generation'] and native['job'].startswith('design_'):
            name = f"L{int(native['job'][7:]) - 1:03d}"
            rows[name] = dict(name=name, pdb=native['structure_path'], cycle=0, sequence=None,
                              passed=None, score_status='awaiting_checks', generator='rfdiffusion3')
    if initial.is_file():
        for name, path in load_json(initial).get('result', {}).items():
            rows[name] = dict(name=name, pdb=path, cycle=0, sequence=None, passed=None,
                             score_status='awaiting_checks', generator='rfdiffusion3')
    for path in sorted((root / 'candidates').glob('*.json')):
        row = load_json(path); rows[row['name']] = row
    for row in sorted(rows.values(), key=lambda r: (r.get('cycle', 0), r['name'])):
        if count >= max(1, min(limit, 20001)):
            truncated = True
            break
        structure = _run_artifact_reference(root, row.get("pdb"))
        if structure is None:
            continue
        tid = row.get("trajectory")
        key = f"trajectory-{tid}" if tid is not None else "broad-search"
        group = groups.setdefault(key, {"id": key, "title": f"Trajectory {tid + 1}" if tid is not None else "Broad search", "variants": [], "is_hit": None})
        masked = row.get("branch") == "masked-backbone"
        artifacts = [{"role": "masked_backbone" if masked else "designed_complex", "path": structure, "predictor": row.get("generator", row.get("folding_engine", "boltz")), "metrics": _metrics(row)}]
        check = checks.get(row["name"])
        if check:
            apo = _run_artifact_reference(root, check.get("apo_pdb"))
            if apo:
                artifacts.append({"role": "binder_alone", "path": apo, "predictor": "boltz", "metrics": {k: v for k, v in check.items() if k not in {"apo_pdb", "holo_pdb"}}})
        group["variants"].append({"id": row["name"], "cycle": row["cycle"], "is_hit": None,
            "passed_self_consistency": row.get("geometry_passed", row.get("passed")),
            "passed_selection": row["passed"], "score_status": row.get("score_status", "scored"),
            "sequence": row["sequence"], "branch": row.get("branch", "mpnn"),
            "final_eligible": row.get("final_eligible", row["passed"] and not masked),
            "nesso_screening_scores": row.get("nesso"),
            "psichic_screening_scores": row.get("psichic"),
            "metrics": {k: row.get(k) for k in ("ligand_plddt", "pbind", "score", "ca_rmsd", "ligand_rmsd")}, "artifacts": artifacts})
        count += 1
    final = []
    for native in live_records(root):
        if 'final_checks' not in Path(native['structure_path']).parts: continue
        if count >= max(1, min(limit, 20001)):
            truncated = True; break
        final.append(dict(id=native['job']+'|'+native['predictor']+'|'+native['sample'],
            is_hit=None, artifacts=[dict(role='independent_refold', path=native['structure_path'],
                predictor=native['predictor'], confidence_json=native['confidence_json'], metrics=native['metrics'])]))
        count += 1
    if final: groups['final-checks'] = dict(id='final-checks', title='Independent final refolds', is_hit=None, variants=final)
    return {"organization": "trajectory → cycle/candidate → holo/apo artifacts", "groups": list(groups.values()),
            "candidate_limit": limit, "returned_candidates": count, "truncated": truncated,
            "note": "Self-consistency is a search filter, not an independently validated binding hit. Preorganisation reranks only the final apo-tested shortlist."}


def _iterative_batch_overview(root: Path, limit: int, framework_id: Optional[str],
                              design_engine: Optional[str], hit_only: bool) -> Dict[str, Any]:
    descriptor = load_json(root / "studio_engine_batch.json")
    paths = descriptor.get("campaigns", [])
    if not isinstance(paths, list) or not paths or len({Path(p).name for p in paths}) != len(paths):
        raise StudioError("The saved batch has invalid campaign membership.")
    workspace = root.parent.resolve()
    campaigns, groups = [], []
    for index, path in enumerate(paths):
        child = (workspace / Path(path).name).resolve()
        if child.parent != workspace or not (child / "studio_run.json").is_file():
            raise StudioError("A batch campaign is missing or outside its workspace: " + Path(path).name)
        manifest = load_json(child / "studio_run.json")
        request = manifest.get("request", {})
        scaffolds = descriptor.get("scaffoldIDs", [])
        framework = request.get("scaffoldID", scaffolds[index] if index < len(scaffolds) else "none")
        ids = descriptor.get("engineIDs", [])
        engine = ids[index] if index < len(ids) else request.get("designPredictor", "unknown")
        child_id = workspace.name + "/" + child.name
        campaigns.append({"run_id": child_id, "framework_id": framework, "design_engine": engine,
                          "requested_trajectories": request.get("numDesigns", manifest.get("requestedTrajectories", 0)),
                          "optimization_cycles": request.get("numCycles", manifest.get("optimizationCycles", 0))})
        if framework_id is not None and framework_id != framework:
            continue
        if design_engine is not None and design_engine != engine:
            continue
        for group in _iterative_overview(child, limit + 1, hit_only)["groups"]:
            if hit_only and group.get("is_hit") is not True:
                continue
            group.update(id="iterative|" + child.name + "|" + group["id"],
                         title=framework + " · " + engine + " · " + group["title"],
                         campaign_run_id=child_id, framework_id=framework, design_engine=engine,
                         artifact_run_id=child_id)
            groups.append(group)
    return {"organization": "framework / engine campaign -> independent trajectory -> cycle -> artifacts",
            "campaigns": campaigns, "groups": groups[:limit], "truncated": len(groups) > limit,
            "frameworks": sorted({c["framework_id"] for c in campaigns}),
            "design_engines": sorted({c["design_engine"] for c in campaigns}),
            "requested_trajectories": sum(c["requested_trajectories"] for c in campaigns),
            "expected_optimized_cycle_outputs": sum(c["requested_trajectories"] * c["optimization_cycles"] for c in campaigns),
            "note": "Artifact paths are relative to each group's artifact_run_id, not the batch. Cycle outputs are not independent trajectories. Query each campaign_run_id for raw tables."}


def _rfd4_rows(root):
    from .rfd4 import contract
    verifier = contract()
    candidates = []
    for child in sorted((root / 'budget_families').glob('*')):
        if not child.is_dir(): continue
        for row in _rfd4_rows(child):
            entry = dict(row, structure=str(child / row['structure']))
            if row.get('oracle_structure'): entry['oracle_structure'] = str(child / row['oracle_structure'])
            candidates.append(entry)
    for directory in ('generation', 'candidates'):
        for receipt in sorted((root / directory).glob('*/completed.json')):
            candidates.append(verifier.verify(receipt))
    for path in sorted((root / 'families').glob('*/final/results.json')):
        receipt = path.parent / 'completed.json'
        if receipt.is_file():
            verifier.verify(receipt)
            feedback = {}
            for score in (path.parent.parent / 'scores').glob('*/rows.json'):
                verifier.verify(score.parent / 'completed.json')
                feedback.update(load_json(score))
            for row in json.loads(path.read_text()):
                oracle = feedback.get(row['id'], {})
                candidates.append({**row, 'metrics':oracle.get('metrics', row.get('metrics', {})),
                    'design_metrics': row.get('metrics', {}),
                    'oracle_engine': oracle.get('engine') or oracle.get('predictor'),
                    'oracle_structure':oracle.get('structure', row.get('oracle_structure'))})
    rows = []
    for row in candidates:
        if not isinstance(row, dict) or not all(k in row for k in ('id', 'family', 'structure')): continue
        path = Path(row['structure']).resolve()
        if root.resolve() not in path.parents or not path.is_file(): continue
        entry = {**row, 'structure': path.relative_to(root.resolve()).as_posix()}
        if row.get('oracle_structure'):
            oracle = Path(row['oracle_structure']).resolve()
            if root.resolve() not in oracle.parents or not oracle.is_file(): raise StudioError('Missing native search oracle structure.')
            entry['oracle_structure'] = oracle.relative_to(root.resolve()).as_posix()
        rows.append(entry)
    return rows


def _motif_beta_rows(root: Path) -> List[Dict[str, Any]]:
    path = root / 'comparison_results.json'
    if not path.is_file(): return []
    rows = []
    for value in load_json(path).get('candidates', []):
        row = dict(value)
        for key in ('structure', 'checked_structure'):
            row[key] = _run_artifact_reference(root, row.get(key))
        row['is_hit'] = None
        rows.append(row)
    return rows


def results_overview(run_id: str, hit_only: bool = False, limit: int = 100,
                     framework_id: Optional[str] = None, design_engine: Optional[str] = None) -> Dict[str, Any]:
    """Return the same scientific hierarchy presented by the native app.

    This intentionally complements, rather than replaces, results_query: agents
    use the overview to understand parentage and verdicts, then query a named
    table when they need every raw column or a distribution.
    """
    root = resolve_run(run_id)
    workflow = classify_run(root)
    if workflow == "motif_beta":
        grouped = {}
        for row in _motif_beta_rows(root):
            key = str(row.get('root', '')) + '/' + str(row.get('arm', ''))
            group = grouped.setdefault(key, dict(id=key, title=key, is_hit=None, variants=[]))
            artifacts = []
            for field, role in [('structure', 'proposal'), ('checked_structure', 'untemplated_search_check')]:
                if row.get(field):
                    artifacts.append(dict(path=row[field], role=role, predictor='boltz', is_hit=None,
                                          metrics=row.get('metrics', {}) if field == 'checked_structure' else {}))
            group['variants'].append(dict(id=row['id'], cycle=row.get('cycle'), parent_id=row.get('parent'),
                                          sequence=row.get('sequence'), is_hit=None, artifacts=artifacts))
        result = dict(organization='motif root -> designer/search arm -> cycle/proposal -> guided and untemplated artifacts',
                      groups=list(grouped.values())[:limit], truncated=len(grouped)>limit,
                      note='Beta search feedback only; untemplated Boltz is not a different-family check. No independent hit verdict is inferred.')
    elif workflow == "iterative_batch":
        result = _iterative_batch_overview(root, limit, framework_id, design_engine, hit_only)
    elif framework_id is not None or design_engine is not None:
        raise StudioError("Framework/engine filters require an iterative batch run_id.")
    elif workflow == "nise":
        result = _nise_overview(root, limit)
    elif workflow == "iterative":
        result = _iterative_overview(root, limit, hit_only)
    elif workflow == "rfd4":
        grouped = {}
        config = load_json(root / 'rfd4_config.json')
        from .ligand_geometry import apply as geometry_verdict
        for raw in _rfd4_rows(root):
            row=geometry_verdict(root,raw,raw.get('structure'))
            sequence = row.get('sequence')
            chains = row.get('sequences', {})
            if not sequence and len(chains) == 1: sequence = next(iter(chains.values()))
            if not sequence and config.get('target_sequence'):
                binders = [v for v in chains.values() if v != config['target_sequence']]
                if len(binders) == 1: sequence = binders[0]
            if not sequence: sequence = chains.get(config.get('settings', {}).get('binder_chain'))
            metrics = {} if row.get('oracle_structure') else {k:row[k] for k in ("ipsae_min", "score") if k in row}
            own_metrics = row.get('design_metrics', {}) if row.get('oracle_structure') else row.get('metrics', {})
            metrics.update({k:v for k,v in own_metrics.items() if type(v) in (int,float)})
            confidence = row.get('confidence')
            if confidence:
                path = Path(confidence).resolve()
                if root.resolve() in path.parents and path.is_file():
                    document = load_json(path)
                    metrics.update({k:v for k,v in document.items() if k in
                        {'ptm', 'iptm', 'complex_plddt', 'chain_plddt', 'ligand_plddt', 'ipsae_min', 'confidence_score', 'pbind', 'affinity_probability_binary'}})
            # Report only the saved gate verdict; never infer a hit from a score.
            verdict = row.get('hit_filter_passed')
            if type(verdict) is not bool: verdict = None
            gate = {key: row[key] for key in ('hit_filter_passed', 'hit_filter_failures',
                    'hit_filter_cutoffs', 'hit_filter_scope') if key in row}
            if hit_only and verdict is not True: continue
            artifacts = [dict(role=(row.get('assessment_mode')+'_motif_assessment') if row.get('assessment_mode') else "design", path=row["structure"], predictor=row.get('engine'), selection_metric=row.get('selection_metric', config.get('settings',{}).get('selection_metric')),
                              scaffold_id=row.get('scaffold_id'),
                              confidence_json=_run_artifact_reference(root,confidence) if confidence else None, metrics=metrics, is_hit=verdict, **gate)]
            if row.get('assembly_audit'):
                artifacts[0]['assembly_audit']=row['assembly_audit']
                structure=Path(row['structure'])
                for relative,role in [(structure.with_suffix('.atom_map.json'),'ligand_atom_mapping'),(structure.parent/'assembly_audit.json','complete_assembly_audit')]:
                    if (root/relative).is_file():artifacts.append(dict(role=role,path=relative.as_posix(),is_hit=None))
            if row.get('oracle_structure'):
                artifacts.append(dict(role='selection_oracle', path=row['oracle_structure'],
                    predictor=row.get('oracle_engine') or config.get('settings', {}).get('predictor'),
                    metrics=row.get('metrics', {}), is_hit=None))
            group = grouped.setdefault(row["family"], dict(id=row["family"], title=row["family"], is_hit=None, variants=[]))
            group["variants"].append(dict(id=row["id"], parent_id=row.get("parent_id"), cycle=row.get("cycle"), sequence=sequence, is_hit=verdict,
                artifacts=artifacts, **gate))
            group["is_hit"] = _verdict([variant["is_hit"] for variant in group["variants"]])
        result = dict(organization="family -> search generation/proposal -> structure and feedback", groups=list(grouped.values())[:limit],
                      truncated=len(grouped)>limit, note="All proposals are retained. Saved hit gates describe design feedback, not independent validation. No unsaved hit verdict is inferred.")
    elif workflow == "rfdiffusion3":
        result = _rfd3_overview(root, limit)
    else:
        grouped = {}
        for row in live_records(root):
            group = grouped.setdefault(row['job'], dict(id=row['job'], title=row['job'], is_hit=None, variants=[]))
            group['variants'].append(dict(id=row['predictor'] + '|' + row['sample'], is_hit=None,
                artifacts=[dict(role='prediction', path=row['structure_path'], predictor=row['predictor'],
                                confidence_json=row['confidence_json'], metrics=row['metrics'], is_hit=None)]))
        result = {"organization": "input → engine/sample → structure and confidence",
                  "groups": list(grouped.values())[:limit], "truncated": len(grouped) > limit,
                  "note": "Native completion receipts show finished structures before the input batch completes. Older runs without receipts remain available through results_query."}
    groups = result["groups"]
    live = [] if hit_only else live_records(root)
    if hit_only:
        groups = [group for group in groups if group.get("is_hit") is True]
    return {
        "run_id": run_id,
        "workflow": workflow,
        **result,
        "groups": groups,
        "live_structures": live[:max(1, min(limit, 500))],
        "live_structure_count": len(live),
        "truncated": result.get("truncated", len(groups) >= limit),
        "next_step": (
            "Use results_query with one of run_status.result_files for raw rows and score distributions. "
            "Treat derivative/cycle verdicts as authoritative; never promote a parent merely because one artifact looks plausible."
        ),
    }


def _workflow_guide(workflow: str) -> Dict[str, Any]:
    """Return client-neutral operating guidance for the typed Studio tools.

    This deliberately lives in the MCP server rather than only in a Codex or
    Claude skill: desktop clients receive the same scientific routing rules.
    """
    if workflow == "nise":
        return {"folding_options": "folding_engine defaults to boltz. ESMFold2 Fast/Full/600M MLX require scoring_mode=screening and resident_workers=0. Complete sequences use unrestrained sequence-only folding with the same postfold geometry filters; initial Protein Hunter X generation stays Boltz. No ESMFold2 affinity or pocket guidance. Optional final_predictors provide independent refolds without changing optimisation. Fast/Full/600M are one family.", "workflow": "nise", "tool": "nise_plan", "designer": "lasermpnn", "predictor": "boltz",
                "objective": "ligand_pLDDT/100 + affinity_probability_binary; missing affinity fails",
                "order": ["system_detect", "nise_plan", "job_start with plan digest", "job_status", "results_overview", "results_query"],
                "scope": "Small molecules only. Apo preorganisation is an optional final shortlist analysis.",
                "geometry": "Optional exposure_mode=biotin-carboxamide-v1 for verified free biotin: accept open/restricted exits, reject unresolved/blocked, no rotation rescue. Shared repeated checks after folding and self-consistency, before Boltz affinity; NESSO cannot check coordinates. Terminal acid oxygen SASA is replaced; other atom requirements remain. Bounded CPU workers with immutable per-structure geometry receipts.",
                "initial_restart": "nise_plan restart_from accepts a source NISE directory name in the same project. Audits and copies matching Protein Hunter cycle00 predictions into a new immutable plan, recalculating selection; source run and old decisions remain unchanged.",
                "stages": {"initial_backbones": ["backbone_method", "rfd3_num_bins", "rfd3_conditioning", "num_starts", "binder_min_len", "binder_max_len", "phase0_refine_cycles", "phase0_seqs1", "phase0_gate_seqs", "phase0_seqs2", "early_score_gate", "phase0_sc_ca", "phase0_nesso_screen", "phase0_nesso_refine_top_k", "phase0_nesso_expand_top_k"],
                           "optimization": ["trajectories", "first_cycle_seqs", "partial_noising", "noise_radius", "noise_percent", "noise_predictions", "noise_mpnn_seqs", "noise_advance", "nise_seqs", "beam", "max_cycles", "patience", "nesso_screen", "nesso_top_k", "nise_sc_ca", "nise_sc_lig", "nise_ligand_sc_from_cycle", "adaptive_proposals", "initial_proposals", "min_improvement", "selective_affinity", "affinity_batch_size"]},
                "generation_conditioning": "Optional rfd3_conditioning object replaces inherited RFD3 labels: hotspot_atoms, buried_atoms, partially_buried_atoms, exposed_atoms, hbond_donor_atoms, hbond_acceptor_atoms. These guide generation only, independent of NISE acceptance filters; explicit biotin terminal exposure is preserved. Require the verified shared atom signature and disjoint RASA sets. Null preserves old requests.",
                "initial_generator": "Choose protein-hunter (default X-token hallucination) or rfdiffusion3 (experimental). Total starts default to 1,000. RFdiffusion3 shares starts across length groups, then uses the same NISE funnel; it never substitutes hallucination on failure.",
                "advancement": "first_cycle_seqs defaults to 64 from each starting seed; later cycles use nise_seqs=32 per parent and beam=3 (up to 96). Optional partial_noising reduces ordinary sampling to the best beam - noise_advance current parents (default two) and uses one branch from the best current parent from cycle 2: 32 masked Boltz folds, select the best passing backbone, 32 MPNN repairs, optional NESSO shortlist, then Boltz scoring. Reserve noise_advance=1 places, keep two normal places; failed branch places stay empty. Mask within 6 Angstrom heavy-atom distance at 25%, experimental. This changes sequence identity, not coordinates; masked scores cannot become finalists. With no screening, default noising uses 64 normal + 32 masked + 32 repair = 128 later folds. Legacy saved requests retain one sampling count. Optional adaptive rounds double from initial_proposals to this cap without replacing parents. NESSO shortlists each new round, pooling folded results. No rollback or rescue.",
                "search_policy": "New requests: 0.80 first-refinement Boltz gate, selective affinity, 30 optimization cycles, four-cycle patience, 8 seeds and beam 3. Adaptive proposals are experimental and off by default. Selective affinity evaluates geometry first, omits the head at cycle00/gate, and bounds P(bind) by 1 for exact selection among folded candidates. Biotin retrospective savings are not Studio benchmarks.",
                "screening_engine": "nesso (default) or psichic; both experimental. PSICHIC ranks 1 - predicted_nonbinder, supports complete sequences up to 700 residues, GPU ESM batch8 + CPU graph16. It has no placement-confidence term. All four original outputs are saved. Existing nesso_screen/phase0_nesso_screen switches and shortlist budgets apply to the selected engine. scoring_mode=boltz (default) retains Boltz final selection; scoring_mode=screening uses the chosen scorer for all scored advancement and patience, with Boltz structure/geometry only and no affinity head. Objective mode requires both screening switches, selective_affinity=true (geometry-first execution), policy3 and partial_noising=false. nesso_early_score_gate (0–2) and psichic_early_score_gate (0–1) default to 0.4 and 0.2 respectively (0 disables); never reuse Boltz early_score_gate for these objectives.",
                "nesso": "Independent optional initial and optimization screens. Initial refinement folds phase0_nesso_refine_top_k per lineage (default 1); the gate remains unscreened; expansion scores all derivatives, selects max one per original lineage and folds phase0_nesso_expand_top_k total (default 20). Boltz performs all atom/structural checks; final ranking uses the objective selected by scoring_mode. NESSO exposes no ligand pLDDT. nesso_top_k is a per-trajectory shortlist, pooled across that trajectory's parents. Rank by NESSO P(bind) + (1 - entropy_crop_pl), with deterministic name ties. Require finite pocket-cropped protein-ligand entropy in (0.000001, 1]; reject invalid placements before shortlist caps. Full entropy is diagnostic only. All scores and rejections are saved; no fallback. Accuracy for designed binders is unvalidated.",
                "scheduling": "One exclusive GPU owner. resident_workers=0 preserves legacy scheduling. With scheduler=resident, explicitly choose 1 or 2 resident_workers for stage-directory batches. RFD3 generation finishes before the Boltz pool starts. Two-worker benefit was measured on M4 Max 64 GB (Lab Book 0179/0182), not a universal default.",
                "resume": "Replay audited sequence/prediction operations from Phase 0; never resample completed sequences.",
                "smoke": "Use a bounded trial before a large campaign. Keep raw outputs and record validation in both Lab Books."}
    common = {
        "execution_contract": [
            "Call system_detect; never infer installation state from tool availability.",
            "Create a workflow plan and review its normalized_request and command_preview.",
            "Start only with the returned plan_id and plan_sha256.",
            "Use job_wait/job_status; on failure read message, error, and pipeline_log_tail before changing any setting.",
            "Use runs_list and run_status, then results_overview before results_query. The overview preserves scientific parentage; the query exposes raw tables and distributions.",
            "Never request arbitrary filesystem access for a managed run. Artifact paths returned by results_overview are verified relative to that run.",
        ],
        "long_campaign_rule": (
            "For a new target/settings combination, complete a 1-5 backbone end-to-end smoke run "
            "before starting more than 10 backbones. Keep the scientific settings and predictors identical."
        ),
    }
    guides = {
        "motif_beta": {
            "tool": "motif_beta_plan", "catalog": "motif_beta_catalog",
            "scope": "Pinned AME-41 benchmark motifs, fixed ligand chemistry, 1–5 roots. General custom motif import is not implemented.",
            "stages": "prepare (files only), backbones (RFD3), cycles (Boltz guided proposals plus separate untemplated ranking checks).",
            "templates": "Explicit residue-position maps; rfd3-root or original benchmark-residues geometry. Templates guide geometry; they do not lock atoms. Protenix/IntelliFold features are CPU-qualified only; automatic cycles reject these engines.",
            "qualification": "CPU input/features and a one-root KSI technical pilot passed: both designers, one fixed cycle, four guided/untemplated Boltz predictions, real cancellation/replay (Lab Book 0579, Validation 0259). Other cases/policies and independent final assessment remain unqualified. No enzyme activity or yield claim.",
            "memory": "Inference obeys the existing memory policy; an explicit recorded override may be necessary for uncalibrated workloads.",
        },
        "rfd3_protein_binder": {
            "tool": "rfd3_denovo_plan",
            "defaults": {
                "sequence_model": "solublempnn",
                "extra_predictors": ["boltz"],
                "binding_site_mode": "surface_scan",
                "run_apo": True,
                "hit_filters": {
                    "minimum_iptm": 0.50,
                    "minimum_ipsae_min": 0.50,
                    "maximum_complex_rmsd": 2.5,
                    "minimum_binder_plddt": 0.80,
                    "maximum_binder_rmsd": 2.0,
                },
            },
            "rules": [
                "Use SolubleMPNN by default for soluble protein-protein binders. ProteinMPNN is an explicit alternative.",
                "Never use LASErMPNN or LigandMPNN for a protein target; those are small-molecule-interface models.",
                "Omit contig. Studio derives the canonical binder-first contig from lengths and the selected target chains.",
                "Use target_inspect before planning. Its exposure labels are coarse candidates, not proof of a coherent epitope.",
                "Choose one placement mode: surface_scan (default, no known site), surface_patch (broad region, no hotspot conditioning), targeted_epitope (reviewed hotspot residues), or manual (expert XYZ).",
                "Never use the fixed protein centre of mass as a no-hotspot fallback. surface_scan computes several solvent-accessible outward ORIs and divides the requested designs across them.",
                "Generate sequences for every requested backbone and independently predict every candidate before ranking. Do not prefilter by RFD3 internal scores.",
                "Do not rank on iPTM alone: report the saved iPTM, ipSAE(min), target-aligned complex RMSD, binder-only pLDDT, and binder-only RMSD gates.",
                "Review results as backbone -> MPNN derivative -> complex and binder-alone validation. The saved hit verdict belongs to the derivative; a generated backbone alone is never a validated hit.",
            ],
        },
        "rfd3_partial_diffusion": {
            "tool": "rfd3_partial_diffusion_plan",
            "defaults": {"partial_t": 2.0, "sequence_model": "solublempnn", "run_apo": True},
            "rules": [
                "partial_t is coordinate-noise scale in Angstroms, not a timestep count.",
                "The target chains are fixed; the source binder chain is diffused and must be distinct.",
                "Preserve the binder sequence for structural refinement unless redesign is explicitly requested.",
                "Do not inject de-novo origin/hotspot overrides; retain the diffused-region COM behavior.",
                "Review the source backbone and each sequence derivative together with target-aligned complex recovery and binder-alone recovery; do not interpret those predictions as unrelated designs.",
            ],
        },
        "rfd3_motif_scaffolding": {
            "tool": "rfd3_motif_scaffolding_plan",
            "defaults": {"sequence_model": "solublempnn", "run_apo": True, "maximum_motif_rmsd": 1.0},
            "rules": [
                "Provide an explicit non-empty atom selection for every motif residue; never rely on all-atom defaults.",
                "Fix the minimum functional and orientation-defining atoms needed for the chemistry.",
                "Use the recorded source-to-design motif mapping; never assume an unindexed motif kept its residue number.",
                "Reject virtual side-chain atoms and malformed local geometry before downstream ranking.",
                "Score motif recovery only from the recorded functional atoms and mapping. Keep generator insertion RMSD distinct from independently predicted motif RMSD.",
            ],
        },
        "prediction": {
            "tool": "prediction_plan",
            "rules": [
                "Use an explicit MSA policy for every protein chain.",
                "A de-novo binder uses msa=empty; a natural target normally uses msa=auto unless the user supplies a validated alignment.",
                "Use all requested predictors and keep predictor-specific scores distinct in results.",
            ],
        },
        "iterative_design": {
            "tool": "iterative_design_plan",
            "defaults": {"target_template_mode": "guide"},
            "rules": [
                "Separate Protein Hunter stages: --initialization-method hallucination with --initialization-predictor, or rfd3 with --initialization-target for protein targets. --predictor selects cycles 01 onward, including ESMFold2 Fast/Full; ESMFold2 Full supports CDR-only X-token cycle 00 with a fixed nanobody framework and masked scaffold MSA; Fast and whole-chain ESMFold2 initialization remain unsupported. RFdiffusion3 starts support de novo binders, not fixed nanobody frameworks. Generation guidance is scoped to its stage; ESMFold2 refinement is unrestrained. Both stages checkpoint under one GPU lease.",
                "Use the MCP plan rather than assembling the runner command; Studio injects the measured resident/cycle-wave scheduler.",
                "Require target MSAs when target protein chains are present, and use an orthogonal predictor for final checking when requested. Unconditioned monomer initialization has no target MSA.",
                "When the user supplies a trusted target PDB/CIF, pass it as target_template_path. Guide mode works with Boltz-2, Protenix v2, and IntelliFold v2 Flash/full. Do not request strong coordinate restraint; it is disabled after Apple-GPU acceptance failures.",
                "The target template applies only to target chains during design cycles. Never template binder A or independent complex/binder-alone validation folds.",
                "Secondary-structure control is initialization-only helix kill: --negative-helix-constant accepts a finite strength from 0 to 1, with 0 disabled. Later MPNN cycles use normal sampling. Beta, mixed, sustained, loop-kill and inspection controls are retired.",
                "Nanobody GUI budgets explicitly choose a total across frameworks, the same count per framework, or custom allocations. Saved child numDesigns/--num-runs is the independent trajectory count, not the number of cycle outputs. Eight frameworks at 100 each means 800 trajectories per engine; five cycles means 4000 optimized outputs plus 800 starts.",
                "runs_list includes iterative_batch parents. Use results_overview on that parent with optional framework_id/design_engine filters; read each group artifact_run_id when resolving artifacts, and query campaign_run_id for its raw tables. Earlier framework outputs remain part of the batch.",
                "Review results as run -> ordered cycles. Each cycle keeps its design structure, independent complex reprediction, binder-alone fold, scores, and saved filter verdict together.",
                "The GUI trajectory contains only cycle design-stage structures, ordered from cycle 00, and rigidly aligns later frames to matching target-chain C-alpha atoms (chains B onward). Do not mix validation folds into that optimization trajectory.",
            ],
        },
    }
    guides['rfd4'] = dict(tool='rfd4_plan', defaults=dict(task='monomer', count=1, search='native', optimized_kernels=True), rules=[
        'Use the typed RFD4 plan and job_start. The native and preprocessing runtimes are pinned and checked in separate processes.',
        'For protein binders use SolubleMPNN by default and omit contig. An explicit target chain and optional source-numbered hotspots define conditioning.',
        'Monomers, protein/ligand conditioning, motifs/nanobodies, partial diffusion and inverse folding use the released Diffusers configuration.',
        'Motif scaffolding accepts a typed motif object: explicit native chain/residue/atom selections, absolute or relative coordinates, sequence identity, indexed/unindexed groups and prefix/linker/suffix bounds. Inspect with rfd4_cli inspect-motif; source_sha256 binds the inspected structure. Predict sequences with target_prepare_plan first. Guided motifs use one protein chain; multi-chain/non-protein motifs use native annotated CIFs.',
        'Motif partner_chains and ligand_ids retain explicitly selected source-complex partners in the motif coordinate frame. Provided protein sequences must first be jointly predicted with the motif-bearing chain; an isolated sequence supplies no docking pose. motif_assessment selects final apo/holo predictions and optional rmsd_max/placement_rmsd_max in angstrom. All requested gates and modes must pass; missing atoms fail, no cutoff remains unclassified. These are untemplated checks using native residue insertion provenance, not experimental validation.',
        'Fixed, iterative, greedy and beam sequence searches are distinct from native during-diffusion rollout search. Preserve exact parent IDs and every evaluated candidate.',
        'For downstream sequence search, use abmpnn or antifold for CDR-only nanobody sampling, and lasermpnn or ligandmpnn for small-molecule binders. LigandMPNN reads the ligand HETATM coordinates from the parent PDB and supports custom omit_amino_acids.',
        'A campaign above ten families first completes one end-to-end family. Failed or changed receipts stop resumption.',
        'Protein search requires an explicit target MSA policy; Fast is sequence-only. Search scores are optimization feedback, not independent validation.',
        'Optional length_plan distributes count across minimum/maximum integer lengths; counts may specify exact allocations summing to count. Imported starts and native rollout search retain fixed lengths.',
        'All eight catalogue scaffold_id values load their CDR ranges when omitted; overrides are explicit one-based inclusive nanobody positions. The 3EAK boundaries are alignment-derived. Required scaffold MSAs never silently fall back.',
        'Protein/nanobody refinement supports the installed ESMFold2 Full/Fast/600M, Boltz, IntelliFold Flash/Full, Protenix v2/Mini/Constraint and OpenFold-3 profiles. Ligand sequence search supports Boltz and ESMFold2 Full/Fast/600M confidence objectives; P(bind) and native ligand rollouts require Boltz. Never substitute a missing engine.',
        'Optional selection_metric chooses the scalar objective for sequence or native rollout search. Protein defaults to ipsae_min; ligand defaults to pbind_ligand_plddt. Missing requested scores stop selection. Preserve raw metrics and objective identity.',
        'Optional scaffold_weights allocate starting families across catalogue frameworks with separate CDRs and MSAs. ligand_conformers allocate checked SDF shapes; ligand_atom_conditions use inspected canonical names mapped to native atom identities. Multi-framework/conformer allocation excludes native rollout search.',
        'Shared backbone routes have end-to-end GPU qualification in Lab Book 0743. Motif input wiring and standard/optimized output equivalence are qualified in Lab Book 0757; motif geometry adherence and functional efficacy are separate, and these acceptance examples are not validated motifs. Do not describe interface changes as measured scientific improvements.',
        'Optional hit_filters use ipsae_min, iptm and complex_plddt (mean complex pLDDT) on a 0-1 scale, combined with AND. Missing or nonfinite metrics fail; every proposal remains saved. Search-filter verdicts are not independent validation.',
        'Prepare sequence targets with target_prepare_plan before design. Mixed protein-ligand targets retain all non-water ligand instances through generation and prediction; inspect target_ligands.json, complete assembly atom maps and assembly_audit/hit_filter_passed. Protein inverse folders remain protein-backbone models; ipSAE is not ligand affinity. Covalently linked ligands and nucleic acids need a separate workflow.',
        'Optimized Metal kernels are on by default for new requests; set optimized_kernels=false to opt out. Normal generation does not run extra standard-reference designs; exact equivalence is tested in developer validation. Output-integrity and resume checks remain enabled.',
        'RFD4 memory estimates are unqualified; the explicit memory override is recorded when selected.'
    ])
    if workflow not in guides:
        raise StudioError(f"Unknown workflow guide: {workflow}")
    return {"workflow": workflow, **common, **guides[workflow],
            "esmfold2": "Experimental esmfold2-fast-mlx / esmfold2-full-mlx support complete-sequence protein and SMILES-ligand prediction. Fast has no MSA encoder; Full uses the requested MSA. No template/pocket guidance or affinity head. Full supports validated fixed-framework CDR-only X-token initialization; Fast and whole-chain X-token generation remain unsupported. Available for independent completed-sequence checks and Protein Hunter refinement after an explicit separate initialization stage. Portable runtime on Apple silicon/macOS 26.2+, separate pinned weights; no external installs. Credits: Fausto Milletari and contributors' MLX port, Biohub ESMFold2/ESMC and Apple MLX. docs/ESMFOLD2.md records measured Fast/Full comparisons and limits.",
            "esmfold2_600_beta": "ESMFold2Fast-600M (esmfold2-600-mlx): separate pinned Synthyra model/encoder/adapted confidence head. App/CLI/MCP complete protein and SMILES-complex prediction, target preparation, RFD3 checks, protein/nanobody RFD4 sequence search, completed-sequence iterative refinement, NISE sequence-objective folding/final checks. No X-token initialization, templates or affinity head. Sequence-only; skip auto MSA, never silently consume an imported MSA. Same family as Fast/Full. Install esmfold2_600 without ESMC-6B. Defaults chunk_size=0, cache_limit_mib=512; low-memory preset 32/512 is not a total RAM cap. Memory admission remains uncalibrated and needs a recorded override. Lab0581/0582/0586, Validation0261/0262/0263 record bounded tests; no physical 16GB or general accuracy qualification."}


def workflow_guide(workflow: str) -> Dict[str, Any]:
    guide = _workflow_guide(workflow)
    guide['evidence_reference'] = 'iprotein://skills/studio/evidence'
    guide['evidence_policy'] = 'Read the dated evidence reference before recommending methods. User-selected workflow presets are not comparative efficacy results; verify current run data with results_overview before citing it.'
    guide['composition'] = 'pipeline_catalog exposes supported v2 route schemas; pipeline_recipe_plan binds complete parameters through this planner, then job_start executes its immutable plan.'
    if workflow == 'iterative_design':
        guide['batch_tool'] = 'iterative_batch_plan: explicit engines, equal per-engine trajectory totals and scaffold-specific templates/CDR ranges; shared scheduling and resumable child receipts.'
        guide['ligand_verification'] = 'Optional ligand_verification exposes the native NESSO/PSICHIC shortlist and chosen verifier; the input template must contain exactly one explicit SMILES ligand.'
    from .prediction_settings import normalize
    guide['prediction_settings'] = {
        'defaults': normalize(),
        'override': 'prediction_settings[engine] with msa_depth, diffusion_steps and recycles; iterative CLI uses --prediction-settings-json.',
        'scope': 'Prediction only; RFdiffusion generation, guidance, affinity and sample counts retain separate controls. MSA depth includes query; 0 preserves supplied rows. ESMFold2 Fast and 600M remain sequence-only. Saved jobs retain their frozen runtime and settings.',
        'evidence': 'Lab Book 0234; reduced settings can change outputs and are not universal accuracy guarantees.'}
    return guide


def read_resource(uri: str) -> Dict[str, Any]:
    if uri == "iprotein://capabilities":
        return {"server_profiles": ["read", "run", "admin"], "workflows": ["prediction", "iterative_design", "iterative_batch", "nise", "rfd3_de_novo", "rfd3_partial_diffusion", "rfd3_motif_scaffolding", "rfd4", "motif_beta"], "transport": "stdio", "pipeline_catalog": "pipeline_catalog", "candidate_exports": True, "retrospective_results": "results_review", "backbone_progression": "results_backbone_progression", "structure_compare": "results_structure_compare", "spatial_review": "results_spatial_plan", "viewer_scripts": "viewer_script_export", "memory_estimates": "memory_estimate", "optional_discovery": "RCSB MCP (separate installation)", "operating_skill": "iprotein://skills/studio"}
    if uri == "iprotein://engines":
        return detect_engines()
    if uri == "iprotein://projects":
        return {"projects": list_projects()}
    prefix = "iprotein://runs/"
    if uri.startswith(prefix):
        remainder = uri[len(prefix) :]
        for suffix in ("/status", "/manifest", "/overview", "/metrics", "/artifacts"):
            if remainder.endswith(suffix):
                run_id = remainder[: -len(suffix)]
                if suffix == "/status":
                    return run_status(run_id)
                if suffix == "/overview":
                    return results_overview(run_id, False, 100)
                if suffix == "/metrics":
                    return query_results(run_id, None, None, False, 200)
                path = resolve_run(run_id)
                if suffix == "/manifest":
                    documents = {}
                    for relative in ("studio_run.json", "prediction_config.json", "config/studio_request.json", "config/campaign.json", "campaign_progress.json", "run_summary.json"):
                        candidate = path / relative
                        if candidate.is_file():
                            documents[relative] = load_json(candidate)
                    return {"run_id": run_id, "documents": documents}
                artifacts = []
                for candidate in path.rglob("*"):
                    if candidate.is_file() and candidate.stat().st_size <= 2_000_000_000:
                        artifacts.append({"path": candidate.relative_to(path).as_posix(), "bytes": candidate.stat().st_size})
                        if len(artifacts) >= 500:
                            break
                return {"run_id": run_id, "artifacts": artifacts, "truncated": len(artifacts) >= 500}
    raise StudioError(f"Unknown iProteinStudio resource URI: {uri}")
