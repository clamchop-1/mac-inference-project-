"""Guarded candidate-knowledge update for C4-EL-20 and checklist."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT / "engineering_benchmark"))
from runner.continuity_snapshot_v1 import update_protected_and_manifest

LESSON = Path("engineering_benchmark/lessons/candidates/c4_engineering_submission_lessons_v1.md")
CHECKLIST = Path("engineering_benchmark/lessons/candidates/engineering_pre_submission_checklist_v1.md")
REGISTRY = Path("engineering_benchmark/knowledge_store/registry.json")

lesson_addition = b"""

| C4-EL-20 | A hard stop of a supervisor is not workload cleanup: the Stage A default-action alarm can kill the watchdog while its directly owned harness remains active, and a killed parent does not prove its separately sessioned children exited. Keep one lifecycle owner alive through cancellation, termination, reaping and evidence publication; calculate the complete serial worst-case suite budget including process-inventory/ACL helpers and closeout; avoid an indefinite chain of per-run watchdogs. Trusted fixed tests, bounded generated code and adversarial autonomous execution need different containment boundaries. | D+T+R: deterministic call-graph/process-launch and deadline-budget checks; targeted regressions for deadline cleanup, child/descendant accounting and cumulative serial bounds; agent review instruction naming the owner and trust class. | Stage A source review directly demonstrated the default SIGALRM owner-loss defect and 32-second harness allocation versus a 72.25-second source-derived case sum. The 110-second proposed budget is arithmetic only. No Stage A execution or timeout behavior was measured. Provenance: `evidence/c4.1.1-execution-infrastructure-reassessment-20261220/ASSESSMENT.md`, `evidence/c4.1.1-v3.3-diagnostic-adapter-preparation-20261220/STAGE-A-INDEPENDENT-REVIEW.md` (SHA-256 `113a11ba5b9da0167da969806d42980337837042cd588da40bb9a12e98cb722b`), preparation evidence manifest `c3a7b7282e461d0a7e62955da400c8b3cd6240536898a4930cc483d8be3345bb`, and C4 attempt-05 acceptance record SHA-256 `d38916eb9830033b6f689f402d6f9d39ef1ccceb6a2ea0740b2604665d16e974`. C4 attempt 05 verified only its fixed ordinary 21/21 PASS path; its timeout and descendant cleanup behavior remain source-reviewed/unverified. |
"""

checklist_addition = b"""
| Name one lifecycle owner for the full task, including expected timeout, cancellation, cleanup, reap and evidence publication. Distinguish hard termination of the supervisor from workload termination; enumerate all direct children, separate sessions/groups, and helpers. Sum serial source-derived worst cases, startup, process inspection, output drains, cleanup, hash checks and evidence writes before setting the harness and outer deadline. Do not solve missing ownership by nesting another per-run watchdog. Select the boundary for the workload trust class; classify unresolved or unattributed processes as INCOMPLETE. | Deterministic process/deadline budget table; targeted timeout/cancellation and surviving-child regressions; agent review of owner lifetime and trust-class boundary. | C4-EL-20. Stage A review found default SIGALRM could kill the watchdog before its direct harness child; ten-test serial bound is source-derived at 72.25 s before framework overhead. Proposed 110 s budget is NOT EXECUTED. |
"""

lesson_path = PROJECT / LESSON
lesson_bytes = lesson_path.read_bytes()
if b"C4-EL-20" in lesson_bytes:
    raise SystemExit("C4-EL-20 already exists; refusing duplicate update")
update_protected_and_manifest(
    LESSON.as_posix(), lesson_bytes + lesson_addition,
    "c4-exec-architecture-lesson-20261220", project_root=PROJECT)

checklist_path = PROJECT / CHECKLIST
checklist_bytes = checklist_path.read_bytes()
if b"C4-EL-20" in checklist_bytes:
    raise SystemExit("C4-EL-20 checklist gate already exists; refusing duplicate update")
update_protected_and_manifest(
    CHECKLIST.as_posix(), checklist_bytes + checklist_addition,
    "c4-exec-architecture-checklist-20261220", project_root=PROJECT)

registry_path = PROJECT / REGISTRY
registry = json.loads(registry_path.read_text(encoding="utf-8"))
records = {item["id"]: item for item in registry["records"]}
for record_id, path in (
    ("c4_engineering_submission_lessons_v1", LESSON),
    ("engineering_pre_submission_checklist_v1", CHECKLIST),
):
    item = records[record_id]
    item["sha256"] = hashlib.sha256((PROJECT / path).read_bytes()).hexdigest()
    item["lifecycle"] = "CANDIDATE"
    item["provenance"] += "; C4-EL-20 architecture reassessment, evidence/c4.1.1-execution-infrastructure-reassessment-20261220"
registry_bytes = (json.dumps(registry, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
update_protected_and_manifest(
    REGISTRY.as_posix(), registry_bytes,
    "c4-exec-architecture-registry-20261220", project_root=PROJECT)

print("Updated candidate lesson, checklist and registry under verified continuity snapshots.")
