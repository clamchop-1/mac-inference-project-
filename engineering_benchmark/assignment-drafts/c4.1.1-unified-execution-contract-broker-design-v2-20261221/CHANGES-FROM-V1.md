# Changes from V1

V1 and its independent review remain frozen. This V2 design proposes corrections; it is not independent acceptance or runtime qualification.

- HIGH-01: durable operation intents, unique operation identities, tri-state outcomes, acknowledgement/reconciliation and cancellation/revocation ordering are specified; an external call is not atomic with local state.
- HIGH-02: the 61-path grant projection, authenticated grant-envelope separation and proposed restricted JCS digest construction are specified. RFC 8785 normative verification and known-answer vectors remain pending.
- HIGH-03: request/attempt, grant, operation, execution, worker, containment, evidence, QA and resource facts are separated; 34 transitions and 27 invariants have static reference coverage. Exhaustive reachability is not proven.
- MED-01: tenant-scoped idempotency, auth-before-lookup, opaque cross-project conflicts and consumed-grant tombstones are specified; implementation is not tested.
- MED-02: event identity/sequence, versioned hash-chain input, fork/gap and rollback limits, evidence publication and recovery are specified. The chain alone does not resist a privileged full replacement.
- MED-03: capability result and validity axes, evidence/scope identity, expiry/refresh, change-impact assessment and fail-closed invalidation are specified; no capability is runtime qualified.
- MED-04: quarantine authority, evidence thresholds, credential revocation facts, worker retirement and resource-release separation are specified. Remote credential-provider revocation is unsupported pending separately qualified protocol.
- LOW-01: first implementation is specified as synthetic-only; no process, VM, workload or live inference execution is authorized.

Finding-to-scenario traceability is declarative. No scenario is implemented, executed, passed or independently accepted. A matrix inventory discrepancy remains: the V2 failure matrix contains 25 rows although the Batch 5 baseline expects 26, and its header names only INV-01–INV-25. The matrix is not changed in this batch.
