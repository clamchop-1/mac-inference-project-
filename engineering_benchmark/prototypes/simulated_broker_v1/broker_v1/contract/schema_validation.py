"""Fail-closed, local-only Draft 2020-12 validation for synthetic P0 data.

Instances are parsed JSON values from the P0-A boundary. Validation results
contain schema paths and stable categories only; they never echo instance data.
This module does not establish qualification, authorization, admission, or
execution authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable, Mapping
from urllib.parse import unquote

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError
from referencing import Registry, Resource

_DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"
REQUEST_SCHEMA_ID = "urn:inspectaitrial:c4.1.1:execution-contract:v2"
CAPABILITY_SCHEMA_ID = "urn:inspectaitrial:c4.1.1:backend-capabilities:v1"
REQUEST_SCHEMA_SHA256 = "09adf2df7ce89cd40de2fb12b672011fe45bcd7a93349f9055588d2fed411faa"
CAPABILITY_SCHEMA_SHA256 = "fdabd4c5f180437fd6345ab37039d96597fcc669861b240d7167bd8eb1d81d63"
MAX_REPORTED_ISSUES = 32

_UUID_PATTERN = re.compile(
    r"[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-"
    r"[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\Z"
)
_UTC_PATTERN = re.compile(
    r"(?P<year>[0-9]{4})-(?P<month>[0-9]{2})-(?P<day>[0-9]{2})T"
    r"(?P<hour>[0-9]{2}):(?P<minute>[0-9]{2}):(?P<second>[0-9]{2})\."
    r"(?P<fraction>[0-9]{3})Z\Z"
)


class SchemaConfigurationError(ValueError):
    """Safe configuration failure; detail never includes schema/instance data."""

    def __init__(self, category: str) -> None:
        allowed = {
            "SCHEMA_IDENTITY_MISMATCH",
            "SCHEMA_INVALID",
            "SCHEMA_UNREADABLE",
            "UNKNOWN_FORMAT",
            "MISSING_FORMAT_CHECKER",
            "UNRESOLVED_REFERENCE",
            "EXTERNAL_REFERENCE_FORBIDDEN",
            "UNSUPPORTED_REFERENCE",
        }
        if category not in allowed:
            category = "SCHEMA_INVALID"
        self.category = category
        super().__init__(f"Schema configuration failed: {category}.")

    def to_dict(self) -> dict[str, str]:
        return {"category": self.category, "message": f"Schema configuration failed: {self.category}."}


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    category: str
    schema_path: str

    def to_dict(self) -> dict[str, str]:
        return {"category": self.category, "schema_path": self.schema_path}


@dataclass(frozen=True, slots=True)
class SchemaValidationResult:
    valid: bool
    issues: tuple[ValidationIssue, ...] = ()
    issues_truncated: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "issues": [issue.to_dict() for issue in self.issues],
            "issues_truncated": self.issues_truncated,
        }


@dataclass(frozen=True, slots=True)
class _ValidatorDocument:
    schema: Mapping[str, Any]
    validator: Draft202012Validator
    registry: Registry[Any]
    reference_count: int


def _project_root() -> Path:
    return Path(__file__).resolve().parents[5]


def _schema_path(relative: str) -> Path:
    root = _project_root()
    candidate = root / relative
    try:
        resolved = candidate.resolve(strict=True)
    except OSError:
        raise SchemaConfigurationError("SCHEMA_UNREADABLE") from None
    if candidate.is_symlink() or not resolved.is_relative_to(root):
        raise SchemaConfigurationError("SCHEMA_UNREADABLE")
    if not resolved.is_file():
        raise SchemaConfigurationError("SCHEMA_UNREADABLE")
    return resolved


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SchemaConfigurationError("SCHEMA_INVALID")
        result[key] = value
    return result


def _load_json_schema(path: Path, expected_id: str, expected_sha256: str) -> Mapping[str, Any]:
    try:
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected_sha256:
            raise SchemaConfigurationError("SCHEMA_IDENTITY_MISMATCH")
        document = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=_unique_object)
    except SchemaConfigurationError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise SchemaConfigurationError("SCHEMA_UNREADABLE") from None
    if not isinstance(document, dict):
        raise SchemaConfigurationError("SCHEMA_INVALID")
    if document.get("$id") != expected_id or document.get("$schema") != _DRAFT_2020_12:
        raise SchemaConfigurationError("SCHEMA_IDENTITY_MISMATCH")
    return document


def is_project_uuid(value: object) -> bool:
    """Accept only the standard hyphenated UUID textual form."""
    return isinstance(value, str) and _UUID_PATTERN.fullmatch(value) is not None


def _check_project_uuid_format(value: object) -> bool:
    """Apply the UUID profile only to strings; schema types handle other values."""
    return not isinstance(value, str) or is_project_uuid(value)


def is_project_datetime(value: object) -> bool:
    """Validate the exact project UTC profile, without trimming or coercion."""
    if not isinstance(value, str):
        return False
    match = _UTC_PATTERN.fullmatch(value)
    if match is None:
        return False
    try:
        datetime(
            year=int(match.group("year")),
            month=int(match.group("month")),
            day=int(match.group("day")),
            hour=int(match.group("hour")),
            minute=int(match.group("minute")),
            second=int(match.group("second")),
            microsecond=int(match.group("fraction")) * 1000,
            tzinfo=timezone.utc,
        )
    except ValueError:
        return False
    return True


def _check_project_datetime_format(value: object) -> bool:
    """Apply the UTC profile only to strings; schema types handle other values."""
    return not isinstance(value, str) or is_project_datetime(value)


def create_project_format_checker(
    *, register_uuid: bool = True, register_datetime: bool = True
) -> FormatChecker:
    """Build a fresh checker with only explicitly registered project formats."""
    checker = FormatChecker(formats=[])
    if register_uuid:
        checker.checks("uuid")(_check_project_uuid_format)
    if register_datetime:
        checker.checks("date-time")(_check_project_datetime_format)
    return checker


def _format_names(document: Mapping[str, Any]) -> set[str]:
    found: set[str] = set()
    stack: list[Any] = [document]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            if "format" in item:
                value = item["format"]
                if not isinstance(value, str):
                    raise SchemaConfigurationError("SCHEMA_INVALID")
                found.add(value)
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return found


def _walk_references(document: Mapping[str, Any]) -> Iterable[tuple[str, str]]:
    stack: list[tuple[Any, str]] = [(document, "")]
    while stack:
        item, path = stack.pop()
        if isinstance(item, dict):
            for key, value in item.items():
                child_path = f"{path}/{key}"
                if key in {"$ref", "$dynamicRef", "$recursiveRef"}:
                    if not isinstance(value, str):
                        raise SchemaConfigurationError("SCHEMA_INVALID")
                    yield key, value
                stack.append((value, child_path))
        elif isinstance(item, list):
            for index, value in enumerate(item):
                stack.append((value, f"{path}/{index}"))


def _resolve_local_pointer(document: Mapping[str, Any], reference: str) -> None:
    if reference == "#":
        return
    if not reference.startswith("#/"):
        if reference.startswith("#"):
            raise SchemaConfigurationError("UNSUPPORTED_REFERENCE")
        raise SchemaConfigurationError("EXTERNAL_REFERENCE_FORBIDDEN")
    pointer = unquote(reference[2:])
    current: Any = document
    for encoded in pointer.split("/"):
        token = encoded.replace("~1", "/").replace("~0", "~")
        try:
            if isinstance(current, dict):
                current = current[token]
            elif isinstance(current, list) and token.isdigit():
                current = current[int(token)]
            else:
                raise KeyError
        except (KeyError, IndexError):
            raise SchemaConfigurationError("UNRESOLVED_REFERENCE") from None


def _build_document(
    document: Mapping[str, Any],
    *,
    expected_id: str,
    format_checker: FormatChecker,
) -> _ValidatorDocument:
    if document.get("$schema") != _DRAFT_2020_12 or document.get("$id") != expected_id:
        raise SchemaConfigurationError("SCHEMA_IDENTITY_MISMATCH")
    try:
        Draft202012Validator.check_schema(document)
    except SchemaError:
        raise SchemaConfigurationError("SCHEMA_INVALID") from None

    references = list(_walk_references(document))
    for _keyword, reference in references:
        _resolve_local_pointer(document, reference)

    formats = _format_names(document)
    unknown = formats - {"uuid", "date-time"}
    if unknown:
        raise SchemaConfigurationError("UNKNOWN_FORMAT")
    missing = formats - set(format_checker.checkers)
    if missing:
        raise SchemaConfigurationError("MISSING_FORMAT_CHECKER")

    try:
        resource = Resource.from_contents(document)
        registry = Registry().with_resource(expected_id, resource)
        validator = Draft202012Validator(
            document,
            registry=registry,
            format_checker=format_checker,
        )
    except (TypeError, ValueError):
        raise SchemaConfigurationError("SCHEMA_INVALID") from None
    return _ValidatorDocument(document, validator, registry, len(references))


def build_validator_for_schema(
    document: Mapping[str, Any],
    *,
    format_checker: FormatChecker | None = None,
    expected_id: str | None = None,
) -> Draft202012Validator:
    """Build a fail-closed single-schema validator; exposed for local tests."""
    checker = format_checker if format_checker is not None else create_project_format_checker()
    schema_id = expected_id if expected_id is not None else document.get("$id")
    if not isinstance(schema_id, str):
        raise SchemaConfigurationError("SCHEMA_IDENTITY_MISMATCH")
    return _build_document(document, expected_id=schema_id, format_checker=checker).validator


class ContractSchemaValidator:
    """Prevalidated local request/capability schemas and schema definitions."""

    def __init__(self, request: _ValidatorDocument, capability: _ValidatorDocument, checker: FormatChecker) -> None:
        self._request = request
        self._capability = capability
        self._checker = checker

    @property
    def format_checker(self) -> FormatChecker:
        """Return a detached checker for scalar inspection only.

        The validators retain a private checker instance. FormatChecker's
        registry is mutable, so returning that live instance would let
        callers disable or replace a required format check after load.
        """
        return create_project_format_checker()

    @property
    def local_reference_count(self) -> int:
        return self._request.reference_count + self._capability.reference_count

    @classmethod
    def load(cls) -> ContractSchemaValidator:
        root = _project_root()
        request_path = _schema_path(
            "engineering_benchmark/assignment-drafts/"
            "c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/"
            "EXECUTION-CONTRACT-V2.schema.json"
        )
        capability_path = _schema_path(
            "engineering_benchmark/assignment-drafts/"
            "c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/"
            "BACKEND-CAPABILITIES.schema.json"
        )
        if not request_path.is_relative_to(root) or not capability_path.is_relative_to(root):
            raise SchemaConfigurationError("SCHEMA_UNREADABLE")
        request_schema = _load_json_schema(request_path, REQUEST_SCHEMA_ID, REQUEST_SCHEMA_SHA256)
        capability_schema = _load_json_schema(
            capability_path, CAPABILITY_SCHEMA_ID, CAPABILITY_SCHEMA_SHA256
        )
        checker = create_project_format_checker()
        request = _build_document(request_schema, expected_id=REQUEST_SCHEMA_ID, format_checker=checker)
        capability = _build_document(
            capability_schema, expected_id=CAPABILITY_SCHEMA_ID, format_checker=checker
        )
        return cls(request, capability, checker)

    @staticmethod
    def _result(validator: Draft202012Validator, instance: Any) -> SchemaValidationResult:
        issues: list[ValidationIssue] = []
        truncated = False
        for error in validator.iter_errors(instance):
            if len(issues) >= MAX_REPORTED_ISSUES:
                truncated = True
                break
            path = "/" + "/".join(
                str(part).replace("~", "~0").replace("/", "~1")
                for part in error.absolute_schema_path
            )
            issues.append(ValidationIssue("SCHEMA_VALIDATION_FAILED", path))
        return SchemaValidationResult(not issues and not truncated, tuple(issues), truncated)

    def validate_request(self, instance: Any) -> SchemaValidationResult:
        return self._result(self._request.validator, instance)

    def validate_capability_record(self, instance: Any) -> SchemaValidationResult:
        return self._result(self._capability.validator, instance)

    def validate_contract_definition(self, name: str, instance: Any) -> SchemaValidationResult:
        allowed = {"externalOperationEvent", "attemptEvent", "externalOperationRecord"}
        if name not in allowed:
            raise SchemaConfigurationError("UNSUPPORTED_REFERENCE")
        reference = f"{REQUEST_SCHEMA_ID}#/$defs/{name}"
        try:
            validator = Draft202012Validator(
                {"$schema": _DRAFT_2020_12, "$ref": reference},
                registry=self._request.registry,
                format_checker=self._checker,
            )
        except (TypeError, ValueError):
            raise SchemaConfigurationError("SCHEMA_INVALID") from None
        return self._result(validator, instance)

