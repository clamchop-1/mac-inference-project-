#!/Library/Developer/CommandLineTools/usr/bin/python3
"""One-purpose hard-deadline supervisor for the fixed V3.3 adapter."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pwd
import shlex
import selectors
import signal
import stat
import subprocess
import sys
import time

PYTHON = "/Library/Developer/CommandLineTools/usr/bin/python3"
PYTHON_SHA256 = "de598544fe9820c083bc3e8dbbf0f658dbcfe08f71c3280e3bdb96c694179b19"
EFFECTIVE = "/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"
EFFECTIVE_SHA256 = "496279d33a6f8645e561b07d20c5a28a32a768ba241f4e72d1bf3679c567efd1"
DIAGNOSTIC_WORK = Path("/private/tmp/c4.1.1-v33-identity-diagnostic-v5-03-20261220-attempt-01")
STAGE_B_EVIDENCE = Path("/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/evidence/c4.1.1-v33-identity-diagnostic-v5-03-20261220-attempt-01")
REGRESSION_WORK = Path("/private/tmp/c4.1.1-v33-adapter-regressions-v5-03-20261220-attempt-01")
STAGE_A_EVIDENCE = Path("/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/evidence/c4.1.1-v33-adapter-regressions-v5-03-20261220-attempt-01")
PHASE = os.environ.get("C4_VALIDATION_PHASE", "")
WORK = REGRESSION_WORK if PHASE in ("adapter-regression", "adapter-lifecycle-regression") else DIAGNOSTIC_WORK
PACKAGE = Path("/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/assignment-drafts/c4.1.1-runtime-deployment-proposal-v3.3-20261219")
PACKAGE_MANIFEST_SHA256 = "39b6a7b1c516063e7eeace8b7f3148e808d6837c1de001f42d85a29432ee7763"
TOKEN = "C4ATTEMPT-33333333333333333333333333333333"
LIMIT = 2 * 1024 * 1024
DIAGNOSTIC_HARD_SECONDS = 45.0
STAGE_A_HARD_SECONDS = 167.0
PREFLIGHT_END = 30.0
HARNESS_IDENTITY_END = 33.0
STAGE_A_HARNESS_END = 121.0
STAGE_A_CLEANUP_END = 125.0
STAGE_A_OBSERVATION_END = 141.0
STAGE_A_FINAL_VERIFY_END = 151.0
STAGE_A_PUBLISH_END = 157.0
LIFECYCLE_PROBE_HARD_SECONDS = 19.5
LIFECYCLE_PROBE_PREFLIGHT_END = 4.0
LIFECYCLE_PROBE_IDENTITY_END = 7.0
LIFECYCLE_PROBE_LIVE_END = 8.0
LIFECYCLE_PROBE_CLEANUP_END = 11.5
LIFECYCLE_PROBE_OBSERVATION_END = 14.5
LIFECYCLE_PROBE_FINAL_VERIFY_END = 15.5
LIFECYCLE_PROBE_PUBLISH_END = 16.5
DIAGNOSTIC_ADAPTER_END = 35.0
DIAGNOSTIC_TERM_END = 37.0
DIAGNOSTIC_KILL_END = 39.0
DIAGNOSTIC_OBSERVE_END = 42.0
DIAGNOSTIC_PUBLISH_END = 44.0
LIFECYCLE_CHILD_TOKEN = "C4_STAGEA_LIFECYCLE_CHILD_20261220"
STATUS_REGRESSION_TOKEN = "C4_V33_ZSH_STATUS_REGRESSION_20261220"
LIFECYCLE_CHILD_CODE = "import time; time.sleep(10)"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def stage_a_status_suffix(status_path):
    """The one fixed zsh status-publication suffix, shared with its regression."""
    path = shlex.quote(str(status_path))
    return ("; controller_rc=$?; if /usr/bin/printf '%d' \"$controller_rc\" > "
            + path + "; then exit \"$controller_rc\"; else exit 125; fi")


def stage_a_shell_payload(inventory_sha256):
    """Return the exact authorized zsh payload; no caller-selected command or path."""
    if (not isinstance(inventory_sha256, str) or len(inventory_sha256) != 64
            or any(ch not in "0123456789abcdef" for ch in inventory_sha256)):
        raise ValueError("invalid Stage A execution-input inventory identity")
    command = ("set +e; set -o noclobber; /usr/bin/env -i "
               "HOME=/Users/clamchop PATH=/usr/bin:/bin LANG=C LC_ALL=C TMPDIR=/private/tmp "
               "C4_VALIDATION_PHASE=adapter-regression "
               "C4_EXECUTION_INPUTS_SHA256=" + inventory_sha256 + " "
               + PYTHON + " -I -S -B " + str(REGRESSION_WORK / "hard_deadline_watchdog.py")
               + " > " + str(STAGE_A_EVIDENCE / "controller.stdout.log")
               + " 2> " + str(STAGE_A_EVIDENCE / "controller.stderr.log"))
    return command + stage_a_status_suffix(STAGE_A_EVIDENCE / "controller.exit-status")


def expected_stage_a_parent_command(inventory_sha256):
    return "/bin/zsh -lc " + stage_a_shell_payload(inventory_sha256)


def stage_b_shell_payload(inventory_sha256):
    """The fixed Stage B parent representation, bound to the inventory pin."""
    if (not isinstance(inventory_sha256, str) or len(inventory_sha256) != 64
            or any(ch not in "0123456789abcdef" for ch in inventory_sha256)):
        raise ValueError("invalid Stage B execution-input inventory identity")
    command = ("set +e; set -o noclobber; /usr/bin/env -i "
               "HOME=/Users/clamchop PATH=/usr/bin:/bin LANG=C LC_ALL=C TMPDIR=/private/tmp "
               "C4_VALIDATION_PHASE=diagnostic "
               "C4_EXECUTION_INPUTS_SHA256=" + inventory_sha256 + " "
               + PYTHON + " -I -S -B " + str(DIAGNOSTIC_WORK / "hard_deadline_watchdog.py")
               + " > " + str(STAGE_B_EVIDENCE / "controller.stdout.log")
               + " 2> " + str(STAGE_B_EVIDENCE / "controller.stderr.log"))
    return command + stage_a_status_suffix(STAGE_B_EVIDENCE / "controller.exit-status")


def expected_stage_b_parent_command(inventory_sha256):
    return "/bin/zsh -lc " + stage_b_shell_payload(inventory_sha256)


def _identity_from_process_row(row):
    return {key: row[key] for key in ("pid", "ppid", "pgid", "uid", "start", "cmd")}


def _same_process_instance(row, expected):
    return all(row.get(key) == expected.get(key)
               for key in ("pid", "ppid", "pgid", "uid", "start", "cmd"))


def assess_expected_launch_parent(rows, relation_pid, parent_pid, expected_uid,
                                  expected_pgid, expected_command):
    """Verify one exact zsh parent for a direct child relationship; never grants signal authority."""
    relation_rows = [row for row in rows if row.get("pid") == relation_pid]
    parent_rows = [row for row in rows if row.get("pid") == parent_pid]
    if len(relation_rows) != 1:
        raise ValueError("launch_parent_relation_row_missing_or_ambiguous")
    if len(parent_rows) != 1:
        raise ValueError("launch_parent_row_missing_or_ambiguous")
    relation = relation_rows[0]
    parent = parent_rows[0]
    if relation.get("ppid") != parent_pid:
        raise ValueError("launch_parent_ppid_mismatch")
    if parent.get("uid") != expected_uid:
        raise ValueError("launch_parent_uid_mismatch")
    if parent.get("pgid") != expected_pgid:
        raise ValueError("launch_parent_pgid_mismatch")
    if parent.get("cmd") != expected_command:
        raise ValueError("launch_parent_invocation_mismatch")
    if not parent.get("start") or parent.get("state", "").startswith("Z"):
        raise ValueError("launch_parent_start_or_state_unverified")
    return _identity_from_process_row(parent)


def _attempt_process_row(row, runner):
    command = row.get("cmd", "")
    return (TOKEN in command.split() or LIFECYCLE_CHILD_TOKEN in command.split()
            or STATUS_REGRESSION_TOKEN in command
            or runner.CHILD_MARKER in command or "diagnostic_adapter.py" in command
            or "test_diagnostic_adapter.py" in command
            or "hard_deadline_watchdog.py" in command)


def attempt_conflicts(rows, verified_ancestors, runner, required_ancestor_pids=()):
    """Exclude only previously verified process instances; mismatches fail closed."""
    by_pid = {}
    for row in rows:
        pid = row.get("pid")
        if pid in by_pid:
            raise ValueError("duplicate_process_pid_row")
        by_pid[pid] = row
    required = set(required_ancestor_pids)
    for pid, expected in verified_ancestors.items():
        row = by_pid.get(pid)
        if row is None:
            if pid in required:
                raise ValueError("verified_ancestor_disappeared")
            continue
        if not _same_process_instance(row, expected):
            raise ValueError("verified_ancestor_identity_changed")
    return [row for row in rows if row.get("pid") not in verified_ancestors
            and _attempt_process_row(row, runner)]


def _public_launch_parent_identity(identity):
    cmd_hash = hashlib.sha256(identity["cmd"].encode("utf-8")).hexdigest()
    return {"pid": identity["pid"], "ppid": identity["ppid"],
            "pgid": identity["pgid"], "uid": identity["uid"],
            "start": identity["start"], "command_sha256": cmd_hash,
            "command_representation_verified": True, "relationship_verified": True,
            "verified": True}


def arm_hard_deadline(seconds):
    if (not isinstance(seconds, (int, float)) or seconds <= 0
            or seconds > STAGE_A_HARD_SECONDS):
        raise ValueError("hard deadline must be in (0, 167] seconds")
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.setitimer(signal.ITIMER_REAL, float(seconds))


def open_new(path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return os.open(str(path), flags, 0o600)


def fsync_directory(path):
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def verify_package():
    manifest = PACKAGE / "C4.1.1-RUNTIME-PROPOSAL-V3.3.sha256"
    if sha(manifest) != PACKAGE_MANIFEST_SHA256:
        raise ValueError("V3.3 package manifest file identity mismatch")
    if sha(PYTHON) != PYTHON_SHA256 or sha(EFFECTIVE) != EFFECTIVE_SHA256:
        raise ValueError("approved interpreter identity mismatch")
    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        expected[rel] = digest
    if len(expected) != 23:
        raise ValueError("V3.3 manifest entry count mismatch")
    for rel, digest in expected.items():
        path = PACKAGE / rel
        if path.is_symlink() or not path.is_file() or path.resolve() != path or sha(path) != digest:
            raise ValueError("V3.3 package entry mismatch: " + rel)
    return expected


def load_runner():
    path = WORK / "run_v3_tests.py"
    spec = importlib.util.spec_from_file_location("v33_watchdog_runner", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_input_inventory():
    inventory = json.loads((WORK / "EXECUTION-INPUTS.json").read_text(encoding="utf-8"))
    if (inventory.get("source_manifest_sha256") != PACKAGE_MANIFEST_SHA256
            or inventory.get("inventory_id") != "C4.1.1-V3.3-ADAPTER-STAGE-B-INPUTS-V5-03-01"):
        raise ValueError("execution-input inventory authority mismatch")
    expected_paths = {"hard_deadline_watchdog.py", "diagnostic_adapter.py",
                      "run_v3_tests.py", "diagnostics/probe_supervisor_identity.py",
                      "test_diagnostic_adapter.py", "TEST-INVENTORY.json"}
    files = inventory.get("files")
    if not isinstance(files, list):
        raise ValueError("execution-input inventory file list missing")
    hashes = {item.get("path"): item.get("sha256") for item in files if isinstance(item, dict)}
    if len(hashes) != len(files) or set(hashes) != expected_paths:
        raise ValueError("execution-input inventory dependency set mismatch")
    verified = {}
    for rel, expected in hashes.items():
        if (not isinstance(expected, str) or len(expected) != 64
                or any(c not in "0123456789abcdef" for c in expected)):
            raise ValueError("malformed execution-input hash")
        observed = sha(WORK / rel)
        if observed != expected:
            raise ValueError("execution-input hash mismatch: " + rel)
        verified[rel] = observed
    return verified


def verify_workspace():
    if len(sys.argv) != 1 or sys.executable != PYTHON:
        raise ValueError("watchdog accepts only its fixed no-argument invocation")
    if PHASE not in ("adapter-regression", "adapter-lifecycle-regression", "diagnostic"):
        raise ValueError("fixed validation phase missing or unexpected")
    if sys.version_info[:3] != (3, 9, 6):
        raise ValueError("approved Python 3.9.6 interpreter required")
    if Path.cwd() != WORK or WORK.resolve() != WORK or WORK.is_symlink():
        raise ValueError("diagnostic workspace path mismatch")
    st = os.lstat(str(WORK))
    if (not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid()
            or stat.S_IMODE(st.st_mode) != 0o700 or os.geteuid() == 0
            or pwd.getpwuid(os.geteuid()).pw_name != "clamchop"):
        raise ValueError("workspace ownership or mode invalid")
    expected_files = {
        "hard_deadline_watchdog.py", "diagnostic_adapter.py", "run_v3_tests.py",
        "diagnostics/probe_supervisor_identity.py", "test_diagnostic_adapter.py",
        "TEST-INVENTORY.json", "EXECUTION-INPUTS.json",
    }
    actual = {p.relative_to(WORK).as_posix() for p in WORK.rglob("*") if p.is_file()}
    allowed_generated = ({"outer.adapter-regression.stdout.log",
                          "outer.adapter-regression.stderr.log"}
                         if PHASE == "adapter-lifecycle-regression" else set())
    if actual != expected_files | allowed_generated:
        raise ValueError("workspace file set differs from the authorized input set")
    actual_dirs = {p.relative_to(WORK).as_posix() for p in WORK.rglob("*") if p.is_dir()}
    if actual_dirs != {"diagnostics"}:
        raise ValueError("workspace directory set differs from the authorized input set")
    diagnostics_st = os.lstat(str(WORK / "diagnostics"))
    if (not stat.S_ISDIR(diagnostics_st.st_mode) or diagnostics_st.st_uid != os.geteuid()
            or stat.S_IMODE(diagnostics_st.st_mode) != 0o700):
        raise ValueError("diagnostics directory ownership or mode invalid")
    for path in WORK.rglob("*"):
        if path.is_symlink():
            raise ValueError("symlink in diagnostic workspace")
    inventory_hash = os.environ.get("C4_EXECUTION_INPUTS_SHA256", "")
    if len(inventory_hash) != 64 or any(c not in "0123456789abcdef" for c in inventory_hash):
        raise ValueError("independent execution-input inventory pin missing")
    if sha(WORK / "EXECUTION-INPUTS.json") != inventory_hash:
        raise ValueError("execution-input inventory identity mismatch")
    for rel in expected_files:
        if rel == "diagnostics/probe_supervisor_identity.py":
            continue
        path = WORK / rel
        item_st = os.lstat(str(path))
        if (path.is_symlink() or not path.is_file() or path.resolve() != path
                or item_st.st_uid != os.geteuid() or stat.S_IMODE(item_st.st_mode) != 0o600
                or item_st.st_nlink != 1):
            raise ValueError("unsafe execution input: " + rel)
    for rel in allowed_generated:
        path = WORK / rel
        item_st = os.lstat(str(path))
        if (path.is_symlink() or not path.is_file() or path.resolve() != path
                or item_st.st_uid != os.geteuid() or stat.S_IMODE(item_st.st_mode) != 0o600
                or item_st.st_nlink != 1):
            raise ValueError("unsafe preexisting Stage A output: " + rel)
    input_hashes = verify_input_inventory()
    probe = WORK / "diagnostics/probe_supervisor_identity.py"
    probe_st = os.lstat(str(probe))
    if (probe.is_symlink() or not probe.is_file() or probe.resolve() != probe
            or probe_st.st_uid != os.geteuid() or stat.S_IMODE(probe_st.st_mode) != 0o600
            or probe_st.st_nlink != 1):
        raise ValueError("unsafe diagnostic input")
    runner = load_runner()
    if PHASE != "adapter-lifecycle-regression" and (
            not runner.acl_free(WORK) or not runner.acl_free(WORK / "diagnostics")):
        raise ValueError("workspace directory has unexpected ACL entries")
    if PHASE != "adapter-lifecycle-regression":
        for rel in expected_files:
            if not runner.acl_free(WORK / rel):
                raise ValueError("execution input has unexpected ACL entries: " + rel)
    return runner, input_hashes


def _safe_write(fd, data):
    view = memoryview(data)
    while view:
        n = os.write(fd, view)
        if n <= 0:
            raise OSError("short capture write")
        view = view[n:]


def _terminate_owned(proc, deadline, term_grace=2.0):
    """Signal only the still-owned direct Popen child; never a discovered PID."""
    if not isinstance(term_grace, (int, float)) or term_grace < 0:
        raise ValueError("TERM grace must be a nonnegative number")
    if proc.poll() is not None:
        return {"reaped": True, "signals": []}
    signals_sent = []
    for sig, until in ((signal.SIGTERM, min(deadline, time.monotonic() + term_grace)),
                       (signal.SIGKILL, deadline)):
        if proc.poll() is not None:
            break
        try:
            proc.send_signal(sig)
            signals_sent.append(sig.name)
        except ProcessLookupError:
            pass
        left = max(0.0, until - time.monotonic())
        try:
            proc.wait(timeout=left)
        except subprocess.TimeoutExpired:
            continue
        break
    return {"reaped": proc.poll() is not None, "signals": signals_sent}


def drain_streams(proc, out_fd, err_fd, deadline, cancelled=lambda: False):
    """Bounded concurrent drain shared by the fixed controller and its tests."""
    selector = selectors.DefaultSelector()
    totals = {"stdout": 0, "stderr": 0}
    over = None
    reason = None
    child_alive_at_deadline = False
    try:
        selector.register(proc.stdout, selectors.EVENT_READ, ("stdout", out_fd))
        selector.register(proc.stderr, selectors.EVENT_READ, ("stderr", err_fd))
        while selector.get_map() or proc.poll() is None:
            if cancelled():
                reason = "cancelled"
                break
            if time.monotonic() >= deadline:
                reason = "adapter_deadline"
                child_alive_at_deadline = proc.poll() is None
                break
            for key, _ in selector.select(min(.1, max(0.0, deadline - time.monotonic()))):
                data = os.read(key.fileobj.fileno(), 65536)
                if not data:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                stream, fd = key.data
                keep = data[:max(0, LIMIT - totals[stream])]
                if keep:
                    _safe_write(fd, keep)
                    totals[stream] += len(keep)
                if len(keep) != len(data):
                    over = stream
                    reason = "output_limit"
                    break
            if over:
                break
    finally:
        selector.close()
    return {"stdout_bytes": totals["stdout"], "stderr_bytes": totals["stderr"],
            "output_limit_stream": over, "termination_reason": reason,
            "streams_drained": reason is None,
            "child_alive_at_deadline": child_alive_at_deadline}


def _allowed_child_argvs():
    return {
        tuple([PYTHON, "-I", "-S", "-B", str(WORK / "test_diagnostic_adapter.py")]),
        tuple([PYTHON, "-I", "-S", "-B", str(WORK / "diagnostic_adapter.py")]),
        tuple([PYTHON, "-I", "-S", "-B", "-c", LIFECYCLE_CHILD_CODE,
               LIFECYCLE_CHILD_TOKEN]),
    }


def _capture_owned_child(runner, argv, env, out_path, err_path, live_deadline,
                         cleanup_deadline, cancelled=lambda: False, term_grace=2.0,
                         identity_deadline=None, cwd=None, execution_origin=None):
    """Capture one explicitly allowlisted child and clean up only its Popen handle."""
    if tuple(argv) not in _allowed_child_argvs():
        raise ValueError("child argv is outside the fixed Stage A/Stage B allowlist")
    out_fd = err_fd = None
    proc = None
    result = {"argv": argv, "exit_status": None, "reaped": False,
              "output_limit_stream": None, "stdout_bytes": 0, "stderr_bytes": 0,
              "identity": None, "error": None, "termination_reason": None,
              "termination_signals": []}
    started = time.monotonic()
    try:
        if cancelled():
            result["termination_reason"] = "cancelled_before_launch"
            return result
        out_fd = open_new(out_path)
        err_fd = open_new(err_path)
        proc = subprocess.Popen(argv, cwd=str(WORK if cwd is None else cwd),
                                env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                close_fds=True)
        if execution_origin is not None:
            result["owned_child_launch_offset_seconds"] = round(
                time.monotonic() - execution_origin, 6)
        if cancelled():
            result["termination_reason"] = "cancelled_during_launch"
            raise InterruptedError("cancellation observed after owned child creation")
        interpreter = runner.interpreter_identity(argv)
        try:
            matches = [row for row in runner.rows(timeout=3) if row["pid"] == proc.pid]
        except BaseException as exc:
            result["identity"] = {"verified": False,
                                  "rejection_reasons": ["process_inventory_unavailable"],
                                  "observation_error": type(exc).__name__}
            raise
        identity = runner.assess_child_identity(
            matches[0] if len(matches) == 1 else None, proc.pid, os.getpid(), os.geteuid(),
            os.getpgrp(), argv, interpreter)
        identity["target_pid_row_count"] = len(matches)
        result["identity"] = identity
        result["identity_observation_elapsed_seconds"] = round(
            time.monotonic() - started, 6)
        if cancelled():
            result["termination_reason"] = "cancelled_during_identity_observation"
            raise InterruptedError("cancellation observed during child identity observation")
        if identity_deadline is not None and time.monotonic() > identity_deadline:
            result["termination_reason"] = "launch_identity_deadline"
            raise TimeoutError("direct child identity observation exceeded its allocation")
        if len(matches) != 1 or not identity["verified"]:
            raise ValueError("fixed child identity rejected: " + ",".join(identity["rejection_reasons"]))
        drained = drain_streams(proc, out_fd, err_fd, live_deadline, cancelled)
        result.update(drained)
        reason = drained["termination_reason"]
        if reason is not None:
            cleanup = _terminate_owned(proc, cleanup_deadline, term_grace)
            result["termination_reason"] = reason
        else:
            result["reaped"] = proc.poll() is not None
            result["termination_reason"] = "normal_exit" if result["reaped"] else "incomplete_child_state"
        if reason is not None:
            result["reaped"] = cleanup["reaped"]
            result["termination_signals"] = cleanup["signals"]
        result["exit_status"] = proc.returncode
    except BaseException as exc:
        result["error"] = type(exc).__name__ + ":" + str(exc)[:256]
        if proc is not None:
            cleanup = _terminate_owned(proc, cleanup_deadline, term_grace)
            result["reaped"] = cleanup["reaped"]
            result["termination_signals"] = cleanup["signals"]
            result["exit_status"] = proc.returncode
            if result["termination_reason"] is None:
                result["termination_reason"] = "capture_or_identity_error"
    finally:
        result["elapsed_seconds"] = round(time.monotonic() - started, 6)
        if proc is not None:
            for stream in (proc.stdout, proc.stderr):
                if stream is not None and not stream.closed:
                    try:
                        stream.close()
                    except OSError as exc:
                        result["error"] = "pipe_close:" + type(exc).__name__
        for fd in (out_fd, err_fd):
            if fd is not None:
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
    if out_path.is_file() and err_path.is_file():
        result["stdout_sha256"] = sha(out_path)
        result["stderr_sha256"] = sha(err_path)
    return result


def _capture_fixed_child(runner, started, cancelled):
    if PHASE == "adapter-regression":
        argv = [PYTHON, "-I", "-S", "-B", str(WORK / "test_diagnostic_adapter.py")]
    elif PHASE == "diagnostic":
        argv = [PYTHON, "-I", "-S", "-B", str(WORK / "diagnostic_adapter.py")]
    elif PHASE == "adapter-lifecycle-regression":
        argv = [PYTHON, "-I", "-S", "-B", "-c", LIFECYCLE_CHILD_CODE,
                LIFECYCLE_CHILD_TOKEN]
    else:
        raise ValueError("unapproved fixed child invocation")
    env = {"HOME": "/private/tmp", "PATH": "/usr/bin:/bin", "LANG": "C",
           "LC_ALL": "C", "TMPDIR": "/private/tmp"}
    if PHASE == "adapter-regression":
        pin = os.environ.get("C4_EXECUTION_INPUTS_SHA256", "")
        if len(pin) != 64 or any(c not in "0123456789abcdef" for c in pin):
            raise ValueError("independent execution-input inventory pin missing")
        env["C4_EXECUTION_INPUTS_SHA256"] = pin
    output_phase = ("adapter-lifecycle-probe" if PHASE == "adapter-lifecycle-regression" else PHASE)
    out_path = WORK / ("outer." + output_phase + ".stdout.log")
    err_path = WORK / ("outer." + output_phase + ".stderr.log")
    if PHASE == "adapter-regression":
        live_deadline = started + STAGE_A_HARNESS_END
        cleanup_deadline = started + STAGE_A_CLEANUP_END
        identity_deadline = started + HARNESS_IDENTITY_END
    elif PHASE == "adapter-lifecycle-regression":
        live_deadline = started + LIFECYCLE_PROBE_LIVE_END
        cleanup_deadline = started + LIFECYCLE_PROBE_CLEANUP_END
        identity_deadline = started + LIFECYCLE_PROBE_IDENTITY_END
    else:
        live_deadline = started + DIAGNOSTIC_ADAPTER_END
        cleanup_deadline = started + DIAGNOSTIC_KILL_END
        identity_deadline = None
    result = _capture_owned_child(runner, argv, env, out_path, err_path,
                                  live_deadline, cleanup_deadline, cancelled,
                                  identity_deadline=identity_deadline,
                                  term_grace=(1.0 if PHASE == "adapter-lifecycle-regression" else 2.0),
                                  execution_origin=started)
    if PHASE == "adapter-lifecycle-regression":
        result["operational_deadline_offset_seconds"] = LIFECYCLE_PROBE_LIVE_END
        result["cleanup_deadline_offset_seconds"] = LIFECYCLE_PROBE_CLEANUP_END
    if PHASE == "adapter-regression":
        result["stage_a_harness_live_deadline_offset_seconds"] = STAGE_A_HARNESS_END
        result["stage_a_direct_cleanup_deadline_offset_seconds"] = STAGE_A_CLEANUP_END
    return result


def _publish_result(result):
    filename = ("outer.adapter-lifecycle-probe-result.json"
                if PHASE == "adapter-lifecycle-regression" else "outer.adapter-result.json")
    path = WORK / filename
    payload = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode("utf-8")
    fd = open_new(path)
    try:
        _safe_write(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)
    fsync_directory(WORK)


def main():
    start = time.monotonic()
    hard_seconds = (STAGE_A_HARD_SECONDS if PHASE == "adapter-regression"
                    else LIFECYCLE_PROBE_HARD_SECONDS if PHASE == "adapter-lifecycle-regression"
                    else DIAGNOSTIC_HARD_SECONDS)
    # The hard cutoff remains independent. Stage A's monotonic harness deadline
    # fires first, leaving this same process alive to terminate/reap its child,
    # observe marked descendants and publish evidence. SIGALRM remains fatal.
    cancellation = {"requested": False}

    def request_cancellation(signum, frame):
        cancellation["requested"] = True

    signal.signal(signal.SIGTERM, request_cancellation)
    signal.signal(signal.SIGINT, request_cancellation)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM, signal.SIGINT})
    arm_hard_deadline(hard_seconds)
    result = {"adapter_id": "C4.1.1-V3.3-DIAGNOSTIC-ADAPTER-01",
              "classification": "INCOMPLETE", "stage": "preflight",
              "hard_deadline_seconds": hard_seconds, "process_observations": [],
              "failure": None}
    try:
        if PHASE == "adapter-regression":
            result["stage_a_deadline_allocation_seconds"] = {
                "preflight": PREFLIGHT_END,
                "launch_identity_end": HARNESS_IDENTITY_END,
                "harness_end": STAGE_A_HARNESS_END,
                "direct_cleanup_end": STAGE_A_CLEANUP_END,
                "descendant_observation_end": STAGE_A_OBSERVATION_END,
                "final_verify_end": STAGE_A_FINAL_VERIFY_END,
                "publication_end": STAGE_A_PUBLISH_END,
                "hard_cutoff": STAGE_A_HARD_SECONDS,
            }
        elif PHASE == "adapter-lifecycle-regression":
            result["lifecycle_probe_deadline_allocation_seconds"] = {
                "preflight_end": LIFECYCLE_PROBE_PREFLIGHT_END,
                "identity_end": LIFECYCLE_PROBE_IDENTITY_END,
                "operational_deadline": LIFECYCLE_PROBE_LIVE_END,
                "direct_cleanup_end": LIFECYCLE_PROBE_CLEANUP_END,
                "final_process_observation_end": LIFECYCLE_PROBE_OBSERVATION_END,
                "input_verification_end": LIFECYCLE_PROBE_FINAL_VERIFY_END,
                "publication_end": LIFECYCLE_PROBE_PUBLISH_END,
                "independent_hard_cutoff": LIFECYCLE_PROBE_HARD_SECONDS,
                "fixed_child_natural_exit_ceiling_after_launch": 10.0,
            }
        pre_v33_hashes = verify_package()
        runner, input_hashes = verify_workspace()
        result["v33_manifest_sha256"] = PACKAGE_MANIFEST_SHA256
        result["pre_v33_entry_hashes"] = pre_v33_hashes
        result["pre_execution_input_hashes"] = input_hashes
        result["execution_input_inventory_sha256"] = os.environ.get("C4_EXECUTION_INPUTS_SHA256")
        prelaunch_parent_pid = os.getppid()
        observed_before = runner.rows(timeout=3)
        probe_parent_pid = None
        probe_owner_pid = None
        self_rows = [row for row in observed_before if row["pid"] == os.getpid()]
        if len(self_rows) != 1:
            raise RuntimeError("current watchdog identity row missing or ambiguous")
        verified_ancestors = {os.getpid(): _identity_from_process_row(self_rows[0])}
        required_ancestor_pids = {os.getpid()}
        launch_parent_identity = None
        if PHASE == "adapter-lifecycle-regression":
            probe_parent_pid = prelaunch_parent_pid
            parent_rows = [row for row in observed_before if row["pid"] == probe_parent_pid]
            expected_parent_cmd = EFFECTIVE + " -I -S -B " + str(WORK / "test_diagnostic_adapter.py")
            if (len(parent_rows) != 1 or parent_rows[0]["uid"] != os.geteuid()
                    or parent_rows[0]["cmd"] != expected_parent_cmd):
                raise RuntimeError("fixed direct Stage A harness parent identity mismatch")
            probe_owner_pid = parent_rows[0]["ppid"]
            owner_rows = [row for row in observed_before if row["pid"] == probe_owner_pid]
            expected_owner_cmd = EFFECTIVE + " -I -S -B " + str(WORK / "hard_deadline_watchdog.py")
            if (len(owner_rows) != 1 or owner_rows[0]["uid"] != os.geteuid()
                    or owner_rows[0]["cmd"] != expected_owner_cmd):
                raise RuntimeError("fixed Stage A lifecycle-owner ancestry mismatch")
            if os.getppid() != probe_parent_pid:
                raise RuntimeError("fixed direct harness parent changed during observation")
            launch_parent_pid = owner_rows[0]["ppid"]
            expected_launch_command = expected_stage_a_parent_command(
                os.environ.get("C4_EXECUTION_INPUTS_SHA256", ""))
            try:
                launch_parent_pgid = os.getpgid(launch_parent_pid)
            except OSError as exc:
                raise RuntimeError("launch parent process group unavailable: " + type(exc).__name__)
            launch_parent_identity = assess_expected_launch_parent(
                observed_before, probe_owner_pid, launch_parent_pid, os.geteuid(),
                launch_parent_pgid, expected_launch_command)
            verified_ancestors[probe_parent_pid] = _identity_from_process_row(parent_rows[0])
            verified_ancestors[probe_owner_pid] = _identity_from_process_row(owner_rows[0])
            verified_ancestors[launch_parent_pid] = launch_parent_identity
            required_ancestor_pids.update((probe_parent_pid, probe_owner_pid, launch_parent_pid))
            result["regression_harness_parent_pid"] = probe_parent_pid
            result["outer_stage_a_lifecycle_owner_pid"] = probe_owner_pid
            result["launch_parent_identity"] = _public_launch_parent_identity(
                launch_parent_identity)
        elif PHASE == "adapter-regression":
            launch_parent_pid = prelaunch_parent_pid
            if os.getppid() != launch_parent_pid:
                raise RuntimeError("direct launch parent changed during observation")
            expected_launch_command = expected_stage_a_parent_command(
                os.environ.get("C4_EXECUTION_INPUTS_SHA256", ""))
            try:
                launch_parent_pgid = os.getpgid(launch_parent_pid)
            except OSError as exc:
                raise RuntimeError("launch parent process group unavailable: " + type(exc).__name__)
            launch_parent_identity = assess_expected_launch_parent(
                observed_before, os.getpid(), launch_parent_pid, os.geteuid(),
                launch_parent_pgid, expected_launch_command)
            verified_ancestors[launch_parent_pid] = launch_parent_identity
            required_ancestor_pids.add(launch_parent_pid)
            result["launch_parent_identity"] = _public_launch_parent_identity(
                launch_parent_identity)
        elif PHASE == "diagnostic":
            launch_parent_pid = prelaunch_parent_pid
            if os.getppid() != launch_parent_pid:
                raise RuntimeError("direct Stage B launch parent changed during observation")
            expected_launch_command = expected_stage_b_parent_command(
                os.environ.get("C4_EXECUTION_INPUTS_SHA256", ""))
            try:
                launch_parent_pgid = os.getpgid(launch_parent_pid)
            except OSError as exc:
                raise RuntimeError("Stage B launch parent process group unavailable: " + type(exc).__name__)
            launch_parent_identity = assess_expected_launch_parent(
                observed_before, os.getpid(), launch_parent_pid, os.geteuid(),
                launch_parent_pgid, expected_launch_command)
            verified_ancestors[launch_parent_pid] = launch_parent_identity
            required_ancestor_pids.add(launch_parent_pid)
            result["launch_parent_identity"] = _public_launch_parent_identity(
                launch_parent_identity)
        preexisting = attempt_conflicts(
            observed_before, verified_ancestors, runner, required_ancestor_pids)
        result["preexisting_conflicts"] = [
            {k: row[k] for k in ("pid", "ppid", "pgid", "uid", "start", "state")}
            for row in preexisting]
        if preexisting:
            raise RuntimeError("conflicting process observed before launch")
        preflight_elapsed = time.monotonic() - start
        result["preflight_elapsed_seconds"] = round(preflight_elapsed, 6)
        preflight_end = (PREFLIGHT_END if PHASE == "adapter-regression" else
                         LIFECYCLE_PROBE_PREFLIGHT_END if PHASE == "adapter-lifecycle-regression"
                         else 3.0)
        if preflight_elapsed > preflight_end:
            raise TimeoutError("preflight allocation exhausted; workload not launched")
        if cancellation["requested"]:
            raise InterruptedError("cancellation requested before workload launch")
        result["phase"] = PHASE
        result["stage"] = "fixed_child_execution"
        capture = _capture_fixed_child(runner, start, lambda: cancellation["requested"])
        result["capture"] = capture
        result["cancellation_requested"] = cancellation["requested"]
        within_child_cleanup_allocation = (
            time.monotonic() - start <= STAGE_A_CLEANUP_END if PHASE == "adapter-regression"
            else time.monotonic() - start <= LIFECYCLE_PROBE_CLEANUP_END
            if PHASE == "adapter-lifecycle-regression"
            else time.monotonic() - start <= DIAGNOSTIC_KILL_END)
        result["stage"] = "post_execution_observation"
        def observed_attempt_rows():
            return attempt_conflicts(runner.rows(timeout=3), verified_ancestors,
                                     runner, required_ancestor_pids)
        survivors = observed_attempt_rows()
        result["process_observations"].append({
            "stage": "initial", "rows": [
                {k: row[k] for k in ("pid", "ppid", "pgid", "uid", "start", "state")}
                for row in survivors]})
        if survivors and PHASE == "adapter-regression":
            remaining = start + STAGE_A_OBSERVATION_END - time.monotonic()
            wait_seconds = min(10.0, max(0.0, remaining - 3.0))
            if wait_seconds:
                time.sleep(wait_seconds)
            survivors = observed_attempt_rows()
            result["process_observations"].append({
                "stage": "after_bounded_natural_exit_window", "rows": [
                    {k: row[k] for k in ("pid", "ppid", "pgid", "uid", "start", "state")}
                    for row in survivors]})
        observe_end = (STAGE_A_OBSERVATION_END if PHASE == "adapter-regression" else
                       LIFECYCLE_PROBE_OBSERVATION_END if PHASE == "adapter-lifecycle-regression"
                       else DIAGNOSTIC_OBSERVE_END)
        if time.monotonic() - start > observe_end:
            raise TimeoutError("process observation reserve exhausted")
        if survivors:
            raise RuntimeError("attempt process remains after bounded observation; no signaling attempted")
        if not capture["reaped"]:
            raise RuntimeError("direct phase child cleanup unresolved")
        result["stage"] = "post_execution_integrity"
        post_v33 = verify_package()
        post_inputs = verify_input_inventory()
        result["post_v33_manifest_verified"] = post_v33 is not None
        result["post_v33_entry_hashes"] = post_v33
        result["post_execution_input_hashes"] = post_inputs
        result["post_inputs_verified"] = post_inputs == input_hashes
        if not result["post_inputs_verified"]:
            raise RuntimeError("post-execution input identity mismatch")
        final_verify_end = (STAGE_A_FINAL_VERIFY_END if PHASE == "adapter-regression" else
                            LIFECYCLE_PROBE_FINAL_VERIFY_END
                            if PHASE == "adapter-lifecycle-regression"
                            else DIAGNOSTIC_OBSERVE_END)
        if time.monotonic() - start > final_verify_end or not within_child_cleanup_allocation:
            raise TimeoutError("cleanup or final verification reserve exhausted")
        if PHASE == "adapter-lifecycle-regression":
            expected_signal_exit = capture["exit_status"] in (-signal.SIGTERM, -signal.SIGKILL)
            if (capture.get("termination_reason") != "adapter_deadline"
                    or not capture.get("identity", {}).get("verified")
                    or not capture.get("child_alive_at_deadline")
                    or not capture.get("reaped") or not expected_signal_exit
                    or "SIGTERM" not in capture.get("termination_signals", [])
                    or capture.get("error") or capture.get("output_limit_stream")
                    or survivors or cancellation["requested"]):
                raise RuntimeError("top-level lifecycle probe did not verify expected timeout cleanup")
            result["workload_disposition"] = "INCOMPLETE_EXPECTED_OPERATIONAL_DEADLINE"
            result["classification"] = "LIFECYCLE_REGRESSION_PROBE_COMPLETE"
        elif (capture["exit_status"] != 0 or capture["output_limit_stream"]
                or capture["error"] or not capture["reaped"]
                or capture.get("termination_reason") != "normal_exit"
                or cancellation["requested"]):
            raise RuntimeError("adapter execution did not complete cleanly")
        if PHASE == "diagnostic":
            adapter_result = WORK / "adapter-execution-result.json"
            if not adapter_result.is_file() or adapter_result.is_symlink():
                raise RuntimeError("adapter result missing or unsafe")
            result["adapter_result_sha256"] = sha(adapter_result)
            adapter_record = json.loads(adapter_result.read_text(encoding="utf-8"))
            adapter_module = importlib.util.spec_from_file_location(
                "v33_adapter_result_validator", str(WORK / "diagnostic_adapter.py"))
            adapter_impl = importlib.util.module_from_spec(adapter_module)
            adapter_module.loader.exec_module(adapter_impl)
            if not adapter_impl.adapter_result_complete(adapter_record):
                raise RuntimeError("adapter result incomplete or improperly classified")
        elif PHASE == "adapter-regression":
            test_inventory = json.loads((WORK / "TEST-INVENTORY.json").read_text(encoding="utf-8"))
            expected_ids = test_inventory.get("test_ids")
            if expected_ids != ["AD{:02d}".format(i) for i in range(1, 11)]:
                raise RuntimeError("adapter regression inventory mismatch")
            stdout = (WORK / ("outer." + PHASE + ".stdout.log")).read_text(encoding="utf-8", errors="replace")
            stderr = (WORK / ("outer." + PHASE + ".stderr.log")).read_text(encoding="utf-8", errors="replace")
            import re
            events = re.findall(r"^test_(AD[0-9]{2})_.* \([^)]*\) \.\.\. (ok|FAIL|ERROR|skipped.*)$",
                                stdout + "\n" + stderr, re.MULTILINE)
            observed = [item[0] for item in events]
            clean = (observed == expected_ids and all(item[1] == "ok" for item in events)
                     and "Ran 10 tests" in stdout + stderr and "\nOK\n" in stdout + stderr
                     and "ResourceWarning" not in stdout + stderr)
            result["test_ids"] = observed
            result["test_events"] = events
            result["test_suite_acceptance"] = clean
            if not clean:
                raise RuntimeError("adapter regression result did not meet exact inventory")
        elif PHASE != "adapter-lifecycle-regression":
            raise RuntimeError("unexpected fixed phase after execution")
        result["stage"] = "evidence_publication"
        result["elapsed_seconds"] = round(time.monotonic() - start, 6)
        publish_end = (STAGE_A_PUBLISH_END if PHASE == "adapter-regression" else
                       LIFECYCLE_PROBE_PUBLISH_END if PHASE == "adapter-lifecycle-regression"
                       else DIAGNOSTIC_PUBLISH_END)
        if time.monotonic() - start > publish_end:
            raise TimeoutError("evidence publication reserve exhausted")
        if PHASE == "adapter-regression":
            result["classification"] = "ADAPTER_REGRESSIONS_PASS_CANDIDATE"
        elif PHASE == "diagnostic":
            result["classification"] = "ADAPTER_COMPLETE_PENDING_INDEPENDENT_RECONCILIATION"
    except BaseException as exc:
        result["failure"] = type(exc).__name__ + ":" + str(exc)[:256]
        result["elapsed_seconds"] = round(time.monotonic() - start, 6)
    _publish_result(result)
    publish_end = (STAGE_A_PUBLISH_END if PHASE == "adapter-regression" else
                   LIFECYCLE_PROBE_PUBLISH_END if PHASE == "adapter-lifecycle-regression"
                   else DIAGNOSTIC_PUBLISH_END)
    if ((PHASE in ("adapter-regression", "adapter-lifecycle-regression")
         and time.monotonic() - start > publish_end)
            or cancellation["requested"]):
        return 1
    signal.setitimer(signal.ITIMER_REAL, 0)
    return 0 if result["classification"] in (
        "ADAPTER_REGRESSIONS_PASS_CANDIDATE",
        "ADAPTER_COMPLETE_PENDING_INDEPENDENT_RECONCILIATION",
        "LIFECYCLE_REGRESSION_PROBE_COMPLETE") else 1


if __name__ == "__main__":
    raise SystemExit(main())
