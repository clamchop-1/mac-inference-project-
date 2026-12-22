# Broker state machine

State is durable before externally visible side effects. Records are append-only events plus a materialized state. Initiators are authenticated operator, control-plane service, broker, backend, reconciler or QA as shown. Model agents cannot invoke backend APIs.

| State | Entering principal / precondition | Durable record and side effect | Idempotency / failure / recovery |
|---|---|---|---|
| REQUESTED | Control plane; schema valid | Request digest and principal | Same key+digest returns record; same key+different digest rejects |
| REVIEW_PENDING | Policy/operator gate | Required grant scope | No worker allocation |
| AUTHORIZED | Operator/policy grant | Signed/identified exact grant, expiry | Grant immutable; revoke blocks dispatch |
| ADMITTED | Broker; capabilities and resources match | Atomic grant consumption + attempt record | Unique attempt; crash means consumed, not replayable |
| PREPARING | Broker/backend | Worker allocation handle, image/policy IDs | Duplicate prepare returns same handle; uncertainty quarantines |
| READY | Backend attests prepared worker | Readiness and bound inputs | No command before durable dispatch intent |
| DISPATCH_INTENT | Broker | Command digest and intent event | Crash before ack becomes DISPATCH_UNKNOWN; never redispatch blindly |
| RUNNING | Backend ack | Backend handle, start event | Poll/attach by handle; lost handle → quarantine |
| CANCELLING | Operator/policy/broker timeout | Reason, deadline, request event | Idempotent cancel; late duplicate is no-op |
| TERMINATING | Backend | Escalation events and observations | Backend-specific; no claim until confirmed |
| WORKER_TERMINAL | Backend | Exit/stop state and certainty | Uncertain status → QUARANTINED |
| COLLECTING | Broker | Stream chunks, truncation and hash events | Resume collection by sequence; gaps → INCOMPLETE |
| SEALED | Broker/evidence store | Manifest, hashes, fsync/commit receipt | Append-only; seal failure retains partial evidence and quarantine |
| RECONCILING | Independent reconciler | Checks against request, backend, streams | Cannot rewrite source records; missing fields → INCOMPLETE |
| ACCEPTED / REJECTED | Independent QA | Separate disposition and rationale | Terminal; later correction is a new linked review |
| QUARANTINED | Broker/backend/reconciler/operator | Uncertainty, containment and recovery facts | No worker reuse or replay until explicit resolved disposition |
| DISPOSED | Backend + reconciler | Disposal/stop evidence | Evidence retained; disposal does not delete records |

Forbidden: authorization without exact request binding; dispatch before durable consumption; second dispatch after ambiguous ack; worker reuse while uncertain; evidence success inferred from process exit; model-issued grant; quarantine clearing without explicit reconciliation; QA acceptance by executing agent.
