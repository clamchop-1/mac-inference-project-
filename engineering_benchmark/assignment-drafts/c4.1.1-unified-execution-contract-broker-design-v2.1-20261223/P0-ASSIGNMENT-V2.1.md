# Proposed P0 assignment — contract parsing and deterministic validation

This is a proposed next assignment. It does not authorize implementation in
this correction task.

## Scope

Implement only under `engineering_benchmark/prototypes/simulated_broker_v1/`
after prerequisites below are separately authorized and satisfied. Create
immutable typed request, grant-envelope, capability-reference, and synthetic
fixture records; strict UTF-8 JSON parsing; duplicate-key and invalid-Unicode
rejection; Draft 2020-12 validation; semantic cross-field validation; the
61-path `execution_scope_v2` projection; and the domain-separated canonical
digest interface using the reviewed vectors. Broker state transitions,
SQLite admission, simulated external operations, evidence publication, and
runtime execution remain out of P0.

## Required checks

- Reject duplicate object keys before mapping construction, invalid UTF-8,
  lone surrogates, unknown properties, unsupported numeric forms, and invalid
  required/missing-versus-null fields.
- Validate schemas using the pinned validator and explicit known format
  registry; unknown schema formats fail closed.
- Validate semantic relationships for qualification bindings, path/reference
  fields, and simulated/real capability consistency.
- Project the exact 61 declared scope paths; verify every present request
  path is classified and no authorization envelope field becomes circular.
- Canonicalize accepted values only within the restricted V2 domain; arrays
  preserve order; no string normalization or late defaulting.
- Verify reviewed accepted and rejected vectors, including UTF-16 sorting,
  supplementary Unicode, invalid Unicode, duplicate keys, integer limits,
  ordered argv, null/missing, unknown fields, and scope mutation.
- Use only predefined synthetic principals, projects, agents, and grants.
  No production authorization repository or host capability discovery.

## Existing scenario subset

Required: SC-002, SC-005, SC-008, SC-009, SC-010, and SC-036. Add only the
SC-029 capability classification cases needed to prove both directions of the
simulation/platform relationship and reject unknown/unsupported platform
identities. No external operation is run by these scenarios.

## Prerequisites before coding

1. Separately authorize installation/acquisition of the exact CPython 3.12.x
   security-patched arm64 interpreter and record its verified digest.
2. Separately authorize acquisition of the exact pinned validator dependency
   closure and a hash-verified CPython 3.12 wheelhouse; no complete compatible
   offline wheelhouse is currently available.
3. Review and approve `CANONICAL-KNOWN-ANSWER-VECTORS.json` independently;
   review RFC 8785 domain requirements and project restrictions recorded in
   correction evidence.
4. Confirm the fixture owner/reset boundary in
   `V2.1-IMPLEMENTATION-PREREQUISITES.md`.

## Prerequisites before P0 acceptance

All above prerequisites, plus no unknown-format acceptance; exact parser and
schema behavior; full 61-path coverage; independently reviewed vectors; and
bounded deterministic isolated unit-test receipts. Tests, when authorized,
must use fresh temporary fixture roots and report no network, process, VM,
production-store, or live-inference activity. P0 cannot claim broker,
authorization-admission, external-operation, or backend qualification.
