"""Fixed, nonprivileged diagnostic for the V3.3 shared process supervisor.

This is a proposed diagnostic only. It accepts no command arguments and is not
part of the production capture interface.
"""
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
PYTHON = "/Library/Developer/CommandLineTools/usr/bin/python3"
TOKEN = "C4ATTEMPT-33333333333333333333333333333333"
OUT = ROOT / "identity-diagnostic.json"


def load_runner():
    source = ROOT / "run_v3_tests.py"
    spec = importlib.util.spec_from_file_location("v33_identity_runner", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    if len(sys.argv) != 1 or sys.executable != PYTHON or OUT.exists() or OUT.is_symlink():
        raise ValueError("unexpected diagnostic invocation or output collision")
    runner = load_runner()
    env = {"HOME": "/private/tmp", "PATH": "/usr/bin:/bin",
           "LANG": "C", "LC_ALL": "C", "TMPDIR": "/private/tmp"}
    reports, negative, failures = [], [], []
    result = {"diagnostic_id": "C4.1.1-V3.3-PROCESS-IDENTITY-DIAG-01",
              "classification": "INCOMPLETE", "child_launches": 0,
              "negative_identity_cases": negative, "positive_supervisor_cases": reports,
              "failures": failures}
    try:
        # Successful real launch through the corrected supervisor.
        argv = [PYTHON, "-I", "-S", "-B", "-c",
                "import os,time; os.write(1,b'V33-IDENTITY-READY\\n'); time.sleep(4)", TOKEN]
        start = time.monotonic()
        success = runner.supervise(argv, env, ROOT / "success.stdout", ROOT / "success.stderr",
                                   start + 5.0, start + 8.0, lambda: False)
        result["child_launches"] += int(success["pid"] is not None)
        reports.append({"case": "successful_launch", "supervisor": success})
        if (not success["launch_identity"] or not success["launch_identity"]["verified"]
                or success["identity_rejection"] is not None or success["exit_status"] != 0
                or not success["reaped"] or success["error"]):
            failures.append("successful_launch_acceptance_failed")

        # Deliberately cancel one owned, sleeping child through the same bounded
        # supervisor. The callback is local to this diagnostic process.
        argv = [PYTHON, "-I", "-S", "-B", "-c",
                "import time; print('V33-IDENTITY-SLEEP',flush=True); time.sleep(10)", TOKEN]
        cancel_at = time.monotonic() + 0.4
        start = time.monotonic()
        cancelled = runner.supervise(argv, env, ROOT / "cancel.stdout", ROOT / "cancel.stderr",
                                     start + 2.0, start + 5.0,
                                     lambda: time.monotonic() >= cancel_at, term_grace=2)
        result["child_launches"] += int(cancelled["pid"] is not None)
        reports.append({"case": "owned_child_cancellation", "supervisor": cancelled})
        if (not cancelled["launch_identity"] or not cancelled["launch_identity"]["verified"]
                or not cancelled["timed_out"] or not cancelled["reaped"]
                or cancelled["exit_status"] is None or cancelled["error"]):
            failures.append("owned_child_cancellation_acceptance_failed")

        argv = [PYTHON, "-I", "-S", "-B", "-c", "pass", TOKEN]
        interpreter = runner.interpreter_identity(argv)
        expected = {"pid": 42424, "ppid": os.getpid(), "uid": os.geteuid(), "pgid": 42424,
                    "start": None, "cmd": runner.EFFECTIVE_PYTHON + " " + " ".join(argv[1:])}
        cases = (
            ("unexpected_executable", {"cmd": "/tmp/Python " + " ".join(argv[1:])}),
            ("unexpected_arguments", {"cmd": runner.EFFECTIVE_PYTHON + " -I -S -B -c other " + TOKEN}),
            ("mismatched_pid", {"pid": 42425}),
            ("mismatched_ppid", {"ppid": os.getpid() + 1}),
            ("mismatched_uid", {"uid": os.geteuid() + 1}),
            ("mismatched_pgid", {"pgid": 42425}),
        )
        for name, changes in cases:
            row = dict(expected)
            row.update(changes)
            assessment = runner.assess_child_identity(
                row, 42424, os.getpid(), os.geteuid(), 42424, argv, interpreter)
            negative.append({"case": name, "assessment": assessment})
            if assessment["verified"]:
                failures.append("negative_identity_case_accepted:" + name)
        wrong_interpreter = runner.interpreter_identity(["/tmp/python3"] + argv[1:])
        negative.append({"case": "unexpected_launcher",
                         "interpreter_identity": wrong_interpreter})
        if wrong_interpreter["verified"]:
            failures.append("unexpected_launcher_accepted")
    except BaseException as exc:
        failures.append("diagnostic_exception:" + exc.__class__.__name__ + ":" + str(exc)[:512])

    result.update({"classification": "SOURCE_DIAGNOSTIC_CANDIDATE_NOT_EXECUTED"
                   if not failures else "DIAGNOSTIC_FAILURE",
                   "limitations": [
                       "Prepared source only; this script has not been executed.",
                       "A file hash and ps executable representation do not cryptographically attest the mapped image.",
                       "No qualification, deployment, utility, network, sandbox, or privileged operation is performed."]})
    fd = os.open(str(OUT), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        payload = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode("utf-8")
        view = memoryview(payload)
        while view:
            written = os.write(fd, view)
            if written <= 0:
                raise OSError("short diagnostic evidence write")
            view = view[written:]
        os.fsync(fd)
    finally:
        os.close(fd)
    runner.fsync_directory(ROOT)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
