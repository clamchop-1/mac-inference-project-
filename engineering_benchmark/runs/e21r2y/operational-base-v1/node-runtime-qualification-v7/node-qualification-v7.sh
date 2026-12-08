#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

MEDIA=/mnt/nodequal
ARCHIVE="$MEDIA/node.tar"
EXPECTED_ARCHIVE_SHA=2887a787e600588c0bac69748f8544b5627aff1e6957634225e6f59940297d7b
EXPECTED_ARCHIVE_SIZE=31143308
EXPECTED_NODE_SHA=ebaf02f4cae1bc12b64920702fb2eb6691d96345438f4732505d6c0105c52580
PREFIX=/opt/node-v24.23.0
OUT=/var/tmp/e21r2y-node-runtime-qualification-v7
CONFIG_DIR=/etc/e21r2y-nodequal-attempt07
USER_CONFIG="$CONFIG_DIR/user.npmrc"
GLOBAL_CONFIG="$CONFIG_DIR/global.npmrc"
AGENT_USER=clamchop
EXPECTED_UID=1000
AGENT_HOME=$(getent passwd "$AGENT_USER" | cut -d: -f6)
AGENT_GROUP=$(id -gn "$AGENT_USER")
AGENT_CACHE=/var/tmp/e21r2y-nodequal-attempt07-cache
AGENT_WORK=/var/tmp/e21r2y-nodequal-attempt07-work
NODE="$PREFIX/bin/node"
NPM="$PREFIX/bin/npm"
NPX="$PREFIX/bin/npx"
COREPACK="$PREFIX/bin/corepack"
EVIDENCE="$OUT/evidence"
RESULTS="$OUT/results.tsv"
COMMANDS="$OUT/commands.log"
ASSERTION_FILE="$OUT/assertions.log"
QUAL_ASSERTION_FILE="$ASSERTION_FILE"
QUAL_FAILED_ASSERTION=
QUAL_FAILED_EXPECTED=
QUAL_FAILED_ACTUAL=
QUAL_FAILED_REASON=
critical_fail=0
qualification_fail=0

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
    echo 'Run through sudo; authentication-console data is not captured.' >&2
    exit 2
fi
if [[ -e "$OUT" || -L "$OUT" ]]; then
    echo 'FAIL: Attempt-07 evidence path already exists; refusing overwrite.' >&2
    exit 19
fi
mkdir -m 0700 -p "$EVIDENCE"
: > "$RESULTS"
: > "$COMMANDS"
: > "$ASSERTION_FILE"
: > "$OUT/script.stderr"
exec 2>> "$OUT/script.stderr"
source "$MEDIA/qualification-helpers-v7.sh"

record() {
    local name="$1" expected="$2"; shift 2
    local stdout="$EVIDENCE/$name.stdout" stderr="$EVIDENCE/$name.stderr" status
    printf '[%s] $' "$name" >> "$COMMANDS"
    printf ' %q' "$@" >> "$COMMANDS"
    printf '\n' >> "$COMMANDS"
    set +e
    "$@" > "$stdout" 2> "$stderr"
    status=$?
    set -e
    printf '%s\t%s\t%s\n' "$name" "$status" "$expected" >> "$RESULTS"
    printf 'NODEQUAL_STEP=%s EXIT=%s EXPECTED=%s\n' "$name" "$status" "$expected"
    return 0
}

check_result() {
    local name="$1" expected="$2" actual
    actual=$(awk -F '\t' -v n="$name" '$1==n {v=$2} END {print v}' "$RESULTS")
    qual_assert_equal "command_status_$name" "$expected" "$actual" \
        "recorded command exit status must equal its declared expected status"
}

fail_critical() {
    critical_fail=1
    exit "${1:-50}"
}

