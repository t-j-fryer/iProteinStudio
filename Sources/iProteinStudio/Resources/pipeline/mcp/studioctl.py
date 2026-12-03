#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys

# Entry points may run directly from a sealed application bundle.
# Never create Python caches beside the signed resources.
sys.dont_write_bytecode = True
from pathlib import Path

from server import MCPServer, TOOLS

from iprotein_mcp import terminal
from iprotein_mcp.broker import cancel_job, list_jobs, load_state, resume_job, run_worker, start_job, wait_job
from iprotein_mcp.catalog import detect_engines, list_projects, list_runs, run_status
from iprotein_mcp.common import StudioError, import_artifact, project_root, project_uuid, workflow_release, runtime_root


REQUEST_COMMANDS = {
    "plan-nise": "nise_plan",
    "plan-prediction": "prediction_plan",
    "plan-target": "target_prepare_plan",
    "plan-iterative": "iterative_design_plan",
    "plan-rfd3-denovo": "rfd3_denovo_plan",
    "plan-rfd3-partial": "rfd3_partial_diffusion_plan",
    "plan-rfd3-motif": "rfd3_motif_scaffolding_plan",
    "plan-rfd4": "rfd4_plan",
    "plan-motif-beta": "motif_beta_plan",
    "plan-recipe": "pipeline_recipe_plan",
    "plan-engine-batch": "iterative_batch_plan",
    "plan-spatial-review": "results_spatial_plan",
    "list-candidates": "candidates_list",
    "review-results": "results_review",
    "compare-structures": "results_structure_compare",
    "backbone-progression": "results_backbone_progression",
    "memory-estimate": "memory_estimate",
    "export-results": "results_review_export",
    "export-run-record": "results_run_record_export",
    "export-viewer-script": "viewer_script_export",
}


def emit(value):
    print(json.dumps(value, indent=2, sort_keys=True))


