class S2TError(Exception):
    """Base exception for expected user-facing failures."""


class ConfigError(S2TError):
    """Raised when required configuration is missing or invalid."""


class ExternalToolError(S2TError):
    """Raised when a required local command is missing or fails."""
