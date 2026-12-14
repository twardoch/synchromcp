"""
Config file discovery and platform-specific paths.

This module stores a registry of known MCP applications and where they keep
their configuration files across macOS, Windows, and Linux. It handles expanding
these templates into actual file paths on the local system or external drives.
"""

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class FileType(Enum):
    """
    The format of the configuration file.

    Most apps use JSON. Codex CLI uses TOML.
    """

    JSON = "json"
    TOML = "toml"


class McpKey(Enum):
    """
    The syntax used for the top-level MCP key.

    JSON configs use `mcpServers`. TOML configs use `mcp_servers`.
    """

    CAMEL = "mcpServers"  # JSON files
    SNAKE = "mcp_servers"  # TOML files


@dataclass
class ConfigLocation:
    """
    A template mapping an app to its configuration file location.

    Attributes:
        app_name: Display name of the application (e.g., "Cursor").
        path_template: The path containing placeholders (`{home}`, `{appdata}`, `{config}`)
            that will be replaced with OS-specific directories at runtime.
        file_type: Whether the file is JSON or TOML.
        mcp_key: Whether the file expects `mcpServers` or `mcp_servers`.
        nested_path: List of keys if the MCP config is nested inside other JSON objects
            rather than living at the root level. None if at the root.
    """

    app_name: str
    path_template: str
    file_type: FileType
    mcp_key: McpKey
    nested_path: list[str] | None = None

    def expand_path(self, home: Path, mounts: list[Path] | None = None) -> list[Path]:
        """
        Evaluate the path template into actual, existing filesystem paths.

        Replaces placeholders with real paths for the current OS. If `mounts` are
        provided (e.g., connected external drives), evaluates paths on those drives too.
        Only returns paths that physically exist on disk.

        Args:
            home: The user's home directory.
            mounts: Optional list of mount points to search.

        Returns:
            A list of valid, existing `Path` objects.
        """
        paths: list[Path] = []
        bases = [home]
        if mounts:
            bases.extend(mounts)

        for base in bases:
            expanded = self._expand_for_base(base, home)
            if expanded and expanded.exists():
                paths.append(expanded)

        return paths

    def _expand_for_base(self, base: Path, home: Path) -> Path | None:
        """
        Generate a path by injecting OS-specific directories into the template.

        Each path template uses three placeholders:
        - ``{home}``    — the user's home directory (or mount-point root when scanning
                          external drives; always equals ``base``)
        - ``{appdata}`` — the platform convention for per-user application data:
                            macOS  → ``~/Library/Application Support``
                            Windows → ``%APPDATA%`` (usually ``AppData\\Roaming``);
                                      falls back to a relative path on external mounts
                                      because ``%APPDATA%`` always points at the *local*
                                      user, not the mounted user's directory
                            Linux  → ``~/.config``
        - ``{config}``  — identical to ``{appdata}`` on Windows and Linux; on macOS
                          it is ``~/.config`` (separate from Application Support) so
                          that apps following XDG conventions on macOS are also found

        Returns None if the template uses an unrecognised placeholder (KeyError),
        which prevents a hard crash when new placeholders are added later.
        """
        template = self.path_template

        # Detect the host OS once per expansion call.
        system: str = platform.system()

        if system == "Darwin":  # macOS
            # macOS stores GUI-app data under ~/Library/Application Support.
            appdata: Path = base / "Library" / "Application Support"
            # Some CLI tools respect XDG on macOS and use ~/.config instead.
            config: Path = base / ".config"
        elif system == "Windows":
            # On the *local* machine we prefer the real %APPDATA% path so we
            # honour roaming profiles and custom APPDATA redirections.
            # On external mounts we cannot use the local %APPDATA% value because
            # it points at the *local* user, so we build a conventional path
            # relative to the mount root instead.
            if base == home:
                appdata = Path(
                    os.environ.get("APPDATA", str(base / "AppData" / "Roaming"))
                )
            else:
                appdata = base / "AppData" / "Roaming"
            config = appdata  # Windows has no XDG-style ~/.config
        else:  # Linux and other POSIX systems
            # Linux follows XDG Base Directory Specification: app data goes in
            # ~/.config (or $XDG_CONFIG_HOME, which we don't chase here because
            # the template paths already embed the conventional default).
            appdata = base / ".config"
            config = base / ".config"

        try:
            path_str = template.format(
                home=str(base),
                appdata=str(appdata),
                config=str(config),
            )
            return Path(path_str).expanduser()
        except KeyError:
            # Template contains an unknown placeholder — skip gracefully rather
            # than crashing so that future template additions don't break old code.
            return None


