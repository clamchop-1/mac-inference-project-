# P0-B runtime failure investigation and targeted correction

## Runtime evidence

The preserved P0-B run executed all 24 intended methods: 17 passed and seven failed. It had zero loader errors, runtime errors, or skips, did not time out, and exited 1 after 0.060 seconds. The complete 9,956-byte output has SHA-256 `8639d5c6b76e7ab05f5b94127833091976ead65abb6d2b9a94b186fe9aac9f12`. The mutable format-checker regression passed. The consumed attempt is not reusable; the conditional P0-A attempt remains unconsumed and unlaunched.

The complete tracebacks are retained in `../c4.1.1-p0b-runtime-qualification-recovery-20261224/p0b-attempt-01/runner-output.bin`. The actual assertions, fixture descriptions, and cause grouping are in `ROOT-CAUSE-MATRIX.json`.

## Confirmed causes

There are **two distinct confirmed causes**.

1. `P0B-RC-01`, an implementation defect in format-checker integration, explains six failures. The project checker callbacks were registered directly to strict string validators. `jsonschema==4.26.0` calls registered format callbacks for non-string instances too. The authoritative schemas combine format keywords with nullable type unions; this rejected null dates and a null UUID. The correction registers wrappers that accept non-string values at the format layer and defer type acceptance or rejection to the schema's `type` keyword. String values still use the same strict UUID and restricted UTC checks. A schema-path assertion now includes the nullable UUID and timestamp fields in an `attemptEvent`.

2. `P0B-RC-02`, an incorrect test expectation, explains the remaining failure. The schema declares `required_capabilities` as a nonempty, unique array of strings, without a per-item `minLength`. An empty string item is therefore schema-valid. The test now records that positive case and rejects an empty array, a non-string item, and duplicate items, matching the actual schema.

The three semantic test failures stopped at a shared schema-valid capability positive control; their semantic assertions had not been reached. No semantic implementation change was needed. The fixtures are ordinary dictionaries and lists, so P0-A immutable-record representation was not causal. No specification contradiction was found.

## Change scope

Only `broker_v1/contract/schema_validation.py` and `tests/test_schema_validation.py` changed. The test inventory remains 17 schema methods plus seven semantic methods. Two existing schema-test methods have justified assertion changes; no test method was added or removed. All other schema test bodies are AST-identical to the preserved original, including the mutable-configuration regression. Semantic implementation and tests, all five P0-A files, both schemas, timestamp fixtures, interpreter, and dependency closure remain unchanged.

Before/after SHA-256:

| Artifact | Before | After |
|---|---|---|
| `broker_v1/contract/schema_validation.py` | `89ae7372a95d305ad9a92900ee0ca57ce7a1c4e1488b65ba029200c583d27cde` | `ef69b5f4ac9657ae4bc1dcd2d160447272182415e5cf385a789a03f70a289461` |
| `tests/test_schema_validation.py` | `47e768b6fdc617fa4f1507942eaa21fea53d8930eda35174c3b50ba8a475db19` | `49d98a9a7ea617efd461510329bb7d84650c47b58170bdacc0aed70f7c0bee7a` |

Static checks passed for Python AST parsing and inventory consistency. No tests, imports, or diagnostic experiments were run. Runtime success is not claimed.

## Next qualification gate

The corrected complete P0-B inventory and conditional 33-method P0-A regression proposal are in `SUCCESSOR-RUNTIME-QUALIFICATION-PROPOSAL.json`. Its profiles are exact, finalized, hash-identified proposals only. They are not authorizations. A later operator assignment must issue fresh single-use bindings after review and preflight. The consumed P0-B attempt and prior attempts must not be reused.
