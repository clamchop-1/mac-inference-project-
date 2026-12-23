# P0 schema-validation policy — restricted UTC timestamp successor

This narrow successor preserves the prior Draft 2020-12, strict-parser, closed-object, local-reference, unknown-format, and semantic-validation requirements. It supersedes only the unresolved date-time section of `P0-SCHEMA-VALIDATION-POLICY-CORRECTED.md`.

## Project-profile timestamp

Every string instance using the contract schema's `date-time` format is validated against this project-specific restricted UTC profile:

`YYYY-MM-DDTHH:MM:SS.sssZ`

- Exactly four ASCII year digits; supported Gregorian years are 0001 through 9999.
- Valid Gregorian month/day, including leap-year rules.
- Uppercase literal `T`.
- Hour `00`–`23`, minute `00`–`59`, second `00`–`59`.
- Exactly three ASCII fractional-second digits.
- Uppercase literal `Z` and no alternate offsets.
- No leading/trailing whitespace, case normalization, padding, or other normalization.
- Reject `:60` explicitly. Leap-second spellings are intentionally unsupported by this project profile. That is a project-specific restriction and not a claim that RFC 3339 disallows leap seconds.

The authoritative schema currently describes a UTC RFC 3339 profile with exactly three fractional digits and `Z`, and requires semantic calendar validity. It does not explicitly require leap-second acceptance. This successor makes the operator-approved exclusion explicit without changing the frozen schema or other timestamp requirements. I found no explicit authoritative requirement that conflicts with the restricted profile. The existing `expires_at` regex accepts two-digit second text lexically, including `60`–`99`; the checker must reject values outside `00`–`59`. This is an intentional semantic restriction layered on the preserved schema pattern, not a schema edit.

## Checker registration and configuration

Use an explicitly registered project-profile `date-time` checker and an explicitly registered or verified `uuid` checker. Do not assume jsonschema's default date-time checker is available; the installed approved dependency closure does not provide its optional `rfc3339-validator` dependency. Prefer standard-library date/calendar parsing after a strict lexical check. Do not trim or normalize before validation.

At validator configuration, verify that each required checker is present and callable; fail configuration if either is missing. Inspect all local schema resources and fail configuration on any unknown format name. Keep schema validation separate from semantic validation, trusted qualification, and authorization. Do not add a dependency.

## Timestamp meaning

These strings are wall-clock UTC timestamps, such as grant expiry and event receipt/recording times. `limits.wall_millis` is an elapsed duration, not a timestamp. Future execution deadlines must use a monotonic clock for elapsed-time enforcement; do not parse or compare that duration as wall-clock time.

No checker code, validator, or test was created or executed.
