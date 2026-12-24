"""Declarative P0-B schema tests; synthetic fixtures only, not run here."""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from jsonschema import FormatChecker

from broker_v1.contract.schema_validation import (
    CAPABILITY_SCHEMA_ID,
    REQUEST_SCHEMA_ID,
    ContractSchemaValidator,
    SchemaConfigurationError,
    build_validator_for_schema,
    create_project_format_checker,
)
from test_request_parsing import request_fixture

_PROTOTYPE_ROOT = Path(__file__).resolve().parents[1]
_WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
_TIMESTAMP_CASES = (
    _WORKSPACE_ROOT
    / "engineering_benchmark/evidence/c4.1.1-p0-final-targeted-correction-evidence-20261223"
    / "P0-TIMESTAMP-ACCEPTANCE-CASES.json"
)
_VALID_TS = "2030-01-15T12:34:56.789Z"
_DIGEST = "sha256:" + "0" * 64


def capability_record_fixture(
    *, simulated: bool = True, os_family: str | None = None
) -> dict[str, object]:
    """Complete schema-valid synthetic capability data; no trusted authority."""
    family = ("SIMULATED" if simulated else "MACOS") if os_family is None else os_family
    return {
        "schema_version": 1,
        "backend_id": "fixture:backend-a",
        "implementation_version": "fixture-v1",
        "configuration_digest": _DIGEST,
        "platform_identity": {
            "os_family": family,
            "os_version": "fixture-os",
            "architecture": "fixture-arch",
            "platform_digest": _DIGEST,
        },
        "simulated": simulated,
        "capabilities": [
            {
                "capability_id": "fixture:isolated-execution",
                "advertised": True,
                "qualification_status": "PROPOSED",
                "worker_image_digest": _DIGEST,
                "isolation_policy_digest": _DIGEST,
                "qualification_evidence": [_DIGEST],
                "qualification_scope": {
                    "limits": {"cpu_millis": 1000},
                    "network_policy_id": "fixture:none",
                    "credential_scope_id": None,
                },
                "validity": {
                    "qualified_at": _VALID_TS,
                    "expires_at": None,
                    "status": "PENDING",
                    "refresh_interval_seconds": 300,
                    "refresh_due_at": None,
                },
                "invalidation_conditions": ["fixture:identity-change"],
                "qualification_id": "44444444-4444-4444-8444-444444444444",
                "qualification_digest": _DIGEST,
                "qualification_scope_digest": _DIGEST,
                "qualification_authority_id": "fixture:untrusted-authority-data",
                "covered_identity_paths": ["/backend_id"],
                "impact_assessment_policy_id": "fixture:policy-v1",
            }
        ],
    }


def _date_time_paths(document: object, path: str = "") -> list[str]:
    paths: list[str] = []
    if isinstance(document, dict):
        if document.get("format") == "date-time":
            paths.append(path)
        for key, value in document.items():
            paths.extend(_date_time_paths(value, f"{path}/{key}"))
    elif isinstance(document, list):
        for index, value in enumerate(document):
            paths.extend(_date_time_paths(value, f"{path}/{index}"))
    return paths


def _operation_event() -> dict[str, object]:
    return {
        "event_id": "55555555-5555-4555-8555-555555555555",
        "event_kind": "INTENT_DURABLE",
        "durable_sequence": 1,
        "recorded_at": _VALID_TS,
        "external_occurrence_time": _VALID_TS,
    }


def _attempt_event() -> dict[str, object]:
    return {
        "schema_version": 1,
        "event_id": "66666666-6666-4666-8666-666666666666",
        "attempt_id": "22222222-2222-4222-8222-222222222222",
        "project_id": "project-synthetic-1",
        "transition_id": "T01",
        "event_type": "ATTEMPT_CREATED",
        "producer": {"kind": "BROKER", "principal_id": "fixture:broker"},
        "durable_sequence": 1,
        "external_occurrence_time": None,
        "broker_receipt_time": _VALID_TS,
        "durable_commit_id": "77777777-7777-4777-8777-777777777777",
        "previous_event_id": None,
        "previous_event_digest": None,
        "payload_digest": _DIGEST,
        "integrity": {
            "chain_spec_version": "attempt-event-chain-v1",
            "digest_algorithm": "sha256",
            "chain_digest": _DIGEST,
        },
        "evidence_refs": [],
    }


class SchemaValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = ContractSchemaValidator.load()

    def test_schema_meta_validation_accepts_authoritative_draft_2020_12_schema(self) -> None:
        self.assertEqual(self.bundle._request.schema["$id"], REQUEST_SCHEMA_ID)
        self.assertEqual(self.bundle._capability.schema["$id"], CAPABILITY_SCHEMA_ID)

    def test_schema_configuration_fails_on_missing_required_uuid_checker(self) -> None:
        schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "urn:test:uuid", "type": "string", "format": "uuid"}
        with self.assertRaises(SchemaConfigurationError) as caught:
            build_validator_for_schema(schema, format_checker=FormatChecker(formats=[]))
        self.assertEqual(caught.exception.category, "MISSING_FORMAT_CHECKER")

    def test_schema_configuration_fails_on_missing_required_datetime_checker(self) -> None:
        schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "urn:test:datetime", "type": "string", "format": "date-time"}
        with self.assertRaises(SchemaConfigurationError) as caught:
            build_validator_for_schema(schema, format_checker=FormatChecker(formats=[]))
        self.assertEqual(caught.exception.category, "MISSING_FORMAT_CHECKER")

    def test_schema_configuration_fails_on_unknown_format(self) -> None:
        schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "urn:test:unknown", "type": "string", "format": "fixture-unknown"}
        with self.assertRaises(SchemaConfigurationError) as caught:
            build_validator_for_schema(schema)
        self.assertEqual(caught.exception.category, "UNKNOWN_FORMAT")

    def test_schema_configuration_fails_on_invalid_draft_schema(self) -> None:
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "urn:test:invalid-schema",
            "type": "not-a-json-schema-type",
        }
        with self.assertRaises(SchemaConfigurationError) as caught:
            build_validator_for_schema(schema)
        self.assertEqual(caught.exception.category, "SCHEMA_INVALID")

    def test_schema_configuration_resolves_only_bundled_local_references(self) -> None:
        self.assertGreater(self.bundle.local_reference_count, 0)
        self.assertEqual(set(self.bundle.format_checker.checkers), {"uuid", "date-time"})
        remote = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "urn:test:remote-ref",
            "$ref": "https://example.invalid/schema.json",
        }
        with self.assertRaises(SchemaConfigurationError) as caught:
            build_validator_for_schema(remote)
        self.assertEqual(caught.exception.category, "EXTERNAL_REFERENCE_FORBIDDEN")

    def test_public_format_checker_mutations_do_not_weaken_authoritative_validators(self) -> None:
        valid_request = request_fixture()
        invalid_request_time = request_fixture()
        invalid_request_time["authorization"]["expires_at"] = "2030-01-15T12:34:60.789Z"
        invalid_request_uuid = request_fixture()
        invalid_request_uuid["request_id"] = "not-a-uuid"

        # This public checker is intentionally mutable. Its removal of a
        # required format demonstrates that it is not the validator's live
        # checker; authoritative validation remains unchanged.
        detached = self.bundle.format_checker
        self.assertTrue(detached.conforms(valid_request["authorization"]["expires_at"], "date-time"))
        self.assertFalse(detached.conforms(invalid_request_time["authorization"]["expires_at"], "date-time"))
        detached.checkers.pop("date-time")
        self.assertTrue(detached.conforms(invalid_request_time["authorization"]["expires_at"], "date-time"))
        self.assertTrue(self.bundle.validate_request(valid_request).valid)
        self.assertFalse(self.bundle.validate_request(invalid_request_time).valid)

        # Replacement by a permissive callback also affects only the detached
        # copy. Exercise the request and event validator paths.
        replacement = self.bundle.format_checker
        replacement.checks("date-time")(lambda _value: True)
        replacement.checks("uuid")(lambda _value: True)
        invalid_event_time = _operation_event()
        invalid_event_time["recorded_at"] = "2030-02-28T23:59:60.000Z"
        invalid_event_uuid = _operation_event()
        invalid_event_uuid["event_id"] = "not-a-uuid"

        self.assertTrue(self.bundle.validate_contract_definition("externalOperationEvent", _operation_event()).valid)
        self.assertFalse(self.bundle.validate_contract_definition("externalOperationEvent", invalid_event_time).valid)
        self.assertFalse(self.bundle.validate_contract_definition("externalOperationEvent", invalid_event_uuid).valid)
        self.assertFalse(self.bundle.validate_request(invalid_request_uuid).valid)

    def test_schema_validation_accepts_complete_valid_request(self) -> None:
        result = self.bundle.validate_request(request_fixture())
        self.assertTrue(result.valid)
        self.assertEqual(result.issues, ())

    def test_schema_validation_preserves_required_nullable_values(self) -> None:
        request = request_fixture()
        self.assertIsNone(request["bindings"]["credential_scope_id"])
        self.assertIsNone(request["limits"]["inference_budget_id"])
        self.assertTrue(self.bundle.validate_request(request).valid)
        capability = capability_record_fixture()
        validity = capability["capabilities"][0]["validity"]
        self.assertIsNone(validity["expires_at"])
        self.assertIsNone(validity["refresh_due_at"])
        self.assertTrue(self.bundle.validate_capability_record(capability).valid)
        # The schema also permits null for both a nullable UUID and timestamp
        # in an attempt event. Format checking applies only to string values.
        self.assertTrue(
            self.bundle.validate_contract_definition("attemptEvent", _attempt_event()).valid
        )

    def test_schema_validation_rejects_each_missing_required_property(self) -> None:
        schema = self.bundle._request.schema
        for name in schema["required"]:
            request = request_fixture()
            del request[name]
            with self.subTest(required=name):
                self.assertFalse(self.bundle.validate_request(request).valid)

    def test_schema_validation_rejects_prohibited_null_and_wrong_types(self) -> None:
        cases = []
        value = request_fixture(); value["request_id"] = None; cases.append(value)
        value = request_fixture(); value["contract_version"] = True; cases.append(value)
        value = request_fixture(); value["authorization"]["single_use"] = 1; cases.append(value)
        value = request_fixture(); value["limits"]["cpu_millis"] = True; cases.append(value)
        for case in cases:
            with self.subTest(case=cases.index(case)):
                self.assertFalse(self.bundle.validate_request(case).valid)

    def test_schema_validation_rejects_closed_object_unknown_properties(self) -> None:
        mutations = [
            (lambda x: x.update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["agent"].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["parent"].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["backend"].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["bindings"].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["bindings"]["interpreter_identity"].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["bindings"]["capability_qualification_bindings"][0].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["bindings"]["output_constraints"][0].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["limits"].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
            (lambda x: x["authorization"].update({"unexpected": "SYNTHETIC_SECRET_MARKER"})),
        ]
        for mutate in mutations:
            value = request_fixture(); mutate(value)
            self.assertFalse(self.bundle.validate_request(value).valid)
        capability = capability_record_fixture()
        capability["platform_identity"]["unexpected"] = "SYNTHETIC_SECRET_MARKER"
        self.assertFalse(self.bundle.validate_capability_record(capability).valid)
        capability = capability_record_fixture()
        capability["capabilities"][0]["unexpected"] = "SYNTHETIC_SECRET_MARKER"
        self.assertFalse(self.bundle.validate_capability_record(capability).valid)
        capability = capability_record_fixture()
        capability["capabilities"][0]["qualification_scope"]["unexpected"] = "SYNTHETIC_SECRET_MARKER"
        self.assertFalse(self.bundle.validate_capability_record(capability).valid)
        capability = capability_record_fixture()
        capability["capabilities"][0]["validity"]["unexpected"] = "SYNTHETIC_SECRET_MARKER"
        self.assertFalse(self.bundle.validate_capability_record(capability).valid)

    def test_schema_validation_enforces_enums_and_string_array_bounds(self) -> None:
        value = request_fixture(); value["operation"] = "UNSUPPORTED_OPERATION"
        self.assertFalse(self.bundle.validate_request(value).valid)
        value = request_fixture(); value["backend"]["backend_id"] = ""
        self.assertTrue(self.bundle.validate_request(value).valid)
        value = request_fixture(); del value["backend"]["backend_id"]
        self.assertFalse(self.bundle.validate_request(value).valid)
        value = request_fixture(); value["backend"]["backend_id"] = 1
        self.assertFalse(self.bundle.validate_request(value).valid)
        # The authoritative schema specifies item type, minItems, and
        # uniqueItems here, but no item minLength. Empty strings therefore
        # remain structurally valid; do not invent a stronger constraint.
        value = request_fixture(); value["required_capabilities"] = [""]
        self.assertTrue(self.bundle.validate_request(value).valid)
        value = request_fixture(); value["required_capabilities"] = []
        self.assertFalse(self.bundle.validate_request(value).valid)
        value = request_fixture(); value["required_capabilities"] = [1]
        self.assertFalse(self.bundle.validate_request(value).valid)
        value = request_fixture(); value["required_capabilities"] = ["capability:fixture", "capability:fixture"]
        self.assertFalse(self.bundle.validate_request(value).valid)

        # Positive lower-bound and integer-bound fixtures are read directly
        # from the authoritative schema; values remain inert synthetic data.
        value = request_fixture(); value["required_capabilities"] = ["capability:fixture"]
        self.assertTrue(self.bundle.validate_request(value).valid)
        value = request_fixture(); value["limits"]["cpu_millis"] = 1
        self.assertTrue(self.bundle.validate_request(value).valid)

    def test_schema_validation_applies_uuid_checker(self) -> None:
        value = request_fixture(); value["request_id"] = "not-a-uuid"
        result = self.bundle.validate_request(value)
        self.assertFalse(result.valid)
        self.assertTrue(any("request_id" in issue.schema_path for issue in result.issues))

    def test_schema_validation_applies_project_datetime_checker_at_all_five_locations(self) -> None:
        cases = json.loads(_TIMESTAMP_CASES.read_text(encoding="utf-8"))["cases"]
        for case in cases:
            with self.subTest(timestamp_case=case["id"]):
                self.assertEqual(
                    self.bundle.format_checker.conforms(case["input"], "date-time"),
                    case["expected_acceptance"],
                )

        expected_paths = {
            "/properties/authorization/properties/expires_at",
            "/$defs/externalOperationEvent/properties/recorded_at",
            "/$defs/externalOperationEvent/properties/external_occurrence_time",
            "/$defs/attemptEvent/properties/external_occurrence_time",
            "/$defs/attemptEvent/properties/broker_receipt_time",
        }
        actual_paths = set(_date_time_paths(self.bundle._request.schema))
        self.assertEqual(actual_paths, expected_paths)

        request = request_fixture()
        request["authorization"]["expires_at"] = "2030-01-01T00:00:60.000Z"
        self.assertFalse(self.bundle.validate_request(request).valid)  # FB-01 checker layer
        request = request_fixture()
        request["authorization"]["expires_at"] = "2030-13-01T00:00:00.000Z"
        self.assertFalse(self.bundle.validate_request(request).valid)  # FB-01 calendar checker

        event = _operation_event(); event["recorded_at"] = "2030-02-28T23:59:60.000Z"
        self.assertFalse(self.bundle.validate_contract_definition("externalOperationEvent", event).valid)  # FB-02
        event = _operation_event(); event["external_occurrence_time"] = "2030-03-01T00:00:60.000Z"
        self.assertFalse(self.bundle.validate_contract_definition("externalOperationEvent", event).valid)  # FB-03
        event = _operation_event(); event["external_occurrence_time"] = None
        self.assertTrue(self.bundle.validate_contract_definition("externalOperationEvent", event).valid)  # FB-04

        attempt = _attempt_event(); attempt["external_occurrence_time"] = "2030-04-01T06:00:60.000Z"
        self.assertFalse(self.bundle.validate_contract_definition("attemptEvent", attempt).valid)  # FB-05
        attempt = _attempt_event(); attempt["external_occurrence_time"] = None
        self.assertTrue(self.bundle.validate_contract_definition("attemptEvent", attempt).valid)  # FB-06
        attempt = _attempt_event(); attempt["broker_receipt_time"] = "2030-05-01T12:00:60.000Z"
        self.assertFalse(self.bundle.validate_contract_definition("attemptEvent", attempt).valid)  # FB-07
        attempt = _attempt_event(); attempt["broker_receipt_time"] = "2030-02-30T12:00:00.000Z"
        self.assertFalse(self.bundle.validate_contract_definition("attemptEvent", attempt).valid)  # FB-08
        event = _operation_event(); event["recorded_at"] = "2030-06-01T00:00:00.000z"
        self.assertFalse(self.bundle.validate_contract_definition("externalOperationEvent", event).valid)  # FB-09
        unknown = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "urn:test:unknown-fb", "type": "string", "format": "unknown-fb-format"}
        with self.assertRaises(SchemaConfigurationError):
            build_validator_for_schema(unknown)  # FB-10

    def test_schema_validation_accepts_complete_capability_record(self) -> None:
        result = self.bundle.validate_capability_record(capability_record_fixture())
        self.assertTrue(result.valid)

    def test_schema_validation_rejects_unresolved_local_reference_without_network(self) -> None:
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "urn:test:missing-local-ref",
            "$ref": "#/$defs/not-present",
        }
        with self.assertRaises(SchemaConfigurationError) as caught:
            build_validator_for_schema(schema)
        self.assertEqual(caught.exception.category, "UNRESOLVED_REFERENCE")


if __name__ == "__main__":
    unittest.main()
