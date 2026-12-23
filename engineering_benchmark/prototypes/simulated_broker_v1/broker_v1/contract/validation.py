"""Strict bounded JSON parsing and immutable request-record construction.

This module performs P0-A parsing and structural record construction only. It
does not perform JSON Schema validation, semantic qualification, authorization,
scope projection, canonicalization, persistence, or execution.
"""

from __future__ import annotations

import json
from typing import Any, NoReturn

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

MAX_INPUT_BYTES = 1_048_576
MAX_NESTING_DEPTH = 64
MAX_CONTAINER_ITEMS = 8_192
MAX_STRING_BYTES = 65_536
MAX_SAFE_INTEGER = 9_007_199_254_740_991

_CONTRACT_KEYS = frozenset(
    {
        "contract_version",
        "digest_spec_version",
        "request_id",
        "attempt_id",
        "idempotency_key",
        "project_id",
        "principal_id",
        "agent",
        "parent",
        "operation",
        "backend",
        "required_capabilities",
        "bindings",
        "limits",
        "authorization",
    }
)
_BINDING_KEYS = frozenset(
    {
        "source_revision",
        "input_manifest_digest",
        "executable_digest",
        "interpreter_identity",
        "argv",
        "cwd",
        "environment_bindings",
        "writable_scopes",
        "worker_image_digest",
        "isolation_policy_digest",
        "network_policy_id",
        "credential_scope_id",
        "approved_policy_versions",
        "approved_skill_versions",
        "capability_qualification_bindings",
        "output_constraints",
    }
)
_LIMIT_KEYS = frozenset(
    {
        "cpu_millis",
        "memory_bytes",
        "process_count",
        "disk_bytes",
        "file_bytes",
        "output_bytes_per_stream",
        "output_bytes_total",
        "wall_millis",
        "project_concurrency",
        "agent_concurrency",
        "execution_budget_id",
        "inference_budget_id",
    }
)


class ParserError(ValueError):
    """Stable, non-disclosing error returned for expected input rejection."""

    _MESSAGES = {
        "INPUT_TOO_LARGE": "Input exceeds the configured byte limit.",
        "INVALID_INPUT_TYPE": "Input must be a bytes object.",
        "INVALID_UTF8": "Input is not valid UTF-8.",
        "DUPLICATE_KEY": "JSON object contains a duplicate member name.",
        "INVALID_UNICODE": "JSON contains an unsupported Unicode scalar value.",
        "UNSUPPORTED_NUMBER": "JSON contains a number outside the supported integer domain.",
        "NESTING_LIMIT": "JSON nesting exceeds the configured limit.",
        "STRUCTURE_LIMIT": "JSON structure exceeds a configured limit.",
        "INVALID_JSON": "Input is not valid JSON.",
        "INVALID_RECORD_SHAPE": "JSON does not match the request record shape.",
    }

    def __init__(self, category: str) -> None:
        if category not in self._MESSAGES:
            raise ValueError("unknown parser error category")
        self.category = category
        super().__init__(self._MESSAGES[category])

    def to_dict(self) -> dict[str, str]:
        return {"category": self.category, "message": self._MESSAGES[self.category]}


class _DuplicateMember(Exception):
    pass


def _reject_float(_token: str) -> NoReturn:
    raise ParserError("UNSUPPORTED_NUMBER")


def _reject_constant(_token: str) -> NoReturn:
    raise ParserError("UNSUPPORTED_NUMBER")


def _parse_integer(token: str) -> int:
    if token == "-0":
        raise ParserError("UNSUPPORTED_NUMBER")
    digits = token[1:] if token.startswith("-") else token
    if len(digits) > 16:
        raise ParserError("UNSUPPORTED_NUMBER")
    try:
        value = int(token, 10)
    except ValueError:
        raise ParserError("UNSUPPORTED_NUMBER") from None
    if not -MAX_SAFE_INTEGER <= value <= MAX_SAFE_INTEGER:
        raise ParserError("UNSUPPORTED_NUMBER")
    return value


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    if len(pairs) > MAX_CONTAINER_ITEMS:
        raise ParserError("STRUCTURE_LIMIT")
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ParserError("DUPLICATE_KEY")
        result[key] = value
    return result


def _check_nesting(text: str) -> None:
    depth = 0
    in_string = False
    escaped = False
    for character in text:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "[{":
            depth += 1
            if depth > MAX_NESTING_DEPTH:
                raise ParserError("NESTING_LIMIT")
        elif character in "]}":
            depth -= 1


