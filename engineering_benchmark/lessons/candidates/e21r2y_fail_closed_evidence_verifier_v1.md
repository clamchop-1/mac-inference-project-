# Fail-closed evidence verifier — candidate lesson

Status: CANDIDATE. This supplements `e21r2y_apparmorfs_magic_link_v1`, which
covers AppArmorfs collection and kernel-managed policy links. It records host
evidence validation controls; it does not qualify Linux behavior or grant
execution authority.

## Reusable guidance

- Treat identity fields as required evidence. Reject absent, malformed,
  ambiguous, zero or inconsistent object identities; two missing values do
  not establish equality. Bind opened descriptor identities to the matching
  inventory root, and bind descendants to the expected filesystem identity.
  Compare the full identity tuple across observations so device or inode drift
  is detected. Child inodes are distinct objects and must not be equated with
  their parent inode.
- Reconcile the complete observation inventory. Require profile namespace
  roots and every ancestor directory, account for every profile record, link,
  policy export, and descendant under the export tree, and compare the derived
  associations with the reported records and loaded-profile list. A shared
  export is supportable only when each profile has an observed direct link to
  the same captured object. Never infer a child's identity from its parent.
- For bounded reads, distinguish bytes observed from bytes retained. Validate
  the read limit, observed count, retained count, retained prefix, and each
  available digest. When both bounded bytes and a retained prefix are present,
  verify that the prefix matches the beginning of the bounded content. Keep
  interrupted and truncated evidence explicitly incomplete and ineligible.
- Reproduce reviewer findings against the previous verifier before changing
  it. Review verifier logic independently of test results; fixtures can test
  fail-closed behavior but cannot establish target-kernel compatibility.
  Preserve every failed attempt and correction as evidence.

## Provenance, scope, and limits

This lesson was derived from independent AppArmorfs host-verifier review
iterations 1–5, the v4 collector's simulated filesystem suite, and v8
verifier qualification. The final v8 test suite passed 19 v4 regressions and
19 v8 cases together (attempt
`a40b5111-c3c0-4338-b5f5-df70b94f7b3e` recorded 36 cases before the final
device-drift addition; attempt `6c414409-307a-4db9-86fa-395a0f553698`
recorded the final 38). Independent review approved the verifier for static
and simulated host qualification only. Independent review also approved the
nonlaunching host preflight; neither result establishes Linux AppArmorfs
compatibility.

Exact implementation, review iterations, preflight identities, failures, and
authorization boundaries are recorded in
`runs/e21r2y/operational-base-v1/executor-compatibility-v2/apparmorfs_collector_v8/`.
This lesson remains unpromoted and must not be treated as policy or as an
authorization signal.


## Additional lesson: retain every failed identity observation

The v9 diagnostic successor work added structured observations at the AppArmor
policy-link gate, including syscall stage, descriptor/link metadata, fstatfs
ABI bytes, and successful before/after link identity. Independent review still
held iteration 6 because recursive directory and file traversal gates can
report only generic boundary/device/magic/identity status strings. A fail-closed
status alone is insufficient for diagnosing a rejected observation. At each
identity gate, retain the expected and observed values, the exact predicate,
and syscall return/errno when available before returning incomplete evidence.

Keep source-backed ABI facts separate from hypotheses about a particular
Ubuntu kernel. Upstream Linux v6.8 source supports the AppArmorfs magic-link
and statfs layout observations recorded in the v9 source note; it does not
establish equivalence to the patched guest kernel. When retained bytes do not
show which predicate failed, report that exact evidence gap and do not infer a
correction from plausible causes. Independent review must inspect the verifier,
collector failure paths, and exact packaged bytes; passing fixtures are not
acceptance or Linux compatibility evidence.

Provenance and limits: v9 independent review iterations 1-6; final disposition
HOLD; iteration 6 tests passed 24 collector, 15 verifier, and 19 unchanged v8
regressions; ISO primary/Joliet package audit passed. Actual guest kernel
compatibility remains unverified. This appended lesson remains CANDIDATE.


## Additional lesson: gate collection on durable evidence admission

The v10 macOS host integration tests show that r2 recognizes a one-way guest
gate only after the guest child is already running. The child can also continue
when raw spool creation fails after the gate. An incomplete lifecycle result
does not prove that collection never executed. A safe protocol needs a durable
host spool acknowledgment before the guest is permitted to invoke the collector.
Terminal presentation is separate from persistence: captured raw bytes must be
written and synchronized before presentation, and presentation failure must not
discard the durable prefix. Because qualified r2 was preserved unchanged, this
protocol gap remains a package qualification blocker. No VM was used to reach
this conclusion.

Provenance: AppArmorfs v10 host subprocess/PTY integration tests and independent
review. This lesson remains CANDIDATE and does not approve capture admission.
