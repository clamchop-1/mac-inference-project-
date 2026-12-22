---
name: evidence-preserving-design-checkpoint
description: Reconcile, freeze, and prepare reviewable checkpoints for versioned engineering design packages and their evidence.
---

# Status

**CANDIDATE — draft only; not installed or promoted to the authoritative skill registry.**

# Purpose

Use this workflow when a design package has accumulated correction batches, preservation receipts, traceability artifacts, or an interrupted or inconsistent inventory. Keep design authorship, package freezing, review, and publication as distinct gates.

# Workflow

1. **Reconcile claims against source artifacts.** Verify recorded hashes and actual file inventories before relying on prior summaries. When counts differ, compare the actual entries with the original required failure classes or requirements. Treat combined rows explicitly; do not fabricate placeholder entries to make counts match.
2. **Preserve before correction.** Verify the exact canonical destination, current identity, and file type. Preserve original bytes before editing. Stop when an identity differs from the expected checkpoint or a destination unexpectedly exists.
3. **Correct the smallest authoritative set.** Update the source inventory and each derived traceability, closure, and checkpoint report affected by the correction. Keep historical receipts as contemporaneous evidence; record later reconciliation in a new receipt rather than rewriting the historical account.
4. **Freeze the design before review.** Inventory regular files, reject unapproved nested paths and symlinks, create a content manifest that excludes itself, and verify every entry from bytes. Record the manifest's own digest separately. Do not change the frozen package during review; use an authorized successor for later corrections.
5. **Review with an explicit independence statement.** Read actual frozen artifacts. Distinguish source integrity, static consistency, implementation, execution, runtime qualification, and acceptance. A separated reviewer role in the same agent/model is not independent validation.
6. **Prepare a noncircular checkpoint inventory.** Include exact repository-relative paths, local paths, sizes, SHA-256 hashes, and Git blob identities. Explicitly classify preservation copies and recovery receipts. Include the inventory in the proposed scope while excluding its self-hash from its payload; report its final hash separately.
7. **Respect the authorization boundary.** Preparing a review or checkpoint inventory does not authorize implementation, qualification, external publication, or release of existing holds. Stop after the authorized deliverable.

# Useful invariants

- A reported count is a claim to reconcile, not proof that an artifact is missing.
- Unknown or ambiguous write outcomes require inspection before any retry.
- A content digest verifies bytes; it does not authenticate an issuer or grant authority.
- Static references do not prove runtime behavior or exhaustive reachability.
- No acceptance claim should exceed the evidence actually collected.