def _check_structure(value: Any) -> None:
    remaining = [65_536]

    def visit(item: Any) -> None:
        remaining[0] -= 1
        if remaining[0] < 0:
            raise ParserError("STRUCTURE_LIMIT")
        if isinstance(item, str):
            if any(0xD800 <= ord(character) <= 0xDFFF for character in item):
                raise ParserError("INVALID_UNICODE")
            if len(item.encode("utf-8")) > MAX_STRING_BYTES:
                raise ParserError("STRUCTURE_LIMIT")
        elif isinstance(item, dict):
            if len(item) > MAX_CONTAINER_ITEMS:
                raise ParserError("STRUCTURE_LIMIT")
            for key, child in item.items():
                visit(key)
                visit(child)
        elif isinstance(item, list):
            if len(item) > MAX_CONTAINER_ITEMS:
                raise ParserError("STRUCTURE_LIMIT")
            for child in item:
                visit(child)

    visit(value)


def parse_json_value(data: bytes) -> Any:
    """Decode bounded JSON bytes with strict UTF-8 and project number rules."""
    if not isinstance(data, bytes):
        raise ParserError("INVALID_INPUT_TYPE")
    if len(data) > MAX_INPUT_BYTES:
        raise ParserError("INPUT_TOO_LARGE")
    if data.startswith(b"\xef\xbb\xbf"):
        raise ParserError("INVALID_JSON")
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ParserError("INVALID_UTF8") from None

    _check_nesting(text)
    try:
        value = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_int=_parse_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except ParserError:
        raise
    except RecursionError:
        raise ParserError("NESTING_LIMIT") from None
    except (json.JSONDecodeError, ValueError):
        raise ParserError("INVALID_JSON") from None
    _check_structure(value)
    return value


def _record_error() -> NoReturn:
    raise ParserError("INVALID_RECORD_SHAPE")


def _object(value: Any, keys: frozenset[str]) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        _record_error()
    return value


def _string(value: Any) -> str:
    if not isinstance(value, str):
        _record_error()
    return value


def _integer(value: Any) -> int:
    if type(value) is not int or not -MAX_SAFE_INTEGER <= value <= MAX_SAFE_INTEGER:
        _record_error()
    return value


def _nonnegative_integer(value: Any) -> int:
    number = _integer(value)
    if number < 0:
        _record_error()
    return number


def _positive_integer(value: Any) -> int:
    number = _integer(value)
    if number < 1:
        _record_error()
    return number


def _nullable_string(value: Any) -> str | None:
    return None if value is None else _string(value)


def _string_tuple(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list) or len(value) > MAX_CONTAINER_ITEMS:
        _record_error()
    return tuple(_string(item) for item in value)


def _string_pairs(value: Any) -> tuple[tuple[str, str], ...]:
    if not isinstance(value, dict) or len(value) > MAX_CONTAINER_ITEMS:
        _record_error()
    return tuple((_string(key), _string(item)) for key, item in value.items())


