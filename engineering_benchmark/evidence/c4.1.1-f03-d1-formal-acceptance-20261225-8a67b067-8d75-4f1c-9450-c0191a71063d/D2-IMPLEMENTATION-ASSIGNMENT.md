# C4.1.1 — D2 Docker Engine Transport and Configuration Adapter Implementation Assignment

## Objective and boundary

Implement the D2 source layer for the already accepted pure D1 model. This assignment does not qualify or authorize real Docker operations. Initial implementation and tests must use an injected fake transport only. A fresh execution-admission decision is required before any D2 test execution. D1 bootstrap exceptions do not transfer.

## Required work

1. Bind image, workload, authorization, attempt, backend, policy, staged-input, operation, and full container identities through the accepted V2.1 contract. Reject raw model-supplied Docker arguments, shell strings, mounts, environment maps, image references, and network settings.
2. Construct exact Docker Engine API requests from typed, versioned policy data. Keep the four policy categories (security, resources, output, environment) unresolved until selected and independently qualified; fail closed on absent, unresolved, mismatched, unsupported, or inapplicable profiles.
3. Require network `none`, read-only root, exact read-only staged inputs, dedicated bounded writable storage, non-root identity, dropped unnecessary capabilities, no-new-privileges, approved seccomp, no privileged/host namespace/device/socket/broad host mounts, sanitized environment, bounded CPU/memory/process count, restart disabled, and auto-removal disabled. Bind all effective settings to an exact configuration identity.
4. Construct non-TTY attach-stream capture with `log-driver=none`. Establish attach-before-start ordering. Do not silently fall back to the Docker logs endpoint. If API ordering cannot guarantee capture attachment before workload start, fail closed and revise the design before implementation proceeds.
5. Parse Docker multiplexed stdout/stderr framing with bounded frame and buffer sizes. Account separate streams and combined retained bytes exactly. Define malformed/fragmented frame behavior, backpressure, attach interruption, output overflow, and bounded post-termination drain. Overflow must retain a termination-required state and cannot imply termination success.
6. Construct and verify the exact effective environment. Account for image-inherited variables; Docker overrides must not be assumed to remove inherited values. Preserve the distinction between absent and empty values and reject duplicate, unexpected, missing, or changed values.
7. Verify exact daemon epoch and full container identity before every start, observation, signal, evidence association, disposal, or cleanup transition. Configuration mismatch blocks start and quarantines while retaining identity and reservation. Auto-removal remains prohibited.
8. Preserve durable-intent ordering through injected interfaces. Attach and output observations must remain bound to the exact owned container. Seal required evidence before separately authorized disposal. Reconcile ambiguous create/start/wait/terminate/remove without blind replay or touching unrelated containers.

## Initial fake-transport qualification surface

Add pure tests around request construction, typed policy rejection, effective-configuration and environment comparison, attach framing, byte-budget accounting, operation ordering, daemon epoch binding, output disconnect/overflow, and evidence-before-disposal. A fake transport has no real Docker fallback. Do not import or connect a Docker SDK in the initial source-only stage.

## Staged gates

- **D2-S0 source inventory:** enumerate proposed files and exact D1/V2.1 inputs. No runtime.
- **D2-S1 pure implementation:** implement typed Engine request construction and attach parser against the fake transport. Static review must confirm no Docker socket, subprocess, network, or filesystem-write path.
- **D2-S2 pure qualification preparation:** prepare exact method/profile identities only. Execution requires fresh admission and explicit authorization under then-current policy. No unrestricted discovery.
- **D2-S3 separate real-backend design/admission:** resolve policy profiles, interpreter/dependency closure, managed lifecycle owner, deadlines, output/evidence bounds, cleanup and Docker API semantics. This stage needs separate operator authorization and does not inherit D1 exceptions.
- **D2-S4 bounded inert Docker verification:** only after D2-S3 prerequisites and separate runtime authorization; verify exact configuration and transport on harmless synthetic inputs.
- **D2-S5 fixed offline reference preparation and 16-method JCS comparison:** only after prior gates pass, exact profiles are revised and authorized, and reference/environment identities are verified.

## Stop conditions

Stop on an unpinned policy value, uncertain attach ordering, lost stream identity, missing daemon-epoch binding, configuration mismatch, unbounded buffering/storage, unresolved lifecycle ownership, ambiguous external operation, or any need for a real Docker operation during initial implementation. Do not implement a broker, watchdog, lifecycle service, arbitrary execution path, or production integration here.
