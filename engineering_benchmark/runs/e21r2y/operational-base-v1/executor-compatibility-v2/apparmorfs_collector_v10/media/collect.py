"""v4 AppArmor baseline collector entry point; no policy writes are performed."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

MEDIA = Path(__file__).resolve().parent


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, MEDIA / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_media():
    expected = {"collect.py", "collector.py", "collect-and-shutdown.sh", "frames.py"}
    for line in (MEDIA / "media.sha").read_text(encoding="ascii").splitlines():
        digest, name = line.split()
        if name not in expected:
            raise RuntimeError("unexpected media manifest member")
        content = (MEDIA / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            raise RuntimeError("capture media digest mismatch")
        expected.remove(name)
    if expected:
        raise RuntimeError("capture media manifest incomplete")
    mounted = subprocess.run(
        ["/usr/bin/findmnt", "-n", "-o", "FSTYPE,OPTIONS", "--target", "/mnt/execcompat"],
        capture_output=True, timeout=10, check=False,
        env={"PATH": "/usr/bin:/usr/sbin", "LANG": "C"})
    fields = mounted.stdout.decode("ascii", errors="strict").split()
    if (mounted.returncode or len(fields) != 2 or fields[0] != "iso9660" or
            "ro" not in fields[1].split(",")):
        raise RuntimeError("capture media is not a read-only ISO9660")


def verify_guest_boundary():
    if sys.platform != "linux" or os.geteuid() != 0:
        raise RuntimeError("requires Linux guest root")
    if set(os.listdir("/sys/class/net")) != {"lo"}:
        raise RuntimeError("guest network isolation mismatch")


def encode_observations(report, frames):
    payload = json.dumps(report, sort_keys=True, separators=(",", ":")).encode("utf-8")
    try:
        return frames.encode({"compat/observations.json": payload}), 0
    except Exception:
        fallback = {"schema": "apparmor-baseline-inventory-v3", "status": "INCOMPLETE",
            "trees": {"before": {}, "after": {}},
            "errors": [{"path": "transport", "error": "EVIDENCE_SERIALIZATION_FAILED"}],
            "traversal_diagnostics": [],
            "diagnostic_disposition": "DETAILS_UNAVAILABLE_AFTER_SERIALIZATION_FAILURE",
            "detail_sha256": hashlib.sha256(payload).hexdigest()}
        fallback_payload = json.dumps(fallback, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return frames.encode({"compat/observations.json": fallback_payload}), 1


def main():
    try:
        verify_guest_boundary()
        verify_media()
    except Exception as exc:
        sys.stderr.write(f"CAPTURE_INCOMPLETE={type(exc).__name__}:{exc}\n")
        return 1
    # Do not import any additional media code until the manifest and read-only
    # ISO mount have been validated.
    frames = load_module("frames")
    try:
        report = load_module("collector").inventory()
        status = 0 if report.get("status") == "OBSERVED" else 1
    except Exception as exc:
        report = {"schema": "apparmor-baseline-inventory-v3", "status": "INCOMPLETE",
                  "errors": [{"path": "collector", "error": f"{type(exc).__name__}:{exc}"}]}
        status = 1
    try:
        wire, encode_status = encode_observations(report, frames)
        status = max(status, encode_status)
    except Exception as exc:
        sys.stderr.write(f"EVIDENCE_SERIALIZATION_FAILED={type(exc).__name__}\n")
        return 1
    sys.stdout.buffer.write(wire)
    sys.stdout.buffer.flush()
    return status


if __name__ == "__main__":
    raise SystemExit(main())
