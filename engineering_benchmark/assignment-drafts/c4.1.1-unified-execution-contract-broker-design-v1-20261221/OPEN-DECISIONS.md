# Open decisions and evidence requests

1. Choose durable local event-store technology, atomicity, fsync/commit semantics, corruption recovery and backup/restore after threat/reliability review.
2. Define Mac broker process identity, launch/restart authority, state protection, VM API owner and capability proof. Launcher entitlement and signed identity remain unverified.
3. Select guest image provenance and immutable-base update/rollback process; current source evidence does not establish qualified guest image/runtime.
4. Decide guest-to-host protocol, authentication, framing, quotas, evidence acknowledgement and credential lifecycle; no listener or route exists by this design.
5. Set resource policy from measured Mac inference/embedding/orchestration headroom. 4 vCPU/8 GiB/40 GB is provisional only.
6. Define host restart and power-loss recovery, uncertain VM disposition, operator reconciliation and quarantine retention.
7. Identify authoritative agent/tool registries and API schemas; do not create parallel registries.
8. Obtain Windows-side inventory before backend mapping. No current implementation details are available here.

## Focused Windows inventory request (later, read-only)

On the authorized Windows workstation, identify the actual repository/branch/commit and authoritative Windows Broker source root. Inventory service/process lifecycle owner, IPC/network API, authentication, request/attempt IDs, approval and permit-consumption records, replay/idempotency behavior, executable/argv binding, environment/cwd policy, Windows user/token/SID, ACL and reparse-point checks, process/job/Hyper-V use, descendant and cancellation semantics, CPU/memory/process/disk/output limits, network controls, credential handling, evidence schema/storage/flush, telemetry, restart/power-loss recovery, concurrency/project isolation, and tests/qualification manifests. For every claim provide source path/line and observed evidence path/digest/status. Include negative/failed/unqualified cases. Do not execute workloads, change configuration, or infer from mirrors. Return only a mapping to this contract’s capability fields and UNKNOWN items.
