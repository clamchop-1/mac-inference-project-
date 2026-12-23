# Field-binding acceptance-test specification — restricted UTC checker

**Status:** DECLARATIVE SPECIFICATION — NOT IMPLEMENTED, NOT EXECUTED.
**Applies to:** the five `date-time` locations inventoried in `P0-SCHEMA-VALIDATION-POLICY-RESTRICTED-UTC-v2.md`.
**Frozen schema:** unmodified. The 19 scalar fixtures in `P0-TIMESTAMP-ACCEPTANCE-CASES.json`: preserved unchanged.

## Purpose

The scalar fixtures prove the checker rejects malformed timestamps in isolation. They do **not** prove the registered checker is actually invoked at each schema location. Because jsonschema `format` is annotation-only and four of the five locations carry no `pattern`, a checker registered but not applied would pass malformed input silently.

Each case below therefore binds a specific invalid timestamp to a specific schema location and names the rejection layer. The critical cases are **FB-02 through FB-09**: they target the four pattern-less fields and are the only cases that demonstrate checker invocation.

## Common fixture construction

Every case uses a schema-shaped synthetic record built from deterministic values. The enclosing record is constructed with all other required fields present and valid, so that the timestamp field under test is the **only** variation between the valid and invalid case. No production repository, credential, or host capability is referenced.

Base valid timestamp for all positive controls: `2030-01-15T12:34:56.789Z`
Standard invalid timestamp for injection: `2030-01-15T12:34:60.000Z` (leap-second spelling, rejected by the project profile)

## Cases

### FB-01 — authorization envelope, pattern-bearing

| Field | Value |
|---|---|
| Schema path | `/properties/authorization/properties/expires_at` |
| Enclosing record | request `authorization` envelope |
| Fixture | the complete schema-shaped request fixture, base bytes as recorded in `REQ-NULL-01` |
| Valid replacement | `2030-01-01T00:00:00.000Z` |
| Invalid replacement | `2030-01-01T00:00:60.000Z` |
| Expected outcome | invalid → reject |
| Expected rejection layer | **schema `pattern`** — the lexical regex admits `60` only if combined with the checker; the regex alone accepts `:60`, so this case rejects at the pattern only for forms the regex forbids |
| Note | Use `2030-13-01T00:00:00.000Z` (month 13) as a companion case. That form **passes** the regex and must be rejected by the **checker**, proving the two layers are distinct at this field. |

### FB-02 — externalOperationEvent.recorded_at, pattern-less

| Field | Value |
|---|---|
| Schema path | `/#/$defs/externalOperationEvent/properties/recorded_at` |
| Enclosing record | `externalOperationEvent` |
| Valid replacement | `2030-02-28T23:59:59.000Z` |
| Invalid replacement | `2030-02-28T23:59:60.000Z` |
| Expected outcome | invalid → reject |
| Expected rejection layer | **custom project-profile checker only** |
| Checker-invocation proof | Yes — no pattern exists, so a schema-layer rejection is impossible |

### FB-03 — externalOperationEvent.external_occurrence_time, pattern-less, non-null

| Field | Value |
|---|---|
| Schema path | `/#/$defs/externalOperationEvent/properties/external_occurrence_time` |
| Enclosing record | `externalOperationEvent` |
| Valid replacement | `2030-03-01T00:00:00.000Z` |
| Invalid replacement | `2030-03-01T00:00:60.000Z` |
| Expected outcome | invalid → reject |
| Expected rejection layer | **custom project-profile checker only** |
| Checker-invocation proof | Yes |

### FB-04 — externalOperationEvent.external_occurrence_time, explicit null

| Field | Value |
|---|---|
| Schema path | `/#/$defs/externalOperationEvent/properties/external_occurrence_time` |
| Enclosing record | `externalOperationEvent` |
| Valid replacement | `null` |
| Invalid replacement | not applicable |
| Expected outcome | null → **accept** |
| Expected rejection layer | none |
| Purpose | The field type is `["string","null"]`. Confirms the checker does not coerce null into a timestamp and does not reject it. |

### FB-05 — attemptEvent.external_occurrence_time, pattern-less, non-null

