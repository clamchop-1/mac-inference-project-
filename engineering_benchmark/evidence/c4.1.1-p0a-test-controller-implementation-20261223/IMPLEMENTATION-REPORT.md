# P0-A bounded test controller candidate — implementation report

**Status:** controller and qualification-test source prepared; static syntax checks complete; no controller or test was executed; ready for focused source review.

## Source inventory

| Role | Path | SHA-256 | Static result |
|---|---|---|---|
| Controller | `engineering_benchmark/prototypes/bounded_test_controller_v1/p0a_controller.py` | `1af1d16e1c1fced9a2c84027238f814854fdd7a92f05c9dd1204ca5888fb508c` | `ast.parse` valid |
| Qualification tests | `engineering_benchmark/prototypes/bounded_test_controller_v1/tests/test_p0a_controller_qualification.py` | `72cec1920508ce9dbbd1bea71683b42a3a25ef4e4cf7ec42e3749089c27a228c` | `ast.parse` valid; 29 methods (21 pure, 8 supervised integration) |

The pinned P0-A parser and its 33 tests remain unchanged at the identities in the P0-A implementation report. The qualification inventory groups 19 pure, inert-input cases and 8 synthetic-child integration cases. None ran.

## Profile and admission binding

The candidate must itself be launched with the approved venv interpreter and fixed `-I -S -B` flags. It reads only the profile whose raw SHA-256 is `dfb4471743005befb8ebbd5c2bc2c60c3da1aecfd6e62150f5dcefd29c1dd622`, validates its fixed profile ID, command, test count, and limits, then checks the exact five P0-A files, the original three-entry P0-A outer evidence manifest before and after execution, the test method set, approved CPython executable hash, venv interpreter binding, `pyvenv.cfg`, and exact installed distribution metadata. It repeats the source/test and profile identities after execution. It invokes the unchanged P0-A argument vector with `shell=False`, fixed cwd, and a replacement environment allowlist. It rejects additional importable entries in the project/test source directories.

A separate single-run authorization document is required. It binds the profile hash and ID, controller source hash, exact five file identities, expiry window, and a unique 32-hex run ID. An atomic new evidence-directory creation prevents reuse of that same run ID. The controller does not issue authorizations. The document is a workflow record, not cryptographic proof of operator identity; this trust boundary requires explicit review and operator handling and is not represented as machine-authenticated authority.

## Lifecycle and evidence

The controller starts one child in a new session, verifies its PGID equals the child PID, captures combined output up to 1 MiB, and uses a monotonic 30-second child deadline. Cancellation is requested through SIGINT/SIGTERM handlers in the controller. Timeout/cancellation/output overflow triggers TERM, up to 2 seconds, then KILL and up to 3 seconds for direct-child reaping. The cleanup budget is measured from one monotonic start and is not reset. Signal actions and child/PGID identities are placed in the receipt. The controller requires exactly one `unittest` summary reporting 33 tests and `OK`; exit code zero by itself is not success.

Receipt writes are exclusive and bounded; an initial `STARTING` receipt precedes spawn, and the final receipt is atomically renamed over that controller-created file. A failure can leave incomplete evidence and then must be reported as inconclusive. Run data remains under a unique mode-0700 evidence directory. No general descendant containment is claimed.

## Static checks and execution boundary

Static syntax validation parsed both source files with `/usr/bin/python3 -B` using `ast.parse`; the test source had 27 declared test methods. The profile, input identities, directory choices, and environment metadata were inspected. These checks do not demonstrate runtime behavior.

The 10-second startup value is only an admission check after synchronous path, hash, and metadata operations. The controller cannot enforce a hard startup deadline on itself if one of those operations blocks. A separately reviewed external supervisor or operator-controlled outer bound is required before claiming startup-time enforcement. The fixed `/bin/ls -lde` ACL probe has a local timeout, but its process startup and cleanup also remain subject to that outer limitation.

Other limits: process-group signaling and direct-child reaping do not prove escaped-descendant absence; the unsigned authorization record cannot authenticate its author; installed distribution metadata is checked but the controller does not rehash every installed package file; output is bounded but diagnostics can still contain test output; the fixed ACL metadata probe is a child process whose host-level behavior is not qualified; no controller behavior has been executed or qualified. The authorization/run parent directories must exist, be owner-only, and pass ACL inspection before a future run; this implementation fails closed if absent.

## Reusable boundary

Only immutable profile records are supported. Any future profile must be independently reviewed and receive a separate per-run authorization. The controller is not a broker and has no persistent authority store. Possible later integration is as one fixed engineering-test operation behind the unified execution broker's existing authorization/evidence interfaces; it must not issue or store grants itself. Candidate lessons remain nonauthoritative: bind exact inputs; treat profiles as constraints rather than authority; preserve ambiguous cleanup as inconclusive.

