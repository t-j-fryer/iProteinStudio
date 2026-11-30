# Testing Studio

Run from the canonical iProteinStudio checkout or an isolated development worktree:

```bash
python3 Tests/run.py --list
python3 Tests/run.py
```

The default `fast` suite invokes each Python file as a script, then the shell
contracts, `swift test`, and executable Swift harnesses. This matters: several
existing test files perform assertions in `main()` and importing them through
unittest discovery does not execute those checks. Any failed command makes the
runner fail. Its final report lists failures and acceptance work that was not run.

## Dependencies

Fast contracts require macOS, Python 3, Bash, Swift and a compatible SDK. The
XCTest target requires a selected full Xcode installation providing XCTest;
Command Line Tools alone can build the application and execute the standalone
Swift harnesses but may not provide XCTest. CI runs the full fast command on a
macOS runner. No engine, weights or Python dependencies are installed by the test
runner. Process-group and local bridge tests need permission to run local child
processes and bind a loopback port.

On a machine with an SDK/toolchain mismatch, select a compatible installed SDK
through `SDKROOT` and use `--scratch-path` for an isolated build directory. A
missing XCTest module remains a failed check; it is not silently skipped. To run
the executable contracts independently:

```bash
python3 Tests/run_swift_contracts.py
swift build
```

The standalone core harness executes recovery, archive rollback/crash replay,
exclusive lease and diagnostics-redaction checks without XCTest. Result and
iterative harnesses exercise file layouts, saved verdicts and command generation.
These supplement the standard test target.

Science fixtures require a prepared Python with the dependencies imported by the
selected scripts, including PyYAML, NumPy, Biotite, Biopython, RDKit and requests. Use an
existing suitable environment or prepare a separate test environment explicitly:

```bash
python3 Tests/run.py --suite science --science-python /path/to/test-env/bin/python
python3 Tests/run.py --suite all --science-python /path/to/test-env/bin/python
```

Managed engine environments intentionally contain different dependencies. If the
Boltz environment lacks Biotite, supply the existing Protenix environment for the
structure-dependent checks instead of installing extra packages into Boltz:

```bash
python3 Tests/run.py --suite all \
  --science-python "$HOME/.iproteinstudio/venvs/NanoHunter_boltz/bin/python" \
  --biotite-python "$HOME/.iproteinstudio/venvs/NanoHunter_protenix/bin/python"
```

`--biotite-python` only changes the interpreter for the declared Biotite fixtures;
all other science tests keep `--science-python`. OpenFold resident interruption,
resume and seed/sample coverage is included in the science suite.

These are fixture checks, not model inference or benchmarks. New hardware runs
belong under a declared `Validation/` campaign with its required manifest/audit.

`test_initialization_refinement.py` preserves historical journal/library integrity
and checks that retired CLI proposal requests leave journals unchanged.
`test_monomer_initialization_pipeline.py` executes the actual per-run scheduler
with synthetic prediction/MPNN adapters and real Biotite coordinate assessment,
checking initialization-only handoff, ordinary cycling and idempotent resume.
The public CLI and MCP contracts reject beta, mixed, sustained and inspection
controls. These fixture suites make no real-model efficacy claim.

## Coverage and publication checks

`Tests/run.py` lists the active contract groups. The default suite exercises request validation, job ownership and recovery, managed installations, results and scientific adapters with offline fixtures. It reports skipped live and hardware-dependent checks explicitly. A fixture pass establishes software behaviour for that fixture.

With the historical reference tags available, run `python3 Tests/test_documentation_links.py --require-tags`. This verifies pinned references, worked examples, model defaults and the generated CLI reference. Build the app and run `bash Tests/test_packaged_resource_bundle.sh` against the packaged bundle to verify resource discovery. Run any needed live acceptance separately and record hardware, package identities and settings.
