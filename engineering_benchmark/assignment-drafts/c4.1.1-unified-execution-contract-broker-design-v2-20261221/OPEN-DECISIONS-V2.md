# Open decisions V2

These decisions are not silently resolved by the design. They are staged so future implementation does not trigger another broad architecture review.

| Decision | Class | Current proposal / owner | Reason and gate |
|---|---|---|---|
| Supported Python version | BLOCKS SIMULATED IMPLEMENTATION | Prefer Python 3.11+ if operator confirms; project owner selects and pins | Runtime typing/schema/SQLite behavior must be reproducible; no central version policy was found in the scoped project inspection. |
| Dependency policy and JSON Schema 2020-12 validator | BLOCKS SIMULATED IMPLEMENTATION | Prefer stdlib except one approved strict validator; pin version and format behavior | No central dependency manifest/validator policy found. P0 cannot claim validation until selected. |
| RFC 8785 normative verification | BLOCKS SIMULATED IMPLEMENTATION | Independent standards check against RFC 8785, “JSON Canonicalization Scheme” (IETF RFC); no external research performed in Batch 5 | Verify duplicate-key handling before parser maps, UTF-16 key ordering, string escaping, number serialization, Unicode behavior and restricted integer domain. No conformance claim until verified. |
| Canonical digest known-answer vectors | BLOCKS SIMULATED ACCEPTANCE | Independently reviewed cross-implementation vectors after normative review | Detect serialization differences; current design contains no computed digest vectors. |
| SQLite configuration and concurrency | BLOCKS SIMULATED ACCEPTANCE | Candidate WAL/`synchronous=FULL`, foreign keys ON, explicit busy handling, serialized `BEGIN IMMEDIATE` writes | Candidate only; platform/filesystem behavior and restart recovery must be tested. Does not block defining modules after version/dependency decisions. |
| Real power-loss durability | BLOCKS REAL BACKEND QUALIFICATION | Qualify database journal, filesystem sync, storage cache/barriers and hardware | Simulation cannot establish survival after power loss. |
| Protected external event-chain checkpoint | BLOCKS REAL BACKEND QUALIFICATION | Independent checkpoint authority/store with rollback protection | Hash chain alone cannot detect full privileged chain replacement. Key/custody design remains separate. |
| Cryptographic event/issuer key infrastructure | FUTURE ENHANCEMENT | Not in local simulator; future design must name authority, secure storage, rotation, revocation and disaster recovery | Do not add keys without an authority and recovery design. Remote grants remain unauthenticated by digest alone. |
| Remote credential-provider revocation | BLOCKS REAL BACKEND QUALIFICATION | Unsupported until external-operation semantics and provider acknowledgements are separately authorized/qualified | A local revocation record cannot prove a remote token was denied or erased from a worker. |
| Formal exhaustive reachability | BLOCKS SIMULATED ACCEPTANCE | Apply a selected state-model checker or independently reviewed exhaustive bounded analysis | Static reference checks are not formal proof; needed to support complete state coverage claims. |
| Mac VM launcher/isolation qualification | BLOCKS REAL BACKEND QUALIFICATION | Separate host/guest qualification and authorization | No VM capability is claimed by the simulated prototype. |
| Windows implementation inventory | BLOCKS WINDOWS BACKEND QUALIFICATION | Obtain current Windows Broker source, schema, authority and Hyper-V evidence from Windows-side operator | Mac-side mirrors/history do not establish current Windows capabilities. |
| Stage B disposition | OPERATOR DECISION REQUIRED | Remains HOLD / NOT EXECUTED, authorization UNISSUED / UNCONSUMED | V2 design work does not authorize or accept Stage B. Independent review and a separate operator decision remain required. |
| Production deployment/concurrency limits | FUTURE ENHANCEMENT | Define only after measured backend/resource qualification | No production scale, multi-host or 24/7 availability claim follows from simulated tests. |
| Prototype source location and local fixture ownership | OPERATOR DECISION REQUIRED | Proposed `engineering_benchmark/prototypes/simulated_broker_v1/`; confirm owner and fixture reset rules | No source location or fixture access has been created. |

## Narrow implementation prerequisite sequence

Before P0: select Python/dependency versions; perform the narrow RFC 8785 normative check; approve the schema-validator behavior; create reviewed digest vectors; decide the nonproduction source/store owner. Before P1 acceptance: select SQLite configuration and test concurrency/recovery. Before real backends: qualify external checkpoints, credential revocation, platform enforcement, and backend-specific operation semantics. Future production durability and distributed identity are not required for the local simulator beyond explicit rejection of unsupported capabilities.
