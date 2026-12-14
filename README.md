# synchromcp

Keep your MCP server configurations in sync across every AI app on your machine — without copying JSON by hand.

## The problem

MCP (Model Context Protocol) lets AI apps like Claude Desktop, Cursor, and VSCode extensions talk to external tools: databases, file systems, APIs. But every app stores its MCP config in a different place, and sometimes in a different format:

- **Claude Desktop:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Cursor:** `~/.cursor/mcp.json`
- **Codex CLI:** `~/.codex/config.toml` (TOML, not JSON!)
- **VSCode extensions:** buried deep in `globalStorage`

Add a new MCP server in Claude, forget to add it in Cursor, and now half your tools are missing depending on which app you're in.

## The solution

`synchromcp` treats one config file (Claude Desktop by default) as the source of truth and copies the `mcpServers` block to every other detected app on your system — without touching anything else in those files.

```bash
# See what will change first
synchromcp sync --dry-run

# Apply
synchromcp sync
```

## Install

```bash
pip install mcp-synchro
# or (recommended):
uv tool install mcp-synchro
```

> **Note:** the PyPI package name is `mcp-synchro`. The repository and
> internal module name remain `synchromcp`.

## Commands

### `list` — show discovered config files

```bash
synchromcp list
```

```
Found 6 MCP config files:
  [source] ~/Library/Application Support/Claude/claude_desktop_config.json
  ~/.cursor/mcp.json
  ~/.codex/config.toml
  ~/.boltai/mcp.json
  ...
```

### `show` — inspect the source config

```bash
synchromcp show
```

Shows the `mcpServers` block that will be synced to targets.

### `sync` — propagate to all targets

```bash
synchromcp sync                          # apply changes
synchromcp sync --dry-run                # preview without writing
synchromcp sync --source ~/.cursor/mcp.json   # use a different source
```

### `sync --mounts` — sync to external volumes

Useful for multi-machine setups: mount a drive from another machine and sync directly to it.

```bash
synchromcp sync --mounts /Volumes/MacMini,/Volumes/Laptop
```

### `validate` — check a config file

```bash
synchromcp validate ~/.boltai/mcp.json
```

## Supported apps

| App              | macOS | Windows | Linux |
| ---------------- | :---: | :-----: | :---: |
| Claude Desktop   |   Y   |    Y    |   Y   |
| Claude Code      |   Y   |    Y    |   Y   |
| Cursor           |   Y   |    Y    |   Y   |
| BoltAI           |   Y   |    —    |   —   |
| Gemini CLI       |   Y   |    Y    |   Y   |
| Codex CLI        |   Y   |    Y    |   Y   |
| Jan              |   Y   |    Y    |   Y   |
| VSCode Kilo Code |   Y   |    Y    |   Y   |
| VSCode Roo Code  |   Y   |    Y    |   Y   |

## JSON vs TOML

Most apps use JSON with a `mcpServers` key:

```json
{
  "mcpServers": {
    "my-server": { "command": "npx", "args": ["-y", "@my/server"] }
  }
}
```

Codex CLI uses TOML with a `mcp_servers` key (snake_case):

```toml
[mcp_servers.my-server]
command = "npx"
args = ["-y", "@my/server"]
```

`synchromcp` translates automatically between JSON and TOML, and between `mcpServers` and `mcp_servers` key conventions.

## How it works

1. Reads the source config (`mcpServers` section only).
1. Discovers all known target config files on the current system.
1. For each target: reads the existing file, replaces only the `mcpServers` (or `mcp_servers`) section, writes the file back. All other data in the target is preserved.

Targets that don't exist yet are skipped silently.

## Architecture

```
src/synchromcp/
├── config.py     # ConfigLocation definitions for each app + OS, discovery logic
├── models.py     # McpServer and McpServersConfig Pydantic models
├── readers.py    # JSON and TOML config readers
├── writers.py    # JSON and TOML config writers (partial update, preserves other keys)
└── sync.py       # Orchestration: load source → discover targets → write each target
```

## Development

```bash
git clone https://github.com/twardoch/synchromcp
cd synchromcp
uv venv && uv pip install -e ".[dev]"
pytest -xvs
```

## License

MIT
