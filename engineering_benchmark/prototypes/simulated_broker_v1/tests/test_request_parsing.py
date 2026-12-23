"""Deterministic, in-memory P0-A parser and immutable-record tests."""

from __future__ import annotations

import json
import unittest
from dataclasses import FrozenInstanceError

from broker_v1.contract import (
    MAX_CONTAINER_ITEMS,
    MAX_INPUT_BYTES,
    MAX_NESTING_DEPTH,
    MAX_SAFE_INTEGER,
    MAX_STRING_BYTES,
    ExecutionRequest,
    ParserError,
    parse_json_value,
    parse_request,
)


def request_fixture() -> dict[str, object]:
    """Return complete deterministic request-shaped data with no authority."""
    return {
        "contract_version": 2,
        "digest_spec_version": "JCS-RFC8785-SHA256-DOMAIN-v1",
        "request_id": "11111111-1111-4111-8111-111111111111",
        "attempt_id": "22222222-2222-4222-8222-222222222222",
        "idempotency_key": "synthetic-key-0001",
        "project_id": "project-synthetic-1",
        "principal_id": "principal-synthetic-1",
        "agent": {"id": "agent-synthetic-1", "role": "validator"},
        "parent": {
            "task_id": "task-synthetic-1",
            "session_id": "session-synthetic-1",
            "sequence": 1,
        },
        "operation": "EXECUTE_ATTEMPT",
        "backend": {
            "backend_id": "simulated-broker",
            "implementation_version": "fixture-v1",
            "configuration_digest": "sha256:" + "0" * 64,
        },
        "required_capabilities": ["synthetic.validation"],
        "bindings": {
            "source_revision": "fixture-rev-1",
            "input_manifest_digest": "sha256:" + "1" * 64,
            "executable_digest": "sha256:" + "2" * 64,
            "interpreter_identity": {
                "path": "/synthetic/python",
                "digest": "sha256:" + "3" * 64,
                "version": "3.13.18",
            },
            "argv": ["tool", "--check"],
            "cwd": "/synthetic/work",
            "environment_bindings": {"MODE": "test"},
            "writable_scopes": ["/synthetic/out"],
            "worker_image_digest": "sha256:" + "4" * 64,
            "isolation_policy_digest": "sha256:" + "5" * 64,
            "network_policy_id": "none",
            "credential_scope_id": None,
            "approved_policy_versions": ["policy-v1"],
            "approved_skill_versions": ["candidate-v1"],
            "capability_qualification_bindings": [
                {
                    "capability_id": "synthetic.validation",
                    "qualification_digest": "sha256:" + "6" * 64,
                    "qualification_scope_digest": "sha256:" + "7" * 64,
                }
            ],
            "output_constraints": [
                {
                    "destination_id": "synthetic-output",
                    "writable_scope_ref": "/synthetic/out",
                    "max_bytes": 1024,
                }
            ],
        },
        "limits": {
            "cpu_millis": 1000,
            "memory_bytes": 1_048_576,
            "process_count": 1,
            "disk_bytes": 1_048_576,
            "file_bytes": 262_144,
            "output_bytes_per_stream": 65_536,
            "output_bytes_total": 131_072,
            "wall_millis": 5000,
            "project_concurrency": 1,
            "agent_concurrency": 1,
            "execution_budget_id": "budget-synthetic",
            "inference_budget_id": None,
        },
        "authorization": {
            "grant_id": "33333333-3333-4333-8333-333333333333",
            "issuer_id": "issuer-synthetic",
            "scope_digest": "sha256:" + "8" * 64,
            "expires_at": "2030-01-01T00:00:00.000Z",
            "revocation_epoch": 0,
            "single_use": True,
        },
    }


