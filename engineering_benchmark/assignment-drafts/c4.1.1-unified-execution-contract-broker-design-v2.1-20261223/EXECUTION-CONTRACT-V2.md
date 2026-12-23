# Execution contract V2 — reliability and evidence supplement

This is a nonproduction design. Request syntax is defined by `EXECUTION-CONTRACT-V2.schema.json`; the 61-path grant projection by `GRANT-SCOPE-FIELDS.json`; canonicalization by `CANONICAL-ENCODING.md`; state transitions by `STATE-TRANSITIONS.json`. `EVIDENCE-AND-RECOVERY-V2.md`, `FAILURE-RECOVERY-MATRIX-V2.md`, and `THREAT-MODEL-V2.md` explain the reliability/security model without adding transitions.

## Tenant-scoped identity and replay

Treat received request bytes and fields as untrusted. A bounded parser may identify the requested project scope, but no protected lookup, idempotency lookup, request/attempt persistence, or protected response may occur until the caller is authenticated, a trusted principal identity is established, and access to the requested project is authorized. T01 begins only after that project authorization succeeds. If it fails, no T01 request or attempt execution-state record is created and the opaque denial is independent of target-record existence. An optional security audit may be recorded only through a separately authorized audit mechanism outside project execution state; this contract defines no audit event type or payload. Project access alone does not validate or consume a grant and does not reserve execution resources. An idempotency key is a locator inside an authorized tenant namespace, never a bearer credential. The uniqueness tuple is `(project_id, principal_id, agent_id, idempotency_key)`. Request IDs, grant IDs, attempt IDs, operation IDs, event IDs, and allocation IDs are globally collision-checked identifiers; lookup responses are still authorization and project filtered. Worker IDs are scoped by `(backend_id, backend_epoch, worker_id)` and are never exposed across projects.

| Identity | Uniqueness boundary | Replay rule |
|---|---|---|
| Project/tenant | Globally unique authority ID | Authorization required for every access |
| Principal, agent | Globally unique within their identity authority; membership scoped to project | Current membership/role checked before lookup |
| Idempotency key | Project + principal + agent tuple | Same canonical request digest returns the same request/attempt only after access check; changed digest is an opaque conflict |
| Request ID | Globally unique | Same content and authorized owner is idempotent; different content conflicts and is audited |
| Attempt ID | Globally unique, one per admitted attempt | Duplicate ID cannot create a second attempt; matching authorized record may be returned, otherwise opaque denial |
| Grant ID | Globally unique, single-use | Atomic consumed marker and attempt mapping; never reusable after retention expiry |
| External operation ID | Globally unique; additionally unique within attempt/type | Same identity and same immutable payload is replay/query only; changed payload/backend is conflict and quarantine |
| Event ID | Globally unique | Same payload digest is idempotent; conflicting duplicate quarantines |
| Worker allocation | Backend + backend epoch + worker identity; assignment unique to one attempt | A worker handle is not an authorization token; verify project and assignment before use |

In one serializable transaction enforce unique `(project,principal,agent,idempotency_key)`, unique request ID, attempt ID, grant consumption, grant-to-attempt mapping, and monotonic attempt sequence. Concurrent contenders serialize: one commits; the other reads the committed result only after caller authorization, or returns a nonrevealing conflict. Grant consumption cannot be deleted or rolled back after commit. Repeated cancellation appends at most one effective request while preserving each caller event; duplicate completion notifications deduplicate by event ID and digest. Duplicate recovery reads are safe and side-effect-free; any backend query follows the operation protocol and same operation identity.

Cross-project collisions return the same opaque denial shape whether an identifier exists or not. Do not expose project existence, evidence references, worker IDs, operation IDs, digest values, or conflict detail to an unauthorized caller. An authorized idempotent replay has matching principal/project scope and content; an unauthorized cross-project lookup is not replay, even with the same key.

For the initial local simulated broker, retain idempotency and authorization tombstones for the lifetime of the project store; never automatically expire them. Future compaction may move full records to protected archival storage, but must retain globally unique tombstones and the irreversible grant-consumption mapping. If archival retention or lookup cannot be verified, reject admission rather than make the identity appear new. Deletion never resets a consumed grant.

## Event ordering reference

Attempt event IDs are globally unique and event sequence is unique and monotonically allocated within the attempt in a transaction. Durable sequence is causal order for broker decisions, not a claim about external occurrence. External occurrence time, broker receipt time, commit time, and evidence publication time are separately recorded. Hash-chain design and limits are in `EVIDENCE-AND-RECOVERY-V2.md`; event arrival order never replaces transition ordering in `STATE-TRANSITIONS.json`.

The existing request schema remains the authorization-bound request. Runtime events, operation records, capability lifecycle observations, and evidence manifests are separate record types and are not silently added to the grant projection. Batch 1 external intent/tri-state rules and Batch 2 scope digest semantics remain in force.

## Revocation and retry constraints (Recovery A)

A consumed grant remains consumed after revocation. T30 must serialize with T04 and every ALLOCATE, PREPARE, or DISPATCH intent transaction on grant and attempt records; the first committed transaction wins. Revocation first rejects admission. Revocation after consumption atomically records REVOKED and a durable stop disposition for every affected nonterminal attempt, preventing any later workload-producing intent. Existing committed intent records remain valid historical records and must be reconciled. No local database transaction atomically controls an already committed external invocation.

Do not classify an operation as NOT_ATTEMPTED from absent acknowledgement or absent call marker. T35 suppression requires durable operation-bound proof that the invocation gate was never crossed. Otherwise preserve the observed or unknown outcome. Cancellation is not termination, containment, or resource release. Safety operations remain separately authorized.

The initial simulated prototype does not support same-attempt ALLOCATE, PREPARE, or DISPATCH retry, including after definite nonperformance. Preserve original intent, outcome, and consumed authorization; reconcile and follow existing close/retire and T28 release rules. Ambiguous allocation remains quarantined with reservations held. A status query is not replay. A new execution requires a distinct attempt and applicable new authorization. Any future workload retry requires a separately reviewed design.

## Capability classification and admission validation (Recovery B)

`BACKEND-CAPABILITIES.schema.json` permits `os_family` values `MACOS`, `LINUX`, `WINDOWS`, and `SIMULATED`. It constrains `simulated=true` to `SIMULATED` and `simulated=false` to one of the three explicitly listed real families. A record that passes JSON Schema is only structurally valid; semantic consistency, trusted qualification, and authorization for a particular request are separate decisions.

Before capability admission, the future validator must independently fail closed on: (1) `simulated`/platform-family consistency; (2) exact backend ID and implementation identity; (3) exact backend configuration digest and qualification ID/digest; (4) exact platform, worker-image, and isolation-policy identity; (5) `qualification_status=VERIFIED` and `validity.status=CURRENT`; (6) presence and match of the required capability and its scope; (7) expiry, refresh-due, invalidation, supersession, and revocation conditions at trusted evaluation time; (8) trusted qualification-authority provenance rather than a backend/model self-claim; and (9) compatibility with the request’s execution class. Missing, unknown, unsupported, contradictory, stale, invalidated, mismatched, or untrusted facts reject applicable admission.

A simulated qualification can satisfy only simulated execution. It never satisfies a real execution requirement. A consistent real-platform record may be parsed and classification-validated as data, but the synthetic-only prototype must reject real execution authority even when that record is structurally valid and advertises a required capability. Capability validation alone neither consumes a grant nor creates an attempt or operation intent. No backend is qualified by this specification.
