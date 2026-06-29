"""
File writers for JSON and TOML config files.

This module is responsible for writing MCP configurations back to disk. 
It carefully navigates the existing target configuration file and replaces 
*only* the MCP server section (`mcpServers` or `mcp_servers`) while preserving 
every other setting the user has configured in that file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import tomli_w

from synchromcp.config import ConfigLocation, FileType, McpKey
from synchromcp.models import McpServersConfig


def write_json(path: Path, data: dict[str, Any]) -> None:
    """Write dictionary data to a JSON file with pretty formatting."""
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_toml(path: Path, data: dict[str, Any]) -> None:
    """Write dictionary data to a TOML file."""
    with path.open("wb") as f:
        tomli_w.dump(data, f)


def update_mcp_servers(
    data: dict[str, Any],
    mcp_config: McpServersConfig,
    mcp_key: McpKey,
    nested_path: list[str] | None = None,
) -> dict[str, Any]:
    """
    Inject the new MCP server configuration into an existing config dictionary.

    We intentionally copy *only* the `mcpServers` (or `mcp_servers`) block and
    leave every other key in the target file untouched. Apps like Claude Desktop,
    Cursor, and VSCode extensions store unrelated user settings — themes, keybindings,
    telemetry preferences, etc. — in the same config file. Overwriting the whole
    file would silently destroy those settings, which is exactly the class of bug
    that prompted building synchromcp in the first place.

    Args:
        data: The full config data (e.g., from a VSCode settings.json file).
        mcp_config: The new MCP servers to inject.
        mcp_key: The specific key name required by the target app (`mcpServers` or `mcp_servers`).
        nested_path: A list of keys to traverse if the MCP section is buried deep inside the config.

    Returns:
        A deep copy of the config data containing the updated MCP servers.
    """
    key = mcp_key.value
    result = data.copy()

    # Convert the pydantic models back to raw dictionaries, formatted for the target
    if mcp_key == McpKey.SNAKE:
        new_servers = mcp_config.to_toml_dict()
    else:
        new_servers = mcp_config.to_dict()

    if nested_path:
        # Traverse down the nested path, creating empty dicts if they don't exist
        current = result
        for segment in nested_path[:-1]:
            if segment not in current:
                current[segment] = {}
            current = current[segment]

        last_segment = nested_path[-1]
        if last_segment not in current:
            current[last_segment] = {}
        # Apply the update at the final location
        current[last_segment][key] = new_servers
    else:
        # Update at the root level (most common case)
        result[key] = new_servers

    return result


def write_config(
    path: Path,
    data: dict[str, Any],
    mcp_config: McpServersConfig,
    location: ConfigLocation,
) -> None:
    """
    Update a target config file on disk with new MCP servers.

    Reads the existing file data, surgically replaces the MCP server section,
    and writes the combined result back out in the correct format.

    Args:
        path: Path to the target config file on disk.
        data: The existing config data parsed from the file.
        mcp_config: The parsed MCP server configurations from the source file.
        location: The configuration template specifying file type and nesting.
    """
    updated = update_mcp_servers(
        data,
        mcp_config,
        location.mcp_key,
        location.nested_path,
    )

    if location.file_type == FileType.JSON:
        write_json(path, updated)
    else:
        write_toml(path, updated)
