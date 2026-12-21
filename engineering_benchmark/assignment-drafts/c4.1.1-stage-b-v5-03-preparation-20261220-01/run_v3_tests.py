#!/Library/Developer/CommandLineTools/usr/bin/python3
"""One-run bounded test controller; it never invokes setup or runtime commands."""
import hashlib, json, os, pwd, re, selectors, signal, stat, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = "/Library/Developer/CommandLineTools/usr/bin/python3"
PY_HASH = "de598544fe9820c083bc3e8dbbf0f658dbcfe08f71c3280e3bdb96c694179b19"
EFFECTIVE_PYTHON = "/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"
EFFECTIVE_PYTHON_HASH = "496279d33a6f8645e561b07d20c5a28a32a768ba241f4e72d1bf3679c567efd1"
DEADLINE = 180.0
LIMIT = 2 * 1024 * 1024
OUTER_DEADLINE = 240
CHILD_MARKER = "C4_V3_SYNTH_CHILD_20261219"
REQUIRED_HASHED_INPUTS = {
    "outer_controller.py", "TEST-PROCEDURE.md", "OPERATOR-SETUP.md", "CLEANUP-AND-RECOVERY.md",
    "DEPLOYMENT-VERIFICATION.md", "run_v3_tests.py", "test_c4_1_1_v3_utilities.py",
    "tools/create_config.py", "tools/record_setup_object.py", "tools/capture_runtime.py",
    "CONFIGURATION-TEMPLATE.json", "tests/fixtures/config-template.json", "tests/fixtures/host-observations.json",
}
EXPECTED_TEST_IDS = (
    ["CFG{:02d}".format(i) for i in range(1, 21)]
    + ["JRN{:02d}".format(i) for i in range(1, 15)]
    + ["CAP{:02d}".format(i) for i in range(1, 17)]
    + ["PROC{:02d}".format(i) for i in range(1, 4)]
    + ["RUN{:02d}".format(i) for i in range(1, 10)]
)
START_LINE = re.compile(
    r"^test_(?P<id>[A-Z]+[0-9]+)_(?P<name>.*?) \((?P<case>[^)]+)\) \.\.\.(?:\s+(?P<outcome>.*))?$"
)


def validate_input_manifest(inventory, root, required_paths=None):
    """Check the complete declared dependency set and exact bytes before launch."""
    root = Path(root).resolve()
    required = set(REQUIRED_HASHED_INPUTS if required_paths is None else required_paths)
    hashes = inventory.get("hashes")
    if not isinstance(hashes, dict) or set(hashes) != required:
        raise ValueError("execution-input inventory is incomplete or contains unexpected paths")
    declared = inventory.get("execution_inputs")
    if not isinstance(declared, list):
        raise ValueError("execution-input list is missing")
    paths = {item.get("path") for item in declared if isinstance(item, dict)}
    if paths != required | {"TEST-INVENTORY.json"} or len(paths) != len(declared):
        raise ValueError("execution-input list does not match its required dependencies")
    self_entry = [item for item in declared if isinstance(item, dict)
                  and item.get("path") == "TEST-INVENTORY.json"]
    if (len(self_entry) != 1 or self_entry[0].get("identity_source") != "V3.3 package manifest"
            or self_entry[0].get("sha256") is not None):
        raise ValueError("inventory identity must be externally package-manifest bound")
    verified = {}
    for rel, expected in hashes.items():
        path = Path(rel)
        if path.is_absolute() or ".." in path.parts or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError("unsafe input path or malformed input hash: " + rel)
        target = root / path
        if target.is_symlink() or not target.is_file() or target.resolve() != target:
            raise ValueError("required execution input is missing or noncanonical: " + rel)
        if next(item for item in declared if item["path"] == rel).get("sha256") != expected:
            raise ValueError("inconsistent execution-input hash: " + rel)
        observed = sha(target)
        if observed != expected:
            raise ValueError("execution-input hash mismatch: " + rel)
        verified[rel] = observed
    return verified


