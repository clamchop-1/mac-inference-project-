# P0-C implementation assignment — restricted scope projection and digest

**Status:** Prepared for separate implementation authorization. It is not implementation authorization. Preserve accepted P0-A/P0-B bytes; do not add P0-D/P1 behavior.

## Authorities and verified identities

Use V2.1 `CANONICAL-ENCODING.md` (SHA-256 `ea616a21b6c479e74be98d7036a87566ab78d8752f2becfb9ed9e02c6ffb7078`), `GRANT-SCOPE-FIELDS.json` (61 paths, SHA-256 `80614bec94bec7e22423d6186cc3538b7c9a00b331fe6826f96626486760f43b`), request schema (SHA-256 `09adf2df7ce89cd40de2fb12b672011fe45bcd7a93349f9055588d2fed411faa`), capability schema (SHA-256 `fdabd4c5f180437fd6345ab37039d96597fcc669861b240d7167bd8eb1d81d63`), accepted parser/schema/semantic baseline in `ACCEPTED-IMPLEMENTATION-INVENTORY.json`, and corrected vector successor `engineering_benchmark/evidence/c4.1.1-p0-targeted-correction-and-environment-evidence-20261223/CANONICAL-KNOWN-ANSWER-VECTORS-CORRECTED.json` (SHA-256 `d1390252575fdf52c43347b7a0181c32dc0d2ee5af22806049f4b04a02b64f51`). Exact file bytes were verified locally.

The requested restricted implementation is RFC 8785-compatible only over the project’s accepted input subset. Do not describe it as a general-purpose RFC 8785 implementation. Preserve the project’s integer-only profile, safe integer range `[-9007199254740991, 9007199254740991]`, rejection of floats/exponent forms/negative zero, strict UTF-8 and duplicate-key rejection, Unicode scalar validity without normalization, UTF-16 code-unit object-key ordering, deterministic escaping/serialization, object-property canonical ordering, and array order.

## Required work

1. Define a narrow canonicalization API over the already strict parsed request representation; do not reparse through a lossy ordinary mapping before duplicate-key detection. Reject unsupported values, unknown contract properties, lone surrogates, non-finite/floating values, out-of-range integers and malformed UTF-8 at the appropriate existing parser boundary.
2. Project exactly the 61 paths in `GRANT-SCOPE-FIELDS.json`. Bind explicit null only where the schema allows it; distinguish missing from null. Do not add defaults, coercions, path normalization, Unicode normalization, or field inference. Preserve array order.
3. Serialize the domain-separated wrapper exactly as specified by `CANONICAL-ENCODING.md`, then compute lowercase `sha256:` plus SHA-256 over exact UTF-8 preimage bytes. Preserve auditable canonical preimage bytes and deterministic reproducibility.
4. Integrate with accepted parsing, typed records and P0-B validation without changing their semantics or introducing admission, grants, persistence, backend access, process/VM execution or authority.
5. Add positive, negative and mutation tests for every relevant canonicalization and projection rule: property order, UTF-16 key order, Unicode preservation/non-normalization, escaping/control policy, array-order mutation, safe-integer boundaries and adjacent rejection, duplicate keys, floats/exponents/negative zero, invalid UTF-8, lone surrogates, all 61 paths, missing versus allowed null, unsupported/unknown fields, domain separation, exact preimage bytes and digest reproducibility. Bind tests to actual schema-permitted paths; label any primitive-only serializer fixture as such.
6. Independently compare canonical bytes against a trusted reference implementation and independently reviewed expected vectors. A candidate must not validate its own canonical bytes or generated digests as independent expected results.

## Known prerequisite and evidence boundary

The corrected successor vector file’s identity is verified, but its evidence says the manually specified canonical bytes were not independently checked by a trusted JCS implementation. `P0-CANONICAL-VECTOR-VERIFICATION.json` records no local trusted implementation and no retained normative RFC 8785/RFC 8259 text; it identifies incomplete/primitive-only cases. This is a genuine independent-vector prerequisite for acceptance. Before the independent-comparison gate, obtain narrowly scoped standards/reference evidence or an already trusted reviewer-supplied reference; do not use network research or install a canonicalizer without separate authorization. Treat stored reference bytes, independently established expected bytes, candidate output and candidate self-comparison as distinct evidence classes.

## Minimum acceptance evidence

- Exact source/test diffs and before/after hashes; all 61 paths reconciled in both directions.
- Strict parser integration and every positive/negative/mutation case above.
- Exact canonical preimage bytes, digest output and reproducibility, with no implicit defaults/coercion.
- Independent reference comparison and reviewed vectors, including missing/null and Unicode/UTF-16 ordering.
- No change to accepted P0-A/P0-B identities unless separately authorized; no authority or execution semantics.
- Independent QA disposition scoped to P0-C; no claim of general JCS conformance or production readiness.
