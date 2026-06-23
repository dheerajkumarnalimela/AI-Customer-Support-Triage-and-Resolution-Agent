"""Domain exceptions raised at application boundaries."""


class SupportFlowError(Exception):
    """Base exception for expected application failures."""


class ConfigurationError(SupportFlowError):
    """Invalid or unavailable application configuration."""


class RetrievalError(SupportFlowError):
    """Knowledge-base loading or retrieval failure."""


class ToolExecutionError(SupportFlowError):
    """Mock or external tool adapter failure."""


class MemoryStoreError(SupportFlowError):
    """Ticket persistence or history retrieval failure."""


class AgentExecutionError(SupportFlowError):
    """Specialized agent or supervisor workflow failure."""
