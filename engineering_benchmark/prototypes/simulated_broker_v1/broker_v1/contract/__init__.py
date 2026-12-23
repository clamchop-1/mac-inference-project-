"""Immutable contract records and bounded input parsing."""

from .types import (
    AgentRecord,
    AuthorizationEnvelope,
    BackendIdentity,
    CapabilityQualificationBinding,
    ExecutionBindings,
    ExecutionRequest,
    InterpreterIdentity,
    OutputConstraint,
    ParentRecord,
    ResourceLimits,
)
from .validation import (
    MAX_CONTAINER_ITEMS,
    MAX_INPUT_BYTES,
    MAX_NESTING_DEPTH,
    MAX_SAFE_INTEGER,
    MAX_STRING_BYTES,
    ParserError,
    parse_json_value,
    parse_request,
)

__all__ = [
    "AgentRecord",
    "AuthorizationEnvelope",
    "BackendIdentity",
    "CapabilityQualificationBinding",
    "ExecutionBindings",
    "ExecutionRequest",
    "InterpreterIdentity",
    "MAX_CONTAINER_ITEMS",
    "MAX_INPUT_BYTES",
    "MAX_NESTING_DEPTH",
    "MAX_SAFE_INTEGER",
    "MAX_STRING_BYTES",
    "OutputConstraint",
    "ParentRecord",
    "ParserError",
    "ResourceLimits",
    "parse_json_value",
    "parse_request",
]
