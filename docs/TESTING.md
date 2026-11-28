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

## Coverage boundaries

Fake-worker integration checks exercise native/MCP serialization, queued
provenance rejection, cancellation of a resistant descendant, fixed iterative
commands and saved RFdiffusion3 preparation. Temporary directories isolate these
from installed engines and existing campaigns. Queue fixtures also verify that
app-owned code updates preserve the frozen adapter while changed scientific
inputs are rejected. Source-based UI contracts verify
wiring only; they do not establish accessibility or usability.

`Tests/test_desktop_jobs.py` also submits inert jobs through all four native
workflow adapters and verifies shared-lock serialization, cancellation of queued
work without stopping another workspace, cancellation before worker startup,
and clearing cancellation intent on resume. `Tests/run_swift_contracts.py` runs
the actual four controllers with a mock job session to check observation
switching, independent saved runs, and duplicate-submission guards.

`bash Tests/test_ligand_atom_selection.sh` opens an isolated native SwiftUI test
window with pre-resolved ethanol atoms and the real bundled RDKit/WebKit viewer.
It drives the None/Bind/Expose control, checks stored choices and map identity,
independent atom selections, visible SVG layer ordering, stale-map disabling and
clear/reselect. It does not use installed engines, user workspaces or inference.

Before release, run the application and complete setup, Start, Stop, Resume,
workspace switching, archive/restore and result navigation using keyboard and
VoiceOver. Check enlarged display/text settings, focus order, control names,
contrast and reduced motion. Test crash/relaunch against fake jobs with an
isolated support root. Packaged resources, Gatekeeper, signing/notarization and
Sparkle updates have separate acceptance procedures and are not implied by a
passing `swift build`.

Do not overwrite the managed runtime beneath an active validation campaign to
perform GUI acceptance. Record exact commands, failures and omissions in the
validation record. Never report fixture timing as an inference benchmark.

The initialization helix control uses `--negative-helix-constant` in the CLI,
MCP and app. The shell fixture checks cycling, idempotent resume and rejection
of retired refinement requests. Journal and library tests cover historical
results. The [archived cross-engine campaign contract](https://github.com/t-j-fryer/iProteinStudio/blob/v0.2.47-beta/Validation/experiments/helix_strength_all_engines_v1/test_campaign.py)
records the original validation protocol.


`test_nesso_screen.py` executes per-trajectory shortlisting, partial-screen
replay, corruption refusal, installation-state detection and the model-client
lifetime with synthetic scores. `test_nise_science.py` also runs the ported
search with beam two and screening, checking first-cycle/later-cycle sampling
and exact replay. These are fixture tests; they do not validate NESSO ranking
accuracy or establish a throughput improvement.

These compiler checks cover the explicit developer source-build fallback, not
portable end-user installation. `test_apple_build_tools.py` executes the real C++ compile/link/run probe, missing
tool and compiler-failure fixtures, and recovery after tools become available.
`test_apple_build_tools_ui.sh` runs the real native installer controller with a
mock process boundary: it checks explicit Apple installer requests, failed
requests, preserved engine arguments on retry, and execution-lease release while
waiting. These checks do not open Apple's installer or establish fresh-Mac GUI
acceptance.

NISE atom identity tests need the **installed Boltz environment**, including its
actual parser and the installed ALA molecular dictionary. They execute Boltz
input parsing, per-atom solvent-accessibility calculations, failure filtering,
reordering/stale-map checks and request validation, without neural inference:

```bash
NANOHUNTER_ROOT="$HOME/.iproteinstudio" \
  "$HOME/.iproteinstudio/venvs/NanoHunter_boltz/bin/python" Tests/test_nise_atoms.py
```

Run `Tests/test_nise_rfd3.py` in that same environment for the real ligand-preparation
handoff and conditioned/unconditioned resume fixtures. Model generation remains
stubbed. These installed-engine checks are separate from the generic fast suite.

The fast suite also executes portable archive installation/recovery, runtime and
code binding preservation, shared adapter, PSICHIC scoring/replay and bounded GPU
diagnostic fixtures. The normal-worker fixture asserts the diagnostic is never
called. Current-guide local links are checked separately from historical
ignored output artifacts. These tests use isolated directories and synthetic
outputs; they do not qualify a fresh Mac or new model accuracy.

`test_plan_reuse.py` executes simultaneous identical preflights and interruption
recovery with inert portable runtimes. `test_process_tree.py` checks process
identity, reparenting and unrelated-process exclusion. Native-job fixtures also
stop a separate-session child that ignores TERM and inherits the execution lease,
then require the next queued job to run. These are process-control regressions,
not engine throughput or student-machine qualification.

Bridge60 result review is exercised with synthetic CPU fixtures, including an
actual immutable spatial plan/broker execution, changed-pose refusal, snapshot
pagination, retrospective rules/family caps, same-assessment combined scoring,
formula-safe complete CSV, remote chunk retrieval and portable viewer scripts:

```bash
"$HOME/.iproteinstudio/venvs/NanoHunter_boltz/bin/python" -B -m unittest discover -s Tests -p 'test_results*py'
```

These tests need the existing Gemmi/RDKit/SciPy analysis environment and process
inspection for the broker. They use isolated managed roots and do not run a
predictor or inspect private molecules. The Swift manuscript recipe and shipped
Python template are compared to prevent style drift. Fixture contracts do not
establish an interactive large-private-run GUI soak or inference performance.

Optional portable ChimeraX graphics acceptance uses only the shipped T4 example,
an isolated process, an empty startup-script directory and local output:

```bash
python3 Tests/qualify_viewer_export.py --chimerax /path/to/ChimeraX --out /path/to/fresh-output
```

This is separate from CPU/CI contracts and requires a working desktop graphics
session. It does not capture or open an existing user's workspace.

The optional Molart native harness runs the actual offline WKWebView renderer
on bundled T4 and synthetic rigidly transformed complexes:

```bash
bash Tests/test_molart_viewer.sh
```

It renders every pinned style, checks nonblank pixel output, source-coordinate
fingerprints, PDB/mmCIF, per-chain options, explicit Art mode, camera interaction,
PNG export, cycle scrubbing, selector disposal/recreation and stale-input refusal.
No private workspace or scientific inference is used. This requires a desktop
WebKit/WebGL2 session; upstream Node parser/geometry tests run separately.
