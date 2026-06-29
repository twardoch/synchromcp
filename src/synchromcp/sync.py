"""
Sync logic for MCP configurations.

This module orchestrates the process of finding the source MCP configuration, 
discovering target configuration files across the system, and writing the 
source's `mcpServers` data into each target file while preserving the targets' 
existing outer structure.
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from synchromcp.config import (
    ConfigLocation,
    DiscoveredConfig,
    FileType,
    McpKey,
    discover_configs,
    get_default_source,
)
from synchromcp.models import McpServersConfig
from synchromcp.readers import read_config
from synchromcp.writers import write_config


@dataclass
class SyncResult:
    """The outcome of a sync operation on a single target file.

    Attributes:
        path: Path to the target config file.
        app_name: Name of the app the config belongs to.
        success: True if the file was updated (or would be in dry-run mode).
        message: Status message (e.g., "Updated", "Permission denied").
        servers_count: Number of MCP servers synced to the target.
    """

    path: Path
    app_name: str
    success: bool
    message: str
    servers_count: int = 0


def load_source(source_path: Path | None = None) -> tuple[Path, McpServersConfig]:
    """
    Read and parse MCP server configurations from the source file.

    If no source path is provided, defaults to the Claude Desktop config.
    Automatically determines if the file uses JSON or TOML based on the extension.

    Args:
        source_path: Path to the source config file. If None, uses the default.

    Returns:
        A tuple containing the resolved path to the source file and the parsed 
        MCP server configuration.

    Raises:
        FileNotFoundError: The source file doesn't exist or no default was found.
        ValueError: The source file exists but contains no valid MCP servers.
    """
    if source_path is None:
        source_path = get_default_source()
        if source_path is None:
            msg = "No default source found (Claude Desktop config is missing)."
            raise FileNotFoundError(msg)

    if not source_path.exists():
        msg = f"Source file not found: {source_path}"
        raise FileNotFoundError(msg)

    # Guess format and syntax keys from the file extension.
    if source_path.suffix.lower() == ".toml":
        file_type = FileType.TOML
        mcp_key = McpKey.SNAKE
    else:
        file_type = FileType.JSON
        mcp_key = McpKey.CAMEL

    # Create a temporary ConfigLocation to pass to read_config
    temp_location = ConfigLocation(
        app_name="Source",
        path_template="",
        file_type=file_type,
        mcp_key=mcp_key,
    )

    # Catch parse errors explicitly so the user gets a readable message
    # rather than a raw json.JSONDecodeError / tomllib.TOMLDecodeError traceback.
    try:
        _, config = read_config(source_path, temp_location)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Source config '{source_path}' has invalid JSON syntax — {e}"
        ) from e
    except tomllib.TOMLDecodeError as e:
        raise ValueError(
            f"Source config '{source_path}' has invalid TOML syntax — {e}"
        ) from e

    if config is None:
        msg = f"No valid MCP servers found in source file: {source_path}"
        raise ValueError(msg)

    return source_path, config


def sync_configs(
    source_path: Path | None = None,
    target_paths: list[str] | None = None,
    mounts: list[str] | None = None,
    dry_run: bool = False,
) -> list[SyncResult]:
    """
    Synchronize MCP configurations from a source file to multiple targets.

    Reads the `mcpServers` section from the source file and writes it to 
    all discovered (or explicitly provided) target files. Target files are 
    partially updated; non-MCP data is left untouched.

    Args:
        source_path: Path to source config. If None, uses Claude Desktop.
        target_paths: List of specific target paths to update instead of auto-discovering.
        mounts: Mount points for external volumes (e.g., /Volumes/Backup) to search.
        dry_run: If True, do not write changes to disk.

    Returns:
        List of SyncResult objects detailing what happened to each target.
    """
    results: list[SyncResult] = []

    # 1. Load source configuration
    try:
        source, config = load_source(source_path)
        logger.info(f"Loaded {len(config.servers)} servers from {source}")
    except (FileNotFoundError, ValueError) as e:
        return [
            SyncResult(
                path=source_path or Path("unknown"),
                app_name="Source",
                success=False,
                message=str(e),
            )
        ]

    # 2. Discover target files
    if target_paths:
        # Use explicitly provided targets
        discovered: list[DiscoveredConfig] = []
        for target_str in target_paths:
            target_path = Path(target_str)
            if target_path.exists():
                # Infer JSON or TOML from file extension
                if target_path.suffix.lower() == ".toml":
                    file_type = FileType.TOML
                    mcp_key = McpKey.SNAKE
                else:
                    file_type = FileType.JSON
                    mcp_key = McpKey.CAMEL

                location = ConfigLocation(
                    app_name=target_path.name,
                    path_template="",
                    file_type=file_type,
                    mcp_key=mcp_key,
                )
                discovered.append(DiscoveredConfig(location=location, path=target_path))
            else:
                results.append(
                    SyncResult(
                        path=target_path,
                        app_name=target_path.name,
                        success=False,
                        message="File not found.",
                    )
                )
    else:
        # Auto-discover known targets based on the current system
        discovered = discover_configs(mounts)

    # Exclude the source file itself from the targets list
    discovered = [t for t in discovered if t.path.resolve() != source.resolve()]

    # 3. Synchronize data to each target
    for target in discovered:
        try:
            # We must read the existing target file so we can inject the new 
            # MCP config while preserving everything else.
            data, _ = read_config(target.path, target.location)

            if dry_run:
                results.append(
                    SyncResult(
                        path=target.path,
                        app_name=target.location.app_name,
                        success=True,
                        message="Would update (dry run).",
                        servers_count=len(config.servers),
                    )
                )
            else:
                write_config(target.path, data, config, target.location)
                results.append(
                    SyncResult(
                        path=target.path,
                        app_name=target.location.app_name,
                        success=True,
                        message="Updated successfully.",
                        servers_count=len(config.servers),
                    )
                )
                logger.info(f"Updated {target.path}")

        except PermissionError:
            results.append(
                SyncResult(
                    path=target.path,
                    app_name=target.location.app_name,
                    success=False,
                    message="Permission denied. Check file ownership and permissions.",
                )
            )
            logger.warning(f"Permission denied: {target.path}")
        except Exception as e:
            results.append(
                SyncResult(
                    path=target.path,
                    app_name=target.location.app_name,
                    success=False,
                    message=f"Failed to update: {str(e)}",
                )
            )
            logger.error(f"Error updating {target.path}: {e}")

    return results
