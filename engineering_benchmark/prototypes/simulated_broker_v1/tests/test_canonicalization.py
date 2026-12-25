"""Pure tests for restricted P0-C serialization and scope digest behavior.

Primitive expected-byte literals below are hand-authored conformance examples,
not independently generated project known-answer vectors. Independent vector
comparison remains a separate acceptance gate.
"""

from __future__ import annotations

import json
import hashlib
import unittest
from pathlib import Path

from broker_v1.contract.canonicalization import (
    CanonicalizationError,
    canonicalize_json_value,
    compute_scope_digest,
    project_execution_scope,
    scope_path_inventory,
    _validated_scope_fields,
)
from broker_v1.contract.validation import MAX_SAFE_INTEGER, ParserError, parse_json_value
from test_request_parsing import encoded_request, request_fixture


_DOMAIN = "inspectaitrial.execution-grant-scope.v2"


def _pattern_values(value: object, pointer: str) -> list[object]:
    tokens = pointer[1:].split("/")

    def walk(node: object, index: int) -> list[object]:
        if index == len(tokens):
            return [node]
        token = tokens[index].replace("~1", "/").replace("~0", "~")
        if token == "*":
            if type(node) is list:
                return [item for child in node for item in walk(child, index + 1)]
            if type(node) is dict:
                return [item for key in node for item in walk(node[key], index + 1)]
            return []
        if type(node) is dict and token in node:
            return walk(node[token], index + 1)
        return []

    return walk(value, 0)


def _encoded(value: dict[str, object]) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class PrimitiveCanonicalizationTests(unittest.TestCase):
    """Hand-authored primitive examples; not trusted external implementation output."""

    def test_primitive_object_keys_are_sorted_by_utf16_code_units(self) -> None:
        value = {"\ue000": 1, "😀": 2, "z": 3}
        self.assertEqual(
            canonicalize_json_value(value),
            '{"z":3,"😀":2,"\ue000":1}'.encode("utf-8"),
        )

    def test_utf16_order_differs_from_unicode_code_point_order(self) -> None:
        value = {"\ue000": 1, "😀": 2}
        self.assertEqual(
            canonicalize_json_value(value),
            '{"😀":2,"\ue000":1}'.encode("utf-8"),
        )

    def test_unicode_is_preserved_without_normalization(self) -> None:
        composed = canonicalize_json_value("é")
        decomposed = canonicalize_json_value("e\u0301")
        self.assertEqual(composed, '"é"'.encode("utf-8"))
        self.assertEqual(decomposed, '"e\u0301"'.encode("utf-8"))
        self.assertNotEqual(composed, decomposed)

    def test_required_json_escapes_and_control_characters(self) -> None:
        self.assertEqual(
            canonicalize_json_value('"\\\b\t\n\f\r\x00\x1f'),
            b'"\\"\\\\\\b\\t\\n\\f\\r\\u0000\\u001f"',
        )

    def test_non_ascii_is_not_needlessly_escaped(self) -> None:
        self.assertEqual(canonicalize_json_value("雪"), '"雪"'.encode("utf-8"))

    def test_arrays_preserve_order(self) -> None:
        self.assertEqual(canonicalize_json_value(["second", "first"]), b'["second","first"]')

    def test_safe_integer_endpoints_are_decimal_integers(self) -> None:
        self.assertEqual(canonicalize_json_value(MAX_SAFE_INTEGER), str(MAX_SAFE_INTEGER).encode())
        self.assertEqual(canonicalize_json_value(-MAX_SAFE_INTEGER), str(-MAX_SAFE_INTEGER).encode())

    def test_adjacent_out_of_range_integers_are_rejected(self) -> None:
        for value in (MAX_SAFE_INTEGER + 1, -MAX_SAFE_INTEGER - 1):
            with self.subTest(value=value), self.assertRaises(CanonicalizationError) as caught:
                canonicalize_json_value(value)
            self.assertEqual(caught.exception.category, "UNSAFE_INTEGER")

    def test_float_and_unsupported_python_values_are_rejected(self) -> None:
        for value in (1.0, float("inf"), b"bytes", {1, 2}, (1, 2)):
            with self.subTest(value_type=type(value).__name__), self.assertRaises(CanonicalizationError):
                canonicalize_json_value(value)

    def test_lone_surrogates_in_values_and_keys_are_rejected(self) -> None:
        for value in ("\ud800", {"\udfff": 1}):
            with self.subTest(value_type=type(value).__name__), self.assertRaises(CanonicalizationError) as caught:
                canonicalize_json_value(value)
            self.assertEqual(caught.exception.category, "INVALID_UNICODE")


