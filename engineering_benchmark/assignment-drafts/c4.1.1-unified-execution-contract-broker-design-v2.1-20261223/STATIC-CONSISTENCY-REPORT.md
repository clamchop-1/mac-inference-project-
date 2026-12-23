# V2 static consistency report — Batch 5

Status: declarative inspection only. No scenario was implemented, executed, passed, or independently accepted. No runtime behavior, power-loss durability, OS containment, or exhaustive formal reachability is claimed.

## Inventory and checks performed

The V2 directory currently contains 23 files: the contract, schemas, scope and encoding authorities, state model, external-operation protocol, broker prose, capability schema, evidence and failure recovery, threat model, closure/checkpoint, changes-from-V1, plus the seven Batch 5 artifacts. All seven requested Batch 5 artifacts exist. No package manifest or final GitHub checkpoint inventory is created in this batch.

Static checks performed: parse all JSON artifacts; require unique transition IDs; compare event-schema transition enum to `STATE-TRANSITIONS.json`; resolve transition invariant IDs against all 27 invariant rows; compare all request-schema paths recursively with the 61 grant-scope paths; check scenario IDs and mandatory scenario fields; check each scenario’s transition/invariant/finding references; check scenario state tokens against declared dimensions; check qualification-stage/status vocabulary; compare traceability scenario IDs to the scenario inventory; and compare failure-matrix mapping to actual table rows. The 25 rows were also compared against the failure classes explicitly required by the Batch 4 assignment; no omitted required class was identified. No code/tests were run.

## Results

| Area | Result |
|---|---|
| JSON syntax | All JSON design/traceability artifacts parse. |
| Request schema and grant scope | All 61 request paths remain covered. Runtime event, operation, evidence and capability-lifecycle records remain distinct from the request projection. |
| Grant and canonicalization | Envelope and scope digest remain distinct; no canonical digest vectors are asserted. RFC 8785 normative conformance remains a prerequisite. |
| State/transition/invariant references | 34 unique transitions; 27 invariant rows; all transition IDs appear in attempt-event schema and all declared invariant references resolve. This is a structural/reference check, not exhaustive reachability. |
| Scenarios | 38 unique scenario identities; all scenarios contain required fields and explicit expected state/oracle; all 27 invariants and 34 transitions have at least one scenario reference. All implementation/execution/pass/acceptance statuses are false/not run. |
| Findings | Seven HIGH/MEDIUM findings map to scenario IDs. Finding treatment remains proposed, not independent acceptance. |
| Failure matrix | **Reconciled:** the matrix contains 25 data rows, not 26. Comparison against the Batch 4 required failure classes finds every listed class represented; related cases are combined in rows such as event sequence conflict/fork and host restart/power loss. The stale invariant range is corrected to INV-01–INV-27 and traceability maps all 25 rows. No additional substantive row is required. |
| Event chain | Schema and evidence prose define event identity, sequence, hash chain, fork/gap behavior and limits. No protected checkpoint/key infrastructure exists; privileged full-chain replacement remains possible. |
| Capability qualification | Separate result and validity axes, qualification evidence/scope/identity and invalidation rules are documented. Runtime qualification is absent; remote credential-provider revocation is unsupported. |
| Prototype | Proposed modules and SQLite boundaries align with operation/state records. Existing V1 digest helper is explicitly excluded as an unverified JCS implementation. No source code or migration exists. |
| Holds | README/roadmap preserve Stage A, Stage B, Phase 4D.1B, Track B, Phase 4D.2 and live inference dispositions; no authorization was issued. |

## Requirement status distinction

Design requirements are documented and scenarios are specified. Scenario implementation: **NOT IMPLEMENTED**. Scenario execution: **NOT EXECUTED**. Scenario pass status: **NOT PASSED**. Independent acceptance: **NOT ACCEPTED**. GitHub save: **NOT PERFORMED**.

## Unresolved dependencies

1. Correct the failure-matrix count/content discrepancy and stale invariant range under a separately authorized bounded edit; do not invent the missing row in traceability.
2. Verify RFC 8785 against authoritative normative text and produce independently reviewed known-answer digest vectors before P0 canonicalization acceptance.
3. Decide Python/dependency/schema-validator versions and SQLite configuration before implementation.
4. Protect external event-chain checkpoints and qualify real storage/credential/backend properties before real backend use.
5. Complete independent V2 design review. These limitations do not require reopening architecture selection.

## Proposed next gate

Resolve the failure-matrix count and stale invariant-range mismatch with a separately authorized bounded edit, then freeze and independently review all 23 V2 artifacts. The focused reviewer must check each HIGH/MEDIUM finding, matrix/scenario/invariant/transition/scope traceability, exact schema/state semantics, and explicitly distinguish static design from runtime acceptance. A future GitHub inventory should include complete frozen V1 and V1-review packages with manifests, complete V2 with manifests, relevant Batch 1–5 recovery receipts and preservation evidence, the independent V2 review when available, and the inventory itself with noncircular hash accounting. No remote write is proposed in this batch.
