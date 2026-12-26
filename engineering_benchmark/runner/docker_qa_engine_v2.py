"""Pure Docker Engine request construction for the fixed F-03 QA workload.

This module constructs request data only.  It has no socket, Docker SDK,
subprocess, filesystem, daemon-discovery, or real-transport implementation.
All policy and host-path values arrive through typed trusted bindings.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
import hashlib
import json
import re
from typing import Iterable

from runner.docker_qa_backend_v1 import (
    AttemptId, AuthorizationId, AuthorizedContainerSpec, BackendId, CommandId,
    ContainerHandle, ContainerId, DaemonEpoch, Digest, DurableCommitRef, DurableIntent,
    EffectiveConfigurationObservation, ExecutionPurpose, ImageIdentity,
    OperationId, OperationKind, PolicyError, PolicyProfile, ProfileState, ResolvedPolicy,
    PolicyProfileId, ProfileBinding, StagedInputId, WorkloadId,
    compare_configuration, resolve_policy,
)


class EngineRequestError(ValueError):
    """A typed request or its authority facts are invalid or unresolved."""


def _canonical(value: object) -> bytes:
    def normalize(item: object) -> object:
        if isinstance(item, Enum):
            return item.value
        if is_dataclass(item):
            return {field.name: normalize(getattr(item, field.name)) for field in fields(item)}
        if isinstance(item, tuple):
            return [normalize(child) for child in item]
        if isinstance(item, list):
            return [normalize(child) for child in item]
        if isinstance(item, dict):
            return {key: normalize(item[key]) for key in sorted(item)}
        if item is None or isinstance(item, (str, int, bool)):
            return item
        raise TypeError("unsupported value in deterministic identity")

    return json.dumps(normalize(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest_json(value: object) -> Digest:
    return Digest(hashlib.sha256(_canonical(value)).hexdigest())


def stable_payload_identity(value: object) -> Digest:
    """Deterministic digest helper for a fixed typed operation payload."""
    return _digest_json(value)


@dataclass(frozen=True, slots=True)
class EngineApiVersion:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not re.fullmatch(r"1\.[0-9]{2}", self.value):
            raise ValueError("Engine API version must be an explicit 1.xx value")


@dataclass(frozen=True, slots=True)
class CommandBinding:
    command_id: CommandId
    entrypoint: tuple[str, ...]
    arguments: tuple[str, ...]
    identity: Digest

    def __post_init__(self) -> None:
        if not isinstance(self.command_id, CommandId) or not isinstance(self.identity, Digest):
            raise ValueError("command binding requires typed identities")
        if (not isinstance(self.entrypoint, tuple) or not isinstance(self.arguments, tuple) or
                not self.entrypoint or any(not isinstance(x, str) or not x or "\x00" in x
                                           for x in self.entrypoint)):
            raise ValueError("fixed executable entrypoint is required")
        if any(not isinstance(x, str) or "\x00" in x for x in self.arguments):
            raise ValueError("fixed command arguments must be NUL-free strings")
        expected = command_binding_identity(self.command_id, self.entrypoint, self.arguments)
        if expected != self.identity:
            raise ValueError("command binding identity mismatch")


def command_binding_identity(command_id: CommandId, entrypoint: tuple[str, ...],
                             arguments: tuple[str, ...]) -> Digest:
    if not isinstance(command_id, CommandId):
        raise ValueError("typed command identity required")
    return _digest_json({"command_id": command_id.value,
                         "entrypoint": entrypoint, "arguments": arguments})


@dataclass(frozen=True, slots=True)
class MountBinding:
    input_id: StagedInputId
    input_digest: Digest
    source_path: str
    target_path: str
    read_only: bool

    def __post_init__(self) -> None:
        if not isinstance(self.input_id, StagedInputId) or not isinstance(self.input_digest, Digest):
            raise ValueError("mount binding requires a pinned staged-input identity")
        if (not isinstance(self.source_path, str) or not self.source_path.startswith("/") or
                "\x00" in self.source_path or any(part in (".", "..")
                                                    for part in self.source_path.split("/"))):
            raise ValueError("mount source must be an absolute trusted path")
        if (not isinstance(self.target_path, str) or not self.target_path.startswith("/") or
                "\x00" in self.target_path or any(part in (".", "..")
                                                    for part in self.target_path.split("/"))):
            raise ValueError("mount target must be an absolute container path")
        if type(self.read_only) is not bool or not self.read_only:
            raise ValueError("all staged input mounts must be explicitly read-only")


class EnvironmentMechanism(str, Enum):
    SYNTHETIC_ONLY = "SYNTHETIC_ONLY"
    VERIFIED_EXACT_RESET = "VERIFIED_EXACT_RESET"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True, slots=True)
class ExactEnvironmentEvidence:
    state: ProfileState
    backend_id: BackendId
    workload_id: WorkloadId
    profile_id: PolicyProfileId
    image_config_digest: Digest
    environment_digest: Digest
    mechanism_id: str
    exact_effective_environment: bool

    def __post_init__(self) -> None:
        if not isinstance(self.state, ProfileState):
            raise ValueError("environment evidence state is required")
        if (not isinstance(self.backend_id, BackendId) or
                not isinstance(self.workload_id, WorkloadId) or
                not isinstance(self.profile_id, PolicyProfileId)):
            raise ValueError("environment evidence must be scoped to backend, workload, and profile")
        if not isinstance(self.image_config_digest, Digest) or not isinstance(self.environment_digest, Digest):
            raise ValueError("environment evidence requires image and environment digests")
        if not isinstance(self.mechanism_id, str) or not self.mechanism_id:
            raise ValueError("environment mechanism identity is required")
        if type(self.exact_effective_environment) is not bool:
            raise ValueError("exact environment fact must be explicit")


@dataclass(frozen=True, slots=True)
class WireCaptureBudgetBinding:
    """Trusted per-capture cumulative pre-terminal attach wire budget."""

    binding: ProfileBinding
    max_pre_terminal_wire_bytes: int

    def __post_init__(self) -> None:
        if not isinstance(self.binding, ProfileBinding):
            raise ValueError("wire budget requires a typed output policy binding")
        if type(self.max_pre_terminal_wire_bytes) is not int or self.max_pre_terminal_wire_bytes < 0:
            raise ValueError("pre-terminal wire budget must be a nonnegative integer byte count")


def wire_capture_budget_identity(value: WireCaptureBudgetBinding) -> Digest:
    if not isinstance(value, WireCaptureBudgetBinding):
        raise EngineRequestError("typed wire-capture policy is required")
    return _digest_json(value)


@dataclass(frozen=True, slots=True)
class TrustedBindings:
    api_version: EngineApiVersion
    image_repository: str
    image_identity: ImageIdentity
    command: CommandBinding
    mounts: tuple[MountBinding, ...]
    seccomp_daemon_path: str
    seccomp_identity: Digest
    tmpfs_target: str
    environment_mechanism: EnvironmentMechanism
    environment_evidence: ExactEnvironmentEvidence | None
    wire_capture_budget: WireCaptureBudgetBinding
    registry_identity: Digest

    def __post_init__(self) -> None:
        if not isinstance(self.api_version, EngineApiVersion):
            raise ValueError("explicit API version binding required")
        if (not isinstance(self.image_repository, str) or
                not re.fullmatch(r"[a-z0-9.-]+/[a-z0-9._/-]+", self.image_repository) or
                "@" in self.image_repository or ":" in self.image_repository):
            raise ValueError("image repository must be a trusted untagged repository name")
        if not isinstance(self.image_identity, ImageIdentity):
            raise ValueError("typed immutable image identity required")
        if not isinstance(self.command, CommandBinding):
            raise ValueError("typed fixed command binding required")
        if not isinstance(self.mounts, tuple) or any(not isinstance(x, MountBinding) for x in self.mounts):
            raise ValueError("trusted mount bindings must be an immutable tuple")
        ids = [x.input_id for x in self.mounts]
        targets = [x.target_path for x in self.mounts]
        if len(ids) != len(set(ids)) or len(targets) != len(set(targets)):
            raise ValueError("duplicate staged input or mount target")
        if (not isinstance(self.seccomp_daemon_path, str) or
                not self.seccomp_daemon_path.startswith("/") or "\x00" in self.seccomp_daemon_path or
                any(part in (".", "..") for part in self.seccomp_daemon_path.split("/"))):
            raise ValueError("seccomp profile path must be an explicit daemon-side absolute path")
        if not isinstance(self.seccomp_identity, Digest) or not isinstance(self.registry_identity, Digest):
            raise ValueError("trusted registry and seccomp identities are required")
        if (not isinstance(self.tmpfs_target, str) or not self.tmpfs_target.startswith("/") or
                "\x00" in self.tmpfs_target or any(part in (".", "..")
                                                    for part in self.tmpfs_target.split("/"))):
            raise ValueError("bounded temporary mount target must be absolute")
        if self.tmpfs_target in targets:
            raise ValueError("temporary storage target must not overlap an input mount")
        if not isinstance(self.environment_mechanism, EnvironmentMechanism):
            raise ValueError("environment mechanism must be explicit")
        if not isinstance(self.wire_capture_budget, WireCaptureBudgetBinding):
            raise ValueError("trusted per-capture wire budget is required")


@dataclass(frozen=True, slots=True)
class PreparedCreate:
    spec: AuthorizedContainerSpec
    purpose: ExecutionPurpose
    bindings: TrustedBindings
    policy: ResolvedPolicy
    config_digest: Digest
    body_json: str
    operation_payload_digest: Digest
    synthetic_only: bool


@dataclass(frozen=True, slots=True)
class EngineRequest:
    method: str
    path: str
    query: tuple[tuple[str, str], ...]
    body_json: str | None
    api_version: EngineApiVersion
    backend_id: BackendId
    daemon_epoch: DaemonEpoch
    attempt_id: AttemptId
    workload_id: WorkloadId
    authorization_id: AuthorizationId
    operation_id: OperationId
    container_id: ContainerId | None
    payload_digest: Digest
    synthetic_only: bool

    def __post_init__(self) -> None:
        if not isinstance(self.api_version, EngineApiVersion):
            raise ValueError("typed Engine API version is required")
        if self.method not in ("GET", "POST", "DELETE"):
            raise ValueError("unsupported fixed Engine method")
        if (not self.path.startswith(f"/v{self.api_version.value}/") or
                "?" in self.path or "#" in self.path):
            raise ValueError("versioned API path must not contain query or fragment")
        if (tuple(sorted(self.query)) != self.query or
                len({key for key, _ in self.query}) != len(self.query)):
            raise ValueError("query parameters must be canonically sorted")
        if any(not isinstance(k, str) or not isinstance(v, str) or not k for k, v in self.query):
            raise ValueError("invalid query parameter")
        if not all(isinstance(x, (EngineApiVersion, BackendId, DaemonEpoch, AttemptId, WorkloadId,
                                  AuthorizationId, OperationId, Digest)) for x in
                   (self.api_version, self.backend_id, self.daemon_epoch, self.attempt_id,
                    self.workload_id,
                    self.authorization_id, self.operation_id, self.payload_digest)):
            raise ValueError("request envelope identity is incomplete")
        if self.container_id is not None and not isinstance(self.container_id, ContainerId):
            raise ValueError("container request requires full container identity")
        if type(self.synthetic_only) is not bool:
            raise ValueError("request execution class must be explicit")
        if self.body_json is not None:
            if not isinstance(self.body_json, str):
                raise ValueError("request body must be immutable canonical JSON text")
            parsed = json.loads(self.body_json)
            if _canonical(parsed).decode("utf-8") != self.body_json:
                raise ValueError("request body must use canonical JSON")


def _resolved(spec: AuthorizedContainerSpec, profiles: Iterable[PolicyProfile],
              purpose: ExecutionPurpose, bindings: TrustedBindings):
    if not isinstance(spec, AuthorizedContainerSpec) or not isinstance(bindings, TrustedBindings):
        raise EngineRequestError("typed authorized specification and trusted binding required")
    try:
        policy = resolve_policy(spec, profiles, purpose)
    except (PolicyError, AttributeError, TypeError) as error:
        raise EngineRequestError("policy resolution failed closed") from error
    if spec.image != bindings.image_identity:
        raise EngineRequestError("trusted image binding differs from authorized image")
    if spec.command_id != bindings.command.command_id:
        raise EngineRequestError("trusted command binding differs from authorized command")
    expected_mounts = {x.input_id: x.digest for x in spec.staged_inputs}
    actual_mounts = {x.input_id: x.input_digest for x in bindings.mounts}
    if actual_mounts != expected_mounts:
        raise EngineRequestError("mount bindings do not exactly match staged input identities")
    if policy.security.seccomp_identity != bindings.seccomp_identity:
        raise EngineRequestError("seccomp profile identity mismatch")
    wire = bindings.wire_capture_budget
    if (wire.binding != policy.output.binding or
            wire.binding.profile_id != spec.policy_refs.output or
            wire.binding.backend_id != spec.backend_id or
            wire.binding.workload_id != spec.workload_id):
        raise EngineRequestError("wire budget is not bound to the exact output policy, backend, and workload")
    if synthetic_only := purpose == ExecutionPurpose.SYNTHETIC_MODEL:
        if wire.binding.state not in (ProfileState.SYNTHETIC_RESOLVED, ProfileState.VERIFIED):
            raise EngineRequestError("synthetic wire budget is unresolved")
    elif wire.binding.state != ProfileState.VERIFIED:
        raise EngineRequestError("real wire budget is not independently verified")
    env_digest = _digest_json(tuple(sorted(policy.environment.expected_entries or ())))
    if synthetic_only:
        if bindings.environment_mechanism != EnvironmentMechanism.SYNTHETIC_ONLY:
            raise EngineRequestError("synthetic request requires explicitly synthetic environment binding")
    else:
        evidence = bindings.environment_evidence
        if (bindings.environment_mechanism != EnvironmentMechanism.VERIFIED_EXACT_RESET or
                evidence is None or evidence.state != ProfileState.VERIFIED or
                evidence.backend_id != spec.backend_id or evidence.workload_id != spec.workload_id or
                evidence.profile_id != spec.policy_refs.environment or
                evidence.image_config_digest != spec.image.config_digest or
                evidence.environment_digest != env_digest or
                evidence.exact_effective_environment is not True):
            raise EngineRequestError("exact effective environment mechanism is not verified for this image")
    return policy, synthetic_only


def _mount_json(binding: MountBinding) -> dict[str, object]:
    return {"Type": "bind", "Source": binding.source_path,
            "Target": binding.target_path, "ReadOnly": True}


def prepare_create(spec: AuthorizedContainerSpec, profiles: Iterable[PolicyProfile],
                   bindings: TrustedBindings,
                   purpose: ExecutionPurpose) -> PreparedCreate:
    """Construct canonical create configuration; no operation is performed."""
    policy, synthetic_only = _resolved(spec, profiles, purpose, bindings)
    if len(bindings.mounts) != len(spec.staged_inputs):
        raise EngineRequestError("staged input mount set is incomplete")
    mount_by_id = {x.input_id: x for x in bindings.mounts}
    mounts = [_mount_json(mount_by_id[x.input_id]) for x in spec.staged_inputs]
    mounts.sort(key=lambda x: str(x["Target"]))
    env = list(policy.environment.expected_entries or ())
    env.sort()
    seccomp = "seccomp=" + bindings.seccomp_daemon_path
    config = {
        "User": f"{policy.security.uid}:{policy.security.gid}",
        "AttachStdin": False, "AttachStdout": True, "AttachStderr": True,
        "Tty": False, "OpenStdin": False,
        "Env": env,
        "Entrypoint": list(bindings.command.entrypoint),
        "Cmd": list(bindings.command.arguments),
        "Image": bindings.image_repository + "@sha256:" + spec.image.platform_manifest_digest.value,
        "Labels": {
            "inspectai.attempt": spec.attempt_id.value,
            "inspectai.authorization": spec.authorization_id.value,
            "inspectai.backend": spec.backend_id.value,
            "inspectai.daemon-epoch": spec.daemon_epoch.value,
            "inspectai.workload": spec.workload_id.value,
            "inspectai.image-index": spec.image.index_digest.value,
            "inspectai.image-manifest": spec.image.platform_manifest_digest.value,
            "inspectai.image-config": spec.image.config_digest.value,
            "inspectai.command": spec.command_id.value,
            "inspectai.command-binding": bindings.command.identity.value,
            "inspectai.trusted-registry": bindings.registry_identity.value,
            "inspectai.policy-set": _digest_json(policy).value,
            "inspectai.wire-budget-profile": bindings.wire_capture_budget.binding.profile_id.value,
            "inspectai.preterminal-wire-budget": str(
                bindings.wire_capture_budget.max_pre_terminal_wire_bytes),
            "inspectai.wire-budget-identity": wire_capture_budget_identity(
                bindings.wire_capture_budget).value,
            "inspectai.staged-inputs": _canonical(tuple(
                (item.input_id.value, item.digest.value, item.mount_token,
                 mount_by_id[item.input_id].source_path,
                 mount_by_id[item.input_id].target_path)
                for item in spec.staged_inputs)).decode("utf-8"),
        },
        "HostConfig": {
            "AutoRemove": False,
            "RestartPolicy": {"Name": "no", "MaximumRetryCount": 0},
            "NetworkMode": "none",
            "ReadonlyRootfs": True,
            "CapDrop": list(policy.security.dropped_capabilities or ()),
            "SecurityOpt": ["no-new-privileges:true", seccomp],
            "Privileged": False,
            "PidMode": "", "IpcMode": "",
            "Devices": [], "Binds": [],
            "Mounts": mounts,
            "NanoCpus": policy.resources.cpu_millis * 1_000_000,
            "Memory": policy.resources.memory_bytes,
            "PidsLimit": policy.resources.pids_limit,
            "Tmpfs": {bindings.tmpfs_target: f"rw,noexec,nosuid,nodev,size={policy.resources.tmpfs_bytes}"},
            "LogConfig": {"Type": "none", "Config": {}},
        },
    }
    raw = _canonical(config).decode("utf-8")
    config_digest = _digest_json(config)
    create_path = f"/v{bindings.api_version.value}/containers/create"
    operation_digest = _digest_json(("POST", create_path, (), raw, spec,
                                     bindings.registry_identity))
    return PreparedCreate(spec, purpose, bindings, policy, config_digest, raw,
                          operation_digest, synthetic_only)


def _check_intent(spec: AuthorizedContainerSpec, intent: DurableIntent,
                  kind: OperationKind, payload_digest: Digest,
                  handle: ContainerHandle | None = None) -> None:
    if not isinstance(intent, DurableIntent) or intent.kind != kind:
        raise EngineRequestError("operation requires exact typed durable intent")
    if not intent.authorized or not intent.committed:
        raise EngineRequestError("durable intent must be authorized and committed before operation")
    if (intent.attempt_id != spec.attempt_id or
            intent.authorization_id != spec.authorization_id or
            intent.backend_id != spec.backend_id or intent.daemon_epoch != spec.daemon_epoch):
        raise EngineRequestError("durable intent identity differs from authorized specification")
    if intent.payload_digest != payload_digest:
        raise EngineRequestError("durable intent payload digest mismatch")
    if handle is not None and (handle.attempt_id != spec.attempt_id or
            handle.backend_id != spec.backend_id or handle.daemon_epoch != spec.daemon_epoch):
        raise EngineRequestError("container handle does not belong to exact backend epoch and attempt")


def build_create_request(prepared: PreparedCreate, intent: DurableIntent) -> EngineRequest:
    if not isinstance(prepared, PreparedCreate):
        raise EngineRequestError("prepared create identity required")
    _check_intent(prepared.spec, intent, OperationKind.PREPARE,
                  prepared.operation_payload_digest)
    path = f"/v{prepared.bindings.api_version.value}/containers/create"
    return EngineRequest("POST", path, (), prepared.body_json, prepared.bindings.api_version,
                         prepared.spec.backend_id, prepared.spec.daemon_epoch,
                         prepared.spec.attempt_id, prepared.spec.workload_id,
                         prepared.spec.authorization_id,
                         intent.operation_id, None, prepared.operation_payload_digest,
                         prepared.synthetic_only)


@dataclass(frozen=True, slots=True)
class DispatchPlan:
    attach: EngineRequest
    start: EngineRequest
    plan_digest: Digest
    output_profile_id: PolicyProfileId
    wire_budget_profile_id: PolicyProfileId
    max_pre_terminal_wire_bytes: int
    wire_budget_identity: Digest

    def __post_init__(self) -> None:
        if (not isinstance(self.attach, EngineRequest) or not isinstance(self.start, EngineRequest) or
                not isinstance(self.plan_digest, Digest) or
                not isinstance(self.output_profile_id, PolicyProfileId) or
                not isinstance(self.wire_budget_profile_id, PolicyProfileId) or
                not isinstance(self.wire_budget_identity, Digest) or
                type(self.max_pre_terminal_wire_bytes) is not int or
                self.max_pre_terminal_wire_bytes < 0):
            raise ValueError("dispatch plan requires typed requests, digest, and output profile")
        if self.wire_budget_profile_id != self.output_profile_id:
            raise ValueError("wire budget and output profile identities must match")


def _dispatch_shapes(prepared: PreparedCreate, handle: ContainerHandle,
                     expected_prepare_operation_id: OperationId,
                     observed_configuration: EffectiveConfigurationObservation
                     ) -> tuple[str, tuple[tuple[str, str], ...], str, Digest]:
    if not isinstance(prepared, PreparedCreate) or not isinstance(handle, ContainerHandle):
        raise EngineRequestError("prepared configuration and full container handle required")
    spec = prepared.spec
    if (not isinstance(prepared, PreparedCreate) or
            not isinstance(expected_prepare_operation_id, OperationId) or
            handle.prepare_operation_id != expected_prepare_operation_id or
            handle.attempt_id != spec.attempt_id or handle.backend_id != spec.backend_id or
            handle.daemon_epoch != spec.daemon_epoch):
        raise EngineRequestError("container handle identity mismatch")
    if not isinstance(observed_configuration, EffectiveConfigurationObservation):
        raise EngineRequestError("effective configuration observation is required before attach/start")
    comparison = compare_configuration(spec, prepared.policy, handle, observed_configuration)
    if comparison.status.value != "MATCH" or comparison.expected_identity != _digest_json(
            (spec, prepared.policy)).value:
        raise EngineRequestError("effective configuration is incomplete or mismatched; start prohibited")
    api_version = prepared.bindings.api_version
    base = f"/v{api_version.value}/containers/{handle.container_id.value}"
    attach_query = (("logs", "0"), ("stderr", "1"), ("stdin", "0"),
                    ("stdout", "1"), ("stream", "1"))
    attach_shape = {"method": "POST", "path": base + "/attach", "query": attach_query}
    start_shape = {"method": "POST", "path": base + "/start", "query": ()}
    wire_budget = prepared.bindings.wire_capture_budget
    plan_digest = _digest_json((attach_shape, start_shape, handle, spec.daemon_epoch,
                                prepared.config_digest, wire_capture_budget_identity(wire_budget),
                                wire_budget.max_pre_terminal_wire_bytes))
    return base, attach_query, base + "/start", plan_digest


def dispatch_payload_identity(prepared: PreparedCreate, handle: ContainerHandle,
                              expected_prepare_operation_id: OperationId,
                              observed_configuration: EffectiveConfigurationObservation) -> Digest:
    """Return the digest a durable DISPATCH intent must bind before attach/start."""
    return _dispatch_shapes(prepared, handle, expected_prepare_operation_id,
                            observed_configuration)[3]


def build_dispatch_plan(prepared: PreparedCreate, handle: ContainerHandle,
                        intent: DurableIntent,
                        expected_prepare_operation_id: OperationId,
                        observed_configuration: EffectiveConfigurationObservation,
                        synthetic_only: bool) -> DispatchPlan:
    """Return attach then start requests bound to one committed dispatch intent.

    A transport must obtain an exact attach-established acknowledgement before
    it may submit the start request.  No transport is implemented here.
    """
    if not isinstance(prepared, PreparedCreate) or type(synthetic_only) is not bool:
        raise EngineRequestError("execution class is unresolved")
    if synthetic_only != prepared.synthetic_only:
        raise EngineRequestError("dispatch execution class differs from resolved policy purpose")
    spec = prepared.spec
    base, attach_query, start_path, plan_digest = _dispatch_shapes(
        prepared, handle, expected_prepare_operation_id, observed_configuration)
    attach_body = None
    attach_shape = {"method": "POST", "path": base + "/attach", "query": attach_query}
    _check_intent(spec, intent, OperationKind.DISPATCH, plan_digest, handle)
    api_version = prepared.bindings.api_version
    common = (api_version, spec.backend_id, spec.daemon_epoch, spec.attempt_id, spec.workload_id,
              spec.authorization_id, intent.operation_id, handle.container_id,
              plan_digest, synthetic_only)
    attach = EngineRequest("POST", base + "/attach", attach_shape["query"], attach_body,
                           *common)
    start = EngineRequest("POST", start_path, (), None, *common)
    wire_budget = prepared.bindings.wire_capture_budget
    return DispatchPlan(attach, start, plan_digest, spec.policy_refs.output,
                        wire_budget.binding.profile_id,
                        wire_budget.max_pre_terminal_wire_bytes,
                        wire_capture_budget_identity(wire_budget))


def _handle_request(prepared: PreparedCreate, handle: ContainerHandle,
                    api_version: EngineApiVersion, intent: DurableIntent,
                    kind: OperationKind, method: str, suffix: str,
                    query: tuple[tuple[str, str], ...], synthetic_only: bool,
                    payload: object) -> EngineRequest:
    if (not isinstance(prepared, PreparedCreate) or type(synthetic_only) is not bool or
            synthetic_only != prepared.synthetic_only):
        raise EngineRequestError("operation execution class differs from resolved policy purpose")
    if not isinstance(api_version, EngineApiVersion) or api_version != prepared.bindings.api_version:
        raise EngineRequestError("operation API version differs from the trusted binding")
    spec = prepared.spec
    if (handle.attempt_id != spec.attempt_id or handle.backend_id != spec.backend_id or
            handle.daemon_epoch != spec.daemon_epoch):
        raise EngineRequestError("full container ownership identity or daemon epoch mismatch")
    path = f"/v{api_version.value}/containers/{handle.container_id.value}{suffix}"
    canonical_query = tuple(sorted(query))
    payload_digest = _digest_json((method, path, canonical_query, payload, handle))
    _check_intent(spec, intent, kind, payload_digest, handle)
    return EngineRequest(method, path, canonical_query, None, api_version,
                         spec.backend_id, spec.daemon_epoch,
                         spec.attempt_id, spec.workload_id, spec.authorization_id, intent.operation_id,
                         handle.container_id, payload_digest, synthetic_only)


def handle_operation_identity(api_version: EngineApiVersion, handle: ContainerHandle,
                              method: str, suffix: str,
                              query: tuple[tuple[str, str], ...], payload: object) -> Digest:
    if not isinstance(api_version, EngineApiVersion) or not isinstance(handle, ContainerHandle):
        raise EngineRequestError("typed API version and full container handle required")
    if method not in ("GET", "POST", "DELETE") or not isinstance(suffix, str):
        raise EngineRequestError("unsupported fixed operation identity")
    path = f"/v{api_version.value}/containers/{handle.container_id.value}{suffix}"
    canonical_query = tuple(sorted(query))
    return _digest_json((method, path, canonical_query, payload, handle))


def build_inspect_request(prepared: PreparedCreate, handle: ContainerHandle,
                          api_version: EngineApiVersion, intent: DurableIntent,
                          synthetic_only: bool) -> EngineRequest:
    return _handle_request(prepared, handle, api_version, intent, OperationKind.DISPATCH, "GET", "/json", (),
                           synthetic_only, ("inspect", handle, prepared.spec.daemon_epoch))


def build_wait_request(prepared: PreparedCreate, handle: ContainerHandle,
                       api_version: EngineApiVersion, intent: DurableIntent,
                       synthetic_only: bool) -> EngineRequest:
    return _handle_request(prepared, handle, api_version, intent, OperationKind.DISPATCH, "POST", "/wait",
                           (("condition", "not-running"),), synthetic_only,
                           ("wait-terminal", handle, prepared.spec.daemon_epoch))


def build_terminate_request(prepared: PreparedCreate, handle: ContainerHandle,
                            api_version: EngineApiVersion, intent: DurableIntent,
                            synthetic_only: bool) -> EngineRequest:
    return _handle_request(prepared, handle, api_version, intent, OperationKind.TERMINATE,
                           "POST", "/kill", (("signal", "SIGKILL"),), synthetic_only,
                           ("terminate-exact-id", handle, prepared.spec.daemon_epoch, "SIGKILL"))


@dataclass(frozen=True, slots=True)
class RemovalReadiness:
    handle: ContainerHandle
    state_commit_ref: DurableCommitRef
    terminal_observation_id: OperationId
    evidence_digest: Digest
    terminal_observed: bool
    evidence_sealed: bool
    disposal_authorized: bool
    daemon_identity_verified: bool

    def __post_init__(self) -> None:
        if (not isinstance(self.handle, ContainerHandle) or
                not isinstance(self.state_commit_ref, DurableCommitRef) or
                not isinstance(self.terminal_observation_id, OperationId) or
                not isinstance(self.evidence_digest, Digest)):
            raise ValueError("removal readiness requires exact durable, terminal, and evidence identities")
        if any(type(x) is not bool for x in (self.terminal_observed, self.evidence_sealed,
                                              self.disposal_authorized,
                                              self.daemon_identity_verified)):
            raise ValueError("removal readiness facts must be explicit booleans")


def build_remove_request(prepared: PreparedCreate, handle: ContainerHandle,
                         api_version: EngineApiVersion, intent: DurableIntent,
                         readiness: RemovalReadiness,
                         synthetic_only: bool) -> EngineRequest:
    if not isinstance(prepared, PreparedCreate):
        raise EngineRequestError("prepared policy identity is required for disposal")
    spec = prepared.spec
    if not isinstance(readiness, RemovalReadiness) or readiness.handle != handle:
        raise EngineRequestError("disposal evidence must bind the exact full owned container handle")
    if (not readiness.terminal_observed or not readiness.evidence_sealed or
            not readiness.disposal_authorized or not readiness.daemon_identity_verified):
        raise EngineRequestError("terminal state, sealed evidence, daemon identity, and disposal authority required")
    return _handle_request(prepared, handle, api_version, intent, OperationKind.DISPOSE,
                           "DELETE", "", (("force", "0"), ("v", "1")), synthetic_only,
                           ("remove-exact-id-after-sealed-evidence", handle, spec.daemon_epoch,
                            readiness))


@dataclass(frozen=True, slots=True)
class FakeEngineTransport:
    """Injected in-memory transport.  There is deliberately no real fallback."""
    response_status: int = 200
    calls: tuple[EngineRequest, ...] = ()

    def __post_init__(self) -> None:
        if type(self.response_status) is not int or not 100 <= self.response_status <= 599:
            raise ValueError("fake response status must be an explicit HTTP status")
        if not isinstance(self.calls, tuple) or any(not isinstance(x, EngineRequest) for x in self.calls):
            raise ValueError("fake transport call log must be an immutable request tuple")

    def submit(self, request: EngineRequest) -> tuple["FakeEngineTransport", int]:
        if not isinstance(request, EngineRequest):
            raise EngineRequestError("fake transport accepts only typed EngineRequest objects")
        return FakeEngineTransport(self.response_status, self.calls + (request,)), self.response_status
