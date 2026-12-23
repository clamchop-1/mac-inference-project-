# Operator decision record — P0 interpreter, timestamp profile, environment retention

**Decision time:** 2026-12-23T19:25:39Z (UTC, actual wall clock at reconciliation)
**Source of authority:** the operator's "C4.1.1 — Qwen4 Focused Review Reconciliation and P0 Readiness Closure" assignment, submitted 2026-12-23.
**Recorded by:** Qwen4 focused review reconciliation.
**Authority status:** This record is the durable trace of an operator decision stated in the assignment text. It is not a historical authorization token.

## Scope of this decision

Three decisions are recorded. Each is scoped to the isolated P0 simulated-broker prototype only.

### 1. Interpreter selection — APPROVED

CPython 3.13.18 arm64 is the selected interpreter for the isolated P0 simulated-broker prototype.

| Field | Value |
|---|---|
| Path | `/opt/homebrew/Cellar/python@3.13/3.13.18/Frameworks/Python.framework/Versions/3.13/bin/python3.13` |
| Expected executable SHA-256 | `506f8a19083f841c29a3675a05c66a35a070080571064ac98f9b0ec4615d659d` |
| Architecture | arm64 |

This decision supersedes the earlier proposed CPython 3.12.x requirement for this specific prototype. Supersession scope and surviving requirement text are in `INTERPRETER-SUPERSESSION-RECORD.md`.

The five approved dependencies and the verified offline wheelhouse are unchanged by this decision.

### 2. Restricted UTC timestamp profile — APPROVED

`YYYY-MM-DDTHH:MM:SS.sssZ`

Gregorian years 0001–9999; uppercase `T` and `Z`; valid calendar dates; seconds 00–59; exactly three fractional digits; UTC only; no leap-second representations; no normalization of invalid input.

This is an intentional project-specific restriction. It narrows RFC 3339; it does not redefine RFC 3339 and makes no claim that RFC 3339 disallows leap seconds.

### 3. Existing environment retention — APPROVED, conditional

The existing isolated `.venv-p0` environment is approved for retention, conditional on verification of its current integrity and suitability.

That verification was performed during this reconciliation and is recorded in `ENVIRONMENT-VERIFICATION-CURRENT.json` and `D1-CORRECTION-RECEIPT.json`.

This approval does **not** retrospectively establish compliance with the original preflight ordering. The historical process deviation remains retained and dispositioned separately in `D3-SUPERSEDING-DISPOSITION.json`.

## Explicit non-authorizations

These decisions do not authorize, and must not be cited as authorizing:

- P0 implementation
- workload execution
- backend qualification
- production changes
- VM experiments
- live benchmark inference
- execution authorization issuance

## Explicit integrity statements

- No historical approval token is fabricated by this record.
- No approval is backdated. The decision time above is the actual time of the assignment that granted it.
- No claim is made that this decision retroactively authorizes earlier actions. In particular, the `.venv-p0` creation and pip installation recorded in `ENVIRONMENT-INSTALLATION-RECEIPT.json` occurred **before** this approval and remain unauthorized by it.
- The Homebrew executable's publisher/signature chain was not independently verified during this reconciliation. The operator decision selects the interpreter; it does not establish supply-chain provenance for the Homebrew distribution.

## Digests recorded

Recorded digests were validated as exactly 64 hexadecimal characters via `runner.evidence_integrity_v1.validate_sha256` before inclusion.