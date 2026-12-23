"""Unexecuted qualification tests for the fixed-profile P0-A controller candidate.

Pure checks use inert data and injected interfaces. Integration checks below
launch only fixed synthetic Python children and need separate supervised-run
authorization; this file was not executed during controller implementation.
"""
from __future__ import annotations

import importlib.util
import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SOURCE = Path(__file__).resolve().parents[1] / "p0a_controller.py"
SPEC = importlib.util.spec_from_file_location("p0a_controller_under_test", SOURCE)
assert SPEC is not None and SPEC.loader is not None
ctl = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = ctl
SPEC.loader.exec_module(ctl)


def valid_authorization() -> dict[str, object]:
    return {
        "artifact_type": "P0-A fixed test one-run authorization",
        "authorization_id": "reviewed-fixture-auth-001",
        "decision": "OPERATOR_APPROVED_ONE_RUN",
        "issued_at_utc": "2026-12-23T20:00:00Z",
        "expires_at_utc": "2026-12-23T22:00:00Z",
        "profile_id": ctl.PROFILE_ID,
        "profile_sha256": ctl.PROFILE_SHA256,
        "controller_sha256": "a" * 64,
        "run_id": "0123456789abcdef0123456789abcdef",
        "file_identities": [{"path": p, "bytes": size, "sha256": digest} for p, size, digest in ctl.EXPECTED_FILES],
    }


