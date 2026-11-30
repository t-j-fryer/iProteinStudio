"""Run the headless CLI with packaged request schemas and a sealed local fixture."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "Sources/iProteinStudio/Resources/pipeline/mcp"
sys.path.insert(0, str(BRIDGE))
from studioctl import REQUEST_COMMANDS


class CLIRequests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.env = dict(os.environ, NANOHUNTER_ROOT=str(self.root),
                        IPROTEINSTUDIO_AGENT_ROOT=str(self.root / "agent"))
        self.run_id = "demo/rfd4_runs/fixture"
        run = self.root / "projects" / self.run_id
        unit = run / "candidates" / "proposal"
        unit.mkdir(parents=True)
        (run / "rfd4_config.json").write_text("{}")
        pdb = unit / "fixture.pdb"
        pdb.write_text("ATOM      1  CA  ALA A   1       1.000   2.000   3.000  1.00 90.00           C\nEND\n")
        result = dict(id="proposal", family="family", cycle=1, structure=str(pdb),
                      sequence="A", engine="boltz", metrics={"ipsae_min": 0.7})
        (unit / "completed.json").write_text(json.dumps({
            "files": {str(pdb): hashlib.sha256(pdb.read_bytes()).hexdigest()}, "result": result,
        }))

    def cli(self, *args, payload=None, status=0):
        response = subprocess.run([sys.executable, "-B", str(BRIDGE / "studioctl.py"), *args],
                                  input=json.dumps(payload) if payload is not None else None,
                                  cwd=self.root, env=self.env, text=True, capture_output=True)
        self.assertEqual(response.returncode, status, response.stderr)
        return json.loads(response.stdout if status == 0 else response.stderr)

    def test_direct_commands_use_the_deployed_run_schemas(self):
        registry = self.cli("tools", "--profile", "run")
        self.assertLessEqual(set(REQUEST_COMMANDS.values()), {tool["name"] for tool in registry["tools"]})

    def test_documented_review_against_completed_fixture(self):
        request = json.loads((ROOT / 'examples/results_review/request.json').read_text())
        listing = self.cli("list-candidates", "-", payload={"run_id": request["run_id"]})
        request["snapshot_sha256"] = listing["snapshot_sha256"]
        self.assertEqual(self.cli("review-results", "-", payload=request)["selected_count"], 1)
        self.assertTrue(Path(self.cli("export-results", "-", payload=request)["local_path"]).is_file())

    def test_review_and_export_work_with_no_app_or_mcp_process(self):
        listing = self.cli("list-candidates", "-", payload={"run_id": self.run_id})
        self.assertEqual(listing["total_count"], 1)
        request = dict(run_id=self.run_id, snapshot_sha256=listing["snapshot_sha256"],
                       mode="custom", rules=[dict(metric="ipsae_min", comparison=">=", threshold=0.6)])
        path = self.root / "review.json"
        path.write_text(json.dumps(request))
        review = self.cli("review-results", str(path))
        self.assertEqual(review["selected_count"], 1)
        self.assertEqual(review, self.cli("call", "results_review", "-", payload=request))
        record = self.cli("export-results", str(path))
        self.assertTrue(Path(record["local_path"]).is_file())
        rejected = self.cli("call", "results_review_export", "-", payload=request, status=2)
        self.assertIn("profile", rejected["error"])


class WorkedRFD4Plans(unittest.TestCase):
    """Exercise the documented CLI with inert engine assets and a temporary job registry."""

    def test_plan_and_submit_from_the_demo_workspace(self):
        from iprotein_mcp import broker

        pipeline = BRIDGE.parent
        with contextlib.ExitStack() as stack:
            root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
            env = dict(NANOHUNTER_ROOT=str(root), IPROTEINSTUDIO_AGENT_ROOT=str(root / "agent"))
            stack.enter_context(patch.dict(os.environ, env))
            stack.callback(os.chdir, Path.cwd())
            os.chdir(root)
            self.command("project-create", "demo")
            os.chdir(root / "projects/demo")
            source = pipeline.parent / "examples/t4_lysozyme/target.pdb"
            shutil.copy2(source, "target.pdb")
            source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
            self.install_fixture_assets(root)

            for example in ("minibinder", "nanobody"):
                with self.subTest(example=example):
                    path = ROOT / "examples" / example / "request.json"
                    request = json.loads(path.read_text())
                    # Enforce admission first, exactly as shipped in the example.
                    error = self.command("plan-rfd4", str(path), status=2)
                    self.assertIn("RFD4 memory estimates", error["error"])
                    reviewed = Path("reviewed.json")
                    reviewed.write_text(json.dumps(dict(request, memory_policy="override")))
                    plan = self.command("plan-rfd4", str(reviewed))
                    cfg = plan["normalized_request"]
                    self.assertEqual(cfg["prediction_budget"]["maximum_structure_predictions"], 2)
                    self.assertEqual(cfg["memory_policy"], "override")
                    imported = Path(cfg["request"]["source"])
                    self.assertEqual(imported.parent.name, source_hash)
                    self.assertEqual(imported.read_bytes(), source.read_bytes())
                    self.assertEqual(Path(cfg["output"]), Path.cwd() / "rfd4_runs" / request["run_name"])
                    # Preserve real CLI dispatch, digest verification and registration.
                    # A detached model worker must never start during this contract.
                    with patch.object(broker, "_spawn", side_effect=broker.load_state) as worker:
                        job = self.command("start", plan["id"], plan["sha256"])
                    worker.assert_called_once_with(job["id"])
                    self.assertEqual(job["status"], "queued")
                    self.assertEqual(job["plan_sha256"], plan["sha256"])
                    self.assertEqual(self.command("job-status", job["id"])["plan_id"], plan["id"])

    def command(self, *args, status=0):
        import studioctl
        output, error = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["studioctl", *args]), contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
            code = studioctl.main()
        self.assertEqual(code or 0, status, error.getvalue())
        return json.loads(error.getvalue() if status else output.getvalue())

    def install_fixture_assets(self, root):
        pipeline = BRIDGE.parent
        files = ["models/rfd4/diffusers/transformer/diffusion_pytorch_model.safetensors",
                 "models/rfd4/diffusers/vae/diffusion_pytorch_model.safetensors",
                 "models/esmfold2/fixture.data", "venvs/NanoHunter_esmfold2/bin/python",
                 "venvs/NanoHunter_ligandmpnn/bin/python", "src/LigandMPNN/run.py",
                 "src/LigandMPNN/model_params/abmpnn.pt", "src/LigandMPNN/model_params/solublempnn_v_48_020.pt"]
        for relative in files:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("inert test asset")
        receipt = root / "components/rfd4/current/runtime.json"
        receipt.parent.mkdir(parents=True)
        receipt.write_text(json.dumps({"engine": "rfd4", "schema_version": 1}))
        scaffolds = Path("examples/nanobody_scaffolds")
        for relative in ["catalog.tsv", "structures/PROVENANCE.json", "structures/7xl0_vobarilizumab.pdb"]:
            dest = root / scaffolds / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(pipeline / scaffolds / relative, dest)
        runtime = root / "venvs/NanoHunter_rfd4/bin/python"
        runtime.parent.mkdir(parents=True)
        shutil.copy2(ROOT / "Tests/fixtures/rfd4_plan_runtime.py", runtime)
        runtime.chmod(0o755)


if __name__ == "__main__":
    unittest.main()
