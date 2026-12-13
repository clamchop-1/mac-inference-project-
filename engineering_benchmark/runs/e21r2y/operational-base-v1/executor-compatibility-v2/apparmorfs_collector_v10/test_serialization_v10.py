import importlib.util
import hashlib
from pathlib import Path
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("v10_frames", HERE / "media" / "frames.py")
frames = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frames)
spec = importlib.util.spec_from_file_location("v10_collect", HERE / "media" / "collect.py")
collect = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collect)


class SerializationEvidenceTests(unittest.TestCase):
    def test_staged_media_manifest_matches_exact_member_bytes(self):
        manifest = HERE / "media" / "media.sha"
        expected = {"collect.py", "collector.py", "collect-and-shutdown.sh", "frames.py"}
        seen = set()
        for line in manifest.read_text(encoding="ascii").splitlines():
            digest, name = line.split()
            self.assertIn(name, expected)
            self.assertNotIn(name, seen)
            self.assertEqual(hashlib.sha256((HERE / "media" / name).read_bytes()).hexdigest(), digest)
            seen.add(name)
        self.assertEqual(seen, expected)

    def test_encode_failure_preserves_incomplete_fallback_for_host_rejection(self):
        from verify_capture_v10 import verify_v10
        report = {"schema": "apparmor-baseline-inventory-v3", "status": "OBSERVED",
                  "errors": [], "trees": {"before": {}, "after": {}},
                  "traversal_diagnostics": []}
        actual = frames.encode
        calls = {"count": 0}
        def fail_once(files):
            calls["count"] += 1
            if calls["count"] == 1:
                raise ValueError("simulated terminal framing failure")
            return actual(files)
        with mock.patch.object(frames, "encode", side_effect=fail_once):
            wire, status = collect.encode_observations(report, frames)
        self.assertEqual(status, 1)
        payload = frames.decode(wire)["compat/observations.json"]
        import json
        fallback = json.loads(payload)
        self.assertEqual(fallback["status"], "INCOMPLETE")
        self.assertEqual(fallback["diagnostic_disposition"], "DETAILS_UNAVAILABLE_AFTER_SERIALIZATION_FAILURE")
        result = verify_v10(wire)
        self.assertFalse(result["host_verification"]["qualification_eligible"])

    def test_repeated_encoder_failure_retains_no_false_success(self):
        report = {"schema": "apparmor-baseline-inventory-v3", "status": "OBSERVED"}
        with mock.patch.object(frames, "encode", side_effect=ValueError("encoder unavailable")):
            with self.assertRaisesRegex(ValueError, "encoder unavailable"):
                collect.encode_observations(report, frames)


if __name__ == "__main__":
    unittest.main(verbosity=2)