finalize_evidence() {
    local original_status=$? name status expected stderr_file
    trap - EXIT
    set +e
    {
        echo 'schema=e21r2y-node-runtime-compact-summary/v2'
        echo "finalizer_exit_status=$original_status"
        echo "critical_fail=$critical_fail qualification_fail=$qualification_fail"
        if [[ -n "$QUAL_FAILED_ASSERTION" ]]; then
            echo "last_failed_assertion_name=$QUAL_FAILED_ASSERTION"
            printf 'last_failed_assertion_expected=%q\n' "$QUAL_FAILED_EXPECTED"
            printf 'last_failed_assertion_actual=%q\n' "$QUAL_FAILED_ACTUAL"
            printf 'last_failed_assertion_reason=%q\n' "$QUAL_FAILED_REASON"
        fi
        if [[ $critical_fail -ne 0 ]]; then
            echo 'disposition=FAIL_CLOSED_INTEGRITY_OR_IDENTITY_GATE'
        elif [[ $qualification_fail -ne 0 ]]; then
            echo 'disposition=RUNTIME_QUALIFICATION_INCOMPLETE'
        else
            echo 'disposition=NODE_RUNTIME_AND_UNPRIVILEGED_NPM_QUALIFIED'
        fi
        echo "agent_identity=$AGENT_USER expected_uid=$EXPECTED_UID actual_uid=$(id -u "$AGENT_USER" 2>/dev/null)"
        echo "evidence_directory=$OUT"
        echo '=== versions ==='
        for name in node_version node_platform_arch npm_version npx_version corepack_version; do
            if [[ -f "$EVIDENCE/$name.stdout" ]]; then
                printf '%s=' "$name"; cat "$EVIDENCE/$name.stdout"
            fi
        done
        [[ -f "$EVIDENCE/node-digests.txt" ]] && cat "$EVIDENCE/node-digests.txt"
        echo '=== command results ==='
        cat "$RESULTS"
        echo '=== failed command output ==='
        while IFS=$'\t' read -r name status expected; do
            [[ "$status" == "$expected" ]] && continue
            echo "--- $name status=$status expected=$expected"
            stderr_file="$EVIDENCE/$name.stderr"
            [[ -f "$stderr_file" ]] && { echo 'stderr:'; cat "$stderr_file"; }
        done < "$RESULTS"
        echo '=== failed internal assertions ==='
        if ! grep -q '^FAIL_ASSERTION ' "$ASSERTION_FILE"; then
            echo 'none'
        else
            grep '^FAIL_ASSERTION ' "$ASSERTION_FILE"
        fi
        echo 'Full stdout, stderr, command log, digest pipeline records, and runtime inventory are preserved in the guest evidence directory.'
    } > "$OUT/operator-summary.txt"
    {
        echo "finalizer_exit_status=$original_status"
        echo "critical_fail=$critical_fail qualification_fail=$qualification_fail"
        echo '=== command log ==='; cat "$COMMANDS"
        echo '=== assertions ==='; cat "$ASSERTION_FILE"
        echo '=== results ==='; cat "$RESULTS"
        for stderr_file in "$EVIDENCE"/*.stdout "$EVIDENCE"/*.stderr "$OUT/script.stderr"; do
            [[ -f "$stderr_file" ]] || continue
            echo "--- ${stderr_file##*/}"; cat "$stderr_file"
        done
        [[ -f "$OUT/runtime-files.txt" ]] && { echo '--- runtime-files.txt'; cat "$OUT/runtime-files.txt"; }
        echo "operator_summary=$OUT/operator-summary.txt"
    } > "$OUT/final-evidence.txt"
    echo 'NODEQUAL_GUEST_SUMMARY_BEGIN'
    cat "$OUT/operator-summary.txt"
    echo 'NODEQUAL_GUEST_SUMMARY_END'
}
trap finalize_evidence EXIT

