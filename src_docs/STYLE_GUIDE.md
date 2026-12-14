# synchromcp Style Guide

Rules for code, documentation, and configuration in this repository.

______________________________________________________________________

## Python code

- **Python version:** 3.11+. Use stdlib `tomllib` (not `tomli`) and built-in
  `Path.home()`. No `typing.Optional` — use `X | None`.
- **Type hints:** every public function must have full type annotations,
  including return types. `Any` is allowed only at I/O boundaries (raw JSON /
  TOML dicts).
- **Line length:** 88 characters (ruff default).
- **Imports:** isort-style grouping enforced by ruff (stdlib → third-party →
  local). Relative imports are not used; always `from synchromcp.x import y`.
- **Docstrings:** Google-style. Explain *why*, not just *what*. One-sentence
  summary line, blank line, then extended prose and `Args:` / `Returns:` /
  `Raises:` sections when non-obvious.
- **Data classes:** use `@dataclass` for plain data containers (e.g.,
  `ConfigLocation`, `DiscoveredConfig`, `SyncResult`). Use Pydantic `BaseModel`
  when external data needs validation (e.g., `McpServer`, `McpServersConfig`).
- **Error messages:** must be human-readable. Include the file path and a plain
  English description of the problem. Never expose raw exception type names in
  user-facing output.
- **Linting / formatting:** `ruff check` + `ruff format`. Run before every
  commit. CI enforces this.
- **Type checking:** `mypy --strict`. All public modules must be clean under
  strict mode.

______________________________________________________________________

## Tests

- **Framework:** pytest. Test files match `tests/test_*.py`.
- **Naming:** `test_<function>_when_<condition>_then_<result>` where the
  condition and result parts are optional but encouraged for non-trivial cases.
- **Fixtures:** use `tmp_path` (pytest built-in) for any test that writes to
  disk. Never write to the real filesystem or real home directory.
- **Mocking:** prefer `unittest.mock.patch` for external dependencies
  (filesystem discovery, default-source lookup). Keep mocks minimal — only
  mock what the test actually needs to control.
- **Coverage bar:** keep all code paths covered. Add a test whenever a new
  code branch is added.
- **No duplicate class names:** each test class name must be unique within a
  module. Two `TestLoadSource` classes in the same file is a bug — the second
  silently shadows the first.

______________________________________________________________________

## Documentation (src_docs/)

- **Format:** Markdown, rendered by zensical (configured in `zensical.toml`).
  Source lives in `src_docs/`, output goes to `docs/`.
- **Voice:** second person ("you"), present tense, active voice. Short
  sentences. No jargon beyond MCP terminology.
- **Code blocks:** always include a language hint (```` ```bash ````, ```` ```json ````,
  ```` ```toml ````, ```` ```python ````).
- **Tables:** used for reference data (supported apps, option flags). Keep
  cells short; wrap long paths with `…` abbreviations.
- **File naming:** `kebab-case.md` for general pages,
  `UPPER_CASE.md` for meta files (README, STYLE_GUIDE, CHANGELOG).

______________________________________________________________________

## Configuration files

- **pyproject.toml:** single source of truth for project metadata, build
  config, ruff, mypy, and pytest settings. Do not duplicate settings across
  multiple config files.
- **zensical.toml:** docs build configuration only (`docs_dir`, `site_dir`,
  `site_name`). No other settings belong here.
- **JSON target files:** written with 2-space indentation and a trailing
  newline. Never use tab indentation.
- **TOML target files:** written by `tomli-w`. Key ordering follows TOML spec;
  no manual reordering needed.

______________________________________________________________________

## Commit messages

- **Format:** `<type>: <imperative summary>` (50 chars or fewer for the
  subject line).
- **Types:** `feat`, `fix`, `docs`, `test`, `refactor`, `chore`.
- **Body:** explain *why* the change was made, not what files were edited.
  Reference the behaviour before and after if it affects users.
- **No "WIP" commits** on `main`. Squash before merging.

______________________________________________________________________

## Release process

1. Merge all changes to `main` with green CI.
1. Tag: `git tag vX.Y.Z` (semantic versioning, `hatch-vcs` derives the
   package version from the tag automatically).
1. Push the tag: `git push origin vX.Y.Z`.
1. The release CI workflow publishes to PyPI.

> **Package naming note:** `synchromcp` is the name used in this repository
> and in `pyproject.toml`. As of 2026-06, the PyPI package `synchromcp` does
> not exist; the published package is `mcp-synchro`. The maintainer should
> resolve this discrepancy before the next release — either register
> `synchromcp` on PyPI or rename the project in `pyproject.toml` to
> `mcp-synchro` to match the existing published package.
