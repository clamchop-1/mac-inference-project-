# Next qualification gate and candidate lessons

## Remaining synthetic-child qualification

The eight methods in `ControllerSupervisedIntegrationQualificationTests` remain unexecuted. The just-used `/usr/bin/timeout` mechanism is not sufficient evidence for these tests: the candidate controller starts synthetic children with `start_new_session=True`, which places them in separate process sessions/groups from an outer timeout utility. The local `timeout(1)` manual says its default signals target the process group it created and notes descendants that create a separate session are not signalled. An outer timeout could terminate the unittest runner while leaving a controller-owned child group behind. Therefore do not reuse this bootstrap mechanism for integration tests as-is.

Before an integration run, require a separately reviewed existing host/tool mechanism that can track and terminate the exact runner and controller-created session/group, prove cleanup, and preserve bounded output and evidence. No such applicable mechanism was established here. Human attendance is not an enforced deadline. Do not create another watchdog. Any future run also needs exact test identities, a fresh private evidence directory, explicit outer/inner deadlines, output cap, separate one-run authorization, and fail-closed handling of uncertain cleanup.

## Candidate engineering lesson — bootstrap dependency

Safety-critical supporting utilities need a finite initial qualification path. A policy that requires an already-qualified watchdog to test the first watchdog can create a bootstrap deadlock. A narrowly scoped, one-time operator-approved host mechanism can provide bounded initial evidence if its exact executable, behavior, inventory, timeout, output cap, and cleanup evidence are reviewed and recorded. This lesson remains **CANDIDATE** and does not amend the governing skill.

## Candidate execution risk classes

These are proposals only:

- **E0:** Static inspection.
- **E1:** Reviewed deterministic pure unit tests.
- **E2:** Reviewed synthetic process integration tests.
- **E3:** Arbitrary generated code and real workloads.

No authoritative skill or policy was modified, and no candidate lesson was promoted.
