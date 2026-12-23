"""Fixed-profile, one-run controller candidate for the P0-A parser tests.

This module is intentionally not a general command runner. It is a candidate
engineering utility; source review and external-controller authorization are
required before invocation.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import selectors
import signal
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence


WORKSPACE = Path("/Users/clamchop/Workspaces/AgentEval/InspectAITrial")
PROFILE_RELATIVE = Path(
    "engineering_benchmark/evidence/c4.1.1-p0a-test-execution-gate-resolution-20261223/"
    "P0A-TEST-EXECUTION-PROFILE.json"
)
PROFILE_SHA256 = "dfb4471743005befb8ebbd5c2bc2c60c3da1aecfd6e62150f5dcefd29c1dd622"
PROFILE_ID = "c4.1.1-p0a-request-parsing-cpython313-v1"
P0A_EVIDENCE_RELATIVE = Path("engineering_benchmark/evidence/c4.1.1-p0a-implementation-evidence-20261223")
P0A_EVIDENCE_MANIFEST_SHA256 = "5a0928ae25d28c12c4cf140af85f2abed480a7c1be595045bdb4440b0614913f"
P0A_EVIDENCE_ENTRIES = (
    ("P0A-PREFLIGHT-RECEIPT.json", "acf9500ecd333ce4261ca9b136962daf5b0623aa258ccc4cd13b914978f8f805"),
    ("P0A-IMPLEMENTATION-REPORT.json", "83ea05a3ee0544fe90c9ffb2d21ac163856010ae5f4a03715b908f28219d158a"),
    ("P0A-TEST-EXECUTION-GATE.md", "15973aa34f3b7e46a2e0dfa2f5cbd37a84eb891b4f577b7fe137588fc4bad27a"),
)
CONTROLLER_RELATIVE = Path("engineering_benchmark/prototypes/bounded_test_controller_v1/p0a_controller.py")
AUTHORIZATION_PARENT = Path("engineering_benchmark/evidence/p0a-run-authorizations")
RUNS_PARENT = Path("engineering_benchmark/evidence/c4.1.1-p0a-controller-runs")
MAX_AUTHORIZATION_BYTES = 16 * 1024
MAX_PROFILE_BYTES = 64 * 1024
MAX_OUTPUT = 1024 * 1024
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
CHILD_FIXED_ENV = {
    "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
    "LC_ALL": "C",
    "LANG": "C",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONNOUSERSITE": "1",
}
STARTUP_LIMIT = 10.0
CHILD_LIMIT = 30.0
TERM_GRACE = 2.0
REAP_ALLOWANCE = 3.0

EXPECTED_FILES: tuple[tuple[str, int, str], ...] = (
    ("broker_v1/__init__.py", 85, "e1e2a2be090a5fa75ab0e58cd1ddfdc3e9bab0e29e2f996ffea988685ab7342f"),
    ("broker_v1/contract/__init__.py", 967, "a3d4c32afa503808666f05aa823739928e51d7aba0ad8d5707b4316cf4657edd"),
    ("broker_v1/contract/types.py", 2804, "10ed4f6fa5941844a7c5b71b647fcc472c0fd28532096413adc8d84fb4d9c423"),
    ("broker_v1/contract/validation.py", 14532, "54adf58f23bc6379973eb77ecf9a02946fb874cc6ee9f545397cce7ad1d3300b"),
    ("tests/test_request_parsing.py", 12220, "7dc65e11e08a158dfcf380bc3435f7a20dd1a5f96b06f8ac1ab21df50dba5d91"),
)
EXPECTED_METHODS = frozenset(
    """test_full_request_is_accepted
test_request_bytes_exactly_at_input_limit_are_accepted
test_request_over_input_limit_is_rejected_before_decode
test_non_bytes_input_is_rejected
test_invalid_utf8_is_rejected
test_utf8_bom_is_rejected
test_duplicate_top_level_key_is_rejected
test_duplicate_nested_key_is_rejected
test_float_forms_are_rejected
test_nonfinite_constants_are_rejected
test_negative_zero_integer_is_rejected
test_safe_integer_boundaries_are_accepted
test_out_of_range_integers_are_rejected
test_supplementary_unicode_is_preserved
test_escaped_supplementary_unicode_is_preserved
test_unicode_is_not_normalized
test_lone_high_surrogate_is_rejected
test_lone_low_surrogate_is_rejected
test_nesting_limit_is_enforced_before_json_decode
test_brackets_in_json_strings_do_not_count_as_nesting
test_container_item_limit_is_enforced
test_string_byte_limit_is_enforced
test_malformed_json_has_stable_category
test_array_order_is_preserved
test_missing_required_field_is_rejected
test_explicit_null_for_nonnullable_field_is_rejected
test_unknown_top_level_field_is_rejected
test_unknown_closed_nested_field_is_rejected
test_boolean_is_not_accepted_as_integer
test_invalid_constant_record_values_are_rejected
test_grant_data_is_not_an_authorization_claim
test_nested_records_and_collections_are_immutable
test_error_output_does_not_include_input_value""".split()
)
EXPECTED_VENV_DISTRIBUTIONS = {
    "jsonschema": "4.26.0",
    "attrs": "26.1.0",
    "jsonschema-specifications": "2025.9.1",
    "referencing": "0.37.0",
    "rpds-py": "2026.9.1",
}
EXPECTED_ARGV = (
    "/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/prototypes/"
    "simulated_broker_v1/.venv-p0/bin/python",
    "-B",
    "-m",
    "unittest",
    "discover",
    "-s",
    "tests",
    "-p",
    "test_request_parsing.py",
    "-v",
)
BASE_INTERPRETER = Path(
    "/opt/homebrew/Cellar/python@3.13/3.13.18/Frameworks/Python.framework/Versions/3.13/bin/python3.13"
)
BASE_INTERPRETER_SHA256 = "506f8a19083f841c29a3675a05c66a35a070080571064ac98f9b0ec4615d659d"
VENV_ROOT = WORKSPACE / "engineering_benchmark/prototypes/simulated_broker_v1/.venv-p0"
AUTH_KEYS = frozenset(
    {
        "artifact_type", "authorization_id", "decision", "issued_at_utc", "expires_at_utc",
        "profile_id", "profile_sha256", "controller_sha256", "run_id", "file_identities",
    }
)
AUTH_TIME_RE = re.compile(r"\A\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z")
RUN_ID_RE = re.compile(r"\A[a-f0-9]{32}\Z")


class ControllerError(Exception):
    """Expected fail-closed controller rejection with a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class ValidatedRun:
    profile: Mapping[str, Any]
    authorization: Mapping[str, Any]
    profile_sha256: str
    controller_sha256: str
    argv: tuple[str, ...]
    cwd: Path
    evidence_dir: Path