verify_guest_media() {
    local options names expected_names size digest manifest_status
    if ! mountpoint -q "$MEDIA"; then
        qual_fail guest_media_mount 'mounted NODE2430 media' 'not mounted' 'media mount is required'
        return 1
    fi
    options=$(findmnt -no OPTIONS "$MEDIA" 2>&1) || {
        qual_fail guest_media_mount_options 'read-only mount options' "$options" 'findmnt failed'
        return 1
    }
    case ",$options," in
        *,ro,*) qual_pass guest_media_read_only ro "$options" ;;
        *) qual_fail guest_media_read_only ro "$options" 'media must be mounted read-only'; return 1 ;;
    esac
    names=$(find "$MEDIA" -maxdepth 1 -mindepth 1 -printf '%f\n' | sort) || {
        qual_fail guest_media_filenames 'find and sort exit 0' 'command failed' \
            'guest-visible filename enumeration failed'; return 1;
    }
    expected_names=$(printf '%s\n' media.sha256 node-qualification.sh node.tar qualification-helpers-v7.sh shutdown-nodequal.sh | sort)
    if ! qual_assert_equal guest_media_filenames "$expected_names" "$names" \
        'guest-visible media member names must exactly match the qualified v7 set'; then return 1; fi
    if (cd "$MEDIA" && sha256sum -c media.sha256) > "$EVIDENCE/media-manifest.stdout" 2> "$EVIDENCE/media-manifest.stderr"; then
        qual_pass guest_media_manifest 'all manifest members verify' 'all manifest members verify'
    else
        manifest_status=$?
        qual_fail guest_media_manifest 'sha256sum -c exit 0' "exit $manifest_status" \
            'read-only media manifest verification failed'
        return 1
    fi
    size=$(stat -c %s "$ARCHIVE") || {
        qual_fail guest_archive_size 'stat exit 0' 'stat failed' 'archive size could not be read'; return 1;
    }
    local digest_record
    digest_record=$(sha256sum "$ARCHIVE") || {
        qual_fail guest_archive_sha256 'sha256sum exit 0' 'hash command failed' 'archive hashing failed'; return 1;
    }
    digest=${digest_record%% *}
    if ! qual_assert_equal guest_archive_size "$EXPECTED_ARCHIVE_SIZE" "$size" \
        'accepted Node transport size must match'; then return 1; fi
    if ! qual_assert_equal guest_archive_sha256 "$EXPECTED_ARCHIVE_SHA" "$digest" \
        'accepted Node transport digest must match'; then return 1; fi
    printf 'media_mount=%s\nmedia_read_only=PASS\narchive_size=%s\narchive_sha256=%s\n' \
        "$MEDIA" "$size" "$digest"
}

