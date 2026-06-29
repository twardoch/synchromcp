# Changelog

All notable changes to this project will be documented in this file.

> **Package naming note for the maintainer:** `pip install synchromcp` returns
> "No matching distribution found" — the `synchromcp` name is not registered
> on PyPI. The currently published package is `mcp-synchro` (versions 1.0.0–1.0.5).
> Before the next release, either register `synchromcp` on PyPI or update
> `pyproject.toml` to use `name = "mcp-synchro"` so that the repository name
> and the PyPI name agree. Do not rename without checking downstream users of
> `mcp-synchro`.

## [Unreleased]

### Added

- `src_docs/synchromcp.md` — tool-specific guide covering: supported-apps
  table (20 apps × 3 platforms), dry-run vs apply workflow, JSON vs TOML
  format differences and automatic translation, and a backup strategy with
  a shell snippet.
- `src_docs/STYLE_GUIDE.md` — code, test, documentation, commit-message, and
  release conventions for contributors.

### Changed

- `src/synchromcp/sync.py` — `load_source` now wraps `read_config` in a
  try/except that catches `json.JSONDecodeError` and `tomllib.TOMLDecodeError`
  and re-raises each as a `ValueError` with a human-readable message
  ("invalid JSON syntax" / "invalid TOML syntax") instead of a raw traceback.
  The error is also propagated cleanly through `sync_configs` into the CLI
  results table.
- `src/synchromcp/writers.py` — `update_mcp_servers` docstring now explains
  *why* only the `mcpServers` block is replaced (to preserve unrelated
  per-app settings stored in the same file).
- `src/synchromcp/config.py` — `_expand_for_base` now has per-platform inline
  comments explaining the `{home}`, `{appdata}`, and `{config}` placeholder
  semantics, including the Windows external-mount fallback logic.

### Tests

- Added `test_load_source_malformed_json_aborts_with_clear_message` — verifies
  that a source file with broken JSON raises `ValueError` matching "invalid JSON".
- Added `test_load_source_malformed_toml_aborts_with_clear_message` — verifies
  that a source file with broken TOML raises `ValueError` matching "invalid TOML".
- Total: 61 tests, 0 failures.

### Added

- Initial implementation of `synchromcp` package
- CLI commands: `list`, `show`, `sync`, `validate`, `schema`
- Support for 20+ AI app MCP config locations on macOS, Windows, and Linux
- Pydantic models for MCP server validation
- JSON and TOML config file support
- `--mounts` option for syncing to external volumes
- `--dry-run` option for previewing changes
- Comprehensive test suite with 32 tests
- GitHub Actions CI/CD workflows
- Type hints and mypy strict mode
- Zensical-based documentation build from `src_docs` to `docs`
- `build.sh` script that builds the Python package and docs
- CI and release workflows updated to run the docs build
