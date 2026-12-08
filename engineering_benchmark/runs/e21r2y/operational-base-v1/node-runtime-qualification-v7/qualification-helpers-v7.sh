#!/usr/bin/env bash
# Shared, testable assertion and archive digest helpers for Attempt 07.

qual_fail() {
    local name="$1" expected="$2" actual="$3" reason="$4"
    local expected_q actual_q reason_q
    printf -v expected_q '%q' "$expected"
    printf -v actual_q '%q' "$actual"
    printf -v reason_q '%q' "$reason"
    local line="FAIL_ASSERTION name=$name expected=$expected_q actual=$actual_q reason=$reason_q"
    if [[ -n "${QUAL_ASSERTION_FILE:-}" ]]; then
        printf '%s\n' "$line" >> "$QUAL_ASSERTION_FILE"
    fi
    printf '%s\n' "$line" >&2
    QUAL_FAILED_ASSERTION="$name"
    QUAL_FAILED_EXPECTED="$expected"
    QUAL_FAILED_ACTUAL="$actual"
    QUAL_FAILED_REASON="$reason"
    return 1
}

qual_pass() {
    local name="$1" expected="$2" actual="$3"
    if [[ -n "${QUAL_ASSERTION_FILE:-}" ]]; then
        printf 'PASS_ASSERTION name=%s expected=%q actual=%q\n' \
            "$name" "$expected" "$actual" >> "$QUAL_ASSERTION_FILE"
    fi
    return 0
}

qual_assert_equal() {
    local name="$1" expected="$2" actual="$3" reason="$4"
    if [[ "$expected" != "$actual" ]]; then
        qual_fail "$name" "$expected" "$actual" "$reason"
        return 1
    fi
    qual_pass "$name" "$expected" "$actual"
}

qual_validate_digest() {
    local name="$1" value="$2"
    if [[ ! "$value" =~ ^[[:xdigit:]]{64}$ ]]; then
        qual_fail "$name" 'exactly 64 hexadecimal characters' "$value" \
            'SHA-256 field is missing or malformed'
        return 1
    fi
    qual_pass "$name" 'exactly 64 hexadecimal characters' "$value"
}

qual_compare_digests() {
    local name="$1" archive_digest="$2" installed_digest="$3"
    if ! qual_validate_digest "${name}_archive_format" "$archive_digest"; then
        return 1
    fi
    if ! qual_validate_digest "${name}_installed_format" "$installed_digest"; then
        return 1
    fi
    if [[ "$archive_digest" != "$installed_digest" ]]; then
        qual_fail "$name" "$archive_digest" "$installed_digest" \
            'installed Node executable digest differs from the accepted archive member'
        return 1
    fi
    qual_pass "$name" "$archive_digest" "$installed_digest"
}

qual_hash_archive_member() {
    local archive="$1" member="$2" name="$3" evidence_dir="$4"
    local stdout_file="$evidence_dir/$name.sha256.stdout"
    local stderr_file="$evidence_dir/$name.sha256.stderr"
    local line_count digest_field marker
    local -a pipeline_status

    printf 'tar -xOf %q %q | sha256sum\n' "$archive" "$member" \
        > "$evidence_dir/$name.sha256.command"
    set +e
    tar -xOf "$archive" "$member" 2> "$stderr_file" | \
        sha256sum > "$stdout_file" 2>> "$stderr_file"
    pipeline_status=("${PIPESTATUS[@]}")
    set -e

    if [[ "${pipeline_status[0]:-}" != 0 || "${pipeline_status[1]:-}" != 0 ]]; then
        qual_fail "${name}_pipeline" 'tar=0 sha256sum=0' \
            "tar=${pipeline_status[0]:-missing} sha256sum=${pipeline_status[1]:-missing}" \
            'archive extraction or hash command failed; pipeline status is preserved'
        return 1
    fi

    line_count=$(wc -l < "$stdout_file" | tr -d '[:space:]')
    if [[ "$line_count" != 1 ]]; then
        qual_fail "${name}_format" 'one sha256sum output record' \
            "${line_count:-missing} output records" 'hash command output has an unexpected record count'
        return 1
    fi
    IFS=' ' read -r digest_field marker _ < "$stdout_file"
    if [[ "$marker" != '-' ]]; then
        qual_fail "${name}_marker" '-' "${marker:-missing}" \
            'stdin hash output must use the standard sha256sum dash marker'
        return 1
    fi
    if ! qual_validate_digest "${name}_digest_format" "$digest_field"; then
        return 1
    fi
    QUAL_ARCHIVE_DIGEST="$digest_field"
    qual_pass "$name" 'successful extraction and valid stdin SHA-256 record' "$digest_field"
}

qual_single_line_value() {
    local name="$1" file="$2" expected="$3" reason="$4" actual
    if [[ ! -f "$file" ]]; then
        qual_fail "$name" "$expected" 'missing output file' "$reason"
        return 1
    fi
    actual=$(cat -- "$file")
    qual_assert_equal "$name" "$expected" "$actual" "$reason"
}
