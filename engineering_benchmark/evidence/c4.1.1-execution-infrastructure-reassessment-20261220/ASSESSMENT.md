# C4.1.1 execution infrastructure architecture reassessment

Assessment ID: `C4.1.1-EXECUTION-INFRA-ARCH-REASSESS-20261220`

Scope: local evidence, source and installed-man-page review only. No qualification, regression, utility or synthetic child was executed. No host service, sandbox, VM, broker or production configuration was changed. Stage A remains NOT ADMITTED; all prior authorization states and qualification holds remain unchanged.

## Evidence identity

Verified the adapter preparation manifest `C4.1.1-V3.3-DIAGNOSTIC-ADAPTER-PREP.sha256`: SHA-256 `fafd0e96e578857645c1e7a278ce9a2e8f267aad915e395ca25361d8464a4202`, all 9 entries. The independent Stage A review is SHA-256 `113a11ba5b9da0167da969806d42980337837042cd588da40bb9a12e98cb722b`. The preparation evidence manifest is SHA-256 `c3a7b7282e461d0a7e62955da400c8b3cd6240536898a4930cc483d8be3345bb`, all 4 entries. The frozen V3.3 manifest is SHA-256 `39b6a7b1c516063e7eeace8b7f3148e808d6837c1de001f42d85a29432ee7763`, all 23 entries. The C4.1.1 implementation manifest is also verified at SHA-256 `f307d8d3885551b1175c60b0e465a4fd574747c2d6251de1fbf2afe141a69674`, all 28 entries; attempt-05 acceptance record SHA-256 `d38916eb9830033b6f689f402d6f9d39ef1ccceb6a2ea0740b2604665d16e974` records the fixed 21-test PASS.

These identities verify local bytes and their declared membership. Independent backup/recovery is not established by these local hashes.

## Recommendation

Use one durable execution broker as the lifecycle owner for each admitted task. The broker—not a chain of per-run Python watchdogs—owns the task deadline, streams, evidence, child handles and registered process groups. Its service lifecycle must be controlled by the host OS. On deadline it requests workload shutdown early, keeps ownership while terminating and reaping known children, performs a final identity-based reconciliation, and publishes PASS only after required cleanup and evidence checks succeed. Anything ambiguous is INCOMPLETE. A hard stop of the broker is never treated as proof that the workload stopped.

For trusted Class A tests on this Mac, the shortest route is a narrowly adapted fixed C4-style offline watchdog as the sole test controller, with separate stdout/stderr capture, the Stage A budget below, and a cleanup-first deadline. Use a launchd-managed job only as a host lifecycle/recovery boundary after a separately reviewed fixed job definition; launchd does not supply a precise wall-clock deadline or per-stream caps. The V3.3 tests intentionally create new sessions, so launchd's same-process-group cleanup does not cover every test child. Keep the watchdog alive through normal cleanup; if any child or descendant remains unattributed or unverified, report INCOMPLETE and stop for operator reconciliation. Do not add a watchdog around the current watchdog.

This is a proposed adaptation, not an authorization or a claim that Stage A is admitted. The current C4 watchdog is fixed to its accepted 21-test command, merges streams, and has not had its timeout path qualified. The current V3.3 Stage A watchdog's default-action SIGALRM can kill the watchdog while its direct harness child remains. No current component can be reused unchanged to satisfy the complete Stage A contract.

## Trust classes

