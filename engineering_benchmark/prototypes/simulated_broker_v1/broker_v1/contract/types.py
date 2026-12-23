"""Immutable P0-A request data records.

These types represent parsed data only. They do not establish grant validity,
qualification, authorization, consumption, admission, or execution authority.
All nested collections are tuples so a frozen parent cannot expose mutable
children.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AgentRecord:
    id: str
    role: str


@dataclass(frozen=True, slots=True)
class ParentRecord:
    task_id: str
    session_id: str
    sequence: int


@dataclass(frozen=True, slots=True)
class BackendIdentity:
    backend_id: str
    implementation_version: str
    configuration_digest: str


@dataclass(frozen=True, slots=True)
class InterpreterIdentity:
    path: str
    digest: str
    version: str


@dataclass(frozen=True, slots=True)
class CapabilityQualificationBinding:
    capability_id: str
    qualification_digest: str
    qualification_scope_digest: str


@dataclass(frozen=True, slots=True)
class OutputConstraint:
    destination_id: str
    writable_scope_ref: str
    max_bytes: int


@dataclass(frozen=True, slots=True)
class ExecutionBindings:
    source_revision: str
    input_manifest_digest: str
    executable_digest: str
    interpreter_identity: InterpreterIdentity
    argv: tuple[str, ...]
    cwd: str
    environment_bindings: tuple[tuple[str, str], ...]
    writable_scopes: tuple[str, ...]
    worker_image_digest: str
    isolation_policy_digest: str
    network_policy_id: str
    credential_scope_id: str | None
    approved_policy_versions: tuple[str, ...]
    approved_skill_versions: tuple[str, ...]
    capability_qualification_bindings: tuple[CapabilityQualificationBinding, ...]
    output_constraints: tuple[OutputConstraint, ...]


@dataclass(frozen=True, slots=True)
class ResourceLimits:
    cpu_millis: int
    memory_bytes: int
    process_count: int
    disk_bytes: int
    file_bytes: int
    output_bytes_per_stream: int
    output_bytes_total: int
    wall_millis: int
    project_concurrency: int
    agent_concurrency: int
    execution_budget_id: str
    inference_budget_id: str | None


@dataclass(frozen=True, slots=True)
class AuthorizationEnvelope:
    grant_id: str
    issuer_id: str
    scope_digest: str
    expires_at: str
    revocation_epoch: int
    single_use: bool


@dataclass(frozen=True, slots=True)
class ExecutionRequest:
    contract_version: int
    digest_spec_version: str
    request_id: str
    attempt_id: str
    idempotency_key: str
    project_id: str
    principal_id: str
    agent: AgentRecord
    parent: ParentRecord
    operation: str
    backend: BackendIdentity
    required_capabilities: tuple[str, ...]
    bindings: ExecutionBindings
    limits: ResourceLimits
    authorization: AuthorizationEnvelope

