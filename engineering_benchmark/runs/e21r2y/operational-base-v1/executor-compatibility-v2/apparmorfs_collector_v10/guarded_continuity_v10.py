"""Guarded knowledge and continuity closeout for the v10 diagnostic cycle."""
import hashlib
import json
from pathlib import Path

from runner.continuity_snapshot_v1 import update_protected_and_manifest

ROOT = Path(__file__).resolve().parents[6]
LESSON = "engineering_benchmark/lessons/candidates/e21r2y_fail_closed_evidence_verifier_v1.md"
REGISTRY = "engineering_benchmark/knowledge_store/registry.json"
STATE = "engineering_benchmark/STATE.md"
SESSIONS = "engineering_benchmark/SESSIONS.md"


def guarded(relative, data, label):
    return update_protected_and_manifest(relative, data, "apparmorfs-v10-" + label,
        project_root=ROOT)


def main():
    lesson_path = ROOT / LESSON
    lesson = lesson_path.read_bytes().decode("utf-8")
    if "## Additional lesson: gate collection on durable evidence admission" not in lesson:
        lesson += """

## Additional lesson: gate collection on durable evidence admission

The v10 macOS host integration tests show that r2 recognizes a one-way guest
gate only after the guest child is already running. The child can also continue
when raw spool creation fails after the gate. An incomplete lifecycle result
does not prove that collection never executed. A safe protocol needs a durable
host spool acknowledgment before the guest is permitted to invoke the collector.
Terminal presentation is separate from persistence: captured raw bytes must be
written and synchronized before presentation, and presentation failure must not
discard the durable prefix. Because qualified r2 was preserved unchanged, this
protocol gap remains a package qualification blocker. No VM was used to reach
this conclusion.

Provenance: AppArmorfs v10 host subprocess/PTY integration tests and independent
review. This lesson remains CANDIDATE and does not approve capture admission.
"""
        guarded(LESSON, lesson.encode(), "candidate-lesson")

    registry = json.loads((ROOT / REGISTRY).read_text(encoding="utf-8"))
    candidate = next(row for row in registry["records"]
                     if row.get("id") == "e21r2y_fail_closed_evidence_verifier_v1")
    candidate["sha256"] = hashlib.sha256((ROOT / LESSON).read_bytes()).hexdigest()
    if "v10 independent approval" not in candidate.get("provenance", ""):
        candidate["provenance"] += "; v10 independent approval of corrected diagnostic/verifier code; package qualification HOLD for r2 admission gap"
    candidate["readiness"] = "CANDIDATE; v10 diagnostic/verifier code approved for reviewed findings; package qualification held because r2 permits unarmed collection"
    if candidate.get("readiness") != "CANDIDATE; v10 diagnostic/verifier code approved for reviewed findings; package qualification held because r2 permits unarmed collection":
        candidate["readiness"] = "CANDIDATE; v10 diagnostic/verifier code approved for reviewed findings; package qualification held because r2 permits unarmed collection"
    current_registry = (json.dumps(registry, indent=2, sort_keys=True) + "\n").encode()
    if (ROOT / REGISTRY).read_bytes() != current_registry:
        guarded(REGISTRY, current_registry, "candidate-registry-v2")

    state_path = ROOT / STATE
    state = state_path.read_bytes().decode("utf-8")
    if "## AppArmorfs v10 diagnostic successor" not in state:
        state += """

## AppArmorfs v10 diagnostic successor — 2026-12-12

Created a separately versioned v10 collector and verifier while preserving the
v9 iteration 6 ISO (`41d1faa0be834f3ea7690cf33c2ebdc031bb248dfd18502260f91b70ca679968`),
v4 r2 transport, accepted v8 verifier, and prior evidence. Corrected recursive
identity diagnostics and verifier binding received independent code approval.
Final v10 tests passed collector 25, verifier 19, host admission/persistence 3,
serialization 2, and unchanged v8/v9 regressions 58; attempts are listed in
`apparmorfs_collector_v10/test-history.md`. These are simulated Linux filesystem
cases plus actual local macOS host subprocess/PTY integration; they establish
no Linux ARM64 compatibility.

The actual r2 host integration proves a child can execute without the capture
gate and can continue after raw spool creation fails. Lifecycle marks the run
incomplete but does not prevent unarmed collection. Since r2 must remain
unchanged, package qualification is HOLD. No v10 ISO, fresh clone, authorization
request, authorization record, or VM launch was produced. The v9 ISO remains
preserved. Independent review approves corrected diagnostic/verifier code but
holds package qualification on admission. Candidate lesson remains CANDIDATE;
all platform security holds remain. Independent backup remains unverified.
"""
        guarded(STATE, state.encode(), "state")
    elif "Final staged-media manifest check" not in state:
        state += "\n\nFinal staged-media manifest check passed in serialization attempt `f57af4b0-0599-42fc-bc60-0b0d5efda415` (3 tests, exit 0). The test-history record retains earlier attempt counts and their exact snapshots.\n"
        guarded(STATE, state.encode(), "state-media-check")
    elif "Recursive identity gate matrix" not in state:
        state += "\n\nRecursive identity gate matrix passed in collector attempt `466a3be4-b0dd-4205-bc70-8fc902006259` (27 tests, exit 0); it injects failures across directory traversal, entry opening, descriptor checks, file reads, and final identity checks, then validates structured diagnostics.\n"
        guarded(STATE, state.encode(), "state-recursive-matrix")
    elif "directory entry close failure" not in state:
        state += "\n\nThe recursive gate matrix was expanded to include a directory entry close failure and passed again (27 tests, exit 0, attempt `02d9c45f-6ad1-49a5-b309-a230a1add729`).\n"
        guarded(STATE, state.encode(), "state-close-failure")

    sessions_path = ROOT / SESSIONS
    sessions = sessions_path.read_bytes().decode("utf-8")
    if "## 2026-12-12 AppArmorfs v10 diagnostic coverage and admission review" not in sessions:
        sessions += """

## 2026-12-12 AppArmorfs v10 diagnostic coverage and admission review

Completed the authorized v10 successor cycle. The v9 generic directory identity
failure was reproduced; recursive collector diagnostics now retain bounded
operation, predicate, identity, syscall/errno, phase, path-safety, and byte-count
evidence. The v10 host verifier binds compared filesystem/object identity values
to those records and rejects incomplete evidence for qualification. Independent
review approved the corrected diagnostic/verifier implementation after fixing
predicate binding, unavailable directory root identity fields, and file drift
comparison handling.

Final regressions: collector 25 (exit 0, attempt
`6ad1caa1-a4f5-4f08-9351-014e304eb911`), verifier 19 (exit 0,
`2c05b354-920f-47ce-b5c1-96ab8f082dee`), actual macOS host subprocess/PTY
admission and persistence 3 (exit 0, `7171661d-1f04-4a19-8a2b-63036819d022`),
serialization 2 (exit 0, `11941beb-be76-41a5-aa9c-2c4be2ceed9d`), unchanged v8/v9
regressions 58 (exit 0, `6bacaeac-f1bd-4ed4-a8fb-1a10c5500ea6`). The host tests
prove r2 can run the child without a gate and after raw spool creation failure;
terminal presentation failure preserves the raw durable prefix. Therefore
admission is not safe. r2 remains unchanged and package qualification is HOLD.
No v10 ISO, fresh clone, authorization request, authorization, or VM launch.
All findings and failed attempts remain in `apparmorfs_collector_v10/` and the
shared test-attempt evidence root. Candidate lesson was extended without
promotion. Knowledge manifest and registry integrity were checked; independent
backup remains unverified.
"""
        guarded(SESSIONS, sessions.encode(), "sessions")
    elif "Serialization and media manifest regression was subsequently expanded" not in sessions:
        sessions += "\n\nSerialization and media manifest regression was subsequently expanded to three tests and passed (exit 0, attempt `f57af4b0-0599-42fc-bc60-0b0d5efda415`). This supersedes the earlier two-test count above.\n"
        guarded(SESSIONS, sessions.encode(), "sessions-media-check")
    elif "Recursive identity matrix expansion" not in sessions:
        sessions += "\n\nRecursive identity matrix expansion passed 27 tests, exit 0 (attempt `466a3be4-b0dd-4205-bc70-8fc902006259`), superseding the earlier 25-test collector count. The expanded test matrix covers injected recursive directory and file gates and validates retained diagnostics with the host verifier.\n"
        guarded(SESSIONS, sessions.encode(), "sessions-recursive-matrix")
    elif "directory entry close failure path was included" not in sessions:
        sessions += "\n\nAfter independent QA noted the directory entry close failure path, it was added to the injected matrix. The 27-test collector suite passed again, exit 0, attempt `02d9c45f-6ad1-49a5-b309-a230a1add729`.\n"
        guarded(SESSIONS, sessions.encode(), "sessions-close-failure")


if __name__ == "__main__":
    main()
