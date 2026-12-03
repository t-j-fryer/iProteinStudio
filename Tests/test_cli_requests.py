"""Run the headless CLI with packaged request schemas and a sealed local fixture."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "Sources/iProteinStudio/Resources/pipeline/mcp"
RESOURCES = BRIDGE.parents[1]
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

    def command(self, *args):
        return [sys.executable, "-B", str(BRIDGE / "studioctl.py"), *args]

    def execute(self, *args, payload=None, status=0):
        response = subprocess.run(self.command(*args),
                                  input=json.dumps(payload) if payload is not None else None,
                                  cwd=self.root, env=self.env, text=True, capture_output=True, timeout=30)
        self.assertEqual(response.returncode, status, response.stderr)
        return response

    def cli(self, *args, payload=None, status=0):
        response = self.execute(*args, payload=payload, status=status)
        return json.loads(response.stdout if status == 0 else response.stderr.splitlines()[-1])

    def stage_with_fixture_prediction(self):
        subprocess.run([sys.executable, str(RESOURCES / "pipeline/scripts/stage_assets.py"),
                        "--resources", str(RESOURCES), "--root", str(self.root)],
                       capture_output=True, text=True, check=True, timeout=30, env=self.env)
        # Keep all real control, admission and queue code. Replace only the
        # selected inference command inside this isolated test installation.
        (self.root / 'rfd3_scripts/predict_batch.py').write_text('''import csv, json, sys, time
from pathlib import Path
config = json.loads(Path(sys.argv[-1]).read_text())
output = Path(config['output'])
print('IPROTEINSTUDIO_PROGRESS|engine=fixture|stage=prediction|completed=0|total=1', flush=True)
time.sleep(2)
with (output / 'predictions.csv').open('w') as handle:
    writer = csv.writer(handle)
    writer.writerows([['name', 'predictor', 'plddt'], ['synthetic', 'boltz', '81']])
structure = output / 'synthetic.pdb'
structure.write_text('ATOM      1  CA  ALA A   1       1.000   2.000   3.000  1.00 81.00           C\\nEND\\n')
(output / 'confidence.json').write_text(json.dumps({'plddt': 81}))
receipts = output / '.studio_live_results'
receipts.mkdir()
stat = structure.stat()
(receipts / 'fixture.json').write_text(json.dumps({
    'schema': 1, 'job': 'synthetic', 'engine': 'boltz',
    'artifacts': [{'structure': structure.name, 'confidence': 'confidence.json', 'sample': 'synthetic',
                   'size': stat.st_size, 'mtime_ns': str(stat.st_mtime_ns)}],
}))
print('IPROTEINSTUDIO_PROGRESS|engine=fixture|stage=prediction|completed=1|total=1', flush=True)
''')
        (self.root / 'setup_pipeline.sh').write_text('''#!/bin/bash
if [[ "$1" = '--detect' ]]; then
    printf '%s\n' 'NHSTATE|boltz|ok|Fixture engine'
else
    printf '%s\n' "$@" > "$NANOHUNTER_ROOT/fixture-installer-options"
fi
''')

    def frozen_request(self):
        config = self.root / 'fixture-request.json'
        config.write_text(json.dumps(dict(project='demo', memory_policy='override', request=dict(
            predictors=['boltz'], offline_only=True, jobs=[dict(name='fixture', chains=[
                dict(id='A', kind='protein', sequence='ACDEFGHIKLMNPQRSTVWY' * 8, msa='empty')])]))))
        return str(config)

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

    def test_human_help_schema_and_snapshot_review(self):
        self.assertIn('Workflows', self.execute('--help').stdout)
        self.assertEqual(self.cli('schema', 'predict')['name'], 'prediction_plan')
        self.assertEqual(self.cli('config', 'new', 'minibinder')['request']['task'], 'protein')
        self.assertIn('1 selected / 1', self.execute('results', self.run_id, '--summary').stdout)
        result = self.cli('results', self.run_id, '--rank', '--limit', '1')
        self.assertEqual(result['candidates'][0]['metrics']['ipsae_min'], 0.7)
        csv = self.execute('results', self.run_id, '--format', 'csv', '--rule', 'ipsae_min', '>=', '0.6').stdout
        self.assertIn('ipsae_min', csv)
        self.assertIn('0.7', csv)
        archive = self.root / 'results.zip'
        self.cli('export', self.run_id, '--output', str(archive), '--json')
        with zipfile.ZipFile(archive) as handle:
            self.assertEqual(set(handle.namelist()), {'designs.csv', 'review.json'})
        self.assertIn('already exists', self.cli('export', self.run_id, '--output', str(archive), status=2)['error'])
        shortlist = self.root / 'shortlist.zip'
        self.execute('export', self.run_id, '--include-structures', '1', '--output', str(shortlist))
        with zipfile.ZipFile(shortlist) as handle:
            self.assertTrue(any(path.endswith('.pdb') for path in handle.namelist()))

    def test_preview_install_and_memory_approval_boundaries(self):
        self.stage_with_fixture_prediction()
        self.assertIn('assets are staged', self.execute('setup').stdout)
        self.assertIn('Installed', self.execute('engines', 'list').stdout)
        install = self.cli('engines', 'install', 'boltz', '--preview', '--json')
        self.assertEqual(install['plan']['normalized_request']['arguments'], ['--with-boltz'])
        fasta = RESOURCES / 'examples/t4_lysozyme/target.fasta'
        preview = self.cli('predict', str(fasta), '--preview', '--json')
        config = preview['plan']['normalized_request']['config']
        self.assertEqual(config['predictors'], ['boltz'])
        self.assertFalse(config['msa']['allow_server'])
        self.assertEqual(len(config['jobs']), 1)
        self.assertFalse(preview['submitted'])
        (self.root / 'setup_pipeline.sh').write_text('#!/bin/bash\necho "NHSTATE|boltz|missing|Fixture missing"\n')
        missing = self.cli('predict', str(fasta), '--preview', '--json', status=2)
        self.assertIn('studioctl engines install boltz', missing['error'])
        request = self.frozen_request()
        declined = self.cli('predict', '--config', request, '--json')
        self.assertFalse(declined['submitted'])
        error = self.cli('predict', '--config', request, '--yes', '--json', status=2)
        self.assertIn('allow-memory-override', error['error'])
        self.assertEqual(self.cli('jobs'), {'jobs': []})

    def test_executable_recipe_preview_preserves_recipe_digest(self):
        self.stage_with_fixture_prediction()
        parameters = json.loads(Path(self.frozen_request()).read_text())
        policy = parameters.pop('memory_policy')
        recipe = dict(schema_version=2, route='prediction', parameters=parameters)
        response = self.cli('predict', '--config', '-', '--preview', '--json',
                            payload=dict(recipe, memory_policy=policy))
        saved = response['plan']['normalized_request']['pipeline_recipe']
        self.assertEqual(saved['recipe'], recipe)
        self.assertEqual(len(saved['recipe_sha256']), 64)
        self.assertFalse(response['submitted'])

    def test_rfd3_native_prediction_structure_column_is_reviewable(self):
        run_id = 'demo/rfd3_runs/native-metrics'
        run = self.root / 'projects' / run_id
        holo = run / 'predictions/holo'
        holo.mkdir(parents=True)
        (run / 'campaign_progress.json').write_text('{}')
        (holo / 'fixture.cif').write_text('data_fixture\n')
        (holo / 'confidence.json').write_text('{"complex_plddt": 0.8}')
        (holo / 'prediction_metrics.csv').write_text(
            'design,predictor,structure,confidence_json,complex_plddt\n'
            'family_1,esmfold2-fast-mlx,predictions/holo/fixture.cif,predictions/holo/confidence.json,0.8\n')
        listing = self.cli('list-candidates', '-', payload={'run_id': run_id})
        artifact = listing['candidates'][0]['artifacts'][0]
        self.assertEqual(artifact['path'], 'predictions/holo/fixture.cif')
        self.assertEqual(artifact['confidence_json'], 'predictions/holo/confidence.json')
        self.assertEqual(self.cli('results', run_id, '--rank')['candidates'][0]['metrics']['complex_plddt'], 80.0)

    def test_interactive_override_defaults_to_no(self):
        self.stage_with_fixture_prediction()
        request = self.frozen_request()
        master, slave = os.openpty()
        try:
            with subprocess.Popen(self.command('predict', '--config', request), stdin=slave,
                                  env=self.env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
                os.write(master, b'\n')
                out, err = process.communicate(timeout=20)
            self.assertEqual(process.returncode, 0, err)
            self.assertIn('Override memory admission and submit this job? [y/N]', err)
            self.assertIn('Preview saved. No job submitted.', out)
            self.assertEqual(self.cli('jobs'), {'jobs': []})
        finally:
            os.close(master)
            os.close(slave)

    def test_monitor_keeps_waiting_after_status_changes_and_does_not_cancel(self):
        root = self.root / 'agent/jobs/job-fixture'
        root.mkdir(parents=True)
        state = root / 'state.json'
        row = dict(id='job-fixture', status='queued', stage='queued')
        state.write_text(json.dumps(row))
        with subprocess.Popen(self.command('watch', 'job-fixture'), env=self.env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as watcher:
            self.assertIn('queued', watcher.stdout.readline())
            watcher.send_signal(signal.SIGINT)
            self.assertEqual(watcher.wait(timeout=5), 130)
        self.assertEqual(json.loads(state.read_text())['status'], 'queued')
        self.assertFalse((root / 'cancel.json').exists())
        self.execute('wait', 'job-fixture', '--until-complete', '--timeout', '0', status=124)
        with subprocess.Popen(self.command('wait', 'job-fixture', '--until-complete', '--timeout', '10'),
                              env=self.env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as waiter:
            row.update(status='running', stage='prediction')
            pending = state.with_suffix('.new')
            pending.write_text(json.dumps(row))
            pending.replace(state)
            time.sleep(1.5)
            self.assertIsNone(waiter.poll())
            row.update(status='completed', stage='done')
            pending.write_text(json.dumps(row))
            pending.replace(state)
            output, err = waiter.communicate(timeout=5)
        self.assertEqual(waiter.returncode, 0, err)
        self.assertEqual(json.loads(output)['status'], 'completed')
        state.write_text(json.dumps(dict(row, status='failed')))
        self.execute('wait', 'job-fixture', '--until-complete', status=1)

    @unittest.skipUnless(platform.system() == 'Darwin', 'managed worker uses native macOS process tracking')
    def test_real_queue_with_cpu_fixture(self):
        from iprotein_mcp.process_tree import ProcessInspectionUnavailable, snapshot
        try:
            snapshot()
        except ProcessInspectionUnavailable as exc:
            self.skipTest(str(exc))
        self.stage_with_fixture_prediction()
        install = self.cli('engines', 'install', 'boltz', '--yes', '--json')
        self.cli('wait', install['id'], '--until-complete', '--timeout', '15')
        self.assertEqual((self.root / 'fixture-installer-options').read_text().strip(), '--with-boltz')
        request = self.frozen_request()
        job = self.cli('predict', '--config', request, '--yes', '--allow-memory-override', '--json')
        watch = self.execute('watch', job['id'], '--timeout', '15')
        self.assertIn('fixture: prediction', watch.stdout)
        self.assertIn('completed', watch.stdout)
        end = self.cli('wait', job['id'], '--until-complete')
        run = Path(end['output_root'])
        review = json.loads((run / 'studio_memory_confirmation.json').read_text())
        self.assertEqual(review['plan_sha256'], job['plan_sha256'])
        self.assertEqual(review['choice'], 'proceed')
        self.assertIn('synthetic', (run / 'predictions.csv').read_text())
        run_id = run.relative_to(self.root / 'projects').as_posix()
        summary = self.execute('results', run_id, '--summary').stdout
        self.assertIn('1 selected / 1', summary)
        self.assertIn('plddt', summary)
        archive = self.root / 'prediction-results.zip'
        self.execute('export', run_id, '--output', str(archive))
        with zipfile.ZipFile(archive) as handle:
            self.assertIn(b'synthetic', handle.read('designs.csv'))
            self.assertIn(b'81', handle.read('designs.csv'))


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