class ScopeProjectionTests(unittest.TestCase):
    def test_all_61_authoritative_paths_reconcile_in_both_directions(self) -> None:
        inventory = scope_path_inventory()
        self.assertEqual(len(inventory), 61)
        fixture = request_fixture()
        projection = project_execution_scope(encoded_request(fixture))
        direct = [(path, classification) for path, classification in inventory if classification == "DIRECTLY BOUND"]
        self.assertEqual(len(direct), 51)
        counts = {label: sum(classification == label for _, classification in inventory) for label in (
            "DIRECTLY BOUND", "EXCLUDED WITH SECURITY RATIONALE", "TRANSITIVELY BOUND",
            "CONSTRAINED LATE ASSIGNMENT",
        )}
        self.assertEqual(counts, {
            "DIRECTLY BOUND": 51, "EXCLUDED WITH SECURITY RATIONALE": 3,
            "TRANSITIVELY BOUND": 5, "CONSTRAINED LATE ASSIGNMENT": 2,
        })
        for path, classification in inventory:
            with self.subTest(path=path, classification=classification):
                source_values = _pattern_values(fixture, path) if path.startswith("/") else []
                projected_values = _pattern_values(projection, path) if path.startswith("/") else []
                if classification == "DIRECTLY BOUND":
                    self.assertTrue(source_values, "fixture must exercise every direct path pattern")
                    self.assertEqual(projected_values, source_values)
                else:
                    self.assertEqual(projected_values, [])

    def test_non_pointer_descriptors_are_retained_with_authoritative_classes(self) -> None:
        inventory = scope_path_inventory()
        expected = {
            "grant issuer authentication/integrity": "TRANSITIVELY BOUND",
            "backend-selected worker_id": "CONSTRAINED LATE ASSIGNMENT",
            "external operation_id": "CONSTRAINED LATE ASSIGNMENT",
            "output destination": "TRANSITIVELY BOUND",
        }
        self.assertEqual({path: classification for path, classification in inventory if not path.startswith("/")}, expected)
        projection = project_execution_scope(encoded_request())
        for descriptor in expected:
            self.assertEqual(_pattern_values(projection, descriptor), [])

    def test_inventory_validator_rejects_malformed_direct_pointer(self) -> None:
        document = json.loads((
            Path(__file__).resolve().parents[3]
            / "assignment-drafts/c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/GRANT-SCOPE-FIELDS.json"
        ).read_text())
        document["fields"][0]["path"] = "//contract_version"
        with self.assertRaises(CanonicalizationError) as caught:
            _validated_scope_fields(document)
        self.assertEqual(caught.exception.category, "SCOPE_SPEC_INVALID")

    def test_inventory_validator_rejects_unknown_classification(self) -> None:
        document = json.loads((
            Path(__file__).resolve().parents[3]
            / "assignment-drafts/c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/GRANT-SCOPE-FIELDS.json"
        ).read_text())
        document["fields"][0]["class"] = "SOMETHING ELSE"
        with self.assertRaises(CanonicalizationError) as caught:
            _validated_scope_fields(document)
        self.assertEqual(caught.exception.category, "SCOPE_SPEC_INVALID")

    def test_inventory_validator_rejects_duplicate_paths_and_descriptor_class_conflicts(self) -> None:
        authority = (
            Path(__file__).resolve().parents[3]
            / "assignment-drafts/c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/GRANT-SCOPE-FIELDS.json"
        )
        duplicate = json.loads(authority.read_text())
        duplicate["fields"][1]["path"] = duplicate["fields"][0]["path"]
        with self.assertRaises(CanonicalizationError):
            _validated_scope_fields(duplicate)
        conflict = json.loads(authority.read_text())
        descriptor = next(item for item in conflict["fields"] if item["path"] == "output destination")
        descriptor["class"] = "DIRECTLY BOUND"
        with self.assertRaises(CanonicalizationError):
            _validated_scope_fields(conflict)

    def test_valid_request_reaches_projection_and_digest_construction(self) -> None:
        payload = encoded_request()
        self.assertTrue(project_execution_scope(payload))
        result = compute_scope_digest(payload)
        self.assertTrue(result.canonical_preimage)
        self.assertRegex(result.digest, r"\Asha256:[0-9a-f]{64}\Z")

    def test_scope_excludes_authorization_envelope_and_non_direct_fields(self) -> None:
        projection = project_execution_scope(encoded_request())
        self.assertNotIn("authorization", projection)
        self.assertNotIn("grant_id", projection)
        self.assertNotIn("expires_at", projection)

    def test_permitted_nulls_are_preserved(self) -> None:
        projection = project_execution_scope(encoded_request())
        self.assertIsNone(projection["bindings"]["credential_scope_id"])
        self.assertIsNone(projection["limits"]["inference_budget_id"])

    def test_missing_direct_required_field_is_rejected(self) -> None:
        request = request_fixture()
        del request["request_id"]
        with self.assertRaises(ParserError):
            project_execution_scope(_encoded(request))

    def test_missing_required_nullable_field_is_not_defaulted(self) -> None:
        request = request_fixture()
        del request["bindings"]["credential_scope_id"]
        with self.assertRaises(ParserError):
            project_execution_scope(_encoded(request))

    def test_unknown_contract_and_nested_fields_are_rejected(self) -> None:
        for mutate in (
            lambda value: value.update({"unlisted": "x"}),
            lambda value: value["bindings"].update({"unlisted": "x"}),
        ):
            request = request_fixture()
            mutate(request)
            with self.subTest(keys=tuple(request)):
                with self.assertRaises(ParserError):
                    project_execution_scope(_encoded(request))

    def test_schema_rejected_control_character_does_not_reach_projection(self) -> None:
        request = request_fixture()
        request["request_id"] = "11111111-1111-4111-8111-11111111\u0001"
        with self.assertRaises(CanonicalizationError) as caught:
            project_execution_scope(_encoded(request))
        self.assertEqual(caught.exception.category, "REQUEST_SCHEMA_INVALID")

    def test_strict_input_boundary_rejects_float_exponent_negative_zero_and_lone_surrogate(self) -> None:
        for token in (b"1.0", b"1e0", b"-0"):
            raw = encoded_request().replace(b'"sequence":1', b'"sequence":' + token)
            with self.subTest(token=token), self.assertRaises(ParserError):
                project_execution_scope(raw)
        raw = encoded_request().replace(b"project-synthetic-1", b"\\ud800")
        with self.assertRaises(ParserError):
            project_execution_scope(raw)

    def test_duplicate_object_members_are_rejected_before_projection(self) -> None:
        raw = encoded_request()[:-1] + b',"project_id":"project-synthetic-2"}'
        with self.assertRaises(ParserError) as caught:
            project_execution_scope(raw)
        self.assertEqual(caught.exception.category, "DUPLICATE_KEY")

    def test_invalid_utf8_is_rejected_before_projection(self) -> None:
        with self.assertRaises(ParserError) as caught:
            project_execution_scope(b'{"request_id":"\xff"}')
        self.assertEqual(caught.exception.category, "INVALID_UTF8")


