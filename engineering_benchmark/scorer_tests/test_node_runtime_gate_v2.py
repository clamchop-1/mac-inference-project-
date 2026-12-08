"""Attempt-06 failure-gate and symlink regressions for Attempt 07."""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
RUN6 = PROJECT / "runs/e21r2y/operational-base-v1/node-runtime-qualification-v6"
RUN7 = PROJECT / "runs/e21r2y/operational-base-v1/node-runtime-qualification-v7"
ARCHIVE = RUN6 / "media-source/node.tar"
HELPER = RUN7 / "qualification-helpers-v7.sh"
EXPECTED_ARCHIVE_NODE = "ebaf02f4cae1bc12b64920702fb2eb6691d96345438f4732505d6c0105c52580"


class NodeRuntimeGateV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="node-runtime-gate-v2-"))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.assertTrue(HELPER.is_file())
        self.env = dict(os.environ)
        self.env["PATH"] = self.env.get("PATH", "") + ":/sbin"

    def bash(self, body, *args):
        return subprocess.run(["/bin/bash", "-c", body, "bash", *map(str, args)],
                              env=self.env, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, check=False)

    def test_actual_archive_node_digest_and_stdin_marker(self):
        assertions = self.temp / "assertions.log"
        body = 'source "$1"; QUAL_ASSERTION_FILE="$2"; qual_hash_archive_member "$3" node-v24.23.0-linux-arm64/bin/node archive_node "$4"; printf "%s\\n" "$QUAL_ARCHIVE_DIGEST"'
        result = self.bash(body, HELPER, assertions, ARCHIVE, self.temp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), EXPECTED_ARCHIVE_NODE)
        raw = (self.temp / "archive_node.sha256.stdout").read_text(encoding="utf-8")
        self.assertRegex(raw, r"^[0-9a-f]{64}  -\n$")
        self.assertIn("tar -xOf", (self.temp / "archive_node.sha256.command").read_text())

    def test_archive_extraction_failure_is_recorded_not_accepted_as_empty_hash(self):
        assertions = self.temp / "assertions.log"
        body = 'source "$1"; QUAL_ASSERTION_FILE="$2"; if qual_hash_archive_member "$3" no-such-member missing_member "$4"; then exit 91; else exit 0; fi'
        result = self.bash(body, HELPER, assertions, ARCHIVE, self.temp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("FAIL_ASSERTION name=missing_member_pipeline", assertions.read_text())
        self.assertIn("tar=", assertions.read_text())
        self.assertTrue((self.temp / "missing_member.sha256.stderr").read_text())

    def test_equal_digest_fields_pass_and_mismatch_records_expected_actual_reason(self):
        assertions = self.temp / "assertions.log"
        same = self.bash('source "$1"; QUAL_ASSERTION_FILE="$2"; qual_compare_digests binary_digest "$3" "$3"',
                         HELPER, assertions, EXPECTED_ARCHIVE_NODE)
        self.assertEqual(same.returncode, 0, same.stderr)
        mismatch = self.bash('source "$1"; QUAL_ASSERTION_FILE="$2"; qual_compare_digests binary_digest "$3" "$4"',
                             HELPER, assertions, EXPECTED_ARCHIVE_NODE, "0" * 64)
        self.assertEqual(mismatch.returncode, 1)
        text = assertions.read_text(encoding="utf-8")
        self.assertIn("FAIL_ASSERTION name=binary_digest", text)
        self.assertIn("expected=ebaf02f4cae1bc12b64920702fb2eb6691d96345438f4732505d6c0105c52580", text)
        self.assertIn("actual=0000000000000000000000000000000000000000000000000000000000000000", text)
        self.assertIn("reason=installed\\ Node\\ executable\\ digest\\ differs", text)

    def test_missing_malformed_and_non_hex_digests_fail_closed(self):
        for value in ("", "abc", "g" * 64, "0" * 63):
            with self.subTest(value=value):
                assertions = self.temp / ("assertions-" + str(len(value)) + ".log")
                result = self.bash('source "$1"; QUAL_ASSERTION_FILE="$2"; qual_validate_digest invalid_digest "$3"',
                                   HELPER, assertions, value)
                self.assertEqual(result.returncode, 1)
        self.assertIn("expected=exactly\\ 64\\ hexadecimal\\ characters", assertions.read_text())

    def test_version_comparison_preserves_trailing_spaces_and_extra_lines(self):
        value = self.temp / "version.stdout"
        value.write_text("11.21.3 \n", encoding="utf-8")
        assertions = self.temp / "assertions.log"
        result = self.bash('source "$1"; QUAL_ASSERTION_FILE="$2"; qual_single_line_value npm_version "$3" 11.21.3 "exact npm version required"',
                           HELPER, assertions, value)
        self.assertEqual(result.returncode, 1)
        self.assertIn("actual=11.21.3\\ ", assertions.read_text())
        value.write_text("11.21.3\nunexpected\n", encoding="utf-8")
        result = self.bash('source "$1"; QUAL_ASSERTION_FILE="$2"; qual_single_line_value npm_version "$3" 11.21.3 "exact npm version required"',
                           HELPER, assertions, value)
        self.assertEqual(result.returncode, 1)

    def test_linux_style_0777_symlink_mode_is_distinct_from_target_permissions(self):
        prefix = self.temp / "prefix"
        (prefix / "bin").mkdir(parents=True)
        target_dir = prefix / "lib/node_modules/npm/bin"
        target_dir.mkdir(parents=True)
        target = target_dir / "npm-cli.js"
        target.write_text("#!/usr/bin/env node\n", encoding="utf-8")
        # The fixture owner is the current test user rather than root, so use
        # 0555 to model a root-owned executable that the agent cannot modify.
        target.chmod(0o555)
        link = prefix / "bin/npm"
        link.symlink_to("../lib/node_modules/npm/bin/npm-cli.js")
        # macOS applies its umask to the symlink lstat result (0755 here),
        # unlike Linux's conventional symlink lstat mode 0777. The gate must
        # reason from link type/ownership and target permissions separately.
        self.assertTrue(stat.S_ISLNK(os.lstat(link).st_mode))
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o555)
        self.assertEqual(link.readlink(), Path("../lib/node_modules/npm/bin/npm-cli.js"))
        self.assertEqual(link.resolve(strict=True), target.resolve(strict=True))
        self.assertFalse(os.access(target, os.W_OK))
        (prefix / "bin").chmod(0o555)
        replacement = prefix / "bin/.replacement"
        with self.assertRaises(PermissionError):
            replacement.symlink_to("/tmp/attacker-target")
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(strict=True), target.resolve(strict=True))
        (prefix / "bin").chmod(0o755)

    def test_v7_script_audits_target_permissions_containment_identity_and_write_denial(self):
        source = (RUN7 / "node-qualification-v7.sh").read_text(encoding="utf-8")
        for expected in (
            "symlink_mode_${path##*/}",
            "symlink_target_owner_${path##*/}",
            "symlink_target_${path##*/}",
            "symlink_containment_${path##*/}",
            "runtime_write_scan",
            "EXPECTED_UID=1000",
            "unprivileged_runtime_modification_denied",
            "node_unchanged_after_tests",
            "npm_entry_unchanged_after_tests",
            "npm_offline_lifecycle",
            "npm_lifecycle_markers",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, source)
        self.assertNotIn("chmod -R", source)
        self.assertIn("qual_fail()", HELPER.read_text(encoding="utf-8"))
        self.assertIn("expected=$expected_q actual=$actual_q reason=$reason_q", HELPER.read_text(encoding="utf-8"))
        self.assertIn('"symlink_mode_${path##*/}" 777', source)

    def test_v7_preflight_process_scan_does_not_match_its_own_launcher(self):
        launcher = (RUN7 / "launch-node-runtime-v7.sh").read_text(encoding="utf-8")
        self.assertIn('"vfkit", "supervise_node_runtime_v7.py"', launcher)
        self.assertNotIn('"launch-node-runtime-v7.sh"))', launcher)


if __name__ == "__main__":
    unittest.main()
