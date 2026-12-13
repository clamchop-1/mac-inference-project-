"""Host-side validator for v9 diagnostic records; delegates evidence checks to approved v8."""
import importlib.util
import base64
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
V8_PATH = HERE.parent / "apparmorfs_collector_v8" / "verify_capture_v8.py"
spec = importlib.util.spec_from_file_location("approved_verify_capture_v8", V8_PATH)
v8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v8)


def validate_diagnostics(report):
    diagnostics = report.get("identity_diagnostics")
    mismatch = any(e.get("error", "").endswith("OPENED_POLICY_OBJECT_IDENTITY_MISMATCH")
                   for e in report.get("errors", []))
    if report.get("status") == "INCOMPLETE" and mismatch and not diagnostics:
        raise ValueError("identity mismatch lacks retained diagnostic record")
    if diagnostics is None:
        diagnostics = []
    if type(diagnostics) is not list or (diagnostics and not 1 <= len(diagnostics) <= 8):
        raise ValueError("invalid identity diagnostic list")
    for item in diagnostics:
        if type(item) is not dict or item.get("schema") != "apparmorfs-identity-diagnostic-v1":
            raise ValueError("invalid identity diagnostic schema")
        if item.get("gate") not in ("open_policy_from_parent", "securityfs_root", "identity_operation_failure"):
            raise ValueError("unrecognized identity gate")
        if not isinstance(item.get("architecture"), str) or not item["architecture"]:
            raise ValueError("missing architecture")
        predicates = item.get("predicates")
        failed = item.get("failed_predicate")
        if type(predicates) is not dict or not predicates or type(failed) is not list:
            raise ValueError("missing identity predicate evidence")
        if any(type(value) is not bool for value in predicates.values()):
            raise ValueError("identity predicates must be booleans")
        if item.get("byteorder") not in ("little", "big") or item.get("c_long_bits") not in (32, 64):
            raise ValueError("missing statfs ABI evidence")
        expected = item.get("expected")
        if type(expected) is not dict:
            raise ValueError("missing expected identity")
        if item["gate"] == "identity_operation_failure":
            operations = {"parent_fstat": "fstat", "parent_fd_path": "proc_fd_readlink",
                "parent_mount_identity": "proc_mount_observation", "policy_lstat": "newfstatat",
                "policy_readlink": "readlinkat", "opened_fstat": "fstat",
                "opened_fd_path": "proc_fd_readlink", "link_recheck_lstat": "newfstatat",
                "link_recheck_readlink": "readlinkat", "securityfs_root_open": "openat",
                "securityfs_root_fstat": "fstat", "securityfs_root_mount": "proc_mount_observation",
                "securityfs_root_fd_path": "proc_fd_readlink", "securityfs_root_mount_id": "proc_fdinfo_mount_id",
                "parent_mount_id": "proc_fdinfo_mount_id", "policy_mount_id": "proc_fdinfo_mount_id"}
            stage, operation = item.get("stage"), item.get("operation")
            result = item.get("operation_result")
            if (operations.get(stage) != operation or type(result) is not dict or
                    set(predicates) != {"operation_succeeded"} or predicates["operation_succeeded"] is not False):
                raise ValueError("malformed failed identity operation evidence")
            attempted, syscall_attempted = result.get("attempted"), result.get("syscall_attempted")
            if attempted is not True or type(syscall_attempted) is not bool or type(result.get("error_type")) is not str:
                raise ValueError("failed identity operation result is incomplete")
            if syscall_attempted:
                if result.get("return_value") != -1 or type(result.get("errno")) is not int or result["errno"] <= 0:
                    raise ValueError("failed identity syscall return and errno do not reconcile")
            elif result.get("return_value") is not None or result.get("errno") is not None:
                raise ValueError("unattempted identity operation has syscall result")
            derived = {"operation_succeeded": False}
        elif item["gate"] == "securityfs_root":
            observed = item.get("observed")
            if type(observed) is not dict or set(predicates) != {"mount_type", "mountpoint", "path", "fs_magic"}:
                raise ValueError("missing securityfs root observation")
            fs = item.get("fstatfs")
            actual_magic = _fstatfs_magic(fs, item["byteorder"]) if fs is not None else None
            if fs is None:
                _validate_failed_fstatfs(item.get("syscall_error"), item.get("c_long_bits"))
            derived = {"mount_type": observed.get("mount_type") == expected.get("mount_type"),
                       "mountpoint": observed.get("mountpoint") == expected.get("mountpoint"),
                       "path": observed.get("path") == expected.get("path"),
                       "fs_magic": actual_magic == expected.get("fs_magic")}
        elif item["gate"] == "open_policy_from_parent":
            parent = item.get("parent_descriptor")
            if type(parent) is not dict:
                raise ValueError("missing parent identity")
            fs = item.get("parent_fstatfs")
            actual_magic = _fstatfs_magic(fs, item["byteorder"])
            parent_error = item.get("parent_fstatfs_error")
            if actual_magic is None:
                _validate_failed_fstatfs(parent_error, item.get("c_long_bits"))
            if set(predicates) == {"mount_type", "mountpoint", "fs_magic", "path"}:
                derived = {"mount_type": parent.get("mount_type") == expected.get("parent_mount_type"),
                           "mountpoint": parent.get("mountpoint") == expected.get("parent_mountpoint"),
                           "fs_magic": actual_magic == expected.get("parent_fs_magic"),
                           "path": parent.get("path") == expected.get("parent_path")}
            else:
                for key, expected_value in (("mount_type", expected.get("parent_mount_type")),
                                            ("mountpoint", expected.get("parent_mountpoint")),
                                            ("path", expected.get("parent_path"))):
                    if parent.get(key) != expected_value:
                        raise ValueError("parent identity contradicts expected values")
                if actual_magic != expected.get("parent_fs_magic"):
                    raise ValueError("parent filesystem magic contradicts expected value")
                derived = _derive_open_policy_diagnostic(item, predicates, expected)
        else:
            raise ValueError("unrecognized identity gate")
        if predicates != derived:
            raise ValueError("identity predicate values contradict retained observations")
        if not failed or set(failed) != {key for key, value in predicates.items() if value is not True}:
            raise ValueError("failed predicates do not reconcile")
    for phase in ("before", "after"):
        identity = report.get("policy_root_" + phase)
        if identity is not None:
            if type(identity) is not dict:
                raise ValueError("malformed policy root identity")
            before = {"device": identity.get("link_device"), "inode": identity.get("link_inode"),
                      "target": identity.get("link_target")}
            after = identity.get("link_after_open")
            if type(after) is not dict or after != before:
                raise ValueError("successful policy link stability lacks matching before/after identity")


