# Unified Execution Contract and Broker Lifecycle Design V2

Status: nonproduction design proposal. No broker implementation, conformance test, qualification test, workload, process, VM operation, or execution authorization was created by this package. V1 design/review remain frozen. All findings remain proposed corrections pending independent review.

## Artifact authority

`GRANT-SCOPE-FIELDS.json` defines request scope coverage; `CANONICAL-ENCODING.md` describes the proposed digest; `STATE-DIMENSIONS.json` defines state vocabulary/combinations; `STATE-TRANSITIONS.json` is the sole transition oracle; `STATE-INVARIANTS.md` defines invariants; `EXECUTION-CONTRACT-V2.schema.json` defines request and runtime records/events; `BACKEND-CAPABILITIES.schema.json` defines capability qualification identity. `EXTERNAL-OPERATION-PROTOCOL.md` is unchanged from Batch 1. Evidence, failure, threat, conformance and traceability documents explain or map these authorities without adding transitions.

## Progress checkpoint — Batch 5

Verified the Batch 4 receipt and every current identity it recorded, plus the explicit Batch 4 baseline hashes. Preserved the three existing Batch 5 update targets (README, closure and changes-from-V1) under `assignment-drafts/c4.1.1-v2-batch5-recovery-evidence-20261222/`. Seven requested Batch 5 artifacts were created. The V2 directory now has 23 files; no DESIGN-MANIFEST or GitHub checkpoint inventory exists yet.

The conformance inventory has 38 stable scenario IDs. Traceability maps seven HIGH/MEDIUM findings, all 27 invariants, all 34 transitions, and all 61 scope paths. Scenario implementation/execution/pass/independent-acceptance statuses are all false/not run. Scenario stage counts: 25 SIMULATED PROTOTYPE, 10 SIMULATED RECOVERY QUALIFICATION, 1 REAL BACKEND QUALIFICATION, 1 FUTURE DISTRIBUTED QUALIFICATION, and 1 FUTURE PRODUCTION DURABILITY QUALIFICATION.

**Matrix reconciliation:** `FAILURE-RECOVERY-MATRIX-V2.md` contains 25 data rows. Inspection against the Batch 4 required failure classes found all classes represented; some related classes share a row, including event conflict/fork and host restart/power loss. The stale invariant range now names INV-01–INV-27, and the 25 rows map to scenarios. No missing substantive failure class was identified; no scenario was fabricated.

Batch 5 also specifies a minimum synthetic-only broker, P0–P6 future implementation increments, V2 roadmap, open decisions, candidate lessons and static consistency results. No code or tests were run. RFC 8785 normative verification/digest vectors, dependency/version decisions, runtime durability, real capability evidence, remote credential revocation and exhaustive formal reachability remain open.

New/updated artifact identities:

- `DESIGN-CONFORMANCE-SCENARIOS.json`: `432ebbbd655dc464c9deccf8f06c33988d7872c2996a3f8d91f3e47ad202b490`
- `FINDING-SCENARIO-TRACEABILITY.json`: `1ce6734d81dbe4ee0acbe7181480b8e8b4415724065054d7767c558fe2f509ae`
- `SIMULATED-PROTOTYPE-SPECIFICATION.md`: `762ba68e02c544f22d0840e751c02be5c5b6bd453cb2f08e6d04e66161d81af1`
- `QUALIFICATION-ROADMAP-V2.md`: `5ffc4b8556b4be27495bfc10f89ea9ba7222cfd386245f22a67141f89a06203b`
- `OPEN-DECISIONS-V2.md`: `7e78aa6a72667b5f945104d2d65865fe6c1b4ea376c71b32ba9e4efc887289c6`
- `CANDIDATE-LESSONS-V2.md`: `20d3698f02db207152f440bea9a575318c63b329a9212b58fc7d315029b86c80`
- `STATIC-CONSISTENCY-REPORT.md`: `de2b02e889556c60861663b2af28f6c848e911a682a7aa52c3f26f484491ac66`
- `CHANGES-FROM-V1.md`: `f6dc56d3a06014c2910690540ff3a65921e08d6529be8d8761d10c44f69b060a`
- `REVIEW-FINDING-CLOSURE.json`: `06ecbf7c7787b5bebada4e9efac746236d41ea625f61872d6403668032ab7c9d`

Next gate: preserve/freeze the full V2 package inventory, independently reconcile the matrix discrepancy, perform focused independent V2 review, then prepare a complete GitHub checkpoint inventory. No GitHub write has occurred. Recovery receipts remain separate local evidence and must be explicitly considered in checkpoint scope.

Preserved dispositions: Stage A fixed AD01–AD10 only accepted and authorization consumed; Stage B HOLD / NOT EXECUTED and authorization UNISSUED / UNCONSUMED; Phase 4D.1B and Track B NOT ACCEPTED; Phase 4D.2 and live benchmark inference HELD; candidate skills CANDIDATE.

## Proposed next assignment

First resolve the failure-matrix inventory discrepancy under a separately scoped edit: confirm the intended 26th failure case and update the stale invariant range, or formally correct the expected count to 25; preserve the original matrix and map the accepted result to scenarios. Then freeze the complete V2 package and perform focused independent review of the HIGH/MEDIUM corrections, scenario oracles, traceability, and static report. Review acceptance must distinguish documented, statically checked, implemented, executed and independently accepted status; this package has no implemented or executed scenarios.

Proposed future GitHub checkpoint scope: complete frozen V1 design package and its manifest; complete frozen V1 independent review package and manifest; all 23 V2 files and applicable design manifests; Batch 1–5 recovery receipts and relevant preserved-original evidence; the independent V2 review package and manifest once available; and an explicit checkpoint inventory plus its final receipt. The inventory itself must be in the intended commit scope with its own self-hash excluded to avoid circularity. Exclude unrelated workspace/runtime files, credentials, models, VM images, and backup contents. No GitHub write is authorized by this checkpoint proposal.
