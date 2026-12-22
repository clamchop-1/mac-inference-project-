# Threat model

## Assets

Host credentials and inference endpoints; project source; protected QA data; authorization grants and consumption ledger; memory and skill registries; other tenants/workers; evidence integrity; host availability and resource budgets.

## Adversaries and failures

Model-produced malicious or mistaken commands, compromised agent/plugin, hostile repository/task, worker escape attempt, sibling worker, network peer, stale/replayed request, broker/backend crash, watchdog death, filesystem or hypervisor stall, power loss, PID reuse, partial evidence, and operator/session disconnection.

## Trust assumptions

The kernel, hypervisor and trusted authority are within their individually qualified boundaries; cryptographic hashes bind bytes, not runtime identity by themselves. Operators are authenticated and grants are exact. QA is independent of execution outcome. Any unknown backend property is denied when required by a request.

## Boundaries and controls

Model → request API: schema validation, rate/budget limits, no direct OS calls. API → authority: authenticated principal, project/agent scope and immutable request digest. Authority → backend: one-use permit, idempotency key, backend capability intersection. Backend → worker: isolated identity, allowlisted mounts, network policy, resource limits. Worker → evidence spool: bounded framed stream, no worker-controlled path selection. Evidence → QA: immutable manifest and separate disposition.

## Key risks

TOCTOU between hash and execution; broker compromise; VM escape; mutable base/image; overbroad socket; indirect network via inference relay; secret inherited in environment/home; job/process descendants escaping a PID/group; lost owner handle; counter replay; evidence mutation; denial of service via output, disk, CPU, memory or concurrency; cross-project scheduling leak.

Controls are layered, not interchangeable. Process groups, containers, filesystem permissions, and application deadlines alone are not a complete boundary. VM isolation still requires guest confinement and host hypervisor trust. Broker restart or power loss can leave outcome uncertain; quarantine is the safe result. No design here asserts absolute termination of uninterruptible host operations or a failed hypervisor.
