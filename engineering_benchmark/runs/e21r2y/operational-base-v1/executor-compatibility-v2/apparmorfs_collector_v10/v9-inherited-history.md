# v9 test and review history

This chronology preserves attempts made while v9 was under construction.
Final durable attempts use `engineering_benchmark/runner/test_evidence_v1.py`.

1. Initial v9 collector fixture run: 15 tests passed. It did not yet include a
   top-level incomplete-report diagnostic-retention case.
2. Initial v9 diagnostic verifier run: 4 tests passed. Independent review
   iteration 1 then held the package: predicates were trusted rather than
   recomputed from raw `f_type`, and the link-change failure had no structured
   diagnostic.
3. After first corrections, collector fixtures passed 15 tests. The first
   forged-diagnostic test set exposed inconsistent fixture bytes and predicate
   expectations; one run reported 3 failures and 2 errors. A later run reported
   1 error in the big-endian fixture. These were test-fixture defects; they
   were corrected to use byte-order-consistent `f_type` bytes and values.
4. Corrected direct runs passed: collector 16/16, verifier 9/9, and unchanged
   v8 host verifier regressions 19/19. Scope is simulated filesystem and
   serialized evidence only.
5. First attempt to invoke the project test evidence wrapper failed four times
   before test start with `ModuleNotFoundError: No module named 'runner'`.
   The wrapper had been run without `PYTHONPATH=engineering_benchmark`; no
   runner attempt directories were created. The invocation was corrected.
6. Final durable runner attempts all exited 0:
   - collector: `a7c63671-488e-420a-a3ef-de0a6bd03c44` (16 tests)
   - v9 verifier: `82d9f3ef-a841-4c66-9e0d-d5a731b4456f` (9 tests)
   - v8 regressions: `49c1d197-87e3-4c1c-aa98-dadac480ca6c` (19 tests)
   - ISO package audit: `96c1d158-9fe4-405e-ad86-5983c475a169` (pass)
7. `hdiutil verify` reported that the generated ISO had no embedded checksum;
   the independent package audit instead compared both ISO9660 and Joliet
   members byte-for-byte against the staged manifest. One rebuild attempt
   correctly refused to overwrite the previous candidate ISO and was retried
   after removing only that newly generated v9 candidate image.
8. Independent review iteration 2 held v9 because the host verifier rejected
   the collector's incomplete records for non-symlink policy entries,
   malformed/mismatched magic-link targets, and failed `openat`, and because
   null opened `fstatfs` evidence was not tied to a syscall error record.
   Corrections added observed predicates, openat errno binding, and strict
   attempted/return/errno reconciliation. New positive collector-to-verifier
   cases cover those failures; new negative cases reject missing and
   contradictory `fstatfs` error records.
9. Final candidate package rerun via the project evidence wrapper passed:
   - collector: `d3c83a00-8aec-4012-833b-b23cd91349de` (20 tests)
   - v9 verifier: `fe12a1b0-5132-44cc-8946-4b46825b8335` (12 tests)
   - unchanged v8 regressions: `ba9e058c-479d-47d3-a4a1-cfc93f1a7cfb` (19 tests)
   - v9 ISO media audit: `c772adf6-13a8-4e75-8e5f-b45a69d60c7b` (pass)
   These are simulated filesystem/evidence tests and a file-content package
   audit; they are not actual Linux ARM64 compatibility evidence.

No attempt constitutes actual Linux ARM64 compatibility evidence.

## Iterations 4–6 diagnostic retention follow-up

10. Iteration 4 package: ISO
    `apparmor-baseline-v9-iteration4.iso`, SHA-256
    `39f9ab71c60dbe7590c336321398889a5ef2bd38e116a433f8525ab1eee4cd1e`.
    Independent review held for early root-observation errors escaping without
    diagnostics, missing successful final policy-link observations, and lack
    of injected-failure coverage for the newly added error paths.
11. An initial wrapped collector attempt failed because the command used the
    repository root as cwd while importing a package-relative test module. A
    second correctly rooted attempt found that the root `collector.py` copy
    was stale relative to the staged media source. Both attempts are retained
    (`727517fc-30fc-40a3-af53-65304f399c06`,
    `1f4078bb-3ada-4274-ade1-8d463d6bb232`, and
    `a3295544-ccc3-46c8-81df-f62b95aacc27`); the source copy was synchronized
    and subsequent tests used the project runner from `engineering_benchmark`.
12. Iteration 5 added retained root open/fstat/mount/path failure records,
    successful link before/after identity, verifier reconciliation of those
    link observations, and injected-failure tests. Final retained attempts:
    collector `891dbe30-6148-46ae-9d32-b38b9c931941` (24), verifier
    `79da5d43-0e4b-4f73-9081-8eaad50e3545` (15), v8 regression
    `f9ca09e2-edf5-45a1-bed6-b4a696ecbea0` (19), package audit
    `9500593d-69f5-48cc-95a0-a135c54940e0` (pass). Review iteration 5 held on
    unwrapped mount-ID observations and a repeated unguarded root descriptor
    path lookup.
13. Iteration 6 wraps root, parent and opened-policy mount-ID observations,
    distinguishes observation attempts from failed syscall returns, and reuses
    the root path already captured. Injected tests cover mount-ID failures.
    Retained attempts: collector `3bea4f3e-7fcc-49ea-b1e9-0c3f78521014`
    (24), verifier `2cde15fb-2946-4817-b28e-d5f80935dcda` (15), v8 regression
    `343a8b0f-5b46-4e79-b58e-19125d22e4ce` (19), package audit
    `0c001362-c20e-4c83-829e-818f869113ed` (pass). Exact ISO
    `apparmor-baseline-v9-iteration6.iso`; independent disposition pending.
    All cases are simulated; no attempt establishes Linux ARM64 compatibility.
