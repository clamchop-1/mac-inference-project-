# Recovery C1 operation-oracle record conventions

These conventions describe declarative expected records using the existing `EXECUTION-CONTRACT-V2.schema.json` `$defs.externalOperationRecord` and `$defs.externalOperationEvent`. They add no runtime fields and do not replace the contract.

## Fixture references and exact record sets

An oracle record projection uses the authoritative field names: `operation_id`, `attempt_id`, `project_id`, `operation_type`, `authorized_scope_digest`, `payload_identity`, `backend_id`, `backend_configuration_digest`, `backend_epoch`, `required_capability_qualification_refs`, `intent_id`, `intent_sequence`, `record_status`, `external_outcome`, `reconciliation_status`, `retry_eligibility`, `acknowledgement_id`, `evidence_refs`, `quarantine_disposition`, and `events`.

Values such as `fixture-ref:sc001/operation/allocate` are symbolic test-fixture bindings, not literal runtime field values, UUIDs, digests, or schema-valid serialized operation records. The future harness resolves each fixture reference to corresponding generated values and separately checks relational assertions such as sequence ordering. `expected_operation_records` contains only authoritative schema field names; scenario-level assertion metadata (such as `expected_immutable_operation_bindings`) is kept outside those record projections. Every event projection binds `event_id`, `event_kind`, `durable_sequence`, and `recorded_at`, plus applicable observation and acknowledgement fields. No digest is computed or invented by this design.

For SC-001, `expected_operation_records` separately projects each ALLOCATE, PREPARE, DISPATCH, and DISPOSE record, including its final `record_status`, `external_outcome`, `reconciliation_status`, `retry_eligibility`, acknowledgement, evidence, quarantine disposition, and ordered `events`. Invocation is represented by the `CALL_ATTEMPT_RECORDED` event; the observed outcome, acknowledgement receipt, durable acknowledgement, and reconciliation are separately asserted. `expected_immutable_operation_bindings` lists immutable intent-time schema fields and is assertion metadata, not a runtime record extension.

Every operation-bearing scenario compares these sets independently:

1. `expected_preexisting_operation_record_ids`: exact set before scenario inputs.
2. `expected_new_operation_record_ids`: exact records created by this scenario.
3. `expected_final_operation_record_ids`: exact set after the scenario, equal to the surviving pre-existing set plus the expected new set, subject to explicitly specified retirement semantics.
4. `expected_operation_records`: complete field assertions for every final record, including immutable intent fields, final outcome, acknowledgements, reconciliation, retry and quarantine disposition, evidence references, and all operation events.

A missing, duplicate, unexpected, or mutated operation record fails the oracle. The latest operation is never a substitute for full-set comparison. `expected_preexisting_operation_record_ids=[]` means the initial set is asserted empty; it is not an unspecified placeholder.

## Event order and no-operation cases

Transition events are compared as an exact ordered delta using the existing transition IDs and event names. Each operation record's `events` are compared in their exact operation-local order using schema `event_kind`, `durable_sequence`, `observed_outcome`, acknowledgement fields, and evidence binding. Global ordering assertions bind each operation intent to its call marker, result, acknowledgement, and later transition events.

For a no-operation case, state explicitly whether the initial operation-record set is empty or pre-existing, whether the final set must remain unchanged, and whether new events are forbidden. Denial-audit events are separate from external-operation records and may be allowed only where existing policy requires them. Never infer that an empty operation set means no audit event.

## Simulator-private and broker-visible facts

Simulator-private effect truth is available only to an independent test assertion. It is not passed to the broker. Broker-visible observations are limited to the external-operation acknowledgements, receipts, or qualified query results permitted by the contract. Durable broker operation records and transition events are compared separately. A simulator assertion that an effect occurred does not change a broker-visible `UNKNOWN` result unless an authorized observation or reconciliation establishes the outcome.
