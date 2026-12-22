# Failure and recovery matrix

| Failure | What authority may know | Required state/action | Guarantee limit |
|---|---|---|---|
| Watchdog/adapter/probe death | Broker/backend handle remains authoritative | Cancel/stop by handle; collect partial evidence; reconcile | Internal process cleanup alone is not enough |
| Broker crash before dispatch | Durable consumed grant, no confirmed ack | Burn grant; inspect backend; no replay | Dispatch may be ambiguous if intent ordering is defective |
| Broker crash after dispatch | Worker may run | Reattach/query; cancel if policy requires; quarantine if uncertain | Broker process survival is not assumed |
| External timeout/cancel | Backend handle and reason | Idempotent cancel, escalate per backend, record observations | No absolute bound for host/hypervisor stall |
| Unexpected descendants | Backend-specific containment evidence | Stop worker boundary; quarantine; inventory | PID/process-group listing can miss/reuse PIDs |
| PID reuse | PID alone ambiguous | Use backend handle plus start identity and boundary ID | PID is never durable identity |
| Output flood | Bounded collector | Truncate with exact counters, stop according policy | Pipe/storage stalls can still block collector absent isolation |
| Evidence publication failure | Partial spool | INCOMPLETE/QUARANTINED; retain partial, deny reuse | Durability depends on storage/flush semantics |
| Lost worker handle | No authoritative worker identity | Quarantine attempt/backend allocation; operator reconcile | Cannot assert stopped |
| Broker restart | Durable ledger + backend query | Recover active attempts, no replay | Backend query may itself be unavailable |
| Host restart/power loss | Durable records may lag; worker state unknown | Reconcile before reuse; quarantine | No guaranteed event immediately before power loss |
| Hypervisor failure/uninterruptible operation | Stop may not complete | Preserve evidence, quarantine, host/operator recovery | OS cannot promise bounded termination |
| Network/filesystem denial mismatch | Capability proof contradicted | FAILED_QUALIFICATION, revoke worker | No execution under claimed capability |
