# P0 schema-validation policy

Use the exact `Draft202012Validator` class from the pinned `jsonschema` core distribution. First validate the schema itself with `Draft202012Validator.check_schema`; schema compilation/configuration errors fail closed before request validation. Validate against the immutable local V2 schema fixture only.

Before invoking JSON Schema:

- Read bounded bytes and decode UTF-8 with strict error handling.
- Reject duplicate object member names using a pairs-preserving parse hook before ordinary dictionary construction.
- Reject all float spellings, exponent notation and negative zero; parse integer tokens only within `[-9007199254740991, 9007199254740991]`.
- Reject nonstandard constants such as NaN and Infinity.
- Recursively reject lone surrogate code points after JSON escape decoding. Do not normalize Unicode.
- Enforce input byte, nesting, string and collection limits from the approved P0 constants.

Use an explicit `FormatChecker` and an explicit allowlist of schema formats. Recursively enumerate schema `format` keywords at setup; if any format is unknown or absent from the allowlist, fail schema setup. Do not rely on the library’s default unknown-format behavior. The current request schema uses `uuid` and `date-time`. Register strict UUID and RFC 3339 date-time checkers using standard-library parsing plus explicit syntax/calendar checks. `authorization.expires_at` additionally has a schema pattern requiring UTC `Z` and exactly three fractional digits; preserve that separate pattern. Other event timestamps only carry `format: date-time`, so do not accidentally impose the expiry profile on them. Exact leap-second and offset handling must be approved in code review before implementation. Do not enable the optional broad `format` extra. Format checks supplement schema structure and semantic checks.

Enforce schema-required properties and `additionalProperties: false` wherever the schema defines closed objects. Preserve explicitly declared dynamic maps with their schema-defined value constraints; do not mistake map keys for unknown object properties. Reject absent required fields even if nullable. Accept explicit null only where the schema permits it. Validate integer bounds and schema unions as written. After schema validation, apply explicit semantic checks for cross-field identity consistency, capability/platform classification, execution class, qualification provenance/status/expiry/invalidation, required scope, and every project-specific restriction not expressible in JSON Schema. Schema validity alone never proves trusted qualification or execution authority.

Reference resolution is offline-only. Accept only fragment-local references beginning with `#` to the bundled schema document. Construct the resolver/registry solely from the in-memory local schema resources and do not configure a retrieval callback. Reject external URI references during schema preflight; unresolved refs fail closed. No remote schema request is permitted.

Proposed package: `jsonschema==4.26.0` plus the four active core transitive dependencies in the lock proposal. Installed metadata supports the selected Python 3.13.18, but the distribution archives and hash-pinned lock remain pending. This policy is declarative and has not been implemented or tested.
