# Threat model V2

Status: design proposal, not an implementation or isolation qualification. Model prompts, generated requests, retrieved text, agent tools, worker output and backend observations are untrusted. Enforcement is deterministic at the trusted authority and does not depend on model compliance.

## Trust domains and protected assets

| Domain/principal | Trust and authority | Protected assets / boundary |
|---|---|---|
| AI control plane: models and agents | Untrusted request producers; no direct backend or host execution authority | Project data, grant store, host credentials, other agents/projects |
| Trusted execution authority/broker | Policy enforcement, tenant auth, grant consume, intent journal, scheduler, cancellation and recovery | Immutable admitted requests, authorization ledger, backend handles, budgets, evidence index |
| Authorization authority | Issues/revokes scoped grants; independent identity | Issuer keys/records, single-use grants and revocation state |
| Backend adapter | Trusted only to the exact qualified identity/scope; otherwise untrusted observation source | External worker lifecycle and operation acknowledgements |
| Untrusted worker | Executes admitted workload; cannot control host/broker | Host files/credentials, other workers/projects, control state, registries, unapproved network |
| Evidence store | Trusted storage service, but content remains untrusted until validated | Append-only records, artifacts, manifests and checkpoints |
| Independent QA | Separate reviewer role; cannot alter execution facts | Evidence acceptance and project outcome |
| Knowledge/skill registries | Authoritative content protected from worker writes; retrieved content untrusted | Provenance, approved skill versions, project memory |
| Windows client/Windows Broker | Windows authority remains on Windows Broker; Mac control plane gets scoped results only | Windows host and Hyper-V worker access; Mac operates independently when Windows is offline |

## Threat assessment

