# P0-A controller targeted finding disposition

Status: correction candidate; no qualification tests were executed.

## Review provenance

The operator reports a static Qwen4 review through Qwen Code 0.31.0 using a local Ollama/MLX runtime. The standalone original review transcript was not found in the inspected workspace. Finding labels and provenance are therefore recorded as operator-supplied; each disposition below is based on this session's source inspection. No organizational independence is claimed. The prior Qwen4 evaluation record is preserved at `engineering_benchmark/evidence/c4.1.1-p0-reconciliation-20261223/QWEN4-EVALUATION-RECORD.json`; it does not contain the controller review transcript.

## Findings

| ID | Disposition | Source-based result and action | Residual status |
|---|---|---|---|
| CRITICAL-01 | CONFIRMED DEFECT | `_validate_env` previously compared the supplied environment with a freshly built environment, making the check tautological. It now independently requires the exact `CHILD_FIXED_ENV` key/value set plus `HOME` and `TMPDIR` bound to the run evidence directory. The actual child mapping is also built from this fixed set. | Source correction proposed; pure test added; unexecuted. Reassessed below the reported critical severity because the actual mapping was already explicitly constructed, but the old check provided no independent verification. |
| HIGH-02 | DOCUMENTED LIMITATION | `STARTUP_LIMIT` is checked using elapsed-time observations in controller flow; the controller does not independently enforce a hard startup deadline against a blocking operation. | Operator accepts this limitation for the fixed synthetic scope. This does not waive the skill's separate external-supervision requirement. No watchdog added. |
| HIGH-03 | CONFIRMED TEST COVERAGE GAP; core read technique is sound | The child reader requests remaining capacity plus one byte. That is sufficient to detect at least one overflow byte, including at the exact cap. Capture status distinguishes overflow/truncation from incomplete output and EOF-complete output. | Added pure helper cases for below-cap, exact-cap, cap-plus-one, crossing chunks, and non-EOF timeout state. Unexecuted; no claim of runtime correctness. |
| MEDIUM-04 | CONFIRMED TEST COVERAGE GAP | A 33-count `OK (skipped=N)` result must not count as complete. Classification now returns `TESTS_SKIPPED`; expected failures receive their own rejection classification. Unexpected successes remain nonzero `TEST_FAILED`; incomplete summaries remain inconclusive. | Added deterministic output-classifier cases; unexecuted. |
| MEDIUM-05 | CONFIRMED TEST COVERAGE GAP | Two real-child timeout integration tests accepted either `TIMED_OUT` or `INCONCLUSIVE` despite asserting verified cleanup. | They now require `TIMED_OUT` when the child is reaped and required process-group signaling is verified. Separate ambiguous-cleanup tests still require `INCONCLUSIVE`. Integration cases were not executed. |
| LOW-06 | CONFIRMED TEST COVERAGE GAP | Existing interpreter mismatch test passed a `Path`, but the tested boundary was the pinned interpreter file hash. | Existing hash mismatch test retained; an additional fixture test targets venv/base interpreter binding and expects `VENV_BINDING`. Unexecuted. |
| LOW-07 | EXPECTED BEHAVIOR | `_claim_evidence_dir` resolves the required run parent and fails if it is absent; it does not create the parent implicitly. | Added a pure temporary-fixture assertion that missing runtime parent fails and remains absent. Unexecuted. |
| Documentation count | CONFIRMED STALE HISTORICAL COUNT | The earlier implementation report stated 29 controller tests (21 pure/eight integration); that was the pre-correction inventory. The current source has 41 methods: 33 in the pure qualification class and eight in the supervised integration class. One integration-class method uses a fake child interface and launches no process; it remains in that class/integration inventory for conservative selection. | Prior report remains unmodified. This successor inventory reports current counts and exact method names. |

## Execution decision

The `bounded-test-execution` skill requires an applicable reviewed external watchdog before a fixed offline test run and says not to launch the inner runner alone if that controller is missing or mismatched. The candidate under correction is not reviewed or qualified and cannot supervise its own qualification. The v24 watchdog is bound to a different interpreter, package, test inventory, and evidence procedure. No applicable approved controller was found. Therefore neither the 33 pure methods nor any integration case was executed.

The pure class is source-inspected as containing no real child invocation; its one `main()` call supplies unsupported arguments and is expected to return at argument validation. This fact does not exempt execution from the policy.

## Severity reassessment

CRITICAL-01's reported severity is not supported by the observed consequences: the child environment was already constructed from an explicit mapping. The tautological validation nevertheless removed the claimed independent check and is corrected. HIGH-02 remains a disclosed limit, not a waived policy gate. No test result is inferred from static inspection.