def stat_is_dir(mode):
    return type(mode) is int and (mode & 0o170000) == 0o040000


def _derive_open_policy_diagnostic(item, predicates, expected):
    if set(predicates) == {"link_is_symlink"}:
        link = item.get("link_lstat")
        if type(link) is not dict:
            raise ValueError("policy link lstat evidence is missing")
        return {"link_is_symlink": type(link.get("mode")) is int and
                (link["mode"] & 0o170000) == 0o120000}
    if set(predicates) == {"link_target_pattern", "link_target_inode_matches_lstat"}:
        link, target = item.get("link_lstat"), item.get("link_target")
        if type(link) is not dict or not isinstance(target, str):
            raise ValueError("policy link target evidence is missing")
        match = re.fullmatch(r"apparmorfs:\[([0-9]+)\]", target)
        inode = int(match.group(1)) if match else None
        if item.get("link_target_inode") != inode:
            raise ValueError("rendered link inode contradicts target text")
        return {"link_target_pattern": match is not None,
                "link_target_inode_matches_lstat": bool(match and type(link.get("inode")) is int
                    and inode == link["inode"])}
    if set(predicates) == {"link_target_pattern", "link_target_inode_matches_lstat", "open_policy_succeeded"}:
        link, target, opened = item.get("link_lstat"), item.get("link_target"), item.get("open_policy")
        if type(link) is not dict or not isinstance(target, str) or type(opened) is not dict:
            raise ValueError("policy link open evidence is missing")
        _validate_open_result(opened)
        match = re.fullmatch(r"apparmorfs:\[([0-9]+)\]", target)
        inode = int(match.group(1)) if match else None
        if item.get("link_target_inode") != inode:
            raise ValueError("rendered link inode contradicts target text")
        return {"link_target_pattern": match is not None,
                "link_target_inode_matches_lstat": bool(match and type(link.get("inode")) is int
                    and inode == link["inode"]),
                "open_policy_succeeded": opened.get("return_value") == "fd"}
    if set(predicates) == {"is_directory", "path_pattern", "rendered_inode_matches_fstat",
                          "fstatfs_succeeded", "fs_magic"}:
        desc = item.get("opened_descriptor")
        if type(desc) is not dict:
            raise ValueError("opened descriptor identity is missing")
        fs = desc.get("fstatfs")
        actual_magic = _fstatfs_magic(fs, item["byteorder"])
        if fs is None:
            if "opened_fstatfs_error" not in item:
                raise ValueError("opened fstatfs failure lacks syscall evidence")
            _validate_failed_fstatfs(item["opened_fstatfs_error"], item.get("c_long_bits"))
        elif "opened_fstatfs_error" in item:
            raise ValueError("opened fstatfs contains both success and failure evidence")
        path_match = re.fullmatch(r"apparmorfs:\[([0-9]+)\]", str(desc.get("path", "")))
        return {"is_directory": stat_is_dir(desc.get("mode")),
                "path_pattern": path_match is not None,
                "rendered_inode_matches_fstat": bool(path_match and type(desc.get("inode")) is int
                    and int(path_match.group(1)) == desc["inode"]),
                "fstatfs_succeeded": type(fs) is dict and fs.get("return_value") == 0,
                "fs_magic": actual_magic == expected.get("opened_fs_magic")}
    if set(predicates) == {"link_device_unchanged", "link_inode_unchanged", "link_target_unchanged"}:
        before, after = item.get("link_lstat"), item.get("link_after_open")
        if type(before) is not dict or type(after) is not dict:
            raise ValueError("link stability evidence is missing")
        return {"link_device_unchanged": before.get("device") == after.get("device"),
                "link_inode_unchanged": before.get("inode") == after.get("inode"),
                "link_target_unchanged": item.get("link_target") == after.get("target")}
    raise ValueError("unknown identity predicate set")


