# Proposed P0 assignment — deterministic contract and validation core

## Scope and authorization requested

Create only synthetic prototype source and tests under `engineering_benchmark/prototypes/simulated-broker-v1/`. No production runner, host process, shell, VM, network, model, Windows connection, production credential or live workload. This proposal is not implementation authorization.

## Bounded prerequisites

1. Confirm CPython 3.12.x compatibility with repository conventions and pin the supported minor.
2. Decide standard-library-only runtime plus a pinned JSON Schema 2020-12 dev/test validator and lock/provenance record.
3. Verify RFC 8785 §§3–6 and Appendix B and relevant RFC 8259 parsing rules from authoritative text under separately authorized research; create reviewed known-answer vectors for accepted input domain and domain separation. Stop canonicalizer implementation if requirements cannot be reconciled with V2.
4. Define strict duplicate-key rejection, Unicode validity/no normalization after approval, integer range and no unsupported floats, explicit default materialization, and unknown-field rejection.
5. Define deterministic clock, temporary test storage and no-network/process policy.

## Initial modules

- `contract/types.py`: immutable request/grant fixture records.
- `contract/parse.py`: strict JSON parser and schema/semantic validation.
- `contract/scope.py`: projection construction only after vectors are approved.
- `authorization/fixtures.py`: synthetic principals, tenants and predefined grants; no model minting.
- `tests/unit/`: parser, schema, field binding, issuer and mutation cases.
- `tests/fixtures/`: inert JSON inputs and expected relationships; no secrets.

Persistence, transitions, backend, evidence and recovery wait for later stages P1–P5. No executable code is authorized by this assignment.

## Initial scenario subset and acceptance

Select SC-002, SC-005, SC-008, SC-009, SC-010, SC-036. Tests must reject malformed/duplicate/unknown fields, reject unauthorized or invalid grants even when digest content matches, detect all specified scope mutations, and establish only the declared equivalent-object-key-order relationship. Known-answer digest vectors must match independently reviewed expected bytes and hashes. Tests use synthetic fixture identities, isolated temp directories and deterministic time. Exact repeat runs produce identical outcomes and evidence.

## Evidence and stop conditions

Produce source inventory, dependency/version record, schema-validation evidence, vector review record, test output, coverage mapping, and artifact hashes. Stop if canonical requirements conflict with the frozen contract, a dependency is unpinned/unavailable, tests attempt process/network access, or any production/frozen artifact would be modified. Do not infer broker lifecycle qualification from P0.
