# C4.1.1 Unified Execution Contract and Broker Lifecycle Design V1

Status: NONPRODUCTION DESIGN; no broker, VM, workload, authorization or host configuration was created or changed. This package records a proposal for independent review.

## Purpose

Define one fail-closed cross-platform execution contract, a trusted lifecycle authority, and separately qualified worker backends. The first Mac backend candidate is a disposable Linux VM controlled by a trusted Mac host broker. Windows Broker/Hyper-V remains a separate backend and authority domain. Mac inference, orchestration, memory and scheduling must work while Windows is off.

## Authority and evidence

The AI control plane proposes tasks; it cannot dispatch directly. A trusted execution authority validates immutable scope, consumes an exact grant atomically, allocates a worker and records lifecycle state. Untrusted workers receive only scoped inputs and capabilities. Independent QA decides acceptance. Backend claims must cite versioned qualification evidence and report VERIFIED, PROPOSED, UNKNOWN, UNSUPPORTED or FAILED_QUALIFICATION.

## Package contents

See `ARCHITECTURE.md`, `THREAT-MODEL.md`, `EXECUTION-CONTRACT-V1.md`, the JSON schema, lifecycle/state documents, backend designs, evidence/recovery, reuse audit, multi-agent integration, roadmap and open decisions. JSON files are declarative specifications, not implementations.

## Continuity checkpoint

Checkpoint 1: inventory audit and identity reconciliation completed. Stage B local identities match expected pinned digests and 75 row comparisons were recomputed; full current-main byte comparison and complete extraction-scope regeneration remain unavailable/not completed. Existing Windows source is unavailable in this Mac workspace. No frozen artifact changed.

Pending: architecture and threat model, contract/schema, broker states/transitions, backend capability schema, Mac/Windows designs, evidence/recovery matrix, reuse audit, multi-agent integration, qualification gates, decisions, candidate lessons, review checklist, final manifest.

Preserved status: Stage A accepted only for fixed AD01–AD10; authorization consumed. Stage B HOLD, NOT EXECUTED; proposed authorization unissued/unconsumed. Phase 4D.1B and Track B NOT ACCEPTED; Phase 4D.2 and live benchmark inference HELD. Candidate skills remain CANDIDATE.