def _typed_request(value: Any) -> ExecutionRequest:
    obj = _object(value, _CONTRACT_KEYS)
    if type(obj["contract_version"]) is not int or obj["contract_version"] != 2:
        _record_error()
    if obj["digest_spec_version"] != "JCS-RFC8785-SHA256-DOMAIN-v1":
        _record_error()
    if obj["operation"] != "EXECUTE_ATTEMPT":
        _record_error()

    agent_obj = _object(obj["agent"], frozenset({"id", "role"}))
    agent = AgentRecord(_string(agent_obj["id"]), _string(agent_obj["role"]))

    parent_obj = _object(obj["parent"], frozenset({"task_id", "session_id", "sequence"}))
    parent = ParentRecord(
        _string(parent_obj["task_id"]),
        _string(parent_obj["session_id"]),
        _nonnegative_integer(parent_obj["sequence"]),
    )

    backend_obj = _object(
        obj["backend"],
        frozenset({"backend_id", "implementation_version", "configuration_digest"}),
    )
    backend = BackendIdentity(
        _string(backend_obj["backend_id"]),
        _string(backend_obj["implementation_version"]),
        _string(backend_obj["configuration_digest"]),
    )

    bindings_obj = _object(obj["bindings"], _BINDING_KEYS)
    interpreter_obj = _object(
        bindings_obj["interpreter_identity"], frozenset({"path", "digest", "version"})
    )
    interpreter = InterpreterIdentity(
        _string(interpreter_obj["path"]),
        _string(interpreter_obj["digest"]),
        _string(interpreter_obj["version"]),
    )

    raw_qualifications = bindings_obj["capability_qualification_bindings"]
    if not isinstance(raw_qualifications, list) or len(raw_qualifications) > MAX_CONTAINER_ITEMS:
        _record_error()
    qualifications: list[CapabilityQualificationBinding] = []
    for raw in raw_qualifications:
        q = _object(raw, frozenset({"capability_id", "qualification_digest", "qualification_scope_digest"}))
        qualifications.append(
            CapabilityQualificationBinding(
                _string(q["capability_id"]),
                _string(q["qualification_digest"]),
                _string(q["qualification_scope_digest"]),
            )
        )

    raw_outputs = bindings_obj["output_constraints"]
    if not isinstance(raw_outputs, list) or len(raw_outputs) > MAX_CONTAINER_ITEMS:
        _record_error()
    outputs: list[OutputConstraint] = []
    for raw in raw_outputs:
        output = _object(raw, frozenset({"destination_id", "writable_scope_ref", "max_bytes"}))
        outputs.append(
            OutputConstraint(
                _string(output["destination_id"]),
                _string(output["writable_scope_ref"]),
                _positive_integer(output["max_bytes"]),
            )
        )

    bindings = ExecutionBindings(
        source_revision=_string(bindings_obj["source_revision"]),
        input_manifest_digest=_string(bindings_obj["input_manifest_digest"]),
        executable_digest=_string(bindings_obj["executable_digest"]),
        interpreter_identity=interpreter,
        argv=_string_tuple(bindings_obj["argv"]),
        cwd=_string(bindings_obj["cwd"]),
        environment_bindings=_string_pairs(bindings_obj["environment_bindings"]),
        writable_scopes=_string_tuple(bindings_obj["writable_scopes"]),
        worker_image_digest=_string(bindings_obj["worker_image_digest"]),
        isolation_policy_digest=_string(bindings_obj["isolation_policy_digest"]),
        network_policy_id=_string(bindings_obj["network_policy_id"]),
        credential_scope_id=_nullable_string(bindings_obj["credential_scope_id"]),
        approved_policy_versions=_string_tuple(bindings_obj["approved_policy_versions"]),
        approved_skill_versions=_string_tuple(bindings_obj["approved_skill_versions"]),
        capability_qualification_bindings=tuple(qualifications),
        output_constraints=tuple(outputs),
    )

    limits_obj = _object(obj["limits"], _LIMIT_KEYS)
    limits = ResourceLimits(
        cpu_millis=_positive_integer(limits_obj["cpu_millis"]),
        memory_bytes=_positive_integer(limits_obj["memory_bytes"]),
        process_count=_positive_integer(limits_obj["process_count"]),
        disk_bytes=_positive_integer(limits_obj["disk_bytes"]),
        file_bytes=_positive_integer(limits_obj["file_bytes"]),
        output_bytes_per_stream=_positive_integer(limits_obj["output_bytes_per_stream"]),
        output_bytes_total=_positive_integer(limits_obj["output_bytes_total"]),
        wall_millis=_positive_integer(limits_obj["wall_millis"]),
        project_concurrency=_positive_integer(limits_obj["project_concurrency"]),
        agent_concurrency=_positive_integer(limits_obj["agent_concurrency"]),
        execution_budget_id=_string(limits_obj["execution_budget_id"]),
        inference_budget_id=_nullable_string(limits_obj["inference_budget_id"]),
    )

    authorization_obj = _object(
        obj["authorization"],
        frozenset({"grant_id", "issuer_id", "scope_digest", "expires_at", "revocation_epoch", "single_use"}),
    )
    if authorization_obj["single_use"] is not True:
        _record_error()
    authorization = AuthorizationEnvelope(
        grant_id=_string(authorization_obj["grant_id"]),
        issuer_id=_string(authorization_obj["issuer_id"]),
        scope_digest=_string(authorization_obj["scope_digest"]),
        expires_at=_string(authorization_obj["expires_at"]),
        revocation_epoch=_nonnegative_integer(authorization_obj["revocation_epoch"]),
        single_use=True,
    )

    return ExecutionRequest(
        contract_version=2,
        digest_spec_version="JCS-RFC8785-SHA256-DOMAIN-v1",
        request_id=_string(obj["request_id"]),
        attempt_id=_string(obj["attempt_id"]),
        idempotency_key=_string(obj["idempotency_key"]),
        project_id=_string(obj["project_id"]),
        principal_id=_string(obj["principal_id"]),
        agent=agent,
        parent=parent,
        operation="EXECUTE_ATTEMPT",
        backend=backend,
        required_capabilities=_string_tuple(obj["required_capabilities"]),
        bindings=bindings,
        limits=limits,
        authorization=authorization,
    )


def parse_request(data: bytes) -> ExecutionRequest:
    """Parse one bounded request into immutable data; no trust is inferred."""
    return _typed_request(parse_json_value(data))

