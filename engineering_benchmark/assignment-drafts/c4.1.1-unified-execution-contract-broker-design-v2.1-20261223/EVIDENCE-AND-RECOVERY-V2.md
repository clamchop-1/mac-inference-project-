# Evidence publication and recovery V2

Status: proposed nonproduction design; not a durability qualification. `EXECUTION-CONTRACT-V2.schema.json` defines event/runtime record shapes, `STATE-TRANSITIONS.json` defines state changes, and this document defines publication, chain verification and recovery behavior. Worker output is untrusted input.

## Evidence classes and claims

- **Worker-produced observations:** stdout/stderr, result files, exit status claims, resource samples. They may be incomplete, malicious, truncated or fabricated.
- **Trusted broker observations:** local admission, deadlines, cancellation requests, state decisions, and process of collecting/publishing evidence. They prove what the broker recorded, not necessarily what an external worker did.
- **Backend acknowledgements:** backend-supplied operation IDs, epoch, payload digest, and outcome. Their trust depends on the exact qualified backend identity and authentication channel.
- **Durable lifecycle records:** append-only events committed by the trusted broker. They establish broker observation/decision order, not external causal order.
- **Evidence artifacts:** immutable byte objects collected from workers/backends or produced by trusted collection. Each has size, content digest, media/type label, source identity and truncation/completeness status.
- **Manifest:** binds attempt/request/scope identity, backend and worker identity, required artifact inventory, artifact digests, operation/event references, expected-versus-present items, truncation, and publication facts.
- **Completeness, integrity, sealing, validation and QA:** independent facts. `SEALED` means a manifest and referenced bytes were committed according to the store protocol; it does not mean complete or correct. Independent validation verifies hashes, chain linkage, provenance and required observations. QA acceptance is a later independent decision.

## Attempt event-chain semantics

An event contains schema version, globally unique event ID, project ID, attempt ID, transition ID/type, authenticated producer identity, attempt-scoped durable sequence, optional external occurrence timestamp, broker receipt timestamp, database commit identity, previous event ID/digest, payload digest, chain metadata, and evidence references. Producer kind must be permitted by the referenced transition, and event_type must match that transition’s event name. Wall-clock fields are descriptive: external occurrence time is supplied by the backend, broker receipt time is captured on intake, and evidence publication time is recorded in the publication receipt after manifest commit. Durable sequence assigned in the local transaction orders broker records. None of these wall-clock values, broker arrival order, or publication time proves external causal order. Clock adjustment or rollback is retained as an observation; it never renumbers events or reorders the chain.

Proposed chain digest uses canonical encoding for event schema version 1: JCS under the same restricted domain in `CANONICAL-ENCODING.md`, with domain label `inspectaitrial.attempt-event-chain.v1`, SHA-256 lowercase digest. Hash input is a projection containing event schema/version, event ID, project ID, attempt ID, transition ID/type, producer, durable sequence, both timestamp fields with explicit null, commit ID, previous event ID/digest, payload digest, and ordered evidence refs. The `integrity.chain_digest` output is excluded from its own input. Genesis is sequence 1 with both previous-event fields null; later entries bind the immediately preceding event ID and digest. Event bytes and payload bytes are separately hashed.

Insertion allocates sequence, previous tip and event digest in one serializable attempt transaction with unique `(attempt_id, durable_sequence)` and globally unique `event_id`. Recovery verifies from genesis or a previously verified checkpoint. Same event ID/sequence and same digest is an idempotent duplicate. Same ID with different digest, same sequence with different ID, previous-tip mismatch, sequence gap, or two children of one tip is a conflict/fork and quarantines the attempt. Missing records remain missing; they are never synthesized from timestamps. Late/out-of-order observations append at the next broker sequence while preserving their external occurrence time and prior uncertainty. Reconciliation, not timestamp sorting, updates orthogonal facts.

Hash chaining detects accidental corruption, inconsistent local edits, and some forks when the trusted starting point is known. It does **not** authenticate the producer, prevent a privileged storage owner from recomputing the chain, detect replacement/rollback of the entire chain without an independently retained checkpoint, or provide nonrepudiation. A minimal simulated prototype uses no signing keys. Stronger deployments require a separately authorized design for checkpoint custody outside the broker store and possibly signatures/MACs, including authority, protected storage, rotation, revocation and disaster recovery. Do not imply these are available now.

## Evidence publication protocol

