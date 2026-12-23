# Finite synthetic-child qualification procedure (not executed)

## Inventory

The eight methods in `ControllerSupervisedIntegrationQualificationTests` are the only tests in the current qualification file that call the controller's real child lifecycle or are grouped with it:

1. `test_normal_synthetic_child_completion_and_direct_reap`
2. `test_nonzero_synthetic_child_exit_is_reported`
3. `test_output_limit_stops_child_and_marks_truncation`
4. `test_cancellation_is_recorded_and_child_reaped`
5. `test_kill_escalation_is_reported_when_child_ignores_term`
6. `test_unverified_group_cleanup_is_inconclusive`
7. `test_timeout_uses_term_then_kill_and_reaps_direct_child`
8. `test_ambiguous_group_cleanup_is_inconclusive`

The final case uses an injected fake child; it is still conservatively kept in the integration class until independently reviewed. No case was run.

## Preconditions for a future run

- A reviewer other than the controller author must inspect and qualify the corrected controller and exact test identities.
- The governing bounded-test-execution skill must be satisfied by an applicable reviewed external supervisor. The controller candidate is not its own supervisor. A human watching the run or an unreviewed shell timeout is not an enforcement mechanism.
- An operator must separately authorize one exact run, naming controller and test SHA-256 values, interpreter, fixed working directory, exact eight-test selection, bounded environment, output cap, outer and inner deadlines, evidence directory, and cleanup procedure.
- The authorization must distinguish the external supervisor's deadline from the controller child deadline. The controller has a configured 30-second child bound but no independent hard startup deadline; no deterministic end-to-end timing guarantee is claimed.

## Execution and evidence requirements

Use explicit exact test identifiers or an immutable reviewed selection profile; do not use unrestricted test discovery. Permit only these synthetic child programs, which use standard-library printing, exit, output, sleep, signal, and cancellation behavior. No parser tests, backend, workload, network, model, production data, or authorization store is in scope.

The reviewed supervisor must independently enforce its approved outer deadline and bounded output. Record process ownership, child PID/session/group observations, TERM then KILL actions, direct-child reap, and any uncertainty. Successful direct-child reaping does not prove descendant containment. Any inability to establish ownership or cleanup is an inconclusive result, not success. Keep complete bounded output and exact counts; preserve failure evidence and do not retry after failed or ambiguous execution without new authorization.

## Current blocker

No applicable reviewed external supervisor was found. The v24 watchdog is scoped to another Python version, project, inventory, and evidence procedure. Therefore this procedure is preparatory only; execution remains blocked until the required external-supervision mechanism is independently reviewed and separately authorized.
