# AppArmorfs v10 test and review history

The v9 iteration 6 ISO remains byte-for-byte preserved at
`v9-iteration6-preserved.iso`; SHA-256
`41d1faa0be834f3ea7690cf33c2ebdc031bb248dfd18502260f91b70ca679968`.
No v10 ISO was built because host admission did not prevent an unarmed child
from executing.

## Reproduced v9 findings and implementation

The original directory drift case reproduced as an unstructured
`DIRECTORY_IDENTITY_CHANGED`; v10 now emits a structured `directory_identity_changed`
record and verifies it. Structured diagnostics now cover directory fstat/mount
identity/boundary/device/magic/listing, entry lstat/open/fstat/identity/readlink,
file open/fstat/descriptor/mount/device/magic/read/interruption/limit/final
fstat/drift, and securityfs entry lstat/open/fstat/identity. Each diagnostic
includes bounded operation, predicate, expected/observed fields, path
disposition, byte counts, and explicit unavailable-field disposition.

Verifier review found that identity values were not bound to the predicate and
that file drift was not accepted. v10 now derives compared values for entry
device/inode, mount id, filesystem device/magic, directory stability, and file
descriptor stability from retained identity records. A new file-drift test
injects a changed final fstat, then validates the actual collector diagnostic.
Missing initial directory descriptor identity is recorded as explicit null
device/inode fields. Incomplete evidence is never qualification eligible.

## Test attempts

All durable test attempts use `engineering_benchmark/runner/test_evidence_v1.py`.
Failed attempts remain in the shared immutable evidence root with stdout/stderr
hashes. Initial wrapper invocations without `PYTHONPATH=engineering_benchmark`
failed before the runner started (`ModuleNotFoundError: runner`); they created
no runner evidence attempt. The next imports failed because package-relative
test imports were invoked as top-level modules; v10 tests gained a fallback
import and passed.

Final attempts on the current source snapshot:

- Collector: `6ad1caa1-a4f5-4f08-9351-014e304eb911`, exit 0, 25 tests.
- Verifier: `2c05b354-920f-47ce-b5c1-96ab8f082dee`, exit 0, 19 tests.
- Admission and host spool integration: `7171661d-1f04-4a19-8a2b-63036819d022`,
  exit 0, 3 tests.
- Serialization fallback: `11941beb-be76-41a5-aa9c-2c4be2ceed9d`, exit 0, 2 tests.
- Immutable v8 and v9 historical regressions: `6bacaeac-f1bd-4ed4-a8fb-1a10c5500ea6`,
  exit 0, 58 tests (19 v8, 24 v9 collector, 15 v9 verifier).

Earlier failures and corrected attempts include:

- `6bfe061e-c429-41af-98d4-14edb20e15ce` and
  `f40ab9a8-0bf2-4eba-afa5-29ac549914c9`: package-relative test imports failed.
- `c26e9060-a73f-4089-97b5-5ae402076b96`,
  `0555d24f-4a8c-4038-aa76-27466640aa99`,
  `0c54a578-2156-4d7e-88f8-40c7ed068673`,
  `45a0419d-dfab-4861-88bd-079d17999e07`, and
  `855e5e6f-43ce-46ee-824f-86a281d719c4`: verifier regression failures while
  direct traversal validation, digest checks, predicate binding, and file
  descriptor drift coverage were being added.
- `430a017c-b166-4962-a257-940a269a128e` and
  `4fac29aa-3e56-4292-80d5-3d3b7d7fcaf2`: v9 legacy test imports failed in the
  wrapper; the v10 historical regression loader then passed the unchanged v8/v9
  source suites.
- `41a28350-7b60-4b76-ba9d-b7fa421f25d1` and
  `3589b953-349f-401b-af2f-c4329115b609`: historical-loader path/package setup
  errors, corrected before the successful 58-test attempt.

## Admission and evidence retention finding

The three macOS host subprocess/PTY tests exercise the actual r2 launcher and
transport without a VM. `test_missing_gate_does_not_prevent_local_child_collection`
and `test_gate_without_durable_spool_ack_still_allows_child_collection` show
that the child writes its execution marker when no gate is received, and also
when raw spool creation fails after the gate. Lifecycle result is incomplete,
but collection was already executed. The third test proves raw bytes written
to `raw.bin` survive a terminal presentation exception. This disproves reliable
admission for unarmed capture. r2 was left unchanged as required.

Simulated Linux filesystem fixtures and the ABI-aware verifier tests do not
establish actual Linux ARM64 compatibility. No VM or guest was used.

## Recursive identity gate coverage expansion

Added table-driven injected failures for recursive directory gates
`directory_fstat_before`, mount-id observation/boundary, device and magic
checks, listing, entry lstat/open/fstat/identity/readlink, and after-fstat.
Added file gates for reported-size bound, open/fstat, entry-to-descriptor
identity, filesystem device, mount-id observation/boundary, magic observation/
mismatch, interrupted/error reads, bounded reads, and final fstat. Each emitted
diagnostic is passed through the v10 host validator. The separate file-drift
test covers before/after descriptor changes. Final expanded collector attempt:
`466a3be4-b0dd-4205-bc70-8fc902006259`, exit 0, 27 tests. The immediately
preceding attempts `eb42614d-7261-470f-8026-94095760c383` and
`9a664500-17a2-4715-8ec2-e0e24e1f5a16` failed on a bounded-read fixture whose
reported size exceeded the patched test limit; the fixture was corrected to
model a pseudo-file whose reported size understates bytes read.

Following independent QA's final matrix review, added the remaining generic
`directory_entry_operation` exception path using an injected descriptor close
failure. The corrected matrix again passed 27 tests, exit 0, in attempt
`02d9c45f-6ad1-49a5-b309-a230a1add729`.

Staged media member digests were separately verified by
`f57af4b0-0599-42fc-bc60-0b0d5efda415` (3 tests, exit 0). This checks source
media files only; no v10 ISO was built or qualified.

Independent QA reviewed the final matrix test hash
`7fb40cb0deeb8e46e77de2fc60f93d896c8a479da1279168ec61fb1a1ce664e2` and
confirmed the added close-failure path closes the final matrix coverage gap.
Diagnostic/verifier implementation and regression coverage remain approved;
host package qualification remains HOLD for the unchanged r2 admission flaw.
