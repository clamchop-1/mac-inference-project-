"""Restricted P0-C scope projection and JCS-compatible digest helpers.

This module supports only the project's validated JSON request subset. It does
not grant authority, validate grants, persist data, or execute operations.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any

from .schema_validation import ContractSchemaValidator, REQUEST_SCHEMA_SHA256
from .validation import MAX_SAFE_INTEGER, parse_json_value, parse_request

_SCOPE_FIELDS_PATH = (
    "engineering_benchmark/assignment-drafts/"
    "c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/"
    "GRANT-SCOPE-FIELDS.json"
)
_SCOPE_FIELDS_SHA256 = "80614bec94bec7e22423d6186cc3538b7c9a00b331fe6826f96626486760f43b"
_REQUEST_SCHEMA_SHA256 = "09adf2df7ce89cd40de2fb12b672011fe45bcd7a93349f9055588d2fed411faa"
_DIGEST_DOMAIN = "inspectaitrial.execution-grant-scope.v2"
_DIGEST_SPEC_VERSION = "JCS-RFC8785-SHA256-DOMAIN-v1"
_DIRECT = "DIRECTLY BOUND"
_NON_POINTER_DESCRIPTORS = {
    "grant issuer authentication/integrity": "TRANSITIVELY BOUND",
    "backend-selected worker_id": "CONSTRAINED LATE ASSIGNMENT",
    "external operation_id": "CONSTRAINED LATE ASSIGNMENT",
    "output destination": "TRANSITIVELY BOUND",
}
_ALLOWED_CLASSES = frozenset(
    {
        _DIRECT,
        "TRANSITIVELY BOUND",
        "CONSTRAINED LATE ASSIGNMENT",
        "EXCLUDED WITH SECURITY RATIONALE",
        "UNRESOLVED",
    }
)
_END = object()
_SHORT_ESCAPES = {
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
    '"': '\\"',
    "\\": "\\\\",
}


class CanonicalizationError(ValueError):
    """Stable, non-disclosing failure for unsupported P0-C input."""

    def __init__(self, category: str) -> None:
        allowed = {
            "UNSUPPORTED_VALUE",
            "INVALID_UNICODE",
            "UNSAFE_INTEGER",
            "SCOPE_SPEC_IDENTITY_MISMATCH",
            "SCOPE_SPEC_INVALID",
            "SCOPE_PATH_MISSING",
            "REQUEST_SCHEMA_INVALID",
            "REQUEST_SCHEMA_CONFIGURATION_FAILED",
        }
        if category not in allowed:
            category = "UNSUPPORTED_VALUE"
        self.category = category
        super().__init__(category)


@dataclass(frozen=True, slots=True)
class ScopeDigest:
    """Auditable content digest; it conveys no authorization or eligibility."""

    projection_version: str
    digest_spec_version: str
    canonical_preimage: bytes
    digest: str


def _valid_text(value: str) -> None:
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        raise CanonicalizationError("INVALID_UNICODE") from None


def _quote(value: str) -> str:
    _valid_text(value)
    pieces = ['"']
    for character in value:
        escaped = _SHORT_ESCAPES.get(character)
        if escaped is not None:
            pieces.append(escaped)
        elif ord(character) < 0x20:
            pieces.append(f"\\u{ord(character):04x}")
        else:
            pieces.append(character)
    pieces.append('"')
    return "".join(pieces)


def _utf16_sort_key(value: str) -> bytes:
    _valid_text(value)
    return value.encode("utf-16-be", errors="strict")


def _serialize(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if type(value) is int:
        if not -MAX_SAFE_INTEGER <= value <= MAX_SAFE_INTEGER:
            raise CanonicalizationError("UNSAFE_INTEGER")
        return str(value)
    if type(value) is str:
        return _quote(value)
    if type(value) is list:
        return "[" + ",".join(_serialize(item) for item in value) + "]"
    if type(value) is dict:
        for key in value:
            if type(key) is not str:
                raise CanonicalizationError("UNSUPPORTED_VALUE")
            _valid_text(key)
        keys = sorted(value, key=_utf16_sort_key)
        return "{" + ",".join(_quote(key) + ":" + _serialize(value[key]) for key in keys) + "}"
    raise CanonicalizationError("UNSUPPORTED_VALUE")


def canonicalize_json_value(value: Any) -> bytes:
    """Serialize an already parsed primitive JSON value in the P0 subset.

    This primitive helper does not detect duplicate source keys or validate a
    request schema. Request callers must use ``compute_scope_digest`` so the
    accepted strict parser and schema validator run before serialization.
    """
    try:
        return _serialize(value).encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        raise CanonicalizationError("INVALID_UNICODE") from None


def _project_root() -> Path:
    return Path(__file__).resolve().parents[5]


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CanonicalizationError("SCOPE_SPEC_INVALID")
        result[key] = value
    return result


def _validated_scope_fields(document: Any) -> tuple[tuple[str, str], ...]:
    """Validate parsed inventory rows while retaining non-pointer authority."""
    fields = document.get("fields") if type(document) is dict else None
    if (type(document) is not dict or document.get("scope_projection") != "execution_scope_v2"
            or type(fields) is not list or len(fields) != 61):
        raise CanonicalizationError("SCOPE_SPEC_INVALID")
    output: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in fields:
        if type(item) is not dict or type(item.get("path")) is not str:
            raise CanonicalizationError("SCOPE_SPEC_INVALID")
        entry = item["path"]
        classification = item.get("class")
        if type(classification) is not str or classification not in _ALLOWED_CLASSES or entry in seen:
            raise CanonicalizationError("SCOPE_SPEC_INVALID")
        if classification == "UNRESOLVED":
            raise CanonicalizationError("SCOPE_SPEC_INVALID")
        if entry.startswith("/"):
            try:
                tokens = _pointer_tokens(entry)
            except CanonicalizationError:
                raise CanonicalizationError("SCOPE_SPEC_INVALID") from None
            if not tokens or any(token == "" for token in tokens):
                raise CanonicalizationError("SCOPE_SPEC_INVALID")
        elif _NON_POINTER_DESCRIPTORS.get(entry) != classification:
            raise CanonicalizationError("SCOPE_SPEC_INVALID")
        seen.add(entry)
        output.append((entry, classification))
    expected_counts = {
        _DIRECT: 51,
        "EXCLUDED WITH SECURITY RATIONALE": 3,
        "TRANSITIVELY BOUND": 5,
        "CONSTRAINED LATE ASSIGNMENT": 2,
    }
    if {key: sum(classification == key for _, classification in output)
            for key in expected_counts} != expected_counts:
        raise CanonicalizationError("SCOPE_SPEC_INVALID")
    return tuple(output)


def _scope_fields() -> tuple[tuple[str, str], ...]:
    path = _project_root() / _SCOPE_FIELDS_PATH
    if path.is_symlink() or not path.is_file():
        raise CanonicalizationError("SCOPE_SPEC_IDENTITY_MISMATCH")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != _SCOPE_FIELDS_SHA256:
        raise CanonicalizationError("SCOPE_SPEC_IDENTITY_MISMATCH")
    try:
        document = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=_unique_pairs)
    except CanonicalizationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
        raise CanonicalizationError("SCOPE_SPEC_INVALID") from None
    return _validated_scope_fields(document)


def scope_path_inventory() -> tuple[tuple[str, str], ...]:
    """Return all 61 authoritative paths and their binding classifications."""
    return _scope_fields()


def _pointer_tokens(pointer: str) -> tuple[str, ...]:
    tokens = pointer[1:].split("/")
    decoded: list[str] = []
    for token in tokens:
        index = 0
        result: list[str] = []
        while index < len(token):
            if token[index] != "~":
                result.append(token[index])
                index += 1
            elif token[index : index + 2] == "~0":
                result.append("~")
                index += 2
            elif token[index : index + 2] == "~1":
                result.append("/")
                index += 2
            else:
                raise CanonicalizationError("SCOPE_SPEC_INVALID")
        decoded.append("".join(result))
    return tuple(decoded)


def _projection_trie(paths: tuple[str, ...]) -> dict[Any, Any]:
    root: dict[Any, Any] = {}
    for pointer in paths:
        node = root
        for token in _pointer_tokens(pointer):
            node = node.setdefault(token, {})
        node[_END] = True
    return root


def _copy_json_value(value: Any) -> Any:
    if value is None or type(value) in (bool, int):
        if type(value) is int and not -MAX_SAFE_INTEGER <= value <= MAX_SAFE_INTEGER:
            raise CanonicalizationError("UNSAFE_INTEGER")
        return value
    if type(value) is str:
        _valid_text(value)
        return value
    if type(value) is list:
        return [_copy_json_value(item) for item in value]
    if type(value) is dict:
        result: dict[str, Any] = {}
        for key, item in value.items():
            if type(key) is not str:
                raise CanonicalizationError("UNSUPPORTED_VALUE")
            _valid_text(key)
            result[key] = _copy_json_value(item)
        return result
    raise CanonicalizationError("UNSUPPORTED_VALUE")


def _select(node: Any, trie: dict[Any, Any]) -> Any:
    if _END in trie:
        if len(trie) != 1:
            raise CanonicalizationError("SCOPE_SPEC_INVALID")
        return _copy_json_value(node)
    if "*" in trie:
        wildcard = trie["*"]
        if len(wildcard) == 1 and _END in wildcard:
            return _copy_json_value(node)
        if type(node) is not list:
            raise CanonicalizationError("SCOPE_PATH_MISSING")
        return [_select(item, wildcard) for item in node]
    if type(node) is not dict:
        raise CanonicalizationError("SCOPE_PATH_MISSING")
    selected: dict[str, Any] = {}
    for key, child_trie in trie.items():
        if type(key) is not str or key not in node:
            raise CanonicalizationError("SCOPE_PATH_MISSING")
        selected[key] = _select(node[key], child_trie)
    return selected


def project_execution_scope(request_bytes: bytes) -> dict[str, Any]:
    """Strictly parse, schema-check, then project the 51 directly-bound paths.

    All 61 inventory rows are accounted for: 51 DIRECTLY BOUND paths enter the
    projection; the remaining 10 are excluded, transitive, or late-assigned as
    classified by the authoritative inventory. Missing direct fields fail.
    """
    # parse_json_value rejects duplicate members, unsupported number tokens,
    # invalid UTF-8, invalid scalar strings and bounded-structure violations.
    raw_request = parse_json_value(request_bytes)
    # The typed boundary rejects unknown/missing record properties without
    # changing the accepted P0-A parser implementation.
    parse_request(request_bytes)
    if type(raw_request) is not dict:
        raise CanonicalizationError("REQUEST_SCHEMA_INVALID")
    if REQUEST_SCHEMA_SHA256 != _REQUEST_SCHEMA_SHA256:
        raise CanonicalizationError("REQUEST_SCHEMA_CONFIGURATION_FAILED")
    try:
        result = ContractSchemaValidator.load().validate_request(raw_request)
    except (OSError, ValueError):
        raise CanonicalizationError("REQUEST_SCHEMA_CONFIGURATION_FAILED") from None
    if not result.valid:
        raise CanonicalizationError("REQUEST_SCHEMA_INVALID")
    rows = _scope_fields()
    direct_paths = tuple(pointer for pointer, classification in rows if classification == _DIRECT)
    if len(direct_paths) != 51:
        raise CanonicalizationError("SCOPE_SPEC_INVALID")
    return _select(raw_request, _projection_trie(direct_paths))


def compute_scope_digest(request_bytes: bytes) -> ScopeDigest:
    """Return exact domain-separated preimage bytes and lowercase SHA-256."""
    scope = project_execution_scope(request_bytes)
    preimage = canonicalize_json_value({"domain": _DIGEST_DOMAIN, "scope": scope})
    digest = "sha256:" + hashlib.sha256(preimage).hexdigest()
    return ScopeDigest("execution_scope_v2", _DIGEST_SPEC_VERSION, preimage, digest)
