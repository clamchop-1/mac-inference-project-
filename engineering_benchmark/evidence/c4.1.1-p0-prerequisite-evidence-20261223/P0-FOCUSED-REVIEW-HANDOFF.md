# Focused independent review handoff — P0 prerequisites

Review only these points; do not reopen V2.1 architecture:

1. **Contract and scenarios:** inspect the C3 project-authorization-before-T01 correction and P0 projection for SC-002, SC-005, SC-008, SC-009, SC-010 and relevant SC-029 cases. Confirm SC-036 is deferred and there is no P0 admission/backend behavior.
2. **Interpreter:** review CPython 3.13.18 arm64 path/hash and metadata compatibility. Confirm the shared project `.venv` must not be reused.
3. **Dependency closure:** review the five pinned core distributions, active dependency markers, wheel tags, licenses and source evidence. Current package metadata is from the shared `.venv`; no archive hashes, original wheel filenames, source provenance or complete wheelhouse are verified. Confirm exact PyPI acquisition approval and hash-lock method before installation.
4. **Schema policy:** confirm explicit Draft 2020-12 selection/meta-validation, strict parser front end, known formats only, closed objects, required-versus-null behavior, semantic checks, and local-only `$ref` resolution.
5. **Vectors:** independently review every entry in `P0-CANONICAL-VECTOR-VERIFICATION.json` against authoritative retained RFC 8785 and RFC 8259 text. No such RFC text/research evidence was found in the checked local tree. Two stored preimage digests and one stored canonical-string candidate digest match when SHA-256 is applied to the recorded bytes; this is not independent canonical serialization verification. Review the incomplete newline/control, whitespace, missing/null, generic-scope, and unlisted `backend_epoch` cases. No trusted independent JCS implementation was found locally.
6. **Fixture boundary:** approve the named owner, test-run temp parent, per-test uniqueness, quotas, deterministic clock, failure retention and exact-root cleanup procedure. This is a trusted synthetic unit-test harness, not an OS sandbox.
7. **P0 assignment:** review the limited proposed source layout and acceptance gates. No implementation, venv, tests or package changes have been made.

The reviewer must be a genuinely separate person/role with no authorship of these proposed vector expectations. We make no claim of organizational independence. If exact RFC evidence is not already retained by the reviewer, do not retrieve it under this assignment; request separate narrow standards-research authorization. If a JCS implementation is needed, separately authorize its trusted source and installation before use.

**Current disposition:** P0 PREREQUISITES PARTIAL — exact wheel acquisition/hashes and independent vector review remain required. The immediate next assignment should authorize only the five named wheel acquisitions and separate review of the vector/standards evidence, not implementation or installation.
