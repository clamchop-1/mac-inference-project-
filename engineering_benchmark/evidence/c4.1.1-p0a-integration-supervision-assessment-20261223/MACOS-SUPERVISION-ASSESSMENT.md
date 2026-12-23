# Existing macOS supervision feasibility

## `/usr/bin/timeout`

Inspected installed binary: `/usr/bin/timeout`, SHA-256 `9369876b0b70afdb01ebbe54a83c787d9be1575bd6df806ea61febaf3f801c8d`, root-owned mode 0755. Local manual: `/usr/share/man/man1/timeout.1`, SHA-256 `968c31798dc40856f1bf6a496eb8ad4df12033b063217e70f38286bbde6cbc48`.

The local manual resolves the semantics:

- Default mode (no `-f`/`--foreground`) makes timeout a process-group leader; the command inherits that process group. A duration sends SIGTERM by default to that group. `--foreground` sends to the command only and does not propagate to descendants.
- `-k grace` sends SIGKILL after the grace period. Because timeout itself belongs to the group, KILL escalation also kills timeout; typical shell status is 137. It cannot then produce normal post-kill cleanup evidence.
- A descendant that creates a different process group or session with `setsid()` is not signalled.
- Ordinary timeout expiration returns 124 unless preserve-status is selected; utility errors are 125, 126, or 127. Otherwise it propagates command status.
- The manual says other signals delivered to timeout are propagated to the command (except SIGKILL/SIGSTOP).

The prior pure run observed ordinary completion (`timeout: child terminated: pid=25128, exit=0`). No timeout, signal, KILL escalation, child-session, or cleanup experiment was run in this assessment. Timeout behavior above is documented behavior, not experimental confirmation.

The tool can bind an exact argv, time bound, and process-group termination for a runner that remains in the inherited group. A separate capped output collector can bound captured bytes. It cannot reach the controller's children after they create their own sessions. Expected fast exit of a child does not solve that failure mode.

## launchd and launchctl

Local documentation inspected:

- `/usr/share/man/man8/launchd.8`, SHA-256 `05a8aa5e6cc7353c0b8aacd1747ee99c2b60c6f88e4189b217ef60cb7fe3786f`.
- `/usr/share/man/man5/launchd.plist.5`, SHA-256 `3d770e3284ee1243f178db350284c518d76ecba39324542c71b9d9b194765ac2`.
- `/usr/share/man/man1/launchctl.1`, SHA-256 `cf8752dd8eb8c3370c7d03b333430aa68a665c907c475ea407cb1b6542083ae2`.

launchd can define a fixed executable/argument vector, working directory, environment, and stdout/stderr paths. Its stop grace `ExitTimeOut` controls delay between SIGTERM and SIGKILL when a job is stopped; it is not a maximum job runtime. The `TimeOut` plist key is documented as no longer implemented. `KeepAlive` may restart jobs; `launchctl submit` explicitly keeps a submitted program alive in the event of failure. Those behaviors do not provide a safe single-run finite test bound. `launchctl kill` targets a service, not a durable handle for that service's descendants. `launchctl list` reports a job PID and last exit status, but not a stable identity for the controller-created child session.

By default launchd kills remaining processes with the same process-group ID as a job when the job dies; `AbandonProcessGroup=true` disables that. The tested controller uses `start_new_session=True`, so each synthetic child leaves the runner/job process group. launchd's documented same-PGID cleanup would not reach it. No job was created, loaded, started, stopped, or modified. Local plist inventory was inspected only to establish that no specifically reviewed P0 test supervisor is configured; unrelated services were not treated as applicable supervisors.

## Test-specific session configuration

The candidate hardcodes `start_new_session=True`. Its post-spawn checks require `PGID == PID` and `SID == PID`. A test-only setting of `start_new_session=False` would put the child in the runner's outer group, but the current code would immediately reject that child as not its own group/session leader and return an inconclusive result. Bypassing those guards would stop testing the production-relevant new-session identity and group-signal behavior. Therefore no narrow configuration-only change preserves the existing real-process coverage while making outer group supervision reliable. Any such change would require source/test changes and an explicit coverage tradeoff; none was made.

## Recommendation

No existing reviewed host mechanism was identified that both bounds the fixed runner and tracks/reaps the controller-created separate session without relying on reusable numeric PID/PGID alone. The specific missing capability is a trusted external process-ownership handle or equivalent OS-supported tracking that survives controller-runner failure, reaches the separate child session, enforces a finite deadline, bounds output, and verifies termination without broad process matching or unrelated signaling. Operator decision is required before a later assignment can pursue a mechanism or accept reduced test coverage.
