# Minimum viable simulated broker specification V1

Status: proposed implementation contract only. No source code, migration or test was created/executed. The prototype accepts only synthetic typed requests and a simulator interface; it must not start a process, shell, model, VM, or network worker.

## Existing project components inspected

`engineering_benchmark/runner/execution_contract_v1.py` provides a useful exact-scope validation and monotonic `Deadline` pattern; `OrderedSlots` demonstrates ordered allowlist/budget checks. `runner/inference_admission_v1.py` provides an existing JSON digest helper, but it uses Python `json.dumps(sort_keys=True, separators=...)`, not verified RFC 8785 JCS; do not reuse it as the V2 canonicalizer without a reviewed adapter and known-answer vectors. Existing `scorer_tests/test_execution_contract_v1.py` shows local test conventions but was not run. A focused search found no existing broker SQLite adapter and no central Python dependency manifest or declared JSON Schema validator. Windows implementation is not inferred from Mac-side artifacts.

## Components and boundaries

1. **Typed contract/validation:** strict UTF-8/duplicate-key parser; JSON Schema 2020-12 validation; semantic field/path/identity validation; canonical-scope projection and digest interface; issuer/grant repository lookup. Reject unknown capabilities and representations before admission. `attemptEvent` and runtime-operation definitions remain separate from the 61-path authorized request.
2. **Trusted local authorization repository:** synthetic project/principal/agent fixtures, predefined test grants, expiry/revocation, single-use consumption history and audit. Fixture writer is test-only and separate from broker API. No model can mint, edit, or consume a trusted grant except through broker admission.
3. **Transactional state repository:** SQLite candidate with foreign keys and strict migrations, unique indexes and append-only records. It is a local simulation adapter, not a distributed identity system or production durability claim.
4. **Transition evaluator:** accepts typed events, checks initiating principal, exact T01–T34 preconditions and INV-01–INV-27, computes deterministic state deltas, and commits event and state changes transactionally. Invalid transitions produce a durable denial without invoking the backend.
5. **Broker coordinator:** performs authenticated idempotent admission, serializes grant consumption/reservation, records operation intent, calls only the injected backend interface, persists observations, handles cancellation and recovery, and quarantines unknown states. No model supplies policy decisions.
6. **Simulated backend:** synthetic worker IDs and in-memory or durable fixture operation store for ALLOCATE, PREPARE, DISPATCH, QUERY, CANCEL, TERMINATE and DISPOSE. It never invokes OS processes, shell commands, VMs, inference or network destinations. Hidden simulator effect state is readable only through the specified query method; broker state cannot inspect fixture internals.
7. **Fault injector:** deterministic named hooks before intent commit, after intent commit, before effect, after effect, before acknowledgement, after acknowledgement/before durable observation, during publication and during recovery. A hook separately records `effect_performed` in simulator-private state and broker-known outcome. The broker cannot access the private fact except by query.
8. **Evidence/recovery:** writes synthetic bounded artifacts and manifests; models staging/publication/receipt interruption; performs exact-ID reconciliation and resource tracking. Does not replay an execution to replace evidence.
9. **Local interface:** a small Python API and fixture CLI such as `validate`, `admit`, `cancel`, `recover`, `inspect` and `fixture`. Commands accept synthetic data and do not expose arbitrary command execution. No web service, GUI, remote agents or distributed deployment.

## SQLite data model and transaction rules

Conceptual tables: `projects(project_id)`, `principals(principal_id)`, `agents(agent_id, project_id, role)`, `grants(grant_id, issuer_id, project_id, scope_digest, expires_at, revocation_epoch, consumed_at, consumed_by_attempt)`, `requests(request_id, project_id, principal_id, agent_id, idempotency_key, request_digest, immutable_request_bytes)`, `attempts(attempt_id, request_id, project_id, lifecycle, version)`, `worker_reservations(reservation_id, attempt_id, backend_id, backend_epoch, worker_id, status)`, `capability_qualifications(qualification_id, backend_id, configuration_digest, qualification_digest, scope_digest, status, validity)`, `external_operations(operation_id, attempt_id, operation_type, immutable_payload_digest, backend_epoch, outcome, reconciliation)`, `events(event_id, attempt_id, sequence, previous_digest, payload_digest, chain_digest)`, `evidence_receipts(receipt_id, attempt_id, manifest_digest, publication_state)`, and `quarantines(quarantine_id, attempt_id, worker_id, reason, authority, status)`.

