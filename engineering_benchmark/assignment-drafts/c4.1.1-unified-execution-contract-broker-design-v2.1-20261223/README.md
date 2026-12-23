# Unified Execution Contract and Broker Lifecycle Design V2

Status: nonproduction design proposal. No broker implementation, conformance test, qualification test, workload, process, VM operation, or execution authorization was created by this package. V1 design/review remain frozen. All findings remain proposed corrections pending independent review.

## Artifact authority

`GRANT-SCOPE-FIELDS.json` defines request scope coverage; `CANONICAL-ENCODING.md` describes the proposed digest; `STATE-DIMENSIONS.json` defines state vocabulary/combinations; `STATE-TRANSITIONS.json` is the sole transition oracle; `STATE-INVARIANTS.md` defines invariants; `EXECUTION-CONTRACT-V2.schema.json` defines request and runtime records/events; `BACKEND-CAPABILITIES.schema.json` defines capability qualification identity. `EXTERNAL-OPERATION-PROTOCOL.md` records operation boundaries and Recovery A retry/revocation rules. Evidence, failure, threat, conformance and traceability documents explain or map these authorities without adding transitions.

## Progress checkpoint — Batch 5

Verified the Batch 4 receipt and every current identity it recorded, plus the explicit Batch 4 baseline hashes. Preserved the three existing Batch 5 update targets (README, closure and changes-from-V1) under `assignment-drafts/c4.1.1-v2-batch5-recovery-evidence-20261222/`. Seven requested Batch 5 artifacts were created. The V2 directory now has 23 files; no DESIGN-MANIFEST or GitHub checkpoint inventory exists yet.

The conformance inventory has 38 stable scenario IDs. Traceability maps seven HIGH/MEDIUM findings, all 27 invariants, all 35 transitions, and all 61 scope paths. Scenario implementation/execution/pass/independent-acceptance statuses are all false/not run. Scenario stage counts: 25 SIMULATED PROTOTYPE, 10 SIMULATED RECOVERY QUALIFICATION, 1 REAL BACKEND QUALIFICATION, 1 FUTURE DISTRIBUTED QUALIFICATION, and 1 FUTURE PRODUCTION DURABILITY QUALIFICATION.

**Recovery A matrix reconciliation:** `FAILURE-RECOVERY-MATRIX-V2.md` contains 27 data rows, including FM26 post-consumption revocation and FM27 retry denial. Recovery A maps these to affected scenarios and the updated transition/invariant traceability. Full package traceability and oracle completion remain pending.

Batch 5 also specifies a minimum synthetic-only broker, P0–P6 future implementation increments, V2 roadmap, open decisions, candidate lessons and static consistency results. No code or tests were run. RFC 8785 normative verification/digest vectors, dependency/version decisions, runtime durability, real capability evidence, remote credential revocation and exhaustive formal reachability remain open.

Recovery A current artifact identities (SHA-256):

- `STATE-TRANSITIONS.json`: `794f5eb2acb5068f1075934acc9d9d331e6e06395163b0afc0d07d1f84667789`
- `STATE-DIMENSIONS.json`: `2e010d1c54b552326493fb40c4bdc164e0ce45efdc75b137badd823c3066296e`
- `STATE-INVARIANTS.md`: `5f5fa9c214095fd2a5bfc48be1612de1c8c85a8c68a6ec84fc0c9a20fc32884e`
- `EXTERNAL-OPERATION-PROTOCOL.md`: `b44dda1a5bdfc83c00bf34ac6188b980d7cccf47c912148a3f51f2f8f206b746`
- `BROKER-STATE-MACHINE-V2.md`: `ac36a344e2b296cd98b6636f8b3a7ad2a83feb2874437a2c6e4620e11f67a359`
- `EXECUTION-CONTRACT-V2.md`: `879a46acda1f942ac15c4499e3d7eb6ea3738599dbcf3a12be5470bf9dcd1832`
- `EXECUTION-CONTRACT-V2.schema.json`: `09adf2df7ce89cd40de2fb12b672011fe45bcd7a93349f9055588d2fed411faa`
- `FAILURE-RECOVERY-MATRIX-V2.md`: `ad4e1fad1d2e764788f852a8d4b806723fcff886f7fd55f41c5cda1c1a82e98f`
- `DESIGN-CONFORMANCE-SCENARIOS.json`: `e77d72275e54db080b99f418f57f03bdbe284a501587d6896633d371138abd6d`
- `FINDING-SCENARIO-TRACEABILITY.json`: `80f81afd6145e820bf9b331fa5f65ea1a7b8353ac9a3f363c70148ac8b0d8093`
- `REVIEW-FINDING-CLOSURE.json`: `2c1df810597837aab85e9a04956ce7159b4d2147efd25feab504028a87a9c7ff`

Next gates: Recovery B addresses the remaining capability classification cases. Recovery C completes per-operation scenario oracles, full traceability reconciliation, and canonical vector review. Final package freeze and independent acceptance remain pending. No checkpoint is authorized for publication.

Recovery A is a partial static reconciliation for REV-01 and RETRY-01 only. It remains `CORRECTION PROPOSED`, is not independently accepted, and does not freeze the V2.1 package. Revocation and same-attempt workload retry rules are reconciled in the Recovery A evidence receipt. CAP-01, general ORACLE-01 completion, full scenario reconciliation, canonical vectors, dependency/runtime prerequisites, and final package freeze remain deferred.

