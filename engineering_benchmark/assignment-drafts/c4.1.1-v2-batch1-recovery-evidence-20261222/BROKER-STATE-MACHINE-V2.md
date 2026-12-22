# Broker state model

Lifecycle transitions are only those in `STATE-TRANSITIONS.json`. `STATE-DIMENSIONS.json` defines orthogonal facts. Broker event sequence is per attempt, transactionally assigned; backend event sequence is scoped to backend epoch and operation. Persist intent before every external side effect. Persist observation after. Local DB commit cannot atomically include backend action.

Admission transaction: strict validation → lock grant/revocation record → verify digest, issuer, scope, expiry and epoch → reserve logical budget → insert attempt and idempotency tuple → consume grant → append event → commit. External allocation is forbidden before commit. A transaction timeout is resolved by reading the commit record; caller uncertainty never permits consuming again.

Prepare and dispatch each have separate operation IDs/intents. If their acknowledgement is lost, query exact operation ID. Unknown means quarantine, never “not performed.” Cancellation and revocation serialize through the attempt/grant event sequence. Cancellation before dispatch intent blocks dispatch; after intent it requests termination. Completion and cancellation facts both remain recorded; no late event rolls back higher sequence or clears quarantine.

Quarantine release requires designated operator and independent reconciler, backend evidence, verified grant/credential revocation as required, no unresolved operation, valid evidence chain and a recorded disposition. Permanent retirement if identity cannot be established, backend cannot query/stop, evidence integrity is irreconcilable, or a boundary violation occurred. Agents cannot release quarantine.
