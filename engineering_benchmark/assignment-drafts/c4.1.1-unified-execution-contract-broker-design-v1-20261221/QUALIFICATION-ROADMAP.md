# Qualification roadmap (proposals only)

No gates below are authorized for execution by this design assignment.

| Gate | Preconditions / artifacts | Proposed tests and negatives | Evidence / acceptance / stop |
|---|---|---|---|
| 1 Contract/threat acceptance | schemas, transitions, threat model, independent review | duplicate/replay, unsupported capability, confused-deputy analysis | review record; exact invariants accepted; stop on ambiguous authority |
| 2 Simulated broker | deterministic fake backend and state model | duplicate requests, crash at each transition, invalid transitions | event traces; no double dispatch; stop on state inconsistency |
| 3 Durable authorization/recovery | storage model and permit ledger design | crash before/after consume and dispatch, restart, lost ack | no replay; ambiguous attempts quarantined; stop on duplicate side effect |
| 4 Fixed inert native workload | accepted contract, approved exact test scope | normal, cancel, timeout, output flood, evidence failure, supervisor death | sealed evidence + reconcile; stop on missing terminal state |
| 5 Mac isolated worker | separately authorized pinned launcher/image and host preflight | mount/network/credential canaries; VM stop; guest death; broker death | capability evidence; stop on leak or uncertain reuse |
| 6 Concurrent isolation | Gate 5 accepted | cross-project reads, resource contention, cancel one of peers | no cross access; separate limits/evidence; stop on interference |
| 7 Windows backend | Windows inventory, authority map, exact platform package | ACL/reparse, job/VM lifecycle, restart/network/resource cases | native evidence mapped to common contract; stop on unknown enforcement |
| 8 Synthetic coding task | worker gates accepted; synthetic inputs | edit allowlist, test argv, denial cases, tool escapes | reproducible diff and QA trace; stop on boundary breach |
| 9 Independent QA integration | evidence schema and reviewer separation | tampered/missing evidence, false success, incomplete worker | QA can reject independently; stop if execution controls QA |
| 10 Controlled multi-agent | per-role grants, scheduler/budgets | concurrency, fairness, cancellation graph, budget races | isolated identities and reconciled budgets; stop on cross-role authority |
| 11 Live benchmark inference | all prior relevant gates accepted plus separate authorization | exact approved workload only | separately reviewed evidence; no inherited permission from earlier gates |

Stage B V5-03 remains frozen and held. If retained, it may later be a narrow fixed probe of a qualified broker’s identity/evidence path, but it does not qualify broker crash recovery or VM containment. A broker-focused inert workload is more useful for lifecycle architecture; it may supplement Stage B, not silently replace it. Any supersession requires a separate documented decision.