def _fstatfs_magic(observation, byteorder):
    if type(observation) is not dict or observation.get("syscall") != "fstatfs":
        return None
    if type(observation.get("return_value")) is not int or type(observation.get("errno")) is not int:
        raise ValueError("malformed fstatfs syscall result")
    if observation["return_value"] != 0:
        if observation["errno"] == 0 or "fs_magic" in observation:
            raise ValueError("failed fstatfs result is inconsistent")
        return None
    raw_hex = observation.get("struct_f_type_raw_hex")
    if (observation["errno"] != 0 or observation.get("struct_f_type_offset") != 0 or
            observation.get("struct_f_type_width") != 8 or not isinstance(raw_hex, str) or
            not re.fullmatch(r"[0-9a-f]{16}", raw_hex)):
        raise ValueError("malformed fstatfs ABI evidence")
    raw = bytes.fromhex(raw_hex)
    signed = int.from_bytes(raw, byteorder=byteorder, signed=True)
    magic = signed & 0xFFFFFFFF
    if observation.get("struct_f_type_signed") != signed or observation.get("fs_magic") != magic:
        raise ValueError("fstatfs decoded value contradicts raw bytes")
    return magic


def _validate_failed_fstatfs(record, word_bits):
    if type(record) is not dict or record.get("syscall") != "fstatfs":
        raise ValueError("missing fstatfs syscall error record")
    if record.get("syscall_attempted") is True:
        if record.get("return_value") != -1 or type(record.get("errno")) is not int or record["errno"] <= 0:
            raise ValueError("fstatfs return value and errno do not reconcile")
    elif record.get("syscall_attempted") is False:
        diagnostic = record.get("diagnostic")
        if (word_bits == 64 or record.get("return_value") is not None or record.get("errno") is not None or
                type(diagnostic) is not dict or diagnostic.get("failed_predicate") != "c_long_bits == 64"):
            raise ValueError("unattempted fstatfs lacks ABI evidence")
    else:
        raise ValueError("fstatfs syscall attempt state missing")


