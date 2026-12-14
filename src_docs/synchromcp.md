# synchromcp — Tool Guide

One config file to rule all AI tools. `synchromcp` keeps your MCP server
configurations in sync across every AI app on your machine so you never
forget to add a new server to Cursor after adding it to Claude Desktop.

______________________________________________________________________

## Supported apps

| App                       | macOS path                                                                               | Windows path                                  | Linux path                                    | Format   |
| ------------------------- | ---------------------------------------------------------------------------------------- | --------------------------------------------- | --------------------------------------------- | -------- |
| Claude Desktop            | `~/Library/Application Support/Claude/claude_desktop_config.json`                        | `%APPDATA%\Claude\claude_desktop_config.json` | `~/.config/Claude/claude_desktop_config.json` | JSON     |
| Claude Code               | `~/.claude.json`                                                                         | `~/.claude.json`                              | `~/.claude.json`                              | JSON     |
| Cursor                    | `~/.cursor/mcp.json`                                                                     | `~/.cursor/mcp.json`                          | `~/.cursor/mcp.json`                          | JSON     |
| BoltAI                    | `~/.boltai/mcp.json`                                                                     | —                                             | —                                             | JSON     |
| Gemini CLI                | `~/.gemini/settings.json`                                                                | `~/.gemini/settings.json`                     | `~/.gemini/settings.json`                     | JSON     |
| Codex CLI                 | `~/.codex/config.toml`                                                                   | `~/.codex/config.toml`                        | `~/.codex/config.toml`                        | **TOML** |
| Jan                       | `~/jan/mcp_config.json`                                                                  | `~/jan/mcp_config.json`                       | `~/jan/mcp_config.json`                       | JSON     |
| Factory                   | `~/.factory/mcp.json`                                                                    | `~/.factory/mcp.json`                         | `~/.factory/mcp.json`                         | JSON     |
| Void Editor               | `~/.void-editor/mcp.json`                                                                | `~/.void-editor/mcp.json`                     | `~/.void-editor/mcp.json`                     | JSON     |
| llxprt                    | `~/.llxprt/settings.json`                                                                | `~/.llxprt/settings.json`                     | `~/.llxprt/settings.json`                     | JSON     |
| Qwen                      | `~/.qwen/settings.json`                                                                  | `~/.qwen/settings.json`                       | `~/.qwen/settings.json`                       | JSON     |
| Gemini Antigravity        | `~/.gemini/antigravity/mcp_config.json`                                                  | same                                          | same                                          | JSON     |
| VSCode Kilo Code          | `…/Code/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json`                | same under `%APPDATA%`                        | same under `~/.config`                        | JSON     |
| VSCode Roo Code           | `…/Code/User/globalStorage/rooveterinaryinc.roo-cline/settings/mcp_settings.json`        | same                                          | same                                          | JSON     |
| VSCode Insiders Kilo Code | `…/Code - Insiders/…/mcp_settings.json`                                                  | same                                          | same                                          | JSON     |
| VSCode Insiders Roo Code  | `…/Code - Insiders/…/mcp_settings.json`                                                  | same                                          | same                                          | JSON     |
| Cursor Kilo Code          | `…/Cursor/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json`              | same                                          | same                                          | JSON     |
| Cursor Roo Code           | `…/Cursor/User/globalStorage/rooveterinaryinc.roo-cline/settings/mcp_settings.json`      | same                                          | same                                          | JSON     |
| Antigravity Kilo Code     | `…/Antigravity/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json`         | same                                          | same                                          | JSON     |
| Antigravity Roo Code      | `…/Antigravity/User/globalStorage/rooveterinaryinc.roo-cline/settings/mcp_settings.json` | same                                          | same                                          | JSON     |

Only files that **already exist on disk** are discovered; missing targets are
skipped silently. To list exactly what will be found on your machine, run
`synchromcp list` before syncing.

______________________________________________________________________

## Dry-run vs apply

Always preview before writing. The `--dry-run` flag shows exactly what would
change without touching any files.

```bash
# 1. Preview — prints a table of what would be updated, zero writes
synchromcp sync --dry-run

# 2. Apply — writes the mcpServers block to every discovered target
synchromcp sync
```

Both commands print the same results table. In dry-run mode the **Status**
column shows `Would update (dry run)`; in apply mode it shows `Updated successfully`. Any target that fails (permission error, parse error) shows
`FAIL` in either mode.

**Rule of thumb:** run `--dry-run` whenever you change the source config or
run `synchromcp` on a new machine for the first time.

______________________________________________________________________

## JSON vs TOML

Most apps store MCP configs as JSON with a `mcpServers` key at the root:

```json
{
  "mcpServers": {
    "my-server": {
      "command": "npx",
      "args": ["-y", "@my/server"]
    }
  }
}
```

**Codex CLI** uses TOML at `~/.codex/config.toml` with a `mcp_servers` key
(snake_case) and TOML table syntax:

```toml
[mcp_servers.my-server]
command = "npx"
args = ["-y", "@my/server"]
```

`synchromcp` handles the translation automatically:

- When the *source* is JSON and the *target* is Codex CLI (TOML), it converts
  `mcpServers` → `mcp_servers` and camelCase field names → snake_case.
- When the *source* is Codex CLI (TOML) and the targets are JSON apps, it
  converts `mcp_servers` → `mcpServers` and snake_case → camelCase.
- The format of each target is determined by the file extension (`.json` vs
  `.toml`); you never have to specify it manually.

______________________________________________________________________

## Backup strategy

`synchromcp` does **not** create automatic backups. Before running a sync
on a machine where the target files already contain important configuration,
back them up first:

```bash
# Quick snapshot — copy all discovered config files to a timestamped directory
BACKUP_DIR=~/.mcp-backup/$(date +%Y%m%d-%H%M%S)
mkdir -p "$BACKUP_DIR"

synchromcp list 2>/dev/null \
  | grep -oE '~[^ ]+|/[^ ]+\.(json|toml)' \
  | while read -r f; do
      cp -v "$f" "$BACKUP_DIR/" 2>/dev/null || true
    done

echo "Backed up to $BACKUP_DIR"
```

Alternatively, if your config files live inside a directory that is already
tracked by git or synced to iCloud / Dropbox, you have an implicit backup.

**What synchromcp preserves:** only the `mcpServers` (or `mcp_servers`) block
is replaced. Every other key in every target file — themes, keybindings,
telemetry settings, extension preferences — is left untouched. The only data
at risk is the existing `mcpServers` block in the target.

______________________________________________________________________

## Troubleshooting

**"No MCP config files found"** — The app you expected to see is either not
installed or its config file has not been created yet. Open the app and add at
least one MCP server manually so the config file is created; then re-run
`synchromcp list`.

**"Source file not found"** — Claude Desktop (the default source) is not
installed or has never had an MCP server added. Point synchromcp at a
different source with `--source`:

```bash
synchromcp sync --source ~/.cursor/mcp.json
```

**"Permission denied"** — The target file is owned by another user or is
read-only. Fix ownership or permissions before syncing:

```bash
chmod u+w /path/to/target.json
```

**"invalid JSON syntax" / "invalid TOML syntax"** — The *source* config file
contains a parse error. Use `synchromcp validate` to diagnose it:

```bash
synchromcp validate ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

Fix the syntax error in your editor (most editors will show the line number
from the error message), then re-run sync.
