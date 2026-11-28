# Biotin exposure analysis, iProteinStudio 0.2.47

These archived scripts analyse saved outputs from the original
[single-particle replay](https://github.com/t-j-fryer/iProteinStudio/tree/v0.2.47-beta/Validation/experiments/biotin_single_particle_v1)
and [guidance replay](https://github.com/t-j-fryer/iProteinStudio/tree/v0.2.47-beta/Validation/experiments/biotin_guidance_replay_v1).
The linked manifests identify the input cohorts and their software environment.
The full analyses require the frozen run inputs and outputs described there.

Run `python3 Tests/test_exposure_trace_analysis.py` from the repository root to
check the retrospective policy calculation against an inert fixture. The check
verifies how recovered trajectories and persistent failures were counted.
