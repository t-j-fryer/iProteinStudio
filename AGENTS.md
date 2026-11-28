# Working on iProteinStudio

iProteinStudio brings protein prediction, design and iterative search workflows
to Apple silicon through the app, CLI and MCP. See [Contributing](CONTRIBUTING.md)
for build and review practices and [Architecture](docs/ARCHITECTURE.md) for ownership.

- Preserve the scientific meaning of inputs, defaults and outputs. Keep declared
  model selection, scoring and provenance explicit across entry points.
- Preserve the shared execution lease, immutable plans, retained runtimes and
  restartable checkpoints. Exercise changes through the normal entry points.
- Base performance claims on measured results with hardware, versions and
  settings recorded in the [public evidence index](docs/EVIDENCE.md).
- Preserve upstream notices, licenses and source attribution. Keep model weights,
  private data, local paths and credentials out of the public tree.
- Run `swift build` and relevant [tests](docs/TESTING.md). Verify app, CLI and MCP
  behavior where they share a workflow.

For operating Studio, use the [bundled skill](Sources/iProteinStudio/Resources/pipeline/mcp/skills/iprotein-studio/SKILL.md)
and the [assistant guide](docs/AI_ASSISTANTS.md).