| Class | Boundary and owner | Deadline, output and resources | Filesystem and network | Cleanup/evidence and authorization | Suitable existing infrastructure |
|---|---|---|---|---|---|
| A — fixed reviewed qualification | Dedicated non-root task, fixed argv, one broker owns the harness and each directly created child/group. | Monotonic total deadline with a stop/cleanup interval; separate streaming caps; fixed CPU/file/process limits where supported. | Fresh private fixture workspace; read-only source inputs; no credentials; network disabled unless an explicit fixture needs it. | Reap owned children, reconcile registered groups and relevant process observations; uncertainty means INCOMPLETE. One-use workload-specific operator authorization. | C4 watchdog demonstrates a normal fixed 21-test run only. Its fixed command, merged 4 MiB file cap and untested timeout/descendant paths need a narrow Stage A adaptation and review. |
| B — bounded AI-generated engineering | Per-task disposable workspace and least-privilege worker; broker owns task and child groups. | Broker deadline and streaming caps; CPU, memory, disk and process quotas enforced at OS boundary. | Explicit read/write mounts; no secrets/protected references; deny network by default, allow only a metered fixture gateway when authorized. | Verify task groups empty or classify incomplete; preserve diffs/logs/hashes; task-scoped authorization. | No currently demonstrated Mac boundary qualifies generated-code execution. A Linux guest using cgroups/systemd plus bwrap/Landlock is the closest design, but the locally documented Mac VM launcher is unqualified and has not booted a guest. |
| C — untrusted autonomous execution | Host broker controls a disposable VM/guest boundary; guest worker has no ambient credentials or host paths. | Host deadline can stop the VM; guest cgroup/unit enforces per-task CPU/memory/process/disk limits; output quotas at broker. | No shared host filesystem; no guest IP NIC; narrowly brokered, metered channel only if needed. | Verify guest task closure and VM stop; retain immutable evidence; unresolved host/guest state is INCOMPLETE. Separate high-risk authorization and policy review. | No currently qualified implementation. Prior local evidence found no entitled verified Mac VM launcher; vfkit signature/entitlement checks failed, Docker daemon was unavailable, and bwrap/Seatbelt attempts did not qualify. |

The Windows Broker is not assessable as a usable backend from this workspace: no implementation, Job Object configuration, or matching lifecycle qualification evidence was located. Windows Job Objects with kill-on-close are a candidate mechanism only after the actual broker source and behavior are reviewed and tested; no capability is attributed to the existing Broker here.

## Local platform and component findings

- C4.1.1 watchdog source owns and waits for its fixed child, uses a new session, and applies TERM/KILL plus CPU/file/open-file/core limits. Attempt 05 functionally demonstrated only its ordinary 21/21 PASS path (watchdog 0.297 s). It did not exercise timeout, escalation, per-stream caps, descendant cleanup or a hard total deadline.
- V3.2's 240-second outer controller and shared capture source were reviewed, not functionally run. They are fixed to the 62-test package and do not become a general backend by reuse. The separately successful Python-to-`/bin/ps` probe verifies that one subprocess capability only.
- The 17-test `process_supervisor_v1` record is an actual synthetic pass for that qualification-only module, not qualification of this adapter or general descendant containment.
- Local `launchd.plist(5)` documents that `AbandonProcessGroup` defaults false and launchd kills remaining processes with the job's same PGID when the job dies; `ExitTimeOut` is the TERM-to-KILL interval when a job is stopped; `TimeOut` is obsolete. `ProcessType` is a broad resource class, not a hard deadline. Since V3.3 creates a new session per supervised child, those children can have different PGIDs and are outside that documented cleanup behavior. No launchd job was installed or tested.
- The local `sandbox-exec(1)` page marks the command deprecated. Existing source/evidence supports only narrow fixed workload policy checks; it does not establish a reusable AI-generated-code sandbox on this host.
- The locally reviewed VM recovery design prefers an ARM64 Linux VM, but requires a signed/entitled launcher and guest isolation checks. The available vfkit artifact failed signature/entitlement checks; there is no verified entitled Virtualization.framework launcher or qualified guest. VM poweroff is a useful outer boundary only after the host manager and guest shutdown/stop evidence are qualified.
- Operator Terminal is not itself a lifecycle contract. The recorded outside-sandbox process-inventory approval established a specific nested `/bin/ps` operation; it did not establish deadlines, output limits, descendant cleanup, or a general execution permission.

