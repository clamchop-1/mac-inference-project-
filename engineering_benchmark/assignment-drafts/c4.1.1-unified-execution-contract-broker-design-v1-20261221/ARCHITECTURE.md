# Architecture

## Domains and principals

1. **AI control plane (trusted service, untrusted decisions):** scheduler, agent coordinator, inference adapters (Qwen/Ollama, MLX and interchangeable providers), prompt/context assembler, project memory/RAG, agent/model/skill/tool registries, telemetry and UI. Model text, code, plans and tool arguments are untrusted proposals. It may request an execution capability, never mint one.
2. **Trusted execution authority:** policy evaluator, operator approval/permit ledger, admission service, scheduler, durable broker, backend adapters, host-side evidence spool and independent reconciler. Only this domain consumes grants and dispatches workers.
3. **Untrusted worker:** disposable Mac Linux guest or separately qualified Windows worker. It receives an immutable task snapshot, narrow inputs, resource envelope and explicitly enabled channels. No authoritative registries, host credentials, broker state, other project or worker, or general host shell.
4. **Independent QA:** separate principal and trust boundary. It reviews immutable request, lifecycle and evidence records and can accept/reject; worker exit zero is not acceptance.

Communication: control plane → authenticated request API → authority; authority → backend control channel → worker; worker → bounded output/evidence channel → trusted spool; reconciler → sealed evidence; QA → disposition. Inference requests remain on the host admission/transport path; workers receive no provider credentials by default. A future approved synthetic relay is a capability, not an implicit route.

## Mac topology

Always-on Mac Studio control plane and broker. Mac VM backend allocates a fresh Linux guest with pinned read-only base and disposable writable state. No guest IP NIC or host shares by default. A narrowly authenticated virtio socket can carry broker control and bounded evidence. Execution workload cannot reach the listener unless a separately qualified capability explicitly permits it. Stop/reset the VM through host-side lifecycle authority; uncertain guests are quarantined and never reused. Hypervisor and host failures can still defeat timely termination.

## Windows topology

Windows client submits a scoped request to Mac authority or Windows Broker according to policy. Windows Broker remains the authority for Windows-host work. A Windows backend maps the common contract to its own ACL, identity, job/VM and resource primitives. Mac can request a named Windows capability but gets no unrestricted Windows execution. Windows off means Mac-local platform remains available; Windows-target tasks queue/fail unavailable according to caller policy.

## Placement

Central orchestration, inference, memory, registries, authorization and QA references remain on Mac. Workers are replaceable. Future hosts implement backend adapters and advertise only independently qualified capabilities. Persistent memory/skills are provenance-controlled host artifacts; workers receive only pinned approved snapshots.