def _validate_open_result(record):
    if record.get("syscall") != "openat":
        raise ValueError("missing openat syscall identity")
    if record.get("return_value") == "fd":
        if record.get("errno") != 0:
            raise ValueError("successful openat has inconsistent errno")
    elif (record.get("return_value") != -1 or type(record.get("errno")) is not int or
          record["errno"] <= 0):
        raise ValueError("failed openat lacks errno")


def verify(wire):
    verified = v8.verify(wire)
    try:
        report_bytes = v8.frames.decode(wire)["compat/observations.json"]
        report = json.loads(report_bytes, object_pairs_hook=v8._unique_json)
    except Exception as exc:
        raise ValueError("cannot reconstruct v9 diagnostic report") from exc
    validate_diagnostics(report)
    return verified


def _missing_paths(value, prefix):
    found = []
    if type(value) is dict:
        for key, child in value.items():
            found.extend(_missing_paths(child, prefix + "." + key if prefix else key))
    elif value is None:
        found.append(prefix)
    return found


def _identity_comparison(item):
    predicate = item.get("failed_predicate")
    expected, observed = item.get("expected", {}), item.get("observed", {})
    fs, obj = expected.get("filesystem", {}), expected.get("object", {})
    if predicate == "opened_device_inode_matches_entry_lstat":
        left = [obj.get("device"), obj.get("inode")]
        right_obj = observed.get("opened_descriptor") or {}
        right = [right_obj.get("device"), right_obj.get("inode")]
        return left, right
    if predicate == "mount_id_matches_expected":
        return fs.get("mount_id"), observed.get("mount_id")
    if predicate in ("directory_device_matches_expected", "opened_device_matches_expected_filesystem"):
        descriptor = observed.get("opened_descriptor") or observed.get("directory_before") or {}
        return fs.get("device"), descriptor.get("device")
    if predicate == "filesystem_magic_matches_expected":
        actual = observed.get("filesystem_magic")
        if actual is None:
            actual = (observed.get("fstatfs") or {}).get("fs_magic")
        return fs.get("magic"), actual
    if predicate == "directory_identity_stable_during_walk":
        before = obj
        after = observed.get("directory_after") or {}
        fields = ("device", "inode", "mtime_ns", "ctime_ns")
        return [before.get(field) for field in fields], [after.get(field) for field in fields]
    if predicate == "descriptor_identity_stable_during_read":
        before = observed.get("opened_descriptor") or {}
        after = observed.get("after_descriptor") or {}
        fields = ("device", "inode", "mtime_ns", "ctime_ns")
        return [before.get(field) for field in fields], [after.get(field) for field in fields]
    return None