## Stage A budget and process inventory

Stage A is the ten-test adapter regression harness, not the separate Stage B identity diagnostic. Stage B retains its existing 45-second bound and is unchanged.

Source-derived serial case allowance, excluding general Python startup/reporting overhead:

| Tests | Source path bound | Total |
|---|---:|---:|
| AD01, AD02 | Absolute live deadline at test start +4 s and cleanup deadline at test start +8 s. The two ACL checks (each ≤3 s) and identity query (≤3 s) consume this same budget; they are not additive. | 8 s each, excluding an OS-level stall in process creation or filesystem I/O |
| AD03 | fixed child `subprocess.run` timeout | 2 s |
| AD04–AD06 | bounded stream drain 5 s plus child wait/cleanup up to 3 s | 8 s each |
| AD07 | Two ACL checks each ≤3 s; if they finish after the 0.25 s live deadline, launch is rejected. If launch occurs, `rows(timeout=3)` follows, but cleanup deadline is fixed at test start +3.25 s. | Harness call returns within about 6 s on the slow ACL-rejection path or 3.25 s on the launch/identity path, but the latter can exhaust cleanup before the child is signaled/reaped. The fixed child can sleep for 10 s. |
| AD08–AD10 | local predicate/classification assertions | no child-process wait bound |

Serial harness-call ceiling = 8 + 8 + 2 + 8 + 8 + 8 + 6 = **48 seconds** before framework overhead. Reserve 6 seconds for harness startup, test framework overhead, stream closure and report construction: **54 s Stage A harness allowance**. This is source arithmetic, not measured runtime. AD07 has an additional cleanup defect: its 3.25 s absolute cleanup deadline does not account for the later 3 s identity query, so it can return with its fixed 10-second child still alive. That is a demonstrated source path, not an observed leak. The outer procedure must detect it and classify the attempt unsuccessful; it must never signal based only on discovery.

Recommended complete Stage A envelope: **100 seconds**, allocated as 0–3 s preflight; 3–6 s launch-identity observation; 6–60 s harness; 60–64 s cooperative stop/TERM/KILL and direct-child reap; 64–74 s bounded natural-exit observation for the fixed 10-second AD07 child if discovered; 74–84 s final process/input-integrity checks; 84–90 s result publication; 90–100 s hard-limit margin. The test harness starts only after preflight completes within 3 s. Any exhausted reserve, hard-limit event, missing evidence or unresolved process is INCOMPLETE. This is a source-derived proposed envelope, not a measured runtime guarantee. The 45-second Stage B diagnostic is unchanged.

Expected subprocess launches beneath the Stage A watchdog, from source inspection:

| Kind | Count | Origin |
|---|---:|---|
| Stage A harness | 1 | Fixed child launched by `hard_deadline_watchdog.py`. |
| Synthetic workload children | 7 | One each in AD01–AD07; AD03 uses `subprocess.run`, the other six use `Popen`. AD08–AD10 launch none. |
| `/bin/ls` ACL helpers | 15 | Watchdog preflight: 9 (two directories and seven input files); harness supervisor: 6 (two transcript files for each of AD01, AD02 and AD07). |
| `/bin/ps` process observations | 6 | Watchdog: prelaunch, harness identity, postrun (3); harness supervisor: one for each of AD01, AD02 and AD07 (3). |
| **Total child launches beneath watchdog** | **29** | 1 + 7 + 15 + 6. Watchdog itself is the controller, not included. |

Outside that count, the authorized tool launch uses the noninteractive `/bin/zsh` command boundary and `/usr/bin/env` invocation chain; the tool's own parent/supervision processes are infrastructure, not Stage A children. The source does not establish exact PID replacement behavior for `env`; do not invent a child count from shell implementation assumptions. No subprocess inventory is claimed functionally observed.

## Smallest viable lifecycle correction

