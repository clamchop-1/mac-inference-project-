"""Append the reassessment outcome using guarded continuity snapshots."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT / "engineering_benchmark"))
from runner.continuity_snapshot_v1 import update_protected_and_manifest

state = Path("engineering_benchmark/STATE.md")
sessions = Path("engineering_benchmark/SESSIONS.md")
state_marker = "## C4.1.1 execution infrastructure reassessment — 2026-12-20"
session_marker = "## 2026-12-20 Pacific — C4.1.1 execution infrastructure reassessment"

state_entry = """

## C4.1.1 execution infrastructure reassessment — 2026-12-20

Read-only local source/evidence and macOS man-page review completed in `evidence/c4.1.1-execution-infrastructure-reassessment-20261220/ASSESSMENT.md`. Verified adapter preparation manifest (9 entries), Stage A review, updated preparation evidence manifest (4 entries), frozen V3.3 manifest (23 entries), approved C4 package manifest (28 entries), and C4 attempt-05 acceptance record. Stage A remains NOT ADMITTED. Its current hard alarm can terminate the watchdog while the harness remains, and source-derived ten-test serial duration is 72.25 seconds before harness overhead; a 110-second Stage A budget is proposed but not tested. Recommend one durable execution broker, no per-run watchdog chain. macOS launchd same-PGID cleanup does not cover V3.3 children started in separate sessions and does not provide the full deadline/cap contract. No execution or host changes occurred. Candidate C4-EL-20 and pre-submission checklist were updated under guarded continuity snapshots; both remain CANDIDATE. No VM, Windows Broker, or other currently qualified environment was established for bounded Qwen code execution. Existing qualification holds remain unchanged. Local persistence verified after update; independent backup/recovery remains NOT VERIFIED.
""".encode("utf-8")

session_entry = """

## 2026-12-20 Pacific — C4.1.1 execution infrastructure reassessment

Completed the focused local architecture assessment at `evidence/c4.1.1-execution-infrastructure-reassessment-20261220/ASSESSMENT.md`. Verified the specified adapter, review, evidence and frozen V3.3 identities and entries; noted no qualification launch or child execution. Stage A remains NOT ADMITTED. Calculated a source-only 72.25-second serial test ceiling and proposed 110 seconds including preflight, launch identity, cleanup, process/integrity checks and evidence reserve. Recommended one durable execution broker with OS-managed lifecycle, and documented macOS launchd process-group limitations for sessioned children. Added candidate C4-EL-20 and checklist gate with guarded snapshots; registry remains candidate-only. No code, host service, sandbox, VM or production change; no Qwen delegation; no authorization/hold changes. Tests: none (explicitly prohibited). Next safe action: source-correct and independently review the existing Stage A controller's cleanup-first deadline and process accounting before any separate authorization. Independent backup/recovery: NOT VERIFIED.
""".encode("utf-8")

for relative, marker, addition, snapshot_id in (
    (state, state_marker, state_entry, "c4-exec-architecture-state-20261220"),
    (sessions, session_marker, session_entry, "c4-exec-architecture-sessions-20261220"),
):
    path = PROJECT / relative
    before = path.read_bytes()
    if marker.encode("utf-8") in before:
        raise SystemExit("continuity marker already present: " + marker)
    update_protected_and_manifest(
        relative.as_posix(), before + addition, snapshot_id, project_root=PROJECT)
print("Updated STATE.md and SESSIONS.md after verified continuity snapshots.")