| Threat / protected asset / boundary | Attacker capability | Preventive control | Detection and recovery | Residual risk and qualification need |
|---|---|---|---|---|
| Cross-project identity collision; tenant data; broker API | Agent guesses IDs or reuses key | Tenant-scoped uniqueness; auth before lookup; opaque conflict | Audit collision; deny without revealing existence | Privileged store query can still expose data; qualify API isolation |
| Idempotency-key abuse; attempts/evidence | Caller presents another key | Key is locator only; principal/project/agent check precedes result | Record denied lookup, no evidence refs returned | Compromised authenticated principal; qualify authorization boundary |
| Confused deputy; backend authority | Agent supplies path, backend alias or target outside grant | Immutable scope, strict validation, verified capability identity | Digest mismatch and audit; reject/quarantine | Parser/backend mismatch; cross-platform contract review |
| Authorization replay; grant ledger | Replayed grant/request or crash ambiguity | Atomic single-use consumption; permanent tombstone; unique constraints | Reconcile commit by grant/request tuple; quarantine ambiguity | Database/storage compromise; durability qualification |
| Backend substitution/capability downgrade; execution policy | Adapter alias/config changes after approval | Bind backend/config/epoch and qualification digest; fail closed | Identity mismatch quarantines and blocks dispatch | Platform may change beneath adapter; qualify change-impact map |
| Worker identity substitution; project isolation | Backend returns stale/foreign worker handle | Bind worker image/policy and assignment; scoped worker identity | Verify handle and operation payload; quarantine mismatch | Backend compromise; qualify identity attestation |
| Event forgery; lifecycle facts | Worker or agent submits fake completion | Producer identity, event schema, broker sequence, backend epoch | Conflicting/unknown event quarantines | Backend authentication and host trust remain assumptions |
| Event-chain rollback/fork; durable history | Storage writer deletes/reorders/replaces events | Hash chain, unique sequence/ID, independently retained checkpoints proposed | Detect local gaps/forks; quarantine and preserve snapshots | Hash chain alone cannot detect full-chain rollback by privileged owner; protected external checkpoint qualification |
| Evidence tampering; QA decision | Worker alters output or submits deceptive artifacts | Hash actual bytes; manifest, producer/source, separate validation | Hash/provenance mismatch -> invalid/quarantine | Hash does not authenticate source; independent QA required |
| Partial evidence publication; acceptance | Crash/disk failure interrupts publish | Staging, content hashes, manifest and receipt protocol | Partial/invalid state; recover by exact artifact ID; never rerun automatically | Filesystem sync semantics unqualified; durability qualification |
| Privileged storage compromise; grants/evidence | Host administrator rewrites DB/files | Separate checkpoint custody and access separation proposed | Compare external checkpoint; quarantine on mismatch | Initial SQLite/local filesystem cannot resist a fully privileged host owner |
| Unauthorized quarantine release; worker reuse | Agent emits persuasive release request or operator credential compromised | Separate operator/security authority and evidence threshold; no model authority | Audited decision; unresolved remains quarantined/retired | Human identity compromise; qualify review workflow |
| Credential persistence/exposure; secrets | Worker reads or retains scoped credential | No raw secret in request/log; scoped ephemeral reference, denylist/revoke control | Exposure triggers quarantine, credential revocation, worker disposal | Provider-side revocation may be unavailable; keep affected worker quarantined |
| Resource exhaustion; host services/other projects | Workload floods CPU/memory/disk/output/processes | Per-attempt and tenant quotas; fail-closed backend capability check | Telemetry, limits, timeout; isolate affected attempt | OS enforcement unqualified; qualify actual backend limits |
| Repeated recovery requests; backend side effects | Agent floods retry/query | Recovery identity, rate limit, same-op query only when qualified | Count attempts; unknown stays quarantined | Broker availability; qualify concurrency and fair-use limits |
| Prompt injection through logs/evidence; agent decisions | Worker output instructs agent to reveal secrets or release quarantine | Treat all output as data; no authority-bearing interpretation; QA policy | Detect suspicious content; human/independent review | Model susceptibility remains; no model can perform policy transition |
| Malicious/compromised agent; project scope | Agent mutates command, input or skill ref | Grant scope binding and per-agent permissions/budgets | Mutation rejected; revoke agent grants, quarantine relevant attempts | Stolen agent credentials; identity system qualification |
| Backend or broker crash; worker lifecycle | Process/host dies during side effect | Durable intent, operation IDs, external reconciliation | Unknown results quarantine; no automatic duplicate dispatch | Uninterruptible worker/hypervisor failure cannot guarantee termination |
| Mac-to-Windows authority confusion; Windows host | Mac agent requests arbitrary Windows command | Windows Broker retains authority; typed scoped request; no fallback | Windows-side audit and denial; no dependency for Mac-local work | Windows source not established here; separate inventory/qualification required |
| Shared authority compromise; multiple projects | Broker/host admin controls many tenants | Least privilege, per-project identities, separate worker/evidence scopes | Determine blast radius by shared component identity; quarantine affected domain, not unrelated projects absent shared compromise | Central authority is a broad trust root; independent security qualification required |

## Failure scope and containment

Determine blast radius from durable project, attempt, backend/configuration/epoch, worker assignment, credential scope and evidence-store identity. A single attempt failure quarantines that attempt/worker. A shared backend epoch or authority/storage compromise quarantines every attempt whose records or controls depend on that component. Models do not decide blast radius. No claim is made that a simulated worker demonstrates OS-enforced isolation. Actual VM, network, filesystem, credential, resource and termination boundaries require backend-specific qualification.

## Residual trust and qualification gates

The broker, authorization authority, identity provider, database and evidence-store owner remain trusted in the initial local prototype. Hashes detect content mismatch but do not authenticate writers. Backend observations require authenticated channels and qualified identities. Before real worker use, separately qualify lifecycle ownership, isolation, credential handling, resource limits, evidence transfer, crash recovery, external checkpoints and independent QA. The Windows Broker authority is preserved; Mac inference/orchestration/qualified local work must continue without Windows availability.
