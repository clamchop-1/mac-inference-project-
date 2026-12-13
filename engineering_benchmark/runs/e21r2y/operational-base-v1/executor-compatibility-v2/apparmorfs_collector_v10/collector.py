"""Read-only AppArmor inventory with constrained apparmorfs magic-link access.

The sole followed link is securityfs/apparmor/policy.  Its kernel-managed
target is accepted only when the opened descriptor reports the apparmorfs
path format and matching dynamically observed inode. Descendants are walked
relative to directory descriptors and never follow symlinks.
"""
import base64
import ctypes
import hashlib
import json
import os
import posixpath
import re
import stat
import sys

MAX_ENTRIES = 4096
MAX_TRAVERSAL_DIAGNOSTICS = 4096
MAX_DEPTH = 16
MAX_FILE = 8 * 1024 * 1024
MAX_RAW_TOTAL = 6 * 1024 * 1024
SMALL_METADATA_MAX = 65536
AAFS_MAGIC_LINK = re.compile(r"^apparmorfs:\[([0-9]+)\]$")
SECURITYFS_MAGIC = 0x73636673
AAFS_MAGIC = 0x5A3C69F0
EXPECTED_APPARMOR_DIR = "/sys/kernel/security/apparmor"


class Incomplete(Exception):
    def __init__(self, message, diagnostic=None):
        super().__init__(message)
        self.diagnostic = diagnostic


def identity_operation_failure(stage, operation, exc, diagnostic):
    syscall_attempted = isinstance(exc, OSError)
    diagnostic.update(schema="apparmorfs-identity-diagnostic-v1", gate="identity_operation_failure",
        stage=stage, operation=operation,
        operation_result={"attempted": True, "syscall_attempted": syscall_attempted,
                          "return_value": -1 if syscall_attempted else None,
                          "errno": getattr(exc, "errno", None) if syscall_attempted else None,
                          "error_type": type(exc).__name__,
                          "cause_diagnostic": getattr(exc, "diagnostic", None)},
        predicates={"operation_succeeded": False}, failed_predicate=["operation_succeeded"])
    return Incomplete("IDENTITY_OBSERVATION_FAILED:" + stage, diagnostic)


def rawdata_associations(policy_rows):
    """Map profile raw_data links only when their normalized target is a captured export."""
    files = {row.get("path"): row for row in policy_rows if row.get("kind") == "file"}
    by_path = {row.get("path"): row for row in policy_rows}
    result = []
    seen_profile_dirs = set()
    linked_profile_dirs = set()
    for row in policy_rows:
        if row.get("kind") == "file" and row.get("name") == "name" and row.get("path", "").startswith("policy/profiles/"):
            profile_dir = posixpath.dirname(row["path"])
            seen_profile_dirs.add(profile_dir)
        if row.get("kind") != "symlink" or row.get("name") != "raw_data":
            continue
        parent = posixpath.dirname(row["path"])
        if parent.startswith("policy/profiles/"):
            linked_profile_dirs.add(parent)
        target = row.get("link_target", "")
        normalized = posixpath.normpath(posixpath.join(parent, target)) if target and not target.startswith("/") else ""
        target_row = files.get(normalized)
        name_row = by_path.get(posixpath.join(parent, "name"))
        logical = None
        if name_row and name_row.get("status") == "CAPTURED" and name_row.get("content_b64"):
            try:
                logical = _decode_identity(name_row["content_b64"])
            except (ValueError, UnicodeDecodeError):
                logical = None
        export_parts = normalized.split("/")
        export_dir = posixpath.dirname(normalized)
        export_dir_row = by_path.get(export_dir)
        export_bytes = None
        if target_row and target_row.get("raw_data_b64"):
            try:
                export_bytes = base64.b64decode(target_row["raw_data_b64"], validate=True)
            except ValueError:
                export_bytes = None
        raw_root = by_path.get("policy/raw_data")
        canonical_target = posixpath.relpath(normalized, parent) if normalized else ""
        verified_export = (target == canonical_target and raw_root is not None and raw_root.get("kind") == "dir" and
                           len(export_parts) == 4 and export_parts[0:2] == ["policy", "raw_data"] and
                           export_parts[3] == "raw_data" and export_dir_row is not None and
                           export_dir_row.get("kind") == "dir" and target_row is not None and
                           target_row.get("status") == "CAPTURED" and export_bytes is not None and
                           sha(export_bytes) == target_row.get("sha256"))
        if (parent.startswith("policy/profiles/") and logical and
                normalized.startswith("policy/raw_data/") and verified_export):
            result.append({"profile_path": parent, "logical_profile": logical,
                           "export_path": normalized, "export_sha256": target_row.get("sha256"),
                           "status": "VERIFIED_EXPORT_LINK"})
        else:
            result.append({"profile_path": parent, "logical_profile": logical,
                           "link_target": target, "normalized_target": normalized,
                           "status": "UNRESOLVED_EXPORT_LINK"})
    for profile_dir in sorted(seen_profile_dirs - linked_profile_dirs):
        name_row = by_path.get(posixpath.join(profile_dir, "name"))
        logical = None
        if name_row and name_row.get("status") == "CAPTURED" and name_row.get("content_b64"):
            try:
                logical = _decode_identity(name_row["content_b64"])
            except (ValueError, UnicodeDecodeError):
                pass
        result.append({"profile_path": profile_dir, "logical_profile": logical,
                       "status": "NO_RAW_DATA_LINK"})
    grouped = {}
    for association in result:
        logical = association.get("logical_profile")
        if logical:
            grouped.setdefault(logical, []).append(association)
    for associations in grouped.values():
        if len(associations) > 1:
            for association in associations:
                association["status"] = "AMBIGUOUS_PROFILE_ASSOCIATION"
    return result


def _decode_identity(encoded):
    value = base64.b64decode(encoded, validate=True).decode("utf-8")
    if value.endswith("\n"):
        value = value[:-1]
    if not value or "\n" in value or "\r" in value:
        raise ValueError("invalid logical profile identity")
    return value


