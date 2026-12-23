# Focused P0-A controller source review assignment

Requested reviewer: Qwen4 through Qwen Code, as a separate model/harness review. This request does not assert that review has occurred or establish organizational independence. Review the actual controller and qualification-test source below. This is a source review only: do not run the controller, its tests, or the 33 P0-A tests. Do not reopen the broker architecture.

## Pinned inputs

- Controller: `engineering_benchmark/prototypes/bounded_test_controller_v1/p0a_controller.py`, SHA-256 `1af1d16e1c1fced9a2c84027238f814854fdd7a92f05c9dd1204ca5888fb508c`.
- Qualification tests: `engineering_benchmark/prototypes/bounded_test_controller_v1/tests/test_p0a_controller_qualification.py`, SHA-256 `72cec1920508ce9dbbd1bea71683b42a3a25ef4e4cf7ec42e3749089c27a228c`.
- Profile: `engineering_benchmark/evidence/c4.1.1-p0a-test-execution-gate-resolution-20261223/P0A-TEST-EXECUTION-PROFILE.json`, SHA-256 `dfb4471743005befb8ebbd5c2bc2c60c3da1aecfd6e62150f5dcefd29c1dd622`.
- Governing skill: `/Users/clamchop/.codex/skills/bounded-test-execution/SKILL.md`, SHA-256 `1fca5c7fd947b147e854592bd91a3d8b38d4757e12ff458154d54315d0491967`.
- P0-A files are bound to five exact hashes in the controller and prior implementation report; no parser/test edits are in scope.

## Review questions

1. Verify profile, command, input-tree, interpreter/`-I -S -B` launcher flags, environment, and authorization binding; identify path races or unbounded inputs.
2. Review output capture, monotonic deadlines, cancellation, process-group identity, TERM/KILL escalation, direct-child reaping, and all inconclusive/error paths.
3. Review ACL inspection and evidence writes. Determine what the local controller can and cannot establish if it or a metadata operation hangs.
4. Assess the unsigned single-run authorization record: what operator workflow makes it trustworthy, and whether this candidate must fail closed until a separate authority artifact is provided.
5. Review exact test-count parsing and import/discovery restrictions.
6. Review the 19 pure and 8 integration qualification cases. Identify cases that need an independent external supervisor and cases that can be established by source review/static unit evidence without recursively requiring this candidate to test itself.
7. Do not infer descendant containment, deterministic end-to-end timing, or runtime qualification.

The controller itself cannot impose a hard deadline on blocking startup/preflight operations. A separate reviewed outer supervisor or explicit host-level bound is required if startup-time enforcement is a release criterion. The 8 real-child integration cases are not suitable to run until an applicable outer supervisor is independently reviewed and authorized. The 19 pure cases are source prepared but likewise were not executed in this assignment; the governing skill applies to any future test-run invocation.

## Proposed follow-on qualification run (not authorized here)

After review corrections, bind the final controller hash and one-run authorization to a new run ID, exact profile hash, exact five P0-A files, interpreter/environment identities, fixed test count, and fresh evidence path. Review and authorize separately:

- One fixed qualification-test invocation using an independently reviewed external supervisor, with an explicitly bounded synthetic child inventory for the integration cases.
- A distinct fixed controller invocation for the P0-A parser test profile, only after qualification results are accepted and a separate one-run operator authorization is issued.

The candidate's fixed P0-A child vector remains `/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/prototypes/simulated_broker_v1/.venv-p0/bin/python -B -m unittest discover -s tests -p test_request_parsing.py -v`. A future controller launcher should be fixed to the approved venv interpreter, `-I -S -B`, this controller source path, and the single fixed authorization-file option; no other arguments are allowed.

