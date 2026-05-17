"""
File readers for JSON and TOML config files.

Provides utilities to read application configuration files and extract just the 
MCP server definitions (`mcpServers` or `mcp_servers`). It gracefully handles 
files where the MCP configuration is deeply nested.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

from synchromcp.config import ConfigLocation, FileType, McpKey
from synchromcp.models import McpServersConfig


def read_json(path: Path) -> dict[str, Any]:
    """Read a JSON file and return its contents as a dictionary."""
    with path.open("r", encoding="utf-8") as f:
        result: dict[str, Any] = json.load(f)
        return result


def read_toml(path: Path) -> dict[str, Any]:
    """Read a TOML file and return its contents as a dictionary."""
    with path.open("rb") as f:
        return tomllib.load(f)


def extract_mcp_servers(
    data: dict[str, Any],
    mcp_key: McpKey,
    nested_path: list[str] | None = None,
) -> dict[str, Any] | None:
    """
    Locate and extract the MCP servers block from a raw configuration dictionary.

    Args:
        data: The full configuration dictionary parsed from the file.
        mcp_key: The expected key name (`mcpServers` for JSON, `mcp_servers` for TOML).
        nested_path: A list of keys to traverse if the MCP config isn't at the root level.

    Returns:
        The dictionary containing the MCP servers, or None if the key isn't found.
    """
    key = mcp_key.value

    if nested_path:
        # Walk down the dictionary tree using the nested path
        current = data
        for segment in nested_path:
            if isinstance(current, dict) and segment in current:
                current = current[segment]
            else:
                return None
        if isinstance(current, dict) and key in current:
            result: dict[str, Any] = current[key]
            return result
        return None

    # Standard case: the key is at the root of the file
    if key in data:
        result = data[key]
        return result
    return None


def read_config(
    path: Path,
    location: ConfigLocation,
) -> tuple[dict[str, Any], McpServersConfig | None]:
    """
    Read a configuration file from disk and parse its MCP servers.

    Loads the entire file so we can preserve it later during sync, extracts the 
    MCP section, and validates it against our Pydantic models.

    Args:
        path: Path to the configuration file on disk.
        location: Information about the file format and expected schema structure.

    Returns:
        A tuple containing:
        1. The raw parsed dictionary of the *entire* file.
        2. A validated `McpServersConfig` object, or None if the file was invalid 
           or contained no MCP servers.
    """
    if location.file_type == FileType.JSON:
        data = read_json(path)
    else:
        data = read_toml(path)

    mcp_data = extract_mcp_servers(data, location.mcp_key, location.nested_path)

    if mcp_data is None:
        return data, None

    try:
        config = McpServersConfig.from_dict(mcp_data)
        return data, config
    except Exception:
        # If the structure is invalid or corrupt, return None and fail gracefully
        return data, None
