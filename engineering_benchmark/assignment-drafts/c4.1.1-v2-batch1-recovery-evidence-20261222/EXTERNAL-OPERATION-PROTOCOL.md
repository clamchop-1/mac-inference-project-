# External operation protocol

## Operations

External operations are capability discovery (read-only, no grant), worker allocation, worker preparation, workload dispatch, cancellation/termination, and disposal. Every side-effecting operation has a unique `operation_id`, `attempt_id`, scoped authorization, durable `INTENT_RECORDED` event and backend idempotency key before invocation. Local transactions cannot atomically include an external VM/OS operation.

## Result trichotomy

For each operation record exactly one observation: `DEFINITELY_NOT_PERFORMED` (backend proves no effect), `DEFINITELY_PERFORMED` (backend confirms effect and stable handle/result), or `UNKNOWN` (timeout, lost ack, crash, contradictory observations). Unknown is never coerced to not-performed. An acknowledgement means backend accepted the operation identity and reports its state; it is not proof of workload completion or containment.

If backend supports independently qualified idempotency, retry is permitted only with the identical operation ID, attempt, payload digest and backend epoch, and only after querying that exact key. Duplicate returns the original operation. If idempotency or query is not qualified, an unknown outcome prohibits retry and quarantines worker/attempt. Definite failure permits a new operation only when backend proves no side effect and policy allows it; new operation ID, same attempt, durable event.

## Ordering and authorization

Per-attempt sequencer assigns monotonically increasing `event_seq` under a serializable transaction. Grant is scoped for `EXECUTE_ATTEMPT`, including preparation/allocation needed for that attempt; no preparation occurs under an unconsumed grant. Pure validation and read-only capability discovery precede consumption. In one transaction: validate exact grant digest, issuer/principal/project, revocation epoch, expiry at transaction serialization time; reserve budgets; create attempt; consume grant; append `GRANT_CONSUMED` and `ATTEMPT_ADMITTED`. Commit is the consumption linearization point. If the transaction aborts, no grant consumption or side effect exists. After commit, grant never becomes available again.

Before allocate/prepare/dispatch/terminate/dispose, append and commit the operation-specific intent with operation ID and payload digest. Invoke backend only after commit. Persist ack/definite-failure/unknown observation afterward. Each uncertainty has a reconciliation query; no blind retry. Preparation and dispatch both require the consumed execute grant and remain separately recorded. Logical resource reservation occurs before consume and is released only after definite no-effect or terminal reconciliation; it is not an external allocation.

## Races

Revocation and admission/consumption use the same grant row lock/serializable order. If revoke commits first, consume rejects. If consume commits first, grant is consumed; revocation cannot erase it and emits cancellation request for the active attempt. Before dispatch, broker rechecks grant revocation epoch and durable cancel flag in the transaction that appends dispatch intent. That commit is the dispatch authorization linearization point. A cancel committed before it forbids dispatch. A dispatch intent committed first means cancellation can only request termination; effect may occur.

Cancellation versus completion is ordered by sequencer event sequence, but backend facts are retained even when late. Completion after cancel is appended as late observation; it does not erase cancel request. Timeout is a cancel reason, not a termination fact. Conflicting completion facts quarantine. Duplicate event ID with identical digest is idempotent; same ID/different digest quarantines. Lower or missing sequence is retained as untrusted late input and reconciled, never used to roll back state.
