# Proposed minimal Docker lifecycle adapter interface

Status: design only. No implementation, container operation, or runtime qualification is authorized. The adapter is a broker-owned backend implementation for one fixed synthetic QA workload at a time. Agents receive no Docker socket or Docker authority.

## Typed operations

All methods accept validated value objects, durable operation references, exact identities, and bounded budgets. They reject unknown fields. They never accept a raw CLI string, arbitrary image reference, mount, environment map, shell, network mode, or Docker options.

- `prepare(spec: AuthorizedContainerSpec, op: DurableOperationRef) -> CreatedHandle`: commit PREPARE intent first; create a stopped container from the exact pinned platform image and policy; return the full immutable container ID and daemon/backend epoch.
- `verify_prepared(handle: CreatedHandle, expected: EffectiveConfigIdentity) -> PolicyObservation`: inspect the exact ID and compare effective image, command, user, environment, mounts, namespaces, resources, capabilities, security options, restart policy and logging configuration. Start is forbidden on mismatch or incomplete observation.
- `dispatch(handle, op) -> StartObservation`: after durable DISPATCH intent, start only the exact verified ID; reconcile lost acknowledgement by inspect/query, never replay.
- `observe(handle) -> ContainerStateObservation`: inspect by full ID and bind daemon identity/epoch plus observation time.
- `wait(handle, deadline: MonotonicDeadline, cancel: CancellationRef) -> CompletionObservation`: wait is only an observation channel; a separate lifecycle owner enforces deadline and cancellation.
- `collect(handle, budget: EvidenceBudget) -> BoundedArtifactSet`: read fixed output artifacts through an allowlisted mechanism, enforce per-file/combined limits, hash and seal; do not collect arbitrary container paths.
- `terminate(handle, op, reason: StopReason) -> TerminationObservation`: journal T14 intent, request graceful stop with fixed grace, inspect exact ID, then record at most the configured escalation; return confirmed or UNKNOWN.
- `dispose(handle, op) -> RemovalObservation`: after evidence is sealed and terminal state established, remove only the bound full ID; verify a subsequent exact-ID query shows absence under the same daemon epoch.
- `reconcile(op_id: OperationId, attempt_id: AttemptId) -> ReconciliationFacts`: query exact durable operation and owned handle; report facts without replay or replacement allocation.

`CreatedHandle` includes container_id (full 64-hex identity), backend_id, daemon_epoch, attempt_id, prepare_operation_id, image_index_digest, platform_manifest_digest, effective_config_digest, and durable observation reference. The persisted backend handle is adapter-specific and linked from the existing external operation/reservation records. Labels include broker instance, attempt ID, operation ID and configuration digest to help find a lost create response; labels do not authorize or independently prove ownership.

`AuthorizedContainerSpec` contains only an approved workload ID/version, exact image digest/platform, staged input identity list, fixed command ID (not shell text), UID/GID, environment profile ID, security profile ID, resource profile ID, and output profile ID. The trusted adapter resolves these identifiers to fixed values.

## Contract mapping

Reuse existing admission, grant consumption, canonical scope digest, attempt state, backend capability qualification, durable event ledger, operation intent, revocation serialization, evidence sealing and independent QA. Map broker transitions to adapter calls: T05 allocation/reservation, T07 PREPARE, T09 DISPATCH, T12 deadline disposition, T14/T15 terminate intent/result, T16/T17 evidence collection/seal, T19 reconciliation, T20 quarantine, T22/T23 disposal, T24 close, and T28 resource release only after ownership, containment, evidence and disposal facts permit it. No adapter call substitutes for a broker transition.

## Trusted boundary

The adapter runs in a trusted host lifecycle owner with Docker Engine access; workload containers have no socket. The broker authorizes exact policy and operation identity. Docker Desktop daemon, its Linux guest, host file-sharing implementation, macOS host and lifecycle owner are trusted computing base. The design does not claim universal containment or protection from a compromised Docker Desktop/host.
