"""Fixed F-03 comparison cases; prepared only, not executed in this assignment."""

from __future__ import annotations

import copy
import base64
import hashlib
import json
import os
from pathlib import Path
import unittest

import rfc8785
from broker_v1.contract.canonicalization import (
    CanonicalizationError,
    canonicalize_json_value,
    compute_scope_digest,
    project_execution_scope,
)
from broker_v1.contract.validation import ParserError, parse_json_value


FIXTURE = Path(os.environ["F03_FIXTURE_PATH"])
EXPECTED = Path(os.environ["F03_EXPECTED_SCOPE_PATH"])
MANUAL = Path(os.environ["F03_MANUAL_PREIMAGE_PATH"])
RESULTS = Path(os.environ["F03_RESULT_DIR"])


def fixture_value() -> dict:
    return json.loads(FIXTURE.read_bytes().decode("utf-8"))


def expected_record() -> dict:
    return json.loads(EXPECTED.read_bytes().decode("utf-8"))


def wrapped(scope: dict) -> dict:
    return {"domain": "inspectaitrial.execution-grant-scope.v2", "scope": scope}


def record_case(case_id: str, reference: bytes | None = None, candidate: bytes | None = None,
                expected: bytes | None = None, structures: dict | None = None,
                observations: dict | None = None) -> None:
    """Persist exact compared bytes before assertions; caller preflights an empty private dir."""
    record = {
        "case_id": case_id,
        "reference_bytes_b64": None if reference is None else base64.b64encode(reference).decode("ascii"),
        "reference_bytes": None if reference is None else len(reference),
        "reference_sha256": None if reference is None else hashlib.sha256(reference).hexdigest(),
        "candidate_bytes_b64": None if candidate is None else base64.b64encode(candidate).decode("ascii"),
        "candidate_bytes": None if candidate is None else len(candidate),
        "candidate_sha256": None if candidate is None else hashlib.sha256(candidate).hexdigest(),
        "expected_bytes_b64": None if expected is None else base64.b64encode(expected).decode("ascii"),
        "expected_sha256": None if expected is None else hashlib.sha256(expected).hexdigest(),
        "structures": structures,
        "observations": observations or {},
    }
    path = RESULTS / (case_id + ".json")
    with path.open("xb") as stream:
        stream.write((json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"))


class FixedJCSReferenceComparison(unittest.TestCase):
    def test_rfc_base_order_01(self) -> None:
        # RFC 8785 section 3.2.3 sample; this general-JCS case includes floats
        # and is intentionally reference-only, outside the project's P0 subset.
        value = {
            "numbers": [333333333.33333329, 1e30, 4.50, 2e-3, 1e-27],
            "string": "€$\u000f\nA'B\"\\\\\"/",
            "literals": [None, True, False],
        }
        expected = r'''{"literals":[null,true,false],"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27],"string":"€$\u000f\nA'B\"\\\\\"/"}'''.encode("utf-8")
        reference = rfc8785.dumps(value)
        record_case("RFC-BASE-ORDER-01", reference=reference, expected=expected)
        self.assertEqual(reference, expected)

    def test_jcs_utf16_order_01(self) -> None:
        value = {"\ue000": 1, "\U00010000": 2}
        expected = '{"\U00010000":2,"\ue000":1}'.encode("utf-8")
        reference, candidate = rfc8785.dumps(value), canonicalize_json_value(value)
        record_case("JCS-UTF16-ORDER-01", reference, candidate, expected)
        self.assertEqual(reference, expected)
        self.assertEqual(candidate, expected)

    def test_jcs_unicode_01(self) -> None:
        value = {"nfc": "é", "nfd": "e\u0301", "supplementary": "\U0001f9ed"}
        expected = '{"nfc":"é","nfd":"e\u0301","supplementary":"\U0001f9ed"}'.encode("utf-8")
        reference, candidate = rfc8785.dumps(value), canonicalize_json_value(value)
        record_case("JCS-UNICODE-01", reference, candidate, expected)
        self.assertEqual(reference, expected)
        self.assertEqual(candidate, expected)

    def test_jcs_escape_01(self) -> None:
        value = {"s": '"\\\b\t\n\f\r\x00\x1f'}
        expected = b'{"s":"\\\"\\\\\\b\\t\\n\\f\\r\\u0000\\u001f"}'
        reference, candidate = rfc8785.dumps(value), canonicalize_json_value(value)
        record_case("JCS-ESCAPE-01", reference, candidate, expected)
        self.assertEqual(reference, expected)
        self.assertEqual(candidate, expected)

    def test_jcs_type_01(self) -> None:
        value = {"z": None, "a": True, "b": False, "n": -0, "nested": [1, {"x": "y"}]}
        expected = b'{"a":true,"b":false,"n":0,"nested":[1,{"x":"y"}],"z":null}'
        reference, candidate = rfc8785.dumps(value), canonicalize_json_value(value)
        record_case("JCS-TYPE-01", reference, candidate, expected)
        self.assertEqual(reference, expected)
        self.assertEqual(candidate, expected)

    def test_jcs_int_bound_01(self) -> None:
        low, high = -9007199254740991, 9007199254740991
        reference = rfc8785.dumps([low, high])
        candidate = canonicalize_json_value([low, high])
        rejected = []
        for value in (low - 1, high + 1):
            try:
                canonicalize_json_value(value)
                rejected.append({"value": value, "outcome": "accepted"})
            except CanonicalizationError as error:
                rejected.append({"value": value, "outcome": "rejected", "category": error.category})
        parse_rejected = []
        for token in (b"-0", b"1e0", b"1.0"):
            try:
                parse_json_value(token)
                parse_rejected.append({"token": token.decode("ascii"), "outcome": "accepted"})
            except ParserError as error:
                parse_rejected.append({"token": token.decode("ascii"), "outcome": "rejected", "category": error.category})
        expected = b'[-9007199254740991,9007199254740991]'
        record_case("JCS-INT-BOUND-01", reference, candidate, expected,
                    observations={"candidate_rejects_out_of_range": rejected,
                                  "project_parser_rejects_tokens": parse_rejected})
        self.assertEqual([x["outcome"] for x in rejected], ["rejected", "rejected"])
        self.assertEqual([x["outcome"] for x in parse_rejected], ["rejected", "rejected", "rejected"])
        self.assertEqual(reference, expected)
        self.assertEqual(candidate, expected)

    def test_jcs_array_order_01(self) -> None:
        value = ["third", "first", "second"]
        expected = b'["third","first","second"]'
        reference, candidate = rfc8785.dumps(value), canonicalize_json_value(value)
        record_case("JCS-ARRAY-ORDER-01", reference, candidate, expected)
        self.assertEqual(reference, expected)
        self.assertEqual(candidate, expected)

    def test_scope_req_null_01(self) -> None:
        data = FIXTURE.read_bytes()
        manual = expected_record()
        expected_scope = manual["projection"]
        self.assertEqual(manual["fixture"]["input_sha256"], hashlib.sha256(data).hexdigest())
        candidate_scope = project_execution_scope(data)
        reference_bytes = rfc8785.dumps(wrapped(expected_scope))
        candidate_bytes = canonicalize_json_value(wrapped(candidate_scope))
        record_case("SCOPE-REQ-NULL-01", reference_bytes, candidate_bytes,
                    structures={"expected_scope": expected_scope, "candidate_scope": candidate_scope})
        self.assertEqual(candidate_scope, expected_scope)
        self.assertEqual(candidate_bytes, reference_bytes)

    def test_scope_order_02(self) -> None:
        data = FIXTURE.read_bytes()
        value = fixture_value()
        reversed_value = dict(reversed(list(value.items())))
        reversed_data = json.dumps(reversed_value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        expected_scope = expected_record()["projection"]
        first, second = project_execution_scope(data), project_execution_scope(reversed_data)
        reference = rfc8785.dumps(wrapped(first))
        candidate = canonicalize_json_value(wrapped(second))
        record_case("SCOPE-ORDER-02", reference, candidate,
                    structures={"expected_scope": expected_scope, "original_projection": first, "reordered_projection": second})
        self.assertEqual(first, expected_scope)
        self.assertEqual(second, expected_scope)
        self.assertEqual(reference, candidate)

    def test_scope_mutation_03(self) -> None:
        value = fixture_value()
        expected_scope = expected_record()["projection"]
        changed = copy.deepcopy(value)
        changed["bindings"]["cwd"] = "/different/work"
        changed_scope = copy.deepcopy(expected_scope)
        changed_scope["bindings"]["cwd"] = "/different/work"
        changed_bytes = json.dumps(changed, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        actual_scope = project_execution_scope(changed_bytes)
        reference = rfc8785.dumps(wrapped(changed_scope))
        candidate = canonicalize_json_value(wrapped(actual_scope))
        record_case("SCOPE-MUTATION-03", reference, candidate,
                    structures={"expected_mutated_scope": changed_scope, "candidate_mutated_scope": actual_scope})
        self.assertEqual(actual_scope, changed_scope)
        self.assertNotEqual(rfc8785.dumps(wrapped(expected_scope)), reference)

    def test_scope_null_04(self) -> None:
        data = FIXTURE.read_bytes()
        scope = project_execution_scope(data)
        missing = fixture_value()
        del missing["bindings"]["credential_scope_id"]
        missing_data = json.dumps(missing, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        missing_rejected = False
        try:
            project_execution_scope(missing_data)
        except CanonicalizationError:
            missing_rejected = True
        record_case("SCOPE-NULL-04", rfc8785.dumps(scope), canonicalize_json_value(scope),
                    structures={"expected_scope": expected_record()["projection"], "candidate_scope": scope},
                    observations={"missing_required_nullable_field_rejected": missing_rejected})
        self.assertIsNone(scope["bindings"]["credential_scope_id"])
        self.assertTrue(missing_rejected)

    def test_scope_env_wildcard_05(self) -> None:
        scope = project_execution_scope(FIXTURE.read_bytes())
        expected = expected_record()["projection"]["bindings"]["environment_bindings"]
        reference, candidate = rfc8785.dumps(expected), canonicalize_json_value(scope["bindings"]["environment_bindings"])
        record_case("SCOPE-ENV-WILDCARD-05", reference, candidate,
                    structures={"expected_environment_bindings": expected, "candidate_environment_bindings": scope["bindings"]["environment_bindings"]})
        self.assertEqual(scope["bindings"]["environment_bindings"], expected)
        self.assertEqual(candidate, reference)

    def test_scope_array_wildcard_06(self) -> None:
        source = fixture_value()
        scope = project_execution_scope(FIXTURE.read_bytes())
        expected = expected_record()["projection"]
        reference, candidate = rfc8785.dumps(expected), canonicalize_json_value(scope)
        record_case("SCOPE-ARRAY-WILDCARD-06", reference, candidate,
                    structures={"expected_scope": expected, "candidate_scope": scope})
        for path in ("required_capabilities", "argv", "writable_scopes", "approved_policy_versions", "approved_skill_versions"):
            with self.subTest(path=path):
                source_value = source[path] if path == "required_capabilities" else source["bindings"][path]
                scope_value = scope[path] if path == "required_capabilities" else scope["bindings"][path]
                expected_value = expected[path] if path == "required_capabilities" else expected["bindings"][path]
                self.assertEqual(scope_value, source_value)
                self.assertEqual(scope_value, expected_value)
        for path in ("capability_qualification_bindings", "output_constraints"):
            with self.subTest(path=path):
                source_rows = source["bindings"][path]
                scope_rows = scope["bindings"][path]
                expected_rows = expected["bindings"][path]
                self.assertEqual(len(scope_rows), len(source_rows))
                self.assertEqual(scope_rows, expected_rows)
                for actual_row, source_row in zip(scope_rows, source_rows):
                    self.assertTrue(set(actual_row).issubset(source_row))
                    self.assertEqual(actual_row, {key: source_row[key] for key in actual_row})

    def test_scope_excluded_invariance_07(self) -> None:
        value = fixture_value()
        before = project_execution_scope(FIXTURE.read_bytes())
        value["authorization"]["scope_digest"] = "sha256:" + "9" * 64
        changed = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        after = project_execution_scope(changed)
        record_case("SCOPE-EXCLUDED-INVARIANCE-07", rfc8785.dumps(before), canonicalize_json_value(after),
                    structures={"before_projection": before, "after_projection": after})
        self.assertEqual(after, before)

    def test_scope_direct_sensitivity_08(self) -> None:
        value = fixture_value()
        before = project_execution_scope(FIXTURE.read_bytes())
        value["project_id"] = "project-mutated"
        changed = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        after = project_execution_scope(changed)
        reference, candidate = rfc8785.dumps(wrapped(after)), canonicalize_json_value(wrapped(after))
        record_case("SCOPE-DIRECT-SENSITIVITY-08", reference, candidate,
                    structures={"before_projection": before, "after_projection": after})
        self.assertNotEqual(before, after)
        self.assertNotEqual(rfc8785.dumps(wrapped(before)), reference)

    def test_domain_preimage_2306_09(self) -> None:
        manual = json.loads(MANUAL.read_bytes().decode("utf-8"))
        expected_bytes = manual["canonical_preimage_utf8"].encode("utf-8")
        self.assertEqual(len(expected_bytes), 2306)
        self.assertEqual(hashlib.sha256(expected_bytes).hexdigest(), "eab1054d263658859556e83d1390c70abc7a0efa7067f6f9f79d810ba4e1899b")
        expected_scope = manual["expected_projection"]
        reference_bytes = rfc8785.dumps(wrapped(expected_scope))
        candidate = compute_scope_digest(FIXTURE.read_bytes())
        record_case("DOMAIN-PREIMAGE-2306-09", reference_bytes, candidate.canonical_preimage,
                    expected=expected_bytes,
                    structures={"expected_scope": expected_scope, "wrapper_domain": "inspectaitrial.execution-grant-scope.v2"},
                    observations={"reference_sha256_independent": hashlib.sha256(reference_bytes).hexdigest(),
                                  "candidate_digest": candidate.digest})
        self.assertEqual(reference_bytes, expected_bytes)
        self.assertEqual(candidate.canonical_preimage, expected_bytes)
        self.assertEqual(candidate.digest, "sha256:" + hashlib.sha256(reference_bytes).hexdigest())