def reconcile_profile_associations(profile_bytes, associations):
    """Require exact coverage of the securityfs loaded-profile list."""
    text = profile_bytes.decode("utf-8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or any(not line or "\r" in line for line in lines):
        raise Incomplete("EMPTY_OR_MALFORMED_LOADED_PROFILE_LIST")
    if len(lines) != len(set(lines)):
        raise Incomplete("DUPLICATE_LOADED_PROFILE_NAMES")
    parsed = []
    for line in lines:
        match = re.fullmatch(r"(.+) \(([^()]*)\)", line)
        logical, mode = (match.group(1), match.group(2)) if match else (line, None)
        if not logical or (mode is not None and not mode):
            raise Incomplete("MALFORMED_LOADED_PROFILE_LINE")
        parsed.append({"line": line, "logical_profile": logical, "mode": mode})
    logical_names = [item["logical_profile"] for item in parsed]
    if len(logical_names) != len(set(logical_names)):
        raise Incomplete("DUPLICATE_LOGICAL_PROFILE_MODES")
    mapped = [item.get("logical_profile") for item in associations
              if item.get("status") == "VERIFIED_EXPORT_LINK" and item.get("logical_profile")]
    if len(mapped) != len(set(mapped)):
        raise Incomplete("DUPLICATE_PROFILE_ASSOCIATION")
    expected, observed = set(logical_names), set(mapped)
    return {"loaded_profiles": parsed, "loaded_profile_lines": lines,
            "loaded_count": len(lines), "associated_count": len(mapped),
            "missing_associations": sorted(expected - observed),
            "unlisted_associations": sorted(observed - expected),
            "complete": expected == observed and len(mapped) == len(lines)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fd_path(fd):
    return os.readlink(f"/proc/self/fd/{fd}")


def mount_type_for_fd(fd):
    """Resolve fd mount ID through procfs mountinfo, without path traversal."""
    info = open(f"/proc/self/fdinfo/{fd}", encoding="ascii").read()
    match = re.search(r"^mnt_id:\s*(\d+)$", info, re.MULTILINE)
    if not match:
        raise Incomplete("MOUNT_ID_UNAVAILABLE")
    mount_id = match.group(1)
    with open("/proc/self/mountinfo", encoding="utf-8") as stream:
        for line in stream:
            fields = line.rstrip("\n").split()
            if fields and fields[0] == mount_id:
                sep = fields.index("-")
                return fields[sep + 1], fields[4]
    raise Incomplete("MOUNT_ID_NOT_IN_MOUNTINFO")


def mount_id_for_fd(fd):
    info = open(f"/proc/self/fdinfo/{fd}", encoding="ascii").read()
    match = re.search(r"^mnt_id:\s*(\d+)$", info, re.MULTILINE)
    if not match:
        raise Incomplete("MOUNT_ID_UNAVAILABLE")
    return int(match.group(1))


def fstatfs_observation(fd):
    observation = {
        "fd": int(fd), "syscall": "fstatfs", "architecture": os.uname().machine,
        "platform": sys.platform, "python_pointer_bits": ctypes.sizeof(ctypes.c_void_p) * 8,
        "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8, "byteorder": sys.byteorder,
        "buffer_bytes": 256,
    }
    if ctypes.sizeof(ctypes.c_long) != 8:
        observation.update(return_value=None, errno=None, failed_predicate="c_long_bits == 64")
        raise Incomplete("UNSUPPORTED_LINUX_WORD_SIZE", observation)
    libc = ctypes.CDLL(None, use_errno=True)
    call = libc.fstatfs
    call.argtypes = (ctypes.c_int, ctypes.c_void_p)
    call.restype = ctypes.c_int
    result = ctypes.create_string_buffer(256)
    rc = call(fd, ctypes.byref(result))
    observation["return_value"] = int(rc)
    if rc != 0:
        error = ctypes.get_errno()
        observation.update(errno=int(error), error_text=os.strerror(error), failed_predicate="fstatfs_return == 0")
        raise OSError(error, os.strerror(error))
    raw_type = result.raw[:ctypes.sizeof(ctypes.c_long)]
    signed_type = int.from_bytes(raw_type, byteorder=sys.byteorder, signed=True)
    observation.update(errno=0, struct_f_type_offset=0, struct_f_type_width=ctypes.sizeof(ctypes.c_long),
                       struct_f_type_raw_hex=raw_type.hex(), struct_f_type_signed=signed_type,
                       fs_magic=signed_type & 0xFFFFFFFF)
    return observation


def filesystem_magic_for_fd(fd):
    return fstatfs_observation(fd)["fs_magic"]


def open_policy_from_parent(parent_fd):
    """Follow only the named policy magic link from a verified parent fd."""
    diag = {"schema": "apparmorfs-identity-diagnostic-v1", "gate": "open_policy_from_parent",
            "architecture": os.uname().machine, "platform": sys.platform,
            "python_pointer_bits": ctypes.sizeof(ctypes.c_void_p) * 8,
            "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8, "byteorder": sys.byteorder,
            "expected": {"parent_mount_type": "securityfs", "parent_mountpoint": "/sys/kernel/security",
                         "parent_fs_magic": SECURITYFS_MAGIC, "parent_path": EXPECTED_APPARMOR_DIR,
                         "link_type": "symlink", "link_target_pattern": AAFS_MAGIC_LINK.pattern,
                         "opened_type": "directory", "opened_path_pattern": AAFS_MAGIC_LINK.pattern,
                         "opened_fs_magic": AAFS_MAGIC},
            "parent_fd": int(parent_fd)}
    try:
        parent_st = os.fstat(parent_fd)
    except OSError as exc:
        raise identity_operation_failure("parent_fstat", "fstat", exc, diag) from exc
    diag["parent_descriptor"] = {"device": int(parent_st.st_dev), "inode": int(parent_st.st_ino),
                                 "mode": int(parent_st.st_mode)}
    try:
        parent_path = fd_path(parent_fd)
    except Exception as exc:
        raise identity_operation_failure("parent_fd_path", "proc_fd_readlink", exc, diag) from exc
    diag["parent_descriptor"]["path"] = parent_path
    try:
        parent_fs, parent_mount = mount_type_for_fd(parent_fd)
    except Exception as exc:
        raise identity_operation_failure("parent_mount_identity", "proc_mount_observation", exc, diag) from exc
    diag["parent_descriptor"].update(mount_type=parent_fs, mountpoint=parent_mount)
    try:
        diag["parent_fstatfs"] = fstatfs_observation(parent_fd)
    except (OSError, Incomplete) as exc:
        attempted = isinstance(exc, OSError)
        diag["parent_fstatfs_error"] = {"syscall": "fstatfs", "syscall_attempted": attempted,
            "return_value": -1 if attempted else None, "type": type(exc).__name__,
            "errno": getattr(exc, "errno", None), "diagnostic": getattr(exc, "diagnostic", None)}
    parent_predicates = {"mount_type": parent_fs == "securityfs",
                         "mountpoint": parent_mount == "/sys/kernel/security",
                         "fs_magic": diag.get("parent_fstatfs", {}).get("fs_magic") == SECURITYFS_MAGIC,
                         "path": parent_path == EXPECTED_APPARMOR_DIR}
    diag["predicates"] = parent_predicates
    if not all(parent_predicates.values()):
        diag["failed_predicate"] = [key for key, ok in parent_predicates.items() if not ok]
        raise Incomplete("APPARMOR_PARENT_FILESYSTEM_MISMATCH", diag)
    try:
        link_st = os.stat("policy", dir_fd=parent_fd, follow_symlinks=False)
    except OSError as exc:
        diag["parent_descriptor"] = {"device": int(parent_st.st_dev), "inode": int(parent_st.st_ino),
            "mode": int(parent_st.st_mode), "path": parent_path, "mount_type": parent_fs,
            "mountpoint": parent_mount, "fstatfs": diag.get("parent_fstatfs")}
        raise identity_operation_failure("policy_lstat", "newfstatat", exc, diag) from exc
    diag["link_lstat"] = {"device": int(link_st.st_dev), "inode": int(link_st.st_ino),
                          "mode": int(link_st.st_mode), "is_symlink": stat.S_ISLNK(link_st.st_mode)}
    if not stat.S_ISLNK(link_st.st_mode):
        diag["predicates"] = {"link_is_symlink": False}
        diag["failed_predicate"] = ["link_is_symlink"]
        raise Incomplete("EXPECTED_POLICY_MAGIC_LINK_MISSING", diag)
    try:
        target = os.readlink("policy", dir_fd=parent_fd)
    except OSError as exc:
        diag["link_lstat"]["device"] = int(link_st.st_dev)
        diag["link_lstat"]["inode"] = int(link_st.st_ino)
        diag["link_lstat"]["mode"] = int(link_st.st_mode)
        raise identity_operation_failure("policy_readlink", "readlinkat", exc, diag) from exc
    diag["link_target"] = target
    link_match = AAFS_MAGIC_LINK.fullmatch(target)
    diag["link_target_inode"] = int(link_match.group(1)) if link_match else None
    diag["link_target_inode_matches_lstat"] = bool(link_match and int(link_match.group(1)) == link_st.st_ino)
    if not link_match or not diag["link_target_inode_matches_lstat"]:
        diag["predicates"] = {"link_target_pattern": bool(link_match),
                              "link_target_inode_matches_lstat": diag["link_target_inode_matches_lstat"]}
        diag["failed_predicate"] = [key for key, ok in diag["predicates"].items() if not ok]
        raise Incomplete("UNEXPECTED_POLICY_LINK_TARGET_OR_IDENTITY", diag)
    try:
        policy_fd = os.open("policy", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC,
                            dir_fd=parent_fd)
        diag["open_policy"] = {"syscall": "openat", "return_value": "fd", "errno": 0}
    except OSError as exc:
        diag["open_policy"] = {"syscall": "openat", "return_value": -1,
                               "errno": exc.errno, "error": str(exc)}
        diag["predicates"] = {"link_target_pattern": True, "link_target_inode_matches_lstat": True,
                              "open_policy_succeeded": False}
        diag["failed_predicate"] = ["open_policy_succeeded"]
        raise Incomplete("POLICY_LINK_OPEN_FAILED", diag) from exc
    try:
        try:
            policy_st = os.fstat(policy_fd)
        except OSError as exc:
            diag["link_lstat"] = {"device": int(link_st.st_dev), "inode": int(link_st.st_ino),
                                  "mode": int(link_st.st_mode), "is_symlink": True}
            diag["link_target"] = target
            diag["open_policy"] = {"syscall": "openat", "return_value": "fd", "errno": 0}
            raise identity_operation_failure("opened_fstat", "fstat", exc, diag) from exc
        try:
            rendered = fd_path(policy_fd)
        except Exception as exc:
            diag["link_lstat"] = {"device": int(link_st.st_dev), "inode": int(link_st.st_ino),
                                  "mode": int(link_st.st_mode), "is_symlink": True}
            diag["link_target"] = target
            diag["open_policy"] = {"syscall": "openat", "return_value": "fd", "errno": 0}
            diag["opened_descriptor"] = {"device": int(policy_st.st_dev), "inode": int(policy_st.st_ino),
                                          "mode": int(policy_st.st_mode)}
            raise identity_operation_failure("opened_fd_path", "proc_fd_readlink", exc, diag) from exc
        opened = AAFS_MAGIC_LINK.fullmatch(rendered)
        try:
            fsobs = fstatfs_observation(policy_fd)
        except (OSError, Incomplete) as exc:
            fsobs = None
            diag["opened_fstatfs_error"] = {"syscall": "fstatfs",
                "syscall_attempted": isinstance(exc, OSError),
                "return_value": -1 if isinstance(exc, OSError) else None,
                "type": type(exc).__name__, "errno": getattr(exc, "errno", None),
                "diagnostic": getattr(exc, "diagnostic", None)}
        magic = fsobs.get("fs_magic") if fsobs else None
        diag.update(opened_descriptor={"device": int(policy_st.st_dev), "inode": int(policy_st.st_ino),
                                       "mode": int(policy_st.st_mode), "is_directory": stat.S_ISDIR(policy_st.st_mode),
                                       "path": rendered, "rendered_inode": int(opened.group(1)) if opened else None,
                                       "fstatfs": fsobs})
        opened_predicates = {"is_directory": stat.S_ISDIR(policy_st.st_mode), "path_pattern": bool(opened),
                             "rendered_inode_matches_fstat": bool(opened and int(opened.group(1)) == policy_st.st_ino),
                             "fstatfs_succeeded": fsobs is not None, "fs_magic": magic == AAFS_MAGIC}
        diag["predicates"] = opened_predicates
        if not all(opened_predicates.values()):
            diag["failed_predicate"] = [key for key, ok in opened_predicates.items() if not ok]
            raise Incomplete("OPENED_POLICY_OBJECT_IDENTITY_MISMATCH", diag)
        # Recheck the securityfs link after opening to detect replacement.
        try:
            final_link = os.stat("policy", dir_fd=parent_fd, follow_symlinks=False)
        except OSError as exc:
            diag["link_lstat"] = {"device": int(link_st.st_dev), "inode": int(link_st.st_ino),
                                  "mode": int(link_st.st_mode), "is_symlink": True}
            diag["link_target"] = target
            diag["opened_descriptor"] = {"device": int(policy_st.st_dev), "inode": int(policy_st.st_ino),
                "mode": int(policy_st.st_mode), "is_directory": stat.S_ISDIR(policy_st.st_mode),
                "path": rendered, "rendered_inode": int(opened.group(1)) if opened else None,
                "fstatfs": fsobs}
            raise identity_operation_failure("link_recheck_lstat", "newfstatat", exc, diag) from exc
        diag["link_after_open"] = {"device": int(final_link.st_dev), "inode": int(final_link.st_ino),
                                   "mode": int(final_link.st_mode)}
        try:
            final_target = os.readlink("policy", dir_fd=parent_fd)
        except OSError as exc:
            diag["link_lstat"] = {"device": int(link_st.st_dev), "inode": int(link_st.st_ino),
                                  "mode": int(link_st.st_mode), "is_symlink": True}
            diag["link_target"] = target
            diag["opened_descriptor"] = {"device": int(policy_st.st_dev), "inode": int(policy_st.st_ino),
                "mode": int(policy_st.st_mode), "is_directory": stat.S_ISDIR(policy_st.st_mode),
                "path": rendered, "rendered_inode": int(opened.group(1)) if opened else None,
                "fstatfs": fsobs}
            raise identity_operation_failure("link_recheck_readlink", "readlinkat", exc, diag) from exc
        if ((final_link.st_dev, final_link.st_ino) != (link_st.st_dev, link_st.st_ino) or
                final_target != target):
            diag["link_after_open"].update(target=final_target)
            diag["failed_predicate"] = ["link_device_unchanged", "link_inode_unchanged", "link_target_unchanged"]
            diag["predicates"] = {"link_device_unchanged": final_link.st_dev == link_st.st_dev,
                                  "link_inode_unchanged": final_link.st_ino == link_st.st_ino,
                                  "link_target_unchanged": final_target == target}
            raise Incomplete("POLICY_LINK_CHANGED_DURING_OPEN", diag)
        link_after_open = {"device": int(final_link.st_dev), "inode": int(final_link.st_ino),
                           "target": final_target}
        diag["link_after_open"] = link_after_open
        try:
            parent_mount_id = mount_id_for_fd(parent_fd)
        except Exception as exc:
            diag["link_lstat"] = {"device": int(link_st.st_dev), "inode": int(link_st.st_ino),
                                  "mode": int(link_st.st_mode), "is_symlink": True}
            diag["link_target"] = target
            raise identity_operation_failure("parent_mount_id", "proc_fdinfo_mount_id", exc, diag) from exc
        try:
            policy_mount_id = mount_id_for_fd(policy_fd)
        except Exception as exc:
            diag["link_lstat"] = {"device": int(link_st.st_dev), "inode": int(link_st.st_ino),
                                  "mode": int(link_st.st_mode), "is_symlink": True}
            diag["link_target"] = target
            diag["opened_descriptor"] = {"device": int(policy_st.st_dev), "inode": int(policy_st.st_ino),
                "mode": int(policy_st.st_mode), "is_directory": stat.S_ISDIR(policy_st.st_mode),
                "path": rendered, "rendered_inode": int(opened.group(1)) if opened else None,
                "fstatfs": fsobs}
            raise identity_operation_failure("policy_mount_id", "proc_fdinfo_mount_id", exc, diag) from exc
        return policy_fd, {
            "parent_device": parent_st.st_dev, "parent_inode": parent_st.st_ino,
            "parent_mount_type": parent_fs, "parent_mountpoint": parent_mount,
            "parent_mount_id": parent_mount_id, "link_device": link_st.st_dev,
            "link_inode": link_st.st_ino, "link_target": target,
            "policy_device": policy_st.st_dev, "policy_inode": policy_st.st_ino,
            "policy_mount_id": policy_mount_id, "policy_fs_magic": magic,
            "policy_fd_path": rendered,
            "link_after_open": link_after_open,
        }
    except BaseException:
        os.close(policy_fd)
        raise


def open_policy_root(apparmor_dir):
    """Compatibility helper for fixtures; production shares its parent fd."""
    parent_fd = os.open(apparmor_dir, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        return open_policy_from_parent(parent_fd)
    finally:
        os.close(parent_fd)


def _row(name, rel, st, kind):
    return {"path": rel, "name": name, "kind": kind, "mode": stat.S_IMODE(st.st_mode),
            "uid": st.st_uid, "gid": st.st_gid, "device": st.st_dev,
            "inode": st.st_ino, "nlink": st.st_nlink}


def _stat_identity(st):
    if st is None:
        return None
    return {"device": int(st.st_dev), "inode": int(st.st_ino), "mode": int(st.st_mode),
            "size": int(st.st_size), "mtime_ns": int(st.st_mtime_ns), "ctime_ns": int(st.st_ctime_ns)}


def _safe_relative_context(rel):
    if (not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel or
            any(part in ("", ".", "..") for part in rel.split("/")) or
            any(ord(c) < 0x20 for c in rel) or len(rel) > 512):
        return None
    return rel


def _identity_failure(diagnostics, errors, *, stage, phase, rel, operation,
                      expected, observed, predicate, expected_value=None,
                      observed_value=None, exc=None, counts=None):
    op = {"name": operation, "attempted": True, "syscall_attempted": isinstance(exc, OSError),
          "return_value": -1 if isinstance(exc, OSError) else None,
          "errno": getattr(exc, "errno", None) if isinstance(exc, OSError) else None,
          "error_type": type(exc).__name__ if exc is not None else None}
    relation = "equals"
    matched = (expected_value == observed_value) if exc is None else None
    missing = []
    def find_missing(prefix, value):
        if type(value) is dict:
            for key, child in value.items():
                find_missing(prefix + "." + key if prefix else key, child)
        elif value is None:
            missing.append(prefix)
    find_missing("expected", expected if type(expected) is dict else {})
    find_missing("observed", observed if type(observed) is dict else {})
    record = {"schema": "apparmorfs-traversal-diagnostic-v1", "stage": stage,
              "phase": phase if phase in ("before", "after") else "unknown",
              "operation": op,
              "path": _safe_relative_context(rel),
              "path_disposition": "SAFE_RELATIVE_PATH" if _safe_relative_context(rel) is not None
                                  else "PATH_UNAVAILABLE_OR_UNSAFE",
              "expected": expected if type(expected) is dict else {},
              "observed": observed if type(observed) is dict else {},
              "failed_predicate": predicate,
              "predicate_evidence": {"relation": relation, "expected": expected_value,
                                     "observed": observed_value, "matched": matched,
                                     "expected_identity": expected if type(expected) is dict else {},
                                     "observed_identity": observed if type(observed) is dict else {}},
              "identity_evidence_disposition": "PARTIAL_IDENTITY_UNAVAILABLE" if missing else "COMPLETE",
              "unavailable_fields": missing,
              "counts": counts if type(counts) is dict else
                        {"reported_bytes": None, "observed_bytes": None, "retained_bytes": None}}
    if len(diagnostics) < MAX_TRAVERSAL_DIAGNOSTICS:
        diagnostics.append(record)
        errors.append({"path": record["path"], "error": "IDENTITY_DIAGNOSTIC:" + stage,
                       "diagnostic_index": len(diagnostics) - 1})
    else:
        errors.append({"path": record["path"], "error": "IDENTITY_DIAGNOSTIC_LIMIT",
                       "diagnostic_index": None})
    return record


def _read_file(parent_fd, name, st, rel, budget, include_raw, expected_mount_id=None,
               expected_device=None, expected_magic=None, diagnostics=None, errors=None,
               phase="unknown", parent_identity=None):
    diagnostics = diagnostics if diagnostics is not None else []
    errors = errors if errors is not None else []
    row = _row(name, rel, st, "file")
    expected = {"filesystem": {"device": expected_device, "mount_id": expected_mount_id,
                                "magic": expected_magic},
                "object": {"device": int(st.st_dev), "inode": int(st.st_ino)}}
    common_observed = {"parent_directory": parent_identity, "entry_lstat": _stat_identity(st)}
    counts = {"reported_bytes": int(st.st_size), "observed_bytes": 0, "retained_bytes": 0}
    path_parts = rel.split("/")
    is_raw_export = (len(path_parts) == 4 and path_parts[0:2] == ["policy", "raw_data"] and
                     path_parts[3] == "raw_data")
    if st.st_size > MAX_FILE:
        row.update(status="INCOMPLETE_OVERSIZE", reported_bytes=int(st.st_size),
                   observed_bytes=0, retained_bytes=0, byte_limit=MAX_FILE)
        _identity_failure(diagnostics, errors, stage="file_reported_size_limit", phase=phase,
            rel=rel, operation="fstatat", expected=expected, observed=common_observed,
            predicate="reported_size_within_limit", expected_value=True, observed_value=False,
            counts=counts)
        return row
    try:
        fd = os.open(name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=parent_fd)
    except OSError as exc:
        _identity_failure(diagnostics, errors, stage="file_open", phase=phase, rel=rel,
            operation="openat", expected=expected, observed=common_observed,
            predicate="descriptor_open_succeeded", expected_value=True, observed_value=False, exc=exc, counts=counts)
        row.update(status="INCOMPLETE_OPEN_FAILED", expected=expected, observed=common_observed,
                   reported_bytes=int(st.st_size), observed_bytes=0, retained_bytes=0,
                   syscall={"name": "openat", "return_value": -1, "errno": exc.errno})
        return row
    try:
        try:
            opened = os.fstat(fd)
        except OSError as exc:
            _identity_failure(diagnostics, errors, stage="file_fstat", phase=phase, rel=rel,
                operation="fstat", expected=expected, observed=common_observed,
                predicate="descriptor_stat_succeeded", expected_value=True,
                observed_value=False, exc=exc, counts=counts)
            row.update(status="INCOMPLETE_FSTAT_FAILED", expected=expected, observed=common_observed,
                       reported_bytes=int(st.st_size), observed_bytes=0, retained_bytes=0,
                       syscall={"name": "fstat", "return_value": -1, "errno": exc.errno})
            return row
        observed = {**common_observed, "opened_descriptor": _stat_identity(opened)}
        if (opened.st_dev, opened.st_ino) != (st.st_dev, st.st_ino):
            _identity_failure(diagnostics, errors, stage="file_descriptor_identity", phase=phase, rel=rel,
                operation="fstat", expected=expected, observed=observed,
                predicate="opened_device_inode_matches_entry_lstat",
                expected_value=[int(st.st_dev), int(st.st_ino)],
                observed_value=[int(opened.st_dev), int(opened.st_ino)], counts=counts)
            row.update(status="INCOMPLETE_IDENTITY_CHANGED", expected=expected, observed=observed,
                       reported_bytes=int(st.st_size), observed_bytes=0, retained_bytes=0)
            return row
        if expected_device is not None and opened.st_dev != expected_device:
            _identity_failure(diagnostics, errors, stage="file_filesystem_device", phase=phase, rel=rel,
                operation="fstat", expected=expected, observed=observed,
                predicate="opened_device_matches_expected_filesystem",
                expected_value=int(expected_device), observed_value=int(opened.st_dev), counts=counts)
            row.update(status="INCOMPLETE_FILESYSTEM_DEVICE_CHANGED", expected=expected,
                       observed=observed, reported_bytes=int(st.st_size), observed_bytes=0, retained_bytes=0)
            return row
        try:
            observed_mount_id = mount_id_for_fd(fd) if expected_mount_id is not None else None
        except (OSError, Incomplete) as exc:
            _identity_failure(diagnostics, errors, stage="file_mount_identity", phase=phase, rel=rel,
                operation="proc_fdinfo_mount_id", expected=expected,
                observed={**observed, "mount_id": None}, predicate="mount_id_observation_succeeded",
                expected_value=True, observed_value=False, exc=exc, counts=counts)
            row.update(status="INCOMPLETE_MOUNT_ID_UNAVAILABLE", expected=expected,
                       observed={**observed, "mount_id": None}, reported_bytes=int(st.st_size),
                       observed_bytes=0, retained_bytes=0)
            return row
        observed["mount_id"] = observed_mount_id
        if expected_mount_id is not None and observed_mount_id != expected_mount_id:
            _identity_failure(diagnostics, errors, stage="file_mount_boundary", phase=phase, rel=rel,
                operation="proc_fdinfo_mount_id", expected=expected, observed=observed,
                predicate="mount_id_matches_expected", expected_value=int(expected_mount_id),
                observed_value=int(observed_mount_id), counts=counts)
            row.update(status="INCOMPLETE_MOUNT_BOUNDARY_CROSSED", expected=expected,
                       observed=observed, reported_bytes=int(st.st_size), observed_bytes=0, retained_bytes=0)
            return row
        if expected_magic is not None:
            try:
                fsobs = fstatfs_observation(fd)
                observed["filesystem_magic"] = fsobs.get("fs_magic")
            except (OSError, Incomplete) as exc:
                _identity_failure(diagnostics, errors, stage="file_filesystem_magic_observation",
                    phase=phase, rel=rel, operation="fstatfs", expected=expected,
                    observed=observed, predicate="filesystem_magic_observation_succeeded",
                    expected_value=True, observed_value=False, exc=exc, counts=counts)
                row.update(status="INCOMPLETE_FILESYSTEM_MAGIC_UNAVAILABLE", expected=expected,
                           observed=observed, reported_bytes=int(st.st_size), observed_bytes=0,
                           retained_bytes=0)
                return row
            if observed["filesystem_magic"] != expected_magic:
                _identity_failure(diagnostics, errors, stage="file_filesystem_magic", phase=phase,
                    rel=rel, operation="fstatfs", expected=expected, observed=observed,
                    predicate="filesystem_magic_matches_expected", expected_value=int(expected_magic),
                    observed_value=int(observed["filesystem_magic"]), counts=counts)
                row.update(status="INCOMPLETE_FILESYSTEM_MAGIC_CHANGED", expected=expected,
                           observed=observed, reported_bytes=int(st.st_size), observed_bytes=0,
                           retained_bytes=0)
                return row
        raw_budget_key = "raw" if include_raw else "verify_raw"
        limit = min(MAX_FILE, MAX_RAW_TOTAL - budget[raw_budget_key] if is_raw_export else MAX_FILE)
        buf = bytearray()
        while len(buf) < limit:
            try:
                chunk = os.read(fd, min(65536, limit - len(buf)))
            except InterruptedError as exc:
                data = bytes(buf)
                retained_data = (data if is_raw_export and include_raw else
                    data[:SMALL_METADATA_MAX] if not is_raw_export else b"")
                counts.update(observed_bytes=len(data), retained_bytes=len(retained_data))
                retained_key = "partial_data_b64" if is_raw_export else "partial_content_b64"
                row.update(status="INCOMPLETE_READ_INTERRUPTED", expected=expected, observed=observed,
                    reported_bytes=int(st.st_size), observed_bytes=len(data), retained_bytes=len(retained_data),
                    partial_sha256=sha(data), **({retained_key: base64.b64encode(retained_data).decode("ascii")}
                    if retained_data else {}))
                if retained_key == "partial_content_b64" and retained_data:
                    row["retained_sha256"] = sha(retained_data)
                row["retention_disposition"] = "PREFIX" if retained_data else "DIGEST_ONLY"
                _identity_failure(diagnostics, errors, stage="file_read_interrupted", phase=phase,
                    rel=rel, operation="read", expected=expected, observed=observed,
                    predicate="read_completed_without_interruption", expected_value=True,
                    observed_value=False, exc=exc, counts=counts)
                return row
            except OSError as exc:
                data = bytes(buf)
                retained_data = (data if is_raw_export and include_raw else
                    data[:SMALL_METADATA_MAX] if not is_raw_export else b"")
                counts.update(observed_bytes=len(data), retained_bytes=len(retained_data))
                retained_key = "partial_data_b64" if is_raw_export else "partial_content_b64"
                row.update(status="INCOMPLETE_READ_FAILED", expected=expected, observed=observed,
                    reported_bytes=int(st.st_size), observed_bytes=len(data), retained_bytes=len(retained_data),
                    partial_sha256=sha(data), **({retained_key: base64.b64encode(retained_data).decode("ascii")}
                    if retained_data else {}))
                if retained_key == "partial_content_b64" and retained_data:
                    row["retained_sha256"] = sha(retained_data)
                row["retention_disposition"] = "PREFIX" if retained_data else "DIGEST_ONLY"
                _identity_failure(diagnostics, errors, stage="file_read_failed", phase=phase,
                    rel=rel, operation="read", expected=expected, observed=observed,
                    predicate="read_completed", expected_value=True, observed_value=False,
                    exc=exc, counts=counts)
                return row
            if not chunk:
                break
            buf.extend(chunk)
            if is_raw_export:
                budget[raw_budget_key] += len(chunk)
        # Reaching the bound without observing EOF is incomplete, regardless
        # of the virtual file's reported st_size.
        if len(buf) == limit:
            retained_data = (bytes(buf) if is_raw_export and include_raw else
                bytes(buf[:SMALL_METADATA_MAX]) if not is_raw_export else b"")
            counts.update(observed_bytes=len(buf), retained_bytes=len(retained_data))
            row.update(status="INCOMPLETE_READ_LIMIT", reported_bytes=int(st.st_size),
                       observed_bytes=len(buf), retained_bytes=len(retained_data), byte_limit=limit,
                       partial_sha256=sha(buf),
                       retention_disposition="FULL" if retained_data and len(retained_data) == len(buf) else
                                             "PREFIX" if retained_data else "DIGEST_ONLY")
            if is_raw_export:
                if retained_data:
                    row["partial_data_b64"] = base64.b64encode(retained_data).decode("ascii")
            else:
                retained = retained_data
                row.update(retained_bytes=len(retained), retained_sha256=sha(retained),
                           partial_content_b64=base64.b64encode(retained).decode("ascii"))
            _identity_failure(diagnostics, errors, stage="file_read_limit", phase=phase, rel=rel,
                operation="read", expected=expected, observed=observed,
                predicate="read_reached_eof_before_bound", expected_value=True,
                observed_value=False, counts=counts)
            return row
        try:
            final = os.fstat(fd)
        except OSError as exc:
            data = bytes(buf)
            retained_data = (data if is_raw_export and include_raw else
                data[:SMALL_METADATA_MAX] if not is_raw_export else b"")
            counts.update(observed_bytes=len(data), retained_bytes=len(retained_data))
            retained_key = "partial_data_b64" if is_raw_export else "partial_content_b64"
            row.update(status="INCOMPLETE_FINAL_FSTAT_FAILED", expected=expected, observed=observed,
                reported_bytes=int(st.st_size), observed_bytes=len(data), retained_bytes=len(retained_data),
                partial_sha256=sha(data), **({retained_key: base64.b64encode(retained_data).decode("ascii")}
                if retained_data else {}))
            if retained_key == "partial_content_b64" and retained_data:
                row["retained_sha256"] = sha(retained_data)
            row["retention_disposition"] = "PREFIX" if retained_data else "DIGEST_ONLY"
            _identity_failure(diagnostics, errors, stage="file_final_fstat", phase=phase, rel=rel,
                operation="fstat", expected=expected, observed=observed,
                predicate="final_descriptor_stat_succeeded", expected_value=True,
                observed_value=False, exc=exc, counts=counts)
            return row
        after_observed = {**observed, "after_descriptor": _stat_identity(final)}
        if (opened.st_dev, opened.st_ino, opened.st_mtime_ns, opened.st_ctime_ns) != (
                final.st_dev, final.st_ino, final.st_mtime_ns, final.st_ctime_ns):
            data = bytes(buf)
            retained_data = (data if is_raw_export and include_raw else
                data[:SMALL_METADATA_MAX] if not is_raw_export else b"")
            counts.update(observed_bytes=len(data), retained_bytes=len(retained_data))
            _identity_failure(diagnostics, errors, stage="file_identity_changed_during_read",
                phase=phase, rel=rel, operation="fstat", expected=expected,
                observed=after_observed, predicate="descriptor_identity_stable_during_read",
                expected_value=[int(opened.st_dev), int(opened.st_ino), int(opened.st_mtime_ns), int(opened.st_ctime_ns)],
                observed_value=[int(final.st_dev), int(final.st_ino), int(final.st_mtime_ns), int(final.st_ctime_ns)],
                counts=counts)
            row.update(status="INCOMPLETE_CHANGED_DURING_READ", expected=expected,
                       observed=after_observed, reported_bytes=int(st.st_size),
                       observed_bytes=len(data), retained_bytes=len(retained_data), partial_sha256=sha(data),
                       retention_disposition="PREFIX" if retained_data else "DIGEST_ONLY")
            retained_key = "partial_data_b64" if is_raw_export else "partial_content_b64"
            if retained_data:
                row[retained_key] = base64.b64encode(retained_data).decode("ascii")
                if not is_raw_export:
                    row["retained_sha256"] = sha(retained_data)
            return row
        data = bytes(buf)
        retained_data = (data if is_raw_export and include_raw else
            data if (not is_raw_export and len(data) <= SMALL_METADATA_MAX) else b"")
        counts.update(observed_bytes=len(data), retained_bytes=len(retained_data))
        row.update(status="CAPTURED", size=len(data), reported_bytes=int(st.st_size),
                   observed_bytes=len(data), retained_bytes=len(retained_data), sha256=sha(data),
                   expected=expected, observed=after_observed,
                   retention_disposition="FULL" if retained_data and len(retained_data) == len(data)
                                         else "DIGEST_ONLY")
        if is_raw_export:
            if include_raw:
                row["raw_data_b64"] = base64.b64encode(data).decode("ascii")
        elif len(data) <= SMALL_METADATA_MAX:
            row["content_b64"] = base64.b64encode(data).decode("ascii")
        return row
    finally:
        os.close(fd)


def walk(fd, rel, depth, rows, errors, budget, include_raw, expected_mount_id=None,
         expected_device=None, expected_magic=None, diagnostics=None, phase="unknown",
         parent_identity=None):
    diagnostics = diagnostics if diagnostics is not None else []
    if depth > MAX_DEPTH:
        errors.append({"path": rel, "error": "MAX_DEPTH"})
        return
    expected = {"filesystem": {"device": expected_device, "mount_id": expected_mount_id,
                                "magic": expected_magic},
                "object": {"device": None, "inode": None}}
    try:
        before = os.fstat(fd)
    except OSError as exc:
        _identity_failure(diagnostics, errors, stage="directory_fstat_before", phase=phase,
            rel=rel, operation="fstat", expected=expected,
            observed={"parent_directory": parent_identity, "directory_before": None},
            predicate="directory_descriptor_stat_succeeded", expected_value=True,
            observed_value=False, exc=exc)
        return
    before_id = _stat_identity(before)
    expected["object"] = {"device": int(before.st_dev), "inode": int(before.st_ino)}
    try:
        current_mount_id = mount_id_for_fd(fd) if expected_mount_id is not None else None
    except (OSError, Incomplete) as exc:
        _identity_failure(diagnostics, errors, stage="directory_mount_id", phase=phase,
            rel=rel, operation="proc_fdinfo_mount_id", expected=expected,
            observed={"directory_before": before_id, "mount_id": None},
            predicate="mount_id_observation_succeeded", expected_value=True,
            observed_value=False, exc=exc)
        return
    if expected_mount_id is not None and current_mount_id != expected_mount_id:
        _identity_failure(diagnostics, errors, stage="directory_mount_boundary", phase=phase,
            rel=rel, operation="proc_fdinfo_mount_id", expected=expected,
            observed={"directory_before": before_id, "mount_id": current_mount_id},
            predicate="mount_id_matches_expected", expected_value=int(expected_mount_id),
            observed_value=int(current_mount_id))
        return
    if expected_device is not None and before.st_dev != expected_device:
        _identity_failure(diagnostics, errors, stage="directory_filesystem_device", phase=phase,
            rel=rel, operation="fstat", expected=expected,
            observed={"parent_directory": parent_identity, "directory_before": before_id},
            predicate="directory_device_matches_expected", expected_value=int(expected_device),
            observed_value=int(before.st_dev))
        return
    if expected_magic is not None:
        try:
            fsobs = fstatfs_observation(fd)
            observed_magic = fsobs.get("fs_magic")
            if observed_magic != expected_magic:
                _identity_failure(diagnostics, errors, stage="directory_filesystem_magic", phase=phase,
                    rel=rel, operation="fstatfs", expected=expected,
                    observed={"directory_before": before_id, "fstatfs": fsobs},
                    predicate="filesystem_magic_matches_expected", expected_value=int(expected_magic),
                    observed_value=observed_magic)
                return
        except (OSError, Incomplete) as exc:
            _identity_failure(diagnostics, errors, stage="directory_filesystem_magic_observation",
                phase=phase, rel=rel, operation="fstatfs", expected=expected,
                observed={"directory_before": before_id}, predicate="filesystem_magic_observation_succeeded",
                expected_value=True, observed_value=False, exc=exc)
            return
    row = _row("", rel, before, "dir")
    row["status"] = "CAPTURED"
    row["expected_filesystem"] = expected["filesystem"]
    row["mount_id"] = current_mount_id
    row["phase"] = phase
    rows.append(row)
    try:
        names = sorted(os.listdir(fd))
    except OSError as exc:
        _identity_failure(diagnostics, errors, stage="directory_list", phase=phase,
            rel=rel, operation="getdents64", expected=expected,
            observed={"directory_before": before_id, "mount_id": current_mount_id},
            predicate="directory_listing_succeeded", expected_value=True,
            observed_value=False, exc=exc)
        return
    for name in names:
        if name in (".", "..") or "/" in name or "\x00" in name:
            errors.append({"path": rel, "error": "INVALID_ENTRY_NAME"})
            continue
        if len(rows) >= MAX_ENTRIES:
            errors.append({"path": rel, "error": "MAX_ENTRIES"})
            break
        child_rel = f"{rel}/{name}" if rel else name
        try:
            try:
                st = os.stat(name, dir_fd=fd, follow_symlinks=False)
            except OSError as exc:
                _identity_failure(diagnostics, errors, stage="directory_entry_lstat", phase=phase,
                    rel=child_rel, operation="newfstatat", expected=expected,
                    observed={"parent_directory": before_id}, predicate="entry_lstat_succeeded",
                    expected_value=True, observed_value=False, exc=exc)
                continue
            if stat.S_ISDIR(st.st_mode):
                try:
                    child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
                                    dir_fd=fd)
                except OSError as exc:
                    _identity_failure(diagnostics, errors, stage="directory_entry_open", phase=phase,
                        rel=child_rel, operation="openat", expected={**expected,
                            "object": {"device": int(st.st_dev), "inode": int(st.st_ino)}},
                        observed={"parent_directory": before_id, "entry_lstat": _stat_identity(st)},
                        predicate="directory_entry_open_succeeded", expected_value=True,
                        observed_value=False, exc=exc)
                    continue
                try:
                    try:
                        opened = os.fstat(child)
                    except OSError as exc:
                        _identity_failure(diagnostics, errors, stage="directory_entry_fstat",
                            phase=phase, rel=child_rel, operation="fstat", expected={**expected,
                                "object": {"device": int(st.st_dev), "inode": int(st.st_ino)}},
                            observed={"parent_directory": before_id, "entry_lstat": _stat_identity(st)},
                            predicate="opened_directory_stat_succeeded", expected_value=True,
                            observed_value=False, exc=exc)
                        continue
                    opened_id = _stat_identity(opened)
                    if (opened.st_dev, opened.st_ino) != (st.st_dev, st.st_ino):
                        _identity_failure(diagnostics, errors, stage="directory_entry_identity",
                            phase=phase, rel=child_rel, operation="fstat", expected={**expected,
                                "object": {"device": int(st.st_dev), "inode": int(st.st_ino)}},
                            observed={"parent_directory": before_id, "entry_lstat": _stat_identity(st),
                                      "opened_descriptor": opened_id},
                            predicate="opened_device_inode_matches_entry_lstat",
                            expected_value=[int(st.st_dev), int(st.st_ino)],
                            observed_value=[int(opened.st_dev), int(opened.st_ino)])
                        continue
                    walk(child, child_rel, depth + 1, rows, errors, budget, include_raw,
                         current_mount_id, before.st_dev, expected_magic, diagnostics, phase,
                         before_id)
                finally:
                    os.close(child)
            elif stat.S_ISREG(st.st_mode):
                file_row = _read_file(fd, name, st, child_rel, budget, include_raw,
                    current_mount_id, before.st_dev, expected_magic, diagnostics, errors,
                    phase, before_id)
                rows.append(file_row)
                if file_row.get("status", "").startswith("INCOMPLETE") and not any(
                        d.get("path") == child_rel for d in diagnostics):
                    errors.append({"path": child_rel, "error": file_row["status"],
                                   "diagnostic_index": None})
            elif stat.S_ISLNK(st.st_mode):
                try:
                    target = os.readlink(name, dir_fd=fd)
                except OSError as exc:
                    _identity_failure(diagnostics, errors, stage="directory_entry_readlink",
                        phase=phase, rel=child_rel, operation="readlinkat", expected={**expected,
                            "object": {"device": int(st.st_dev), "inode": int(st.st_ino)}},
                        observed={"parent_directory": before_id, "entry_lstat": _stat_identity(st)},
                        predicate="symlink_target_observation_succeeded", expected_value=True,
                        observed_value=False, exc=exc)
                    rows.append({**_row(name, child_rel, st, "symlink"),
                                 "status": "INCOMPLETE_READLINK_FAILED"})
                    continue
                # Preserve link identity. Do not follow descendants; the
                # profile-to-rawdata mapping is an observation, not authority.
                rows.append({**_row(name, child_rel, st, "symlink"), "link_target": target,
                             "status": "LINK_RECORDED_NOT_FOLLOWED"})
            else:
                rows.append({**_row(name, child_rel, st, "other"), "status": "UNSUPPORTED_ENTRY"})
                errors.append({"path": child_rel, "error": "UNSUPPORTED_ENTRY"})
        except OSError as exc:
            _identity_failure(diagnostics, errors, stage="directory_entry_operation", phase=phase,
                rel=child_rel, operation="entry_operation", expected=expected,
                observed={"parent_directory": before_id}, predicate="directory_entry_operation_succeeded",
                expected_value=True, observed_value=False, exc=exc)
    try:
        after = os.fstat(fd)
    except OSError as exc:
        _identity_failure(diagnostics, errors, stage="directory_fstat_after", phase=phase,
            rel=rel, operation="fstat", expected=expected,
            observed={"directory_before": before_id}, predicate="directory_after_stat_succeeded",
            expected_value=True, observed_value=False, exc=exc)
        return
    if (before.st_dev, before.st_ino, before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_dev, after.st_ino, after.st_mtime_ns, after.st_ctime_ns):
        _identity_failure(diagnostics, errors, stage="directory_identity_changed", phase=phase,
            rel=rel, operation="fstat", expected={**expected, "object": _stat_identity(before)},
            observed={"directory_before": before_id, "directory_after": _stat_identity(after)},
            predicate="directory_identity_stable_during_walk",
            expected_value=[int(before.st_dev), int(before.st_ino), int(before.st_mtime_ns), int(before.st_ctime_ns)],
            observed_value=[int(after.st_dev), int(after.st_ino), int(after.st_mtime_ns), int(after.st_ctime_ns)])


def inventory(root="/sys/kernel/security/apparmor"):
    """Capture profiles/features and policy trees before and after exports."""
    report = {"schema": "apparmor-baseline-inventory-v3", "status": "INCOMPLETE",
              "trees": {"before": {}, "after": {}}, "errors": [],
              "traversal_diagnostics": [],
              "limits": {"entries": MAX_ENTRIES, "depth": MAX_DEPTH,
                         "file_bytes": MAX_FILE, "raw_total_bytes": MAX_RAW_TOTAL}}
    budget = {"raw": 0, "verify_raw": 0}
    root_fd = None
    try:
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
    except OSError as exc:
        diag = {"architecture": os.uname().machine, "platform": sys.platform,
                "python_pointer_bits": ctypes.sizeof(ctypes.c_void_p) * 8,
                "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8, "byteorder": sys.byteorder,
                "expected": {"path": EXPECTED_APPARMOR_DIR, "mount_type": "securityfs",
                             "mountpoint": "/sys/kernel/security", "fs_magic": SECURITYFS_MAGIC}}
        failure = identity_operation_failure("securityfs_root_open", "openat", exc, diag)
        report["identity_diagnostics"] = [failure.diagnostic]
        report["errors"].append({"path": "capture", "error": str(failure)})
        return report
    try:
        try:
            root_st = os.fstat(root_fd)
        except OSError as exc:
            diag = {"architecture": os.uname().machine, "platform": sys.platform,
                    "byteorder": sys.byteorder, "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8,
                    "expected": {"path": EXPECTED_APPARMOR_DIR, "mount_type": "securityfs",
                                 "mountpoint": "/sys/kernel/security", "fs_magic": SECURITYFS_MAGIC}}
            raise identity_operation_failure("securityfs_root_fstat", "fstat", exc, diag) from exc
        try:
            root_fs, root_mount = mount_type_for_fd(root_fd)
        except Exception as exc:
            diag = {"architecture": os.uname().machine, "platform": sys.platform,
                    "byteorder": sys.byteorder, "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8,
                    "expected": {"path": EXPECTED_APPARMOR_DIR, "mount_type": "securityfs",
                                 "mountpoint": "/sys/kernel/security", "fs_magic": SECURITYFS_MAGIC},
                    "observed": {"device": int(root_st.st_dev), "inode": int(root_st.st_ino),
                                 "mode": int(root_st.st_mode)}}
            raise identity_operation_failure("securityfs_root_mount", "proc_mount_observation", exc, diag) from exc
        try:
            root_path = fd_path(root_fd)
        except Exception as exc:
            diag = {"architecture": os.uname().machine, "platform": sys.platform,
                    "byteorder": sys.byteorder, "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8,
                    "expected": {"path": EXPECTED_APPARMOR_DIR, "mount_type": "securityfs",
                                 "mountpoint": "/sys/kernel/security", "fs_magic": SECURITYFS_MAGIC},
                    "observed": {"device": int(root_st.st_dev), "inode": int(root_st.st_ino),
                                 "mode": int(root_st.st_mode), "mount_type": root_fs,
                                 "mountpoint": root_mount}}
            raise identity_operation_failure("securityfs_root_fd_path", "proc_fd_readlink", exc, diag) from exc
        try:
            root_mount_id = mount_id_for_fd(root_fd)
        except Exception as exc:
            diag = {"architecture": os.uname().machine, "platform": sys.platform,
                    "byteorder": sys.byteorder, "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8,
                    "expected": {"path": EXPECTED_APPARMOR_DIR, "mount_type": "securityfs",
                                 "mountpoint": "/sys/kernel/security", "fs_magic": SECURITYFS_MAGIC},
                    "observed": {"device": int(root_st.st_dev), "inode": int(root_st.st_ino),
                                 "mode": int(root_st.st_mode), "path": root_path,
                                 "mount_type": root_fs, "mountpoint": root_mount}}
            raise identity_operation_failure("securityfs_root_mount_id", "proc_fdinfo_mount_id", exc, diag) from exc
        try:
            root_fsobs = fstatfs_observation(root_fd)
        except (OSError, Incomplete) as exc:
            root_fsobs = None
            failed_root_predicates = {"mount_type": root_fs == "securityfs",
                                      "mountpoint": root_mount == "/sys/kernel/security",
                                      "path": root_path == EXPECTED_APPARMOR_DIR, "fs_magic": False}
            report["identity_diagnostics"] = [{"schema": "apparmorfs-identity-diagnostic-v1",
                "gate": "securityfs_root", "architecture": os.uname().machine, "platform": sys.platform,
                "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8, "byteorder": sys.byteorder,
                "expected": {"path": EXPECTED_APPARMOR_DIR, "mount_type": "securityfs",
                             "mountpoint": "/sys/kernel/security", "fs_magic": SECURITYFS_MAGIC},
                "observed": {"device": int(root_st.st_dev), "inode": int(root_st.st_ino),
                             "mode": int(root_st.st_mode), "path": root_path,
                             "mount_type": root_fs, "mountpoint": root_mount},
                "fstatfs": None, "syscall_error": {"syscall": "fstatfs",
                    "syscall_attempted": isinstance(exc, OSError),
                    "return_value": -1 if isinstance(exc, OSError) else None,
                    "errno": getattr(exc, "errno", None), "type": type(exc).__name__,
                    "diagnostic": getattr(exc, "diagnostic", None)},
                "predicates": failed_root_predicates,
                "failed_predicate": [key for key, ok in failed_root_predicates.items() if not ok]}]
            raise
        root_predicates = {"mount_type": root_fs == "securityfs",
                           "mountpoint": root_mount == "/sys/kernel/security",
                           "path": root_path == EXPECTED_APPARMOR_DIR,
                           "fs_magic": root_fsobs["fs_magic"] == SECURITYFS_MAGIC}
        if not all(root_predicates.values()):
            report["identity_diagnostics"] = [{"schema": "apparmorfs-identity-diagnostic-v1",
                "gate": "securityfs_root", "architecture": os.uname().machine, "platform": sys.platform,
                "c_long_bits": ctypes.sizeof(ctypes.c_long) * 8, "byteorder": sys.byteorder,
                "expected": {"path": EXPECTED_APPARMOR_DIR, "mount_type": "securityfs",
                             "mountpoint": "/sys/kernel/security", "fs_magic": SECURITYFS_MAGIC},
                "observed": {"device": int(root_st.st_dev), "inode": int(root_st.st_ino),
                             "mode": int(root_st.st_mode), "path": root_path,
                             "mount_type": root_fs, "mountpoint": root_mount},
                "fstatfs": root_fsobs, "predicates": root_predicates,
                "failed_predicate": [key for key, ok in root_predicates.items() if not ok]}]
            raise Incomplete("APPARMOR_SECURITYFS_IDENTITY_MISMATCH")
        report["securityfs_root"] = {"device": root_st.st_dev, "inode": root_st.st_ino,
                                     "mount_type": root_fs, "mountpoint": root_mount,
                                     "path": root_path, "mount_id": root_mount_id}
        policy_fd, identity = open_policy_from_parent(root_fd)
        os.close(policy_fd)
        report["policy_root_before"] = identity
        for phase, include_raw in (("before", True), ("after", False)):
            for label in ("profiles", "features"):
                try:
                    entry_lstat = os.stat(label, dir_fd=root_fd, follow_symlinks=False)
                except OSError as exc:
                    _identity_failure(report["traversal_diagnostics"], report["errors"],
                        stage="securityfs_entry_lstat", phase=phase, rel=label, operation="newfstatat",
                        expected={"filesystem": {"device": int(root_st.st_dev),
                            "mount_id": root_mount_id, "magic": SECURITYFS_MAGIC}},
                        observed={"parent_directory": _stat_identity(root_st)},
                        predicate="securityfs_entry_lstat_succeeded", expected_value=True,
                        observed_value=False, exc=exc)
                    continue
                try:
                    entry_fd = os.open(label, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW,
                                       dir_fd=root_fd)
                except OSError as exc:
                    _identity_failure(report["traversal_diagnostics"], report["errors"],
                        stage="securityfs_entry_open", phase=phase, rel=label, operation="openat",
                        expected={"filesystem": {"device": int(root_st.st_dev),
                            "mount_id": root_mount_id, "magic": SECURITYFS_MAGIC},
                            "object": {"device": int(entry_lstat.st_dev), "inode": int(entry_lstat.st_ino)}},
                        observed={"parent_directory": _stat_identity(root_st),
                                  "entry_lstat": _stat_identity(entry_lstat)},
                        predicate="securityfs_entry_open_succeeded", expected_value=True,
                        observed_value=False, exc=exc)
                    continue
                try:
                    try:
                        st = os.fstat(entry_fd)
                    except OSError as exc:
                        _identity_failure(report["traversal_diagnostics"], report["errors"],
                            stage="securityfs_entry_fstat", phase=phase, rel=label, operation="fstat",
                            expected={"filesystem": {"device": int(root_st.st_dev),
                                "mount_id": root_mount_id, "magic": SECURITYFS_MAGIC},
                                "object": {"device": int(entry_lstat.st_dev), "inode": int(entry_lstat.st_ino)}},
                            observed={"parent_directory": _stat_identity(root_st),
                                      "entry_lstat": _stat_identity(entry_lstat)},
                            predicate="securityfs_entry_descriptor_stat_succeeded",
                            expected_value=True, observed_value=False, exc=exc)
                        continue
                    if (st.st_dev, st.st_ino) != (entry_lstat.st_dev, entry_lstat.st_ino):
                        _identity_failure(report["traversal_diagnostics"], report["errors"],
                            stage="securityfs_entry_identity", phase=phase, rel=label, operation="fstat",
                            expected={"filesystem": {"device": int(root_st.st_dev),
                                "mount_id": root_mount_id, "magic": SECURITYFS_MAGIC},
                                "object": {"device": int(entry_lstat.st_dev), "inode": int(entry_lstat.st_ino)}},
                            observed={"parent_directory": _stat_identity(root_st),
                                      "entry_lstat": _stat_identity(entry_lstat),
                                      "opened_descriptor": _stat_identity(st)},
                            predicate="opened_device_inode_matches_entry_lstat",
                            expected_value=[int(entry_lstat.st_dev), int(entry_lstat.st_ino)],
                            observed_value=[int(st.st_dev), int(st.st_ino)])
                        continue
                    if stat.S_ISDIR(entry_lstat.st_mode):
                        walk(entry_fd, label, 0, report["trees"][phase].setdefault(label, []),
                             report["errors"], budget, include_raw, root_mount_id,
                             root_st.st_dev, SECURITYFS_MAGIC, report["traversal_diagnostics"], phase,
                             _stat_identity(root_st))
                    elif stat.S_ISREG(entry_lstat.st_mode):
                        row = _read_file(root_fd, label, entry_lstat, label, budget, include_raw,
                                         root_mount_id, root_st.st_dev, SECURITYFS_MAGIC,
                                         report["traversal_diagnostics"], report["errors"], phase,
                                         _stat_identity(root_st))
                        report["trees"][phase].setdefault(label, []).append(row)
                        if (row.get("status", "").startswith("INCOMPLETE") and
                                not any(error.get("path") == label for error in report["errors"])):
                            report["errors"].append({"path": label, "error": row["status"]})
                    else:
                        report["errors"].append({"path": label, "error": "UNSUPPORTED_SECURITYFS_ENTRY"})
                finally:
                    os.close(entry_fd)
            pfd, phase_identity = open_policy_from_parent(root_fd)
            try:
                report["trees"][phase]["policy"] = []
                policy_mount_id = phase_identity["policy_mount_id"]
                walk(pfd, "policy", 0, report["trees"][phase]["policy"], report["errors"],
                     budget, include_raw, policy_mount_id, phase_identity["policy_device"], AAFS_MAGIC,
                     report["traversal_diagnostics"], phase, _stat_identity(root_st))
                report[f"policy_root_{phase}"] = phase_identity
            finally:
                os.close(pfd)
        report["before_after_stable"] = True
        for label in ("profiles", "features", "policy"):
            def identities(rows):
                return [(row.get("path"), row.get("kind"), row.get("device"), row.get("inode"),
                         row.get("size"), row.get("sha256"), row.get("link_target"), row.get("status"))
                        for row in rows]
            if identities(report["trees"]["before"][label]) != identities(report["trees"]["after"][label]):
                report["before_after_stable"] = False
                report["errors"].append({"path": label, "error": "BEFORE_AFTER_INVENTORY_MISMATCH"})
        report["policy_root_stable"] = report["policy_root_before"] == report["policy_root_after"]
        if not report["policy_root_stable"]:
            report["errors"].append({"path": "policy", "error": "POLICY_ROOT_IDENTITY_CHANGED"})
        report["raw_data_bytes"] = budget["raw"]
        report["raw_data_verification_bytes"] = budget["verify_raw"]
        report["rawdata_associations"] = rawdata_associations(report["trees"]["before"]["policy"])
        listing = next((row for row in report["trees"]["before"]["profiles"]
                        if row.get("path") == "profiles" and row.get("kind") == "file"), None)
        if not listing or listing.get("status") != "CAPTURED" or not listing.get("content_b64"):
            raise Incomplete("LOADED_PROFILE_LIST_UNAVAILABLE")
        report["profile_association_reconciliation"] = reconcile_profile_associations(
            base64.b64decode(listing["content_b64"], validate=True), report["rawdata_associations"])
        if not report["profile_association_reconciliation"]["complete"]:
            report["errors"].append({"path": "profiles", "error": "PROFILE_ASSOCIATION_COVERAGE_MISMATCH"})
        for association in report["rawdata_associations"]:
            if association["status"] != "VERIFIED_EXPORT_LINK":
                report["errors"].append({"path": association["profile_path"],
                                         "error": association["status"]})
        report["status"] = "OBSERVED" if not report["errors"] and report["before_after_stable"] else "INCOMPLETE"
        return report
    except Exception as exc:
        report["errors"].append({"path": "capture", "error": f"{type(exc).__name__}:{exc}"})
        if getattr(exc, "diagnostic", None) is not None:
            report["identity_diagnostics"] = [exc.diagnostic]
        report["status"] = "INCOMPLETE"
        report["raw_data_bytes"] = budget["raw"]
        report["raw_data_verification_bytes"] = budget["verify_raw"]
        return report
    finally:
        if root_fd is not None:
            os.close(root_fd)


if __name__ == "__main__":
    print(json.dumps(inventory(), sort_keys=True, separators=(",", ":")))
