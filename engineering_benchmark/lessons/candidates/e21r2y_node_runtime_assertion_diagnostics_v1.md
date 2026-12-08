# Node runtime acceptance assertions must preserve operands and evidence

**Status:** CANDIDATE; not approved policy.

## Attempt 06 failure signature

Attempt 06's guest summary reported all 12 recorded command checks passing, including the `runtime_identity` command, while the finalizer returned 25 with `critical_fail=1` and `qualification_fail=0`. Inspection of the exact deployed qualification script showed two exit-25 branches: a nonzero `runtime_identity` command status and the subsequent assertion:

```bash
[[ "$installed_digest" == "$archive_digest" ]] || { critical_fail=1; exit 25; }
```

Given the operator-reported successful runtime-identity command, the digest equality assertion is the reachable failure gate. The accepted archive's Node member hashes to `ebaf02f4cae1bc12b64920702fb2eb6691d96345438f4732505d6c0105c52580` under static host extraction. The operator also reported that the installed and archive digests match, but did not supply the operands; this conflicts with the comparison's false result. The comparison failure is established by control flow, while the operand-level cause is unresolved. Do not infer binary corruption or override the integrity gate without the values.

The reported `npm=root:root:777` is the symlink inode's conventional Linux mode. In v6, the group/world-writable scan applied only to regular files and directories; link inventory and ownership were checked separately. The 0777 value alone is not evidence that the resolved npm JavaScript target or parent directory is writable.

## Prevention and regression practice

- Validate each digest field as exactly 64 hexadecimal characters; preserve and check both archive-extraction and hash-command pipeline statuses.
- Compare validated digest fields exactly, and record assertion name, expected value, actual value, and reason on both failure and success paths. Keep command stdout, stderr, and exit status separately.
- Treat command success and internal acceptance assertions as separate evidence. A passing command row does not prove a later comparison passed.
- Audit call graph and exit codes: identify every branch sharing an exit status, then use surrounding recorded checks to determine the reachable branch.
- Inspect symlink inode type/mode/owner separately from resolved target owner/mode and parent-directory protection. Validate exact relative link text, exact in-prefix resolution, root ownership, no group/world writes on targets and parents, and inability of the agent to create or replace a link.
- Preserve exact version output except its terminal newline; do not strip spaces or extra lines before comparing. Assert the intended account and numeric UID directly.
- Exercise both success and failure paths using actual archive extraction and hash commands, malformed/missing digest fields, failed pipelines, version whitespace, and representative symlink/target fixtures. Static source assertions alone do not validate finalizer behavior.

## Why earlier tests missed this gate

The prior 10-test Attempt-06 host suite reproduced the npm configuration defect, validated runtime chmod normalization on regular files, and checked simplified ownership/mode predicates. It did not execute the final archive-versus-installed digest assertion with both matching and mismatching values, inspect its expected/actual reporting, model Linux symlink inode versus target behavior, exercise UID/version output comparisons, or run the full guest script control flow. Therefore it could not detect an unrecorded failure at the final digest comparison.

Attempt-07 host regressions passed 18/18. They exercised the shared assertion/digest helper, actual tar extraction and hashing of the accepted Node archive member, pipeline failure reporting, matching/mismatching/malformed digests, trailing-space and extra-line versions, symlink target resolution/replacement fixtures, the existing bundled npm offline lifecycle tests, and the preflight process-scan self-match rule. They ran on macOS and do not establish Linux guest behavior. macOS applies its umask to symlink lstat mode; Attempt-07 separately checks expected Linux 0777 link mode in the Ubuntu guest.

Attempt-07 retains the exact digest equality gate and adds operand diagnostics. It is a prepared continuation of Attempt 06; its offline lifecycle, unprivileged execution, and write-protection checks still require guest validation. This candidate does not approve a Node-enabled base, restricted executor, Qwen, inference, or production platform.
