# One-use operator authorization — Stage A V5-03

Authorization identity: `C4.1.1-V33-ADAPTER-STAGE-A-V5-QUAL-03`.

The operator explicitly authorized exactly one complete fixed AD01–AD10 Stage A V5-03 functional qualification attempt in the current user message. This issuance record is **ISSUED, UNCONSUMED** at creation. A separate compatible execution-context approval is required at the exact launch boundary. The authorization is consumed only if the exact approved command is dispatched after that approval; nonlaunching preflight does not consume it. No retry is authorized.

Binding: independently admitted two-entry review manifest SHA-256 `f6fec6a93cf8a4c9d564a176acda3a77721b22f459f51990f01befe61a3bbdb4`; unchanged proposal SHA-256 `c48856b9e34d86cf007d13475f2852bcce31892c67a5f8930dc5bd0561c90f90`; 13-entry V5-03 package manifest SHA-256 `f3d88d99ca74e48d58bc3271ccbfcf1b0c9b33ad5502a157967062375e48fe04`; six-member execution-input inventory SHA-256 `81c1ea7a014d2291234c52102f904e5195786b08608fe08422c76eaad072ebdc`; exact one-line invocation SHA-256 `39583e2556a47aee1f19f587c20ff3bdd12f31853604ea6da7256d51c3ed5c51` (retained in `exact-invocation.txt`).

Exact execution context: `/bin/zsh`, login enabled, noninteractive `tty=false`, workdir `/private/tmp/c4.1.1-v33-adapter-regressions-v5-03-20261220-attempt-01`, `sandbox_permissions=require_escalated`, no reusable prefix rule requested. Exact evidence destination: `/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/evidence/c4.1.1-v33-adapter-regressions-v5-03-20261220-attempt-01`. The frozen command controls its own `/usr/bin/env -i`, interpreter, phase, input digest, redirections and status publication; it must not be edited or replaced.

Only the complete fixed AD01–AD10 workload is authorized. Arbitrary generated-code execution, extra diagnostics or tests, retries, Stage B, source or deadline changes, production changes, VM/vfkit, privilege changes, network, inference, Qwen delegation, model unloads, Windows operations and qualification hold release are outside scope. Stage A remains unaccepted pending independent functional review; Phase 4D.1B and Track B remain NOT ACCEPTED, Phase 4D.2 and live benchmark inference remain HELD.

Issued at `2026-12-21 04:18:15 UTC` from the operator's explicit message. The original proposed authorization remains unchanged. Preserve this issuance record even if tool approval is denied or preflight fails; record consumption separately only after actual approved dispatch.