class ScopeDigestTests(unittest.TestCase):
    def test_domain_separated_preimage_and_digest_format(self) -> None:
        result = compute_scope_digest(encoded_request())
        self.assertEqual(result.projection_version, "execution_scope_v2")
        self.assertEqual(result.digest_spec_version, "JCS-RFC8785-SHA256-DOMAIN-v1")
        self.assertTrue(result.canonical_preimage.startswith(b'{"domain":"' + _DOMAIN.encode() + b'","scope":'))
        self.assertRegex(result.digest, r"\Asha256:[0-9a-f]{64}\Z")
        self.assertNotIn(b'"authorization"', result.canonical_preimage)

    def test_preimage_bytes_are_the_domain_wrapper_over_exact_projection(self) -> None:
        payload = encoded_request()
        result = compute_scope_digest(payload)
        # Manually derived from the fixture and 51 DIRECTLY BOUND paths.
        # No candidate projection or canonicalizer produces this expectation.
        expected_projection = {
            "contract_version": 2,
            "digest_spec_version": "JCS-RFC8785-SHA256-DOMAIN-v1",
            "request_id": "11111111-1111-4111-8111-111111111111",
            "idempotency_key": "synthetic-key-0001",
            "attempt_id": "22222222-2222-4222-8222-222222222222",
            "project_id": "project-synthetic-1",
            "principal_id": "principal-synthetic-1",
            "agent": {"id": "agent-synthetic-1", "role": "validator"},
            "parent": {"task_id": "task-synthetic-1", "session_id": "session-synthetic-1", "sequence": 1},
            "operation": "EXECUTE_ATTEMPT",
            "backend": {"backend_id": "simulated-broker", "implementation_version": "fixture-v1", "configuration_digest": "sha256:" + "0" * 64},
            "required_capabilities": ["synthetic.validation"],
            "bindings": {
                "source_revision": "fixture-rev-1", "input_manifest_digest": "sha256:" + "1" * 64,
                "executable_digest": "sha256:" + "2" * 64,
                "interpreter_identity": {"path": "/synthetic/python", "digest": "sha256:" + "3" * 64, "version": "3.13.18"},
                "argv": ["tool", "--check"], "cwd": "/synthetic/work",
                "environment_bindings": {"MODE": "test"}, "writable_scopes": ["/synthetic/out"],
                "worker_image_digest": "sha256:" + "4" * 64,
                "isolation_policy_digest": "sha256:" + "5" * 64, "network_policy_id": "none",
                "credential_scope_id": None, "approved_policy_versions": ["policy-v1"],
                "approved_skill_versions": ["candidate-v1"],
                "capability_qualification_bindings": [{
                    "capability_id": "synthetic.validation", "qualification_digest": "sha256:" + "6" * 64,
                    "qualification_scope_digest": "sha256:" + "7" * 64,
                }],
                "output_constraints": [{"destination_id": "synthetic-output", "writable_scope_ref": "/synthetic/out", "max_bytes": 1024}],
            },
            "limits": {
                "cpu_millis": 1000, "memory_bytes": 1_048_576, "process_count": 1,
                "disk_bytes": 1_048_576, "file_bytes": 262_144,
                "output_bytes_per_stream": 65_536, "output_bytes_total": 131_072,
                "wall_millis": 5000, "project_concurrency": 1, "agent_concurrency": 1,
                "execution_budget_id": "budget-synthetic", "inference_budget_id": None,
            },
        }
        # This exact wrapper literal is hand-derived, not a trusted external JCS vector.
        self.assertEqual(project_execution_scope(payload), expected_projection)
        # Exact literal bytes are independently derived from this hand-authored projection.
        expected_preimage = b'{"domain":"inspectaitrial.execution-grant-scope.v2","scope":{"agent":{"id":"agent-synthetic-1","role":"validator"},"attempt_id":"22222222-2222-4222-8222-222222222222","backend":{"backend_id":"simulated-broker","configuration_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","implementation_version":"fixture-v1"},"bindings":{"approved_policy_versions":["policy-v1"],"approved_skill_versions":["candidate-v1"],"argv":["tool","--check"],"capability_qualification_bindings":[{"capability_id":"synthetic.validation","qualification_digest":"sha256:6666666666666666666666666666666666666666666666666666666666666666","qualification_scope_digest":"sha256:7777777777777777777777777777777777777777777777777777777777777777"}],"credential_scope_id":null,"cwd":"/synthetic/work","environment_bindings":{"MODE":"test"},"executable_digest":"sha256:2222222222222222222222222222222222222222222222222222222222222222","input_manifest_digest":"sha256:1111111111111111111111111111111111111111111111111111111111111111","interpreter_identity":{"digest":"sha256:3333333333333333333333333333333333333333333333333333333333333333","path":"/synthetic/python","version":"3.13.18"},"isolation_policy_digest":"sha256:5555555555555555555555555555555555555555555555555555555555555555","network_policy_id":"none","output_constraints":[{"destination_id":"synthetic-output","max_bytes":1024,"writable_scope_ref":"/synthetic/out"}],"source_revision":"fixture-rev-1","worker_image_digest":"sha256:4444444444444444444444444444444444444444444444444444444444444444","writable_scopes":["/synthetic/out"]},"contract_version":2,"digest_spec_version":"JCS-RFC8785-SHA256-DOMAIN-v1","idempotency_key":"synthetic-key-0001","limits":{"agent_concurrency":1,"cpu_millis":1000,"disk_bytes":1048576,"execution_budget_id":"budget-synthetic","file_bytes":262144,"inference_budget_id":null,"memory_bytes":1048576,"output_bytes_per_stream":65536,"output_bytes_total":131072,"process_count":1,"project_concurrency":1,"wall_millis":5000},"operation":"EXECUTE_ATTEMPT","parent":{"sequence":1,"session_id":"session-synthetic-1","task_id":"task-synthetic-1"},"principal_id":"principal-synthetic-1","project_id":"project-synthetic-1","request_id":"11111111-1111-4111-8111-111111111111","required_capabilities":["synthetic.validation"]}}'
        self.assertEqual(result.canonical_preimage, expected_preimage)
        self.assertEqual(result.projection_version, "execution_scope_v2")
        self.assertEqual(result.digest_spec_version, "JCS-RFC8785-SHA256-DOMAIN-v1")
        self.assertEqual(result.digest, "sha256:" + hashlib.sha256(expected_preimage).hexdigest())
        self.assertEqual(result, compute_scope_digest(payload))

    def test_digest_is_reproducible_for_identical_input(self) -> None:
        payload = encoded_request()
        self.assertEqual(compute_scope_digest(payload), compute_scope_digest(payload))

    def test_input_property_order_does_not_change_scope_digest(self) -> None:
        request = request_fixture()
        reordered = dict(reversed(list(request.items())))
        self.assertEqual(compute_scope_digest(_encoded(request)), compute_scope_digest(_encoded(reordered)))

    def test_ordered_scope_mutation_changes_preimage_and_digest(self) -> None:
        request = request_fixture()
        request["bindings"]["argv"] = ["--check", "tool"]
        mutated = compute_scope_digest(_encoded(request))
        original = compute_scope_digest(encoded_request())
        self.assertNotEqual(mutated.canonical_preimage, original.canonical_preimage)
        self.assertNotEqual(mutated.digest, original.digest)

    def test_domain_wrapper_primitive_expected_bytes(self) -> None:
        # Hand-authored primitive-only expectation; not an independent project vector.
        expected = b'{"domain":"inspectaitrial.execution-grant-scope.v2","scope":{"a":1}}'
        actual = canonicalize_json_value({"scope": {"a": 1}, "domain": _DOMAIN})
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