def parse_unittest_events(text, expected_ids):
    """Parse unittest verbose start/completion records; ignore summary references."""
    expected = set(expected_ids)
    events = []
    current = None

    def close_event(outcome):
        nonlocal current
        current["outcome"] = outcome
        events.append(current)
        current = None

    def normalize(outcome):
        if outcome == "ok":
            return "PASS"
        if outcome == "FAIL":
            return "FAILURE"
        if outcome == "ERROR":
            return "ERROR"
        if outcome.startswith("skipped"):
            return "SKIP"
        if outcome == "expected failure":
            return "EXPECTED_FAILURE"
        if outcome == "unexpected success":
            return "UNEXPECTED_SUCCESS"
        return None

    unparsed_starts = []
    for line in text.splitlines():
        match = START_LINE.match(line)
        if match:
            if current is not None:
                close_event(None)
            current = {"id": match.group("id"), "name": match.group("name"),
                       "test_case": match.group("case"), "outcome": None}
            suffix = match.group("outcome")
            status = normalize(suffix) if suffix else None
            if status is not None:
                close_event(status)
            continue
        if line.startswith("test_") and " ..." in line:
            unparsed_starts.append(line)
            if current is not None:
                close_event(None)
            continue
        if current is not None:
            status = normalize(line.strip())
            if status is not None:
                close_event(status)
    if current is not None:
        close_event(None)

    starts = {}
    completions = {}
    outcomes = {}
    for event in events:
        starts[event["id"]] = starts.get(event["id"], 0) + 1
        if event["outcome"] is not None:
            completions[event["id"]] = completions.get(event["id"], 0) + 1
            outcomes[event["outcome"]] = outcomes.get(event["outcome"], 0) + 1
    return {
        "events": events,
        "started_events": len(events),
        "completed_events": sum(completions.values()),
        "start_counts": starts,
        "completion_counts": completions,
        "outcome_counts": outcomes,
        "missing_ids": sorted(expected - set(starts)),
        "unexpected_ids": sorted(set(starts) - expected),
        "duplicate_ids": sorted(test_id for test_id, count in starts.items() if count != 1),
        "incomplete_ids": sorted(event["id"] for event in events if event["outcome"] is None),
        "unparsed_starts": unparsed_starts,
    }


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def verify_inputs():
    if sys.executable != PYTHON or sha(PYTHON) != PY_HASH:
        raise ValueError("interpreter path/hash mismatch")
    version = subprocess.run([PYTHON, "--version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             timeout=3, check=True, env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C"})
    if version.stdout.decode().strip() != "Python 3.9.6":
        raise ValueError("interpreter version mismatch")
    inventory = json.loads((ROOT / "TEST-INVENTORY.json").read_text())
    if (inventory.get("qualification_id") != "C4.1.1-V3.3-UTILITIES-SYNTH-01"
            or inventory.get("test_module") != "test_c4_1_1_v3_utilities.py"
            or inventory.get("expected_test_count") != len(EXPECTED_TEST_IDS)
            or inventory.get("test_ids") != EXPECTED_TEST_IDS
            or len(set(inventory.get("test_ids", []))) != len(EXPECTED_TEST_IDS)):
        raise ValueError("test inventory identity or exact expected test set mismatch")
    validate_input_manifest(inventory, ROOT)
    return inventory


def write_all(fd, data):
    view = memoryview(data)
    while view:
        n = os.write(fd, view)
        if n <= 0:
            raise OSError("short test log write")
        view = view[n:]


def open_new(path):
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    os.fchmod(fd, 0o600)
    return fd


