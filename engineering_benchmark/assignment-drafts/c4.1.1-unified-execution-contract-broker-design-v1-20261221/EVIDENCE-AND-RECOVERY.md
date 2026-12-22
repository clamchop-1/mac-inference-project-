# Evidence and recovery

Trusted evidence is an append-only event sequence keyed by request and attempt. Events include request digest, grant and atomic consumption, backend/config/image identities, allocation handle, input manifest, dispatch intent/ack, start/stop/cancel/escalation observations, resource samples, bounded stream chunks, per-stream and total truncation, exit state, containment confidence, hashes, seal receipt, reconciler result and QA disposition. Worker cannot choose evidence paths or rewrite sealed records.

Durable event recording is distinct from ordinary logs. Each event has sequence, prior-event digest, producer identity and timestamp/clock domain. Evidence sealing requires complete manifest, verified bytes and storage commit/flush receipt; a successful `write()` alone is not durability proof. If storage semantics cannot guarantee persistence across sudden power loss, report that limitation.

Process crash: broker may recover durable state and query backend handle. Broker crash: backend worker may continue; restart must reconcile before new dispatch/reuse. Filesystem failure: preserve partial spool and quarantine. Host restart/power loss: no claim that a guest stopped; reconcile backend and durable ledger. Hypervisor failure/uninterruptible syscall: stop may be requested but completion cannot be guaranteed. Lost handle or evidence gap: quarantine. No automatic replay of ambiguous dispatch.

Recovery records link prior attempt, observed state, uncertainty, credential revocation, containment evidence and operator disposition. A worker is reusable only after backend-specific terminal proof and clean state recreation. QA acceptance remains separate.
