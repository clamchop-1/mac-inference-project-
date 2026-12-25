# Public checkpoint disclosure review

Target is public repository `clamchop-1/mac-inference-project-`, branch `main`. The reviewed payload is the exact path and SHA-256 inventory in `PUBLICATION-INVENTORY.json`; only the listed UTF-8 source, tests, concise reviewed status records, and D2 assignment are in scope. Each selected file is read and content-reviewed before upload.

Excluded: raw Qwen/Codex transcripts; raw runtime start/completion records and stdout/stderr; `xcrun_db`; wheel files, Docker layers, virtual environments, caches, models/weights, temporary artifacts, credentials, tokens, SSH keys, private host configuration, broad continuity files, and unreviewed knowledge-store contents. The public derivation retains relevant identity and status metadata where needed. Sealed local records remain unchanged.

Review limitations: the public repository is treated as public. Manual content review plus bounded checks for credential-like strings is scoped and cannot prove absence of every possible secret or personal detail. Local path-bearing execution profiles and raw process/environment captures are excluded. A GitHub checkpoint is a reviewed scope snapshot, not a full backup or standalone reproduction bundle.
