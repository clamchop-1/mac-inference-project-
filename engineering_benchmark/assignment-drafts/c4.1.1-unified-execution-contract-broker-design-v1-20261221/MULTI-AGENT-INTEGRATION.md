# Multi-agent integration

Orchestration owns task graphs, model choice, context assembly, memory retrieval and fair scheduling. It submits immutable execution requests. Broker owns policy, grants, backend allocation, budget debit, cancellation and evidence; it does not ask a model whether a request is safe. QA owns acceptance. Knowledge extraction may propose lessons only; a provenance/review process controls registries.

Planner, coder, debugger and test-generation roles receive separate identities and project/task scopes. Security reviewer and QA receive read-only sealed evidence plus approved source snapshots, not execution credentials. Documentation/research agents receive only their declared data and network capabilities. No role inherits another role’s grant. Workers are allocated per attempt/project; sharing one worker requires explicit isolation proof.

Task dependencies are explicit DAG edges with input digests. Scheduler reserves project and per-agent concurrency/budget before admission. Fair queues use weighted policy with bounded starvation; cancellation propagates to dependent tasks but does not imply worker stopped. Execution budgets (CPU/wall/worker slots) and inference budgets (requests/tokens/provider time) are independent ledgers. Windows jobs route only to Windows authority; Mac services do not depend on it.

Telemetry records queue, allocation, startup, CPU/memory/disk, inference utilization, output, cancellation and evidence latency with clock provenance. Telemetry informs scheduling but never changes authorization. Independent acceptance can reject a technically successful task. Lesson extraction is a candidate proposal with source evidence and limitations.
