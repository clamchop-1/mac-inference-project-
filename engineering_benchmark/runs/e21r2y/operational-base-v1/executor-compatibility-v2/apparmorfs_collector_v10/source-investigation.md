# AppArmorfs v9 identity failure investigation

Status: the exact failed subpredicate in the 2026-12-12 capture is INCONCLUSIVE.
The retained session has no `raw.bin`, serial block, decoded artifact or
guest-shutdown marker. Its `lifecycle-result.json` records `armed=false`,
`received=0`, empty-stream SHA-256, `NO_BOUNDARY`, process exit 0, process
cleanup `EMPTY`, and 154.707 seconds elapsed. The operator-supplied console
report and pasted envelope hashes were not reproduced from durable evidence.
No credentials were retained or requested.

The v4 collector raises `OPENED_POLICY_OBJECT_IDENTITY_MISMATCH` when any of
these predicates fails: opened object is a directory; `/proc/self/fd` path
matches `apparmorfs:[inode]`; rendered inode equals `fstat().st_ino`; and
`fstatfs` magic equals `AAFS_MAGIC`. The capture record does not preserve the
values for any of those predicates, so it cannot identify which one failed.
There is no evidence to select an ABI defect, inode relation defect, or
filesystem-object mix-up as the cause.

The upstream Linux v6.8 AppArmor source implements `aafs_show_path()` by
rendering `d_inode(dentry)->i_ino`, installs `simple_statfs`, and initializes
the filesystem with `AAFS_MAGIC`. The upstream v6.8 UAPI generic statfs header
places `f_type` first and uses `__kernel_long_t` on 64-bit platforms; the
collector's first native 8-byte decode is consistent with that LP64 layout
when running little-endian AArch64. The magic constant is
`0x5a3c69f0`. These source facts do not establish the exact Ubuntu kernel
patch set or prove the failed runtime values.

The v9 successor keeps all original identity checks fail-closed and records
the parent, magic-link, opened descriptor, `fstatfs` raw leading bytes,
decoded `f_type`, architecture, Python/C widths, byte order, syscall result,
errno, and derived predicate outcomes before returning INCOMPLETE.
The v9 host verifier derives predicates from these observations and rejects
contradictions. It does not make v9 Linux-compatible or host-qualified.

The unexpected guest-side Python message containing `/Users/clamchop` is not
present in the retained bytes because there are no retained guest bytes. The
v4 media source and retained lifecycle record do not establish its origin.
No cause is inferred.

References reviewed (official upstream sources; not downloaded or executed):

- https://github.com/torvalds/linux/blob/v6.8/security/apparmor/apparmorfs.c
- https://github.com/torvalds/linux/blob/v6.8/include/uapi/asm-generic/statfs.h
- https://github.com/torvalds/linux/blob/v6.8/include/uapi/linux/magic.h
