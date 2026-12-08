# Node runtime qualification handoff — 2026-12-08

## Attempt 06 reconciliation

The VM lifecycle passed in 83.185 seconds. vfkit exited 0, shutdown was initiated at 2026-12-08T05:57:15Z, the supervisor process group and independent host process scan were empty after shutdown, and the run stayed within its 30-minute limit. The sealed Ubuntu base retained its recorded SHA-256. Operator-reported guest checks passed for media verification, Node v24.23.0 ARM64, runtime integrity, npm/npx/Corepack versions, shared libraries, and runtime identity.

The finalizer exited 25 with critical_fail=1. Source inspection identified the reachable gate as the exact archive-versus-installed Node digest comparison after runtime_identity passed. The compared operand values were not recorded; the operator reported they matched, which conflicts with the failed comparison. Binary corruption is not established. The reported npm mode 0777 is the Linux symlink inode mode; its target's writability is a separate check. The offline npm lifecycle test was not reached.

## Attempt 07 preparation

A fresh continuation clone and separate EFI were prepared from the preserved Attempt 06 post-run artifact. The existing Node installation is retained. Corrected qualification scripts add explicit digest-field diagnostics, fail-closed internal assertion reporting, Linux symlink/target/parent protection checks, offline lifecycle execution, and intended unprivileged write-protection probes. Host regression suite passed 18/18; these macOS tests do not establish Ubuntu guest behavior. Final non-launch preflight passed. Attempt 07 has not been authorized or launched.

Remaining guest gates: reconcile the actual Attempt 07 digest operands; complete the offline npm lifecycle and lifecycle markers; verify unprivileged JavaScript and npm/npx execution; verify runtime files cannot be modified or replaced by the agent identity. Seal a Node-enabled base only after all applicable gates pass. Independent backup verification remains outstanding. Existing restricted-executor, Qwen, inference, and production-platform holds remain.

## Reusable candidate lesson

Compare validated structured digest fields, not presentation strings; preserve both command statuses and pipeline failures; report every failed internal assertion with expected and actual values; distinguish command checks from finalizer assertions; test real archive/hash behavior; and inspect Linux symlink inode, resolved target, parent directory, and replacement permissions independently. See `lessons/candidates/e21r2y_node_runtime_assertion_diagnostics_v1.md`.

## Local evidence retained

The complete local scripts, lifecycle records, manifests, clone/media inventories, regression logs, and qualification artifacts remain under `engineering_benchmark/runs/e21r2y/operational-base-v1/node-runtime-qualification-v6/`, `...-v7/`, and `engineering_benchmark/evidence/test-attempts/`. VM disks and ISO media are intentionally not included in this GitHub repository.
