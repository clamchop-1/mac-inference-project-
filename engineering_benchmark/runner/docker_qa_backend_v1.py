"""Pure lifecycle and policy model for a fixed synthetic Docker QA workload.

This module has no Docker, process, filesystem, or network adapter. Operations
are evaluated against explicitly supplied facts and an injected fake backend.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass, replace
from enum import Enum
import hashlib
import json
import re
from typing import Iterable, TypeAlias


class PolicyError(ValueError):
    pass


class TransitionError(ValueError):
    pass


def _atom(value: str, label: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value):
        raise ValueError(f"invalid {label}")
    return value


def _digest(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("digest must be 64 lowercase hexadecimal characters")
    return value


def _identity_value(value: object) -> object:
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {item.name: _identity_value(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, tuple):
        return [_identity_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _identity_value(value[key]) for key in sorted(value)}
    if value is None or isinstance(value, (str, int, bool)):
        return value
    raise TypeError("unsupported value in configuration identity")


def _stable_identity(value: object) -> str:
    encoded = json.dumps(_identity_value(value), sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class AttemptId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "attempt id")


@dataclass(frozen=True, slots=True)
class WorkloadId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "workload id")


@dataclass(frozen=True, slots=True)
class AuthorizationId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "authorization id")


@dataclass(frozen=True, slots=True)
class BackendId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "backend id")


@dataclass(frozen=True, slots=True)
class DaemonEpoch:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "daemon epoch")


@dataclass(frozen=True, slots=True)
class PolicyProfileId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "policy profile id")


@dataclass(frozen=True, slots=True)
class CommandId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "fixed command id")


@dataclass(frozen=True, slots=True)
class OperationId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "operation id")


@dataclass(frozen=True, slots=True)
class DurableCommitRef:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "durable commit reference")


@dataclass(frozen=True, slots=True)
class ContainerId:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not re.fullmatch(r"[0-9a-f]{64}", self.value):
            raise ValueError("container id must be the full 64-character lowercase hex id")


@dataclass(frozen=True, slots=True)
class Digest:
    value: str

    def __post_init__(self) -> None:
        _digest(self.value)


@dataclass(frozen=True, slots=True)
class ImageIdentity:
    index_digest: Digest
    platform_manifest_digest: Digest
    config_digest: Digest
    platform: str

    def __post_init__(self) -> None:
        if not all(isinstance(item, Digest) for item in
                   (self.index_digest, self.platform_manifest_digest, self.config_digest)):
            raise ValueError("image identity requires typed digests")
        if self.platform != "linux/arm64/v8":
            raise ValueError("unsupported image platform")


@dataclass(frozen=True, slots=True)
class StagedInputId:
    value: str

    def __post_init__(self) -> None:
        _atom(self.value, "staged input id")


@dataclass(frozen=True, slots=True)
class StagedInput:
    input_id: StagedInputId
    digest: Digest
    mount_token: str

    def __post_init__(self) -> None:
        if not isinstance(self.input_id, StagedInputId) or not isinstance(self.digest, Digest):
            raise ValueError("staged input requires typed identity and digest")
        _atom(self.mount_token, "mount token")


@dataclass(frozen=True, slots=True)
class PolicyReferences:
    security: PolicyProfileId
    resources: PolicyProfileId
    output: PolicyProfileId
    environment: PolicyProfileId

    def __post_init__(self) -> None:
        if not all(isinstance(item, PolicyProfileId) for item in
                   (self.security, self.resources, self.output, self.environment)):
            raise ValueError("policy references must be typed profile identities")


@dataclass(frozen=True, slots=True)
class AuthorizedContainerSpec:
    attempt_id: AttemptId
    workload_id: WorkloadId
    authorization_id: AuthorizationId
    backend_id: BackendId
    daemon_epoch: DaemonEpoch
    image: ImageIdentity
    staged_inputs: tuple[StagedInput, ...]
    command_id: CommandId
    policy_refs: PolicyReferences

    def __post_init__(self) -> None:
        if (not isinstance(self.attempt_id, AttemptId) or not isinstance(self.workload_id, WorkloadId) or
                not isinstance(self.authorization_id, AuthorizationId) or
                not isinstance(self.backend_id, BackendId) or
                not isinstance(self.daemon_epoch, DaemonEpoch) or
                not isinstance(self.image, ImageIdentity) or not isinstance(self.command_id, CommandId) or
                not isinstance(self.policy_refs, PolicyReferences)):
            raise ValueError("container specification requires typed identities")
        if not isinstance(self.staged_inputs, tuple) or not self.staged_inputs or any(
                not isinstance(item, StagedInput) for item in self.staged_inputs):
            raise ValueError("at least one pinned staged input is required")
        ids = tuple(item.input_id for item in self.staged_inputs)
        tokens = tuple(item.mount_token for item in self.staged_inputs)
        if len(set(ids)) != len(ids) or len(set(tokens)) != len(tokens):
            raise ValueError("staged input identities and mount tokens must be unique")


class ProfileState(str, Enum):
    UNRESOLVED = "UNRESOLVED"
    SYNTHETIC_RESOLVED = "SYNTHETIC_RESOLVED"
    VERIFIED = "VERIFIED"


class ExecutionPurpose(str, Enum):
    SYNTHETIC_MODEL = "SYNTHETIC_MODEL"
    REAL_BACKEND = "REAL_BACKEND"


@dataclass(frozen=True, slots=True)
class ProfileBinding:
    profile_id: PolicyProfileId
    state: ProfileState
    backend_id: BackendId | None
    workload_id: WorkloadId | None

    def __post_init__(self) -> None:
        if (not isinstance(self.profile_id, PolicyProfileId) or
                not isinstance(self.state, ProfileState) or
                (self.backend_id is not None and not isinstance(self.backend_id, BackendId)) or
                (self.workload_id is not None and not isinstance(self.workload_id, WorkloadId))):
            raise ValueError("policy binding requires typed identity and state")


@dataclass(frozen=True, slots=True)
class SecurityProfile:
    binding: ProfileBinding
    network_mode: str | None
    read_only_root: bool | None
    uid: int | None
    gid: int | None
    dropped_capabilities: tuple[str, ...] | None
    no_new_privileges: bool | None
    seccomp_identity: Digest | None
    tty: bool | None
    log_driver: str | None
    auto_remove: bool | None
    restart_policy: str | None


@dataclass(frozen=True, slots=True)
class ResourceProfile:
    binding: ProfileBinding
    cpu_millis: int | None
    memory_bytes: int | None
    pids_limit: int | None
    tmpfs_bytes: int | None
    evidence_bytes: int | None


@dataclass(frozen=True, slots=True)
class OutputProfile:
    binding: ProfileBinding
    stdout_bytes: int | None
    stderr_bytes: int | None
    combined_bytes: int | None
    post_termination_drain_bytes: int | None


@dataclass(frozen=True, slots=True)
class EnvironmentProfile:
    binding: ProfileBinding
    exact_match: bool | None
    expected_entries: tuple[str, ...] | None


PolicyProfile: TypeAlias = SecurityProfile | ResourceProfile | OutputProfile | EnvironmentProfile


@dataclass(frozen=True, slots=True)
class ResolvedPolicy:
    security: SecurityProfile
    resources: ResourceProfile
    output: OutputProfile
    environment: EnvironmentProfile
    purpose: ExecutionPurpose


def _binding(profile: PolicyProfile, expected_id: PolicyProfileId,
             spec: AuthorizedContainerSpec, purpose: ExecutionPurpose) -> None:
    b = profile.binding
    if b.profile_id != expected_id:
        raise PolicyError("policy identity mismatch")
    if b.backend_id != spec.backend_id or b.workload_id != spec.workload_id:
        raise PolicyError("policy is not applicable to this backend and workload")
    if b.state == ProfileState.UNRESOLVED:
        raise PolicyError("unresolved policy profile")
    if purpose == ExecutionPurpose.REAL_BACKEND and b.state != ProfileState.VERIFIED:
        raise PolicyError("real-backend use requires a verified policy profile")
    if purpose == ExecutionPurpose.SYNTHETIC_MODEL and b.state not in (
            ProfileState.SYNTHETIC_RESOLVED, ProfileState.VERIFIED):
        raise PolicyError("policy is not resolved for synthetic modeling")


def _positive(value: int | None, label: str, allow_zero: bool = False) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < (0 if allow_zero else 1):
        raise PolicyError(f"unresolved or invalid {label}")


def _validate_environment_entries(entries: tuple[str, ...] | None) -> None:
    if entries is None or not isinstance(entries, tuple):
        raise PolicyError("unresolved exact environment")
    names: list[str] = []
    for entry in entries:
        if not isinstance(entry, str) or "=" not in entry:
            raise PolicyError("environment entry must distinguish name and value")
        name, _value = entry.split("=", 1)
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise PolicyError("invalid environment variable name")
        names.append(name)
    if len(names) != len(set(names)):
        raise PolicyError("duplicate or ambiguous environment variable")


def resolve_policy(spec: AuthorizedContainerSpec, profiles: Iterable[PolicyProfile],
                   purpose: ExecutionPurpose) -> ResolvedPolicy:
    """Resolve all four exact profile identities; never supplies defaults."""
    by_id: dict[PolicyProfileId, PolicyProfile] = {}
    for profile in profiles:
        profile_id = profile.binding.profile_id
        if profile_id in by_id:
            raise PolicyError("duplicate policy profile identity")
        by_id[profile_id] = profile
    refs = spec.policy_refs
    expected = ((refs.security, SecurityProfile), (refs.resources, ResourceProfile),
                (refs.output, OutputProfile), (refs.environment, EnvironmentProfile))
    resolved: list[PolicyProfile] = []
    for profile_id, kind in expected:
        profile = by_id.get(profile_id)
        if profile is None or not isinstance(profile, kind):
            raise PolicyError("missing or unsupported policy profile")
        _binding(profile, profile_id, spec, purpose)
        resolved.append(profile)
    security, resources, output, environment = resolved
    assert isinstance(security, SecurityProfile)
    assert isinstance(resources, ResourceProfile)
    assert isinstance(output, OutputProfile)
    assert isinstance(environment, EnvironmentProfile)
    if (security.network_mode != "none" or security.read_only_root is not True or
            type(security.uid) is not int or type(security.gid) is not int or
            security.uid < 1 or security.gid < 1 or
            security.dropped_capabilities != ("ALL",) or
            security.no_new_privileges is not True or not isinstance(security.seccomp_identity, Digest) or
            security.tty is not False or security.log_driver != "none" or
            security.auto_remove is not False or security.restart_policy != "no"):
        raise PolicyError("unsupported or unresolved security policy")
    _positive(resources.cpu_millis, "CPU limit")
    _positive(resources.memory_bytes, "memory limit")
    _positive(resources.pids_limit, "process limit")
    _positive(resources.tmpfs_bytes, "temporary storage limit")
    _positive(resources.evidence_bytes, "evidence storage limit")
    _positive(output.stdout_bytes, "stdout budget", allow_zero=True)
    _positive(output.stderr_bytes, "stderr budget", allow_zero=True)
    _positive(output.combined_bytes, "combined output budget", allow_zero=True)
    _positive(output.post_termination_drain_bytes, "post-termination drain budget", allow_zero=True)
    if environment.exact_match is not True:
        raise PolicyError("environment policy must require exact matching")
    _validate_environment_entries(environment.expected_entries)
    return ResolvedPolicy(security, resources, output, environment, purpose)


@dataclass(frozen=True, slots=True)
class MountObservation:
    input_id: StagedInputId
    digest: Digest
    mount_token: str
    read_only: bool


@dataclass(frozen=True, slots=True)
class EffectiveConfigurationObservation:
    complete: bool
    container_id: ContainerId | None
    attempt_id: AttemptId | None
    backend_id: BackendId | None
    daemon_epoch: DaemonEpoch | None
    image: ImageIdentity | None
    command_id: CommandId | None
    uid: int | None
    gid: int | None
    environment_entries: tuple[str, ...] | None
    mounts: tuple[MountObservation, ...] | None
    network_mode: str | None
    read_only_root: bool | None
    dropped_capabilities: tuple[str, ...] | None
    no_new_privileges: bool | None
    seccomp_identity: Digest | None
    tty: bool | None
    log_driver: str | None
    auto_remove: bool | None
    restart_policy: str | None
    cpu_millis: int | None
    memory_bytes: int | None
    pids_limit: int | None
    tmpfs_bytes: int | None


class ConfigStatus(str, Enum):
    MATCH = "MATCH"
    MISMATCH = "MISMATCH"
    INCOMPLETE = "INCOMPLETE"


@dataclass(frozen=True, slots=True)
class ConfigComparison:
    status: ConfigStatus
    mismatches: tuple[str, ...]
    expected_identity: str
    observed_identity: str | None


def compare_configuration(spec: AuthorizedContainerSpec, policy: ResolvedPolicy,
                          handle: "ContainerHandle",
                          observed: EffectiveConfigurationObservation) -> ConfigComparison:
    expected_identity = _stable_identity((spec, policy))
    try:
        observed_identity = _stable_identity(observed)
    except (TypeError, ValueError):
        observed_identity = None
    if observed.complete is not True:
        return ConfigComparison(ConfigStatus.INCOMPLETE, ("observation_incomplete",),
                                expected_identity, observed_identity)
    required_values = (observed.container_id, observed.attempt_id, observed.backend_id,
                       observed.daemon_epoch, observed.image, observed.command_id,
                       observed.uid, observed.gid, observed.environment_entries,
                       observed.mounts, observed.network_mode, observed.read_only_root,
                       observed.dropped_capabilities, observed.no_new_privileges,
                       observed.seccomp_identity, observed.tty, observed.log_driver,
                       observed.auto_remove, observed.restart_policy, observed.cpu_millis,
                       observed.memory_bytes, observed.pids_limit, observed.tmpfs_bytes)
    if any(value is None for value in required_values):
        return ConfigComparison(ConfigStatus.INCOMPLETE, ("required_observation_missing",),
                                expected_identity, observed_identity)
    integer_values = (observed.uid, observed.gid, observed.cpu_millis,
                      observed.memory_bytes, observed.pids_limit, observed.tmpfs_bytes)
    if any(type(value) is not int for value in integer_values):
        return ConfigComparison(ConfigStatus.INCOMPLETE, ("integer_observation_invalid",),
                                expected_identity, observed_identity)
    boolean_values = (observed.read_only_root, observed.no_new_privileges,
                      observed.tty, observed.auto_remove)
    if any(type(value) is not bool for value in boolean_values):
        return ConfigComparison(ConfigStatus.INCOMPLETE, ("boolean_observation_invalid",),
                                expected_identity, observed_identity)
    if (not isinstance(observed.image, ImageIdentity) or
            not isinstance(observed.command_id, CommandId) or
            not isinstance(observed.container_id, ContainerId) or
            not isinstance(observed.environment_entries, tuple) or
            not isinstance(observed.mounts, tuple) or
            any(not isinstance(item, MountObservation) for item in observed.mounts) or
            not isinstance(observed.dropped_capabilities, tuple)):
        return ConfigComparison(ConfigStatus.INCOMPLETE, ("typed_observation_invalid",),
                                expected_identity, observed_identity)
    if any(not isinstance(item.input_id, StagedInputId) or not isinstance(item.digest, Digest) or
           not isinstance(item.mount_token, str) or type(item.read_only) is not bool
           for item in observed.mounts):
        return ConfigComparison(ConfigStatus.INCOMPLETE, ("mount_observation_invalid",),
                                expected_identity, observed_identity)
    try:
        _validate_environment_entries(observed.environment_entries)
    except PolicyError:
        return ConfigComparison(ConfigStatus.MISMATCH, ("environment_ambiguous",),
                                expected_identity, observed_identity)
    expected_mounts = tuple(sorted(
        (MountObservation(item.input_id, item.digest, item.mount_token, True)
         for item in spec.staged_inputs), key=lambda item: item.input_id.value))
    actual_mounts = tuple(sorted(observed.mounts, key=lambda item: item.input_id.value))
    fields = {
        "container_id": (observed.container_id, handle.container_id),
        "attempt_id": (observed.attempt_id, spec.attempt_id),
        "backend_id": (observed.backend_id, spec.backend_id),
        "daemon_epoch": (observed.daemon_epoch, spec.daemon_epoch),
        "image": (observed.image, spec.image),
        "command_id": (observed.command_id, spec.command_id),
        "uid": (observed.uid, policy.security.uid),
        "gid": (observed.gid, policy.security.gid),
        "environment": (tuple(sorted(observed.environment_entries)),
                        tuple(sorted(policy.environment.expected_entries))),
        "mounts": (actual_mounts, expected_mounts),
        "network_mode": (observed.network_mode, policy.security.network_mode),
        "read_only_root": (observed.read_only_root, policy.security.read_only_root),
        "dropped_capabilities": (observed.dropped_capabilities,
                                 policy.security.dropped_capabilities),
        "no_new_privileges": (observed.no_new_privileges,
                              policy.security.no_new_privileges),
        "seccomp_identity": (observed.seccomp_identity, policy.security.seccomp_identity),
        "tty": (observed.tty, policy.security.tty),
        "log_driver": (observed.log_driver, policy.security.log_driver),
        "auto_remove": (observed.auto_remove, policy.security.auto_remove),
        "restart_policy": (observed.restart_policy, policy.security.restart_policy),
        "cpu_millis": (observed.cpu_millis, policy.resources.cpu_millis),
        "memory_bytes": (observed.memory_bytes, policy.resources.memory_bytes),
        "pids_limit": (observed.pids_limit, policy.resources.pids_limit),
        "tmpfs_bytes": (observed.tmpfs_bytes, policy.resources.tmpfs_bytes),
    }
    mismatches = tuple(name for name, (actual, expected) in fields.items() if actual != expected)
    observed_identity = _stable_identity(tuple((k, v[0]) for k, v in fields.items()))
    return ConfigComparison(ConfigStatus.MISMATCH if mismatches else ConfigStatus.MATCH,
                            mismatches, expected_identity, observed_identity)


class OperationKind(str, Enum):
    PREPARE = "PREPARE"
    DISPATCH = "DISPATCH"
    TERMINATE = "TERMINATE"
    DISPOSE = "DISPOSE"


@dataclass(frozen=True, slots=True)
class DurableIntent:
    operation_id: OperationId
    attempt_id: AttemptId
    authorization_id: AuthorizationId
    backend_id: BackendId
    daemon_epoch: DaemonEpoch
    kind: OperationKind
    payload_digest: Digest
    sequence: int
    commit_ref: DurableCommitRef
    authorized: bool
    committed: bool

    def __post_init__(self) -> None:
        if (not isinstance(self.operation_id, OperationId) or not isinstance(self.attempt_id, AttemptId) or
                not isinstance(self.authorization_id, AuthorizationId) or
                not isinstance(self.backend_id, BackendId) or not isinstance(self.daemon_epoch, DaemonEpoch) or
                not isinstance(self.kind, OperationKind) or not isinstance(self.payload_digest, Digest) or
                not isinstance(self.commit_ref, DurableCommitRef) or
                not isinstance(self.authorized, bool) or not isinstance(self.committed, bool)):
            raise ValueError("durable intent requires typed identity and explicit authorization facts")
        if not isinstance(self.sequence, int) or isinstance(self.sequence, bool) or self.sequence < 1:
            raise ValueError("intent sequence must be positive")


@dataclass(frozen=True, slots=True)
class ContainerHandle:
    container_id: ContainerId
    attempt_id: AttemptId
    backend_id: BackendId
    daemon_epoch: DaemonEpoch
    prepare_operation_id: OperationId

    def __post_init__(self) -> None:
        if (not isinstance(self.container_id, ContainerId) or not isinstance(self.attempt_id, AttemptId) or
                not isinstance(self.backend_id, BackendId) or not isinstance(self.daemon_epoch, DaemonEpoch) or
                not isinstance(self.prepare_operation_id, OperationId)):
            raise ValueError("container handle requires typed full identities")


class ExternalOutcome(str, Enum):
    PERFORMED = "PERFORMED"
    NOT_PERFORMED = "NOT_PERFORMED"
    UNKNOWN = "UNKNOWN"


class AttemptPhase(str, Enum):
    ALLOCATED = "ALLOCATED"
    PREPARED = "PREPARED"
    PREPARE_NOT_PERFORMED = "PREPARE_NOT_PERFORMED"
    RUNNING = "RUNNING"
    DISPATCH_NOT_PERFORMED = "DISPATCH_NOT_PERFORMED"
    TERMINATING = "TERMINATING"
    TERMINAL = "TERMINAL"
    DISPOSED = "DISPOSED"
    QUARANTINED = "QUARANTINED"


class TerminationState(str, Enum):
    NOT_REQUESTED = "NOT_REQUESTED"
    REQUESTED = "REQUESTED"
    CONFIRMED = "CONFIRMED"
    UNKNOWN = "UNKNOWN"


class ExecutionOutcome(str, Enum):
    UNKNOWN = "UNKNOWN"
    NOT_DISPATCHED = "NOT_DISPATCHED"
    EXITED_ZERO = "EXITED_ZERO"
    EXITED_NONZERO = "EXITED_NONZERO"


class ContainmentState(str, Enum):
    UNKNOWN = "UNKNOWN"
    TERMINAL_CONTAINER_OBSERVED = "TERMINAL_CONTAINER_OBSERVED"


class IndependentQADisposition(str, Enum):
    NOT_REVIEWED = "NOT_REVIEWED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    INCOMPLETE = "INCOMPLETE"


class EvidenceState(str, Enum):
    PENDING = "PENDING"
    COLLECTED_UNSEALED = "COLLECTED_UNSEALED"
    SEALED_VALID = "SEALED_VALID"
    SEALED_INVALID = "SEALED_INVALID"
    INCOMPLETE = "INCOMPLETE"


@dataclass(frozen=True, slots=True)
class AttemptState:
    attempt_id: AttemptId
    backend_id: BackendId
    daemon_epoch: DaemonEpoch
    authorization_id: AuthorizationId
    phase: AttemptPhase = AttemptPhase.ALLOCATED
    container: ContainerHandle | None = None
    config_status: ConfigStatus | None = None
    expected_config_identity: str | None = None
    observed_config_identity: str | None = None
    intents: tuple[DurableIntent, ...] = ()
    execution_outcome: ExecutionOutcome = ExecutionOutcome.UNKNOWN
    container_terminal_observed: bool = False
    termination_state: TerminationState = TerminationState.NOT_REQUESTED
    containment_state: ContainmentState = ContainmentState.UNKNOWN
    evidence_state: EvidenceState = EvidenceState.PENDING
    evidence_complete: bool | None = None
    evidence_valid: bool | None = None
    evidence_sealed: bool = False
    independent_qa_disposition: IndependentQADisposition = IndependentQADisposition.NOT_REVIEWED
    cleanup_verified: bool = False
    reservation_held: bool = True
    quarantine_reasons: tuple[str, ...] = ()
    client_interrupted: bool = False

    def __post_init__(self) -> None:
        if (not isinstance(self.attempt_id, AttemptId) or not isinstance(self.authorization_id, AuthorizationId) or
                not isinstance(self.backend_id, BackendId) or not isinstance(self.daemon_epoch, DaemonEpoch) or
                not isinstance(self.phase, AttemptPhase) or not isinstance(self.execution_outcome, ExecutionOutcome) or
                not isinstance(self.termination_state, TerminationState) or
                not isinstance(self.containment_state, ContainmentState) or
                not isinstance(self.evidence_state, EvidenceState) or
                not isinstance(self.independent_qa_disposition, IndependentQADisposition)):
            raise ValueError("attempt state requires typed identity and explicit lifecycle states")
        if not isinstance(self.intents, tuple) or any(not isinstance(item, DurableIntent) for item in self.intents):
            raise ValueError("attempt intents must be an immutable tuple")


def _quarantine(state: AttemptState, reason: str) -> AttemptState:
    return replace(state, phase=AttemptPhase.QUARANTINED, reservation_held=True,
                   quarantine_reasons=state.quarantine_reasons + (reason,))


def record_intent(state: AttemptState, intent: DurableIntent) -> AttemptState:
    if not intent.authorized or not intent.committed:
        raise TransitionError("authorized durable operation intent must commit before side effect")
    if (intent.attempt_id != state.attempt_id or intent.authorization_id != state.authorization_id or
            intent.backend_id != state.backend_id or
            intent.daemon_epoch != state.daemon_epoch):
        raise TransitionError("intent identity does not match attempt/backend epoch")
    if any(item.operation_id == intent.operation_id for item in state.intents):
        raise TransitionError("duplicate operation identity")
    if state.intents and intent.sequence <= max(item.sequence for item in state.intents):
        raise TransitionError("intent sequence must increase")
    if any(item.kind == intent.kind for item in state.intents):
        raise TransitionError("same-attempt operation replay is prohibited")
    return replace(state, intents=state.intents + (intent,))


def _intent(state: AttemptState, operation_id: OperationId, kind: OperationKind) -> DurableIntent:
    matches = tuple(i for i in state.intents if i.operation_id == operation_id and i.kind == kind and
                    i.authorization_id == state.authorization_id and i.committed and i.authorized)
    if len(matches) != 1:
        raise TransitionError("exact committed intent is required")
    return matches[0]


def apply_prepare_result(state: AttemptState, intent_id: OperationId, outcome: ExternalOutcome,
                         handle: ContainerHandle | None) -> AttemptState:
    intent = _intent(state, intent_id, OperationKind.PREPARE)
    if not isinstance(outcome, ExternalOutcome):
        return _quarantine(state, "prepare outcome type is unknown")
    if state.container is not None or state.phase != AttemptPhase.ALLOCATED:
        raise TransitionError("prepare is not admissible in this state")
    if outcome == ExternalOutcome.PERFORMED:
        if not isinstance(handle, ContainerHandle):
            return _quarantine(state, "performed prepare lacks full container identity")
        if (handle.attempt_id != state.attempt_id or handle.backend_id != state.backend_id or
                handle.daemon_epoch != state.daemon_epoch or
                handle.prepare_operation_id != intent.operation_id):
            return _quarantine(state, "prepare ownership or identity mismatch")
        return replace(state, phase=AttemptPhase.PREPARED, container=handle)
    if handle is not None:
        return _quarantine(state, "nonperformed/unknown prepare supplied a container handle")
    if outcome == ExternalOutcome.UNKNOWN:
        return _quarantine(state, "ambiguous prepare; reconcile exact operation without replay")
    return replace(state, phase=AttemptPhase.PREPARE_NOT_PERFORMED,
                   execution_outcome=ExecutionOutcome.NOT_DISPATCHED)


def apply_prepare_reconciliation(state: AttemptState, intent_id: OperationId,
                                 outcome: ExternalOutcome,
                                 handle: ContainerHandle | None) -> AttemptState:
    """Reconcile the recorded PREPARE identity without issuing another create."""
    intent = _intent(state, intent_id, OperationKind.PREPARE)
    if state.phase != AttemptPhase.QUARANTINED or state.container is not None:
        raise TransitionError("prepare reconciliation requires unresolved create state")
    if outcome == ExternalOutcome.UNKNOWN:
        return state
    if outcome == ExternalOutcome.NOT_PERFORMED:
        if handle is not None:
            return _quarantine(state, "nonperformed prepare reconciliation returned a handle")
        return replace(state, phase=AttemptPhase.PREPARE_NOT_PERFORMED,
                       execution_outcome=ExecutionOutcome.NOT_DISPATCHED)
    if outcome != ExternalOutcome.PERFORMED or not isinstance(handle, ContainerHandle):
        return _quarantine(state, "performed prepare reconciliation lacks exact handle")
    if (handle.attempt_id != state.attempt_id or handle.backend_id != state.backend_id or
            handle.daemon_epoch != state.daemon_epoch or
            handle.prepare_operation_id != intent.operation_id):
        return _quarantine(state, "prepare reconciliation ownership mismatch")
    return replace(state, phase=AttemptPhase.PREPARED, container=handle, config_status=None)


def apply_config_result(state: AttemptState, handle: ContainerHandle,
                        comparison: ConfigComparison) -> AttemptState:
    if state.container != handle:
        return _quarantine(state, "configuration observation ownership mismatch")
    if not isinstance(comparison, ConfigComparison):
        return _quarantine(state, "configuration comparison type is unknown")
    if state.phase != AttemptPhase.PREPARED:
        raise TransitionError("configuration verification only applies to a prepared container")
    identities = replace(state, expected_config_identity=comparison.expected_identity,
                         observed_config_identity=comparison.observed_identity)
    if comparison.status == ConfigStatus.MATCH:
        return replace(identities, config_status=ConfigStatus.MATCH)
    if comparison.status == ConfigStatus.MISMATCH:
        return _quarantine(replace(identities, config_status=ConfigStatus.MISMATCH),
                           "effective container configuration mismatch; start prohibited")
    return _quarantine(replace(identities, config_status=ConfigStatus.INCOMPLETE),
                       "effective container configuration incomplete; start prohibited")


def apply_dispatch_result(state: AttemptState, intent_id: OperationId,
                          handle: ContainerHandle, outcome: ExternalOutcome) -> AttemptState:
    _intent(state, intent_id, OperationKind.DISPATCH)
    if not isinstance(outcome, ExternalOutcome):
        return _quarantine(state, "dispatch outcome type is unknown")
    if state.container != handle or state.config_status != ConfigStatus.MATCH:
        return _quarantine(state, "dispatch rejected without exact owned identity and matching config")
    if state.phase != AttemptPhase.PREPARED:
        raise TransitionError("dispatch is not admissible in this state")
    if outcome == ExternalOutcome.PERFORMED:
        return replace(state, phase=AttemptPhase.RUNNING)
    if outcome == ExternalOutcome.UNKNOWN:
        return _quarantine(state, "ambiguous dispatch; inspect exact container, never replay")
    return replace(state, phase=AttemptPhase.DISPATCH_NOT_PERFORMED,
                   execution_outcome=ExecutionOutcome.NOT_DISPATCHED)


def apply_dispatch_reconciliation(state: AttemptState, intent_id: OperationId,
                                  handle: ContainerHandle,
                                  outcome: ExternalOutcome) -> AttemptState:
    """Resolve an ambiguous start by facts for the already-bound exact ID."""
    _intent(state, intent_id, OperationKind.DISPATCH)
    if state.phase != AttemptPhase.QUARANTINED or state.container != handle:
        return _quarantine(state, "dispatch reconciliation identity/state mismatch")
    if outcome == ExternalOutcome.PERFORMED:
        return replace(state, phase=AttemptPhase.RUNNING)
    if outcome == ExternalOutcome.NOT_PERFORMED:
        return replace(state, phase=AttemptPhase.DISPATCH_NOT_PERFORMED,
                       execution_outcome=ExecutionOutcome.NOT_DISPATCHED)
    if outcome == ExternalOutcome.UNKNOWN:
        return state
    return _quarantine(state, "dispatch reconciliation outcome type is unknown")


def request_termination(state: AttemptState, intent_id: OperationId,
                        handle: ContainerHandle) -> AttemptState:
    _intent(state, intent_id, OperationKind.TERMINATE)
    if state.container != handle:
        return _quarantine(state, "termination ownership mismatch; unrelated container untouched")
    if state.container_terminal_observed:
        return state
    return replace(state, phase=(AttemptPhase.QUARANTINED
                                 if state.phase == AttemptPhase.QUARANTINED
                                 else AttemptPhase.TERMINATING),
                   termination_state=TerminationState.REQUESTED)


def apply_termination_result(state: AttemptState, intent_id: OperationId,
                             handle: ContainerHandle,
                             outcome: ExternalOutcome) -> AttemptState:
    _intent(state, intent_id, OperationKind.TERMINATE)
    if state.container != handle:
        return _quarantine(state, "termination result ownership mismatch")
    if outcome == ExternalOutcome.PERFORMED:
        # API acceptance is not terminal-state confirmation.
        return replace(state, phase=(AttemptPhase.QUARANTINED
                                     if state.phase == AttemptPhase.QUARANTINED
                                     else AttemptPhase.TERMINATING),
                       termination_state=TerminationState.REQUESTED)
    return _quarantine(replace(state, termination_state=TerminationState.UNKNOWN,
                               containment_state=ContainmentState.UNKNOWN),
                       "termination failed or outcome is unknown")


def mark_client_interrupted(state: AttemptState) -> AttemptState:
    """Record caller loss without inferring worker termination or release."""
    return replace(state, client_interrupted=True, reservation_held=True)


def observe_container(state: AttemptState, handle: ContainerHandle,
                      daemon_epoch: DaemonEpoch, terminal: bool,
                      exit_code: int | None) -> AttemptState:
    if not isinstance(terminal, bool):
        return _quarantine(state, "container terminal observation is not an explicit boolean")
    if state.container != handle or handle.daemon_epoch != daemon_epoch or state.daemon_epoch != daemon_epoch:
        return _quarantine(state, "container observation identity or daemon epoch mismatch")
    if not terminal:
        return state
    if not isinstance(exit_code, int) or isinstance(exit_code, bool):
        return _quarantine(state, "terminal observation has no valid exit code")
    return replace(state, phase=(AttemptPhase.QUARANTINED
                                 if state.phase == AttemptPhase.QUARANTINED
                                 else AttemptPhase.TERMINAL),
                   container_terminal_observed=True,
                   containment_state=ContainmentState.TERMINAL_CONTAINER_OBSERVED,
                   execution_outcome=(ExecutionOutcome.EXITED_ZERO if exit_code == 0
                                      else ExecutionOutcome.EXITED_NONZERO),
                   termination_state=(TerminationState.CONFIRMED
                                      if state.termination_state == TerminationState.REQUESTED
                                      else state.termination_state))


def mark_evidence(state: AttemptState, collected: bool, valid: bool | None,
                  sealed: bool) -> AttemptState:
    if not isinstance(collected, bool) or not isinstance(sealed, bool) or (valid is not None and not isinstance(valid, bool)):
        raise TransitionError("evidence facts must be explicit booleans")
    if not state.container_terminal_observed or state.phase not in (
            AttemptPhase.TERMINAL, AttemptPhase.QUARANTINED):
        raise TransitionError("evidence disposition requires terminal state")
    if not collected:
        return replace(state, evidence_state=EvidenceState.INCOMPLETE,
                       evidence_complete=False, evidence_valid=None, evidence_sealed=False)
    if not sealed:
        return replace(state, evidence_state=EvidenceState.COLLECTED_UNSEALED,
                       evidence_complete=True, evidence_valid=valid, evidence_sealed=False)
    if valid is True:
        return replace(state, evidence_state=EvidenceState.SEALED_VALID,
                       evidence_complete=True, evidence_valid=True, evidence_sealed=True)
    if valid is False:
        return replace(state, evidence_state=EvidenceState.SEALED_INVALID,
                       evidence_complete=True, evidence_valid=False, evidence_sealed=True)
    return replace(state, evidence_state=EvidenceState.INCOMPLETE,
                   evidence_complete=False, evidence_valid=None, evidence_sealed=False)


@dataclass(frozen=True, slots=True)
class RemovalObservation:
    operation_id: OperationId
    container_id: ContainerId
    backend_id: BackendId
    daemon_epoch: DaemonEpoch
    call_outcome: ExternalOutcome
    absent_after_call: bool

    def __post_init__(self) -> None:
        if (not isinstance(self.operation_id, OperationId) or
                not isinstance(self.container_id, ContainerId) or
                not isinstance(self.backend_id, BackendId) or
                not isinstance(self.daemon_epoch, DaemonEpoch) or
                not isinstance(self.call_outcome, ExternalOutcome) or
                not isinstance(self.absent_after_call, bool)):
            raise ValueError("removal observation requires explicit typed facts")


def apply_disposal_result(state: AttemptState, intent_id: OperationId,
                          handle: ContainerHandle,
                          observation: RemovalObservation) -> AttemptState:
    intent = _intent(state, intent_id, OperationKind.DISPOSE)
    if not isinstance(observation, RemovalObservation):
        return _quarantine(state, "cleanup observation type is unknown")
    if state.container != handle:
        return _quarantine(state, "disposal ownership mismatch; unrelated container untouched")
    if not state.container_terminal_observed:
        raise TransitionError("disposal requires established terminal state")
    if (state.evidence_state not in (EvidenceState.SEALED_VALID, EvidenceState.SEALED_INVALID) or
            state.evidence_complete is not True or state.evidence_sealed is not True or
            state.evidence_valid not in (True, False)):
        raise TransitionError("disposal requires sealed evidence disposition")
    if (observation.operation_id != intent.operation_id or
            observation.container_id != handle.container_id or
            observation.backend_id != state.backend_id or
            observation.daemon_epoch != state.daemon_epoch):
        return _quarantine(state, "cleanup operation/container/daemon identity ambiguous")
    if observation.call_outcome == ExternalOutcome.UNKNOWN:
        return _quarantine(state, "cleanup outcome unknown")
    if observation.call_outcome != ExternalOutcome.PERFORMED or not observation.absent_after_call:
        return _quarantine(state, "exact removal not confirmed")
    return replace(state, phase=AttemptPhase.DISPOSED, cleanup_verified=True)


def release_reservation(state: AttemptState, broker_transition: str,
                        separately_authorized: bool) -> AttemptState:
    if separately_authorized is not True or broker_transition != "T28":
        raise TransitionError("resource release requires authorized broker T28")
    if (state.phase != AttemptPhase.DISPOSED or not state.cleanup_verified or
            not state.container_terminal_observed or state.evidence_state not in
            (EvidenceState.SEALED_VALID, EvidenceState.SEALED_INVALID) or
            state.evidence_complete is not True or state.evidence_sealed is not True or
            state.evidence_valid not in (True, False)):
        raise TransitionError("resource release prerequisites are incomplete")
    return replace(state, reservation_held=False)


def resolve_quarantine(state: AttemptState, operator_authorized: bool,
                       independent_reconciler: bool, facts_established: bool) -> AttemptState:
    if state.phase != AttemptPhase.QUARANTINED:
        raise TransitionError("attempt is not quarantined")
    if not (operator_authorized is True and independent_reconciler is True and facts_established is True):
        raise TransitionError("quarantine resolution requires separate authorization and established facts")
    if not state.container_terminal_observed:
        raise TransitionError("terminal state remains unknown")
    return replace(state, phase=AttemptPhase.TERMINAL, reservation_held=True,
                   quarantine_reasons=state.quarantine_reasons + ("resolved; T28 remains separate",))


class FakeDockerBackend:
    """In-memory scenario fake. It has no real-backend fallback or I/O."""

    def __init__(self, outcomes: dict[OperationId, ExternalOutcome] | None = None) -> None:
        self._outcomes = dict(outcomes or {})
        self._calls: list[tuple[OperationId, OperationKind]] = []
        self._results: dict[OperationId, ExternalOutcome] = {}

    @property
    def calls(self) -> tuple[tuple[OperationId, OperationKind], ...]:
        return tuple(self._calls)

    def invoke(self, state: AttemptState,
               intent: DurableIntent) -> tuple[ExternalOutcome, ContainerHandle | None]:
        registered = _intent(state, intent.operation_id, intent.kind)
        if registered != intent:
            raise TransitionError("fake backend intent differs from recorded durable operation")
        if not intent.committed:
            raise TransitionError("fake backend refuses side effect without committed intent")
        if intent.operation_id in self._results:
            raise TransitionError("fake backend refuses operation replay")
        outcome = self._outcomes.get(intent.operation_id, ExternalOutcome.UNKNOWN)
        self._calls.append((intent.operation_id, intent.kind))
        self._results[intent.operation_id] = outcome
        handle = None
        if intent.kind == OperationKind.PREPARE and outcome == ExternalOutcome.PERFORMED:
            container_hex = hashlib.sha256(("fake-container:" + intent.operation_id.value).encode()).hexdigest()
            handle = ContainerHandle(ContainerId(container_hex), intent.attempt_id,
                                     intent.backend_id, intent.daemon_epoch, intent.operation_id)
        return outcome, handle

    def reconcile(self, operation_id: OperationId) -> ExternalOutcome:
        if operation_id not in self._results:
            return ExternalOutcome.UNKNOWN
        return self._results[operation_id]

