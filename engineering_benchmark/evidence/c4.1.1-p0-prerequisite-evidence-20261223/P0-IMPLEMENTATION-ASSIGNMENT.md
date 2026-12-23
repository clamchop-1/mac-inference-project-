# Proposed P0 implementation assignment — contract validation

**Proposal only. This artifact grants no implementation, installation, test, or execution authority.** It is grounded in the C3 P0 assertion projection and schema files. It excludes the remaining scenario-oracle work not needed for P0.

## Scope and layout

Implement only under `engineering_benchmark/prototypes/simulated_broker_v1/`, import package `broker_v1`. Proposed modules:

- `strict_json.py`: bounded bytes-to-JSON parsing, strict UTF-8, duplicate-key detection, number restrictions, surrogate rejection.
- `records.py`: immutable typed request, grant-envelope, capability and fixture records.
- `schema_validation.py`: explicit Draft 2020-12 schema/meta-validation, known format registry and local-only references.
- `semantic_validation.py`: cross-field identity, execution-class and capability qualification consistency.
- `scope_projection.py`: exact `execution_scope_v2` projection using the unchanged 61-path inventory.
- `canonical_encoding.py`: restricted-domain JCS encoding and domain-separated SHA-256 only after the focused vector review approves exact bytes.
- `fixtures.py`: deterministic synthetic principal/project/grant/capability fixtures.
- `tests/`: standard-library `unittest` suites; no broker, storage adapter or external service.

Future environment: dedicated `.venv-p0/` below that source root, CPython 3.13.18 arm64 pinned by real path and executable SHA-256. Do not reuse the shared `.venv`. Runtime library requirements: `jsonschema==4.26.0`, `attrs==26.1.0`, `jsonschema-specifications==2025.9.1`, `referencing==0.37.0`, `rpds-py==2026.9.1`; no `typing-extensions` on 3.13 unless a fresh resolver proves an active marker. Hash-pinned wheel closure is still pending acquisition and review. Standard library handles parsing, hashing, time, temporary paths and unittest.

## P0 test scope

- SC-002 A/B/C: synthetic grant envelope validation, untrusted/missing issuer/grant cases, no trusted authority implied by a matching digest; no T01 persistence or grant consumption in P0.
- SC-005 A/B/C1/C2: scope/issuer synthetic checks; C1/C2 only parse project fields in P0 and do not inspect membership/protected state. P1 implements project authorization before T01.
- SC-008: equivalent object-key-order inputs yield equal projections and canonical representation only when verified KATs are ready.
- SC-009: ordered array distinction; required missing versus permitted null; duplicate key/unknown property rejection; float/exponent/negative-zero and integer bounds; Unicode normalization preservation.
- SC-010: mutation-class checks over all 61 unchanged path classifications. Direct-bound fields change projection; transitive/excluded/late-assignment cases follow their recorded class. Replace the source vector’s unlisted `backend_epoch` mutation with a real direct-bound field such as `/backend/configuration_digest` in the new P0 test fixtures; do not alter the grant inventory.
- SC-029 relevant capability fixtures: simulated/platform consistency both ways, unknown platform rejection, qualification identity/trust/validity and synthetic-only real-execution boundary. Classification is data validation; no real execution authority.
- SC-036 is outside P0. It concerns future distributed authentication.

Use only independently reviewed exact vector bytes/digests. Do not assert guessed digests. The existing missing/null vector is not an acceptance oracle until replaced by a full valid request fixture (for example required nullable `/bindings/credential_scope_id`: absent rejects, explicit null may validate). No external operation, event, persistence, backend call, credential, production repository, process, VM, network, or inference is part of P0.

## Evidence outputs

Record source and schema hashes; interpreter path/hash; lock and wheelhouse hashes; fixture configuration/limits; parser/schema/semantic/projection/vector result summaries; unit-test command and result; no-network/no-production-side-effect declaration; and cleanup receipt. Failed runs preserve bounded synthetic failure evidence and stop on cleanup boundary violations.

## Gates

### Before implementation is authorized

1. Focused independent reviewer approves the C3 project-authorization boundary and this P0 projection.
2. Operator approves CPython 3.13.18 as the selected existing interpreter and approves acquisition of the five exact wheels and their verification, or supplies an equivalent reviewed offline closure.
3. Operator names fixture owner and approves temporary fixture quotas, retention and exact cleanup boundary.
4. Independent reviewer resolves the defective/incomplete vector entries, checks the existing encoding proposal against retained RFC 8785/RFC 8259 evidence, and supplies/approves applicable exact vectors. If a reference implementation is needed, its acquisition requires separate authorization.

### Before P0 correctness acceptance

All above gates; reviewed hash-pinned dependency lock and wheelhouse; strict schema/format/ref behavior; all 61 path classifications; independent canonical bytes and digest KATs for applicable cases; deterministic isolated unit tests passing with evidence; no hidden side effects; and explicit limitations. P0 completion does not imply P1 transactional admission or any worker/backend qualification.
