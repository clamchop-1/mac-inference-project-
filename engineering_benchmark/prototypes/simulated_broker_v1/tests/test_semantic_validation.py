"""P0-B synthetic classification tests; no authority is inferred or granted."""

from __future__ import annotations

import json
import unittest

from broker_v1.contract.schema_validation import ContractSchemaValidator
from broker_v1.contract.semantic_validation import validate_capability_classification
from test_schema_validation import capability_record_fixture
from test_request_parsing import request_fixture


class SemanticValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = ContractSchemaValidator.load()

    def test_semantic_validation_accepts_consistent_simulated_classification(self) -> None:
        record = capability_record_fixture(simulated=True, os_family="SIMULATED")
        self.assertTrue(self.schemas.validate_capability_record(record).valid)
        result = validate_capability_classification(record, "SIMULATED")
        self.assertTrue(result.valid)
        self.assertTrue(result.classification_consistent)
        self.assertTrue(result.execution_class_compatible)
        self.assertFalse(result.authority_granted)

    def test_semantic_validation_rejects_simulated_flag_with_real_family(self) -> None:
        record = capability_record_fixture(simulated=True, os_family="MACOS")
        self.assertFalse(self.schemas.validate_capability_record(record).valid)
        result = validate_capability_classification(record)
        self.assertFalse(result.valid)
        self.assertEqual(result.category, "SIMULATION_PLATFORM_CONTRADICTION")

    def test_semantic_validation_rejects_real_flag_with_simulated_family(self) -> None:
        record = capability_record_fixture(simulated=False, os_family="SIMULATED")
        self.assertFalse(self.schemas.validate_capability_record(record).valid)
        result = validate_capability_classification(record)
        self.assertFalse(result.valid)
        self.assertEqual(result.category, "SIMULATION_PLATFORM_CONTRADICTION")

    def test_semantic_validation_rejects_unknown_or_missing_platform_family(self) -> None:
        unknown = capability_record_fixture(simulated=False, os_family="UNKNOWN")
        missing = capability_record_fixture(simulated=False, os_family="MACOS")
        del missing["platform_identity"]["os_family"]
        for record in (unknown, missing):
            with self.subTest(record_kind="unknown-or-missing"):
                self.assertFalse(self.schemas.validate_capability_record(record).valid)
                result = validate_capability_classification(record)
                self.assertFalse(result.valid)

    def test_semantic_validation_rejects_simulated_qualification_for_real_request(self) -> None:
        record = capability_record_fixture(simulated=True, os_family="SIMULATED")
        self.assertTrue(self.schemas.validate_capability_record(record).valid)
        result = validate_capability_classification(record, "REAL")
        self.assertFalse(result.valid)
        self.assertEqual(result.category, "SIMULATED_CANNOT_SATISFY_REAL")
        self.assertFalse(result.authority_granted)

    def test_semantic_validation_never_grants_real_execution_authority(self) -> None:
        record = capability_record_fixture(simulated=False, os_family="MACOS")
        self.assertTrue(self.schemas.validate_capability_record(record).valid)
        result = validate_capability_classification(record, "REAL")
        self.assertFalse(result.valid)
        self.assertTrue(result.classification_consistent)
        self.assertTrue(result.execution_class_compatible)
        self.assertEqual(result.category, "REAL_EXECUTION_UNSUPPORTED")
        self.assertFalse(result.authority_granted)
        # P0-B accepts request-shaped data as data only; it does not admit it.
        self.assertTrue(self.schemas.validate_request(request_fixture()).valid)
        self.assertFalse(result.authority_granted)

    def test_schema_and_semantic_errors_do_not_disclose_input_values(self) -> None:
        marker = "SYNTHETIC_SECRET_DO_NOT_ECHO_5f0e4a"
        request = request_fixture()
        request["unexpected_private_field"] = marker
        schema_result = self.schemas.validate_request(request).to_dict()
        self.assertNotIn(marker, json.dumps(schema_result, sort_keys=True))

        capability = capability_record_fixture(simulated=True, os_family="MACOS")
        capability["qualification_authority_id"] = marker
        semantic_result = validate_capability_classification(capability).to_dict()
        self.assertNotIn(marker, json.dumps(semantic_result, sort_keys=True))
        self.assertFalse(semantic_result["authority_granted"])


if __name__ == "__main__":
    unittest.main()
