# Working on iProteinStudio

Follow [Contributing](CONTRIBUTING.md) for builds, tests and documentation. Consult [Architecture](docs/developer/ARCHITECTURE.md) before changing workflow ownership or execution.

Keep model settings, input identities, immutable plans, the shared queue and restartable checkpoints consistent across the app, CLI and MCP. Preserve upstream notices and keep model weights, credentials and private research out of the repository.

For operating a workflow, use the [bundled skill](Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/SKILL.md).