@dataclass(frozen=True, slots=True)
class ChildResult:
    status: str
    exit_code: int | None
    output: bytes
    output_truncated: bool
    elapsed_seconds: float
    child_reaped: bool
    process_group_signal_verified: bool
    detail: str
    pid: int | None = None
    process_group_id: int | None = None
    process_session_id: int | None = None
    output_complete: bool = False


class Child(Protocol):
    pid: int
    stdout: Any

    def poll(self) -> int | None: ...
    def wait(self, timeout: float | None = None) -> int: ...
    def send_signal(self, sig: int) -> None: ...
    def send_group_signal(self, sig: int) -> None: ...


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _verify_no_acl(path: Path) -> None:
    """Fail closed unless macOS reports exactly one ls metadata line and no ACL entries."""
    try:
        child = subprocess.Popen(
            ["/bin/ls", "-lde", str(path)], shell=False, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C"},
        )
        try:
            out, err = child.communicate(timeout=3.0)
        except subprocess.TimeoutExpired:
            child.kill()
            try:
                child.wait(timeout=1.0)
            except subprocess.TimeoutExpired as exc:
                raise ControllerError("ACL_CHECK_CLEANUP_UNCERTAIN", "ACL inspection process did not reap after termination") from exc
            raise ControllerError("ACL_CHECK_TIMEOUT", "ACL inspection command timed out")
    except ControllerError:
        raise
    except Exception as exc:
        raise ControllerError("ACL_CHECK_FAILED", "ACL inspection command failed") from exc
    if child.returncode != 0 or err or len(out) > 16 * 1024:
        raise ControllerError("ACL_CHECK_FAILED", "ACL inspection output or status is ambiguous")
    lines = out.decode("utf-8", errors="strict").splitlines()
    if not lines or len(lines) != 1 or "+" in lines[0].split(maxsplit=1)[0]:
        raise ControllerError("ACL_PRESENT_OR_AMBIGUOUS", "path has an ACL or ACL state is ambiguous")


