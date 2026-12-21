#!/Library/Developer/CommandLineTools/usr/bin/python3
"""Fixed V3.3 diagnostic adapter. No caller-selected command interface."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pwd
import stat
import sys
import time

PYTHON = "/Library/Developer/CommandLineTools/usr/bin/python3"
PYTHON_SHA256 = "de598544fe9820c083bc3e8dbbf0f658dbcfe08f71c3280e3bdb96c694179b19"
EFFECTIVE = "/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"
EFFECTIVE_SHA256 = "496279d33a6f8645e561b07d20c5a28a32a768ba241f4e72d1bf3679c567efd1"
WORK = Path("/private/tmp/c4.1.1-v33-identity-diagnostic-v5-03-20261220-attempt-01")
TOKEN = "C4ATTEMPT-33333333333333333333333333333333"
LIMIT = 2 * 1024 * 1024
ADAPTER_INTERNAL_BUDGET = 28.0
INPUTS = {
    "run_v3_tests.py": "6cb28b7a45d9711086d6135b1259a963acdd75624e995c407da53124717ca2a1",
    "diagnostics/probe_supervisor_identity.py": "93f47cb167a7983a24793e1628166659c9ee05fc83b77bd98e67cd5671e1218a",
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fsync_directory(path):
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def verify_fixed_inputs(root=WORK):
    root = Path(root)
    if root != WORK or root.resolve() != root or root.is_symlink():
        raise ValueError("unexpected diagnostic workspace")
    if os.geteuid() == 0 or pwd.getpwuid(os.geteuid()).pw_name != "clamchop":
        raise ValueError("diagnostic must run as non-root clamchop")
    if sys.version_info[:3] != (3, 9, 6) or sys.executable != PYTHON:
        raise ValueError("approved Python 3.9.6 interpreter required")
    for rel, expected in INPUTS.items():
        path = root / rel
        if path.is_symlink() or not path.is_file() or path.resolve() != path or sha(path) != expected:
            raise ValueError("diagnostic input identity mismatch: " + rel)
    if sha(PYTHON) != PYTHON_SHA256 or sha(EFFECTIVE) != EFFECTIVE_SHA256:
        raise ValueError("approved interpreter identity mismatch")


def load_runner(root=WORK):
    path = Path(root) / "run_v3_tests.py"
    spec = importlib.util.spec_from_file_location("v33_fixed_identity_runner", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_watchdog_parent(root=WORK):
    runner = load_runner(root)
    parent_pid = os.getppid()
    rows = [row for row in runner.rows(timeout=3) if row["pid"] == parent_pid]
    argv = [PYTHON, "-I", "-S", "-B", str(Path(root) / "hard_deadline_watchdog.py")]
    interpreter = runner.interpreter_identity(argv)
    if len(rows) != 1 or rows[0]["ppid"] <= 1:
        return False
    row = rows[0]
    command = row["cmd"]
    expected = EFFECTIVE + " " + " ".join(argv[1:])
    predicates = {
        "direct_parent_pid": row["pid"] == parent_pid,
        "operator_uid": row["uid"] == os.geteuid(),
        "inherited_process_group": row["pgid"] == os.getpgrp(),
        "exact_effective_executable_and_arguments": command == expected,
        "approved_interpreter_files": interpreter.get("verified") is True,
    }
    return all(predicates.values())


def token_processes(runner):
    """Discovery only; markers never grant signaling authority."""
    return [row for row in runner.rows(timeout=3) if attempt_process_row(row, runner.CHILD_MARKER)]


def attempt_process_row(row, child_marker="C4_V3_SYNTH_CHILD_20261219"):
    command = row.get("cmd", "")
    return TOKEN in command.split() or child_marker in command


def classify_remaining_processes(rows):
    """Discovery is evidence only; this helper never signals or removes a process."""
    unresolved = [row for row in rows if attempt_process_row(row)]
    return "INCOMPLETE" if unresolved else "NO_MARKED_PROCESS_OBSERVED"


def invocation_allowed(argv):
    return list(argv) == [PYTHON, "-I", "-S", "-B",
                          str(WORK / "diagnostics/probe_supervisor_identity.py")]


def adapter_result_complete(record):
    return (isinstance(record, dict)
            and record.get("classification") ==
            "ADAPTER_EXECUTION_COMPLETE_PENDING_INDEPENDENT_RECONCILIATION"
            and record.get("diagnostic_disposition") == "PENDING_INDEPENDENT_RECONCILIATION"
            and record.get("diagnostic_json_preserved") is True
            and record.get("diagnostic_original_classification") ==
            "SOURCE_DIAGNOSTIC_CANDIDATE_NOT_EXECUTED"
            and record.get("diagnostic_child_launches") == 2
            and record.get("failures") == [])


def run_diagnostic(root=WORK, clock=time.monotonic):
    started = clock()
    result_path = Path(root) / "adapter-execution-result.json"
    if result_path.exists() or result_path.is_symlink():
        raise ValueError("adapter result destination already exists")
    result = {
        "adapter_id": "C4.1.1-V3.3-DIAGNOSTIC-ADAPTER-01",
        "classification": "INCOMPLETE",
        "diagnostic_disposition": "PENDING_INDEPENDENT_RECONCILIATION",
        "diagnostic_json_preserved": False,
        "process_observation": [],
        "failures": [],
    }
    runner = None
    try:
        verify_fixed_inputs(root)
        runner = load_runner(root)
        now = clock()
        # V3.3's diagnostic has two fixed child cases. 20s is its live limit;
        # 5s is reserved for the shared supervisor's direct-child cleanup.
        argv = [PYTHON, "-I", "-S", "-B",
                str(Path(root) / "diagnostics/probe_supervisor_identity.py")]
        env = {"HOME": "/private/tmp", "PATH": "/usr/bin:/bin", "LANG": "C",
               "LC_ALL": "C", "TMPDIR": "/private/tmp",
               "C4_VALIDATION_PHASE": "diagnostic"}
        if not invocation_allowed(argv):
            raise ValueError("fixed diagnostic invocation changed")
        capture = runner.supervise(
            argv, env, Path(root) / "adapter.diagnostic.stdout.log",
            Path(root) / "adapter.diagnostic.stderr.log", now + 20.0,
            now + 25.0, lambda: False, term_grace=2)
        capture["elapsed_seconds"] = round(clock() - now, 6)
        capture["stdout_sha256"] = sha(Path(root) / "adapter.diagnostic.stdout.log")
        capture["stderr_sha256"] = sha(Path(root) / "adapter.diagnostic.stderr.log")
        capture["termination_reason"] = (
            "output_limit" if capture.get("output_limited") else
            ("timeout_or_cancellation" if capture.get("timed_out") else
             ("capture_error" if capture.get("error") else
              ("normal_exit" if capture.get("exit_status") == 0 else "nonzero_exit"))))
        result["capture"] = capture
        diag_path = Path(root) / "identity-diagnostic.json"
        if diag_path.is_file() and not diag_path.is_symlink():
            # Preserve and hash the script's original fixed label. Never rewrite it.
            result["diagnostic_json_sha256"] = sha(diag_path)
            with diag_path.open("r", encoding="utf-8") as source:
                diagnostic = json.load(source)
            result["diagnostic_original_classification"] = diagnostic.get("classification")
            result["diagnostic_child_launches"] = diagnostic.get("child_launches")
            result["diagnostic_json_preserved"] = True
        else:
            result["failures"].append("diagnostic_json_missing_or_unsafe")
        survivors = token_processes(runner)
        result["process_observation"] = [
            {"pid": p["pid"], "ppid": p["ppid"], "pgid": p["pgid"],
             "uid": p["uid"], "start": p["start"], "state": p["state"]}
            for p in survivors]
        clean_capture = (capture.get("exit_status") == 0 and capture.get("reaped")
                         and not capture.get("error") and not capture.get("timed_out")
                         and not capture.get("output_limited")
                         and capture.get("launch_identity", {}).get("verified"))
        if not clean_capture:
            result["failures"].append("diagnostic_process_execution_incomplete")
        if survivors:
            result["failures"].append("attributed_diagnostic_process_remains")
        if (result.get("diagnostic_original_classification") ==
                "SOURCE_DIAGNOSTIC_CANDIDATE_NOT_EXECUTED"
                and result.get("diagnostic_child_launches") == 2):
            result["classification"] = "ADAPTER_EXECUTION_COMPLETE_PENDING_INDEPENDENT_RECONCILIATION"
        else:
            result["failures"].append("diagnostic_evidence_contract_mismatch")
        if result["failures"]:
            result["classification"] = "INCOMPLETE"
    except BaseException as exc:
        result["failures"].append("adapter_exception:" + type(exc).__name__)
    result["elapsed_seconds"] = round(clock() - started, 6)
    if result["elapsed_seconds"] > ADAPTER_INTERNAL_BUDGET:
        result["classification"] = "INCOMPLETE"
        result["failures"].append("adapter_internal_deadline_exceeded")
    payload = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if len(payload) > LIMIT:
        raise ValueError("adapter result exceeds fixed evidence bound")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(result_path), flags, 0o600)
    try:
        view = memoryview(payload)
        while view:
            count = os.write(fd, view)
            if count <= 0:
                raise OSError("short result write")
            view = view[count:]
        os.fsync(fd)
    finally:
        os.close(fd)
    fsync_directory(root)
    return result


def main():
    if len(sys.argv) != 1 or sys.executable != PYTHON:
        raise ValueError("adapter accepts only its fixed no-argument invocation")
    if os.environ.get("C4_VALIDATION_PHASE") != "diagnostic" or not verify_watchdog_parent():
        raise ValueError("adapter must be launched by its exact verified watchdog parent")
    result = run_diagnostic()
    print(json.dumps({"classification": result["classification"],
                      "elapsed_seconds": result["elapsed_seconds"]}, sort_keys=True))
    return 0 if result["classification"] == "ADAPTER_EXECUTION_COMPLETE_PENDING_INDEPENDENT_RECONCILIATION" else 1


if __name__ == "__main__":
    raise SystemExit(main())
