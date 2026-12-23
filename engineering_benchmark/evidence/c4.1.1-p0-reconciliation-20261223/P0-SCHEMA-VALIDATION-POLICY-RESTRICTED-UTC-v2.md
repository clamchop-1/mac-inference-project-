# P0 schema-validation policy — restricted UTC, v2 successor

**Supersedes:** `c4.1.1-p0-final-targeted-correction-evidence-20261223/P0-SCHEMA-VALIDATION-POLICY-RESTRICTED-UTC.md` (SHA-256 `2ce7502e79d9b24ddf688d1f3b11cb0d722c59eec0d9feb56c4a122b8cb0ced5`), which is preserved unmodified.

**Scope of change:** Corrects the prior policy's description of the frozen schema and requires checker coverage at every applicable date-time location. It does not change the restricted UTC profile, which the operator approved unchanged. It does not modify the frozen schema.

**Operator authority:** The restricted profile is approved in `OPERATOR-DECISION-RECORD.md`, decision time 2026-12-23T19:25:39Z.

## Project-profile timestamp (unchanged)

Every string instance carrying the contract schema's `date-time` format is validated against this project-specific restricted UTC profile:

`YYYY-MM-DDTHH:MM:SS.sssZ`

- Exactly four ASCII year digits; supported Gregorian years 0001 through 9999.
- Valid Gregorian month/day, including leap-year rules.
- Uppercase literal `T`.
- Hour `00`–`23`, minute `00`–`59`, second `00`–`59`.
- Exactly three ASCII fractional-second digits.
- Uppercase literal `Z`; no alternate offsets.
- No leading/trailing whitespace, case normalization, padding, or other normalization.
- Reject `:60` explicitly. Leap-second spellings are intentionally unsupported. This is a project-specific restriction and not a claim that RFC 3339 disallows leap seconds.

## Corrected description of the frozen schema

The prior policy stated that the authoritative schema "describes a UTC RFC 3339 profile with exactly three fractional digits and `Z`," which implied lexical enforcement across all date-time fields. **That description was over-broad and is corrected here.**

Direct inspection of `EXECUTION-CONTRACT-V2.schema.json` confirms exactly five `date-time` declarations, and **only one** carries an additional lexical `pattern`. The other four rely on the registered checker alone.

| # | Schema path | Enclosing record | `pattern` present | Lexical enforcement |
|---|---|---|---|---|
| 1 | `/properties/authorization/properties/expires_at` | request `authorization` envelope | **Yes** | Regex **and** checker |
| 2 | `/#/$defs/externalOperationEvent/properties/recorded_at` | `externalOperationEvent` | No | Checker only |
| 3 | `/#/$defs/externalOperationEvent/properties/external_occurrence_time` | `externalOperationEvent` | No | Checker only |
| 4 | `/#/$defs/attemptEvent/properties/external_occurrence_time` | `attemptEvent` | No | Checker only |
| 5 | `/#/$defs/attemptEvent/properties/broker_receipt_time` | `attemptEvent` | No | Checker only |

The single pattern, at path 1, is:

```
^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z$
```

Note that even this pattern is lexical only. It accepts two-digit second text `60`–`99` and does not check calendar validity. The checker must reject values outside `00`–`59` and enforce real calendar dates. This is a semantic restriction layered on the preserved schema pattern, not a schema edit.

## Three distinct enforcement layers

These must not be conflated:

1. **Schema lexical constraints** — the `pattern` keyword where present. Applies only at path 1 above. It is character-level and does not establish calendar or leap-second correctness.
2. **JSON Schema `format` annotations** — annotations only. jsonschema does not activate format checking by itself. An unregistered or absent checker does **not** cause rejection.
3. **Mandatory custom project-profile checker enforcement** — the only layer that actually enforces the restricted UTC profile. **It must apply to all five locations.**

Because layer 2 is inert without explicit registration, a checker that covers only the pattern-bearing field would silently pass malformed timestamps at the four pattern-less locations.

## Checker registration and configuration

Use an explicitly registered project-profile `date-time` checker and an explicitly registered or verified `uuid` checker. Do not assume jsonschema's default date-time checker is available; the installed approved dependency closure does not provide its optional `rfc3339-validator` dependency, and the verification receipt confirms `default_date_time_checker_available: false`. Prefer standard-library date/calendar parsing after a strict lexical check. Do not trim or normalize before validation.

At validator configuration:

- Verify each required checker is present and callable; fail configuration if either is missing.
- Inspect all local schema resources and fail configuration on any unknown format name.
- **Resolve the full set of `date-time` locations from the schema itself rather than hardcoding the list above.** The table is documentation of the current schema, not the enforcement mechanism. Hardcoding would silently lose coverage if the schema later gains a date-time field.
- Keep schema validation separate from semantic validation, trusted qualification, and authorization.
- Do not add a dependency.

## Timestamp meaning

These strings are wall-clock UTC timestamps, such as grant expiry and event receipt/recording times. `limits.wall_millis` is an elapsed duration, not a timestamp. Future execution deadlines must use a monotonic clock for elapsed-time enforcement; do not parse or compare that duration as wall-clock time.

## Acceptance-test coverage

The 19 scalar fixtures in `P0-TIMESTAMP-ACCEPTANCE-CASES.json` are preserved unchanged. They are necessary but not sufficient: they validate the checker in isolation and do not establish that the checker is invoked at each schema location.

Field-binding coverage is specified separately in `TIMESTAMP-FIELD-BINDING-TEST-SPECIFICATION.md`.

## No schema change is necessary

No schema change is required. Every one of the five locations already declares `format: date-time`, which is sufficient for the registered checker to bind. The gap was in the policy's description of the schema and in the absence of field-binding tests, not in the schema. Expanding the schema with additional patterns was considered and rejected as unnecessary scope growth.

## Status

No checker code, validator, or test was created or executed in producing this policy.