Required uniqueness: global `request_id`, `attempt_id`, `grant_id`, `operation_id`, `event_id`, and `qualification_id`; `(project_id, principal_id, agent_id, idempotency_key)`; `(attempt_id, sequence)`; backend/epoch/worker identity scoped assignment; one consume mapping per grant. Every lookup applies tenant authorization before returning rows. Foreign keys retain request, grant, attempt, operation, event, and evidence provenance. Consumed grants and events are append-only; intent payload/backend identity are immutable; observations and disposition append or update through validated transition transactions only.

Admission transaction candidate: `BEGIN IMMEDIATE`; authenticate fixture caller and project membership; enforce unique idempotency/request constraints; verify grant issuer, scope, expiry, revocation and not-consumed; reserve logical budget; insert immutable request and attempt; mark grant consumed; insert event and sequence; commit. A known rollback means no consume or reservation; ambiguous commit is queried by scoped identities and quarantined until resolved. Concurrent admission tests must prove at most one consume/attempt per grant. External calls occur only after a committed operation intent. No SQLite transaction spans filesystem publication or a simulator/backend call.

Use an injected clock with separate monotonic time for deadlines and UTC wall time for grant validity/audit; never infer causal order from wall time. Initial event-sequence writes use a single SQLite writer/transaction serialization strategy. Candidate WAL and `synchronous=FULL` remain configuration choices requiring platform review; no power-loss claim. Schema migrations are versioned, reject unknown versions, and never discard consumed-grant or event tombstones. On corruption or unknown migration state, fail closed and preserve the store for inspection.

## Testable package structure (proposal)

```text
engineering_benchmark/prototypes/simulated_broker_v1/
  broker_v1/
    contract/types.py
    contract/validation.py
    contract/canonical.py
    authorization/repository.py
    persistence/sqlite_store.py
    transitions/evaluator.py
    broker/coordinator.py
    backend/protocol.py
    backend/simulated.py
    faults/injector.py
    evidence/publisher.py
    recovery/reconciler.py
    cli.py
  tests/
    unit/
    integration/
    fixtures/
```

This is a proposal, not a created path. Existing exact-scope/ordered-budget concepts can inform adapters. The V1 digest helper is not a canonicalization substitute. No production authorization mechanism should be copied as trusted authority into a fixture; fixture creation must be out-of-band and clearly marked synthetic.

## Implementation prerequisites

| Decision | Proposed direction | Status and why it matters |
|---|---|---|
| Python version | Prefer project-supported Python 3.11+ if operator confirms; type/runtime compatibility must be pinned | **BLOCKS SIMULATED IMPLEMENTATION** until selected; no central version policy found in scoped inspection |
| Dependency policy | Prefer stdlib for SQLite and records; approve one JSON Schema 2020-12 validator and canonicalization dependency or implement only after reviewed spec | **BLOCKS P0**; no central dependency manifest found |
| Schema validator | Draft 2020-12 semantic validation, strict format checking, closed objects | **BLOCKS P0** until package/version and unknown-format handling selected |
| RFC 8785/JCS | Obtain authoritative RFC text, verify UTF-16 key order, string escaping, number serialization, Unicode restrictions and duplicate-key parsing; create independent known-answer digest vectors | **BLOCKS canonical P0 acceptance**; no external research performed here |
| SQLite | Select journal/synchronous mode, foreign-key enforcement, busy timeout, backup/restore policy and filesystem assumptions | Basic simulated implementation can proceed only with local crash semantics stated; **blocks durability acceptance** |
| Transactions/concurrency | Begin-immediate serialized writes for grant/sequence, explicit unique constraints, retry only known transaction-busy rollback | Required before P1; no claim of external atomicity |
| Clock | Inject monotonic and UTC sources separately; deterministic test clock | Required P0/P1 |
| Synthetic fixtures | Static fixture issuer registry, tenant memberships, grants and resettable project store | Required P0; fixture minting unavailable to broker API |
| Evidence ownership | Dedicated user-owned nonproduction directory, no symlink traversal, quota and staging permissions | Required before P5; no production evidence path |
| Fault injection | Named deterministic points; simulator-only hidden state exposed solely through query interface | Required before P3/P4 |
| Test isolation | Temporary database/store per test, deterministic seeds, no host execution/network | Required before P0 test code |
| Source location | Proposed path above after separate implementation authorization | Operator decision required before source creation |

