# State invariants V3

Authority: `STATE-DIMENSIONS.json` names dimensions and combinations; `STATE-TRANSITIONS.json` is the only transition oracle; `EXECUTION-CONTRACT-V2.schema.json` defines records. Invariants below constrain those transitions and do not add transitions. Verification methods are proposed future static or simulated-broker tests, not executed here.

| ID | Applicable records / required condition | Prohibited condition | Enforcer and failure disposition | Transitions | Future verification |
|---|---|---|---|---|---|
| INV-01 | Operation record; durable intent exists before any side effect | side effect without intent | Broker transaction gate; block/quarantine | T05,T07,T09,T13,T22 | fault injection before call |
| INV-02 | Grant is consumed by T04; each workload side-effect intent is serialized against revocation/cancellation, and a prior stop decision blocks it | allocation/preparation/dispatch after earlier stop decision | Broker authority; block and reconcile | T04,T05,T07,T09,T11,T29,T30,T31 | revoked/expired grant scenarios |
| INV-03 | Consumption is immutable historical fact | consumed becomes reusable/unconsumed | durable authorization ledger; quarantine on conflict | T04,T19 | recovery monotonicity |
| INV-04 | Unknown operation remains unknown until durable reconciliation | unknown treated as nonperformance | broker reconciler; quarantine | T06,T08,T10,T14,T23,T19,T26 | lost acknowledgement scenario |
| INV-05 | Ambiguous dispatch cannot start a new dispatch | automatic duplicate dispatch | broker; quarantine unless exact qualified idempotent same-op query proves status | T09,T10,T19 | dispatch ack loss |
| INV-06 | Cancellation requested and confirmation are distinct | request implies stopped/cancelled | broker/backend observer; retain pending | T11,T13,T14 | cancel/dispatch race |
| INV-07 | Timeout is a broker disposition | timeout implies termination | lifecycle owner; request termination and retain unknown | T12,T13,T14 | timeout with lost worker handle |
| INV-08 | Workload completion and containment are independent facts | completion implies verified containment | evidence reconciler; unknown/quarantine | T15,T19,T20 | completion with containment unknown |
| INV-09 | Seal, completeness, integrity and validation are separate | sealed implies complete/correct | evidence authority; mark invalid/incomplete | T17,T18,T19 | partial publication |
| INV-10 | QA acceptance requires sealed, complete, integrity-valid evidence and independent reconciliation | execution success implies QA acceptance | independent QA principal; reject/inconclusive | T25 | QA evidence predicate |
| INV-11 | Unknown/unsupported containment or observed violation blocks reuse | automatic worker reuse | backend authority; quarantine | T19,T20,T21 | reuse rejection |
| INV-12 | Quarantined worker receives no work | dispatch/reuse while quarantined | broker; reject | T20,T21 | dispatch while quarantined |
| INV-13 | Disposed worker identity is terminal | new work assigned to disposed identity | broker; reject | T23,T24 | disposed identity replay |
| INV-14 | Required capabilities are VERIFIED for exact qualification identity | proposed/unknown/unsupported/failed satisfies requirement | admission gate; reject | T04,T05,T07,T09 | capability mismatch |
| INV-15 | Scope digest and authenticated grant envelope match immutable request | changed scope inherits grant | authorization authority; reject/new grant required | T04,T19 | mutation matrix |
| INV-16 | Recovery retains consumed status and all prior observations | recovery erases history | durable ledger; quarantine on missing/corrupt records | T19,T26 | crash recovery |
| INV-17 | Duplicate/late observations append idempotently and cannot reverse historical facts | conflicting duplicate silently overwrites | event authority; quarantine conflict | T19,T26,T27 | duplicate and reorder scenarios |
| INV-18 | Quarantine release requires independent authorized decision and sufficient evidence | agent clears own quarantine by generated explanation | operator/independent security authority; remain quarantined | T21 | unauthorized release rejection |
| INV-19 | Successful reconciliation requires every required operation resolved | success with unresolved operation | reconciler; quarantine/inconclusive | T19,T24,T25 | unresolved-op closure attempt |
| INV-20 | Simulated outcomes are typed simulation facts only | simulation qualifies real backend | capability authority; reject cross-kind qualification | T04,T25 | simulated/real identity mismatch |
| INV-21 | Backend operation identity is unique per attempt and type; payload/config/epoch immutable after intent | operation ID reuse with changed payload or backend | broker store; conflict/quarantine | T05,T07,T09,T13,T22,T27 | collision mutation |
| INV-22 | Broker sequence orders durable decisions; external occurrence time is only an observation | arrival/time order rewrites side-effect order | event authority; preserve and reconcile | T11,T12,T15,T19,T26 | out-of-order events |
| INV-23 | Resource release requires all operations resolved and worker lifecycle safe | release while worker/op state unknown | scheduler authority; hold resources | T19,T23,T24 | unresolved resource release |
| INV-24 | No cross-project idempotency or operation lookup leaks records | tenant collision exposes other project | broker authorization filter; reject opaque conflict | T01,T04,T27 | cross-tenant collision |
| INV-25 | Evidence and worker observations are untrusted until validated | workload-produced evidence changes authority/state directly | evidence validator; quarantine invalid data | T16,T17,T18,T19,T20,T25 | forged output evidence |

Where transition outcomes are unknown, quarantine is a safe disposition, not evidence that termination occurred. No invariant claims deterministic OS process or VM termination.

| INV-26 | Capability invalidation blocks new workload side effects; narrow termination/quarantine safety authority remains available | invalid capability used for new allocation/preparation/dispatch or invalidation blocks necessary termination | Broker/capability authority; quarantine and stop path | T05,T07,T09,T14,T20,T32 | invalidation at lifecycle-stage scenarios |
| INV-27 | Credential revocation request and confirmation are distinct; revoked scope does not imply worker stopped or secret erased | unconfirmed revocation reported as complete or worker reused with unknown credential state | Trusted credential authority; retain quarantine | T22,T23,T33,T34 | revocation ack loss and worker-retirement scenarios |
