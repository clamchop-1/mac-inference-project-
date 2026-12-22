# Remaining prerequisites and stage classification

| Item | Classification | Review disposition |
|---|---|---|
| RFC 8785 normative verification | BLOCKS SIMULATED ACCEPTANCE of canonicalization; scoped prerequisite before P0 digest acceptance | Verify RFC 8785 §§3–6 and Appendix B against authoritative IETF text; verify JSON input constraints against RFC 8259. Do not claim conformance before review. |
| Canonical known-answer digest vectors | BLOCKS SIMULATED ACCEPTANCE of canonicalization | Independently calculate and review vectors for key ordering, escaped strings, number restrictions, arrays and domain separation. No vectors are currently asserted. |
| Python version | Implementation choice | Propose CPython 3.12.x as the initial supported minor; check local project compatibility in P0. Pin exact CI/dev interpreter. |
| Dependency policy | BLOCKS P0 implementation start only until bounded decision | Prefer standard library runtime; pin a JSON Schema 2020-12 validator as a dev/test dependency with lock/manifest and provenance. No dependency installed here. |
| JSON Schema validator | BLOCKS P0 implementation start only until selected | Select a pinned validator supporting draft 2020-12; test schema and strict duplicate-key parsing separately. |
| SQLite configuration/transactions | BLOCKS P1 acceptance, not P0 | Document journal/synchronous/foreign-key settings; test transaction contention, rollback and restart. No power-loss claim. |
| Deterministic clock | BLOCKS P0 testability | Define injectable monotonic/wall-clock facade and fixture clock advancement semantics. |
| Test isolation | BLOCKS P0 acceptance | Use temporary per-test DB/evidence directories, synthetic principals and no network/process APIs. |
| Protected external event-chain checkpoints | BLOCKS REAL BACKEND / production integrity qualification | Design and qualify independent checkpoint authority/storage later; hash chain alone cannot prevent privileged rewrite/rollback. |
| Remote credential-provider revocation | BLOCKS affected REAL BACKEND qualification | No qualified remote revocation interface is established. Keep capability unsupported; local simulated revocation is policy simulation only. |
| Formal reachability analysis | FUTURE ENHANCEMENT; may become acceptance requirement if transition complexity grows | Static graph references are not exhaustive proof. Independent design reviewer should inspect terminal paths. |
| Real power-loss durability | BLOCKS FUTURE PRODUCTION DURABILITY QUALIFICATION | Simulated failures are not hardware/power-loss evidence. |
| Mac VM launcher and isolation | BLOCKS MAC BACKEND QUALIFICATION | No capability assumed verified by this design. |
| Windows implementation inventory | BLOCKS WINDOWS INTEGRATION QUALIFICATION | Inspect current Windows Broker on Windows host; Mac evidence is insufficient. |
| Stage B disposition | OPERATOR DECISION REQUIRED; existing HOLD remains | This review does not execute, release, or supersede Stage B. |
| Production deployment/concurrency limits | OPERATOR DECISION REQUIRED before production | Outside simulated prototype scope. |

## Narrow RFC research scope for separately authorized access

Obtain the authoritative IETF RFC 8785 text. Review §§3–6 and Appendix B for JCS input constraints, serialization, primitive serialization, sorting, UTF-8 output and sample vectors. Review RFC 8259 parser requirements relevant to duplicate object member rejection and JSON text. Record exact normative clauses, map them to `CANONICAL-ENCODING.md`, and independently reproduce known-answer SHA-256 vectors including the contract's domain-separation framing. Do not research unrelated virtualization or architecture topics.
