# Candidate engineering lessons — not authoritative policy

- Avoid circular qualification dependencies by separating pure computation tests from real-process lifecycle qualification.
- Distinguish deterministic unit-test qualification from real-process integration qualification.
- Use narrowly scoped, operator-approved bootstrap procedures with fixed inventories and no retry after ambiguous or failed attempts.
- An unqualified supporting utility should not block unrelated safe engineering work when the latter has its own bounded, reviewed execution path.
- Adjudicate AI reviewer findings against actual source and evidence, preserving uncertainty and provenance.
- Verify the actual working directory and import path in the exact launch invocation; a correct inventory does not compensate for an incorrect execution context.

All lessons remain CANDIDATE. No skill or execution policy was changed or promoted.