class ControllerPureQualificationTests(unittest.TestCase):
    """No process launch; deterministic helpers with inert synthetic inputs."""

    def test_valid_fixed_profile_shape_is_accepted(self) -> None:
        profile = {"profile_id": ctl.PROFILE_ID, "test_inventory": {"count": 33},
                   "invocation": {"argv": list(ctl.EXPECTED_ARGV)},
                   "limits": {"controller_startup_deadline_seconds": 10,
                              "child_elapsed_deadline_seconds_monotonic": 30}}
        ctl._validate_profile_shape(profile)

    def test_exact_one_run_authorization_is_accepted(self) -> None:
        auth = valid_authorization()
        run_id = ctl._validate_authorization(auth, profile_digest=ctl.PROFILE_SHA256,
                                             controller_digest="a" * 64,
                                             verified_files=auth["file_identities"], now_epoch=1_798_059_600)
        self.assertEqual(run_id, "0123456789abcdef0123456789abcdef")

    def test_missing_execution_authorization_is_rejected(self) -> None:
        auth = valid_authorization()
        auth["decision"] = "NOT_APPROVED"
        with self.assertRaises(ctl.ControllerError) as raised:
            ctl._validate_authorization(auth, profile_digest=ctl.PROFILE_SHA256,
                                        controller_digest="a" * 64,
                                        verified_files=auth["file_identities"], now_epoch=1_798_100_000)
        self.assertEqual(raised.exception.code, "AUTH_MISSING")

    def test_profile_digest_mismatch_is_rejected(self) -> None:
        auth = valid_authorization()
        auth["profile_sha256"] = "0" * 64
        with self.assertRaises(ctl.ControllerError):
            ctl._validate_authorization(auth, profile_digest=ctl.PROFILE_SHA256,
                                        controller_digest="a" * 64,
                                        verified_files=auth["file_identities"], now_epoch=1_798_100_000)

    def test_controller_identity_mismatch_is_rejected(self) -> None:
        auth = valid_authorization()
        with self.assertRaises(ctl.ControllerError):
            ctl._validate_authorization(auth, profile_digest=ctl.PROFILE_SHA256,
                                        controller_digest="b" * 64,
                                        verified_files=auth["file_identities"], now_epoch=1_798_100_000)

    def test_interpreter_identity_mismatch_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            interpreter = Path(temp) / "python"
            interpreter.write_bytes(b"not-the-approved-interpreter")
            with mock.patch.object(ctl, "BASE_INTERPRETER", interpreter), \
                 mock.patch.object(ctl, "BASE_INTERPRETER_SHA256", "f" * 64):
                with self.assertRaises(ctl.ControllerError) as raised:
                    ctl._verify_runtime(Path(temp))
                self.assertEqual(raised.exception.code, "INTERPRETER_IDENTITY")

    def test_venv_binding_mismatch_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            base = root / "approved-python"
            base.write_bytes(b"approved fixture interpreter")
            venv = root / "venv"
            (venv / "bin").mkdir(parents=True)
            (venv / "bin/python").write_bytes(b"different fixture interpreter")
            with mock.patch.object(ctl, "BASE_INTERPRETER", base), \
                 mock.patch.object(ctl, "BASE_INTERPRETER_SHA256", hashlib.sha256(base.read_bytes()).hexdigest()), \
                 mock.patch.object(ctl, "VENV_ROOT", venv):
                with self.assertRaises(ctl.ControllerError) as raised:
                    ctl._verify_runtime(root)
                self.assertEqual(raised.exception.code, "VENV_BINDING")

    def test_source_or_test_identity_mismatch_is_rejected(self) -> None:
        auth = valid_authorization()
        changed = list(auth["file_identities"])
        changed[-1] = {**changed[-1], "sha256": "0" * 64}
        with self.assertRaises(ctl.ControllerError):
            ctl._validate_authorization(auth, profile_digest=ctl.PROFILE_SHA256,
                                        controller_digest="a" * 64,
                                        verified_files=changed, now_epoch=1_798_100_000)

    def test_unsupported_arguments_are_rejected(self) -> None:
        self.assertEqual(ctl.main(["--authorization-file", "x", "--extra", "y"]), 64)

    def test_environment_allowlist_rejects_unexpected_values(self) -> None:
        with self.assertRaises(ctl.ControllerError):
            ctl._validate_env({"PATH": "/tmp"}, Path("/tmp"))

    def test_environment_allowlist_rejects_python_path_override(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            env = ctl._build_environment(Path(temp))
            env["PYTHONPATH"] = "/tmp"
            with self.assertRaises(ctl.ControllerError):
                ctl._validate_env(env, Path(temp))

    def test_environment_allowlist_accepts_only_independent_fixed_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            env = ctl._build_environment(Path(temp))
            ctl._validate_env(env, Path(temp))
            changed = dict(env)
            changed["PATH"] = "/tmp"
            with self.assertRaises(ctl.ControllerError):
                ctl._validate_env(changed, Path(temp))

    def test_invalid_working_directory_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            with self.assertRaises(ctl.ControllerError):
                ctl._canonical_owned_path(path, expected=path / "other", kind="test")

    def test_unittest_success_requires_exact_33_count(self) -> None:
        output = b"Ran 33 tests in 0.100s\n\nOK\n"
        self.assertEqual(ctl.classify_unittest_output(output, exit_code=0), ("COMPLETED", 33))

    def test_zero_exit_without_summary_is_inconclusive(self) -> None:
        self.assertEqual(ctl.classify_unittest_output(b"nothing\n", exit_code=0),
                         ("INCONCLUSIVE_TEST_INVENTORY", None))

    def test_unexpected_test_inventory_is_rejected(self) -> None:
        self.assertEqual(ctl.classify_unittest_output(b"Ran 32 tests in 0.1s\n\nOK\n", exit_code=0),
                         ("TEST_INVENTORY_MISMATCH", 32))

    def test_nonzero_exit_remains_failure_even_with_count(self) -> None:
        self.assertEqual(ctl.classify_unittest_output(b"Ran 33 tests in 0.1s\n\nFAILED\n", exit_code=1),
                         ("TEST_FAILED", 33))

    def test_skipped_tests_are_not_success(self) -> None:
        self.assertEqual(ctl.classify_unittest_output(b"Ran 33 tests in 0.1s\n\nOK (skipped=1)\n", exit_code=0),
                         ("TESTS_SKIPPED", 33))

    def test_expected_failures_are_not_success(self) -> None:
        self.assertEqual(ctl.classify_unittest_output(b"Ran 33 tests in 0.1s\n\nOK (expected failures=1)\n", exit_code=0),
                         ("EXPECTED_FAILURES_PRESENT", 33))

    def test_unexpected_success_is_failure(self) -> None:
        self.assertEqual(ctl.classify_unittest_output(b"Ran 33 tests in 0.1s\n\nFAILED (unexpected successes=1)\n", exit_code=1),
                         ("TEST_FAILED", 33))

    def test_incomplete_test_summary_is_inconclusive(self) -> None:
        self.assertEqual(ctl.classify_unittest_output(b"Ran 33 tests in 0.1s\n", exit_code=0),
                         ("INCONCLUSIVE_TEST_RESULT", 33))

    def test_output_below_cap_is_not_overflow(self) -> None:
        output = bytearray()
        self.assertFalse(ctl._append_bounded_output(output, b"abc", limit=4))
        self.assertEqual(bytes(output), b"abc")

    def test_output_exactly_at_cap_is_complete_without_overflow(self) -> None:
        output = bytearray(b"ab")
        self.assertFalse(ctl._append_bounded_output(output, b"cd", limit=4))
        self.assertEqual(bytes(output), b"abcd")
        self.assertEqual(ctl._capture_state(overflow=False, eof_observed=True), "COMPLETE")

    def test_output_over_cap_by_one_is_truncated(self) -> None:
        output = bytearray()
        self.assertTrue(ctl._append_bounded_output(output, b"abcde", limit=4))
        self.assertEqual(bytes(output), b"abcd")
        self.assertEqual(ctl._capture_state(overflow=True, eof_observed=False), "OVERFLOW_TRUNCATED")

    def test_multiple_chunks_crossing_cap_is_detected(self) -> None:
        output = bytearray()
        self.assertFalse(ctl._append_bounded_output(output, b"ab", limit=5))
        self.assertFalse(ctl._append_bounded_output(output, b"cd", limit=5))
        self.assertTrue(ctl._append_bounded_output(output, b"ef", limit=5))
        self.assertEqual(bytes(output), b"abcde")

    def test_timeout_at_cap_is_incomplete_not_overflow(self) -> None:
        output = bytearray()
        self.assertFalse(ctl._append_bounded_output(output, b"abcd", limit=4))
        self.assertEqual(len(output), 4)
        self.assertEqual(ctl._capture_state(overflow=False, eof_observed=False), "INCOMPLETE")

    def test_duplicate_authorization_keys_are_rejected(self) -> None:
        with self.assertRaises(ctl.ControllerError) as raised:
            ctl._strict_json(b'{"run_id":"a","run_id":"b"}', label="authorization")
        self.assertEqual(raised.exception.code, "DUPLICATE_KEY")

    def test_invalid_utf8_authorization_is_rejected(self) -> None:
        with self.assertRaises(ctl.ControllerError) as raised:
            ctl._strict_json(b"\xff", label="authorization")
        self.assertEqual(raised.exception.code, "INVALID_UTF8")

    def test_incomplete_receipt_does_not_overwrite_existing_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "receipt.json"
            path.write_text("prior", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                ctl._write_receipt(path, {"status": "new"})
            self.assertEqual(path.read_text(encoding="utf-8"), "prior")

    def test_authorization_run_id_must_be_single_use_safe_identity(self) -> None:
        auth = valid_authorization()
        auth["run_id"] = "../escape"
        with self.assertRaises(ctl.ControllerError):
            ctl._validate_authorization(auth, profile_digest=ctl.PROFILE_SHA256,
                                        controller_digest="a" * 64,
                                        verified_files=auth["file_identities"], now_epoch=1_798_100_000)

    def test_missing_runtime_directory_fails_closed_without_creation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            missing = Path("not-created-runs")
            with mock.patch.object(ctl, "RUNS_PARENT", missing):
                with self.assertRaises(ctl.ControllerError):
                    ctl._claim_evidence_dir(root, "0123456789abcdef0123456789abcdef")
            self.assertFalse((root / missing).exists())

    def test_outer_manifest_and_every_entry_are_verified(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            package = root / "fixture-evidence"
            package.mkdir()
            contents = {"one.json": b"one", "two.json": b"two", "three.md": b"three"}
            rows = []
            entries = []
            for name, data in contents.items():
                (package / name).write_bytes(data)
                digest = hashlib.sha256(data).hexdigest()
                rows.append(f"{digest}  {name}")
                entries.append((name, digest))
            manifest = ("\n".join(rows) + "\n").encode("ascii")
            (package / "P0A-EVIDENCE-MANIFEST.sha256").write_bytes(manifest)
            with mock.patch.object(ctl, "P0A_EVIDENCE_RELATIVE", Path("fixture-evidence")), \
                 mock.patch.object(ctl, "P0A_EVIDENCE_MANIFEST_SHA256", hashlib.sha256(manifest).hexdigest()), \
                 mock.patch.object(ctl, "P0A_EVIDENCE_ENTRIES", tuple(entries)):
                self.assertEqual(len(ctl._verify_p0a_evidence_manifest(root)), 3)

    def test_outer_manifest_entry_mutation_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            package = root / "fixture-evidence"
            package.mkdir()
            body = b"mutated"
            (package / "P0A-EVIDENCE-MANIFEST.sha256").write_text("0" * 64 + "  record.json\n", encoding="ascii")
            (package / "record.json").write_bytes(body)
            raw = (package / "P0A-EVIDENCE-MANIFEST.sha256").read_bytes()
            with mock.patch.object(ctl, "P0A_EVIDENCE_RELATIVE", Path("fixture-evidence")), \
                 mock.patch.object(ctl, "P0A_EVIDENCE_MANIFEST_SHA256", hashlib.sha256(raw).hexdigest()), \
                 mock.patch.object(ctl, "P0A_EVIDENCE_ENTRIES", (("record.json", "0" * 64),)):
                with self.assertRaises(ctl.ControllerError) as raised:
                    ctl._verify_p0a_evidence_manifest(root)
                self.assertEqual(raised.exception.code, "OUTER_MANIFEST_ENTRY")


class ControllerSupervisedIntegrationQualificationTests(unittest.TestCase):
    """Real-child lifecycle checks; require a separately reviewed outer supervisor."""

    def test_normal_synthetic_child_completion_and_direct_reap(self) -> None:
        result = ctl._run_child(argv=[sys.executable, "-I", "-S", "-B", "-c", "print('fixed synthetic')"],
                               cwd=Path.cwd(), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               child_limit=5.0)
        self.assertEqual(result.status, "COMPLETED")
        self.assertTrue(result.child_reaped)
        self.assertIn(b"fixed synthetic", result.output)

    def test_nonzero_synthetic_child_exit_is_reported(self) -> None:
        result = ctl._run_child(argv=[sys.executable, "-I", "-S", "-B", "-c", "raise SystemExit(7)"],
                               cwd=Path.cwd(), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               child_limit=5.0)
        self.assertEqual(result.status, "TEST_FAILED")
        self.assertEqual(result.exit_code, 7)

    def test_output_limit_stops_child_and_marks_truncation(self) -> None:
        result = ctl._run_child(argv=[sys.executable, "-I", "-S", "-B", "-c", "import os; os.write(1, b'x'*65536)"],
                               cwd=Path.cwd(), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               child_limit=5.0, output_limit=512, term_grace=0.2, reap_allowance=0.5)
        self.assertEqual(result.status, "OUTPUT_LIMIT")
        self.assertEqual(len(result.output), 512)
        self.assertTrue(result.output_truncated)
        self.assertTrue(result.child_reaped)

    def test_cancellation_is_recorded_and_child_reaped(self) -> None:
        result = ctl._run_child(argv=[sys.executable, "-I", "-S", "-B", "-c", "import time; time.sleep(5)"],
                               cwd=Path.cwd(), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               child_limit=5.0, term_grace=0.2, reap_allowance=0.5,
                               cancel_requested=lambda: True)
        self.assertEqual(result.status, "CANCELLED")
        self.assertTrue(result.child_reaped)

    def test_kill_escalation_is_reported_when_child_ignores_term(self) -> None:
        program = "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(5)"
        result = ctl._run_child(argv=[sys.executable, "-I", "-S", "-B", "-c", program],
                               cwd=Path.cwd(), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               child_limit=0.1, term_grace=0.1, reap_allowance=0.5)
        self.assertEqual(result.status, "TIMED_OUT")
        self.assertIn("KILL_GROUP", result.detail)
        self.assertTrue(result.child_reaped)

    def test_unverified_group_cleanup_is_inconclusive(self) -> None:
        with mock.patch.object(ctl, "_signal_owned_group", return_value=False):
            result = ctl._run_child(argv=[sys.executable, "-I", "-S", "-B", "-c", "import time; time.sleep(5)"],
                                   cwd=Path.cwd(), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                                   child_limit=5.0, term_grace=0.2, reap_allowance=0.5,
                                   cancel_requested=lambda: True)
        self.assertEqual(result.status, "INCONCLUSIVE")
        self.assertTrue(result.child_reaped)
        self.assertFalse(result.process_group_signal_verified)

    def test_timeout_uses_term_then_kill_and_reaps_direct_child(self) -> None:
        result = ctl._run_child(argv=[sys.executable, "-I", "-S", "-B", "-c", "import time; time.sleep(5)"],
                               cwd=Path.cwd(), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               child_limit=0.1, term_grace=0.1, reap_allowance=0.2)
        self.assertEqual(result.status, "TIMED_OUT")
        self.assertTrue(result.child_reaped)
        self.assertTrue(result.process_group_signal_verified)

    def test_ambiguous_group_cleanup_is_inconclusive(self) -> None:
        # Pure fake verifies that fallback direct-child cleanup is not misreported as
        # verified process-group cleanup.
        class FakeChild:
            pid = 900001
            def __init__(self) -> None:
                self.code: int | None = None
            def poll(self) -> int | None:
                return self.code
            def terminate(self) -> None:
                self.code = -signal.SIGTERM
            def kill(self) -> None:
                self.code = -signal.SIGKILL
            def wait(self, timeout: float | None = None) -> int:
                if self.code is None:
                    raise subprocess.TimeoutExpired("fake", timeout)
                return self.code

        fake = FakeChild()
        with mock.patch.object(ctl, "_signal_owned_group", return_value=False):
            reaped, group_verified, detail = ctl._stop_and_reap(fake, monotonic=lambda: 10.0,
                                                               term_grace=0.0, reap_allowance=0.1)  # type: ignore[arg-type]
        self.assertTrue(reaped)
        self.assertFalse(group_verified)
        self.assertIn("TERM_DIRECT_CHILD", detail)


if __name__ == "__main__":
    unittest.main()
