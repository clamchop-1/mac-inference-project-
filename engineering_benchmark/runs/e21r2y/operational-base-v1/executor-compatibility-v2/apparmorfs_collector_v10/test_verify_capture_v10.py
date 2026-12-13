import json
import unittest

try:
    from . import verify_capture_v10 as verifier
except ImportError:
    import verify_capture_v10 as verifier


def report_with_diagnostic():
    return {
        "schema": "apparmor-baseline-inventory-v3", "status": "INCOMPLETE",
        "trees": {"before": {}, "after": {}}, "traversal_diagnostics": [],
        "errors": [{"path": "capture", "error": "Incomplete:OPENED_POLICY_OBJECT_IDENTITY_MISMATCH"}],
        "identity_diagnostics": [{
            "schema": "apparmorfs-identity-diagnostic-v1", "gate": "open_policy_from_parent",
            "architecture": "aarch64", "platform": "linux",
            "predicates": {"is_directory": True, "path_pattern": True,
                           "rendered_inode_matches_fstat": False, "fstatfs_succeeded": True,
                           "fs_magic": False},
            "byteorder": "little", "c_long_bits": 64,
            "expected": {"parent_mount_type": "securityfs", "parent_mountpoint": "/sys/kernel/security",
                         "parent_fs_magic": 0x73636673, "parent_path": "/sys/kernel/security/apparmor",
                         "opened_fs_magic": 0x5A3C69F0},
            "parent_descriptor": {"device": 6, "inode": 1067, "mode": 0o040755,
                                  "path": "/sys/kernel/security/apparmor", "mount_type": "securityfs",
                                  "mountpoint": "/sys/kernel/security"},
            "parent_fstatfs": {"syscall": "fstatfs", "return_value": 0, "errno": 0,
                               "struct_f_type_offset": 0, "struct_f_type_width": 8,
                               "struct_f_type_raw_hex": "7366637300000000",
                               "struct_f_type_signed": 0x73636673, "fs_magic": 0x73636673},
            "failed_predicate": ["rendered_inode_matches_fstat", "fs_magic"],
            "opened_descriptor": {"mode": 0o040755, "inode": 1234, "path": "apparmorfs:[1235]",
                "fstatfs": {"syscall": "fstatfs", "return_value": 0,
                "errno": 0, "fs_magic": 0x73636673, "struct_f_type_offset": 0,
                "struct_f_type_width": 8, "struct_f_type_raw_hex": "7366637300000000",
                "struct_f_type_signed": 0x73636673}},
        }],
    }


def report_with_root_failure(word_bits=64):
    diagnostic = {"schema": "apparmorfs-identity-diagnostic-v1", "gate": "securityfs_root",
        "architecture": "aarch64", "platform": "linux", "byteorder": "little", "c_long_bits": word_bits,
        "expected": {"path": "/sys/kernel/security/apparmor", "mount_type": "securityfs",
                     "mountpoint": "/sys/kernel/security", "fs_magic": 0x73636673},
        "observed": {"device": 6, "inode": 1067, "mode": 0o040755,
                     "path": "/sys/kernel/security/apparmor", "mount_type": "securityfs",
                     "mountpoint": "/sys/kernel/security"},
        "fstatfs": None, "syscall_error": {"syscall": "fstatfs",
            "syscall_attempted": word_bits == 64, "return_value": -1 if word_bits == 64 else None,
            "errno": 5 if word_bits == 64 else None, "type": "OSError" if word_bits == 64 else "Incomplete",
            "diagnostic": None if word_bits == 64 else {"failed_predicate": "c_long_bits == 64"}},
        "predicates": {"mount_type": True, "mountpoint": True, "path": True, "fs_magic": False},
        "failed_predicate": ["fs_magic"]}
    return {"schema": "apparmor-baseline-inventory-v3", "status": "INCOMPLETE",
        "trees": {"before": {}, "after": {}}, "traversal_diagnostics": [], "errors": [{"path": "capture",
        "error": "Incomplete:APPARMOR_SECURITYFS_IDENTITY_MISMATCH"}], "identity_diagnostics": [diagnostic]}