def validate_traversal_diagnostics(report):
    if report.get("schema") != "apparmor-baseline-inventory-v3":
        raise ValueError("unknown v10 inventory schema")
    diagnostics = report.get("traversal_diagnostics")
    if diagnostics is None:
        diagnostics = []
    if type(diagnostics) is not list or len(diagnostics) > 4096:
        raise ValueError("traversal diagnostic inventory exceeds bound")
    errors = report.get("errors")
    if type(errors) is not list or len(errors) > 8192:
        raise ValueError("malformed traversal error inventory")
    referenced = []
    operations = {"fstat", "openat", "newfstatat", "readlinkat", "proc_fdinfo_mount_id",
                  "fstatfs", "getdents64", "read", "entry_operation", "fstatat"}
    for index, item in enumerate(diagnostics):
        if type(item) is not dict or item.get("schema") != "apparmorfs-traversal-diagnostic-v1":
            raise ValueError("invalid traversal diagnostic schema")
        if not isinstance(item.get("stage"), str) or not item["stage"]:
            raise ValueError("traversal diagnostic stage missing")
        if item.get("phase") not in ("before", "after", "unknown"):
            raise ValueError("invalid traversal observation phase")
        path, path_disposition = item.get("path"), item.get("path_disposition")
        if path_disposition == "SAFE_RELATIVE_PATH":
            if (type(path) is not str or path.startswith("/") or "\\\\" in path or
                    any(part in ("", ".", "..") for part in path.split("/")) or
                    len(path) > 512 or any(ord(c) < 0x20 for c in path)):
                raise ValueError("unsafe traversal diagnostic path")
        elif path is not None or path_disposition != "PATH_UNAVAILABLE_OR_UNSAFE":
            raise ValueError("unavailable traversal path lacks explicit disposition")
        op = item.get("operation")
        if (type(op) is not dict or op.get("name") not in operations or
                op.get("attempted") is not True or type(op.get("syscall_attempted")) is not bool):
            raise ValueError("traversal operation record missing")
        if op["syscall_attempted"]:
            if op.get("return_value") != -1 or type(op.get("errno")) is not int or op["errno"] <= 0:
                raise ValueError("traversal syscall result and errno do not reconcile")
        elif op.get("return_value") is not None or op.get("errno") is not None:
            raise ValueError("non-syscall traversal failure has syscall result")
        if type(item.get("expected")) is not dict or type(item.get("observed")) is not dict:
            raise ValueError("expected/observed traversal identity missing")
        filesystem = item["expected"].get("filesystem")
        object_identity = item["expected"].get("object")
        if (type(filesystem) is not dict or not {"device", "mount_id", "magic"} <= set(filesystem) or
                type(object_identity) is not dict or not {"device", "inode"} <= set(object_identity)):
            raise ValueError("required expected filesystem and object identity keys missing")
        if not isinstance(item.get("failed_predicate"), str) or not item["failed_predicate"]:
            raise ValueError("exact failed traversal predicate missing")
        predicate = item.get("predicate_evidence")
        if type(predicate) is not dict or predicate.get("relation") != "equals":
            raise ValueError("traversal predicate evidence malformed")
        if (predicate.get("expected_identity") != item["expected"] or
                predicate.get("observed_identity") != item["observed"]):
            raise ValueError("predicate evidence is not bound to retained identities")
        syscall_failed = op.get("error_type") is not None
        matched = None if syscall_failed else predicate.get("expected") == predicate.get("observed")
        if predicate.get("matched") is not matched or matched is True:
            raise ValueError("traversal failed predicate contradicts observations")
        derived = _identity_comparison(item)
        if derived is not None and (predicate.get("expected"), predicate.get("observed")) != derived:
            raise ValueError("failed predicate values do not derive from retained identity fields")
        if derived is None and not (predicate.get("expected") is True and predicate.get("observed") is False):
            raise ValueError("non-identity failure predicate must record an expected-success/observed-failure pair")
        unavailable = _missing_paths(item["expected"], "expected") + _missing_paths(item["observed"], "observed")
        if (type(item.get("unavailable_fields")) is not list or
                sorted(item["unavailable_fields"]) != sorted(unavailable)):
            raise ValueError("missing identity evidence lacks explicit field disposition")
        expected_disposition = "PARTIAL_IDENTITY_UNAVAILABLE" if unavailable else "COMPLETE"
        if item.get("identity_evidence_disposition") != expected_disposition:
            raise ValueError("identity evidence disposition contradicts missing fields")
        counts = item.get("counts")
        if type(counts) is not dict or set(counts) != {"reported_bytes", "observed_bytes", "retained_bytes"}:
            raise ValueError("traversal byte accounting missing")
        for key, value in counts.items():
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError("invalid traversal byte count")
        observed_count, retained_count = counts["observed_bytes"], counts["retained_bytes"]
        if observed_count is not None and retained_count is not None and retained_count > observed_count:
            raise ValueError("retained bytes exceed observed bytes")
    for error in errors:
        if type(error) is not dict:
            raise ValueError("malformed traversal error")
        message = error.get("error", "")
        if isinstance(message, str) and message.startswith("IDENTITY_DIAGNOSTIC:"):
            index = error.get("diagnostic_index")
            if type(index) is not int or index < 0 or index >= len(diagnostics):
                raise ValueError("identity error is not bound to a diagnostic")
            if error.get("path") != diagnostics[index].get("path"):
                raise ValueError("identity error path differs from diagnostic path")
            referenced.append(index)
        elif isinstance(message, str) and message in {
                "MOUNT_BOUNDARY_CROSSED", "FILESYSTEM_DEVICE_CHANGED",
                "FILESYSTEM_MAGIC_CHANGED", "DIRECTORY_IDENTITY_CHANGED", "IDENTITY_CHANGED"}:
            raise ValueError("legacy unstructured identity failure is prohibited")
    if sorted(referenced) != list(range(len(diagnostics))):
        raise ValueError("traversal diagnostics and error references do not reconcile")
    if report.get("status") == "OBSERVED" and (diagnostics or errors):
        raise ValueError("successful qualification contains traversal errors")
    trees = report.get("trees")
    if type(trees) is not dict:
        if report.get("status") == "OBSERVED":
            raise ValueError("successful report lacks observation trees")
        return
    for phase in ("before", "after"):
        phase_trees = trees.get(phase)
        if type(phase_trees) is not dict:
            if report.get("status") == "OBSERVED":
                raise ValueError("successful report lacks an observation phase")
            continue
        for label, rows in phase_trees.items():
            if type(rows) is not list or len(rows) > 4096:
                raise ValueError("malformed observation rows")
            for row in rows:
                if type(row) is not dict or row.get("kind") != "file":
                    continue
                reported, observed, retained = (row.get("reported_bytes"), row.get("observed_bytes"),
                                                row.get("retained_bytes"))
                if any(type(value) is not int or value < 0 for value in (reported, observed, retained)):
                    raise ValueError("file evidence lacks consistent byte counts")
                if retained > observed:
                    raise ValueError("retained file bytes exceed observed bytes")
                raw_key = "raw_data_b64" if "raw_data_b64" in row else (
                    "content_b64" if "content_b64" in row else
                    "partial_data_b64" if "partial_data_b64" in row else
                    "partial_content_b64" if "partial_content_b64" in row else None)
                retained_data = None
                if raw_key is not None:
                    try:
                        retained_data = base64.b64decode(row[raw_key], validate=True)
                    except Exception as exc:
                        raise ValueError("retained file content is malformed") from exc
                    if len(retained_data) != retained:
                        raise ValueError("retained file byte count does not match content")
                elif retained != 0:
                    raise ValueError("retained byte count lacks content bytes")
                status = row.get("status")
                if status == "CAPTURED":
                    if type(row.get("size")) is not int or row["size"] != observed:
                        raise ValueError("complete observed byte count does not match size")
                    if not isinstance(row.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
                        raise ValueError("complete file digest is missing")
                    if retained_data is not None and len(retained_data) == observed and hashlib.sha256(retained_data).hexdigest() != row["sha256"]:
                        raise ValueError("retained complete file digest mismatch")
                else:
                    if retained_data is not None and "retained_sha256" in row:
                        if hashlib.sha256(retained_data).hexdigest() != row["retained_sha256"]:
                            raise ValueError("retained partial digest mismatch")
                    if retained_data is not None and len(retained_data) == observed and "partial_sha256" in row:
                        if hashlib.sha256(retained_data).hexdigest() != row["partial_sha256"]:
                            raise ValueError("observed partial digest mismatch")
                    if status == "INCOMPLETE_READ_LIMIT":
                        if row.get("byte_limit") != observed or observed <= 0 or not row.get("partial_sha256"):
                            raise ValueError("bounded read evidence is inconsistent")


def verify_v10(wire):
    try:
        artifacts = v8.frames.decode(wire)
        if set(artifacts) != {"compat/observations.json"}:
            raise ValueError("unexpected artifact set")
        report = json.loads(artifacts["compat/observations.json"], object_pairs_hook=v8._unique_json)
    except Exception as exc:
        raise ValueError("v10 report reconstruction failed") from exc
    if report.get("schema") != "apparmor-baseline-inventory-v3":
        raise ValueError("unknown v10 collector schema")
    validate_diagnostics(report)
    validate_traversal_diagnostics(report)
    legacy = dict(report, schema="apparmor-baseline-inventory-v2")
    legacy_wire = v8.frames.encode({"compat/observations.json":
        json.dumps(legacy, sort_keys=True, separators=(",", ":")).encode("utf-8")})
    verified = v8.verify(legacy_wire)
    verified["schema"] = "apparmor-baseline-inventory-v3"
    if report.get("status") == "OBSERVED":
        if verified["host_verification"].get("qualification_eligible") is not True:
            raise ValueError("v10 complete report is not eligible under v8 invariants")
    else:
        verified["host_verification"] = {"status": "VERIFIED_INCOMPLETE_COLLECTION",
            "qualification_eligible": False, "reason": "v10 evidence is incomplete"}
    return verified


verify = verify_v10


if __name__ == "__main__":
    raise SystemExit("use verify(wire) with retained envelope bytes")
