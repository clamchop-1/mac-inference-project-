# Authorization, dispatch and recovery scenarios

| Scenario | V1 outcome as written | Review result / required prototype behavior |
|---|---|---|
| Duplicate request | Same key/digest returns existing | Add scope by principal/project; different digest or tenant rejects |
| Duplicate attempt | Attempt ID described unique | Durable uniqueness constraint and collision rejection needed |
| Concurrent grant consume | “Atomic” asserted, mechanism unspecified | Serialize/compare-and-swap one grant; one winner, others receive consumed state |
| Expired/revoked grant | Expiry stated; revoke blocks future dispatch | Define check/consume/dispatch linearization and race winner |
| Replay/request mutation/backend substitution | Digest and grant scope named | Digest canonical coverage must include backend, limits, image, policy, command and input bindings |
| Broker crash before consume | Not explicit | Request remains pending; no worker side effect |
| Crash after consume before prepare | Consumed-not-dispatched mentioned | Grant burned; query durable attempt; never replay grant |
| Crash during prepare | PREPARING and quarantine if uncertain | Add prepare intent/ack/unknown; reconcile backend allocation handle |
| Crash during dispatch / after dispatch before receipt | Dispatch unknown in prose only | Persist dispatch intent first; query same backend idempotency key/handle; no second dispatch |
| Cancel racing dispatch | Cancel states listed, ordering absent | Serialized event order; if dispatch uncertain, cancel and quarantine until backend query |
| Cancel racing completion | No winner rule | Backend sequence/terminal observation wins only with monotonic event identity; late cancel recorded, no state rollback |
| Duplicate completion | Not specified | Deduplicate event ID; conflicting duplicate quarantines |
| Late/out-of-order event | Not specified | Reject/reconcile by backend epoch and monotonic sequence; append observation, never reopen terminal state |
| Incomplete durable record | General quarantine language | Recovery parser validates record chain; malformed/partial → quarantine, no replay |
| Evidence failure | Preserve partial, incomplete/quarantine | Good direction; define independent durable spool receipt before SEALED |
| Host restart/power loss | Reconcile/quarantine | Do not assume process/VM stopped; no reuse before external query |

No database can atomically commit a transaction and launch an external VM/process. The prototype must model that gap explicitly with intent and acknowledgement states; simulated backend calls need deterministic “side effect happened but ack lost” scenarios.