# Registry of known AI applications and their MCP config file paths
KNOWN_LOCATIONS: list[ConfigLocation] = [
    # Claude Desktop
    ConfigLocation(
        app_name="Claude Desktop",
        path_template="{appdata}/Claude/claude_desktop_config.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Claude Code (user settings)
    ConfigLocation(
        app_name="Claude Code",
        path_template="{home}/.claude.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Cursor
    ConfigLocation(
        app_name="Cursor",
        path_template="{home}/.cursor/mcp.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # BoltAI
    ConfigLocation(
        app_name="BoltAI",
        path_template="{home}/.boltai/mcp.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Gemini CLI
    ConfigLocation(
        app_name="Gemini CLI",
        path_template="{home}/.gemini/settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Codex CLI (uses TOML instead of JSON)
    ConfigLocation(
        app_name="Codex CLI",
        path_template="{home}/.codex/config.toml",
        file_type=FileType.TOML,
        mcp_key=McpKey.SNAKE,
    ),
    # Jan
    ConfigLocation(
        app_name="Jan",
        path_template="{home}/jan/mcp_config.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Factory
    ConfigLocation(
        app_name="Factory",
        path_template="{home}/.factory/mcp.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Void Editor
    ConfigLocation(
        app_name="Void Editor",
        path_template="{home}/.void-editor/mcp.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # llxprt
    ConfigLocation(
        app_name="llxprt",
        path_template="{home}/.llxprt/settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Qwen
    ConfigLocation(
        app_name="Qwen",
        path_template="{home}/.qwen/settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Gemini Antigravity
    ConfigLocation(
        app_name="Gemini Antigravity",
        path_template="{home}/.gemini/antigravity/mcp_config.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # VSCode Kilo Code
    ConfigLocation(
        app_name="VSCode Kilo Code",
        path_template="{appdata}/Code/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # VSCode Roo Code
    ConfigLocation(
        app_name="VSCode Roo Code",
        path_template="{appdata}/Code/User/globalStorage/rooveterinaryinc.roo-cline/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # VSCode Insiders Kilo Code
    ConfigLocation(
        app_name="VSCode Insiders Kilo Code",
        path_template="{appdata}/Code - Insiders/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # VSCode Insiders Roo Code
    ConfigLocation(
        app_name="VSCode Insiders Roo Code",
        path_template="{appdata}/Code - Insiders/User/globalStorage/rooveterinaryinc.roo-cline/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Cursor Kilo Code
    ConfigLocation(
        app_name="Cursor Kilo Code",
        path_template="{appdata}/Cursor/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Cursor Roo Code
    ConfigLocation(
        app_name="Cursor Roo Code",
        path_template="{appdata}/Cursor/User/globalStorage/rooveterinaryinc.roo-cline/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Antigravity Kilo Code
    ConfigLocation(
        app_name="Antigravity Kilo Code",
        path_template="{appdata}/Antigravity/User/globalStorage/kilocode.kilo-code/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
    # Antigravity Roo Code
    ConfigLocation(
        app_name="Antigravity Roo Code",
        path_template="{appdata}/Antigravity/User/globalStorage/rooveterinaryinc.roo-cline/settings/mcp_settings.json",
        file_type=FileType.JSON,
        mcp_key=McpKey.CAMEL,
    ),
]


@dataclass
class DiscoveredConfig:
    """
    A single target config file discovered on the local system.
    Ties the abstract `ConfigLocation` definition to a real `Path` on disk.
    """

    location: ConfigLocation
    path: Path


def discover_configs(
    mounts: list[str] | None = None,
) -> list[DiscoveredConfig]:
    """
    Scan the file system for all known MCP config files.

    Args:
        mounts: External volume paths to scan in addition to the user's home directory.

    Returns:
        List of DiscoveredConfig objects mapping actual files on disk.
    """
    home = Path.home()
    mount_paths = [Path(m) for m in mounts] if mounts else None

    discovered: list[DiscoveredConfig] = []

    for location in KNOWN_LOCATIONS:
        paths = location.expand_path(home, mount_paths)
        for path in paths:
            discovered.append(DiscoveredConfig(location=location, path=path))

    return discovered


def get_default_source() -> Path | None:
    """
    Find the default source config file.

    By default, synchromcp treats Claude Desktop as the canonical source of truth
    for MCP configurations. Returns the path if it exists, otherwise None.
    """
    home = Path.home()
    for location in KNOWN_LOCATIONS:
        if location.app_name == "Claude Desktop":
            paths = location.expand_path(home)
            if paths:
                return paths[0]
    return None