def fsync_directory(path):
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def acl_free(path):
    r = subprocess.run(["/bin/ls", "-lde", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=3, env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C"})
    return r.returncode == 0 and not any(x.lstrip().split(":",1)[0].isdigit()
                                         for x in r.stdout.decode("utf-8","replace").splitlines()[1:])


def attempt_token():
    token = os.environ.get("C4_SYNTH_ATTEMPT", "")
    if not re.fullmatch(r"C4ATTEMPT-[0-9a-f]{32}", token):
        raise ValueError("missing attempt identity")
    return token


def rows(timeout=3):
    r = subprocess.run(["/bin/ps", "-ww", "-axo", "pid=,ppid=,pgid=,uid=,lstart=,stat=,command="],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
                       env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C"})
    if r.returncode:
        raise ValueError("process inventory failed")
    out = []
    for line in r.stdout.decode("utf-8", "replace").splitlines():
        p = line.strip().split(None, 10)
        if len(p) != 11:
            raise ValueError("unparseable process row")
        out.append({"pid":int(p[0]),"ppid":int(p[1]),"pgid":int(p[2]),"uid":int(p[3]),
                    "start":" ".join(p[4:9]),"state":p[9],"cmd":p[10]})
    return out


def remaining(token):
    # Discovery only. Never signal an arbitrary row. Include zombies as unresolved.
    return [p for p in rows() if p["uid"] == os.geteuid()
            and (token in p["cmd"].split() or CHILD_MARKER in p["cmd"])]


def terminate_owned(proc, deadline, term_grace=2):
    """Only the calling process's still-owned direct Popen child is signalable."""
    if proc.poll() is not None:
        return True
    for sig, grace in ((signal.SIGTERM, term_grace), (signal.SIGKILL, 2)):
        if proc.poll() is not None:
            return True
        if time.monotonic() >= deadline:
            return False
        try:
            proc.send_signal(sig)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=max(0, min(grace, deadline-time.monotonic())))
            return True
        except subprocess.TimeoutExpired:
            pass
    return proc.poll() is not None


def interpreter_identity(argv):
    """Verify the one approved launcher and its observed macOS process image."""
    result = {"launcher_path": argv[0] if argv else None,
              "launcher_sha256": None, "effective_path": EFFECTIVE_PYTHON,
              "effective_sha256": None, "verified": False, "reason": None}
    if not argv or argv[0] != PYTHON:
        result["reason"] = "unexpected_interpreter_launcher"
        return result
    try:
        result["launcher_sha256"] = sha(PYTHON)
        if result["launcher_sha256"] != PY_HASH:
            result["reason"] = "approved_launcher_hash_mismatch"
            return result
        st = os.stat(EFFECTIVE_PYTHON)
        if (not stat.S_ISREG(st.st_mode) or not os.access(EFFECTIVE_PYTHON, os.X_OK)
                or os.path.realpath(EFFECTIVE_PYTHON) != EFFECTIVE_PYTHON):
            result["reason"] = "effective_interpreter_object_invalid"
            return result
        result["effective_sha256"] = sha(EFFECTIVE_PYTHON)
        if result["effective_sha256"] != EFFECTIVE_PYTHON_HASH:
            result["reason"] = "effective_interpreter_hash_mismatch"
            return result
    except OSError as exc:
        result["reason"] = "interpreter_identity_observation_failed:" + exc.__class__.__name__
        return result
    result["verified"] = True
    return result


def assess_child_identity(row, expected_pid, expected_ppid, expected_uid,
                          expected_pgid, argv, interpreter):
    """Return target-only predicate evidence; never accepts fuzzy command matches."""
    observed = None if row is None else {
        "pid": row.get("pid"), "ppid": row.get("ppid"), "uid": row.get("uid"),
        "pgid": row.get("pgid"), "start": row.get("start"),
        "command": row.get("cmd")}
    command = None if row is None else row.get("cmd")
    executable = command.split(" ", 1)[0] if command else None
    arguments = command[len(executable):].lstrip(" ") if executable else None
    expected_arguments = " ".join(argv[1:])
    predicates = {
        "target_pid_present": row is not None,
        "target_pid_row_unique": row is not None,
        "pid": row is not None and row.get("pid") == expected_pid,
        "ppid": row is not None and row.get("ppid") == expected_ppid,
        "uid": row is not None and row.get("uid") == expected_uid,
        "pgid": row is not None and row.get("pgid") == expected_pgid,
        "interpreter_identity": bool(interpreter.get("verified")),
        "executable_representation": executable == EFFECTIVE_PYTHON,
        "arguments": arguments == expected_arguments,
    }
    rejected = [name for name, passed in predicates.items() if not passed]
    return {
        "verified": not rejected,
        "rejection_reasons": rejected,
        "expected": {"pid": expected_pid, "ppid": expected_ppid,
                     "uid": expected_uid, "pgid": expected_pgid,
                     "launcher": argv[0] if argv else None,
                     "effective_executable": EFFECTIVE_PYTHON,
                     "arguments": expected_arguments},
        "observed": observed,
        "observed_executable": executable,
        "observed_arguments": arguments,
        "interpreter_identity": interpreter,
        "predicates": predicates,
    }


def supervise(argv, env, outpath, errpath, live_deadline, cleanup_deadline, cancelled, term_grace=2):
    """Bounded capture and owned-child cleanup. No process-group or discovered PID signals."""
    proc = None
    sel = selectors.DefaultSelector()
    fds = []
    counts = {"out":0,"err":0}
    timed = limited = False
    error = None
    reaped = False
    launch_identity = None
    identity_rejection = None
    interpreter = interpreter_identity(argv)
    if not interpreter["verified"]:
        error = "interpreter identity rejected: " + str(interpreter["reason"])
        return {"exit_status":None, "pid":None, "launch_identity":None,
                "identity_rejection":{"reason":interpreter["reason"],
                                      "interpreter_identity":interpreter},
                "reaped":False, "timed_out":False, "output_limited":False,
                "error":error, "stdout_bytes":0, "stderr_bytes":0}
    try:
        fds.append(open_new(outpath))
        fds.append(open_new(errpath))
        if not all(acl_free(p) for p in (outpath, errpath)):
            raise ValueError("transcript ACL validation failed")
        if cancelled() or time.monotonic() >= live_deadline:
            raise TimeoutError("cancelled before launch")
        proc = subprocess.Popen(argv, cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                close_fds=True, start_new_session=True)
        try:
            observed_rows = rows()
        except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
            identity_rejection = assess_child_identity(
                None, proc.pid, os.getpid(), os.geteuid(), proc.pid, argv, interpreter)
            if isinstance(exc, subprocess.TimeoutExpired):
                observation_error = "process_inventory_timeout"
            elif isinstance(exc, PermissionError):
                observation_error = "process_inventory_permission_denied"
            elif str(exc) == "process inventory failed":
                observation_error = "process_inventory_nonzero_exit"
            elif str(exc) == "unparseable process row":
                observation_error = "process_row_unparseable"
            elif isinstance(exc, ValueError):
                observation_error = "process_identity_field_parse_error"
            else:
                observation_error = "process_inventory_os_error"
            identity_rejection["process_observation_error"] = observation_error
            identity_rejection["rejection_reasons"].insert(0, "process_inventory_unavailable")
            raise ValueError("direct child identity rejected: process_inventory_unavailable")
        target_rows = [row for row in observed_rows if row["pid"] == proc.pid]
        identity_rejection = assess_child_identity(
            target_rows[0] if target_rows else None,
            proc.pid, os.getpid(), os.geteuid(), proc.pid, argv, interpreter)
        identity_rejection["target_pid_row_count"] = len(target_rows)
        if len(target_rows) != 1:
            identity_rejection["predicates"]["target_pid_row_unique"] = False
            identity_rejection["rejection_reasons"].append(
                "target_pid_row_missing" if not target_rows else "duplicate_target_pid_rows")
            identity_rejection["verified"] = False
        if identity_rejection["verified"]:
            launch_identity = identity_rejection
        else:
            raise ValueError("direct child identity rejected: " + ",".join(
                identity_rejection["rejection_reasons"]))
        sel.register(proc.stdout, selectors.EVENT_READ, ("out", fds[0]))
        sel.register(proc.stderr, selectors.EVENT_READ, ("err", fds[1]))
        while sel.get_map() or proc.poll() is None:
            if cancelled() or time.monotonic() >= live_deadline:
                timed = True
                break
            for key, _ in sel.select(min(.1, max(0, live_deadline-time.monotonic()))):
                data = os.read(key.fileobj.fileno(), 65536)
                if not data:
                    sel.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                name, fd = key.data
                retained = data[:LIMIT-counts[name]]
                write_all(fd, retained)
                counts[name] += len(retained)
                if len(retained) != len(data):
                    limited = True
                    break
            if limited:
                break
    except BaseException as exc:
        error = repr(exc)
    finally:
        if proc is not None:
            try:
                reaped = terminate_owned(proc, cleanup_deadline, term_grace)
            except BaseException as exc:
                error = repr(exc)
            for stream in (proc.stdout, proc.stderr):
                if stream and not stream.closed:
                    try:
                        stream.close()
                    except OSError as exc:
                        error = repr(exc)
        try:
            sel.close()
        except OSError as exc:
            error = repr(exc)
        for fd in fds:
            try:
                os.fsync(fd)
            except OSError as exc:
                error = repr(exc)
            finally:
                try:
                    os.close(fd)
                except OSError as exc:
                    error = repr(exc)
    if identity_rejection is not None:
        identity_rejection["child_termination"] = {
            "exit_status": None if proc is None else proc.returncode,
            "reaped": reaped,
        }
    return {"exit_status":None if proc is None else proc.returncode,
            "pid":None if proc is None else proc.pid, "launch_identity":launch_identity,
            "identity_rejection":identity_rejection, "interpreter_identity":interpreter,
            "reaped":reaped,
            "timed_out":timed,"output_limited":limited,"error":error,
            "stdout_bytes":counts["out"],"stderr_bytes":counts["err"]}


def main():
    cancelled = {"value": False}
    def on_cancel(signum, frame):
        cancelled["value"] = True
    signal.signal(signal.SIGTERM, on_cancel)
    signal.signal(signal.SIGINT, on_cancel)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGINT,signal.SIGTERM})
    if os.geteuid() == 0 or pwd.getpwuid(os.geteuid()).pw_name != "clamchop":
        raise ValueError("must run as non-root clamchop")
    root_st = os.lstat(str(ROOT))
    if (not os.path.isdir(str(ROOT)) or os.path.islink(str(ROOT)) or root_st.st_uid != os.geteuid()
            or stat.S_IMODE(root_st.st_mode) != 0o700 or os.path.realpath(str(ROOT)) != str(ROOT)
            or not acl_free(ROOT)):
        raise ValueError("test workspace must be canonical, private, owned and ACL-free")
    token = attempt_token()
    inventory_hash = sha(ROOT / "TEST-INVENTORY.json")
    if inventory_hash != os.environ.get("C4_INVENTORY_SHA256"):
        raise ValueError("inventory manifest identity mismatch")
    inventory = verify_inputs()
    outpath, errpath = ROOT / "test.stdout.log", ROOT / "test.stderr.log"
    env = {"HOME":"/Users/clamchop","PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C",
           "TMPDIR":"/private/tmp","C4_SYNTH_ATTEMPT":token}
    argv = [PYTHON, "-I", "-S", "-B", str(ROOT / "test_c4_1_1_v3_utilities.py"), token]
    start = time.monotonic()
    capture = supervise(argv, env, outpath, errpath, start+DEADLINE, start+DEADLINE+5,
                        lambda: cancelled["value"])
    survivors = remaining(token)
    timed = capture["timed_out"]
    limited = capture["output_limited"]
    counts = {"out":capture["stdout_bytes"],"err":capture["stderr_bytes"]}
    captured = outpath.read_text(errors="replace") + "\n" + errpath.read_text(errors="replace")
    event_result = parse_unittest_events(errpath.read_text(errors="replace"), inventory["test_ids"])
    summary = re.search(r"Ran ([0-9]+) tests? in [0-9.]+s", captured)
    starts_once = (not event_result["missing_ids"] and not event_result["unexpected_ids"]
                   and not event_result["duplicate_ids"] and not event_result["unparsed_starts"]
                   and len(inventory["test_ids"]) == inventory["expected_test_count"])
    completions_once = (event_result["started_events"] == inventory["expected_test_count"]
                        and event_result["completed_events"] == inventory["expected_test_count"]
                        and not event_result["incomplete_ids"]
                        and event_result["completion_counts"] == event_result["start_counts"])
    exact_inventory = (starts_once and completions_once
                       and summary is not None and int(summary.group(1)) == inventory["expected_test_count"])
    clean_unittest = ("\nOK\n" in captured and "skipped=" not in captured and "FAILED (" not in captured
                      and event_result["outcome_counts"].get("ERROR", 0) == 0
                      and event_result["outcome_counts"].get("FAILURE", 0) == 0
                      and event_result["outcome_counts"] == {"PASS": len(EXPECTED_TEST_IDS)}
                      and "ResourceWarning" not in captured)
    try:
        post_hashes = validate_input_manifest(inventory, ROOT)
        post_inputs_verified = sha(ROOT / "TEST-INVENTORY.json") == inventory_hash
        post_hash_error = None
    except (OSError, ValueError) as error:
        post_hashes = {}
        post_inputs_verified = False
        post_hash_error = str(error)
    result = {"qualification_id":inventory["qualification_id"],"expected_tests":inventory["expected_test_count"],
              "argv":argv,"exit_status":capture["exit_status"],"timed_out":timed,"output_limited":limited,
              "deadline_seconds":DEADLINE,"outer_deadline_seconds":OUTER_DEADLINE,
              "capture":capture,"attempt_token":token,"stdout_bytes":counts["out"],"stderr_bytes":counts["err"],
              "stdout_sha256":sha(outpath),"stderr_sha256":sha(errpath),"surviving_synthetic_children":survivors,
              "test_ids_exact_once":starts_once and completions_once,
              "test_event_accounting":event_result,
              "unittest_summary_count":int(summary.group(1)) if summary else None,
              "unittest_clean_summary":clean_unittest,
              "post_run_inputs_verified":post_inputs_verified,"post_run_input_hashes":post_hashes,
              "post_run_hash_error":post_hash_error,
              "elapsed_seconds":round(time.monotonic()-start,3)}
    result["disposition"] = "PASS-CANDIDATE" if (capture["exit_status"] == 0 and capture["reaped"] and not capture["error"] and not cancelled["value"] and not timed and not limited
                                                   and not survivors and exact_inventory and clean_unittest
                                                   and post_inputs_verified) else "INCOMPLETE"
    meta = ROOT / "test-execution.json"; fd = open_new(meta)
    try: write_all(fd,(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()); os.fsync(fd)
    finally: os.close(fd)
    fsync_directory(ROOT)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["disposition"] == "PASS-CANDIDATE" else 1


if __name__ == "__main__":
    try: raise SystemExit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print("utility test preparation refused/incomplete: " + str(error), file=sys.stderr)
        raise SystemExit(2)
