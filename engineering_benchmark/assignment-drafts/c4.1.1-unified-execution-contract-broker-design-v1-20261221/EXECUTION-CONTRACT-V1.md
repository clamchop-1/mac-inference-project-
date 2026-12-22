# Unified execution contract V1 (design)

Normative intent: reject any request whose required control is unsupported, unknown or not qualified. This is a declarative proposal, not executable code.

## Request binding

Require request UUID, attempt UUID, project, agent ID/role, parent task/session, contract version, idempotency key, correlation ID and sequence. Bind source revision and content hashes; input manifest; exact executable and argv; interpreter/runtime; canonical cwd; environment allowlist; writable path set; task/skill versions; worker image and policy digests; backend ID/version/configuration; output destination; and evidence schema.

## Authorization and admission

Grant binds principal, project, request digest, backend/capability set, limits, expiry and one use. Admission is an atomic durable compare-and-consume that creates a unique attempt record before dispatch. States distinguish `CONSUMED_NOT_DISPATCHED`, `DISPATCH_INTENT_DURABLE`, `DISPATCH_ACKNOWLEDGED`, and `DISPATCH_UNKNOWN`. Crash after consumption but before known dispatch burns the permit; no automatic replay. Operator revocation blocks future dispatch and requests cancellation of active work; it does not assert cancellation succeeded.

## Limits

Specify wall time, CPU quota/time, memory, process count, disk/quota, file size, output bytes per stream/total, network destinations, concurrency, per-agent and per-project execution budgets. Inference request/token/time budgets are separate ledgers. Backend capability declaration names enforcement mechanism, qualification, granularity and failure semantics. Missing/unqualified required controls reject admission.

## Lifecycle and result

Allocate → prepare → admit/consume → dispatch → running → completion/cancel/timeout → backend termination confirmation → evidence collection/seal → independent reconciliation → accepted/rejected or quarantine/disposal. Result is a tuple: execution outcome; worker lifecycle; containment observation; evidence completeness; authorization state; independent QA disposition. Do not collapse to `success`.

Terminal codes: `SUCCEEDED`, `FAILED`, `CANCELLED`, `TIMED_OUT`, `INCOMPLETE`, `QUARANTINED`. Each carries reason codes, timestamps, backend handle, evidence references and certainty. A terminal outcome is immutable; corrections append a superseding reconciliation record.

## Recovery

Query by attempt/idempotency key. Duplicate request returns the existing record. Never dispatch twice for one attempt. If dispatch may have happened, mark `DISPATCH_UNKNOWN`, query backend handle and quarantine if unresolved. Worker/evidence mismatch, missing seal, hash failure, or backend uncertainty prevents reuse and acceptance.
