# Independent design review checklist

- [ ] AI control plane, trusted execution authority, worker and independent QA have distinct principals and authority.
- [ ] Models cannot mint grants, call backend directly, read broker state or get unrestricted host access.
- [ ] Contract binds request, attempt, project/agent/task, immutable inputs, command, environment, image, policy and skills.
- [ ] Authorization consumption is atomic with attempt creation; ambiguous dispatch never replays.
- [ ] Limits separate inference and execution budgets and fail closed on unknown enforcement.
- [ ] State transitions identify initiator, preconditions, durable record, idempotency, side effects, failure and recovery.
- [ ] Watchdog death, broker crash, host restart/power loss and lost handle lead to evidence-based reconciliation/quarantine.
- [ ] No claim of deterministic termination for uninterruptible operations or failed hypervisor.
- [ ] Mac and Windows capability claims cite current evidence; unknown Windows implementation remains unknown until inventory.
- [ ] Evidence sealing, partial output and independent QA disposition are distinct from exit status.
- [ ] Multi-agent scope, fairness, cancellation, project isolation and budgets are explicit.
- [ ] Stage A/Stage B and all project holds are preserved.
- [ ] No executable implementation, test, VM, authorization or production change is included.
- [ ] Schemas and state transition data are internally consistent and versioned.
