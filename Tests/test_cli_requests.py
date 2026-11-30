"""Run the headless CLI with packaged request schemas and a sealed local fixture."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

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


if __name__ == "__main__":
    unittest.main()
