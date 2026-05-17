"""
Pydantic models for MCP server configurations.

Defines the schema for Model Context Protocol (MCP) servers. Different apps use
different transport mechanisms (like `stdio` to run a local command or `sse` to
connect to an HTTP endpoint), so these models allow any extra fields while
enforcing the bare minimum requirements.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class McpServer(BaseModel):
    """
    Schema for a single MCP server.

    Validates that the server defines a transport method. It must have either
    a `command` (for `stdio` transports executing a local binary) or a `url`
    (for HTTP-based transports).

    Unknown fields are allowed and preserved during sync.
    """

    model_config = ConfigDict(extra="allow")

    # Stdio transport fields (executes a local process)
    command: str | None = None
    args: list[str] | None = None
    env: dict[str, str] | None = None
    cwd: str | None = None

    # HTTP transport fields
    url: str | None = None

    # Common fields used across different apps
    type: str | None = None  # e.g., stdio, sse, streamable-http, streamableHttp
    disabled: bool | None = None
    enabled: bool | None = None
    alwaysAllow: list[str] | None = None
    timeout: int | None = None

    # App-specific fields
    trust: bool | None = None  # Gemini CLI specific
    bearerTokenEnvVar: str | None = None  # Codex CLI specific
    httpHeaders: dict[str, str] | None = None  # Codex CLI specific

    @model_validator(mode="after")
    def validate_transport(self) -> McpServer:
        """
        Verify the server has a valid transport definition.
        
        A server must define either how to run a local process (`command`) 
        or where to connect over the network (`url`).
        """
        if not self.command and not self.url:
            msg = "Invalid configuration: MCP servers require either a 'command' or 'url' to operate."
            raise ValueError(msg)
        return self

    @field_validator("args", mode="before")
    @classmethod
    def ensure_args_list(cls, v: Any) -> list[str] | None:
        """
        Ensure `args` is always a list of strings.
        
        Some apps allow providing a single string argument. We normalize this
        to a list so the data structure is consistent.
        """
        if v is None:
            return None
        if isinstance(v, str):
            return [v]
        return list(v)

    def is_disabled(self) -> bool:
        """
        Check if the server is disabled.
        
        Different apps use different flags (`enabled: false` vs `disabled: true`).
        This normalizes the check.
        """
        if self.disabled is not None:
            return self.disabled
        if self.enabled is not None:
            return not self.enabled
        return False

    def to_toml_dict(self) -> dict[str, Any]:
        """
        Convert the model to a dictionary formatted for TOML output.

        TOML configs (like Codex CLI) use `snake_case` keys, whereas JSON configs
        typically use `camelCase`. This method transforms the keys to `snake_case`
        and removes keys with null values.
        """
        result: dict[str, Any] = {}
        for key, value in self.model_dump(exclude_none=True).items():
            # Convert camelCase to snake_case
            snake_key = "".join(
                f"_{c.lower()}" if c.isupper() else c for c in key
            ).lstrip("_")
            result[snake_key] = value
        return result


class McpServersConfig(BaseModel):
    """
    Container representing the entire `mcpServers` block from a config file.

    Holds a dictionary mapping server names to their `McpServer` configuration.
    No extra root-level keys are allowed here.
    """

    model_config = ConfigDict(extra="forbid")

    servers: dict[str, McpServer]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> McpServersConfig:
        """Parse a raw dictionary of server names to configurations into models."""
        servers = {
            name: McpServer.model_validate(config) for name, config in data.items()
        }
        return cls(servers=servers)

    def to_dict(self) -> dict[str, dict[str, Any]]:
        """
        Dump the configuration back to a raw dictionary for JSON writing.
        Filters out null values so we don't clutter the target config.
        """
        return {
            name: server.model_dump(exclude_none=True)
            for name, server in self.servers.items()
        }

    def to_toml_dict(self) -> dict[str, dict[str, Any]]:
        """
        Dump the configuration to a raw dictionary formatted for TOML writing.
        Filters nulls and converts keys to `snake_case`.
        """
        return {name: server.to_toml_dict() for name, server in self.servers.items()}
