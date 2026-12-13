import hashlib
import json
import os
import threading
from pathlib import Path
import pty
import sys
import tempfile
import termios
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
R2 = HERE.parent / "terminal-capture-v4" / "r2"
sys.path.insert(0, str(R2))
import launcher
import transport


class CaptureAdmissionHostIntegrationTests(unittest.TestCase):
    def test_raw_bytes_survive_terminal_presentation_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_fd, write_fd = os.pipe()
            raw = b"\nCAPTURE_PRIVATE_DONE_V4\nEXEC_EVIDENCE_V1 BEGIN fixture\n"
            os.write(write_fd, raw)
            os.close(write_fd)
            class BrokenConsole:
                def show(self, data):
                    raise OSError("simulated terminal presentation failure")
            source = os.fdopen(read_fd, "rb", buffering=0)
            state = {}
            transport.acquire(source, root, state, BrokenConsole(), threading.Event())
            source.close()
            self.assertTrue(state["armed"])
            self.assertEqual(state["error"], "OSError")
            self.assertEqual((root / "raw.bin").read_bytes(), raw.split(b"\nCAPTURE_PRIVATE_DONE_V4\n", 1)[1])

    def run_case(self, gate, fail_spool):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "capture-root"
            root.mkdir(mode=0o700)
            pin = hashlib.sha256(b"host-only capture admission fixture").hexdigest()
            auth = {"status": "AUTHORIZED", "use_limit": 1, "session_limit_seconds": 1800,
                    "shutdown_initiation_boundary_seconds": 1500, "preflight_sha256": pin}
            (root / "execution-authorization.json").write_text(json.dumps(auth, indent=2) + "\n")
            marker = Path(tmp) / "collector-executed.marker"
            argv = [sys.executable, "-B", str(HERE / "fixture_capture_child.py"), str(marker),
                    "gate" if gate else "no-gate"]
            master, slave = pty.openpty()
            backups = [os.dup(fd) for fd in range(3)]
            before = termios.tcgetattr(slave)
            try:
                for fd in range(3):
                    os.dup2(slave, fd)
                if fail_spool:
                    original = os.open
                    def reject_raw(path, *args, **kwargs):
                        if Path(path).name == "raw.bin":
                            raise OSError(28, "simulated durable spool failure")
                        return original(path, *args, **kwargs)
                    with mock.patch.object(transport.os, "open", side_effect=reject_raw):
                        session, result = launcher.launch(root, pin, argv, object(), shutdown_seconds=10)
                else:
                    session, result = launcher.launch(root, pin, argv, object(), shutdown_seconds=10)
            finally:
                for fd, backup in enumerate(backups):
                    os.dup2(backup, fd)
                    os.close(backup)
                self.assertEqual(termios.tcgetattr(slave), before)
                os.close(master)
                os.close(slave)
            summary = {"marker_exists": marker.is_file(),
                       "marker_text": marker.read_text() if marker.exists() else None,
                       "state": result["guest_evidence_capture"],
                       "status": result["status"],
                       "raw_exists": (session / "raw.bin").exists()}
            return summary

    def test_missing_gate_does_not_prevent_local_child_collection(self):
        result = self.run_case(gate=False, fail_spool=False)
        self.assertTrue(result["marker_exists"])
        self.assertEqual(result["marker_text"], "COLLECTOR_EXECUTED\n")
        state = result["state"]
        self.assertFalse(state["armed"])
        self.assertEqual(state["status"], "NO_BOUNDARY")
        self.assertEqual(state["received"], 0)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertFalse(result["raw_exists"])

    def test_gate_without_durable_spool_ack_still_allows_child_collection(self):
        result = self.run_case(gate=True, fail_spool=True)
        self.assertTrue(result["marker_exists"])
        state = result["state"]
        self.assertTrue(state["armed"])
        self.assertEqual(state.get("error"), "OSError")
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertFalse(result["raw_exists"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
