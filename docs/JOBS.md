# Jobs, progress and recovery

All workspaces share one execution queue. Jobs submitted by the app, CLI and MCP use the same broker. **Add to Queue** saves the request while another job is active. You can give the run a name to find it again in Activity. Each submission has its own job identity.

Open **Jobs** and choose **Show run** or **Progress & logs**. The scientific stage and completed units show progress. A heartbeat shows that a process responded. Resource samples describe a process at a point in time. A quiet engine log alone does not establish that a run has stalled.

**Cancel** removes a waiting job. **Stop** interrupts active work and preserves completed checkpoints. For a supported interrupted workflow, choose **Resume** to continue from verified work with the original inputs, code and settings. To change the scientific request, submit a new job.

## When a job needs attention

1. Open its log and read the first stage-specific error. Check model availability, input files and the memory review.
2. If Studio reports a stale worker, use **Check & clean up…** to inspect the processes associated with that job before acting. A process inspection failure is not evidence that the process exited.
3. For a failed engine download, return to **Engines** and retry the component. Use **Show files** to inspect saved outputs and logs. Remove confidential information before sharing a diagnostic.

[Memory and performance](PERFORMANCE.md) · [Results and storage](RESULTS.md) · [Contact support](../SUPPORT.md)
