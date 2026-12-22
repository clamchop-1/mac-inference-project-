# Candidate reusable lessons

Lifecycle CANDIDATE; no authoritative skill registry update.

- Cleanup authority should outlive the watchdog whose failure it handles; watchdog detects deadline, backend authority owns termination.
- Isolation and supervision solve different problems; neither substitutes for the other.
- Nested relative deadlines are not one end-to-end bound when startup, scheduling or syscalls can stall.
- Failure classification is not proof of containment or process absence.
- Source admission and runtime acceptance are separate evidence gates.
- Hashing a pathname does not prove the bytes later executed; bind immutable worker/input identities and reduce TOCTOU windows.
- Durable authorization consumption and dispatch need an explicit crash gap state; ambiguous attempts burn the grant and are not replayed.
- Evidence durability requires an independent owner, sealing semantics and recovery records.
- Backend capability negotiation must distinguish verified, proposed, unknown, unsupported and failed; no silent weaker fallback.
- Multi-agent permissions are per identity/task, not inherited from orchestration or model judgment.
- Reuse shared contracts and proven components through adapters; do not fork competing authorities.
- When lifecycle ownership is architectural, avoid repeated watchdog revisions that cannot change the failure domain.
- Long interruption recovery should reconcile parent/tree/branch and preserve a durable receipt before retry.