| Field | Value |
|---|---|
| Schema path | `/#/$defs/attemptEvent/properties/external_occurrence_time` |
| Enclosing record | `attemptEvent` |
| Valid replacement | `2030-04-01T06:00:00.000Z` |
| Invalid replacement | `2030-04-01T06:00:60.000Z` |
| Expected outcome | invalid → reject |
| Expected rejection layer | **custom project-profile checker only** |
| Checker-invocation proof | Yes |

### FB-06 — attemptEvent.external_occurrence_time, explicit null

| Field | Value |
|---|---|
| Schema path | `/#/$defs/attemptEvent/properties/external_occurrence_time` |
| Enclosing record | `attemptEvent` |
| Valid replacement | `null` |
| Expected outcome | null → **accept** |
| Expected rejection layer | none |
| Purpose | Same nullable-type check as FB-04 at the second occurrence of this field. The two locations are distinct schema paths and must both be covered. |

### FB-07 — attemptEvent.broker_receipt_time, pattern-less

| Field | Value |
|---|---|
| Schema path | `/#/$defs/attemptEvent/properties/broker_receipt_time` |
| Enclosing record | `attemptEvent` |
| Valid replacement | `2030-05-01T12:00:00.000Z` |
| Invalid replacement | `2030-05-01T12:00:60.000Z` |
| Expected outcome | invalid → reject |
| Expected rejection layer | **custom project-profile checker only** |
| Checker-invocation proof | Yes |

### FB-08 — pattern-less field, calendar-invalid form

| Field | Value |
|---|---|
| Schema path | `/#/$defs/attemptEvent/properties/broker_receipt_time` |
| Enclosing record | `attemptEvent` |
| Invalid replacement | `2030-02-30T12:00:00.000Z` |
| Expected outcome | reject |
| Expected rejection layer | **custom project-profile checker only** |
| Purpose | Proves calendar validation, not just leap-second rejection, reaches pattern-less fields. February 30 does not exist. |

### FB-09 — pattern-less field, lowercase offset form

| Field | Value |
|---|---|
| Schema path | `/#/$defs/externalOperationEvent/properties/recorded_at` |
| Enclosing record | `externalOperationEvent` |
| Invalid replacement | `2030-06-01T00:00:00.000z` |
| Expected outcome | reject |
| Expected rejection layer | **custom project-profile checker only** |
| Purpose | A pattern-bearing field would reject this lexically. A pattern-less field must still reject it, which is only possible if the checker ran. |

### FB-10 — no unknown-format bypass

| Field | Value |
|---|---|
| Scope | validator configuration, not a single field |
| Condition | any schema resource declaring a `format` name outside the registered checker set |
| Expected outcome | **configuration failure**, not instance acceptance |
| Expected rejection layer | validator construction |
| Purpose | Confirms fail-closed behavior on unknown formats alongside the date-time bindings. |

## Coverage summary

| Location | Pattern? | Cases | Checker-invocation proof |
|---|---|---|---|
| `/properties/authorization/properties/expires_at` | Yes | FB-01 | Companion case demonstrates checker distinct from pattern |
| `/$defs/externalOperationEvent/properties/recorded_at` | No | FB-02, FB-09 | Yes |
| `/$defs/externalOperationEvent/properties/external_occurrence_time` | No | FB-03, FB-04 | Yes |
| `/$defs/attemptEvent/properties/external_occurrence_time` | No | FB-05, FB-06 | Yes |
| `/$defs/attemptEvent/properties/broker_receipt_time` | No | FB-07, FB-08 | Yes |

All five locations are covered. Four carry dedicated checker-invocation proof cases (FB-02 through FB-09, eight cases across four pattern-less fields).

## Implementation and execution notes

- Resolve the location set from the schema at configuration time rather than hardcoding it, so a future schema field cannot silently lose coverage.
- Each test gets a fresh temporary fixture root under the approved temporary parent, per `P0-FIXTURE-BOUNDARY-POLICY-SUCCESSOR.md`.
- Time is injected and fixed by each test; no test reads the wall clock for correctness assertions.
- No test may write outside its own run root.
- These tests are acceptance-test requirements only. No test was implemented or executed to produce this specification.

## Limits

- This specification does not establish that the implementation passes these cases; none has been run.
- It does not validate the execution contract schema itself, and no validator was executed.
- It is not proof of canonicalization correctness.
- Cross-implementation canonicalization comparison remains a separate acceptance prerequisite.