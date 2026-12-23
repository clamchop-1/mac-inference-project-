# Recovery C2 scenario correction plan

Inventory: `SCENARIO-ORACLE-INVENTORY-C2-B.json`. It covers 38 scenario IDs and 68 explicit case variants. C1's SC-001 correction remains preserved. C2 statically completes SC-002, SC-011, and SC-017, with SC-005-A/B complete and SC-005-C deferred. It does not close V2-ORACLE-01.

## Internal checkpoints

- **C2-A:** SC-002 has three complete variants. SC-005 has three explicit variants: A/B have exact empty operation sets, zero backend calls, no consumption/admission, and T01/T02 deltas; C retains denial/no-disclosure/no-operation constraints but is deferred because the T01/project-authorization durable boundary is unspecified. Five of six case branches have complete oracles.
- **C2-B:** SC-017; failure before durable T05 intent, after T01/T03/T04. The only new events are REQUEST_RECEIVED, VALIDATION_ACCEPTED, and ADMIT_CONSUME_AND_RESERVE. No operation record or backend call is permitted.
- **C2-C:** SC-011; one validated admission and one grant consumption. An authorized identical replay returns the original request/attempt without a second event, attempt, consume, operation record, or backend call.

## Remaining bounded groups

| Group | Scenario IDs | Status and reason |
|---|---|---|
| C2-A remainder | SC-003, SC-005-C, SC-006, SC-007 | Defer: admission-guard failure event, concurrent loser identity/audit behavior, and unauthorized cross-project denial persistence are not explicitly determined by the transition model. |
| C2-B remainder | SC-008, SC-009, SC-010, SC-012, SC-015 | Defer: input-to-request/event mapping, per-path mutation identities, conflict audit representation, or retained record identities are incomplete. |
| C2-C remainder | SC-014, SC-016 | Defer: running/cancelled attempts require exact pre-existing operation records and per-attempt event ordering. |
| C3 interrupted/nonperformance | SC-004, SC-018, SC-020, SC-021 | Full schema-keyed operation records and exact case-local sets; preserve Recovery A policy. SC-021 also needs case-local state resolution. |
| C3 acknowledgement/restart | SC-022, SC-038 | Exact pre-existing operation identity, acknowledgement facts, and query provenance. |
| C4 termination/timeout | SC-019, SC-023, SC-024 | Resolve scenario-local trigger/state contradictions before oracle correction; no authoritative contract edits authorized. |
| C4 evidence interruption | SC-025, SC-026, SC-027, SC-028 | Exact unchanged operation set, evidence event delta, and restart/chain facts. |
| C5 capability/credential/shared backend | SC-030, SC-031, SC-032, SC-033, SC-034 | Separate permitted safety operations from prohibited workload operations and bind per-attempt records. |
| C6 future qualification | SC-035, SC-036, SC-037 | Declarative only; no simulated-prototype operation or runtime qualification. |

Complete operation-oracle scenarios after C2: SC-001, SC-002, SC-011, SC-017, and SC-029. SC-005 remains partial because SC-005-C durable state/event is underdetermined. All implementation, execution, pass, and independent-acceptance states remain false/not run. This plan is a partial static checkpoint.
