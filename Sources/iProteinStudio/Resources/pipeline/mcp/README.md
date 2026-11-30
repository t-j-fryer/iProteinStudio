# iProteinStudio MCP bridge

The installed `studio-mcp` runs a local stdio server. Use the [operating skill](skills/iprotein-studio/SKILL.md) for workflow discovery, planning and results review. The connected server’s tool schemas identify the available operations. Registration and model installation are separate.

## Profiles

- `read`: engine detection, projects, run status and bounded result queries.
- `run`: all read capabilities plus immutable preflight plans,
  content-addressed imports, scientific jobs, cancellation and resume. A single
  run-profile conversation can therefore inspect its outputs without changing
  servers.
- `admin`: engine install/repair and checksum-constrained storage maintenance.
  It is not configured by default.

Each client starts its own local stdio process. Durable worker processes and the
shared `~/.iproteinstudio/agent/execution.lock` serialize environment changes
and Apple-GPU campaigns across native GUI, MCP and `studioctl.py` clients.
Closing a client does not terminate the job. Requests share the durable queue;
normal worker startup does not probe macOS's shared GPU temporary storage.

## Configure clients

Normal users do this from **iProteinStudio → AI** or **Settings → AI
assistants**. The app presents the access level and adds/removes only Studio's
entries for Codex or Claude Desktop. No terminal is required.

The commands below are retained for automation and diagnosis.

From the staged installation:

```bash
"$NANOHUNTER_ROOT/components/control/current/python/bin/python3" "$NANOHUNTER_ROOT/mcp/configure.py" \
  --client both --scope project --project-root /path/to/a/trusted/project
```

This is a dry run. Add `--write` after reviewing it. The command writes only a
marked iProteinStudio section to Codex TOML and merges only
`iproteinstudio-*` entries in Claude's `.mcp.json`.

The normal profiles are `read,run`. Installing `admin` additionally requires an
explicit `IPROTEINSTUDIO_ENABLE_ADMIN_MCP=1` environment variable.

`--client codex --scope user` configures clients that share Codex's user
configuration. `--client claude-desktop --scope user` safely merges Claude
Desktop's JSON. The historical `claude` name means Claude Code; it remains
available separately because Claude Code and Claude Desktop do not use the same
registration route.

Verify the staged bridge without starting a model:

```bash
"$NANOHUNTER_ROOT/components/control/current/python/bin/python3" "$NANOHUNTER_ROOT/mcp/studioctl.py" doctor
```

## ChatGPT and a phone

`remote_gateway.py` provides the local half of an opt-in remote connection. It
uses the same MCP implementation and durable job broker, permits only `read` or
`run`, binds to loopback, requires a random mode-0600 capability credential and
keeps the Mac awake only while enabled. The secret is accepted as a bearer token
or as the unguessable endpoint path for clients that support no-auth custom MCP
URLs.

Every start rotates the capability URL. A previously shared read-only URL can
therefore never acquire `run` privileges after the gateway is restarted with a
different profile.

The gateway deliberately does **not** publish itself. ChatGPT executes remote
tools from OpenAI infrastructure, so a trusted HTTPS tunnel or hosted relay must
forward to the loopback port. The full secret URL can appear in proxy logs and
must be treated like a password. Stop or rotate the gateway to revoke it. Never
forward the bare local port, and never expose the `admin` profile remotely.

For diagnosis:

```bash
"$NANOHUNTER_ROOT/components/control/current/python/bin/python3" "$NANOHUNTER_ROOT/mcp/remote_gateway.py" status
"$NANOHUNTER_ROOT/components/control/current/python/bin/python3" "$NANOHUNTER_ROOT/mcp/remote_gateway.py" start --profile read
"$NANOHUNTER_ROOT/components/control/current/python/bin/python3" "$NANOHUNTER_ROOT/mcp/remote_gateway.py" stop
"$NANOHUNTER_ROOT/components/control/current/python/bin/python3" "$NANOHUNTER_ROOT/mcp/remote_gateway.py" rotate-token
```
