# Independent design review — C4.1.1 Unified Execution Architecture V1

Disposition: **CORRECTIONS REQUIRED** before simulated broker implementation.

## Reviewer and method

Reviewer: Codex in this review session. Independence limitation: no organizational reviewer identity or separation from the design author is established. I inspected the actual 19-file package, recomputed all 18 manifest entries, read both JSON schemas and transition data, compared state/terminal language and cross-references, and checked selected existing runner, VM and Windows evidence. This is design review only; proposed capabilities do not require runtime proof now.

## Package identity

Directory: `engineering_benchmark/assignment-drafts/c4.1.1-unified-execution-contract-broker-design-v1-20261221`.

Expected manifest SHA-256 `0e8d74828e544f46ad962bc589c28f9bacdf19e2cde7651a80fe3522b8ea119d` matches. It lists 18 other files; each actual byte hash matches; there are 19 total files. Both JSON schemas and `STATE-TRANSITIONS.json` parse. Frozen design unchanged.

## Findings

### HIGH — authorization consumption and dispatch state ordering is contradictory

`EXECUTION-CONTRACT-V1.md` says admission atomically consumes the grant and creates the attempt before dispatch, then distinguishes `CONSUMED_NOT_DISPATCHED`, `DISPATCH_INTENT_DURABLE`, `DISPATCH_ACKNOWLEDGED`, and `DISPATCH_UNKNOWN`. `STATE-TRANSITIONS.json` performs `AUTHORIZED -> ADMITTED` with consumption, then `ADMITTED -> PREPARING -> READY -> DISPATCH_INTENT -> RUNNING`. That ordering allows expensive/external worker allocation before durable dispatch intent, while `BROKER-STATE-MACHINE.md` says dispatch intent must be durable before side effect. It is unclear whether prepare/allocation is itself a side effect, and there is no explicit `DISPATCH_UNKNOWN` state transition or backend query result transition. The design also says revocation blocks future dispatch but does not define the serialization point against an already admitted/cancel-racing dispatch.

Minimum correction: define separate grant reservation/consumption semantics and explicit durable `PREPARE_INTENT/ACK/UNKNOWN` and `DISPATCH_INTENT/ACK/UNKNOWN`; specify the exact linearization points and cancellation/revocation ordering. Any uncertain backend call becomes non-replayable quarantine. A simulation must model crash between every intent and ack.

### HIGH — schema does not encode the proposed immutable authorization scope

The request schema binds grant ID and `scope_digest` but carries no canonical digest rule/algorithm version, grant issuer/principal, revocation epoch, or binding that proves scope_digest covers backend, limits and all request bindings. Request fields omit correlation ID, contract-compatible schema revision, environment values (only variable names), runtime identity separate from executable, and task/skill version details are optional/underspecified. The backend can be substituted after approval unless scope digest construction is normative. UUID `format` can be annotation-only in validators unless format assertion is enabled.

Minimum correction: define canonical serialization and digest coverage, issuer/principal, revocation/version semantics, backend pinning, and validation rules; add explicit immutable environment values or value digests, runtime identity, correlation/sequence and task/skill bindings. State prototype validation settings (including UUID format enforcement). Reject unknown/extra fields at every nested level.

### HIGH — state vocabulary and terminal outcomes disagree

Markdown declares terminal classifications `SUCCEEDED`, `FAILED`, `CANCELLED`, `TIMED_OUT`, `INCOMPLETE`, `QUARANTINED`, with execution, lifecycle, containment, evidence, authorization and QA as separate dimensions. State transitions instead finish at `ACCEPTED`, `REJECTED`, `QUARANTINED` and omit named execution terminal states, `DISPATCH_UNKNOWN`, consumed-not-dispatched, evidence-incomplete and `DISPOSED`. `BROKER-STATE-MACHINE.md` includes `DISPOSED`, but JSON transitions do not. No schema defines event or terminal record shape, duplicate/out-of-order event handling, or monotonic sequence rules.

Minimum correction: model lifecycle state separately from execution outcome, evidence status, authorization status, containment confidence and QA disposition. Enumerate one canonical state set and legal transition graph in both machine and prose forms. Define terminal immutability and late event handling.

## Nonblocking findings

- **MEDIUM:** request and attempt uniqueness rules are incomplete under concurrent admission. Define unique constraints for idempotency key scope, request digest, attempt ID and grant consumption; same key with different principal/project must not return another tenant’s record.
- **MEDIUM:** evidence event chain says prior-event digest but does not specify fork prevention, trusted sequence assignment, key custody, clock domains, or sealing transaction. Prototype can represent these as simulated invariants, but must not call itself durable/secure evidence.
- **MEDIUM:** capability schema allows arbitrary capability names and has no schema version or per-capability qualification identity/expiry, enforcement granularity, failure mode, or attestation identity. This is acceptable only if prototype validates against a fixed registry and reports simulated status without claiming backend proof.
- **MEDIUM:** recovery treats ambiguous worker state as quarantine, which is sound, but lacks an operator-authorized resolution/disposal transition and quarantine release criteria.
- **LOW:** qualification roadmap gate 4 currently says fixed native workload while initial implementation assignment requests simulated workers. Keep the first prototype entirely simulated and make native workload a later separately authorized gate.
- **LOW:** exact Windows inventory request is useful. Add broker build/revision, service identity/ACLs, RPC authentication, Hyper-V switch/virtual NIC policy, host/guest boundary, durable store transaction behavior, and specific stop/restart evidence. Preserve UNKNOWN until captured on Windows.

## Positive conclusions

The trust-plane split is coherent; models are untrusted proposers, execution authority owns admission, and QA remains separate. The Mac VM is correctly labeled proposed/unqualified; the Windows source is explicitly unavailable. The design correctly rejects PID-only authority, process-group-as-boundary reasoning, automatic replay, and acceptance based on exit status. It does not require real VM evidence to implement a simulated state machine.

## Implementation readiness

The architecture direction is suitable. The current contract/state specification is not sufficiently internally consistent to serve as an implementation oracle. Correct the three HIGH findings in a versioned design successor, then independently review that successor. After acceptance, a separate assignment can authorize a simulated-only broker prototype. No actual workload, subprocess, VM, network, Windows backend or real authorization may be included in that prototype.

## Preserved status

Stage A fixed AD01–AD10 only, accepted; authorization consumed. Stage B HOLD / NOT EXECUTED; authorization UNISSUED / UNCONSUMED. Phase 4D.1B and Track B NOT ACCEPTED. Phase 4D.2 and live benchmark inference HELD. Candidate skills remain CANDIDATE.
