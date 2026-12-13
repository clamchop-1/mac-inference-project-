import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from contextlib import ExitStack
from unittest import mock

try:
    from . import collector, verify_capture_v10 as verify_capture_v9
except ImportError:
    import collector
    import verify_capture_v10 as verify_capture_v9


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.parent = self.root / "apparmor"
        self.policy = self.root / "virtual-policy"
        self.parent.mkdir()
        (self.parent / "profiles").write_text("logical-alpha (enforce)\n")
        (self.parent / "features").mkdir()
        (self.parent / "features" / "abi").write_text("4.0\n")
        self.policy.mkdir()
        (self.policy / "raw_data" / "id-a").mkdir(parents=True)
        (self.policy / "raw_data" / "id-a" / "raw_data").write_bytes(b"policy-a")
        (self.policy / "raw_data" / "id-a" / "abi").write_text("4.0\n")
        (self.policy / "profiles" / "alpha").mkdir(parents=True)
        (self.policy / "profiles" / "alpha" / "name").write_text("logical-alpha\n")
        (self.policy / "profiles" / "alpha" / "raw_data").symlink_to("../../raw_data/id-a/raw_data")
        os.symlink("apparmorfs:[456]", self.parent / "policy")

    def tearDown(self):
        self.tmp.cleanup()

    def fixture_kernel(self):
        real_open, real_readlink, real_fstat = os.open, os.readlink, os.fstat
        targetfd = real_open(self.policy, os.O_RDONLY | os.O_DIRECTORY)
        parentfd = real_open(self.parent, os.O_RDONLY | os.O_DIRECTORY)

        def dispatch(path, flags, mode=0o777, *, dir_fd=None):
            if path == "policy" and dir_fd is not None and flags & os.O_DIRECTORY:
                return os.dup(targetfd)
            if dir_fd is None:
                return real_open(path, flags, mode)
            return real_open(path, flags, mode, dir_fd=dir_fd)

        policy_inodes = set()
        for base, dirs, files in os.walk(self.policy, followlinks=False):
            policy_inodes.add(os.stat(base).st_ino)
            for name in dirs + files:
                policy_inodes.add(os.lstat(Path(base) / name).st_ino)

        def fd_path(fd):
            st = real_fstat(fd)
            if st.st_ino in policy_inodes:
                return f"apparmorfs:[{st.st_ino}]"
            return str(self.parent)

        def readlink(path, *, dir_fd=None):
            if path == "policy" and dir_fd is not None:
                st = os.stat(path, dir_fd=dir_fd, follow_symlinks=False)
                return f"apparmorfs:[{st.st_ino}]"
            return real_readlink(path, dir_fd=dir_fd) if dir_fd is not None else real_readlink(path)

        return targetfd, parentfd, dispatch, fd_path, readlink

    def patch_kernel(self, stack, dispatch, fd_path, readlink):
        def fake_fstatfs(fd):
            magic = collector.AAFS_MAGIC if fd_path(fd).startswith("apparmorfs:") else collector.SECURITYFS_MAGIC
            return {"fd": fd, "syscall": "fstatfs", "return_value": 0, "errno": 0,
                    "architecture": "simulated-fixture", "c_long_bits": 64, "byteorder": "little",
                    "struct_f_type_offset": 0, "struct_f_type_width": 8,
                    "struct_f_type_raw_hex": int(magic).to_bytes(8, "little", signed=True).hex(),
                    "struct_f_type_signed": magic, "fs_magic": magic}
        stack.enter_context(mock.patch.object(collector, "EXPECTED_APPARMOR_DIR", str(self.parent)))
        stack.enter_context(mock.patch.object(collector.os, "open", side_effect=dispatch))
        stack.enter_context(mock.patch.object(collector, "fd_path", side_effect=fd_path))
        stack.enter_context(mock.patch.object(collector.os, "readlink", side_effect=readlink))
        stack.enter_context(mock.patch.object(collector, "mount_type_for_fd",
                                              return_value=("securityfs", "/sys/kernel/security")))
        stack.enter_context(mock.patch.object(collector, "mount_id_for_fd", return_value=10))
        stack.enter_context(mock.patch.object(collector, "fstatfs_observation", side_effect=fake_fstatfs))

    def assert_host_accepts_diagnostic(self, diagnostic, error):
        verify_capture_v9.validate_diagnostics({"status": "INCOMPLETE",
            "errors": [{"path": "capture", "error": "Incomplete:" + error}],
            "identity_diagnostics": [diagnostic]})

    def test_original_path_resolve_rejection_reproduced(self):
        link = self.parent / "policy"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "apparmorfs:[456]")
        with self.assertRaises(OSError):
            link.resolve(strict=True)

    def test_kernel_managed_link_open_and_export_association(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                fd, identity = collector.open_policy_root(self.parent)
                try:
                    link = os.stat(self.parent / "policy", follow_symlinks=False)
                    self.assertEqual(identity["link_inode"], link.st_ino)
                    self.assertEqual(identity["policy_fs_magic"], collector.AAFS_MAGIC)
                    rows, errors = [], []
                    collector.walk(fd, "policy", 0, rows, errors, {"raw": 0, "verify_raw": 0}, True)
                finally:
                    os.close(fd)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        self.assertEqual(errors, [])
        raw = next(row for row in rows if row["path"] == "policy/raw_data/id-a/raw_data")
        self.assertEqual(raw["raw_data_b64"], "cG9saWN5LWE=")
        association = collector.rawdata_associations(rows)
        self.assertEqual(association[0]["logical_profile"], "logical-alpha")
        self.assertEqual(association[0]["status"], "VERIFIED_EXPORT_LINK")

    def test_wrong_magic_and_mount_identity_rejected(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                stack.enter_context(mock.patch.object(collector, "fstatfs_observation", side_effect=lambda fd:
                    {"fd": fd, "syscall": "fstatfs", "return_value": 0, "errno": 0,
                     "architecture": "simulated-fixture", "c_long_bits": 64, "byteorder": "little",
                     "struct_f_type_offset": 0, "struct_f_type_width": 8,
                     "struct_f_type_raw_hex": "7366637300000000",
                     "struct_f_type_signed": collector.SECURITYFS_MAGIC,
                     "fs_magic": collector.SECURITYFS_MAGIC}))
                with self.assertRaisesRegex(collector.Incomplete, "OPENED_POLICY_OBJECT_IDENTITY_MISMATCH"):
                    collector.open_policy_root(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)

    def test_full_inventory_before_after_and_raw_identity(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                result = collector.inventory(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        self.assertEqual(result["schema"], "apparmor-baseline-inventory-v3")
        self.assertTrue(result["before_after_stable"])
        self.assertEqual(result["status"], "OBSERVED", result["errors"])
        self.assertEqual(result["raw_data_bytes"], len(b"policy-a"))
        self.assertEqual(result["rawdata_associations"][0]["status"], "VERIFIED_EXPORT_LINK")
        for phase in ("before", "after"):
            root_identity = result["policy_root_" + phase]
            self.assertEqual(root_identity["link_after_open"], {"device": root_identity["link_device"],
                "inode": root_identity["link_inode"], "target": root_identity["link_target"]})
        verify_capture_v9.validate_diagnostics(result)

    def test_securityfs_root_fstat_failure_retained(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        real_fstat = os.fstat
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                def fail_root(fd):
                    st = real_fstat(fd)
                    if st.st_ino == real_fstat(parentfd).st_ino:
                        raise OSError(5, "simulated root fstat failure")
                    return st
                stack.enter_context(mock.patch.object(collector.os, "fstat", side_effect=fail_root))
                result = collector.inventory(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        diagnostic = result["identity_diagnostics"][0]
        self.assertEqual(diagnostic["stage"], "securityfs_root_fstat")
        self.assertIn("IDENTITY_OBSERVATION_FAILED", result["errors"][0]["error"])
        verify_capture_v9.validate_diagnostics(result)

    def test_securityfs_root_open_mount_and_path_failures_are_retained(self):
        for stage in ("securityfs_root_open", "securityfs_root_mount", "securityfs_root_fd_path",
                      "securityfs_root_mount_id"):
            with self.subTest(stage=stage):
                targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
                real_fstat = os.fstat
                try:
                    with ExitStack() as stack:
                        self.patch_kernel(stack, dispatch, fd_path, readlink)
                        if stage == "securityfs_root_open":
                            stack.enter_context(mock.patch.object(collector.os, "open",
                                side_effect=OSError(5, "simulated root open failure")))
                        elif stage == "securityfs_root_mount":
                            stack.enter_context(mock.patch.object(collector, "mount_type_for_fd",
                                side_effect=OSError(5, "simulated root mount failure")))
                        elif stage == "securityfs_root_mount_id":
                            root_inode = real_fstat(parentfd).st_ino
                            def fail_root_mount_id(fd):
                                if real_fstat(fd).st_ino == root_inode:
                                    raise collector.Incomplete("MOUNT_ID_UNAVAILABLE")
                                return 10
                            stack.enter_context(mock.patch.object(collector, "mount_id_for_fd",
                                side_effect=fail_root_mount_id))
                        else:
                            root_inode = real_fstat(parentfd).st_ino
                            def fail_root_path(fd):
                                if real_fstat(fd).st_ino == root_inode:
                                    raise OSError(5, "simulated root fd path failure")
                                return fd_path(fd)
                            stack.enter_context(mock.patch.object(collector, "fd_path", side_effect=fail_root_path))
                        result = collector.inventory(self.parent)
                finally:
                    os.close(targetfd)
                    os.close(parentfd)
                diagnostic = result["identity_diagnostics"][0]
                self.assertEqual(diagnostic["stage"], stage)
                verify_capture_v9.validate_diagnostics(result)

    def test_failed_opened_identity_gate_retains_actual_predicates(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                stack.enter_context(mock.patch.object(collector, "fstatfs_observation", side_effect=lambda fd:
                    {"fd": fd, "syscall": "fstatfs", "return_value": 0, "errno": 0,
                     "architecture": "simulated-fixture", "c_long_bits": 64, "byteorder": "little",
                     "struct_f_type_offset": 0, "struct_f_type_width": 8,
                     "struct_f_type_raw_hex": "7366637300000000",
                     "struct_f_type_signed": collector.SECURITYFS_MAGIC,
                     "fs_magic": collector.SECURITYFS_MAGIC}))
                with self.assertRaises(collector.Incomplete) as caught:
                    collector.open_policy_root(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        diagnostic = caught.exception.diagnostic
        self.assertEqual(diagnostic["failed_predicate"], ["fs_magic"])
        self.assertFalse(diagnostic["predicates"]["fs_magic"])
        self.assertIn("opened_descriptor", diagnostic)
        self.assertEqual(diagnostic["opened_descriptor"]["fstatfs"]["return_value"], 0)

    def test_parent_fstat_syscall_failure_is_retained_and_host_validated(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        real_fstat = os.fstat
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                def fail_parent(fd):
                    if fd != targetfd:
                        raise OSError(5, "simulated fstat failure")
                    return real_fstat(fd)
                stack.enter_context(mock.patch.object(collector.os, "fstat", side_effect=fail_parent))
                with self.assertRaises(collector.Incomplete) as caught:
                    collector.open_policy_root(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        diagnostic = caught.exception.diagnostic
        self.assertEqual(diagnostic["stage"], "parent_fstat")
        self.assertEqual(diagnostic["operation_result"]["return_value"], -1)
        self.assertEqual(diagnostic["operation_result"]["errno"], 5)
        self.assert_host_accepts_diagnostic(diagnostic, "IDENTITY_OBSERVATION_FAILED:parent_fstat")

    def test_remaining_policy_identity_observation_failures_are_retained(self):
        stages = ("parent_fd_path", "parent_mount_identity", "policy_lstat", "policy_readlink",
                  "opened_fstat", "opened_fd_path", "link_recheck_lstat", "link_recheck_readlink",
                  "parent_mount_id", "policy_mount_id")
        for stage in stages:
            with self.subTest(stage=stage):
                targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
                real_fstat, real_stat = os.fstat, os.stat
                try:
                    with ExitStack() as stack:
                        self.patch_kernel(stack, dispatch, fd_path, readlink)
                        parent_inode, policy_inode = real_fstat(parentfd).st_ino, real_fstat(targetfd).st_ino
                        if stage in ("parent_fd_path", "opened_fd_path"):
                            wanted = parent_inode if stage == "parent_fd_path" else policy_inode
                            def fail_path(fd):
                                if real_fstat(fd).st_ino == wanted:
                                    raise OSError(5, "simulated proc fd path failure")
                                return fd_path(fd)
                            stack.enter_context(mock.patch.object(collector, "fd_path", side_effect=fail_path))
                        elif stage == "parent_mount_identity":
                            stack.enter_context(mock.patch.object(collector, "mount_type_for_fd",
                                side_effect=OSError(5, "simulated mount observation failure")))
                        elif stage in ("parent_mount_id", "policy_mount_id"):
                            wanted = parent_inode if stage == "parent_mount_id" else policy_inode
                            def fail_mount_id(fd):
                                if real_fstat(fd).st_ino == wanted:
                                    raise OSError(5, "simulated fdinfo mount id failure")
                                return 10
                            stack.enter_context(mock.patch.object(collector, "mount_id_for_fd",
                                side_effect=fail_mount_id))
                        elif stage in ("policy_lstat", "link_recheck_lstat"):
                            calls = {"count": 0}
                            def fail_stat(path, *args, **kwargs):
                                if path == "policy" and kwargs.get("dir_fd") is not None:
                                    calls["count"] += 1
                                    if calls["count"] == (1 if stage == "policy_lstat" else 3):
                                        raise OSError(5, "simulated policy stat failure")
                                return real_stat(path, *args, **kwargs)
                            stack.enter_context(mock.patch.object(collector.os, "stat", side_effect=fail_stat))
                        elif stage in ("policy_readlink", "link_recheck_readlink"):
                            calls = {"count": 0}
                            def fail_readlink(path, *, dir_fd=None):
                                if path == "policy" and dir_fd is not None:
                                    calls["count"] += 1
                                    if calls["count"] == (1 if stage == "policy_readlink" else 2):
                                        raise OSError(5, "simulated policy readlink failure")
                                return readlink(path, dir_fd=dir_fd)
                            stack.enter_context(mock.patch.object(collector.os, "readlink", side_effect=fail_readlink))
                        elif stage == "opened_fstat":
                            def fail_opened(fd):
                                if real_fstat(fd).st_ino == policy_inode:
                                    raise OSError(5, "simulated opened fstat failure")
                                return real_fstat(fd)
                            stack.enter_context(mock.patch.object(collector.os, "fstat", side_effect=fail_opened))
                        with self.assertRaises(collector.Incomplete) as caught:
                            collector.open_policy_from_parent(parentfd)
                finally:
                    os.close(targetfd)
                    os.close(parentfd)
                diagnostic = caught.exception.diagnostic
                self.assertEqual(diagnostic["stage"], stage)
                verify_capture_v9.validate_diagnostics({"status": "INCOMPLETE",
                    "errors": [{"path": "capture", "error": "Incomplete:IDENTITY_OBSERVATION_FAILED:" + stage}],
                    "identity_diagnostics": [diagnostic]})

    def test_inventory_preserves_identity_diagnostic_before_incomplete_result(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                stack.enter_context(mock.patch.object(collector, "fstatfs_observation", side_effect=lambda fd:
                    {"fd": fd, "syscall": "fstatfs", "return_value": 0, "errno": 0,
                     "architecture": "simulated-fixture", "c_long_bits": 64, "byteorder": "little",
                     "struct_f_type_offset": 0, "struct_f_type_width": 8,
                     "struct_f_type_raw_hex": "7366637300000000", "struct_f_type_signed": collector.SECURITYFS_MAGIC,
                     "fs_magic": collector.SECURITYFS_MAGIC}))
                report = collector.inventory(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["errors"][-1]["error"],
                         "Incomplete:OPENED_POLICY_OBJECT_IDENTITY_MISMATCH")
        self.assertEqual(report["identity_diagnostics"][0]["failed_predicate"], ["fs_magic"])

    def test_unexpected_magic_link_text_rejected(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                stack.enter_context(mock.patch.object(collector.os, "readlink", return_value="../../outside"))
                with self.assertRaises(collector.Incomplete):
                    collector.open_policy_root(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)

    def test_non_symlink_policy_failure_has_host_verifiable_diagnostic(self):
        (self.parent / "policy").unlink()
        (self.parent / "policy").mkdir()
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                with self.assertRaises(collector.Incomplete) as caught:
                    collector.open_policy_root(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        self.assertEqual(caught.exception.diagnostic["failed_predicate"], ["link_is_symlink"])
        self.assert_host_accepts_diagnostic(caught.exception.diagnostic, "EXPECTED_POLICY_MAGIC_LINK_MISSING")

    def test_malformed_magic_link_failure_has_host_verifiable_diagnostic(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                stack.enter_context(mock.patch.object(collector.os, "readlink", return_value="../../outside"))
                with self.assertRaises(collector.Incomplete) as caught:
                    collector.open_policy_root(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        self.assertEqual(caught.exception.diagnostic["failed_predicate"],
                         ["link_target_pattern", "link_target_inode_matches_lstat"])
        self.assert_host_accepts_diagnostic(caught.exception.diagnostic,
                                            "UNEXPECTED_POLICY_LINK_TARGET_OR_IDENTITY")

    def test_policy_open_failure_has_errno_and_host_verifiable_predicates(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        def denied(path, flags, mode=0o777, *, dir_fd=None):
            if path == "policy" and dir_fd is not None and flags & os.O_DIRECTORY:
                raise OSError(13, "denied")
            return dispatch(path, flags, mode, dir_fd=dir_fd)
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, denied, fd_path, readlink)
                with self.assertRaises(collector.Incomplete) as caught:
                    collector.open_policy_root(self.parent)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        self.assertEqual(caught.exception.diagnostic["open_policy"]["errno"], 13)
        self.assert_host_accepts_diagnostic(caught.exception.diagnostic, "POLICY_LINK_OPEN_FAILED")

    def test_opened_fstatfs_failure_is_bound_to_syscall_error(self):
        targetfd, parentfd, dispatch, fd_path, readlink = self.fixture_kernel()
        try:
            with ExitStack() as stack:
                self.patch_kernel(stack, dispatch, fd_path, readlink)
                real_observation = collector.fstatfs_observation
                def fail_opened(fd):
                    if fd_path(fd).startswith("apparmorfs:"):
                        raise OSError(5, "simulated fstatfs failure")
                    return real_observation(fd)
                stack.enter_context(mock.patch.object(collector, "fstatfs_observation", side_effect=fail_opened))
                with self.assertRaises(collector.Incomplete) as caught:
                    collector.open_policy_from_parent(parentfd)
        finally:
            os.close(targetfd)
            os.close(parentfd)
        error = caught.exception.diagnostic["opened_fstatfs_error"]
        self.assertEqual((error["syscall"], error["return_value"], error["errno"]), ("fstatfs", -1, 5))
        self.assert_host_accepts_diagnostic(caught.exception.diagnostic,
                                            "OPENED_POLICY_OBJECT_IDENTITY_MISMATCH")

    def test_ordinary_symlink_never_followed_and_path_escape_rejected(self):
        root = self.root / "ordinary"
        root.mkdir()
        outside = self.root / "outside"
        outside.write_text("secret")
        (root / "escape").symlink_to(outside)
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            rows, errors = [], []
            collector.walk(fd, "root", 0, rows, errors, {"raw": 0, "verify_raw": 0}, True)
        finally:
            os.close(fd)
        self.assertEqual(errors, [])
        self.assertEqual(next(r for r in rows if r["path"] == "root/escape")["kind"], "symlink")
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            rows, errors = [], []
            with mock.patch.object(collector.os, "listdir", return_value=["../escape"]):
                collector.walk(fd, "root", 0, rows, errors, {"raw": 0, "verify_raw": 0}, True)
        finally:
            os.close(fd)
        self.assertTrue(any(e["error"] == "INVALID_ENTRY_NAME" for e in errors))

    def test_associations_reject_missing_hash_and_path_escape(self):
        rows = [
            {"path": "policy/raw_data", "kind": "dir"},
            {"path": "policy/raw_data/id", "kind": "dir", "status": "CAPTURED"},
            {"path": "policy/profiles/p/name", "name": "name", "kind": "file", "status": "CAPTURED",
             "content_b64": "cA=="},
            {"path": "policy/profiles/p/raw_data", "name": "raw_data", "kind": "symlink",
             "link_target": "../../outside"},
            {"path": "policy/raw_data/id/raw_data", "kind": "file", "name": "raw_data", "status": "CAPTURED",
             "sha256": collector.sha(b"wrong"), "raw_data_b64": "eA=="},
        ]
        symlink = next(row for row in rows if row["kind"] == "symlink")
        symlink["link_target"] = "../../raw_data/id/raw_data"
        self.assertEqual(collector.rawdata_associations(rows)[0]["status"], "UNRESOLVED_EXPORT_LINK")
        export = next(row for row in rows if row["path"] == "policy/raw_data/id/raw_data")
        export["sha256"] = collector.sha(b"x")
        self.assertEqual(collector.rawdata_associations(rows)[0]["status"], "VERIFIED_EXPORT_LINK")
        symlink["link_target"] = "../../raw_data/id/../id/raw_data"
        self.assertEqual(collector.rawdata_associations(rows)[0]["status"], "UNRESOLVED_EXPORT_LINK")

    def test_duplicate_logical_names_are_ambiguous(self):
        rows = [{"path": "policy/raw_data", "kind": "dir"}]
        for profile in ("a", "b"):
            rows.extend([
                {"path": f"policy/profiles/{profile}/name", "name": "name", "kind": "file",
                 "status": "CAPTURED", "content_b64": "c2FtZQ=="},
                {"path": f"policy/profiles/{profile}/raw_data", "name": "raw_data", "kind": "symlink",
                 "link_target": "../../raw_data/id/raw_data"},
            ])
            rows.append({"path": "policy/raw_data/id", "kind": "dir", "status": "CAPTURED"})
        raw = b"policy"
        rows.append({"path": "policy/raw_data/id/raw_data", "name": "raw_data", "kind": "file", "status": "CAPTURED",
                     "sha256": collector.sha(raw), "raw_data_b64": "cG9saWN5"})
        mapped = collector.rawdata_associations(rows)
        self.assertEqual([row["status"] for row in mapped], ["AMBIGUOUS_PROFILE_ASSOCIATION"] * 2)

    def test_zero_size_virtual_file_read_and_limits(self):
        root = self.root / "virtual"
        root.mkdir()
        (root / "revision").write_bytes(b"7\n")
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            st = os.stat("revision", dir_fd=fd, follow_symlinks=False)
            real_fstat = os.fstat
            with mock.patch.object(collector.os, "fstat", side_effect=lambda n: _zero_size(real_fstat(n))):
                row = collector._read_file(fd, "revision", _zero_size(st), "revision", {"raw": 0}, False)
        finally:
            os.close(fd)
        self.assertEqual(row["size"], 2)
        self.assertEqual(row["content_b64"], "Nwo=")
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            with mock.patch.object(collector, "mount_id_for_fd", return_value=10):
                row = collector._read_file(fd, "revision", st, "policy/raw_data/id", {"raw": 0}, True,
                                           expected_mount_id=999)
        finally:
            os.close(fd)
        self.assertEqual(row["status"], "INCOMPLETE_MOUNT_BOUNDARY_CROSSED")

    def test_read_limit_is_incomplete_even_when_lstat_size_lies(self):
        root = self.root / "lies"
        root.mkdir()
        (root / "revision").write_bytes(b"01234567890123456789")
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            st = os.stat("revision", dir_fd=fd, follow_symlinks=False)
            short = _zero_size(st)
            short.st_size = 1
            budget = {"raw": 0, "verify_raw": 0}
            with mock.patch.object(collector, "MAX_FILE", 10):
                row = collector._read_file(fd, "revision", short, "revision", budget, False)
        finally:
            os.close(fd)
        self.assertEqual(row["status"], "INCOMPLETE_READ_LIMIT")
        self.assertEqual(row["observed_bytes"], 10)

    def test_raw_budget_counts_partial_bytes_on_limit(self):
        root = self.root / "raw-limited"
        root.mkdir()
        (root / "raw_data").write_bytes(b"01234567890123456789")
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            st = os.stat("raw_data", dir_fd=fd, follow_symlinks=False)
            short = _zero_size(st)
            short.st_size = 1
            budget = {"raw": 0, "verify_raw": 0}
            with mock.patch.object(collector, "MAX_FILE", 100), \
                 mock.patch.object(collector, "MAX_RAW_TOTAL", 10):
                row = collector._read_file(fd, "raw_data", short, "policy/raw_data/id/raw_data",
                                           budget, True)
        finally:
            os.close(fd)
        self.assertEqual(row["status"], "INCOMPLETE_READ_LIMIT")
        self.assertEqual(budget["raw"], 10)
        self.assertEqual(len(__import__("base64").b64decode(row["partial_data_b64"])), 10)

    def test_entry_depth_and_changing_directory_fail_closed(self):
        root = self.root / "changing"
        (root / "nested").mkdir(parents=True)
        (root / "nested" / "file").write_text("x")
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            rows, errors = [], []
            with mock.patch.object(collector, "MAX_DEPTH", 0):
                collector.walk(fd, "root", 0, rows, errors, {"raw": 0, "verify_raw": 0}, True)
        finally:
            os.close(fd)
        self.assertTrue(any(item["error"] == "MAX_DEPTH" for item in errors))
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        real_listdir = os.listdir
        def mutate(directory_fd):
            names = real_listdir(directory_fd)
            (root / "added-after-list").write_text("changed")
            return names
        try:
            rows, errors = [], []
            collector_diagnostics = []
            with mock.patch.object(collector.os, "listdir", side_effect=mutate):
                collector.walk(fd, "root", 0, rows, errors, {"raw": 0, "verify_raw": 0}, True,
                               diagnostics=collector_diagnostics, phase="before")
        finally:
            os.close(fd)
        self.assertTrue(any(item["error"] == "IDENTITY_DIAGNOSTIC:directory_identity_changed"
                            for item in errors))
        self.assertTrue(any(item.get("stage") == "directory_identity_changed" for item in
                            collector_diagnostics))
        verify_capture_v9.validate_traversal_diagnostics({"schema": "apparmor-baseline-inventory-v3",
            "status": "INCOMPLETE", "trees": {"before": {}, "after": {}},
            "traversal_diagnostics": collector_diagnostics, "errors": errors})

    def test_file_descriptor_identity_drift_is_verifier_accepted_as_incomplete(self):
        path = self.root / "drifted-file"
        path.write_text("content")
        parent_fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        source_fstat = os.fstat
        entry_stat = os.stat(path, follow_symlinks=False)
        changed = SimpleNamespace(st_dev=entry_stat.st_dev, st_ino=entry_stat.st_ino,
            st_mode=entry_stat.st_mode, st_size=entry_stat.st_size,
            st_mtime_ns=entry_stat.st_mtime_ns + 1, st_ctime_ns=entry_stat.st_ctime_ns + 1)
        calls = {"n": 0}
        def drift(fd):
            calls["n"] += 1
            return source_fstat(fd) if calls["n"] == 1 else changed
        diagnostics, errors, budget = [], [], {"raw": 0, "verify_raw": 0}
        try:
            with mock.patch.object(collector.os, "fstat", side_effect=drift):
                row = collector._read_file(parent_fd, path.name, entry_stat, "policy/profiles/name",
                    budget, False, diagnostics=diagnostics, errors=errors, phase="before")
        finally:
            os.close(parent_fd)
        self.assertEqual(row["status"], "INCOMPLETE_CHANGED_DURING_READ")
        verify_capture_v9.validate_traversal_diagnostics({"schema": "apparmor-baseline-inventory-v3",
            "status": "INCOMPLETE", "trees": {"before": {"policy": [row]}, "after": {}},
            "traversal_diagnostics": diagnostics, "errors": errors})

    def test_recursive_directory_identity_failure_matrix(self):
        gates = ("directory_fstat_before", "directory_mount_id", "directory_mount_boundary",
                 "directory_filesystem_device", "directory_filesystem_magic_observation",
                 "directory_filesystem_magic", "directory_list", "directory_entry_lstat",
                 "directory_entry_open", "directory_entry_fstat", "directory_entry_identity",
                 "directory_entry_readlink", "directory_entry_operation", "directory_fstat_after")
        for gate in gates:
            with self.subTest(gate=gate):
                root = self.root / ("walk-" + gate)
                root.mkdir()
                (root / "child").mkdir()
                (root / "link").symlink_to("missing-target")
                fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
                real_fstat, real_open = os.fstat, os.open
                calls = {"fstat": 0}
                child_fds = []
                def fake_fstat(target_fd):
                    calls["fstat"] += 1
                    value = real_fstat(target_fd)
                    if gate == "directory_fstat_before":
                        raise OSError(5, "injected root fstat failure")
                    if gate == "directory_entry_fstat" and calls["fstat"] == 2:
                        raise OSError(5, "injected entry fstat failure")
                    if gate == "directory_entry_identity" and calls["fstat"] == 2:
                        return SimpleNamespace(st_dev=value.st_dev + 1, st_ino=value.st_ino,
                            st_mode=value.st_mode, st_size=value.st_size, st_mtime_ns=value.st_mtime_ns,
                            st_ctime_ns=value.st_ctime_ns)
                    if gate == "directory_fstat_after" and calls["fstat"] == 2:
                        raise OSError(5, "injected after fstat failure")
                    return value
                def fake_open(name, *args, **kwargs):
                    if gate == "directory_entry_open" and name == "child":
                        raise OSError(13, "injected openat failure")
                    return real_open(name, *args, **kwargs)
                patches = [mock.patch.object(collector.os, "fstat", side_effect=fake_fstat)]
                expected_mount, expected_device, expected_magic = 10, os.fstat(fd).st_dev, None
                if gate in ("directory_mount_id", "directory_mount_boundary"):
                    if gate == "directory_mount_id":
                        patches.append(mock.patch.object(collector, "mount_id_for_fd",
                            side_effect=OSError(5, "injected mount id failure")))
                    else:
                        patches.append(mock.patch.object(collector, "mount_id_for_fd", return_value=11))
                else:
                    patches.append(mock.patch.object(collector, "mount_id_for_fd", return_value=10))
                if gate == "directory_filesystem_device":
                    expected_device += 1
                if gate in ("directory_filesystem_magic", "directory_filesystem_magic_observation"):
                    expected_magic = collector.AAFS_MAGIC
                    if gate == "directory_filesystem_magic":
                        patches.append(mock.patch.object(collector, "fstatfs_observation",
                            return_value={"fs_magic": collector.SECURITYFS_MAGIC}))
                    else:
                        patches.append(mock.patch.object(collector, "fstatfs_observation",
                            side_effect=OSError(5, "injected fstatfs failure")))
                if gate == "directory_list":
                    patches.append(mock.patch.object(collector.os, "listdir",
                        side_effect=OSError(5, "injected getdents failure")))
                elif gate == "directory_fstat_after":
                    patches.append(mock.patch.object(collector.os, "listdir", return_value=[]))
                if gate == "directory_entry_lstat":
                    patches.append(mock.patch.object(collector.os, "stat",
                        side_effect=OSError(5, "injected newfstatat failure")))
                patches.append(mock.patch.object(collector.os, "open", side_effect=fake_open))
                if gate == "directory_entry_readlink":
                    patches.append(mock.patch.object(collector.os, "readlink",
                        side_effect=OSError(5, "injected readlinkat failure")))
                if gate == "directory_entry_operation":
                    real_close = os.close
                    def fail_child_close(target_fd):
                        if target_fd != fd:
                            child_fds.append(target_fd)
                            raise OSError(5, "injected close failure")
                        return real_close(target_fd)
                    patches.append(mock.patch.object(collector.os, "close", side_effect=fail_child_close))
                rows, errors, diagnostics = [], [], []
                try:
                    with ExitStack() as stack:
                        for patcher in patches:
                            stack.enter_context(patcher)
                        collector.walk(fd, "policy", 0, rows, errors, {"raw": 0, "verify_raw": 0},
                            True, expected_mount, expected_device, expected_magic, diagnostics, "before")
                finally:
                    os.close(fd)
                    for child_fd in child_fds:
                        try:
                            os.close(child_fd)
                        except OSError:
                            pass
                self.assertTrue(any(item.get("stage") == gate for item in diagnostics),
                                "missing structured diagnostic for " + gate)
                verify_capture_v9.validate_traversal_diagnostics({"schema": "apparmor-baseline-inventory-v3",
                    "status": "INCOMPLETE", "trees": {"before": {}, "after": {}},
                    "traversal_diagnostics": diagnostics, "errors": errors})

    def test_recursive_file_identity_and_read_failure_matrix(self):
        gates = ("file_reported_size_limit", "file_open", "file_fstat", "file_descriptor_identity",
                 "file_filesystem_device", "file_mount_identity", "file_mount_boundary",
                 "file_filesystem_magic_observation", "file_filesystem_magic", "file_read_interrupted",
                 "file_read_failed", "file_read_limit", "file_final_fstat")
        for gate in gates:
            with self.subTest(gate=gate):
                path = self.root / ("file-" + gate)
                path.write_bytes(b"abcdefgh")
                parent_fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
                real_fstat, real_open, real_read = os.fstat, os.open, os.read
                st = os.stat(path, follow_symlinks=False)
                calls = {"fstat": 0}
                def fake_fstat(target_fd):
                    calls["fstat"] += 1
                    value = real_fstat(target_fd)
                    if gate == "file_fstat":
                        raise OSError(5, "injected descriptor fstat failure")
                    if gate == "file_final_fstat" and calls["fstat"] == 2:
                        raise OSError(5, "injected final fstat failure")
                    if gate == "file_descriptor_identity":
                        return SimpleNamespace(st_dev=value.st_dev, st_ino=value.st_ino + 1,
                            st_mode=value.st_mode, st_size=value.st_size, st_mtime_ns=value.st_mtime_ns,
                            st_ctime_ns=value.st_ctime_ns)
                    return value
                def fake_open(name, *args, **kwargs):
                    if gate == "file_open" and name == path.name:
                        raise OSError(13, "injected file openat failure")
                    return real_open(name, *args, **kwargs)
                def fake_read(target_fd, count):
                    if gate == "file_read_interrupted":
                        raise InterruptedError(4, "injected interrupted read")
                    if gate == "file_read_failed":
                        raise OSError(5, "injected read failure")
                    return real_read(target_fd, count)
                expected_mount = 10 if gate in ("file_mount_identity", "file_mount_boundary") else None
                expected_device = st.st_dev + 1 if gate == "file_filesystem_device" else st.st_dev
                expected_magic = collector.AAFS_MAGIC if gate in (
                    "file_filesystem_magic_observation", "file_filesystem_magic") else None
                patches = [mock.patch.object(collector.os, "open", side_effect=fake_open),
                           mock.patch.object(collector.os, "fstat", side_effect=fake_fstat),
                           mock.patch.object(collector.os, "read", side_effect=fake_read)]
                if gate == "file_mount_identity":
                    patches.append(mock.patch.object(collector, "mount_id_for_fd",
                        side_effect=OSError(5, "injected proc fdinfo failure")))
                elif gate == "file_mount_boundary":
                    patches.append(mock.patch.object(collector, "mount_id_for_fd", return_value=11))
                if gate == "file_filesystem_magic_observation":
                    patches.append(mock.patch.object(collector, "fstatfs_observation",
                        side_effect=OSError(5, "injected fstatfs failure")))
                elif gate == "file_filesystem_magic":
                    patches.append(mock.patch.object(collector, "fstatfs_observation",
                        return_value={"fs_magic": collector.SECURITYFS_MAGIC}))
                if gate == "file_reported_size_limit":
                    patches.append(mock.patch.object(collector, "MAX_FILE", 1))
                elif gate == "file_read_limit":
                    patches.append(mock.patch.object(collector, "MAX_FILE", 2))
                    st = SimpleNamespace(st_dev=st.st_dev, st_ino=st.st_ino, st_mode=st.st_mode,
                        st_size=2, st_mtime_ns=st.st_mtime_ns, st_ctime_ns=st.st_ctime_ns,
                        st_uid=st.st_uid, st_gid=st.st_gid, st_nlink=st.st_nlink)
                diagnostics, errors, budget = [], [], {"raw": 0, "verify_raw": 0}
                try:
                    with ExitStack() as stack:
                        for patcher in patches:
                            stack.enter_context(patcher)
                        row = collector._read_file(parent_fd, path.name, st, "policy/profiles/name",
                            budget, False, expected_mount, expected_device, expected_magic,
                            diagnostics, errors, "before")
                finally:
                    os.close(parent_fd)
                self.assertTrue(any(item.get("stage") == gate for item in diagnostics),
                                "missing structured diagnostic for " + gate)
                verify_capture_v9.validate_traversal_diagnostics({"schema": "apparmor-baseline-inventory-v3",
                    "status": "INCOMPLETE", "trees": {"before": {"policy": [row]}, "after": {}},
                    "traversal_diagnostics": diagnostics, "errors": errors})

    def test_loaded_profile_inventory_requires_exact_association_coverage(self):
        association = {"logical_profile": "alpha", "status": "VERIFIED_EXPORT_LINK"}
        result = collector.reconcile_profile_associations(b"alpha (enforce)\n", [association])
        self.assertTrue(result["complete"])
        result = collector.reconcile_profile_associations(b"alpha (enforce)\nbeta (complain)\n", [association])
        self.assertFalse(result["complete"])
        self.assertEqual(result["missing_associations"], ["beta"])
        with self.assertRaises(collector.Incomplete):
            collector.reconcile_profile_associations(b"alpha (enforce)\nalpha (complain)\n", [association])

    def test_loaded_profile_modes_and_names_with_spaces_are_parsed_exactly(self):
        loaded = b"desktop helper (unconfined)\nubuntu_pro_esm_cache//apt_methods (complain)\n"
        associations = [
            {"logical_profile": "desktop helper", "status": "VERIFIED_EXPORT_LINK"},
            {"logical_profile": "ubuntu_pro_esm_cache//apt_methods", "status": "VERIFIED_EXPORT_LINK"},
        ]
        result = collector.reconcile_profile_associations(loaded, associations)
        self.assertTrue(result["complete"])
        self.assertEqual([p["mode"] for p in result["loaded_profiles"]], ["unconfined", "complain"])


def _zero_size(st):
    class Proxy:
        def __getattr__(self, key):
            return 0 if key == "st_size" else getattr(st, key)
    return Proxy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
