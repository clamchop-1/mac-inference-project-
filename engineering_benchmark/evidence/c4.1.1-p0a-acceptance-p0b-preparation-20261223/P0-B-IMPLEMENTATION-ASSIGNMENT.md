# P0-B Implementation Assignment — Schema and Semantic Validation

**Status:** prepared for separate implementation authorization; no P0-B implementation is authorized by this document.

## Objective and boundary

Implement contract JSON Schema validation and the explicitly assigned semantic checks for inert synthetic request records. Preserve accepted P0-A parser behavior. P0-B must not implement canonical encoding or digest construction (P0-C), operation/authorization state (P0-D/P1), persistence, grant consumption, admission, allocation, backend calls, process or VM execution, or real authority.

## Authoritative inputs

- Draft 2020-12 request schema: `engineering_benchmark/assignment-drafts/c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/EXECUTION-CONTRACT-V2.schema.json`; `$id` is `urn:inspectaitrial:c4.1.1:execution-contract:v2`; SHA-256 `09adf2df7ce89cd40de2fb12b672011fe45bcd7a93349f9055588d2fed411faa`.
- Contract prose: same package, `EXECUTION-CONTRACT-V2.md`; use the exact file identity in the implementation preflight.
- P0 schema-validation policy successor: `engineering_benchmark/evidence/c4.1.1-p0-final-targeted-correction-evidence-20261223/P0-SCHEMA-VALIDATION-POLICY-RESTRICTED-UTC.md`; SHA-256 `2ce7502e79d9b24ddf688d1f3b11cb0d722c59eec0d9feb56c4a122b8cb0ced5`.
- Scalar timestamp fixtures: `.../P0-TIMESTAMP-ACCEPTANCE-CASES.json`; SHA-256 `985a6ad0028e70370c3ff3992b52a655c57c043555d128f72ac18e290139a5e8`; 19 scalar cases, declarative and not yet executed.
- Field binding specification: `engineering_benchmark/evidence/c4.1.1-p0-operator-decision-checkpoint-preparation-20261223/TIMESTAMP-FIELD-BINDING-TEST-SPECIFICATION-CORRECTED.md`; SHA-256 `694093fc70e08f12a023c1220196f9f2c217b2870fe8526759ca0bfb978ffa30`.
- Grant field inventory: `engineering_benchmark/assignment-drafts/c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/GRANT-SCOPE-FIELDS.json`; SHA-256 `80614bec94bec7e22423d6186cc3538b7c9a00b331fe6826f96626486760f43b`; preserve all 61 paths. P0-B must not project, canonicalize, hash, or otherwise implement scope digests.
- Preserve accepted P0-A source and tests by their identities in `P0A-ACCEPTANCE-RECEIPT.json`. Do not edit them unless preflight identifies a concrete P0-B dependency; if one is necessary, stop and submit the exact proposed change and regression-test plan for approval.

## Implementation layout (proposed exact allowlist)

Under `engineering_benchmark/prototypes/simulated_broker_v1/`:

- New `broker_v1/contract/schema_validation.py`: schema loading, local reference registry, schema meta-validation, explicit format checkers, and instance-schema validation.
- New `broker_v1/contract/semantic_validation.py`: only the P0-B semantic rules enumerated below.
- New `tests/test_schema_validation.py` and `tests/test_semantic_validation.py`.
- New immutable fixture files only if a fixture cannot remain in the test module; otherwise keep synthetic fixtures inline. Any new file requires listing in the implementation preflight and evidence manifest.

No package initializer change is planned. Use the already approved CPython 3.13.18 arm64 interpreter and existing `.venv-p0`; do not acquire or install dependencies. Runtime tests require separate exact authorization.

## Schema validator requirements

1. Select `Draft202012Validator` explicitly. Meta-validate the exact schema with the matching Draft 2020-12 meta-schema before use; fail closed on invalid schema or unavailable required validator capability.
2. Resolve only bundled local schema resources/references. Register the known local resource(s) explicitly. Do not perform network access or automatic remote reference retrieval; unknown or unresolved references are configuration errors.
3. Enforce all schema-required properties, object closure (`additionalProperties`/composition semantics as the schema actually specifies), types, enumerations, string/array bounds and item rules, and nullable unions exactly as written. Keep missing distinct from explicit null.
4. Apply the explicit registered `uuid` checker and project-profile `date-time` checker to every matching schema location. At validator configuration, enumerate schema `format` names and fail if a required checker is absent or a format is unknown. Do not rely on an optional default date-time checker.
5. The project timestamp profile is exactly `YYYY-MM-DDTHH:MM:SS.sssZ`, with four-digit year in supported Gregorian range, uppercase `T` and `Z`, seconds `00`–`59`, exactly three fractional digits, no offsets or surrounding characters. Reject invalid dates, `:60` leap seconds and noncanonical profile variants. Leap-second rejection is a project restriction, not a claim about general RFC 3339. `limits.wall_millis` is an integer elapsed duration, not a wall-clock timestamp.
6. Bind positive and negative scalar fixtures and every schema date-time location. The five authoritative field locations are `/properties/authorization/properties/expires_at`, `/$defs/externalOperationEvent/properties/recorded_at`, `/$defs/externalOperationEvent/properties/external_occurrence_time`, `/$defs/attemptEvent/properties/external_occurrence_time`, and `/$defs/attemptEvent/properties/broker_receipt_time`. Include all FB-01…FB-10 assertions in the corrected field-binding specification, including the FB-01 checker-layer correction.
7. Keep P0-A's strict byte parsing (UTF-8, duplicate keys, numeric domain, Unicode and structural bounds) at its existing boundary. Schema validation consumes the parsed value and does not silently coerce it.

