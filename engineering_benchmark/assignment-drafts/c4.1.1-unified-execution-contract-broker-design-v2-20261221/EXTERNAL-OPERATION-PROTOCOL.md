# External operation protocol V2

This document defines ordering for the external-operation transition authority in `STATE-TRANSITIONS.json`. It does not authorize real operations.

## Operation classes

Read-only capability discovery has no worker side effect or execution grant requirement; its response is evidence with backend version/configuration identity and freshness. Pure request and grant validation has no backend call. Logical resource reservation is a broker ledger reservation, reversible only before authorization consumption and only by a recorded transaction. External allocation, worker preparation, workload dispatch, termination and disposal are side-effecting operations. Each has an immutable payload digest, unique `operation_id`, `attempt_id`, backend epoch, scoped consumed grant, durable intent, backend idempotency key, acknowledgement protocol, tri-state observation and reconciliation rule. Local transaction commit cannot atomically launch, stop or dispose an external worker.

## Admission serialization and consumption

First authenticate principal, strictly validate request and compute its canonical scope digest. Discover capabilities read-only and reject if required capability is not VERIFIED for exact backend/config/image/policy. Reserve logical budget in the broker store. Then, in one serializable transaction locked against grant revocation: read current grant and revocation epoch; verify issuer, principal, project, exact digest, expiry at serialization point, not previously consumed; create attempt and scoped idempotency index; mark grant CONSUMED; append `ADMITTED` event; commit. This commit is the linearization point for consumption. If the transaction is known aborted, no grant was consumed. If caller loses the commit response, query transaction/attempt by grant and idempotency key. Until resolved, do not prepare. Once consumed, the grant is never made available again, including if worker never starts. The attempt disposition becomes `CONSUMED_NOT_DISPATCHED`, then either safely closed with definite no external effect and evidence, or quarantined if any operation is uncertain.

The one `EXECUTE_ATTEMPT` grant covers allocation, preparation and dispatch for its exact bound scope. Termination/cancellation and disposal are safety actions authorized by the original attempt grant plus broker policy; they cannot expand workload scope. If a backend requires a broader or different operation authority, reject until a separately specified grant type exists. No external preparation or allocation before consumption and an operation intent.

## External operation protocol

For each allocation, prepare, dispatch, terminate or dispose operation:

1. Validate attempt state, grant/revocation/cancellation ordering and backend capability. Build immutable payload and operation ID.
2. Commit `INTENT_RECORDED` containing operation ID, type, attempt ID, backend/config identity, idempotency key, payload digest, event sequence and authorization reference. This durable commit precedes the external call.
3. Invoke backend once with that exact identity. Backend acknowledgement must echo operation ID, attempt ID, backend epoch and payload digest. Persist the observation as `DEFINITELY_PERFORMED`, `DEFINITELY_NOT_PERFORMED`, or `UNKNOWN`.
4. Reconcile missing acknowledgement by querying the exact operation ID/key on the same backend epoch. A confirmed result is recorded with query provenance. A timeout or unavailable query is `UNKNOWN`, never assumed absent.

Retry rules: an exact repeat is permitted only when that backend capability is VERIFIED for idempotency and query semantics, the same operation ID/key, attempt, epoch and payload digest are used, and a query says the operation is still unresolved. A backend-confirmed duplicate returns the original outcome. If the backend proves `DEFINITELY_NOT_PERFORMED`, policy may create a new operation ID after recording the proof and rechecking authority. `DEFINITELY_PERFORMED` is never repeated. `UNKNOWN` without qualified exact-key idempotency/query forbids retry and quarantines the worker and attempt. Contradictory answers quarantine.

Preparation and dispatch are separate operations. Preparation ack lost: query allocation/prepare operation; if performed, bind returned worker handle and verify identity; if unknown, quarantine and do not create another worker. Dispatch ack lost: query the dispatch key; if performed, attach to that execution; if not performed, only a new intent is allowed after authority/cancel recheck; if unknown, mark `CONSUMED_DISPATCH_UNKNOWN`, execution UNKNOWN, quarantine, and do not dispatch again.

## Revocation, expiry and cancellation races

Grant revocation and consumption lock the same grant record and serialize. Revocation commit first makes consume fail. Consumption commit first burns grant; later revoke is recorded and requests cancellation but cannot erase allocation/preparation/dispatch effects already ordered. Expiry is checked at consume serialization time. After consumption, expiry cannot make grant reusable; broker policy can request cancellation when deadline expires.

Cancellation, timeout and dispatch intent serialize in the per-attempt event sequence. Cancellation committed before dispatch-intent transaction means dispatch is forbidden. Dispatch intent committed first authorizes only that exact dispatch attempt; a later cancel records a termination request. Cancellation during preparation blocks dispatch and requests termination/disposal of any prepared worker through separately journaled operations. A cancellation request is not a stop confirmation.

Completion and cancellation are both retained. The first sequenced event does not erase later backend facts. Completion after cancel is a late observation; it may establish execution terminal fact if identity/sequence validates, but cancellation remains recorded. Timeout is a request/reason, not proof of termination. Duplicate identical event ID/digest is idempotent. Same ID with different digest, event gaps, invalid backend epoch, or contradictory terminal results cause quarantine. Late acknowledgements are attached to their operation and do not roll back higher broker sequence; reconciliation updates orthogonal facts only when proof is valid.

## Recovery

On restart, query all durable intents without terminal observations by exact operation ID. Never replay an ambiguous operation. If a backend provides verified query and idempotency, reconcile that same operation; otherwise quarantine. A consumed grant remains consumed. A lost worker handle, unknown termination, incomplete evidence, broken event chain or host/backend unavailability prevents worker reuse and independent acceptance. Quarantine release requires an authorized operator and independent reconciler with sufficient backend/evidence facts. No claim of deterministic termination is made for host power loss, hypervisor failure or uninterruptible operations.
