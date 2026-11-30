# Performance and memory

The Mac’s CPU and GPU share physical memory. Count all residues in the assembly, including copies of a chain. Check the selected predictor, sample count, MSA and any templates or ligand before comparing your workload with a recorded measurement.

At submission the app shows the estimated peak and its uncertainty when a profile matches. **Proceed** records consent for that particular request and **Cancel** leaves it unqueued. An unknown profile has no calibrated estimate. CLI and MCP use explicit plan policies and validate them at planning and dispatch.

Keep the Mac connected to power during long jobs and record its power mode and other workloads when comparing times. Process footprint, allocator cache, system pressure and system swap measure different things. A cache limit is not a limit on total RAM. The reference measurements came from an M4 Max and do not guarantee completion on a smaller Mac.

[Measured footprints](reference/MEMORY_BENCHMARK.md) · [Admission policy and calibrated ranges](reference/MEMORY_SAFETY.md) · [Prediction profiles](PREDICTION_PROFILES.md)

## Read the submission review

Check the maximum total residues, number of chains, model variant, chunk/cache settings and concurrency against the matched profile. The review reports the estimate and its uncertainty for the covered workload. A measurement at a single length applies to that length. A ligand, template, different sampling profile or larger assembly may have no qualified estimate. An explicit override records the decision for that job; it does not extend the calibrated range. After the run, use the sampled process footprint and its completeness to compare actual demand with the estimate.
