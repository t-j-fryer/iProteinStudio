"""Terminal conveniences over the existing Studio plans, queue and review APIs."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import zipfile

from . import broker, catalog
from .common import StudioError, agent_root, project_root, runtime_root, tail_text
from .plans import INSTALL_COMPONENTS, PREDICTORS, MemoryAdmissionError, admin_plan

HELP = """Installation
  setup                 Check the staged installation and show next steps
  engines               List or install scientific engines
  doctor                Machine-readable installation diagnostics

Workflows
  predict               Prepare a prediction from FASTA or a JSON request
  design                Prepare a minibinder, nanobody, ligand or motif request
  optimise              Prepare refinement of an existing design
  config new            Generate an editable request
  schema                Inspect the deployed schema for one command or tool

Jobs and results
  jobs --table          List active and recent jobs
  watch                 Follow a job independently of its worker
  wait --until-complete Wait for a terminal state
  results               View a summary, ranked rows or CSV
  export                Save a review or selected structures as a ZIP
  resume                Resume an interrupted job

Automation
  project-create, projects, runs, status, job-status, job-log, cancel
  plan-*, start, tools, call, recipe-inspect, guide, review-results

Use studioctl COMMAND --help for options and examples.
"""

DESIGN_TASKS = {"minibinder": "protein", "nanobody": "nanobody", "ligand": "ligand", "motif": "motif"}
PLANNERS = {
    "rfd4": "rfd4_plan", "rfd3-denovo": "rfd3_denovo_plan", "rfd3-partial": "rfd3_partial_diffusion_plan",
    "rfd3-motif": "rfd3_motif_scaffolding_plan", "protein-hunter": "iterative_design_plan",
    "nise": "nise_plan", "motif-beta": "motif_beta_plan", "recipe": "pipeline_recipe_plan",
}
MODEL_ALIASES = {"esmfold2-full": "esmfold2-full-mlx", "esmfold2-fast": "esmfold2-fast-mlx",
                 "esmfold2-600": "esmfold2-600-mlx", "openfold-3": "openfold-3-mlx"}
DETECTION_IDS = {"openfold-3": "openfold3"}


def add_submission_options(parser):
    parser.add_argument("--preview", action="store_true", help="Prepare and review the exact plan without queueing it")
    parser.add_argument("--yes", action="store_true", help="Approve submission without a prompt")
    parser.add_argument("--allow-memory-override", action="store_true",
                        help="Explicitly approve a per-job memory override when used with --yes")
    parser.add_argument("--json", action="store_true", help="Write structured output to stdout")


def add_commands(sub):
    setup = sub.add_parser("setup", description="Check an installed CLI. Bootstrap from source with bash install.sh --stage-only.")
    setup.add_argument("--json", action="store_true", help="Write detection results as JSON")
    engines = sub.add_parser("engines", description="Manage optional engines using Studio's existing installer.")
    operations = engines.add_subparsers(dest="engine_action", metavar="{list,install}")
    listing = operations.add_parser("list", help="Show detected components and their status")
    listing.add_argument("--json", action="store_true", help="Write the detection payload as JSON")
    install = operations.add_parser("install", help="Queue a verified installer operation")
    install.add_argument("components", nargs="+", choices=sorted(INSTALL_COMPONENTS), help="One or more managed components")
    install.add_argument("--preview", action="store_true", help="Show the installer plan without starting it")
    install.add_argument("--yes", action="store_true", help="Approve downloads and installation")
    install.add_argument("--json", action="store_true", help="Write structured output to stdout")
    schema = sub.add_parser("schema", description="Print the exact schema and description of a deployed tool.",
                            epilog="Example: studioctl schema predict")
    schema.add_argument("tool", help="MCP tool name, named JSON command or workflow alias")
    schema.add_argument("--profile", choices=("read", "run"), default="run", help="Tool profile (default: run)")
    predict = sub.add_parser("predict", formatter_class=argparse.ArgumentDefaultsHelpFormatter,
                             description="Prepare one monomer per FASTA record. Use JSON for complexes or advanced settings.",
                             epilog="Example: studioctl predict target.fasta --model boltz --preview")
    predict.add_argument("fasta", nargs="?", help="Protein FASTA file")
    predict.add_argument("--config", help="Existing prediction JSON request or executable recipe")
    predict.add_argument("--project", help="Project for FASTA inputs (default: default)")
    predict.add_argument("--model", choices=sorted(PREDICTORS | MODEL_ALIASES.keys()),
                         help="Predictor for FASTA inputs (default: boltz)")
    predict.add_argument("--msa", choices=("empty", "auto"), help="Alignment for FASTA inputs (default: empty)")
    add_submission_options(predict)
    for name in ("design", "optimise"):
        parser = sub.add_parser(name, description="Review and submit a saved request through its existing Studio planner.",
                                epilog=("Example: studioctl design minibinder --config campaign.json --preview"
                                        if name == "design" else "Example: studioctl optimise --config campaign.json --preview"))
        if name == "design":
            parser.add_argument("intention", choices=tuple(DESIGN_TASKS), help="Design goal")
        parser.add_argument("--config", required=True, help="JSON request or executable recipe, or - for stdin")
        parser.add_argument("--planner", choices=tuple(PLANNERS), default="rfd4", help="Request contract (default: rfd4)")
        parser.add_argument("--recipe", help="App-exported RFD4 settings-only recipe to apply to the supplied inputs")
        add_submission_options(parser)
    config = sub.add_parser("config", description="Generate a JSON starting point for an editable request.")
    actions = config.add_subparsers(dest="config_action", required=True)
    new = actions.add_parser("new", help="Write a draft request to stdout")
    new.add_argument("intention", choices=(*DESIGN_TASKS, "optimise"))
    watch = sub.add_parser("watch", description="Follow job state, completed work and recorded telemetry. Ctrl+C only closes the monitor.")
    watch.add_argument("job_id")
    watch.add_argument("--timeout", type=positive_int, help="Maximum time in seconds (default: no deadline)")
    export = sub.add_parser("export", description="Save an exact retrospective review or candidate archive.")
    add_review_options(export)
    export.add_argument("--output", type=Path, required=True, help="New ZIP path")
    export.add_argument("--include-structures", type=page_limit, metavar="N",
                        help="Export the first N ranked candidates, with available structures and sequences (1–100)")
    export.add_argument("--json", action="store_true", help="Write export receipt as JSON")


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def page_limit(value):
    number = positive_int(value)
    if number > 100:
        raise argparse.ArgumentTypeError("must be between 1 and 100")
    return number


def add_review_options(parser, legacy=False):
    parser.add_argument("run_id", help="Managed run ID from studioctl runs")
    parser.add_argument("--metric", help=("Metric to summarize in the bounded legacy query, or to rank by in review mode"
                                         if legacy else "Metric to rank by (default: run's default score)"))
    parser.add_argument("--hit-only", action="store_true", help="Use saved hit verdicts")
    parser.add_argument("--ascending", action="store_true", help="Rank lowest scores first in review mode")
    parser.add_argument("--max-per-family", type=positive_int, help="Keep at most N ranked candidates per starting family")
    parser.add_argument("--predictor", help="Restrict review to the indicated predictor")
    parser.add_argument("--role", help="Restrict review to the indicated assessment role")
    parser.add_argument("--rule", nargs=3, action="append", metavar=("METRIC", "COMPARISON", "THRESHOLD"),
                        help="Keep candidates passing a score rule, e.g. --rule ipsae_min '>=' 0.8. Repeat to require all rules.")


def table(headers, rows):
    rows = [tuple(str(value if value is not None else "—") for value in row) for row in rows]
    widths = [max(map(len, column)) for column in zip(headers, *rows)]
    for row in [headers, *rows]:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


def installed_engines(args, emit):
    result = catalog.detect_engines()
    if getattr(args, "json", False):
        emit(result)
        return
    print(f"Studio installation: {result['runtime_root']}")
    if not result["staged"]:
        print(result["message"])
        return
    if result.get("exit_code"):
        raise StudioError(f"Engine detection exited with status {result['exit_code']}. Run studioctl detect for details.")
    if args.command == "setup":
        print("Workflow assets are staged. Run studioctl engines list to check model availability.")
        print("Install only what you need with studioctl engines install COMPONENT.")
        return
    registry = json.loads((Path(__file__).resolve().parents[2] / "scripts/engine_registry.json").read_text())["engines"]
    rows = []
    for component, item in sorted(result["engines"].items()):
        engine = registry.get(component) or next((entry for entry in registry.values()
                     if entry["component"] == component.replace("_", "-")), {})
        state = {"ok": "Installed", "missing": "Not installed", "skipped": "Skipped"}.get(item["state"], item["state"])
        rows.append((component, state, engine.get("label") or component,
                     ", ".join(engine.get("capabilities", [])), item["detail"]))
    table(("Component", "Status", "Engine", "Function", "Detected details"), rows)


def object_request(value):
    if not isinstance(value, dict):
        raise StudioError("The request must be a JSON object.")
    return value


def new_config(intention):
    parameters = {"task": DESIGN_TASKS.get(intention, "protein")}
    if intention == "optimise":
        parameters.update(starting_structures=[], search="iterative")
    elif intention == "ligand":
        parameters["ligand_smiles"] = ""
    else:
        parameters["source"] = ""
    return {"project": "demo", "run_name": intention + "-preview", "request": parameters}


def prediction_request(args, read_request):
    if args.config:
        if args.fasta or any((args.model, args.project, args.msa)):
            raise StudioError("Choose a FASTA with CLI options or a complete --config request.")
        return object_request(read_request(args.config))
    if not args.fasta:
        raise StudioError("Supply a protein FASTA or --config REQUEST.json.")
    model = MODEL_ALIASES.get(args.model, args.model) or "boltz"
    component = model.removesuffix("-mlx")
    project = args.project or "default"
    jobs = []
    with Path(args.fasta).open(encoding="utf-8") as handle:
        parts = None
        for line in handle:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if len(jobs) == 10_000:
                    raise StudioError("A FASTA batch is limited to 10,000 records.")
                parts = []
                name = re.sub(r"[^A-Za-z0-9_.-]+", "_", line[1:].strip()).strip("_.-")[:60]
                jobs.append((name, parts))
            elif parts is None:
                raise StudioError("Expected a FASTA header before the first protein sequence.")
            else:
                parts.append(line)
    if not jobs:
        raise StudioError("No protein FASTA records were found.")
    detection = catalog.detect_engines()
    if not detection['staged'] or detection.get('exit_code'):
        raise StudioError("Studio could not detect the requested engine. Run studioctl setup and studioctl engines list.")
    installed = detection['engines'].get(DETECTION_IDS.get(component, component.replace('-', '_')), {})
    if installed.get('state') != 'ok':
        detail = installed.get('detail') or 'Engine was not detected.'
        raise StudioError(f"{model} is unavailable. {detail} Use studioctl engines install {component}.")
    project_root(project, create=True)
    msa = args.msa or "empty"
    names = set()
    folds = []
    for index, (name, parts) in enumerate(jobs, 1):
        base = name or f"fold-{index}"
        name, suffix = base, 1
        while name in names:
            suffix += 1
            name = f"{base}-{suffix}"
        names.add(name)
        folds.append({"name": name, "chains": [{"id": "A", "kind": "protein",
                      "sequence": "".join(parts), "msa": msa}]})
    return {"project": project, "request": {
        "predictors": [model], "offline_only": msa == "empty", "jobs": folds,
    }}


def submission_request(args, read_request):
    if args.command == "predict":
        tool, request = "prediction_plan", prediction_request(args, read_request)
    else:
        tool, request = PLANNERS[args.planner], object_request(read_request(args.config))
        if args.recipe:
            from .portable_recipe import inspect
            recipe = inspect(read_request(args.recipe))["recipe"]
            intention = {"ligand": "smallMolecule", "optimise": "optimize"}.get(
                getattr(args, "intention", "optimise"), getattr(args, "intention", "optimise"))
            if tool != "rfd4_plan" or recipe["route"] != "rfd4" or recipe["intention"] != intention:
                raise StudioError("This command needs an RFD4 app recipe for the selected intention.")
            inputs = object_request(request.get("request", {}))
            settings = recipe["settings"]
            merged = {**settings, **inputs}
            for key in settings.keys() & inputs.keys():
                if isinstance(settings[key], dict) and isinstance(inputs[key], dict):
                    merged[key] = {**settings[key], **inputs[key]}
            request = {**request, "request": merged}
    if request.get("schema_version") == 2 and "route" in request:
        policy = request.get("memory_policy")
        recipe = {k: v for k, v in request.items() if k != "memory_policy"}
        tool, request = "pipeline_recipe_plan", {"recipe": recipe}
        if policy is not None:
            request["memory_policy"] = policy
    elif isinstance(request.get("recipe"), dict):
        tool = "pipeline_recipe_plan"
    recipe = object_request(request.get("recipe")) if tool == "pipeline_recipe_plan" else None
    if args.command == "predict" and recipe and recipe.get("route") != "prediction":
        raise StudioError("Choose an executable prediction recipe for studioctl predict.")
    if recipe and args.command != "predict" and recipe.get("route") == "prediction":
        raise StudioError("Use studioctl predict for an executable prediction recipe.")
    if tool == "rfd4_plan" or (recipe and recipe.get("route") == "rfd4"):
        parameters = object_request(recipe.get("parameters")) if recipe else request
        options = object_request(parameters.get("request"))
        if args.command == "design":
            task = DESIGN_TASKS[args.intention]
            if options.get("task", "monomer" if recipe else task) != task:
                raise StudioError(f"The configured RFD4 task does not match {args.intention}.")
            if not recipe:
                request = {**request, "request": {**options, "task": task}}
        elif not options.get("starting_structures") and options.get("task") not in ("partial", "inverse"):
            raise StudioError("RFD4 optimisation requires starting_structures or a partial/inverse request.")
    return tool, request


def confirmation(prompt):
    # A default-no prompt always goes to stderr so JSON stdout stays parseable.
    print(prompt + " [y/N] ", end="", flush=True, file=sys.stderr)
    return sys.stdin.readline().strip().lower() in ("y", "yes")


def describe_plan(plan):
    request = plan["normalized_request"]
    config = request.get("config") or request.get("request") or {}
    print(f"Plan: {plan['kind']}  ·  Project: {plan['project']}", file=sys.stderr)
    for field, label in (("task", "Task"), ("search", "Search"), ("predictors", "Predictors"),
                         ("predictor", "Predictor"), ("num_seeds", "Seeds"),
                         ("diffusion_samples", "Diffusion samples"), ("count", "Families"),
                         ("length", "Length"), ("sequence_designer", "Sequence designer"),
                         ("selection_metric", "Selection metric"), ("cycles", "Cycles")):
        value = config.get(field, request.get(field))
        if value is not None:
            print(f"{label}: {', '.join(map(str, value)) if isinstance(value, list) else value}", file=sys.stderr)
    if config.get("jobs"):
        print(f"Prediction inputs: {len(config['jobs'])}  ·  Remote MSA: "
              f"{'enabled' if config['msa']['allow_server'] else 'disabled'}", file=sys.stderr)
    if request.get("prediction_budget"):
        print(f"Prediction budget: {json.dumps(request['prediction_budget'], sort_keys=True)}", file=sys.stderr)
    if plan["kind"] == "engine_install":
        print(f"Installer options: {' '.join(request['arguments'])}", file=sys.stderr)
    print(f"Saved plan: {agent_root() / 'plans' / (plan['id'] + '.json')}", file=sys.stderr)


def submit_plan(args, plan, emit, *, review=None, memory_refusal=None):
    from .submission import confirm
    override = plan["normalized_request"].get("memory_policy") == "override"
    describe_plan(plan)
    if review:
        print(review["message"], file=sys.stderr)
    if memory_refusal:
        print(f"Memory admission: {memory_refusal}", file=sys.stderr)
    if override:
        print("This plan needs explicit approval to override memory admission for this job.", file=sys.stderr)
    approved = False
    if not args.preview:
        if args.yes:
            if override and not args.allow_memory_override:
                raise StudioError("This plan uses a memory override. Review it with --preview, then use --yes --allow-memory-override to approve this job.")
            approved = True
        elif sys.stdin.isatty():
            question = ("Override memory admission and submit this job?" if override else
                        "Download and install the selected engines?" if args.command == "engines" else "Submit this job?")
            approved = confirmation(question)
    if approved:
        job = (confirm(review["plan_id"], review["plan_sha256"], review["report_sha256"])
               if review else broker.start_job(plan["id"], plan["sha256"]))
        if args.json:
            emit(job)
        else:
            print(f"{job['id']}  {job['status']}\nFollow with studioctl watch {job['id']}")
    elif args.json:
        emit({"submitted": False, "plan": plan, "memory_review": review, "memory_refusal": memory_refusal})
    else:
        print("Preview saved. No job submitted.")


def scientific_submission(args, server, read_request, emit):
    from .submission import prepare_memory_review
    tool, request = submission_request(args, read_request)
    client = server("run")
    refusal = None
    try:
        plan = client.tool_call(tool, request)
    except MemoryAdmissionError as exc:
        refusal = str(exc)
        plan = client.tool_call(tool, {**request, "memory_policy": "override"})
    review = prepare_memory_review(plan, include_prompt=False)
    if refusal is None and plan['normalized_request'].get('memory_policy') == 'override':
        refusal = (plan['normalized_request'].get('memory_admission') or {}).get('message')
    submit_plan(args, plan, emit, review=review, memory_refusal=refusal)


def progress_text(state):
    pieces = [state["id"], state["status"]]
    if state.get("stage") and state["stage"] != state["status"]:
        pieces.append(state["stage"])
    if state.get("message"):
        pieces.append(state["message"])
    output = state.get('active_output') or state.get('output_root')
    saved_progress = False
    if output:
        path = (Path(output) / 'progress.json').resolve()
        if path.is_relative_to(runtime_root()) and path.is_file():
            try:
                with path.open('rb') as handle:
                    progress = json.loads(handle.read(16_384))
            except (OSError, ValueError):
                progress = {}
            if isinstance(progress, dict) and type(progress.get('completed')) is int:
                saved_progress = True
                stage = progress.get('stage') or 'Work units'
                total = progress.get('total')
                suffix = f"/{total}" if type(total) is int else ' completed'
                pieces.append(f"{stage}: {progress['completed']}{suffix}")
    for line in reversed(state.get("pipeline_log_tail", [])):
        if not line.startswith("IPROTEINSTUDIO_PROGRESS|"):
            continue
        fields = dict(item.split("=", 1) for item in line.split("|")[1:] if "=" in item)
        if fields.get("engine") and fields.get("stage"):
            pieces.append(f"{fields['engine']}: {fields['stage']}")
        if not saved_progress and fields.get("completed") is not None and fields.get("total") is not None:
            pieces.append(f"{fields['completed']}/{fields['total']}")
        elif fields.get("call") is not None:
            pieces.append(f"host call {fields['call']}")
        if fields.get("elapsed_s") is not None:
            pieces.append(f"{fields['elapsed_s']} s in operation")
        break
    if state.get("started_at"):
        try:
            start = datetime.fromisoformat(state["started_at"].replace("Z", "+00:00"))
            end = (datetime.fromisoformat(state["finished_at"].replace("Z", "+00:00"))
                   if state.get("finished_at") else datetime.now(timezone.utc))
            elapsed = max(0, int((end - start).total_seconds()))
            pieces.append(f"Elapsed {elapsed // 60} min")
        except (TypeError, ValueError):
            pass
    memory = state.get("memory_samples")
    if memory:
        path = Path(memory).resolve()
        if path.parent == broker.state_path(state['id']).parent / 'memory':
            for line in reversed(tail_text(path, 3, 16_384)):
                try:
                    sample = json.loads(line)
                except json.JSONDecodeError:
                    continue  # The worker may be appending a sample.
                footprint = sample.get("tree_footprint_bytes")
                pressure = sample.get("system_pressure")
                if footprint is not None:
                    pieces.append(f"Sampled footprint {footprint / 1024**3:.1f} GiB")
                if pressure in (1, 2, 4):
                    pieces.append("System pressure " + {1: "normal", 2: "warning", 4: "critical"}[pressure])
                break
    error = str(state.get('error') or '').strip()
    if error and not state.get('message'):
        pieces.append(error.splitlines()[-1])
    return "  ·  ".join(filter(None, pieces))


def monitor(job_id, timeout, emit=None):
    deadline = time.monotonic() + timeout if timeout is not None else None
    last = None
    while True:
        state = broker.load_state(job_id)
        if emit is None:
            line = progress_text(state)
            if line != last:
                print(line, flush=True)
                last = line
        if state["status"] in broker.TERMINAL:
            if emit:
                emit(state)
            return 0 if state["status"] == "completed" else 1
        remaining = deadline - time.monotonic() if deadline is not None else 1
        if remaining <= 0:
            if emit:
                emit(state)
            return 124
        time.sleep(min(1, remaining))


def review_request(args):
    request = {"run_id": args.run_id, "descending": not args.ascending}
    if args.hit_only:
        request["mode"] = "saved"
    if args.rule:
        if args.hit_only:
            raise StudioError("Choose saved hit verdicts or custom --rule filters.")
        request["mode"] = "custom"
        try:
            request["rules"] = [{"metric": metric, "comparison": comparison, "threshold": float(threshold)}
                                for metric, comparison, threshold in args.rule]
        except ValueError as exc:
            raise StudioError("Each score rule needs a numeric threshold.") from exc
    for key in ("metric", "max_per_family", "predictor", "role"):
        value = getattr(args, key)
        if value is not None:
            request[key] = value
    return request


def results(args, server, emit):
    if not (args.summary or args.rank or args.format or args.ascending or args.max_per_family
            or args.predictor or args.role or args.rule):
        emit(catalog.query_results(args.run_id, args.dataset, args.metric, args.hit_only, args.limit))
        return
    if args.dataset:
        raise StudioError("--dataset applies only to the legacy result-row preview.")
    request = review_request(args)
    if args.format == "csv":
        archive = server("run").tool_call("results_review_export", request)
        with zipfile.ZipFile(io.BytesIO(verified_archive(archive))) as handle:
            sys.stdout.buffer.write(handle.read("designs.csv"))
        return
    client = server("read")
    result = client.tool_call("results_review", {**request, "limit": 1 if args.summary else args.limit})
    if args.summary:
        result.pop("candidates")
        result.pop("next_offset")
        result.pop("offset")
    if args.format == "json" or (args.rank and not args.format and not args.summary):
        emit(result)
        return
    total = result['total_candidates']
    print(f"{result['selected_count']:,} selected / {total:,} {'candidate' if total == 1 else 'candidates'} in snapshot")
    if result["metric"]:
        print(f"{'Lowest' if args.ascending else 'Highest'} first by {result['metric']}")
    if args.summary:
        print("Available scores: " + (", ".join(result["available_metrics"]) or "none"))
        if result["cycle_medians"]:
            table(("Cycle", "Predictor", "Role", "Context", "Median", "Count"),
                  ((row["cycle"], row["predictor"], row["role"], row["prediction_context"],
                    f"{row['median']:.4g}", row["count"]) for row in result["cycle_medians"]))
        return
    table(("Design", result["metric"] or "Score", "Saved hit"), (
        (row["design_name"], row["metrics"].get(result["metric"]), row["is_hit"])
        for row in result["candidates"]))
    if result["next_offset"] is not None:
        print(f"Showing the first {len(result['candidates'])} ranked candidates. Use --format csv for all selected rows.")


def verified_archive(receipt):
    data = Path(receipt["local_path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != receipt["export_sha256"]:
        raise StudioError("Export digest changed before saving.")
    return data


def export_results(args, server, emit):
    client = server("run")
    request = review_request(args)
    if args.output.exists():
        raise StudioError(f"Output already exists: {args.output}")
    if args.include_structures:
        selection = client.tool_call("results_review", {**request, "limit": args.include_structures})
        archive = client.tool_call("candidate_export", {
            "run_id": args.run_id, "snapshot_sha256": selection["snapshot_sha256"],
            "candidate_ids": [row["candidate_id"] for row in selection["candidates"]],
        })
    else:
        archive = client.tool_call("results_review_export", request)
    data = verified_archive(archive)
    with tempfile.NamedTemporaryFile(dir=args.output.parent) as handle:
        handle.write(data)
        handle.flush()
        os.link(handle.name, args.output)
    if args.json:
        emit({**archive, "output": str(args.output)})
    else:
        count = archive['candidate_count']
        print(f"Saved {count} {'candidate' if count == 1 else 'candidates'} to {args.output}")


def dispatch(args, server, tools, named_commands, read_request, emit):
    command = args.command
    if command == "setup" or (command == "engines" and args.engine_action != "install"):
        installed_engines(args, emit)
    elif command == "engines":
        if not (runtime_root() / "setup_pipeline.sh").is_file():
            raise StudioError("Stage Studio first with bash install.sh --stage-only.")
        plan = admin_plan({"components": args.components}, "engine_install")
        submit_plan(args, plan, emit)
    elif command == "schema":
        aliases = {"predict": "prediction_plan", "design": "rfd4_plan", "optimise": "rfd4_plan",
                   **PLANNERS, **named_commands}
        tool = aliases.get(args.tool, args.tool)
        if tool not in server(args.profile).allowed:
            raise StudioError(f"Tool '{tool}' is not available in the {args.profile} profile.")
        emit({"name": tool, **tools[tool]})
    elif command in ("predict", "design", "optimise"):
        scientific_submission(args, server, read_request, emit)
    elif command == "config":
        emit(new_config(args.intention))
    elif command == "jobs" and args.table:
        table(("Job ID", "Status", "Stage", "Workflow", "Project"),
              ((j["id"], j["status"], j.get("stage"), j.get("display_name") or j["kind"], j["project"])
               for j in broker.list_jobs()))
    elif command == "watch":
        return monitor(args.job_id, args.timeout)
    elif command == "wait" and args.until_complete:
        return monitor(args.job_id, args.timeout, emit=emit)
    elif command == "results":
        results(args, server, emit)
    elif command == "export":
        export_results(args, server, emit)
    else:
        return None
    return 0


def human_errors(args):
    return (sys.stderr.isatty() and not getattr(args, 'json', False)
            and args.command in {'setup', 'engines', 'predict', 'design', 'optimise', 'watch', 'export'})