1. **Collect:** create a bounded read plan for the exact attempt and operation IDs. Record trusted collection intent. Treat worker/backend bytes as untrusted. Enforce per-stream and aggregate limits; explicitly record omitted, truncated, unavailable or late artifacts.
2. **Stage:** write each artifact to an attempt-scoped private staging location using exclusive creation and no-follow path handling. Staging is not publication. Reject unexpected objects and identity/path changes.
3. **Identify:** close and sync the staged file under the configured platform procedure, compute SHA-256 and byte count from actual bytes, and bind source, type, offsets, limits, truncation and collection provenance. A hash gives content identity, not source authenticity.
4. **Build manifest:** include immutable request/scope digest, project/attempt/request IDs, backend/configuration/epoch and worker identity, operation/event refs, required and present artifact inventories, sizes and digests, missing/truncated flags, evidence schema version, collection time, and publication state. Never include raw credentials.
5. **Publish bytes:** move/copy to immutable content-addressed storage within the same filesystem where possible; use atomic rename only where supported. Sync file and containing directory according to platform practice. Cross-filesystem copy is a new publication step and must reverify hash/size.
6. **Publish manifest and receipt:** durably publish the manifest, then commit an evidence-publication receipt and event referencing every artifact and manifest digest. A receipt is not assumed atomic with filesystem publication. Only after reconciliation may the record be marked sealed; it may still be partial or invalid.
7. **Independent reconcile:** a separate QA/evidence principal reads bytes, recomputes hashes, checks manifest completeness, event-chain link, backend/source identity, operation outcomes and required acceptance observations. It records validated/rejected/inconclusive. QA acceptance remains a separate transition.

## Interrupted publication and recovery

| Condition | Required classification and action |
|---|---|
| Expected artifact missing/truncated | Evidence PARTIAL/INCOMPLETE; append failure; retain execution outcome; no replay. |
| Hash mismatch, duplicate with different bytes, unexpected file | Integrity INVALID; quarantine; preserve both identities and investigate. |
| Partial manifest or write interruption | Do not seal complete. Resume only idempotent staging/publication by exact attempt/artifact identity; otherwise quarantine. |
| Artifact published but database receipt absent | Treat as orphan, verify hash and attempt binding, append recovery observation/receipt if authority permits; never infer worker result. |
| Database receipt committed but file missing | Mark unavailable/incomplete, retain receipt and reference; do not silently remove record. |
| Disk exhaustion or permission failure | Preserve known partial bytes and error, stop collection/publication, hold resources if process state uncertain; no workload rerun. |
| Storage corruption or irreconcilable event chain | Quarantine attempt/store scope, preserve forensic copy where possible, require independent recovery authority. |
| Broker interruption/host restart | Reopen database, verify event sequence/checkpoint and publication receipts; unresolved operation intents and evidence remain unknown/partial. |
| Lost publication acknowledgement | Query by immutable manifest/artifact ID; same-ID exact-byte retry only if publication store semantics are verified. Unknown result remains partial/quarantined. |
| Evidence cannot be reconciled | Mark INCONCLUSIVE/INVALID and quarantine; no automatic execution replay. A new run needs new authorization and attempt ID. |

Successful workload outcome and failed evidence publication coexist. Missing evidence never authorizes dispatch again. Any later execution is a distinct attempt with applicable authorization.

## SQLite and filesystem durability boundary

SQLite is a practical initial local adapter for a simulated broker, subject to later qualification. Use foreign keys, strict schema/migrations, unique constraints, serializable write transactions (single-writer admission/event commits), explicit busy/error handling, and a durability configuration selected and documented for the target platform. Candidate WAL plus `synchronous=FULL` requires platform-specific review; this document does not assert power-loss durability. Grant consume, logical reservation, attempt insertion, event sequence/tip allocation and durable operation intent share their specified local transaction boundaries. A known rollback means no committed local change; an ambiguous caller result is resolved by query, never by replay.

SQLite does not atomically publish a filesystem artifact or launch/terminate a backend worker. Filesystem sync/rename semantics, directory sync support, storage caches, hardware write barriers, database journal settings and power-loss behavior are assumptions pending qualification. If DB commit succeeds without file publication, retain a partial manifest. If a file publishes without receipt, reconcile by immutable content/attempt identity. If the backend acts without recorded acknowledgement, the operation is UNKNOWN and follows the existing same-ID reconciliation/quarantine protocol. Restart recovery never treats process exit or host restart as proof that a worker stopped.
