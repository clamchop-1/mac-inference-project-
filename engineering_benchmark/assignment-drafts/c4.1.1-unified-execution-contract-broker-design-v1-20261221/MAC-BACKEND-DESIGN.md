# Mac backend design (proposed)

## Existing evidence

`qualification/e21r_worker_recovery_design_v1.md` records Mac17,14, 18 logical CPUs, 128 GiB unified memory, virtualization framework presence, and no independently verified entitled launcher or reachable worker. Docker Desktop was installed but daemon unreachable; image/runtime state unverified. `qualification/e21r1_provisioning_proposal_v1.md` proposes vfkit/Ubuntu, but it is not a verified running backend. Existing records identify unqualified vfkit artifact provenance/deployment target and incomplete Qwen package provenance. No VM launch is authorized or claimed.

## Proposed topology

Host broker owns an opaque hypervisor/VM handle and durable attempt record. A pinned, independently approved Linux base is immutable. Each attempt gets an isolated disposable writable overlay and scoped input snapshot. No IP NIC, clipboard, shared folder, host credentials, Ollama endpoint, or direct host service. Minimal authenticated virtio control channel terminates at broker; worker egress is denied. Evidence returns as bounded framed data to a host spool, not by guest-selected host path. Inference, if later authorized, remains host-mediated with separate budgets and route policy.

Host verifies launcher signature/entitlement and hash, guest image/kernel, effective isolation policy, CPU/memory/disk limits, and absence of unintended devices at prepare. Worker image is content-addressed; writable overlay is per attempt, never promoted to base. Broker schedules against measured inference, embedding and orchestration pressure; provisional 4 vCPU/8 GiB/40 GB is a trial envelope, not an allocation. Concurrency starts at one until isolation and resource contention are qualified.

Cancellation asks backend to stop the VM, then uses only documented host-owned VM lifecycle controls. Lost handle, broker restart, host restart, hypervisor error or ambiguous stop means QUARANTINED; preserve overlay/evidence and do not reuse. Host power loss or uninterruptible hypervisor/kernel operation has no bounded termination guarantee. Startup/stop behavior must be measured and documented.

## Evidence required

Exact launcher and entitlement evidence; signed/pinned guest provenance; configuration/device inventory; guest image digest; network and mount denial observations; credential canaries; worker resource measurements; lifecycle and restart reconciliation records; evidence transport integrity. Every capability starts UNKNOWN/PROPOSED until independently accepted.
