# Work with an AI assistant

Open **AI** in the toolbar or **Settings → AI assistants**. Choose **Read only** for inspection or read-and-run for planning and execution, register your client, then choose **Test Studio bridge**. Reconnect the client after changing the registration or updating Studio.

A useful first request is “Open the saved T4 lysozyme prediction, identify the model and alignment used, and show me its confidence record.” The assistant can inspect local runs with read access. Submitting a calculation requires run access. Installation and repair use a separate administrative profile, normally disabled.

For a new campaign, ask the assistant to discover installed capabilities, consult the workflow guide, review the inputs and estimated work, and start the agreed plan. It submits the immutable plan ID and digest to the same queue as the app. After completion, ask for the observed scores, which structure supplied them and the saved run ID. You can inspect the same run in Studio.

## Client configuration and skills

The installed `studio-mcp --profile read` and `studio-mcp --profile run` are separate local servers. Use `studioctl doctor` to check their installation. A client that supports skills can load the entire [Studio operating skill](../Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/SKILL.md). Other clients can read `iprotein://skills/studio` and call `workflow_guide`. Skills describe tool use; the server profile determines access.

Optional RCSB discovery queries an external service for public structures. Verify the entry, biological assembly, chains and residue numbering before using a result. The assistant’s provider may receive your prompt and tool results even when inference runs on your Mac.

[Privacy](../PRIVACY.md) · [Headless setup](reference/HEADLESS_INSTALL.md) · [MCP transport and remote access](../Sources/iProteinStudio/Resources/pipeline/mcp/README.md)
