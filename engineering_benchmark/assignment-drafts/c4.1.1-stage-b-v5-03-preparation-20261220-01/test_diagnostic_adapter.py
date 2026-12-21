"""Ten source-prepared adapter regressions. Not executed in this preparation."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
PYTHON = "/Library/Developer/CommandLineTools/usr/bin/python3"
TOKEN = "C4ATTEMPT-33333333333333333333333333333333"
AD01_EVIDENCE = Path("/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/evidence/c4.1.1-v33-adapter-regressions-v5-03-20261220-attempt-01/ad01-result.json")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = load("adapter_test_runner", HERE / "run_v3_tests.py")
adapter = load("adapter_test_module", HERE / "diagnostic_adapter.py")
watchdog = load("adapter_test_watchdog", HERE / "hard_deadline_watchdog.py")


class DiagnosticAdapterTests(unittest.TestCase):
    def supervise(self, code, live=4.0, cleanup=4.0):
        temp = tempfile.TemporaryDirectory(prefix="c4-v33-adapter-test-")
        root = Path(temp.name)
        argv = [PYTHON, "-I", "-S", "-B", "-c", code, TOKEN]
        env = {"HOME": "/private/tmp", "PATH": "/usr/bin:/bin", "LANG": "C",
               "LC_ALL": "C", "TMPDIR": "/private/tmp"}
        start = time.monotonic()
        try:
            capture = runner.supervise(argv, env, root / "stdout", root / "stderr",
                                       start + live, start + live + cleanup,
                                       lambda: False, term_grace=0.5)
            capture["case_elapsed_seconds"] = round(time.monotonic() - start, 6)
        except BaseException:
            temp.cleanup()
            raise
        return temp, capture

    def drain(self, code):
        temp = tempfile.TemporaryDirectory(prefix="c4-v33-stream-test-")
        root = Path(temp.name)
        argv = [PYTHON, "-I", "-S", "-B", "-c", code, TOKEN]
        env = {"HOME": "/private/tmp", "PATH": "/usr/bin:/bin", "LANG": "C",
               "LC_ALL": "C", "TMPDIR": "/private/tmp"}
        out_fd = err_fd = None
        proc = None
        result = None
        try:
            out_fd = watchdog.open_new(root / "stdout")
            err_fd = watchdog.open_new(root / "stderr")
            proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, env=env, close_fds=True)
            result = watchdog.drain_streams(proc, out_fd, err_fd, time.monotonic() + 5)
            if result["termination_reason"]:
                cleanup = watchdog._terminate_owned(proc, time.monotonic() + 3)
                result["reaped"] = cleanup["reaped"]
            else:
                try:
                    proc.wait(timeout=3)
                    result["reaped"] = proc.poll() is not None
                except subprocess.TimeoutExpired:
                    result["termination_reason"] = "test_child_wait_timeout"
                    cleanup = watchdog._terminate_owned(proc, time.monotonic() + 3)
                    result["reaped"] = cleanup["reaped"]
            result["exit_status"] = proc.returncode
        finally:
            failed = sys.exc_info()[0] is not None
            if proc is not None and proc.poll() is None:
                watchdog._terminate_owned(proc, time.monotonic() + 3)
            if proc is not None:
                for stream in (proc.stdout, proc.stderr):
                    if not stream.closed:
                        stream.close()
            for fd in (out_fd, err_fd):
                if fd is not None:
                    os.fsync(fd)
                    os.close(fd)
            if failed:
                temp.cleanup()
        return temp, result

    def test_AD01_normal_completion(self):
        root = Path(tempfile.mkdtemp(prefix="ad01-fixture-", dir=str(AD01_EVIDENCE.parent)))
        ready = root / "ready"
        release = root / "release"
        start = time.monotonic()
        live_deadline = start + 4.0
        cleanup_deadline = start + 8.0
        # The argument remains a fixed test program. The private path is supplied
        # through the child environment, so the original exact argv predicate applies.
        loop = ("while not os.path.exists(b + '/release') and time.monotonic() < end:\n"
                " time.sleep(0.01)\n")
        code = ("import os,time; b=os.environ['C4_AD01_SYNC']; "
                "f=os.open(b+'/ready',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600); "
                "os.close(f); end=time.monotonic()+4.0; exec(" + repr(loop) + "); "
                "raise SystemExit(0 if os.path.exists(b+'/release') else 91)")
        argv = [PYTHON, "-I", "-S", "-B", "-c", code, TOKEN]
        env = {"HOME": "/private/tmp", "PATH": "/usr/bin:/bin", "LANG": "C",
               "LC_ALL": "C", "TMPDIR": "/private/tmp", "C4_AD01_SYNC": str(root)}
        sync = {"ready": "not_observed", "release": "not_attempted",
                "alive_before_observation": None, "alive_before_release": None,
                "observation_calls": 0, "observation_error": None,
                "timing_seconds": {}}
        original_rows = runner.rows
        result = None
        supervisor_exception = None
        published = False

        def observe_once(*args, **kwargs):
            sync["observation_calls"] += 1
            proc = None
            readiness_deadline = min(start + 0.75, live_deadline)
            try:
                frame = sys._getframe(1)
                if frame.f_code is not runner.supervise.__code__:
                    raise ValueError("AD01 observation caller changed")
                proc = frame.f_locals["proc"]
                while not ready.is_file() and time.monotonic() < readiness_deadline:
                    if proc.poll() is not None:
                        sync["ready"] = "child_exited_before_ready"
                        raise ValueError("AD01 child exited before readiness")
                    time.sleep(min(0.01, max(0.0, readiness_deadline - time.monotonic())))
                if not ready.is_file():
                    sync["ready"] = "deadline_expired"
                    raise TimeoutError("AD01 readiness deadline expired")
                sync["ready"] = "observed"
                sync["timing_seconds"]["ready"] = round(time.monotonic() - start, 6)
                sync["alive_before_observation"] = proc.poll() is None
                if not sync["alive_before_observation"]:
                    raise ValueError("AD01 child exited before identity observation")
                return original_rows(*args, **kwargs)
            except BaseException as exc:
                sync["observation_error"] = type(exc).__name__
                raise
            finally:
                sync["timing_seconds"]["observation_end"] = round(time.monotonic() - start, 6)
                sync["alive_before_release"] = proc.poll() is None if proc is not None else None
                release_deadline = start + 3.75
                try:
                    if time.monotonic() >= release_deadline:
                        raise TimeoutError("AD01 release deadline expired")
                    fd = os.open(str(release), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    os.close(fd)
                    if time.monotonic() >= release_deadline:
                        raise TimeoutError("AD01 release completed after deadline")
                    sync["release"] = "created"
                except BaseException as exc:
                    sync["release"] = type(exc).__name__
                finally:
                    sync["timing_seconds"]["release_end"] = round(time.monotonic() - start, 6)

        try:
            runner.rows = observe_once
            try:
                result = runner.supervise(argv, env, root / "stdout", root / "stderr",
                                          live_deadline, cleanup_deadline,
                                          lambda: False, term_grace=0.5)
            except BaseException as exc:
                supervisor_exception = type(exc).__name__
            finally:
                runner.rows = original_rows

            # Retain the target-only return before any assertion or fixture removal.
            identity = result.get("launch_identity") if result else None
            record = {"target_pid": result.get("pid") if result else None,
                      "launch_identity": identity,
                      "identity_rejection": result.get("identity_rejection") if result else None,
                      "interpreter_identity": result.get("interpreter_identity") if result else None,
                      "error": result.get("error") if result else None,
                      "supervisor_exception": supervisor_exception,
                      "readiness": sync["ready"], "release": sync["release"],
                      "alive_before_observation": sync["alive_before_observation"],
                      "alive_before_release": sync["alive_before_release"],
                      "observation_calls": sync["observation_calls"],
                      "observation_error": sync["observation_error"],
                      "exit_status": result.get("exit_status") if result else None,
                      "reaped": result.get("reaped") if result else None,
                      "timed_out": result.get("timed_out") if result else None,
                      "output_limited": result.get("output_limited") if result else None,
                      "stdout_bytes": result.get("stdout_bytes") if result else None,
                      "stderr_bytes": result.get("stderr_bytes") if result else None,
                      "timing_seconds": dict(sync["timing_seconds"],
                                             total_before_publication=round(time.monotonic() - start, 6)),
                      "final_reconciliation": {"direct_child_reaped": result.get("reaped") if result else None,
                                               "owner_final_observation": "required_pending",
                                               "independent_post_execution_inventory": "required_pending"}}
            if os.path.lexists(str(AD01_EVIDENCE)):
                raise FileExistsError("AD01 evidence destination must be fresh")
            payload = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode("utf-8")
            if len(payload) > 65536:
                raise ValueError("AD01 evidence cap exceeded")
            fd = os.open(str(AD01_EVIDENCE), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                with os.fdopen(fd, "wb") as output:
                    output.write(payload)
                    output.flush()
                    os.fsync(output.fileno())
            except BaseException:
                raise
            published = True
            detail = "AD01 target-only record: " + str(AD01_EVIDENCE)
            self.assertIsNone(supervisor_exception, detail)
            self.assertIsNotNone(result, detail)
            self.assertEqual(sync["observation_calls"], 1, detail)
            self.assertIsNone(sync["observation_error"], detail)
            self.assertEqual(sync["ready"], "observed", detail)
            self.assertEqual(sync["release"], "created", detail)
            self.assertTrue(sync["alive_before_observation"], detail)
            self.assertTrue(sync["alive_before_release"], detail)
            self.assertIsInstance(identity, dict, detail)
            self.assertTrue(identity.get("verified") is True, detail)
            self.assertIsNone(result.get("error"), detail)
            self.assertEqual(result.get("exit_status"), 0, detail)
            self.assertTrue(result.get("reaped") is True, detail)
            self.assertFalse(result.get("timed_out"), detail)
            self.assertFalse(result.get("output_limited"), detail)
        finally:
            runner.rows = original_rows
            if published:
                prior_exception = sys.exc_info()[0]
                try:
                    shutil.rmtree(str(root))
                except OSError:
                    if prior_exception is None:
                        raise
        self.assertLessEqual(time.monotonic() - start, 8.5,
                             "AD01 evidence and cleanup exceeded the fixed case allowance")

    def test_AD02_nonzero_exit_preserved(self):
        temp, result = self.supervise("raise SystemExit(7)")
        try:
            self.assertEqual(result["exit_status"], 7)
            self.assertTrue(result["reaped"])
        finally:
            temp.cleanup()

    def test_AD03_top_level_watchdog_lifecycle_cancels_and_publishes(self):
        result_path = HERE / "outer.adapter-lifecycle-probe-result.json"
        self.assertFalse(result_path.exists(), "probe result destination must be fresh")
        inputs_pin = os.environ.get("C4_EXECUTION_INPUTS_SHA256", "")
        self.assertRegex(inputs_pin, r"^[0-9a-f]{64}$")
        env = {"HOME": "/private/tmp", "PATH": "/usr/bin:/bin", "LANG": "C",
               "LC_ALL": "C", "TMPDIR": "/private/tmp",
               "C4_VALIDATION_PHASE": "adapter-lifecycle-regression",
               "C4_EXECUTION_INPUTS_SHA256": inputs_pin}
        argv = [PYTHON, "-I", "-S", "-B", str(HERE / "hard_deadline_watchdog.py")]
        started = time.monotonic()
        proc = subprocess.Popen(argv, cwd=str(HERE), env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                close_fds=True)
        result = None
        process_cleanup_verified = False
        try:
            try:
                stdout, stderr = proc.communicate(timeout=18.5)
            except subprocess.TimeoutExpired:
                if proc.poll() is None:
                    proc.send_signal(signal.SIGTERM)
                    try:
                        proc.wait(timeout=0.5)
                    except subprocess.TimeoutExpired:
                        if proc.poll() is None:
                            proc.send_signal(signal.SIGKILL)
                            proc.wait(timeout=2.0)
                stdout, stderr = proc.communicate(timeout=1.0)
                self.fail("top-level watchdog missed its 18.5-second regression-case bound")
            self.assertEqual(proc.returncode, 0, "watchdog hard cutoff or incomplete result")
            self.assertEqual(stderr, b"")
            self.assertEqual(stdout, b"")
            self.assertLess(time.monotonic() - started, 18.0)
            self.assertTrue(result_path.is_file() and not result_path.is_symlink())
            result = json.loads(result_path.read_text(encoding="utf-8"))
            self.assertEqual(result["phase"], "adapter-lifecycle-regression")
            self.assertEqual(result["classification"], "LIFECYCLE_REGRESSION_PROBE_COMPLETE")
            self.assertTrue(result["launch_parent_identity"]["verified"])
            self.assertTrue(result["launch_parent_identity"]["command_representation_verified"])
            self.assertTrue(result["launch_parent_identity"]["relationship_verified"])
            self.assertEqual(result["workload_disposition"],
                             "INCOMPLETE_EXPECTED_OPERATIONAL_DEADLINE")
            self.assertEqual(result["hard_deadline_seconds"], 19.5)
            self.assertEqual(result["lifecycle_probe_deadline_allocation_seconds"][
                "operational_deadline"], 8.0)
            self.assertEqual(result["lifecycle_probe_deadline_allocation_seconds"][
                "independent_hard_cutoff"], 19.5)
            self.assertEqual(result["stage"], "evidence_publication")
            self.assertLessEqual(result["elapsed_seconds"], 16.5)
            self.assertEqual(result["failure"], None)
            capture = result["capture"]
            self.assertEqual(capture["termination_reason"], "adapter_deadline")
            self.assertTrue(capture["child_alive_at_deadline"])
            self.assertLessEqual(capture["owned_child_launch_offset_seconds"], 7.0)
            self.assertGreater(capture["owned_child_launch_offset_seconds"] + 10.0,
                               capture["operational_deadline_offset_seconds"])
            self.assertTrue(capture["identity"]["verified"])
            self.assertEqual(capture["identity"]["target_pid_row_count"], 1)
            self.assertEqual(capture["identity"]["rejection_reasons"], [])
            identity = capture["identity"]
            observed = identity["observed"]
            expected = identity["expected"]
            self.assertEqual(observed["pid"], expected["pid"])
            self.assertEqual(observed["ppid"], expected["ppid"])
            self.assertEqual(observed["uid"], expected["uid"])
            self.assertEqual(observed["pgid"], expected["pgid"])
            self.assertEqual(identity["observed_executable"], watchdog.EFFECTIVE)
            self.assertEqual(identity["observed_arguments"], expected["arguments"])
            self.assertEqual(observed["command"],
                             watchdog.EFFECTIVE + " " + expected["arguments"])
            self.assertTrue(identity["interpreter_identity"]["verified"])
            self.assertTrue(identity["predicates"])
            self.assertTrue(all(identity["predicates"].values()))
            self.assertTrue(capture["reaped"])
            self.assertIn(capture["exit_status"], (-signal.SIGTERM, -signal.SIGKILL))
            self.assertIn("SIGTERM", capture["termination_signals"])
            self.assertLessEqual(capture["stdout_bytes"], 2097152)
            self.assertLessEqual(capture["stderr_bytes"], 2097152)
            self.assertTrue(result["post_inputs_verified"])
            self.assertTrue(result["post_v33_manifest_verified"])
            self.assertEqual(result["pre_execution_input_hashes"],
                             result["post_execution_input_hashes"])
            self.assertEqual(result["pre_v33_entry_hashes"], result["post_v33_entry_hashes"])
            self.assertEqual(result["process_observations"][-1]["stage"], "initial")
            self.assertEqual(result["process_observations"][-1]["rows"], [])
            post_rows = runner.rows(timeout=3)
            launch_parent = result["launch_parent_identity"]
            launch_parent_rows = [row for row in post_rows
                                  if row["pid"] == launch_parent["pid"]]
            owner_rows = [row for row in post_rows
                          if row["pid"] == result["outer_stage_a_lifecycle_owner_pid"]]
            self.assertEqual(len(launch_parent_rows), 1)
            self.assertEqual(len(owner_rows), 1)
            self.assertEqual(owner_rows[0]["ppid"], launch_parent["pid"])
            self.assertEqual(launch_parent_rows[0]["uid"], os.geteuid())
            self.assertEqual(launch_parent_rows[0]["uid"], launch_parent["uid"])
            self.assertEqual(launch_parent_rows[0]["pgid"], launch_parent["pgid"])
            self.assertEqual(launch_parent_rows[0]["start"], launch_parent["start"])
            self.assertEqual(launch_parent_rows[0]["cmd"],
                             watchdog.expected_stage_a_parent_command(inputs_pin))
            self.assertEqual([row for row in post_rows
                              if row["uid"] == os.geteuid()
                              and watchdog.LIFECYCLE_CHILD_TOKEN in row["cmd"].split()], [])
            process_cleanup_verified = True
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGTERM)
                try:
                    proc.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    if proc.poll() is None:
                        proc.send_signal(signal.SIGKILL)
                        proc.wait(timeout=2.0)
            for stream in (proc.stdout, proc.stderr):
                if stream is not None and not stream.closed:
                    stream.close()
            if not process_cleanup_verified:
                # The only signal target is this directly owned watchdog Popen.
                # Discovery never authorizes signaling the fixed child.
                survivors = runner.remaining(watchdog.LIFECYCLE_CHILD_TOKEN)
                if survivors:
                    child_exit_ceiling = started + 18.0
                    remaining_time = child_exit_ceiling - time.monotonic()
                    if remaining_time > 0:
                        time.sleep(remaining_time)
                        survivors = runner.remaining(watchdog.LIFECYCLE_CHILD_TOKEN)
                if survivors:
                    raise RuntimeError("exceptional path left a fixed lifecycle child unresolved")

    def test_AD04_stdout_cap(self):
        temp, result = self.drain("import os; os.write(1,b'x'*(2097152+1))")
        try:
            self.assertEqual(result["output_limit_stream"], "stdout")
            self.assertLessEqual(result["stdout_bytes"], 2097152)
            self.assertTrue(result["reaped"])
        finally:
            temp.cleanup()

    def test_AD05_stderr_cap(self):
        temp, result = self.drain("import os; os.write(2,b'x'*(2097152+1))")
        try:
            self.assertEqual(result["output_limit_stream"], "stderr")
            self.assertLessEqual(result["stderr_bytes"], 2097152)
            self.assertTrue(result["reaped"])
        finally:
            temp.cleanup()

    def test_AD06_concurrent_stream_capture(self):
        code = "import os; [ (os.write(1,b'o'*4096),os.write(2,b'e'*4096)) for _ in range(16) ]"
        temp, result = self.drain(code)
        try:
            self.assertEqual(result["exit_status"], 0)
            self.assertEqual(result["stdout_bytes"], 65536)
            self.assertEqual(result["stderr_bytes"], 65536)
        finally:
            temp.cleanup()

    def test_AD07_owned_child_termination_and_reaping(self):
        temp, result = self.supervise("import time; time.sleep(10)", live=9.5, cleanup=3.5)
        try:
            self.assertTrue(result["timed_out"])
            self.assertTrue(result["reaped"])
            self.assertIn(result["exit_status"], (-signal.SIGTERM, -signal.SIGKILL))
            self.assertLess(result["case_elapsed_seconds"], 13.0)
        finally:
            temp.cleanup()

    def test_AD08_ambiguous_descendant_is_incomplete_without_signaling(self):
        rows = [{"pid": 98765, "cmd": "/usr/bin/python " + TOKEN}]
        before = json.dumps(rows, sort_keys=True)
        self.assertTrue(adapter.attempt_process_row(rows[0]))
        self.assertEqual(adapter.classify_remaining_processes(rows), "INCOMPLETE")
        self.assertEqual(json.dumps(rows, sort_keys=True), before)

    def test_AD09_missing_or_incomplete_result_is_rejected(self):
        self.assertFalse(adapter.adapter_result_complete(None))
        self.assertFalse(adapter.adapter_result_complete({"classification": "INCOMPLETE"}))
        complete = {"classification": "ADAPTER_EXECUTION_COMPLETE_PENDING_INDEPENDENT_RECONCILIATION",
                    "diagnostic_disposition": "PENDING_INDEPENDENT_RECONCILIATION",
                    "diagnostic_json_preserved": True,
                    "diagnostic_original_classification": "SOURCE_DIAGNOSTIC_CANDIDATE_NOT_EXECUTED",
                    "diagnostic_child_launches": 2, "failures": []}
        self.assertTrue(adapter.adapter_result_complete(complete))

    def test_AD10_unauthorized_invocation_change_rejected(self):
        self.assertTrue(adapter.invocation_allowed([
            PYTHON, "-I", "-S", "-B", str(adapter.WORK / "diagnostics/probe_supervisor_identity.py")]))
        self.assertFalse(adapter.invocation_allowed([PYTHON, "-c", "pass"]))
        self.assertFalse(adapter.invocation_allowed([
            PYTHON, "-I", "-S", "-B", str(adapter.WORK / "other.py")]))

        inventory_pin = "a" * 64
        expected_command = watchdog.expected_stage_a_parent_command(inventory_pin)
        self.assertTrue(watchdog._attempt_process_row(
            {"cmd": "/bin/zsh -f -c " + watchdog.STATUS_REGRESSION_TOKEN}, runner))
        self.assertTrue(expected_command.startswith("/bin/zsh -lc "))
        self.assertIn("controller_rc=$?", expected_command)
        self.assertIn("set -o noclobber", expected_command)
        self.assertIn('exit "$controller_rc"', expected_command)
        self.assertIn("else exit 125; fi", expected_command)
        self.assertNotIn("status=$?", expected_command)

        relation_pid = 8101
        parent_pid = 8100
        parent = {"pid": parent_pid, "ppid": 7000, "pgid": 8100, "uid": 501,
                  "start": "Sun Dec 20 06:00:00 2026", "state": "S",
                  "cmd": expected_command}
        relation = {"pid": relation_pid, "ppid": parent_pid, "pgid": 8100,
                    "uid": 501, "start": "Sun Dec 20 06:00:01 2026", "state": "S",
                    "cmd": watchdog.EFFECTIVE + " -I -S -B " + str(watchdog.REGRESSION_WORK / "hard_deadline_watchdog.py")}
        parent_identity = watchdog.assess_expected_launch_parent(
            [parent, relation], relation_pid, parent_pid, 501, 8100, expected_command)
        ancestors = {parent_pid: parent_identity, relation_pid: relation}
        self.assertEqual(watchdog.attempt_conflicts(
            [parent, relation], ancestors, runner, {parent_pid, relation_pid}), [])

        unrelated = dict(parent)
        unrelated.update({"pid": 8102, "ppid": 7001, "pgid": 8102})
        conflicts = watchdog.attempt_conflicts(
            [parent, relation, unrelated], ancestors, runner, {parent_pid, relation_pid})
        self.assertEqual([row["pid"] for row in conflicts], [8102])
        self.assertIn("hard_deadline_watchdog.py", conflicts[0]["cmd"])

        wrong_uid = dict(parent)
        wrong_uid["uid"] = 502
        with self.assertRaisesRegex(ValueError, "launch_parent_uid_mismatch"):
            watchdog.assess_expected_launch_parent(
                [wrong_uid, relation], relation_pid, parent_pid, 501, 8100, expected_command)
        wrong_pgid = dict(parent)
        wrong_pgid["pgid"] = 8103
        with self.assertRaisesRegex(ValueError, "launch_parent_pgid_mismatch"):
            watchdog.assess_expected_launch_parent(
                [wrong_pgid, relation], relation_pid, parent_pid, 501, 8100, expected_command)
        wrong_relation = dict(relation)
        wrong_relation["ppid"] = 7002
        with self.assertRaisesRegex(ValueError, "launch_parent_ppid_mismatch"):
            watchdog.assess_expected_launch_parent(
                [parent, wrong_relation], relation_pid, parent_pid, 501, 8100, expected_command)
        wrong_command = dict(parent)
        wrong_command["cmd"] += " extra"
        with self.assertRaisesRegex(ValueError, "launch_parent_invocation_mismatch"):
            watchdog.assess_expected_launch_parent(
                [wrong_command, relation], relation_pid, parent_pid, 501, 8100, expected_command)
        with self.assertRaisesRegex(ValueError, "verified_ancestor_identity_changed"):
            watchdog.attempt_conflicts(
                [wrong_uid, relation], ancestors, runner, {parent_pid, relation_pid})

        missing_start = dict(parent)
        missing_start["start"] = ""
        with self.assertRaisesRegex(ValueError, "launch_parent_start_or_state_unverified"):
            watchdog.assess_expected_launch_parent(
                [missing_start, relation], relation_pid, parent_pid, 501, 8100,
                expected_command)

        temp = tempfile.TemporaryDirectory(prefix="c4-v33-zsh-status-")
        root = Path(temp.name)
        success_path = root / "controller-success.status"
        nonzero_path = root / "controller-nonzero.status"
        blocked_path = root / "controller-publication-failure.status"

        def run_status_case(controller_builtin, status_path):
            payload = (": " + watchdog.STATUS_REGRESSION_TOKEN
                       + "; set +e; set -o noclobber; " + controller_builtin
                       + watchdog.stage_a_status_suffix(status_path))
            proc = subprocess.Popen(["/bin/zsh", "-f", "-c", payload], cwd=str(root),
                                    env={"HOME": str(root), "PATH": "/usr/bin:/bin",
                                         "LANG": "C", "LC_ALL": "C", "TMPDIR": "/private/tmp"},
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, close_fds=True)
            try:
                stdout, stderr = proc.communicate(timeout=0.5)
            except subprocess.TimeoutExpired:
                if proc.poll() is None:
                    proc.send_signal(signal.SIGTERM)
                try:
                    proc.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    if proc.poll() is None:
                        proc.send_signal(signal.SIGKILL)
                    try:
                        proc.wait(timeout=0.1)
                    except subprocess.TimeoutExpired:
                        pass
                if proc.poll() is None:
                    for stream in (proc.stdout, proc.stderr):
                        if stream is not None and not stream.closed:
                            stream.close()
                    raise RuntimeError("fixed zsh status child remained unreaped after KILL")
                try:
                    stdout, stderr = proc.communicate(timeout=0.1)
                except subprocess.TimeoutExpired:
                    for stream in (proc.stdout, proc.stderr):
                        if stream is not None and not stream.closed:
                            stream.close()
                    raise RuntimeError("fixed zsh status child pipes did not close")
                self.fail("fixed zsh status regression exceeded its bound")
            finally:
                if proc.poll() is not None:
                    for stream in (proc.stdout, proc.stderr):
                        if stream is not None and not stream.closed:
                            stream.close()
            self.assertLessEqual(len(stdout), 1024)
            self.assertLessEqual(len(stderr), 1024)
            self.assertIsNotNone(proc.returncode)
            return proc.returncode

        try:
            blocked_path.write_text("preserve", encoding="ascii")
            self.assertEqual(run_status_case("true", success_path), 0)
            self.assertEqual(success_path.read_text(encoding="ascii"), "0")
            self.assertEqual(run_status_case("false", nonzero_path), 1)
            self.assertEqual(nonzero_path.read_text(encoding="ascii"), "1")
            self.assertEqual(run_status_case("true", blocked_path), 125)
            self.assertEqual(blocked_path.read_text(encoding="ascii"), "preserve")
        finally:
            temp.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)
