# Implementation readiness review

## Assessment

The P0–P6 sequence is practical for a synthetic-only broker: deterministic validation and fixtures; transactional admission; state evaluator; simulated operation protocol; restart/fault recovery; evidence publication; integrated simulated qualification. No real subprocess, VM, model, Windows connection, production credential, or external service is required.

The first prototype boundaries are appropriately small: a local programmatic API/CLI, a trusted test fixture repository, SQLite candidate persistence, typed transitions, synthetic worker handles, simulator-only ground truth accessible only through query interface, and synthetic evidence. No web service or agent orchestration is required.

## Design clarifications for implementation

1. Treat SQLite as a candidate with explicit transaction mode and foreign keys; test serialization and restart semantics. SQLite cannot atomically control a backend call.
2. Use a deterministic clock interface for expiry, timeout and event timestamps; tests must advance a fixture clock explicitly.
3. Keep one complete operation record per operation identity. Do not let `latest_operation` replace the collection.
4. Make fault injection return separate `effect_occurred` and `broker_observed_outcome` facts. Broker code must learn ground truth only through backend query.
5. Compare scenario expectations field by field; record unsupported scenarios as deferred, not passed.
6. Keep the source under `engineering_benchmark/prototypes/simulated-broker-v1/` and prohibit host process/VM APIs in the prototype scope.

These clarify implementation contracts already present and do not require a design amendment. Python and validator choice are bounded implementation decisions.

## Required prototype acceptance

Eventually demonstrate deterministic authorization decisions; tested concurrent single-use grant consumption; tenant-filtered lookups; durable intent-before-effect in simulator traces; no automatic replay after ambiguous dispatch; correct cancellation/timeout distinctions; restart reconciliation; retained quarantine resources for unknown workers; rejection of unqualified capability; separate evidence and QA states; reproducible test evidence. No actual OS isolation or production durability claim.