## Semantic validation scope

Implement only deterministic data consistency that is explicitly assigned to P0 validation:

- The V2.1 capability classification boundary: `simulated=true` is consistent only with `platform_identity.os_family=SIMULATED`; `simulated=false` is consistent only with `MACOS`, `LINUX`, or `WINDOWS`. Those are the exact real-family values enumerated by `EXECUTION-CONTRACT-V2.md` and the backend-capabilities schema. Reject missing, unknown, contradictory, or unsupported classification data in applicable semantic checks.
- Request/execution-class versus classification compatibility as data validation: a simulated qualification record cannot satisfy a request that requires real execution. A real-platform record may be validated as data but must never confer real execution authority in the synthetic-only prototype.
- Any additional cross-field relation only when an exact contract section and field-path pair is listed in a pre-code semantic-rule matrix. If none can be located, do not invent a relation.

For the two capability rules above, test only synthetic, inert data consistency; the records do not become trusted qualification. Do not implement or claim trusted qualification provenance, status/current validity, expiry/invalidation evaluation, backend eligibility, or request admission. Those require authority/evidence and remain outside this validator. If a proposed rule would decide caller authentication, consume or validate a live grant, establish admission, compare/verify a scope digest, establish backend eligibility, or mutate state, exclude it as later-stage behavior. Do not invent a rule to make a scenario pass; stop on a contract ambiguity.

## Test plan and exact inventory

Create deterministic process-free tests with explicit test IDs; no discovery outside the approved two test modules. Pin interpreter, cwd to the prototype root, and controlled import path in a separate preflight. Use fresh inert request fixtures and injected deterministic time only where relevant. The implementation handoff must include the exact method inventory before any run is authorized.

Required method inventory (these identifiers are planned, not implemented; the implementing assignment must preserve them or record an approved, exact replacement before execution):

- `test_schema_meta_validation_accepts_authoritative_draft_2020_12_schema`
- `test_schema_configuration_fails_on_missing_required_uuid_checker`
- `test_schema_configuration_fails_on_missing_required_datetime_checker`
- `test_schema_configuration_fails_on_unknown_format`
- `test_schema_configuration_resolves_only_bundled_local_references`
- `test_schema_validation_accepts_complete_valid_request`
- `test_schema_validation_preserves_required_nullable_values`
- `test_schema_validation_rejects_each_missing_required_property`
- `test_schema_validation_rejects_prohibited_null_and_wrong_types`
- `test_schema_validation_rejects_closed_object_unknown_properties`
- `test_schema_validation_enforces_enums_and_string_array_bounds`
- `test_schema_validation_applies_uuid_checker`
- `test_schema_validation_applies_project_datetime_checker_at_all_five_locations`
- `test_schema_validation_rejects_unresolved_local_reference_without_network`
- `test_semantic_validation_accepts_consistent_simulated_classification`
- `test_semantic_validation_rejects_simulated_flag_with_real_family`
- `test_semantic_validation_rejects_real_flag_with_simulated_family`
- `test_semantic_validation_rejects_unknown_or_missing_platform_family`
- `test_semantic_validation_rejects_simulated_qualification_for_real_request`
- `test_semantic_validation_never_grants_real_execution_authority`
- `test_schema_and_semantic_errors_do_not_disclose_input_values`

For every method, the implementation handoff must also identify fixture IDs and expected layer/result before runtime authorization. These IDs are not a claim that the tests exist or have passed.

Required coverage groups:

- Schema configuration: valid Draft 2020-12 schema; meta-schema failure; required checker registered; absent checker; unknown format; unresolved local ref; no remote retrieval attempt.
- Structural positives: complete valid request; every required nullable field as null where allowed; every enum/type and array/string boundary positive fixture.
- Structural negatives: one-at-a-time missing required fields, prohibited null, wrong type (including bool vs integer), invalid enum, unknown property at each closed object level, string/array limits, malformed UUID, malformed timestamp.
- Timestamp scalar inventory: all 19 supplied scalar cases, recording the exact case IDs and layer; all five bindings using FB-01…FB-10; ensure malformed values are rejected at the registered format-checker layer where the schema's `format` is the active constraint.
- Semantic positive/negative: one test per approved semantic-rule matrix row with exact input mutation and expected structured result; keep schema-valid/semantic-invalid distinct.
- Non-disclosure/fail closed: errors identify stable category/path as allowed without copying values or protected identifiers; configuration failures cannot yield an accepting validator.

For every case record input fixture identity, layer, expected outcome, exact assertion, and prohibited effects. Require empty external-operation records, no grant consumption, no admission, no backend calls and no filesystem/network activity other than bounded test-run evidence. Tests must not import or invoke the controller.

## Acceptance gates

Implementation acceptance requires reviewed source, schema identity and reference inventory verification; exact test inventory; successful bounded authorized runtime results with no skipped/unexecuted tests; all 19 scalar timestamps and ten field-binding cases accounted for; positive/negative schema and semantic coverage; and preserved P0-A regressions. No test results are implied by this assignment.

This stage does not close canonicalization vectors or cross-implementation comparison, authorize real process controller execution, qualify real capabilities, or confer execution authority. P0-A's acceptance remains limited to parser scope. P0-B implementation itself requires a new operator authorization and its own preflight receipt.