check_runtime_tree() {
    local bad links expected_links path raw target target_expected link_owner link_mode
    local target_owner target_group target_mode target_mode_value
    if [[ ! -d "$PREFIX" || -L "$PREFIX" ]]; then
        qual_fail runtime_prefix 'real directory' "$PREFIX missing or symlink" 'runtime prefix must be a real directory'
        return 1
    fi
    if ! qual_assert_equal runtime_prefix_owner 'root:root' "$(stat -c %U:%G "$PREFIX")" \
        'runtime prefix ownership must remain root-owned'; then return 1; fi
    if [[ ! -f "$NODE" || -L "$NODE" ]]; then
        qual_fail node_executable_type 'regular non-symlink file' "$NODE" 'Node executable must be a regular file'
        return 1
    fi
    links=$(find "$PREFIX" -xdev -type l -printf '%P\n' | sort) || return 1
    expected_links=$(printf '%s\n' bin/corepack bin/npm bin/npx | sort)
    if ! qual_assert_equal runtime_symlink_inventory "$expected_links" "$links" \
        'runtime symlink inventory must contain only the accepted npm/npx/Corepack links'; then return 1; fi

    for path in "$NPM" "$NPX" "$COREPACK"; do
        case "$path" in
            "$NPM") raw='../lib/node_modules/npm/bin/npm-cli.js'; target_expected="$PREFIX/lib/node_modules/npm/bin/npm-cli.js" ;;
            "$NPX") raw='../lib/node_modules/npm/bin/npx-cli.js'; target_expected="$PREFIX/lib/node_modules/npm/bin/npx-cli.js" ;;
            *) raw='../lib/node_modules/corepack/dist/corepack.js'; target_expected="$PREFIX/lib/node_modules/corepack/dist/corepack.js" ;;
        esac
        if [[ ! -L "$path" ]]; then
            qual_fail "symlink_type_${path##*/}" symlink regular-file 'path is not a symlink' 'npm, npx and Corepack entry points must remain symlinks'
            return 1
        fi
        if ! qual_assert_equal "symlink_text_${path##*/}" "$raw" "$(readlink "$path")" \
            'symlink contents must match the accepted relative entry point'; then return 1; fi
        link_owner=$(stat -c %U:%G "$path") || return 1
        link_mode=$(stat -c %a "$path") || return 1
        if ! qual_assert_equal "symlink_owner_${path##*/}" root:root "$link_owner" \
            'symlink inode itself must remain root-owned'; then return 1; fi
        if ! qual_assert_equal "symlink_mode_${path##*/}" 777 "$link_mode" \
            'Linux symlink mode 0777 is expected; target permissions are checked separately'; then return 1; fi
        target=$(readlink -e "$path") || {
            qual_fail "symlink_resolve_${path##*/}" "$target_expected" 'unresolved' 'symlink target must resolve';
            return 1;
        }
        if ! qual_assert_equal "symlink_target_${path##*/}" "$target_expected" "$target" \
            'resolved target must be the exact expected in-prefix entry point'; then return 1; fi
        case "$target" in
            "$PREFIX"/*) qual_pass "symlink_containment_${path##*/}" "$PREFIX/*" "$target" ;;
            *) qual_fail "symlink_containment_${path##*/}" "$PREFIX/*" "$target" 'resolved symlink target escaped runtime prefix'; return 1 ;;
        esac
        target_owner=$(stat -L -c %U:%G "$path") || return 1
        target_mode=$(stat -L -c %a "$path") || return 1
        target_group=$(stat -L -c %G "$path") || return 1
        if ! qual_assert_equal "symlink_target_owner_${path##*/}" root:root "$target_owner" \
            'resolved JavaScript target must remain root-owned'; then return 1; fi
        if ! qual_assert_equal "symlink_target_executable_${path##*/}" yes \
            "$(stat -L -c %A "$path" | grep -q 'x' && echo yes || echo no)" \
            'resolved entry point must be executable by the agent'; then return 1; fi
        target_mode_value=$((8#$target_mode))
        if (( (target_mode_value & 022) != 0 )); then
            qual_fail "symlink_target_write_mode_${path##*/}" 'no group/world write bits' "$target_mode" \
                'resolved target must not be writable by group or other'; return 1
        fi
        [[ -n "$target_group" ]] || return 1
    done

    bad=$(find "$PREFIX" -xdev ! -user root -print -quit) || {
        qual_fail runtime_owner_scan 'find exit 0' 'find failed' 'ownership scan failure is critical'; return 1;
    }
    if [[ -n "$bad" ]]; then
        qual_fail runtime_owner_scan 'all entries root-owned' "$bad" 'runtime contains a non-root-owned entry'; return 1
    fi
    bad=$(find "$PREFIX" -xdev \( -type f -o -type d \) \( -perm -002 -o -perm -020 \) -print -quit) || {
        qual_fail runtime_write_scan 'find exit 0' 'find failed' 'permission scan failure is critical'; return 1;
    }
    if [[ -n "$bad" ]]; then
        qual_fail runtime_write_scan 'no group/world-writable file or directory' "$bad" \
            'runtime file or parent directory permits unauthorized modification'; return 1
    fi
    bad=$(find "$PREFIX" -xdev -type d ! -perm -0005 -print -quit) || return 1
    if [[ -n "$bad" ]]; then
        qual_fail runtime_directory_access 'all directories readable/traversable by agent' "$bad" \
            'runtime directory blocks unprivileged access'; return 1
    fi
    bad=$(find "$PREFIX" -xdev -type f ! -perm -0004 -print -quit) || return 1
    if [[ -n "$bad" ]]; then
        qual_fail runtime_file_read_access 'all files readable by agent' "$bad" \
            'runtime file blocks unprivileged access'; return 1
    fi
    bad=$(find "$PREFIX" -xdev -type f -perm /0111 ! -perm -0001 -print -quit) || return 1
    if [[ -n "$bad" ]]; then
        qual_fail runtime_executable_access 'all executable files executable by agent' "$bad" \
            'runtime executable blocks unprivileged execution'; return 1
    fi
    return 0
}

if [[ -z "$AGENT_HOME" || "$AGENT_USER" == root || "$(id -u "$AGENT_USER")" == 0 ]]; then
    qual_fail agent_account 'existing non-root clamchop account' 'missing or root' \
        'qualification must run as the intended unprivileged identity'
    fail_critical 20
fi

gate() {
    local name="$1"; shift
    if ! "$@"; then
        critical_fail=1
        [[ -n "$QUAL_FAILED_ASSERTION" ]] || qual_fail "$name" pass fail 'critical gate failed; inspect captured command stderr'
        exit 30
    fi
    qual_pass "$name" PASS PASS
}

gate guest_media_verification verify_guest_media
gate runtime_tree_integrity_initial check_runtime_tree

if [[ -e "$CONFIG_DIR" || -L "$CONFIG_DIR" || -e "$AGENT_CACHE" || -L "$AGENT_CACHE" || -e "$AGENT_WORK" || -L "$AGENT_WORK" ]]; then
    qual_fail attempt07_paths_absent absent present \
        'refusing to overwrite existing Attempt-07 config, cache, or work path'
    fail_critical 31
fi
record prepare_config_directory 0 install -d -o root -g root -m 0755 "$CONFIG_DIR"
check_result prepare_config_directory 0 || fail_critical 32
record prepare_user_config 0 install -o root -g root -m 0644 /dev/null "$USER_CONFIG"
check_result prepare_user_config 0 || fail_critical 32
record prepare_global_config 0 install -o root -g root -m 0644 /dev/null "$GLOBAL_CONFIG"
check_result prepare_global_config 0 || fail_critical 32
record prepare_agent_cache_work 0 install -d -o "$AGENT_USER" -g "$AGENT_GROUP" -m 0700 "$AGENT_CACHE" "$AGENT_WORK"
check_result prepare_agent_cache_work 0 || fail_critical 32
if ! qual_assert_equal npm_config_paths_distinct yes "$([[ "$USER_CONFIG" != "$GLOBAL_CONFIG" ]] && echo yes || echo no)" \
    'user and global config paths must be distinct'; then fail_critical 32; fi
if ! qual_assert_equal npm_config_files_empty yes "$([[ ! -s "$USER_CONFIG" && ! -s "$GLOBAL_CONFIG" ]] && echo yes || echo no)" \
    'controlled user and global npm config files must be empty'; then fail_critical 32; fi

AGENT_ENV=("HOME=$AGENT_HOME" "PATH=$PREFIX/bin:/usr/local/bin:/usr/bin:/bin"
    "npm_config_userconfig=$USER_CONFIG" "npm_config_globalconfig=$GLOBAL_CONFIG"
    "npm_config_offline=true" "npm_config_audit=false" "npm_config_fund=false"
    "npm_config_update_notifier=false" "npm_config_cache=$AGENT_CACHE"
    "npm_config_registry=http://127.0.0.1:9/" "NODEQUAL_AGENT_WORK=$AGENT_WORK")
AGENT_COMMAND=(runuser -u "$AGENT_USER" -- env -i "${AGENT_ENV[@]}")
cd "$AGENT_WORK"
if [[ -e "$AGENT_WORK/.npmrc" || -L "$AGENT_WORK/.npmrc" ]]; then
    qual_fail isolated_project_config absent present 'unexpected project config can override controlled npm settings'
    fail_critical 33
fi

record agent_uid 0 "${AGENT_COMMAND[@]}" id -u
record agent_name 0 "${AGENT_COMMAND[@]}" id -un
check_result agent_uid 0 || fail_critical 34
check_result agent_name 0 || fail_critical 34
uid_value=$(cat "$EVIDENCE/agent_uid.stdout")
name_value=$(cat "$EVIDENCE/agent_name.stdout")
if ! qual_assert_equal agent_uid_expected "$EXPECTED_UID" "$uid_value" \
    'Node, npm and npx must run as the intended UID'; then fail_critical 34; fi
if ! qual_assert_equal agent_name_expected "$AGENT_USER" "$name_value" \
    'Node, npm and npx must run as the intended account'; then fail_critical 34; fi
record npm_config_files_access 0 "${AGENT_COMMAND[@]}" bash -c \
    'test -r "$1" && test -r "$2" && test ! -w "$1" && test ! -w "$2"' _ "$USER_CONFIG" "$GLOBAL_CONFIG"
check_result npm_config_files_access 0 || fail_critical 35
record npm_config_file_identity 0 bash -c \
    'test "$(stat -c %U:%G "$1")" = root:root && test "$(stat -c %a "$1")" = 644 && test ! -s "$1" && test "$(stat -c %U:%G "$2")" = root:root && test "$(stat -c %a "$2")" = 644 && test ! -s "$2" && test "$(stat -c %U:%G "$3")" = root:root && test "$(stat -c %a "$3")" = 755' \
    _ "$USER_CONFIG" "$GLOBAL_CONFIG" "$CONFIG_DIR"
check_result npm_config_file_identity 0 || fail_critical 35

record node_version 0 "${AGENT_COMMAND[@]}" "$NODE" --version
record node_platform_arch 0 "${AGENT_COMMAND[@]}" "$NODE" -p 'JSON.stringify({platform:process.platform,arch:process.arch})'
record npm_version 0 "${AGENT_COMMAND[@]}" "$NPM" --userconfig "$USER_CONFIG" --globalconfig "$GLOBAL_CONFIG" --version
record npx_version 0 "${AGENT_COMMAND[@]}" "$NPX" --userconfig "$USER_CONFIG" --globalconfig "$GLOBAL_CONFIG" --version
record corepack_version 0 "${AGENT_COMMAND[@]}" "$COREPACK" --version
record npm_config_user_resolution 0 "${AGENT_COMMAND[@]}" "$NPM" --userconfig "$USER_CONFIG" --globalconfig "$GLOBAL_CONFIG" config get userconfig
record npm_config_global_resolution 0 "${AGENT_COMMAND[@]}" "$NPM" --userconfig "$USER_CONFIG" --globalconfig "$GLOBAL_CONFIG" config get globalconfig
record npm_config_offline_resolution 0 "${AGENT_COMMAND[@]}" "$NPM" --userconfig "$USER_CONFIG" --globalconfig "$GLOBAL_CONFIG" config get offline
record npm_config_registry_resolution 0 "${AGENT_COMMAND[@]}" "$NPM" --userconfig "$USER_CONFIG" --globalconfig "$GLOBAL_CONFIG" config get registry
for check in node_version node_platform_arch npm_version npx_version corepack_version \
            npm_config_user_resolution npm_config_global_resolution \
            npm_config_offline_resolution npm_config_registry_resolution; do
    check_result "$check" 0 || fail_critical 36
done
for row in 'node_version|v24.23.0' 'node_platform_arch|{"platform":"linux","arch":"arm64"}' \
           'npm_version|11.21.3' 'npx_version|11.21.3' 'corepack_version|0.36.0'; do
    IFS='|' read -r name expected <<< "$row"
    if ! qual_single_line_value "value_$name" "$EVIDENCE/$name.stdout" "$expected" \
        "$name output must exactly match the qualified runtime value"; then fail_critical 37; fi
done
for row in "npm_config_user_resolution|$USER_CONFIG" "npm_config_global_resolution|$GLOBAL_CONFIG" \
           'npm_config_offline_resolution|true' 'npm_config_registry_resolution|http://127.0.0.1:9/'; do
    IFS='|' read -r name expected <<< "$row"
    if ! qual_single_line_value "value_$name" "$EVIDENCE/$name.stdout" "$expected" \
        "$name must resolve to the exact isolated offline configuration"; then fail_critical 37; fi
done

record node_shared_libraries 0 "${AGENT_COMMAND[@]}" ldd "$NODE"
check_result node_shared_libraries 0 || fail_critical 38
if grep -q 'not found' "$EVIDENCE/node_shared_libraries.stdout"; then
    qual_fail node_shared_libraries_resolution 'no unresolved libraries' 'not found present' \
        'Node runtime has an unresolved shared library'
    fail_critical 38
fi

gate runtime_tree_integrity_pretest check_runtime_tree
record installed_node_sha256 0 sha256sum "$NODE"
record installed_npm_entry_sha256 0 sha256sum "$PREFIX/lib/node_modules/npm/bin/npm-cli.js"
check_result installed_node_sha256 0 || fail_critical 39
check_result installed_npm_entry_sha256 0 || fail_critical 39
runtime_node_before=$(awk '{print $1}' "$EVIDENCE/installed_node_sha256.stdout")
runtime_npm_before=$(awk '{print $1}' "$EVIDENCE/installed_npm_entry_sha256.stdout")
qual_validate_digest installed_node_digest_format "$runtime_node_before" || fail_critical 39
qual_validate_digest installed_npm_entry_digest_format "$runtime_npm_before" || fail_critical 39

if ! qual_hash_archive_member "$ARCHIVE" node-v24.23.0-linux-arm64/bin/node accepted_archive_node "$EVIDENCE"; then
    fail_critical 40
fi
archive_node_digest="$QUAL_ARCHIVE_DIGEST"
printf 'accepted_archive_node_sha256=%s\ninstalled_node_sha256=%s\ninstalled_npm_entry_sha256=%s\n' \
    "$archive_node_digest" "$runtime_node_before" "$runtime_npm_before" > "$EVIDENCE/node-digests.txt"
if ! qual_assert_equal accepted_archive_node_digest "$EXPECTED_NODE_SHA" "$archive_node_digest" \
    'archive member digest must match its statically verified accepted value'; then fail_critical 41; fi
if ! qual_compare_digests installed_vs_archive_node_digest "$archive_node_digest" "$runtime_node_before"; then
    fail_critical 25
fi

record javascript_filesystem_module_child 0 "${AGENT_COMMAND[@]}" "$NODE" -e '
const assert=require("assert"),fs=require("fs"),path=require("path"),cp=require("child_process");
const root=process.env.NODEQUAL_AGENT_WORK, data=path.join(root,"data.txt"), mod=path.join(root,"sample.cjs");
fs.writeFileSync(data,"offline-ok"); assert.strictEqual(fs.readFileSync(data,"utf8"),"offline-ok");
fs.writeFileSync(mod,"module.exports = 42;\n"); assert.strictEqual(require(mod),42);
const child=cp.spawnSync(process.execPath,["-e","process.stdout.write(\"child-ok\")"],{encoding:"utf8"});
assert.strictEqual(child.status,0); assert.strictEqual(child.stdout,"child-ok");
fs.rmSync(data); fs.rmSync(mod); console.log("filesystem=PASS module=PASS child=PASS");'
check_result javascript_filesystem_module_child 0 || qualification_fail=1

record unprivileged_runtime_modification_denied 0 "${AGENT_COMMAND[@]}" bash -c '
set -e
node_bin=$1; npm_js=$2; bin_dir=$3; probe=$4
[[ ! -w "$node_bin" && ! -w "$npm_js" && ! -w "$bin_dir" ]]
if touch "$probe" 2>/dev/null; then exit 97; fi
printf "node_target_writable=no\nnpm_target_writable=no\nbin_directory_writable=no\nreplacement_probe=denied\n"
' _ "$NODE" "$PREFIX/lib/node_modules/npm/bin/npm-cli.js" "$PREFIX/bin" \
    "$PREFIX/bin/.nodequal-attempt07-replacement-probe"
check_result unprivileged_runtime_modification_denied 0 || {
    [[ ! -e "$PREFIX/bin/.nodequal-attempt07-replacement-probe" ]] || rm -f "$PREFIX/bin/.nodequal-attempt07-replacement-probe"
    critical_fail=1
}
if [[ -e "$PREFIX/bin/.nodequal-attempt07-replacement-probe" ]]; then
    qual_fail unprivileged_replacement_probe absent present 'unprivileged account created a file in protected runtime bin directory'
    rm -f "$PREFIX/bin/.nodequal-attempt07-replacement-probe"
    fail_critical 42
fi

LIFECYCLE="$AGENT_WORK/lifecycle"
MARKER="$LIFECYCLE/markers.txt"
prepare_lifecycle_fixture() {
    mkdir -m 0700 "$LIFECYCLE"
    cat > "$LIFECYCLE/package.json" <<'JSON'
{"name":"e21r2y-offline-lifecycle-attempt07","version":"1.0.0","private":true,
 "scripts":{"preinstall":"node -e \"require('fs').appendFileSync(process.env.NODEQUAL_LIFECYCLE_MARKER,'preinstall\\n')\"",
 "install":"node -e \"require('fs').appendFileSync(process.env.NODEQUAL_LIFECYCLE_MARKER,'install\\n')\"",
 "postinstall":"node -e \"require('fs').appendFileSync(process.env.NODEQUAL_LIFECYCLE_MARKER,'postinstall\\n')\""}}
JSON
    chown -R "$AGENT_USER:$AGENT_GROUP" "$LIFECYCLE"
    chmod 0700 "$LIFECYCLE"
    chmod 0600 "$LIFECYCLE/package.json"
}
record prepare_lifecycle_fixture 0 prepare_lifecycle_fixture
if ! check_result prepare_lifecycle_fixture 0; then
    qualification_fail=1
else
AGENT_ENV+=("NODEQUAL_AGENT_WORK=$AGENT_WORK" "NODEQUAL_LIFECYCLE_MARKER=$MARKER")
AGENT_COMMAND=(runuser -u "$AGENT_USER" -- env -i "${AGENT_ENV[@]}")
record npm_offline_lifecycle 0 "${AGENT_COMMAND[@]}" "$NPM" \
    --userconfig "$USER_CONFIG" --globalconfig "$GLOBAL_CONFIG" \
    install --offline --foreground-scripts --no-audit --no-fund \
    --cache "$AGENT_CACHE" --registry http://127.0.0.1:9/ --prefix "$LIFECYCLE"
check_result npm_offline_lifecycle 0 || qualification_fail=1
record npm_lifecycle_markers 0 "${AGENT_COMMAND[@]}" bash -c \
    '[[ -f "$1" ]] && diff -u <(printf "preinstall\\ninstall\\npostinstall\\n") "$1"' _ "$MARKER"
check_result npm_lifecycle_markers 0 || qualification_fail=1
fi

record final_node_hash 0 sha256sum "$NODE"
record final_npm_entry_hash 0 sha256sum "$PREFIX/lib/node_modules/npm/bin/npm-cli.js"
check_result final_node_hash 0 || fail_critical 43
check_result final_npm_entry_hash 0 || fail_critical 43
final_node_digest=$(awk '{print $1}' "$EVIDENCE/final_node_hash.stdout")
final_npm_digest=$(awk '{print $1}' "$EVIDENCE/final_npm_entry_hash.stdout")
if ! qual_assert_equal node_unchanged_after_tests "$runtime_node_before" "$final_node_digest" \
    'Node executable must remain unchanged through qualification'; then fail_critical 43; fi
if ! qual_assert_equal npm_entry_unchanged_after_tests "$runtime_npm_before" "$final_npm_digest" \
    'npm JavaScript entry point must remain unchanged through qualification'; then fail_critical 43; fi
gate runtime_tree_integrity_final check_runtime_tree
find "$PREFIX" -xdev \( -type f -o -type d -o -type l \) \
    -printf '%u:%g %m %y %p -> %l\n' > "$OUT/runtime-files.txt"

if [[ $critical_fail -ne 0 ]]; then exit 50; fi
if [[ $qualification_fail -ne 0 ]]; then exit 51; fi
exit 0
