# Simulated prototype readiness

Real Mac/Windows capabilities need not be qualified for a simulator. Architectural invariants do need a precise oracle first, hence CORRECTIONS REQUIRED.

## Small first implementation after correction/review

```text
broker_sim/
  api_types.py          # immutable request, grant, event, outcome dataclasses
  validation.py         # strict schema + canonical digest + capability intersection
  repository.py         # transaction interface
  sqlite_repository.py  # candidate local transactional persistence adapter
  state_machine.py      # pure transition reducer and guards
  authorization.py      # atomic one-use accounting in same DB transaction as attempt
  backend_protocol.py   # typed simulated backend interface only
  simulated_backend.py  # deterministic side-effect/ack/crash/cancel fault injection
  evidence.py           # append-only event sequence, bounded synthetic outputs, seal state
  recovery.py           # reopen and reconcile simulated backend handles; quarantine unknown
  cli_or_api.py         # in-process test API; no shell or subprocess
```

SQLite is a reasonable first adapter for one-process simulated development because it provides transactions, uniqueness constraints and restartable local state without a service dependency. It does not atomically control an external VM, prove host-power-loss durability, provide distributed multi-host consensus, or establish secure key custody. Select journal/synchronous settings only after explicit durability goals; test process crash and document power-loss limits. Keep repository interface separate so future durable service storage can replace it.

No subprocess, socket, network, VM, model, host filesystem workload, Windows connection or production path access. Simulated backend effects are in-memory/durable fake records only; test injection represents side effect + lost acknowledgement without starting anything external.

## Future tests (not run)

Schema rejection and canonical digests; same-key/same-digest idempotency; cross-project collision; concurrent grant consume; expiry/revoke races; crash at every transaction boundary; prepare/dispatch side effect with lost ack; duplicate/out-of-order/conflicting events; cancel/completion race; evidence truncation/partial seal; repository restart; corrupt event chain; quarantine never replayed; capability downgrade; unsupported limit; fairness/budget reservations. Tests must assert no backend call when admission fails and exactly one logical dispatch under ambiguity.
