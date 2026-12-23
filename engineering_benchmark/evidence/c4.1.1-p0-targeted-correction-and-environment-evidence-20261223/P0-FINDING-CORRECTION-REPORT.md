# P0 targeted correction report

## Provenance

The prior focused reviewer identified itself as GPT-6 operating through Codex. This record does not relabel that review as Qwen, and does not claim organizational independence.

## P0-REV-01 — SC-008

**CORRECTION PROPOSED.** The separate corrected projection now specifies two complete schema-valid fixtures based on the exact `REQ-NULL-01` byte input and hash identity. The second fixture reverses top-level member/value token order only, preserving all token bytes and nested values. It requires equal parsed values, scope projections, canonical bytes, domain-separated preimages, and digest results, with no operation or side effects. A structural comparison found only the SC-008 assertion object changed among scenario projection objects.

## P0-REV-02 — Numeric boundaries

**CORRECTION PROPOSED.** The ambiguous `NUM-BOUND-01` was replaced by four cases. The corrected suite has 21 vector records and 31 concrete input representations (comparison operands counted separately): accepted `-9007199254740991` and `9007199254740991`, rejected `-9007199254740992` and `9007199254740992`. Accepted canonical numeric byte strings are exact. The project safe-integer range is unchanged. Unsupported numbers and negative zero remain separate cases.

## P0-REV-03 — Scope mutation and fixture precision

**CORRECTION PROPOSED.** `/backend/configuration_digest` remains directly bound in the unchanged 61-path inventory. The vector pins the exact base input by vector identity and SHA-256 and specifies the exact 64-hex zero digest to 64-hex nine digest replacement. It states the projection delta and canonical wrapper/preimage relation without inventing computed scope digests. The case is explicitly schema/projection-only; placeholder qualification values do not imply trusted authority. `UNKNOWN-01` and `ARRAY-ORDER-01` now refer to the same exact base fixture and define exact mutations/array canonical bytes.

## P0-REV-04 — Format checker

**PARTIAL.** The successor policy requires explicit registered UUID and project-profile date-time checkers, configuration failure for absent checkers, rejection of unknown formats, standard-library implementation where practical, and acceptance/rejection requirements. It explicitly does not rely on jsonschema’s conditional optional `rfc3339-validator` checker. The schema says UTC `Z`, exactly three fractional digits, and semantic calendar validity, but does not settle leap-second acceptance or identify an authoritative leap-second data source. No rule was invented; date-time checker specification and implementation remain blocked on that edge.

No checker, validator, implementation, or test was created or executed. The new vectors remain static expected evidence and are not canonicalizer acceptance.
