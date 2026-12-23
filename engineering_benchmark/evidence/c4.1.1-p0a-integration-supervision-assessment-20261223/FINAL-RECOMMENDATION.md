# Final recommendation

**Disposition: C. SPECIFIC HOST SUPERVISION CAPABILITY MISSING — OPERATOR DECISION REQUIRED.**

The existing `/usr/bin/timeout` is adequate as a documented finite process-group supervisor only while the supervised command and relevant descendants remain in its process group. The seven real-process tests call a controller that creates each child in a separate session; under runner failure, timeout cannot signal those children. Normal short runtime is not an enforced failure bound.

launchd offers fixed jobs and same-process-group cleanup, but no documented maximum total job runtime through the inspected plist keys. `ExitTimeOut` is stop grace, `TimeOut` is obsolete, and its same-PGID cleanup does not reach the controller's separate sessions. No suitable existing reviewed mechanism was identified.

The remaining fake-process method `test_ambiguous_group_cleanup_is_inconclusive` is pure by its actual call path, but it was outside the consumed 33-test exception. It remains unexecuted and must be included only under separate exact authorization or explicitly treated as a later pure qualification item.

## Exact decision needed

Before authorizing the seven real-process tests, the operator must either:

1. Designate an existing host supervisor with evidence that it owns a stable handle to the exact test runner and reaches/reaps controller-created separate sessions under timeout and runner failure, bounds output, and avoids signaling unrelated processes; or
2. Authorize a separately reviewed narrow test-only design change and accept the documented loss of new-session/PGID/SID coverage. Merely disabling `start_new_session` is insufficient: current controller guards reject a non-leader child, and bypassing those guards would no longer test the production-relevant process boundary.

No new execution exception is granted here. No source change, test execution, process launch, or launchd change occurred. The bounded-test-execution skill remains unchanged.
