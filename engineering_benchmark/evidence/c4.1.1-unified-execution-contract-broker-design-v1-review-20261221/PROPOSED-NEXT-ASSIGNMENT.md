# Proposed next assignment

**C4.1.1 Unified Execution Contract and Broker State Model V1.1 — design corrections only.**

Correct UEC-HIGH-01..03 in a versioned successor without editing V1. Define canonical request/grant digest, authorization issuer and revocation semantics, prepare/dispatch intent/ack/unknown, cancellation ordering, canonical orthogonal status dimensions, and a complete transition graph. Add event identity/ordering and capability qualification identity rules. Update consistency references and checklist. Keep simulated-backend prototype proposal in a separate implementation handoff.

Acceptance: no contradictory state terms; every state/transition has initiator, guards, durable event, side-effect boundary, idempotency and crash outcome; duplicate/concurrent/revoke/cancel races have one fail-closed result; schema encodes all immutable approval bindings and rejects unqualified capability requirements; recovery never replays ambiguity; evidence and QA remain separate. Independent design review accepts before prototype authorization.

Authorization required: documentation successor only is a separate operator decision. This review does not authorize implementation. A later prototype assignment must explicitly authorize nonproduction simulated-only code and tests, with no subprocess, network, VM, real permit, inference, Windows or production repository access.
