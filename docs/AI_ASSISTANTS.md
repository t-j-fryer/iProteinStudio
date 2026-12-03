# Work with an AI assistant

Open **AI** in the toolbar or **Settings → AI assistants**. Choose **Read only** for inspection or read-and-run for planning and execution, register your client, then choose **Test Studio bridge**. Reconnect the client after changing the registration or updating Studio.

A useful first request is “Open the saved T4 lysozyme prediction, identify the model and alignment used, and show me its confidence record.” The assistant can inspect local runs with read access. Submitting a calculation requires run access. Installation and repair use a separate administrative profile, normally disabled.

For a new campaign, ask the assistant to discover installed capabilities, consult the workflow guide, review the inputs and estimated work, and start the agreed plan. It submits the immutable plan ID and digest to the same queue as the app. After completion, ask for the observed scores, which structure supplied them and the saved run ID. You can inspect the same run in Studio.

## Client configuration and skills

The installed `studio-mcp --profile read` and `studio-mcp --profile run` are separate local servers. Use `studioctl doctor` to check their installation. A client that supports skills can load the entire [Studio operating skill](../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/SKILL.md). Other clients can read `iprotein://skills/studio` and call `workflow_guide`. Skills describe tool use; the server profile determines access.

Optional RCSB discovery queries an external service for public structures. Verify the entry, biological assembly, chains and residue numbering before using a result. The assistant’s provider may receive your prompt and tool results even when inference runs on your Mac.

[Privacy](../PRIVACY.md) · [Headless setup](reference/HEADLESS_INSTALL.md) · [MCP transport and remote access](../Sources/iProteinStudio/Resources/pipeline/mcp/README.md)

For a local terminal session, `studioctl schema COMMAND` shows one deployed
request contract. The terminal offers previews, per-job confirmation and the
same managed results as the bridge. [Terminal walkthrough](CLI.md)

## Try an assistant-driven campaign

Open the demo workspace, provide the bundled T4 lysozyme target and connect a client with the run profile. For example:

> In workspace demo, use the supplied T4 lysozyme structure. Design one 75-residue minibinder around residue 144 of target chain B. Use RFD4, SolubleMPNN and two iterative ESMFold2-Full cycles. Use single sequences. Show me the plan and predicted workload before submitting.

The client discovers the installed tools, reads the RFD4 workflow guide and prepares a plan with the same settings as the [worked CLI request](../examples/minibinder/request.json). The plan should show one starting family and two candidate assessments. Once you approve, the client submits the returned immutable plan ID and digest with `job_start`. Ask it to check the job, inspect the completed run with `results_overview`, and report the best scored candidate, its family, cycle and contacts near the requested site. The saved job can also be opened in Studio. A prediction score alone does not establish contact at the requested site.