def _regular_file_bytes(path: Path, limit: int) -> bytes:
    fd = -1
    try:
        nofollow = getattr(os, "O_NOFOLLOW", None)
        if nofollow is None:
            raise ControllerError("NOFOLLOW_UNAVAILABLE", "platform lacks required no-follow open support")
        fd = os.open(path, os.O_RDONLY | nofollow)
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ControllerError("PATH_TYPE", "required input is not a regular non-symlink file")
        if st.st_size > limit:
            raise ControllerError("INPUT_TOO_LARGE", "controller input exceeds its fixed size limit")
        parts: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, min(65536, limit + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise ControllerError("INPUT_TOO_LARGE", "controller input exceeds its fixed size limit")
            parts.append(chunk)
        return b"".join(parts)
    except ControllerError:
        raise
    except OSError as exc:
        raise ControllerError("INPUT_UNAVAILABLE", "required controller input is unavailable") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def _strict_json(data: bytes, *, label: str) -> Any:
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ControllerError("INVALID_UTF8", f"{label} is not strict UTF-8") from exc

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise ControllerError("DUPLICATE_KEY", f"{label} contains a duplicate key")
            result[key] = value
        return result

    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    except ControllerError:
        raise
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        raise ControllerError("INVALID_JSON", f"{label} is not valid strict JSON") from exc


def _canonical_owned_path(path: Path, *, expected: Path, kind: str) -> Path:
    try:
        absolute = path if path.is_absolute() else WORKSPACE / path
        if absolute != expected:
            raise ControllerError("PATH_MISMATCH", f"{kind} path does not match the fixed profile")
        resolved = absolute.resolve(strict=True)
        if resolved != expected or absolute.is_symlink():
            raise ControllerError("PATH_MISMATCH", f"{kind} path is symlinked or noncanonical")
        st = absolute.stat()
        if st.st_uid != os.getuid() or not stat.S_ISDIR(st.st_mode):
            raise ControllerError("PATH_OWNER", f"{kind} directory has an unexpected owner or type")
        if stat.S_IMODE(st.st_mode) != 0o700:
            raise ControllerError("PATH_MODE", f"{kind} directory must have exact mode 0700")
        _verify_no_acl(absolute)
        return resolved
    except ControllerError:
        raise
    except OSError as exc:
        raise ControllerError("PATH_UNAVAILABLE", f"{kind} directory is unavailable") from exc


def _load_profile(workspace: Path) -> tuple[dict[str, Any], str]:
    path = workspace / PROFILE_RELATIVE
    raw = _regular_file_bytes(path, MAX_PROFILE_BYTES)
    digest = sha256_bytes(raw)
    if digest != PROFILE_SHA256:
        raise ControllerError("PROFILE_DIGEST", "execution profile identity does not match the reviewed candidate")
    profile = _strict_json(raw, label="execution profile")
    if not isinstance(profile, dict) or profile.get("profile_id") != PROFILE_ID:
        raise ControllerError("PROFILE_SHAPE", "execution profile shape or identity is invalid")
    if profile.get("status") != "PROPOSED — NOT REVIEWED, QUALIFIED, OR AUTHORIZED FOR EXECUTION":
        raise ControllerError("PROFILE_STATUS", "execution profile status is not the expected candidate state")
    return profile, digest


def _controller_identity(workspace: Path) -> str:
    path = workspace / CONTROLLER_RELATIVE
    raw = _regular_file_bytes(path, 256 * 1024)
    return sha256_bytes(raw)


def _verify_p0a_evidence_manifest(workspace: Path) -> list[dict[str, Any]]:
    package = workspace / P0A_EVIDENCE_RELATIVE
    raw = _regular_file_bytes(package / "P0A-EVIDENCE-MANIFEST.sha256", 16 * 1024)
    if sha256_bytes(raw) != P0A_EVIDENCE_MANIFEST_SHA256:
        raise ControllerError("OUTER_MANIFEST_IDENTITY", "P0-A evidence manifest identity changed")
    try:
        lines = raw.decode("ascii", errors="strict").splitlines()
    except UnicodeDecodeError as exc:
        raise ControllerError("OUTER_MANIFEST_SHAPE", "P0-A evidence manifest is not ASCII") from exc
    parsed: list[tuple[str, str]] = []
    for line in lines:
        parts = line.split("  ", 1)
        if len(parts) != 2 or not re.fullmatch(r"[a-f0-9]{64}", parts[0]):
            raise ControllerError("OUTER_MANIFEST_SHAPE", "P0-A evidence manifest has an invalid entry")
        parsed.append((parts[1], parts[0]))
    if tuple(parsed) != P0A_EVIDENCE_ENTRIES:
        raise ControllerError("OUTER_MANIFEST_ENTRIES", "P0-A evidence manifest entry set or order changed")
    verified: list[dict[str, Any]] = []
    for name, expected_digest in P0A_EVIDENCE_ENTRIES:
        data = _regular_file_bytes(package / name, 2 * 1024 * 1024)
        actual = sha256_bytes(data)
        if actual != expected_digest:
            raise ControllerError("OUTER_MANIFEST_ENTRY", "a P0-A evidence entry differs from its pinned identity")
        verified.append({"path": str(P0A_EVIDENCE_RELATIVE / name), "bytes": len(data), "sha256": actual})
    return verified


def _check_file_tree(workspace: Path) -> tuple[list[dict[str, Any]], set[str]]:
    root = workspace / "engineering_benchmark/prototypes/simulated_broker_v1"
    root_names = {entry.name for entry in root.iterdir()}
    if root_names != {"broker_v1", "tests", ".venv-p0"}:
        raise ControllerError("UNEXPECTED_IMPORTABLE_FILES", "prototype root has unexpected entries")
    expected_dirs = {
        root / "broker_v1",
        root / "broker_v1/contract",
        root / "tests",
    }
    for directory in expected_dirs:
        try:
            st = directory.lstat()
            if not stat.S_ISDIR(st.st_mode) or directory.is_symlink():
                raise ControllerError("SOURCE_TREE", "approved source tree contains a non-directory or symlink")
            _verify_no_acl(directory)
        except OSError as exc:
            raise ControllerError("SOURCE_TREE", "approved source tree is incomplete") from exc

    expected_names = {
        root / "broker_v1": {"__init__.py", "contract"},
        root / "broker_v1/contract": {"__init__.py", "types.py", "validation.py"},
        root / "tests": {"test_request_parsing.py"},
    }
    for directory, names in expected_names.items():
        actual = {entry.name for entry in directory.iterdir()}
        if actual != names:
            raise ControllerError("UNEXPECTED_IMPORTABLE_FILES", "approved source directory contents differ from profile")

    verified: list[dict[str, Any]] = []
    for rel, expected_size, expected_digest in EXPECTED_FILES:
        path = root / rel
        raw = _regular_file_bytes(path, max(expected_size, 1))
        got_digest = sha256_bytes(raw)
        if len(raw) != expected_size or got_digest != expected_digest:
            raise ControllerError("SOURCE_IDENTITY", "a source or test file differs from the approved identity")
        verified.append({"path": rel, "bytes": len(raw), "sha256": got_digest})

    test_text = (root / "tests/test_request_parsing.py").read_text(encoding="utf-8", errors="strict")
    methods = set(re.findall(r"^\s+def\s+(test_[A-Za-z0-9_]+)\s*\(", test_text, re.MULTILINE))
    if methods != EXPECTED_METHODS or len(methods) != 33:
        raise ControllerError("TEST_INVENTORY", "actual parser test method inventory differs from the approved 33 methods")
    return verified, methods


def _verify_runtime(workspace: Path) -> dict[str, Any]:
    """Verify selected interpreter, venv binding, and exact installed metadata."""
    base_raw = _regular_file_bytes(BASE_INTERPRETER, 128 * 1024 * 1024)
    base_digest = sha256_bytes(base_raw)
    if base_digest != BASE_INTERPRETER_SHA256:
        raise ControllerError("INTERPRETER_IDENTITY", "approved base interpreter hash changed")
    venv_python = VENV_ROOT / "bin/python"
    try:
        resolved_venv_python = venv_python.resolve(strict=True)
        if resolved_venv_python != BASE_INTERPRETER.resolve(strict=True):
            raise ControllerError("VENV_BINDING", "venv interpreter does not resolve to the approved base interpreter")
        if Path(sys.executable).resolve(strict=True) != resolved_venv_python:
            raise ControllerError("CONTROLLER_INTERPRETER", "controller is not running under the approved P0 virtual environment")
        if sys.version_info[:3] != (3, 13, 18) or platform.machine() != "arm64":
            raise ControllerError("CONTROLLER_INTERPRETER", "controller interpreter version or architecture is not approved")
        if sys.flags.isolated != 1 or sys.flags.no_site != 1 or not sys.flags.dont_write_bytecode:
            raise ControllerError("CONTROLLER_FLAGS", "controller must start with the fixed -I -S -B interpreter flags")
        cfg = (VENV_ROOT / "pyvenv.cfg").read_text(encoding="utf-8", errors="strict")
    except (OSError, UnicodeError) as exc:
        raise ControllerError("VENV_BINDING", "venv identity could not be verified") from exc
    cfg_values: dict[str, str] = {}
    for line in cfg.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            cfg_values[key.strip().lower()] = value.strip().lower()
    if cfg_values.get("include-system-site-packages") != "false" or cfg_values.get("version") != "3.13.18":
        raise ControllerError("VENV_SYSTEM_SITE", "system site packages must be disabled")

    site = VENV_ROOT / "lib/python3.13/site-packages"
    try:
        st = site.lstat()
        if not stat.S_ISDIR(st.st_mode) or site.is_symlink():
            raise ControllerError("VENV_SITE", "venv site-packages path is not a real directory")
        expected_entries = {
            "attr", "attrs", "attrs-26.1.0.dist-info", "jsonschema", "jsonschema-4.26.0.dist-info",
            "jsonschema_specifications", "jsonschema_specifications-2025.9.1.dist-info", "pip",
            "pip-26.2.2.dist-info", "referencing", "referencing-0.37.0.dist-info", "rpds",
            "rpds_py-2026.9.1.dist-info",
        }
        if {entry.name for entry in site.iterdir()} != expected_entries:
            raise ControllerError("VENV_CONTENTS", "venv site-packages contains unexpected entries")
        found: dict[str, str] = {}
        for entry in site.iterdir():
            match = re.fullmatch(r"(.+?)-([0-9][A-Za-z0-9.!+_-]*)\.dist-info", entry.name)
            if not match:
                continue
            raw = _regular_file_bytes(entry / "METADATA", 1024 * 1024)
            package_name = match.group(1).replace("_", "-").lower()
            package_version = match.group(2)
            for line in raw.decode("utf-8", errors="strict").splitlines():
                if line.lower().startswith("name: "):
                    package_name = line[6:].strip().replace("_", "-").lower()
                elif line.lower().startswith("version: "):
                    package_version = line[9:].strip()
            if package_name in found:
                raise ControllerError("VENV_DISTRIBUTIONS", "duplicate distribution metadata found")
            found[package_name] = package_version
    except ControllerError:
        raise
    except (OSError, UnicodeError) as exc:
        raise ControllerError("VENV_DISTRIBUTIONS", "venv distribution metadata is unreadable") from exc
    expected = dict(EXPECTED_VENV_DISTRIBUTIONS)
    expected["pip"] = "26.2.2"
    if found != expected:
        raise ControllerError("VENV_DISTRIBUTIONS", "installed distribution set differs from the approved closure")
    return {
        "base_interpreter": str(BASE_INTERPRETER),
        "base_interpreter_sha256": base_digest,
        "venv_python_resolved": str(resolved_venv_python),
        "include_system_site_packages": False,
        "distributions": found,
    }


def _validate_authorization(
    authorization: Any,
    *,
    profile_digest: str,
    controller_digest: str,
    verified_files: Sequence[Mapping[str, Any]],
    now_epoch: float,
) -> str:
    if not isinstance(authorization, dict) or set(authorization) != AUTH_KEYS:
        raise ControllerError("AUTH_SHAPE", "one-run authorization record has an invalid field set")
    if authorization.get("artifact_type") != "P0-A fixed test one-run authorization":
        raise ControllerError("AUTH_TYPE", "one-run authorization record type is invalid")
    if authorization.get("decision") != "OPERATOR_APPROVED_ONE_RUN":
        raise ControllerError("AUTH_MISSING", "a matching operator one-run authorization is required")
    if authorization.get("profile_id") != PROFILE_ID or authorization.get("profile_sha256") != profile_digest:
        raise ControllerError("AUTH_PROFILE", "authorization does not bind this exact profile")
    if authorization.get("controller_sha256") != controller_digest:
        raise ControllerError("AUTH_CONTROLLER", "authorization does not bind this exact controller source")
    run_id = authorization.get("run_id")
    if not isinstance(run_id, str) or not RUN_ID_RE.fullmatch(run_id):
        raise ControllerError("AUTH_RUN_ID", "authorization run identity is invalid")
    if not isinstance(authorization.get("authorization_id"), str) or not authorization["authorization_id"]:
        raise ControllerError("AUTH_ID", "authorization identity is missing")
    for field in ("issued_at_utc", "expires_at_utc"):
        value = authorization.get(field)
        if not isinstance(value, str) or not AUTH_TIME_RE.fullmatch(value):
            raise ControllerError("AUTH_TIME", "authorization time must use the fixed UTC whole-second form")
    # Avoid permissive date normalization by round-tripping through datetime.
    from datetime import datetime, timezone

    try:
        issued = datetime.strptime(authorization["issued_at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        expires = datetime.strptime(authorization["expires_at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError as exc:
        raise ControllerError("AUTH_TIME", "authorization time is not a valid calendar timestamp") from exc
    if issued > now_epoch or expires <= now_epoch or expires <= issued:
        raise ControllerError("AUTH_EXPIRED", "one-run authorization is not currently valid")
    expected_files = [dict(item) for item in verified_files]
    if authorization.get("file_identities") != expected_files:
        raise ControllerError("AUTH_FILES", "authorization does not bind the exact five source/test identities")
    return run_id


def _validate_env(env: Mapping[str, str], evidence_dir: Path) -> None:
    expected = dict(CHILD_FIXED_ENV)
    expected["HOME"] = str(evidence_dir)
    expected["TMPDIR"] = str(evidence_dir)
    if set(env) != set(expected) or any(env.get(key) != value for key, value in expected.items()):
        raise ControllerError("ENVIRONMENT_MISMATCH", "child environment differs from the fixed allowlist")


def _append_bounded_output(output: bytearray, chunk: bytes, *, limit: int) -> bool:
    """Append only what fits; return true exactly when at least one byte was excluded."""
    if limit < 0 or len(output) > limit:
        raise ValueError("invalid bounded-output state")
    remaining = limit - len(output)
    overflow = len(chunk) > remaining
    output.extend(chunk[:remaining] if overflow else chunk)
    return overflow


def _capture_state(*, overflow: bool, eof_observed: bool) -> str:
    if overflow:
        return "OVERFLOW_TRUNCATED"
    return "COMPLETE" if eof_observed else "INCOMPLETE"


def classify_unittest_output(output: bytes, *, exit_code: int, expected_count: int = 33) -> tuple[str, int | None]:
    """Require a unique unittest summary; an exit code alone is insufficient."""
    text = output.decode("utf-8", errors="replace")
    matches = re.findall(r"(?m)^Ran ([0-9]+) tests? in [0-9.]+s$", text)
    if len(matches) != 1:
        return "INCONCLUSIVE_TEST_INVENTORY", None
    count = int(matches[0])
    if count != expected_count:
        return "TEST_INVENTORY_MISMATCH", count
    if re.search(r"(?m)^OK \(skipped=[1-9][0-9]*\)$", text):
        return "TESTS_SKIPPED", count
    if re.search(r"(?m)^OK \(expected failures=[1-9][0-9]*\)$", text):
        return "EXPECTED_FAILURES_PRESENT", count
    if exit_code != 0:
        return "TEST_FAILED", count
    if not re.search(r"(?m)^OK$", text):
        return "INCONCLUSIVE_TEST_RESULT", count
    return "COMPLETED", count


def _build_environment(evidence_dir: Path) -> dict[str, str]:
    return {**CHILD_FIXED_ENV, "HOME": str(evidence_dir), "TMPDIR": str(evidence_dir)}


def _signal_owned_group(child: subprocess.Popen[bytes], sig: int) -> bool:
    if child.poll() is not None:
        return False
    try:
        group = os.getpgid(child.pid)
        if group != child.pid:
            return False
        os.killpg(group, sig)
        return True
    except (OSError, ProcessLookupError):
        return False


def _stop_and_reap(
    child: subprocess.Popen[bytes],
    *,
    monotonic: Callable[[], float],
    term_grace: float = TERM_GRACE,
    reap_allowance: float = REAP_ALLOWANCE,
) -> tuple[bool, bool, str]:
    cleanup_started = monotonic()
    group_signalled = _signal_owned_group(child, signal.SIGTERM)
    signal_record = ["TERM_GROUP"] if group_signalled else []
    if not group_signalled and child.poll() is None:
        try:
            child.terminate()
            signal_record.append("TERM_DIRECT_CHILD")
        except OSError:
            return False, False, "TERM could not be delivered to the owned direct child"

    term_deadline = cleanup_started + term_grace
    while child.poll() is None and monotonic() < term_deadline:
        time.sleep(min(0.02, max(0.0, term_deadline - monotonic())))

    if child.poll() is None:
        # Revalidate the original child/session identity before escalating.
        if _signal_owned_group(child, signal.SIGKILL):
            signal_record.append("KILL_GROUP")
        else:
            try:
                child.kill()
                signal_record.append("KILL_DIRECT_CHILD")
            except OSError:
                return False, group_signalled, "KILL could not be delivered to the owned direct child"
        kill_deadline = cleanup_started + term_grace + reap_allowance
        while child.poll() is None and monotonic() < kill_deadline:
            time.sleep(min(0.02, max(0.0, kill_deadline - monotonic())))

    try:
        cleanup_deadline = cleanup_started + term_grace + reap_allowance
        child.wait(timeout=max(0.0, cleanup_deadline - monotonic()))
    except subprocess.TimeoutExpired:
        return False, group_signalled, f"signals={signal_record}; direct-child reap was not observed within the allowance"
    return child.poll() is not None, group_signalled, f"signals={signal_record}; direct child reaped"


def _run_child(
    *,
    argv: Sequence[str],
    cwd: Path,
    env: Mapping[str, str],
    popen_factory: Callable[..., subprocess.Popen[bytes]] = subprocess.Popen,
    monotonic: Callable[[], float] = time.monotonic,
    cancel_requested: Callable[[], bool] = lambda: False,
    output_limit: int = MAX_OUTPUT,
    child_limit: float = CHILD_LIMIT,
    term_grace: float = TERM_GRACE,
    reap_allowance: float = REAP_ALLOWANCE,
) -> ChildResult:
    """Private lifecycle primitive; only execute_once supplies its fixed profile argv."""
    started = monotonic()
    try:
        child = popen_factory(
            list(argv), cwd=str(cwd), env=dict(env), shell=False,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, close_fds=True, start_new_session=True,
        )
    except Exception:
        return ChildResult("CONTROLLER_ERROR", None, b"", False, max(0.0, monotonic() - started), False, False, "child creation failed")
    if child.stdout is None:
        reaped, group_signalled, detail = _stop_and_reap(
            child, monotonic=monotonic, term_grace=term_grace, reap_allowance=reap_allowance
        )
        return ChildResult("INCONCLUSIVE", child.poll(), b"", False, max(0.0, monotonic() - started),
                           reaped, group_signalled, f"child output pipe missing; {detail}", child.pid,
                           child.pid if group_signalled else None)

    try:
        process_group_id = os.getpgid(child.pid)
        process_session_id = os.getsid(child.pid)
    except OSError:
        reaped, group_signalled, detail = _stop_and_reap(
            child, monotonic=monotonic, term_grace=term_grace, reap_allowance=reap_allowance
        )
        return ChildResult("INCONCLUSIVE", child.poll(), b"", False, max(0.0, monotonic() - started),
                           reaped, group_signalled, f"new-session process group could not be verified; {detail}",
                           child.pid, None)
    if process_group_id != child.pid:
        reaped, group_signalled, detail = _stop_and_reap(
            child, monotonic=monotonic, term_grace=term_grace, reap_allowance=reap_allowance
        )
        return ChildResult("INCONCLUSIVE", child.poll(), b"", False, max(0.0, monotonic() - started),
                           reaped, group_signalled, f"child process group does not equal owned leader; {detail}",
                           child.pid, process_group_id)
    if process_session_id != child.pid:
        reaped, group_signalled, detail = _stop_and_reap(
            child, monotonic=monotonic, term_grace=term_grace, reap_allowance=reap_allowance
        )
        return ChildResult("INCONCLUSIVE", child.poll(), b"", False, max(0.0, monotonic() - started),
                           reaped, group_signalled, f"child session does not equal owned leader; {detail}",
                           child.pid, process_group_id, process_session_id)

    output = bytearray()
    overflow = False
    eof_observed = False
    status: str | None = None
    detail = ""
    selector = selectors.DefaultSelector()
    try:
        os.set_blocking(child.stdout.fileno(), False)
        selector.register(child.stdout, selectors.EVENT_READ)
        child_deadline = started + child_limit
        while True:
            if cancel_requested():
                status, detail = "CANCELLED", "cancellation requested by controller caller"
                break
            if monotonic() >= child_deadline:
                status, detail = "TIMED_OUT", "monotonic child deadline expired"
                break
            if child.poll() is not None and not selector.get_map():
                break
            events = selector.select(timeout=min(0.05, max(0.0, child_deadline - monotonic())))
            for key, _ in events:
                try:
                    chunk = os.read(key.fd, min(65536, output_limit + 1 - len(output)))
                except BlockingIOError:
                    continue
                if not chunk:
                    eof_observed = True
                    selector.unregister(key.fileobj)
                    continue
                if _append_bounded_output(output, chunk, limit=output_limit):
                    overflow = True
                    status, detail = "OUTPUT_LIMIT", "combined output exceeded the fixed cap"
                    break
            if status is not None:
                break
            if child.poll() is not None and not selector.get_map():
                break
        if status is not None:
            reaped, group_signalled, cleanup_detail = _stop_and_reap(
                child, monotonic=monotonic, term_grace=term_grace, reap_allowance=reap_allowance
            )
            if not reaped or not group_signalled:
                status = "INCONCLUSIVE"
                detail = f"{detail}; {cleanup_detail}; owned process-group cleanup was not verified"
            return ChildResult(status, child.poll(), bytes(output), overflow, max(0.0, monotonic() - started),
                               reaped, group_signalled, detail, child.pid, process_group_id, process_session_id)

        try:
            exit_code = child.wait(timeout=max(0.0, child_deadline - monotonic()))
        except subprocess.TimeoutExpired:
            reaped, group_signalled, cleanup_detail = _stop_and_reap(
                child, monotonic=monotonic, term_grace=term_grace, reap_allowance=reap_allowance
            )
            return ChildResult("INCONCLUSIVE" if not reaped else "TIMED_OUT", child.poll(), bytes(output), overflow,
                               max(0.0, monotonic() - started), reaped, group_signalled,
                               f"child wait exceeded deadline; {cleanup_detail}", child.pid, process_group_id,
                               process_session_id, eof_observed and not selector.get_map())
        # EOF plus successful wait proves the direct child was reaped. It does not prove that
        # a descendant escaped no process group; any unexpected lingering pipe remains ambiguous.
        if selector.get_map():
            return ChildResult("INCONCLUSIVE", exit_code, bytes(output), overflow,
                               max(0.0, monotonic() - started), True, False,
                               "direct child exited while output remained open; descendant state is unknown",
                               child.pid, process_group_id, process_session_id, False)
        return ChildResult("COMPLETED" if exit_code == 0 else "TEST_FAILED", exit_code, bytes(output), overflow,
                           max(0.0, monotonic() - started), True, False, "child completed and direct child was reaped",
                           child.pid, process_group_id, process_session_id, eof_observed)
    except Exception:
        reaped, group_signalled, cleanup_detail = _stop_and_reap(
            child, monotonic=monotonic, term_grace=term_grace, reap_allowance=reap_allowance
        )
        return ChildResult("INCONCLUSIVE", child.poll(), bytes(output), overflow,
                           max(0.0, monotonic() - started), reaped, group_signalled,
                           f"controller lifecycle error; {cleanup_detail}", child.pid, process_group_id,
                           process_session_id, eof_observed and not selector.get_map())
    finally:
        selector.close()
        child.stdout.close()


def _validate_profile_shape(profile: Mapping[str, Any]) -> None:
    if profile.get("profile_id") != PROFILE_ID:
        raise ControllerError("PROFILE_ID", "unexpected fixed profile identity")
    if profile.get("test_inventory", {}).get("count") != 33:
        raise ControllerError("TEST_INVENTORY", "profile does not bind the expected test count")
    if tuple(profile.get("invocation", {}).get("argv", ())) != EXPECTED_ARGV:
        raise ControllerError("ARGV_MISMATCH", "profile argv differs from the fixed invocation")
    if profile.get("limits", {}).get("controller_startup_deadline_seconds") != STARTUP_LIMIT:
        raise ControllerError("PROFILE_LIMIT", "startup limit differs from the reviewed profile")
    if profile.get("limits", {}).get("child_elapsed_deadline_seconds_monotonic") != CHILD_LIMIT:
        raise ControllerError("PROFILE_LIMIT", "child limit differs from the reviewed profile")


def _validate_authorization_path(workspace: Path, candidate: str) -> Path:
    if not isinstance(candidate, str) or not candidate:
        raise ControllerError("AUTH_PATH", "authorization path is missing")
    relative = Path(candidate)
    expected_relative = AUTHORIZATION_PARENT / "one-run-authorization.json"
    if relative.is_absolute() or relative != expected_relative:
        raise ControllerError("AUTH_PATH", "authorization path is outside the fixed authorization directory")
    parent = _canonical_owned_path(workspace / AUTHORIZATION_PARENT, expected=workspace / AUTHORIZATION_PARENT, kind="authorization parent")
    if stat.S_IMODE(parent.stat().st_mode) != 0o700:
        raise ControllerError("AUTH_PATH", "authorization parent must have exact mode 0700")
    path = parent / relative.name
    try:
        st = path.lstat()
        if not stat.S_ISREG(st.st_mode) or path.is_symlink() or st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o600:
            raise ControllerError("AUTH_PATH", "authorization file must be owner-only, owned, regular, and non-symlink")
        _verify_no_acl(path)
    except OSError as exc:
        raise ControllerError("AUTH_PATH", "authorization file is unavailable") from exc
    return path


def _claim_evidence_dir(workspace: Path, run_id: str) -> Path:
    parent = workspace / RUNS_PARENT
    _canonical_owned_path(parent, expected=parent, kind="run evidence parent")
    if stat.S_IMODE(parent.stat().st_mode) != 0o700:
        raise ControllerError("EVIDENCE_PATH", "run evidence parent must have exact mode 0700")
    target = parent / run_id
    try:
        target.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise ControllerError("RUN_REPLAY", "run identity has already been claimed or evidence exists") from exc
    st = target.lstat()
    if not stat.S_ISDIR(st.st_mode) or target.is_symlink() or st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
        raise ControllerError("EVIDENCE_PATH", "new evidence directory failed ownership or mode checks")
    _verify_no_acl(target)
    return target


def _write_receipt(path: Path, receipt: Mapping[str, Any]) -> None:
    raw = (json.dumps(receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
    if len(raw) > MAX_RECEIPT_BYTES:
        raise ControllerError("EVIDENCE_TOO_LARGE", "execution receipt exceeds its fixed size bound")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _fixed_child_argv() -> tuple[str, ...]:
    return EXPECTED_ARGV


def execute_once(authorization_relative: str, *, cancel_requested: Callable[[], bool] = lambda: False) -> int:
    workspace = WORKSPACE
    startup_started = time.monotonic()
    profile, profile_digest = _load_profile(workspace)
    _validate_profile_shape(profile)
    auth_path = _validate_authorization_path(workspace, authorization_relative)
    auth_raw = _regular_file_bytes(auth_path, MAX_AUTHORIZATION_BYTES)
    authorization = _strict_json(auth_raw, label="one-run authorization")
    verified_files, methods = _check_file_tree(workspace)
    outer_manifest_before = _verify_p0a_evidence_manifest(workspace)
    runtime_identity = _verify_runtime(workspace)
    controller_digest = _controller_identity(workspace)
    now_epoch = time.time()
    run_id = _validate_authorization(
        authorization, profile_digest=profile_digest, controller_digest=controller_digest,
        verified_files=verified_files, now_epoch=now_epoch,
    )
    if time.monotonic() - startup_started > STARTUP_LIMIT:
        raise ControllerError("STARTUP_DEADLINE", "controller preflight exceeded configured startup budget")
    project_root = workspace / "engineering_benchmark/prototypes/simulated_broker_v1"
    cwd = _canonical_owned_path(project_root, expected=project_root, kind="project")
    evidence_dir = _claim_evidence_dir(workspace, run_id)
    argv = _fixed_child_argv()
    env = _build_environment(evidence_dir)
    _validate_env(env, evidence_dir)
    # Keep a receipt before spawn so a later controller failure is distinguishable from no attempt.
    start_receipt = {
        "artifact_type": "P0-A bounded test run receipt",
        "run_id": run_id,
        "status": "STARTING",
        "profile_id": PROFILE_ID,
        "profile_sha256": profile_digest,
        "controller_sha256": controller_digest,
        "authorization_sha256": sha256_bytes(auth_raw),
        "authorization_id": authorization["authorization_id"],
        "authorization_issued_at_utc": authorization["issued_at_utc"],
        "authorization_expires_at_utc": authorization["expires_at_utc"],
        "operator_decision": authorization["decision"],
        "file_identities": verified_files,
        "test_inventory_expected": sorted(methods),
        "argv": list(argv),
        "cwd": str(cwd),
        "environment_keys": sorted(env),
        "configured_limits": {"startup_seconds": STARTUP_LIMIT, "child_seconds": CHILD_LIMIT,
                              "term_grace_seconds": TERM_GRACE, "reap_allowance_seconds": REAP_ALLOWANCE,
                              "output_bytes": MAX_OUTPUT},
        "startup_elapsed_seconds": time.monotonic() - startup_started,
        "started_at_epoch": now_epoch,
        "runtime_identity": runtime_identity,
        "outer_manifest_before": outer_manifest_before,
    }
    receipt_path = evidence_dir / "execution-receipt.json"
    _write_receipt(receipt_path, start_receipt)
    try:
        current_auth = _regular_file_bytes(auth_path, MAX_AUTHORIZATION_BYTES)
        if sha256_bytes(current_auth) != sha256_bytes(auth_raw):
            raise ControllerError("AUTH_CHANGED", "one-run authorization changed after preflight")
        _validate_authorization(authorization, profile_digest=profile_digest,
                                controller_digest=controller_digest,
                                verified_files=verified_files, now_epoch=time.time())
        auth_ready = True
    except ControllerError as exc:
        auth_ready = False
        auth_error = exc.code
    if not auth_ready:
        result = ChildResult("AUTHORIZATION_INVALID_BEFORE_SPAWN", None, b"", False, 0.0, True, False,
                             f"authorization pre-spawn check failed [{auth_error}]")
    elif cancel_requested():
        result = ChildResult("CANCELLED_BEFORE_SPAWN", None, b"", False, 0.0, True, False,
                             "cancellation was requested before child creation")
    elif time.monotonic() - startup_started > STARTUP_LIMIT:
        result = ChildResult("STARTUP_DEADLINE", None, b"", False, 0.0, True, False,
                             "preflight exceeded the configured startup admission budget")
    else:
        result = _run_child(argv=argv, cwd=cwd, env=env, cancel_requested=cancel_requested)
    actual_test_count: int | None = None
    if result.status in {"COMPLETED", "TEST_FAILED"}:
        checked_status, actual_test_count = classify_unittest_output(
            result.output, exit_code=result.exit_code if result.exit_code is not None else -1,
            expected_count=len(methods)
        )
        if checked_status != "COMPLETED":
            result = ChildResult(checked_status, result.exit_code, result.output,
                                 result.output_truncated, result.elapsed_seconds,
                                 result.child_reaped, result.process_group_signal_verified,
                                 f"unittest summary did not establish exact successful inventory; observed={actual_test_count}",
                                 result.pid, result.process_group_id, result.process_session_id,
                                 result.output_complete)
    outer_manifest_after: list[dict[str, Any]] | None = None
    file_identities_after: list[dict[str, Any]] | None = None
    profile_sha256_after: str | None = None
    try:
        file_identities_after, methods_after = _check_file_tree(workspace)
        if file_identities_after != verified_files or methods_after != methods:
            raise ControllerError("POST_RUN_SOURCE_CHANGED", "P0-A source/test identity changed during execution")
        _, profile_sha256_after = _load_profile(workspace)
        if profile_sha256_after != profile_digest:
            raise ControllerError("POST_RUN_PROFILE_CHANGED", "execution profile changed during test run")
        outer_manifest_after = _verify_p0a_evidence_manifest(workspace)
        if outer_manifest_after != outer_manifest_before:
            raise ControllerError("POST_RUN_MANIFEST_CHANGED", "P0-A evidence changed during the test run")
    except ControllerError as exc:
        result = ChildResult("POST_RUN_INTEGRITY_FAILURE", result.exit_code, result.output,
                             result.output_truncated, result.elapsed_seconds, result.child_reaped,
                             result.process_group_signal_verified,
                             f"post-run outer-manifest verification failed [{exc.code}]",
                             result.pid, result.process_group_id, result.process_session_id,
                             result.output_complete)
    final_receipt = dict(start_receipt)
    final_receipt.update({
        "status": result.status,
        "exit_code": result.exit_code,
        "output_utf8_replacement": result.output.decode("utf-8", errors="replace"),
        "output_bytes": len(result.output),
        "output_truncated": result.output_truncated,
        "output_complete": result.output_complete,
        "output_capture_state": _capture_state(overflow=result.output_truncated,
                                                eof_observed=result.output_complete),
        "elapsed_seconds_monotonic": result.elapsed_seconds,
        "child_reaped": result.child_reaped,
        "child_pid": result.pid,
        "owned_process_group_id": result.process_group_id,
        "owned_process_session_id": result.process_session_id,
        "process_group_signal_verified": result.process_group_signal_verified,
        "detail": result.detail,
        "expected_test_count": len(methods),
        "actual_test_count_from_unittest_summary": actual_test_count,
        "actual_test_inventory_observed": "must equal 33; count and final unittest summary are checked separately from exit status",
        "known_limitation": "direct-child reaping does not prove general descendant containment",
        "outer_manifest_after": outer_manifest_after,
        "file_identities_after": file_identities_after,
        "profile_sha256_after": profile_sha256_after,
    })
    # Replace only the controller-created receipt, with atomic same-directory rename.
    temp_path = evidence_dir / "execution-receipt.json.tmp"
    _write_receipt(temp_path, final_receipt)
    os.replace(temp_path, receipt_path)
    if result.status == "COMPLETED":
        return 0
    return 1


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2 or args[0] != "--authorization-file":
        print("usage: p0a_controller.py --authorization-file engineering_benchmark/evidence/p0a-run-authorizations/one-run-authorization.json", file=sys.stderr)
        return 64
    try:
        cancellation = {"requested": False}

        def request_cancel(_signum: int, _frame: Any) -> None:
            cancellation["requested"] = True

        old_int = signal.signal(signal.SIGINT, request_cancel)
        old_term = signal.signal(signal.SIGTERM, request_cancel)
        try:
            return execute_once(args[1], cancel_requested=lambda: cancellation["requested"])
        finally:
            signal.signal(signal.SIGINT, old_int)
            signal.signal(signal.SIGTERM, old_term)
    except ControllerError as exc:
        # Safe rejection is deliberately generic; no request or authorization content is echoed.
        print(f"controller rejected run [{exc.code}]: {exc}", file=sys.stderr)
        return 2
    except Exception:
        print("controller failed before a verified completion receipt; outcome may be incomplete", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
