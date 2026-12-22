# Canonical grant scope encoding V2

Status: declarative proposal. JCS (RFC 8785) is the proposed standard basis. Normative text is unavailable locally and no internet research was authorized; RFC conformance and compatibility must be independently checked before implementation. No claim of verified RFC 8785 conformance is made.

## Input domain and rules

The authoritative projection is `execution_scope_v2` in `GRANT-SCOPE-FIELDS.json`. The input is a strict JSON value encoded as valid UTF-8. Reject invalid UTF-8, duplicate object keys before map construction, lone surrogates/invalid Unicode scalar values, unknown properties, unsupported fields, non-finite numbers, all floating point values including negative zero, and integers outside `[-9007199254740991, 9007199254740991]`. Security limits are positive bounded integers. No implicit defaults exist. Any explicitly versioned defaults must be materialized before grant issuance and their materialized values included in the scope.

Strings are not normalized. Their exact Unicode scalar sequence is bound; canonically equivalent composed/decomposed text remains distinct. Reject control characters where the field schema forbids them. Do not normalize paths, arguments, environment values, identifiers, or source references after approval. Admission validates a backend-specific path grammar before digesting; the exact representation later passed to that backend is retained. POSIX and Windows paths are distinct values and never compared as interchangeable.

Objects are canonicalized using the selected JCS rules, including key ordering and escaping. Because authoritative RFC text was not available, the exact ordering/escaping behavior remains pending standards verification. Arrays preserve order unless a field explicitly has mathematical set semantics; current contract arrays are ordered and no sorting is implicit. Unknown properties are rejected. Missing required fields reject. Explicit null is valid only where schema permits and differs from absence. Optional fields with no default remain absent; defaults, if added in a later schema version, are materialized before approval and cannot be applied differently at admission.

The projection excludes grant envelope fields as listed in `GRANT-SCOPE-FIELDS.json`. The authenticated envelope binds grant ID, issuer, scope digest, expiry, revocation epoch and single-use status. It is therefore not circular. Domain separation uses the UTF-8 bytes of the canonical object `{ "domain": "inspectaitrial.execution-grant-scope.v2", "scope": <projection> }`; the domain label is part of the canonical bytes. Digest is SHA-256 over those bytes, represented as lowercase `sha256:` followed by 64 hexadecimal digits. Changing the projection or digest rules requires a new digest specification version and grant.

## Authoritative digest sequence

1. Strictly decode UTF-8 and reject duplicate keys/unsupported representations.
2. Validate the complete request against the versioned schema.
3. Materialize only explicitly versioned defaults, if any, before grant issuance.
4. Construct the exact `execution_scope_v2` projection; reject unresolved fields.
5. Canonicalize with JCS under the restricted input domain above.
6. Canonicalize the domain-separated wrapper with the same rules.
7. Compute SHA-256 and encode as the specified digest string.
8. The trusted authority authenticates the grant envelope that binds this digest to issuer, grant ID, expiry, revocation state and single-use semantics.
9. At admission, recompute from retained immutable admitted request bytes and compare in the serialized grant-consumption transaction. Before each applicable external operation, verify that the operation remains within the same immutable projection and grant constraints.

The exact validated request bytes, parsed immutable value, projection bytes and digest are retained as admission evidence. Dispatch consumes that same immutable value; it must not reconstruct the command from mutable prompts, retrieved content, registry aliases, or later defaults. Any mismatch rejects admission or quarantines an already admitted attempt; changed scope requires a new grant.

## Authentication and authority

SHA-256 provides content identity only. It does not authenticate the grant issuer, prove integrity against a malicious writer, or authorize execution. The trusted execution authority verifies issuer identity, grant-envelope integrity, project/principal/agent applicability, expiry, revocation epoch, scope digest and unused status against a trusted authorization repository. The initial simulated prototype may use a local repository protected by the trusted authority, with an explicit single-host threat model. That does not establish secure distributed authorization. Future cross-computer grants require authenticated transport and an independently reviewed signature/MAC or equivalent issuer-authentication scheme with key lifecycle and replay protection.

Models can propose requests but cannot write trusted grant records, authenticate as an issuer, or make a digest confer authority. Never store raw credential secrets in scope, request logs or evidence; bind only credential references and permitted scopes.

## Declarative relationships (no fabricated digest vectors)

| Example | Input/relationship | Authorization result | Reason |
|---|---|---|---|
| Different object key order | Same valid fields/values | Same scope | JCS canonical object ordering; needs implementation vector later |
| Reordered `argv` | Valid, different sequence | Different scope; old grant invalid | Argument order is executable meaning |
| Missing vs explicit null | Missing required field rejects; permitted null is valid and distinct | Reject or different scope | No absent/null equivalence |
| Omitted vs materialized default | Omitted default is not accepted at admission; preapproval materialized value is bound | Old grant invalid if changed | No late defaulting |
| Duplicate keys | Invalid | Reject before digest | Parser ambiguity |
| Unknown security-sensitive property | Invalid | Reject | Closed schema |
| Floating point, negative zero, NaN/Infinity | Invalid | Reject | Restricted numeric domain |
| Composed vs decomposed Unicode | Both may be valid, values remain distinct | Different scope | No normalization |
| Modified input digest | Valid syntax, different scope | Old grant invalid | Input mutation |
| Modified backend ID | Different scope | Old grant invalid | No backend substitution |
| Modified worker image | Different scope | Old grant invalid | Image is directly bound |
| Increased resource limit | Different scope | Old grant invalid | Limits are directly bound |
| Modified network policy | Different scope | Old grant invalid | Access policy is directly bound |
| Cross-project substitution | Different scope and tenant | Reject | Tenant isolation |
| Grant expiry modification | Scope projection unchanged, envelope authentication fails unless issuer reissues | Reject | Expiry is authenticated envelope data |
| Attempt ID substitution | Different scope | Old grant invalid | One named attempt |
| Invalid issuer | Digest may be correct | Reject | Digest does not authenticate issuer |
| Correct digest + unauthorized grant | Digest matches, envelope/applicability fails | Reject | Content identity is not authority |

Exact digest vectors and cross-implementation conformance remain pending implementation-stage tests. No executable canonicalizer is part of this design assignment.
