# Focused Qwen4 review — P0-B runtime failure corrections

Review only the two confirmed runtime-failure causes and their corrections. Do not execute tests, import modules, or reopen the overall P0-B architecture.

## Evidence to inspect

- `ROOT-CAUSE-MATRIX.json`: seven actual tracebacks, assertions, fixtures, and two cause groups.
- `CORRECTION-REPORT.md`: correction rationale and scope.
- `STATIC-VERIFICATION-REPORT.json`: AST and method-identity comparison.
- `P0-B-TEST-INVENTORY-SUCCESSOR.json`: corrected 24-method inventory.
- `SUCCESSOR-RUNTIME-QUALIFICATION-PROPOSAL.json`: finalized but unauthorized successor profiles.
- Current source: `engineering_benchmark/prototypes/simulated_broker_v1/broker_v1/contract/schema_validation.py` and `tests/test_schema_validation.py`.
- Exact pre-correction source snapshots: `originals/schema_validation.py` and `originals/test_schema_validation.py`.
- Runtime output: `engineering_benchmark/evidence/c4.1.1-p0b-runtime-qualification-recovery-20261224/p0b-attempt-01/runner-output.bin`.

## Review questions

1. Do the new format wrappers preserve the authoritative string-only UUID and restricted UTC checks while allowing non-string values to be governed by the schema's type unions?
2. Do the nullable capability and event fixtures exercise the original defect without introducing unrelated invalid data?
3. Does the array-bound test now match the schema exactly, including its lack of item `minLength`, and cover `minItems`, item type, and `uniqueItems`?
4. Are the seven failures all addressed by the two recorded causes without weakening existing negative checks?
5. Are the 17 schema and seven semantic method identifiers preserved, and is the mutable-checker regression unchanged?
6. Are P0-A files, schemas, timestamp fixtures, local-only references, and no-authority boundaries preserved?

Please distinguish source observations from runtime claims. No corrected runtime test has yet been executed.