For Stage A, keep one controller process alive through cleanup. Replace the destructive 45-second hard-alarm path with a two-phase 100-second schedule: the 54-second harness allocation ends at t=60 after preflight/identity; request graceful cancellation, then terminate/reap only the still-owned direct harness within the 4-second reserve; observe any fixed AD07 child for at most its known 10-second natural lifetime without signaling a discovered PID; perform process/input reconciliation and evidence publication before t=90; reserve t=90–100 as hard-cutoff margin. Keep an independent total cutoff, but do not describe it as workload termination. If it fires or the controller is interrupted, the external result is INCOMPLETE and a fresh read-only reconciliation is required. Fix AD07's cleanup-deadline accounting before treating its cleanup assertion as evidence. Do not stack another per-run Python watchdog around this controller.

For deployment, put the single broker under an OS-managed service lifecycle. On macOS, launchd can add same-PGID cleanup when a job is stopped, but its current documented behavior does not cover V3.3 children in separate sessions and does not implement the task deadline/output contract. The broker must therefore retain its cleanup ownership and track only groups it created or explicitly registered; markers and process-table discovery are evidence, never signal authority. An escaped/unregistered process blocks PASS and requires operator reconciliation. Abrupt SIGKILL, host crash/reboot, uninterruptible kernel waits, detached descendants and storage stalls remain outside absolute userspace guarantees.

No current OS mechanism in the reviewed material proves all of hard deadline, separate byte caps, complete descendant termination and evidence durability. If policy requires guaranteed termination of arbitrary descendants even after broker loss, use a separately qualified VM boundary for B/C rather than broadening macOS UID or process-table signaling.

## Productive work and current holds

Useful LocalCodingAgent work that does not need runtime execution can proceed only under its own task authorization: inspect/design reviews, source-only implementation proposals, test/harness preparation, documentation, or code changes reviewed statically in a separate workspace. Do not run generated code or tests as part of that work unless its own qualified execution boundary and authorization exist.

No current environment identified here is both authorized and qualified for bounded Qwen engineering execution independent of this Mac adapter. E1.6B focused synthetic path was qualified but pending architecture/QA review; later live work used consumed, scoped authorizations. E2.1 remains HELD; there is no qualified Linux VM or Windows Broker boundary. This assessment does not delegate work or change those holds.

## Candidate lesson and checklist

Added candidate lesson `C4-EL-20` to `lessons/candidates/c4_engineering_submission_lessons_v1.md`, deduplicated against EL-01–03 and EL-19. It covers lifecycle owner survival, deadline budgeting, recursive supervisor avoidance, and the different boundary needs of trusted and adversarial workloads. Prevention is D+T+R: deterministic budget/process-graph checks, targeted cleanup and budget regressions, and agent review instructions. It remains CANDIDATE and is not an executable control.

Added the corresponding candidate pre-submission checklist gate to `lessons/candidates/engineering_pre_submission_checklist_v1.md`. It requires a named lifecycle owner through stop/reap/evidence, workload-versus-supervisor deadline distinction, complete serial helper/process budget, and a trust-class-specific boundary. Candidate documents and knowledge index remain CANDIDATE; no automatic promotion occurred.

## Decision and next action

Stage A remains NOT ADMITTED. The immediate blockers are the current controller's destructive hard alarm, its insufficient 32-second harness allocation versus a 48-second source-derived test-call sum before overhead, and AD07's cleanup deadline expiring before its identity query can finish. The next action is one focused correction and independent review of the existing Stage A controller: cleanup-first deadline handling, a 100-second total budget, explicit child/helper inventory, AD07 deadline repair, and fail-closed recovery when a created process remains unresolved. Reuse the C4 watchdog's fixed-scope control pattern, not its current fixed command or merged-stream limit. Do not authorize Stage A until the corrected path is source-reviewed and the existing ten adapter regressions are executed under that single boundary.

Local persistence only. Independent backup/recovery verification: NOT VERIFIED.