## Recovery B capability classification checkpoint

The permitted platform-family values remain `MACOS`, `LINUX`, `WINDOWS`, and `SIMULATED`. The schema's two conditional classification constraints were verified and preserved byte-for-byte. Contract prose now requires independent fail-closed semantic validation of backend/configuration/platform/image/isolation/qualification identity, qualification status and validity, capability scope, expiry/invalidation, trusted provenance, and requested execution class. The synthetic-only prototype cannot grant real execution authority from a schema-valid real-platform record.

SC-029 now contains 23 case variants for positive and negative classification, missing/unknown/unsupported families, simulated-to-real denial, real-record synthetic-prototype denial, and invalid/mismatched qualification and scope. Each case has its own expected decisions and state, an empty operation-record set, and case-specific event behavior. Scenarios remain declarative and not run.

Recovery B current artifact identities (SHA-256):

- `BACKEND-CAPABILITIES.schema.json` (preserved): `fdabd4c5f180437fd6345ab37039d96597fcc669861b240d7167bd8eb1d81d63`
- `EXECUTION-CONTRACT-V2.md`: `3596542e15571d40e9b1b7ea1bde0cf2bb1665db778054efd4d4cc076ed365de`
- `DESIGN-CONFORMANCE-SCENARIOS.json`: `e204aed984983bb46c3623ee4e2bf2030131ab87712a92eedd525c84f9ce9025`
- `FINDING-SCENARIO-TRACEABILITY.json`: `c27884d2e36eedfe281a5fd1521a8651318c5794d2e176502665df0d8d3a3fec`
- `REVIEW-FINDING-CLOSURE.json`: `73bd975536bbee568a664f3be3974f9e9d7a7f94d67756279bdfc44c0e799d10`

Recovery B remains a partial correction checkpoint and is not independent acceptance. Recovery C remains responsible for general per-operation scenario oracles, full scenario reconciliation, and canonical-vector review. No publication is authorized.


## Recovery C1 scenario-oracle checkpoint

Recovery C1 inventories all 38 scenario IDs and 65 explicit case variants. Its first bounded correction is SC-001 only (zero case variants): the stray TERMINATE observation was removed and the normal path now specifies exact ALLOCATE, PREPARE, DISPATCH, and DISPOSE record projections, exact record sets, per-operation event order, global transition-event order, and a simulator-private/broker-visible fact boundary. SC-029's 23 Recovery B variants remain unchanged. This is a declarative static correction; no scenario was implemented, executed, or passed, and UEC-HIGH-03 / V2-ORACLE-01 remains open.

The inventory, record conventions, correction plan, and Recovery C1 receipt are in `engineering_benchmark/evidence/c4.1.1-v2.1-recovery-c1-evidence-20261223/`. Later groups must address authorization/no-operation cases, ambiguous operations and recovery, cancellation/timeout, evidence interruptions, future qualification scenarios, and scenario-local contradictions in SC-019, SC-021, SC-023, and SC-024 without changing authoritative contract semantics.


## Recovery C2 authorization and no-operation checkpoint

Recovery C2 statically corrects SC-002, SC-011, and SC-017, and partially corrects SC-005. Five case variants have complete authorization and denial outcomes, exact operation-record sets, zero backend-call assertions, and case-specific event expectations. SC-005-A/B have exact outcomes; SC-005-C remains deferred because contract prose requires project authorization before lookup/response while T01 specifies caller authentication and request/attempt insertion without stating that authorization boundary. SC-011 specifies one validated admission and an authorized same-content replay returning the same attempt without a second consume or event. SC-017 specifies failure before durable ALLOCATE intent after admission, with no operation record or backend call.

The successor inventory now records 38 scenario IDs and 68 explicit variants. SC-001, SC-002, SC-011, SC-017, and SC-029 are operation-oracle complete as static specifications; SC-005 is partial. V2-ORACLE-01 remains open; 33 scenario IDs remain incomplete or deferred. Recovery C2 did not change authoritative contract or state-model artifacts and did not execute tests. Evidence is in `engineering_benchmark/evidence/c4.1.1-v2.1-recovery-c2-evidence-20261223/`.


## Recovery C3 authorization ordering and stage readiness

T01 now requires authenticated caller identity and requested-project authorization before any protected request/idempotency lookup, request/attempt persistence, or protected response. Failed project authorization does not enter T01 and creates no project execution-state record; the denial is opaque and independent of target-record existence. Any optional security audit is separately authorized and out of band, with no audit event type or payload defined here. Project access alone does not consume a grant or reserve resources. SC-005-C now compares existing-record and absent-record fixtures with no execution-event delta, empty operation sets, zero backend calls, no disclosure, and unchanged/absent target state.

The nonproduction Recovery C3 evidence directory contains `STAGED-SCENARIO-READINESS.json` and the successor stage plan. P0 scope is limited to strict parsing, typed records, schema/semantic validation, 61-path scope projection, canonical encoding/digest, and synthetic fixtures. Transactional admission is P1; no implementation is authorized by this checkpoint. P0 acceptance prerequisites remain pending. All other scenario oracle work remains assigned to its earliest applicable stage; integrated P6 still requires all applicable simulated scenarios and independent acceptance.