No canonicalizer known-answer values are asserted in this design. Independent vectors must be generated/reviewed against authoritative RFC material before accepting any implementation. This narrow standards check does not reopen architecture selection.

## Measurable prototype acceptance

Future simulated qualification must show: for each grant fixture, at most one committed consumption under concurrency; zero unauthorized cross-project result/evidence disclosures; zero backend calls without durable intent; zero replacement dispatch after unknown; exact request/attempt/event uniqueness; deterministic cancellation/timeout races; restart recovery retaining unknown worker and reservation; unsupported capability rejected; evidence partial/invalid states never become complete by sealing; QA acceptance only after validated evidence; and reproducible logs/manifests for every scenario. A single unexpected external simulator effect, duplicate consume/dispatch, permission leak, missing intent, automatic unknown replay, or silent resource release fails the stage. Passing proves simulator policy behavior only, not real isolation, production security or power-loss durability.

## Proposed implementation increments

All rows are future implementation assignments, not authorized work in this design batch. Tests named below must be written and executed only after a separate assignment.

| Increment | Permitted scope and dependencies | Future tests/evidence and acceptance | Stop conditions and deferred scope |
|---|---|---|---|
| P0 — Contract and deterministic validation | Typed request/event/operation records, strict parser, schema validator, semantic checks, canonical scope projection, synthetic fixtures. Requires selected Python/dependency versions and RFC verification/vectors. | Unit tests for duplicate/unknown keys, null/default, integer/Unicode/path rules and all scope-field mutation cases; archive versioned vectors. Accept only exact deterministic results and no unknown-field acceptance. | Stop on parser ambiguity, validator format mismatch or vector disagreement. Defer storage, backend and live inference. |
| P1 — Transactional admission | SQLite local adapter, project auth fixtures, unique IDs/idempotency, grant consume, budget reservation and audit events. Requires P0. | Concurrent same-grant/same-key tests, rollback/ambiguous commit tests, cross-project denial tests; record transaction traces. Accept at most one consume/attempt and zero unauthorized disclosure. | Stop on duplicate consume, lost tombstone, tenant leak or unsupported DB durability assumption. Defer workers and real identity provider. |
| P2 — Transition evaluator | Typed transitions T01–T34 and invariant evaluator with durable event sequence. Requires P1. | Valid/invalid transition table, concurrency races, event duplicates and rejection evidence. Accept no unlisted transition and all invariants enforced. | Stop on orphan/unreachable required state or implementation behavior contradicting oracle. Defer hash-chain external checkpoint. |
| P3 — Simulated backend and operation protocol | Synthetic allocate/prepare/dispatch/query/cancel/terminate/dispose and deterministic simulator IDs. Requires P2. | Normal flow, intent-before-effect, definite no-effect, performed/lost-ack, unknown and same-ID query tests. Accept no external OS action and no unknown replay. | Stop if simulator hidden state is read outside query API, or any shell/process/VM/network path appears. Defer all real backend adapters. |
| P4 — Recovery and fault injection | Restartable store, recovery queries, quarantine, resource reservations, deterministic crash points. Requires P1–P3. | Restart before/after each operation boundary, backend epoch mismatch, unknown worker and concurrent recovery tests. Accept unknown held/quarantined and no duplicate dispatch. | Stop on silent state repair, lost consumed grant, unsafe release, or false stop claim. Defer host power-loss claims. |
| P5 — Evidence publication | Staged synthetic files, content IDs, manifests, receipts and independent validator. Requires P2/P4 and evidence-directory ownership. | Missing/truncated/hash mismatch, DB/file split, disk exhaustion and interrupted publication tests. Accept sealed/incomplete distinction and no execution replay. | Stop on unverified bytes, automatic rerun or unsupported durability statement. Defer real worker evidence. |
| P6 — Integrated simulated qualification | Run all applicable SIMULATED PROTOTYPE and SIMULATED RECOVERY QUALIFICATION scenarios with independent evidence review. Requires P0–P5 and separate qualification authorization. | Machine-readable result per scenario, zero uncovered required scenario, concurrency and recovery report, independent review. Accept only if all required oracles pass and evidence is reproducible. | Stop on any failure, missing matrix entry, missing digest vector, or unreviewed scenario. Defer real backend, distributed and production qualification. |

No P-stage acceptance implies real process/VM containment, external key protection, production security, or power-loss durability.