def read_request(path):
    if path == "-":
        return json.load(sys.stdin)
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def make_parser():
    parser = argparse.ArgumentParser(prog="studioctl", description="iProteinStudio — Protein design on your own computer",
                                     epilog=terminal.HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    sub.add_parser("doctor", description="Check the staged bridge, managed root and packaged schemas. Outputs JSON.")
    tools_list = sub.add_parser("tools", help="Discover the exact deployed MCP tool schemas")
    tools_list.add_argument("--profile", choices=["read", "run"], default="read")
    call = sub.add_parser("call", help="Invoke any deployed read/run MCP tool using a JSON request file")
    call.add_argument("tool")
    call.add_argument("request_json", help="JSON request file or - for stdin")
    call.add_argument("--profile", choices=["read", "run"], default="read")
    portable = sub.add_parser("recipe-inspect", help="Review a settings-only recipe exported by the app")
    portable.add_argument("recipe")
    sub.add_parser("motif-catalog")
    sub.add_parser("evidence")
    guide = sub.add_parser("guide")
    guide.add_argument("workflow")
    sub.add_parser("detect")
    projects = sub.add_parser("projects")
    project_create = sub.add_parser("project-create", help="Create a managed project without opening the app")
    project_create.add_argument("project")
    runs = sub.add_parser("runs")
    runs.add_argument("--project")
    status = sub.add_parser("status")
    status.add_argument("run_id")
    jobs = sub.add_parser("jobs", description="List active and recent jobs. Outputs JSON unless --table is selected.")
    jobs.add_argument("--table", action="store_true", help="Show a concise job table")
    sub.add_parser("jobs-cleanup")
    job_status = sub.add_parser("job-status")
    job_status.add_argument("job_id")
    results = sub.add_parser("results", description="Preview recorded rows or review an entire candidate snapshot.",
                             epilog="Example: studioctl results PROJECT/WORKFLOW/RUN --rank --metric ipsae_min --limit 20")
    terminal.add_review_options(results, legacy=True)
    results.add_argument("--dataset", help="Result dataset for the bounded legacy preview")
    results.add_argument("--limit", type=int, default=100, help="Rows to return (default: 100). CSV and summary use the full selection.")
    results.add_argument("--rank", action="store_true", help="Rank across the entire snapshot and return the first page")
    results.add_argument("--summary", action="store_true", help="Show counts, metrics and cycle medians for the full snapshot")
    results.add_argument("--format", choices=("json", "table", "csv"), help="Ranked review output format. CSV includes all matches.")
    imported = sub.add_parser("import")
    imported.add_argument("path")
    for name, tool in REQUEST_COMMANDS.items():
        command = sub.add_parser(name, description=TOOLS[tool]["description"],
                                 epilog=f"Run studioctl schema {name} to see the exact request contract.")
        command.add_argument("request_json", help="JSON request file or - for stdin")
    desktop = sub.add_parser("_desktop-submit")
    desktop.add_argument("request_json")
    review = sub.add_parser("_desktop-prepare")
    review.add_argument("request_json")
    confirmed = sub.add_parser("_desktop-confirm")
    confirmed.add_argument("plan_id")
    confirmed.add_argument("plan_sha256")
    confirmed.add_argument("report_sha256")
    start = sub.add_parser("start")
    start.add_argument("plan_id")
    start.add_argument("plan_sha256")
    wait = sub.add_parser("wait", description="Poll the shared queue, or block until the job completes.",
                          epilog="Completion exit codes: 0 completed, 1 failed/cancelled, 2 error, 124 timeout, 130 interrupted.")
    wait.add_argument("job_id", help="Job ID from submission or studioctl jobs")
    wait.add_argument("--timeout", type=int, help="Poll seconds (default: 30, max: 55) or total deadline with --until-complete (default: none)")
    wait.add_argument("--until-complete", action="store_true", help="Return only at a terminal state or the supplied deadline")
    cancel = sub.add_parser("cancel")
    cancel.add_argument("job_id")
    resume = sub.add_parser("resume")
    resume.add_argument("job_id")
    for name in ("job-recovery-check", "job-cleanup", "job-log"):
        command = sub.add_parser(name)
        command.add_argument("job_id")
    worker = sub.add_parser("_run-job")
    worker.add_argument("--job-id", required=True)
    terminal.add_commands(sub)
    return parser


def main() -> int:
    args = make_parser().parse_args()
    try:
        result = terminal.dispatch(args, MCPServer, TOOLS, REQUEST_COMMANDS, read_request, emit)
        if result is not None:
            return result
        if args.command == "tools":
            server = MCPServer(args.profile)
            emit({"profile": args.profile, "tools": [{"name": name, **TOOLS[name]} for name in sorted(set(server.allowed))]})
        elif args.command == "call":
            emit(MCPServer(args.profile).tool_call(args.tool, read_request(args.request_json)))
        elif args.command == "recipe-inspect":
            with Path(args.recipe).open("rb") as handle:
                data = handle.read(128 * 1024 + 1)
            if len(data) > 128 * 1024:
                raise StudioError("Recipe exceeds 128 KiB.")
            emit(MCPServer("read").tool_call("workflow_recipe_inspect", {"recipe": json.loads(data)}))
        elif args.command == "motif-catalog":
            emit(MCPServer("read").tool_call("motif_beta_catalog", {}))
        elif args.command == "guide":
            emit(MCPServer("read").tool_call("workflow_guide", {"workflow": args.workflow}))
        elif args.command == "evidence":
            print((Path(__file__).resolve().parent / "skills/iprotein-studio/references/evidence.md").read_text())
        elif args.command == "doctor":
            bridge = Path(__file__).resolve().parent
            servers = {profile: len(MCPServer(profile).allowed) for profile in ("read", "run", "admin")}
            schemas = sorted(path.name for path in (bridge / "schemas").glob("*-v*.json"))
            if not schemas:
                raise StudioError("No versioned MCP schemas were packaged.")
            emit({
                "ok": True,
                "bridge_version": (bridge / "MCP_VERSION").read_text(encoding="utf-8").strip(),
                "python": sys.version.split()[0],
                "runtime_root": str(__import__("iprotein_mcp.common", fromlist=["runtime_root"]).runtime_root()),
                "profiles": servers,
                "schemas": schemas,
                "workflow_release": workflow_release(bridge.parent),
                "installed_workflow_release": workflow_release(runtime_root()),
            })
        elif args.command == "detect":
            emit(detect_engines())
        elif args.command == "projects":
            emit({"projects": list_projects()})
        elif args.command == "project-create":
            path = project_root(args.project, create=True)
            emit({"project": args.project, "id": project_uuid(args.project), "path": str(path)})
        elif args.command == "runs":
            emit({"runs": list_runs(args.project)})
        elif args.command == "status":
            emit(run_status(args.run_id))
        elif args.command == "jobs":
            emit({"jobs": list_jobs()})
        elif args.command == "jobs-cleanup":
            from iprotein_mcp.recovery import cleanup_all_jobs
            emit(cleanup_all_jobs())
        elif args.command == "job-status":
            emit(load_state(args.job_id))
        elif args.command == "job-recovery-check":
            from iprotein_mcp.recovery import inspect_job
            emit(inspect_job(args.job_id))
        elif args.command == "job-cleanup":
            from iprotein_mcp.recovery import cleanup_job
            emit(cleanup_job(args.job_id))
        elif args.command == "job-log":
            from iprotein_mcp.broker import state_path
            from iprotein_mcp.common import tail_text
            state = load_state(args.job_id)
            directory = state_path(args.job_id).parent
            emit(dict(job=state, lines=tail_text(directory / "pipeline.log", 500),
                      worker_lines=tail_text(directory / "job.log", 100)))
        elif args.command == "import":
            emit(import_artifact(args.path))
        elif args.command in REQUEST_COMMANDS:
            emit(MCPServer("run").tool_call(REQUEST_COMMANDS[args.command], read_request(args.request_json)))
        elif args.command in ("_desktop-submit", "_desktop-prepare"):
            from iprotein_mcp.submission import submit
            request = json.loads(Path(args.request_json).read_text())
            emit(submit(request, prepare_only=args.command == "_desktop-prepare"))
        elif args.command == "_desktop-confirm":
            from iprotein_mcp.submission import confirm
            emit(confirm(args.plan_id, args.plan_sha256, args.report_sha256))
        elif args.command == "start":
            emit(start_job(args.plan_id, args.plan_sha256))
        elif args.command == "wait":
            emit(wait_job(args.job_id, args.timeout if args.timeout is not None else 30))
        elif args.command == "cancel":
            emit(cancel_job(args.job_id))
        elif args.command == "resume":
            emit(resume_job(args.job_id))
        elif args.command == "_run-job":
            return run_worker(args.job_id)
        return 0
    except (StudioError, OSError, json.JSONDecodeError, UnicodeError) as exc:
        message = str(exc) if terminal.human_errors(args) else json.dumps({"error": str(exc)})
        print(message, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
