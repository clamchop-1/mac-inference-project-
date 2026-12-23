# Candidate engineering lessons — not authoritative policy

Preserve these lessons for later consideration; do not promote them to a skill or policy:

- Working directory is part of the execution contract.
- Test identifiers must resolve under the actual invocation environment.
- Intended execution configuration must match the configuration actually supplied to the runner.
- Loader errors must be distinguished from executed test failures.
- Reported counts must be reconciled against the intended method inventory.
- Where static verification permits, perform import-resolution preflight before consuming a one-time test authorization.
- Keep pure computation tests separate from real-process lifecycle qualification and avoid circular bootstrap dependencies.
- Adjudicate AI reviewer findings against source and evidence, preserving reviewer provenance.
