# Scenario oracle review

## Structural and semantic review

The frozen inventory contains 38 unique IDs. All required top-level scenario fields are present, including combined `principal_tenant` and `request_attempt_identity` objects. Initial and expected state values inspected against `STATE-DIMENSIONS.json` are valid. Finding, invariant, transition, failure-matrix and scope references resolve. All 27 invariants, 34 transitions, seven HIGH/MEDIUM findings, 25 reconciled matrix rows and 61 scope paths have mappings. Positive and negative cases are both represented.

The reviewed examples include successful and failed admission; replay and tenant isolation; canonical ambiguity and mutation; definite nonperformance and ambiguous external effects; cancellation/completion races; publication failure; chain fork; capability invalidation; worker quarantine; simulated-vs-real capability; distributed grant and production durability boundaries.

## Oracle quality

Expected durable states, authorization disposition, worker/containment/evidence/QA/resource outcomes, recovery permissions and pass/fail text are populated for every scenario. The defined state values are valid. Null external-operation disposition is appropriate where no operation is expected. Empty event arrays appear in scenarios whose test setup is primarily state/query-driven; implementation fixtures should make “no events” explicit to avoid confusing it with omitted test input.

Several pass/fail strings use a shared generic comparison rule. This is not circular by itself because the scenario also records expected values, but P0–P6 implementation tests should compile those values into explicit per-field assertions. Scenarios covering multi-operation lifecycles should assert every operation record, not only the `latest_operation` summary. This is a test-authoring refinement, not an architecture blocker.

## Boundaries

The 38 scenarios are specifications only. Stage labels distinguish simulator work from real backend, distributed, and production durability work. No simulated oracle can prove real containment, power-loss durability, protected checkpoint integrity, Windows capability, or independent QA acceptance. SC-035–SC-037 are future qualification requirements and must not be required for simulator acceptance.
