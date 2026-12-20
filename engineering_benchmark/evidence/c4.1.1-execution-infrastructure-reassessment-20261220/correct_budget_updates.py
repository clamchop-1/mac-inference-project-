"""Correct the source-derived Stage A budget under guarded snapshots."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT / "engineering_benchmark"))
from runner.continuity_snapshot_v1 import update_protected_and_manifest

def replace_record(relative, old, new, snapshot):
    path = PROJECT / relative
    before = path.read_bytes()
    old_b, new_b = old.encode("utf-8"), new.encode("utf-8")
    if before.count(old_b) != 1:
        raise SystemExit("expected one old text occurrence in " + relative)
    update_protected_and_manifest(relative, before.replace(old_b, new_b), snapshot,
                                  project_root=PROJECT)

lesson = "engineering_benchmark/lessons/candidates/c4_engineering_submission_lessons_v1.md"
checklist = "engineering_benchmark/lessons/candidates/engineering_pre_submission_checklist_v1.md"
state = "engineering_benchmark/STATE.md"
sessions = "engineering_benchmark/SESSIONS.md"

replace_record(
    lesson,
    "Stage A source review directly demonstrated the default SIGALRM owner-loss defect and 32-second harness allocation versus a 72.25-second source-derived case sum. The 110-second proposed budget is arithmetic only. No Stage A execution or timeout behavior was measured.",
    "Stage A source review directly demonstrated the default SIGALRM owner-loss defect and 32-second harness allocation versus a 48-second source-derived test-call sum before framework overhead. Review also found AD07's absolute cleanup deadline can expire before its bounded process-identity query, leaving its fixed sleep child unreaped; this is a source path, not an observed leak. The 100-second proposed budget is arithmetic only. No Stage A execution or timeout behavior was measured.",
    "c4-exec-architecture-lesson-budget-correction-20261220")

replace_record(
    checklist,
    "C4-EL-20. Stage A review found default SIGALRM could kill the watchdog before its direct harness child; ten-test serial bound is source-derived at 72.25 s before framework overhead. Proposed 110 s budget is NOT EXECUTED.",
    "C4-EL-20. Stage A review found default SIGALRM could kill the watchdog before its direct harness child; source-derived case calls total 48 s before framework overhead, while AD07 can exhaust cleanup before its identity query. Proposed 100 s budget is NOT EXECUTED.",
    "c4-exec-architecture-checklist-budget-correction-20261220")

replace_record(
    state,
    "source-derived ten-test serial duration is 72.25 seconds before harness overhead; a 110-second Stage A budget is proposed but not tested.",
    "source-derived test calls total 48 seconds before harness overhead; AD07 can exhaust its cleanup deadline before the process-identity query. A 100-second Stage A budget is proposed but not tested.",
    "c4-exec-architecture-state-budget-correction-20261220")

replace_record(
    sessions,
    "Calculated a source-only 72.25-second serial test ceiling and proposed 110 seconds including preflight, launch identity, cleanup, process/integrity checks and evidence reserve.",
    "Calculated 48 seconds for source-bounded test calls before framework overhead, identified AD07's cleanup deadline/identity-query overlap, and proposed a 100-second envelope including preflight, launch identity, cleanup, process/integrity checks and evidence reserve.",
    "c4-exec-architecture-sessions-budget-correction-20261220")

registry_path = PROJECT / "engineering_benchmark/knowledge_store/registry.json"
registry = json.loads(registry_path.read_text(encoding="utf-8"))
records = {item["id"]: item for item in registry["records"]}
for record_id, path in (
    ("c4_engineering_submission_lessons_v1", PROJECT / lesson),
    ("engineering_pre_submission_checklist_v1", PROJECT / checklist),
):
    records[record_id]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
registry_bytes = (json.dumps(registry, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
update_protected_and_manifest(
    "engineering_benchmark/knowledge_store/registry.json", registry_bytes,
    "c4-exec-architecture-registry-budget-correction-20261220", project_root=PROJECT)
print("Corrected the source-derived budget in lesson, checklist and continuity records.")