def encoded_request(value: dict[str, object] | None = None) -> bytes:
    return json.dumps(
        request_fixture() if value is None else value,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")


class StrictJsonBoundaryTests(unittest.TestCase):
    def assert_category(self, category: str, data: bytes | bytearray) -> None:
        with self.assertRaises(ParserError) as caught:
            parse_json_value(data)  # type: ignore[arg-type]
        self.assertEqual(caught.exception.category, category)

    def test_full_request_is_accepted(self) -> None:
        result = parse_request(encoded_request())
        self.assertIsInstance(result, ExecutionRequest)
        self.assertEqual(result.project_id, "project-synthetic-1")
        self.assertIsNone(result.bindings.credential_scope_id)

    def test_request_bytes_exactly_at_input_limit_are_accepted(self) -> None:
        payload = encoded_request()
        padded = b" " * (MAX_INPUT_BYTES - len(payload)) + payload
        self.assertEqual(len(padded), MAX_INPUT_BYTES)
        self.assertIsInstance(parse_request(padded), ExecutionRequest)

    def test_request_over_input_limit_is_rejected_before_decode(self) -> None:
        self.assert_category("INPUT_TOO_LARGE", b" " * (MAX_INPUT_BYTES + 1))

    def test_non_bytes_input_is_rejected(self) -> None:
        self.assert_category("INVALID_INPUT_TYPE", bytearray(b"{}"))

    def test_invalid_utf8_is_rejected(self) -> None:
        self.assert_category("INVALID_UTF8", b'{"x":"\xff"}')

    def test_utf8_bom_is_rejected(self) -> None:
        self.assert_category("INVALID_JSON", b"\xef\xbb\xbf{}")

    def test_duplicate_top_level_key_is_rejected(self) -> None:
        raw = encoded_request().replace(
            b'"contract_version":2,',
            b'"contract_version":2,"contract_version":2,',
            1,
        )
        with self.assertRaises(ParserError) as caught:
            parse_request(raw)
        self.assertEqual(caught.exception.category, "DUPLICATE_KEY")

    def test_duplicate_nested_key_is_rejected(self) -> None:
        raw = encoded_request().replace(
            b'"agent":{"id":"agent-synthetic-1",',
            b'"agent":{"id":"agent-synthetic-1","id":"other",',
            1,
        )
        with self.assertRaises(ParserError) as caught:
            parse_request(raw)
        self.assertEqual(caught.exception.category, "DUPLICATE_KEY")

    def test_float_forms_are_rejected(self) -> None:
        for token in (b"0.0", b"1e0", b"-0.0"):
            with self.subTest(token=token):
                self.assert_category("UNSUPPORTED_NUMBER", token)

    def test_nonfinite_constants_are_rejected(self) -> None:
        for token in (b"NaN", b"Infinity", b"-Infinity"):
            with self.subTest(token=token):
                self.assert_category("UNSUPPORTED_NUMBER", token)

    def test_negative_zero_integer_is_rejected(self) -> None:
        self.assert_category("UNSUPPORTED_NUMBER", b"-0")

    def test_safe_integer_boundaries_are_accepted(self) -> None:
        self.assertEqual(parse_json_value(str(MAX_SAFE_INTEGER).encode()), MAX_SAFE_INTEGER)
        self.assertEqual(parse_json_value(str(-MAX_SAFE_INTEGER).encode()), -MAX_SAFE_INTEGER)

    def test_out_of_range_integers_are_rejected(self) -> None:
        self.assert_category("UNSUPPORTED_NUMBER", str(MAX_SAFE_INTEGER + 1).encode())
        self.assert_category("UNSUPPORTED_NUMBER", str(-MAX_SAFE_INTEGER - 1).encode())

    def test_supplementary_unicode_is_preserved(self) -> None:
        self.assertEqual(parse_json_value('"🙂"'.encode("utf-8")), "🙂")

    def test_escaped_supplementary_unicode_is_preserved(self) -> None:
        self.assertEqual(parse_json_value(b'"\\ud83d\\ude42"'), "🙂")

    def test_unicode_is_not_normalized(self) -> None:
        composed = parse_json_value('"é"'.encode("utf-8"))
        decomposed = parse_json_value('"e\u0301"'.encode("utf-8"))
        self.assertNotEqual(composed, decomposed)

    def test_lone_high_surrogate_is_rejected(self) -> None:
        self.assert_category("INVALID_UNICODE", b'"\\ud800"')

    def test_lone_low_surrogate_is_rejected(self) -> None:
        self.assert_category("INVALID_UNICODE", b'"\\udfff"')

    def test_nesting_limit_is_enforced_before_json_decode(self) -> None:
        raw = b"[" * (MAX_NESTING_DEPTH + 1) + b"0" + b"]" * (MAX_NESTING_DEPTH + 1)
        self.assert_category("NESTING_LIMIT", raw)

    def test_brackets_in_json_strings_do_not_count_as_nesting(self) -> None:
        self.assertEqual(parse_json_value(b'"[[[{{{"'), "[[[{{{")

    def test_container_item_limit_is_enforced(self) -> None:
        raw = b"[" + b",".join([b"0"] * (MAX_CONTAINER_ITEMS + 1)) + b"]"
        self.assert_category("STRUCTURE_LIMIT", raw)

    def test_string_byte_limit_is_enforced(self) -> None:
        raw = b'"' + b"a" * (MAX_STRING_BYTES + 1) + b'"'
        self.assert_category("STRUCTURE_LIMIT", raw)

    def test_malformed_json_has_stable_category(self) -> None:
        self.assert_category("INVALID_JSON", b'{"x":]')

    def test_array_order_is_preserved(self) -> None:
        self.assertEqual(parse_json_value(b'["second","first"]'), ["second", "first"])


class TypedRequestShapeTests(unittest.TestCase):
    def assert_request_shape_error(self, value: dict[str, object]) -> None:
        with self.assertRaises(ParserError) as caught:
            parse_request(encoded_request(value))
        self.assertEqual(caught.exception.category, "INVALID_RECORD_SHAPE")

    def test_missing_required_field_is_rejected(self) -> None:
        value = request_fixture()
        del value["project_id"]
        self.assert_request_shape_error(value)

    def test_explicit_null_for_nonnullable_field_is_rejected(self) -> None:
        value = request_fixture()
        value["project_id"] = None
        self.assert_request_shape_error(value)

    def test_unknown_top_level_field_is_rejected(self) -> None:
        value = request_fixture()
        value["unknown"] = "synthetic"
        self.assert_request_shape_error(value)

    def test_unknown_closed_nested_field_is_rejected(self) -> None:
        value = request_fixture()
        value["agent"]["unknown"] = "synthetic"  # type: ignore[index]
        self.assert_request_shape_error(value)

    def test_boolean_is_not_accepted_as_integer(self) -> None:
        value = request_fixture()
        value["parent"]["sequence"] = True  # type: ignore[index]
        self.assert_request_shape_error(value)

    def test_invalid_constant_record_values_are_rejected(self) -> None:
        for field, wrong in (("contract_version", True), ("operation", "OTHER")):
            with self.subTest(field=field):
                value = request_fixture()
                value[field] = wrong
                self.assert_request_shape_error(value)

    def test_grant_data_is_not_an_authorization_claim(self) -> None:
        result = parse_request(encoded_request())
        self.assertEqual(result.authorization.grant_id, "33333333-3333-4333-8333-333333333333")
        self.assertFalse(hasattr(result.authorization, "authorized"))
        self.assertFalse(hasattr(result.authorization, "consumed"))

    def test_nested_records_and_collections_are_immutable(self) -> None:
        result = parse_request(encoded_request())
        self.assertIsInstance(result.bindings.argv, tuple)
        self.assertIsInstance(result.bindings.environment_bindings, tuple)
        self.assertIsInstance(result.bindings.capability_qualification_bindings, tuple)
        self.assertIsInstance(result.bindings.output_constraints, tuple)
        with self.assertRaises(FrozenInstanceError):
            result.project_id = "changed"  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            result.bindings.argv.append("mutated")  # type: ignore[attr-defined]
        with self.assertRaises(FrozenInstanceError):
            result.bindings.interpreter_identity.version = "changed"  # type: ignore[misc]

    def test_error_output_does_not_include_input_value(self) -> None:
        secret_marker = "SYNTHETIC-DO-NOT-ECHO-7b6d09"
        raw = ("not-json-" + secret_marker).encode()
        with self.assertRaises(ParserError) as caught:
            parse_json_value(raw)
        rendered = str(caught.exception) + repr(caught.exception) + repr(caught.exception.to_dict())
        self.assertNotIn(secret_marker, rendered)
        self.assertEqual(caught.exception.to_dict()["category"], "INVALID_JSON")


if __name__ == "__main__":
    unittest.main()