class DiagnosticVerifierTests(unittest.TestCase):
    def traversal_report(self):
        diagnostic = {"schema": "apparmorfs-traversal-diagnostic-v1", "stage": "directory_identity_changed",
            "phase": "after", "operation": {"name": "fstat", "attempted": True,
                "syscall_attempted": False, "return_value": None, "errno": None, "error_type": None},
            "path": "policy/profiles", "path_disposition": "SAFE_RELATIVE_PATH",
            "expected": {"filesystem": {"device": 6, "mount_id": 10, "magic": 123},
                "object": {"device": 6, "inode": 11, "mode": 16877, "size": 0,
                           "mtime_ns": 1, "ctime_ns": 2}},
            "observed": {"directory_before": {"device": 6, "inode": 11, "mtime_ns": 1, "ctime_ns": 2},
                "directory_after": {"device": 6, "inode": 12, "mtime_ns": 3, "ctime_ns": 4}},
            "failed_predicate": "directory_identity_stable_during_walk",
            "predicate_evidence": {"relation": "equals", "expected": [6, 11, 1, 2],
                "observed": [6, 12, 3, 4], "matched": False,
                "expected_identity": {"filesystem": {"device": 6, "mount_id": 10, "magic": 123},
                    "object": {"device": 6, "inode": 11, "mode": 16877, "size": 0,
                               "mtime_ns": 1, "ctime_ns": 2}},
                "observed_identity": {"directory_before": {"device": 6, "inode": 11, "mtime_ns": 1, "ctime_ns": 2},
                    "directory_after": {"device": 6, "inode": 12, "mtime_ns": 3, "ctime_ns": 4}}},
            "identity_evidence_disposition": "COMPLETE", "unavailable_fields": [],
            "counts": {"reported_bytes": None, "observed_bytes": None, "retained_bytes": None}}
        return {"schema": "apparmor-baseline-inventory-v3", "status": "INCOMPLETE",
            "trees": {"before": {}, "after": {}}, "traversal_diagnostics": [diagnostic],
            "errors": [{"path": "policy/profiles", "error": "IDENTITY_DIAGNOSTIC:directory_identity_changed",
                "diagnostic_index": 0}], "identity_diagnostics": report_with_diagnostic()["identity_diagnostics"]}

    def test_recursive_traversal_diagnostic_reconciles_and_incomplete_is_rejected_for_qualification(self):
        report = self.traversal_report()
        verifier.validate_traversal_diagnostics(report)
        wire = verifier.v8.frames.encode({"compat/observations.json":
            json.dumps(report, sort_keys=True, separators=(",", ":")).encode()})
        result = verifier.verify_v10(wire)
        self.assertFalse(result["host_verification"]["qualification_eligible"])
        report["traversal_diagnostics"][0]["observed"]["directory_after"]["inode"] = None
        report["traversal_diagnostics"][0]["predicate_evidence"]["observed_identity"] = report["traversal_diagnostics"][0]["observed"]
        report["traversal_diagnostics"][0]["predicate_evidence"]["observed"] = [6, None, 3, 4]
        with self.assertRaisesRegex(ValueError, "missing identity evidence"):
            verifier.validate_traversal_diagnostics(report)

    def test_unreferenced_traversal_diagnostic_and_missing_counts_rejected(self):
        report = self.traversal_report()
        report["errors"] = []
        with self.assertRaisesRegex(ValueError, "do not reconcile"):
            verifier.validate_traversal_diagnostics(report)

    def test_predicate_values_cannot_contradict_retained_identity(self):
        report = self.traversal_report()
        report["traversal_diagnostics"][0]["predicate_evidence"]["expected"] = [6, 99, 1, 2]
        with self.assertRaisesRegex(ValueError, "do not derive"):
            verifier.validate_traversal_diagnostics(report)
        report = self.traversal_report()
        del report["traversal_diagnostics"][0]["counts"]
        with self.assertRaisesRegex(ValueError, "byte accounting"):
            verifier.validate_traversal_diagnostics(report)

    def test_partial_retained_bytes_digest_and_truncation_are_checked(self):
        import base64
        report = {"schema": "apparmor-baseline-inventory-v3", "status": "INCOMPLETE",
            "trees": {"before": {"policy": [{"kind": "file", "status": "INCOMPLETE_READ_LIMIT",
                "reported_bytes": 8, "observed_bytes": 3, "retained_bytes": 3, "byte_limit": 3,
                "partial_sha256": "0" * 64, "retained_sha256": __import__("hashlib").sha256(b"abc").hexdigest(),
                "partial_data_b64": base64.b64encode(b"abc").decode()}]}, "after": {}},
            "traversal_diagnostics": [], "errors": [], "identity_diagnostics": []}
        with self.assertRaisesRegex(ValueError, "partial digest mismatch"):
            verifier.validate_traversal_diagnostics(report)
        report["trees"]["before"]["policy"][0]["partial_sha256"] = __import__("hashlib").sha256(b"abc").hexdigest()
        report["trees"]["before"]["policy"][0]["retained_bytes"] = 4
        with self.assertRaisesRegex(ValueError, "retained file bytes exceed"):
            verifier.validate_traversal_diagnostics(report)

    def test_failed_identity_syscall_diagnostic_is_accepted_when_reconciled(self):
        report = {"status": "INCOMPLETE", "errors": [{"path": "capture",
            "error": "Incomplete:IDENTITY_OBSERVATION_FAILED:parent_fstat"}],
            "identity_diagnostics": [{"schema": "apparmorfs-identity-diagnostic-v1",
                "gate": "identity_operation_failure", "stage": "parent_fstat", "operation": "fstat",
                "architecture": "aarch64", "platform": "linux", "byteorder": "little",
                "c_long_bits": 64, "expected": {"parent_mount_type": "securityfs"},
                "operation_result": {"attempted": True, "syscall_attempted": True,
                                     "return_value": -1, "errno": 5,
                                     "error_type": "OSError", "cause_diagnostic": None},
                "predicates": {"operation_succeeded": False},
                "failed_predicate": ["operation_succeeded"]}]}
        verifier.validate_diagnostics(report)

    def test_failed_identity_syscall_diagnostic_cannot_rename_operation(self):
        report = {"status": "INCOMPLETE", "errors": [], "identity_diagnostics": [{
            "schema": "apparmorfs-identity-diagnostic-v1", "gate": "identity_operation_failure",
            "stage": "parent_fstat", "operation": "readlinkat", "architecture": "aarch64",
            "platform": "linux", "byteorder": "little", "c_long_bits": 64,
            "expected": {}, "operation_result": {"attempted": True, "syscall_attempted": True, "return_value": -1,
            "errno": 5, "error_type": "OSError"}, "predicates": {"operation_succeeded": False},
            "failed_predicate": ["operation_succeeded"]}]}
        with self.assertRaisesRegex(ValueError, "malformed failed identity operation"):
            verifier.validate_diagnostics(report)

    def test_successful_policy_root_requires_reconciled_link_stability_observation(self):
        report = report_with_diagnostic()
        report["policy_root_before"] = {"link_device": 6, "link_inode": 22,
            "link_target": "apparmorfs:[22]", "link_after_open":
            {"device": 6, "inode": 22, "target": "apparmorfs:[22]"}}
        verifier.validate_diagnostics(report)
        report["policy_root_before"]["link_after_open"]["inode"] = 23
        with self.assertRaisesRegex(ValueError, "before/after identity"):
            verifier.validate_diagnostics(report)

    def test_incomplete_identity_failure_with_reconciled_diagnostic_is_transport_only(self):
        report = report_with_diagnostic()
        verifier.validate_diagnostics(report)
        wire = verifier.v8.frames.encode({"compat/observations.json":
            json.dumps(report, sort_keys=True, separators=(",", ":")).encode()})
        result = verifier.verify(wire)
        self.assertEqual(result["host_verification"]["status"], "VERIFIED_INCOMPLETE_COLLECTION")
        self.assertFalse(result["host_verification"]["qualification_eligible"])

    def test_identity_failure_without_diagnostic_rejected(self):
        report = report_with_diagnostic()
        del report["identity_diagnostics"]
        with self.assertRaisesRegex(ValueError, "lacks retained diagnostic"):
            verifier.validate_diagnostics(report)

    def test_failed_predicate_must_match_observation(self):
        report = report_with_diagnostic()
        report["identity_diagnostics"][0]["failed_predicate"] = ["inode"]
        with self.assertRaisesRegex(ValueError, "do not reconcile"):
            verifier.validate_diagnostics(report)

    def test_malformed_fstatfs_layout_rejected(self):
        report = report_with_diagnostic()
        report["identity_diagnostics"][0]["opened_descriptor"]["fstatfs"]["struct_f_type_width"] = 4
        with self.assertRaisesRegex(ValueError, "ABI evidence"):
            verifier.validate_diagnostics(report)

    def test_forged_magic_inconsistent_with_raw_struct_bytes_rejected(self):
        report = report_with_diagnostic()
        report["identity_diagnostics"][0]["opened_descriptor"]["fstatfs"]["fs_magic"] = 0x5A3C69F0
        with self.assertRaisesRegex(ValueError, "contradicts raw bytes"):
            verifier.validate_diagnostics(report)

    def test_unknown_predicate_cannot_be_added(self):
        report = report_with_diagnostic()
        report["identity_diagnostics"][0]["predicates"]["invented"] = True
        with self.assertRaisesRegex(ValueError, "unknown identity predicate"):
            verifier.validate_diagnostics(report)

    def test_big_endian_statfs_f_type_interpretation(self):
        report = report_with_diagnostic()
        item = report["identity_diagnostics"][0]
        item["byteorder"] = "big"
        for observation in (item["parent_fstatfs"], item["opened_descriptor"]["fstatfs"]):
            observation["struct_f_type_raw_hex"] = "0000000073636673"
        verifier.validate_diagnostics(report)

    def test_unsupported_word_size_failure_is_retained_as_diagnostic(self):
        report = report_with_root_failure(32)
        verifier.validate_diagnostics(report)

    def test_root_identity_predicate_must_match_observation(self):
        report = report_with_root_failure()
        report["identity_diagnostics"][0]["predicates"]["path"] = False
        with self.assertRaisesRegex(ValueError, "contradict retained"):
            verifier.validate_diagnostics(report)

    def test_opened_fstatfs_null_requires_consistent_failure_record(self):
        report = report_with_diagnostic()
        item = report["identity_diagnostics"][0]
        item["opened_descriptor"]["fstatfs"] = None
        item["opened_fstatfs_error"] = {"syscall": "fstatfs", "syscall_attempted": True,
            "return_value": -1, "type": "OSError", "errno": 5, "diagnostic": None}
        item["predicates"].update(fstatfs_succeeded=False)
        item["failed_predicate"].append("fstatfs_succeeded")
        verifier.validate_diagnostics(report)

    def test_null_fstatfs_without_error_record_rejected(self):
        report = report_with_diagnostic()
        report["identity_diagnostics"][0]["opened_descriptor"]["fstatfs"] = None
        with self.assertRaisesRegex(ValueError, "lacks syscall evidence"):
            verifier.validate_diagnostics(report)

    def test_fstatfs_error_with_success_errno_is_rejected(self):
        report = report_with_diagnostic()
        item = report["identity_diagnostics"][0]
        item["opened_descriptor"]["fstatfs"] = None
        item["opened_fstatfs_error"] = {"syscall": "fstatfs", "syscall_attempted": True,
            "return_value": -1, "type": "OSError", "errno": 0, "diagnostic": None}
        item["predicates"].update(fstatfs_succeeded=False)
        item["failed_predicate"].append("fstatfs_succeeded")
        with self.assertRaisesRegex(ValueError, "return value and errno"):
            verifier.validate_diagnostics(report)


if __name__ == "__main__":
    unittest.main()
