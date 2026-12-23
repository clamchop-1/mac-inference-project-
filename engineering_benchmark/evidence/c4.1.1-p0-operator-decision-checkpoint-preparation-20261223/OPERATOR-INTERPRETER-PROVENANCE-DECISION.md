# P0 interpreter provenance exception

**Decision time:** 2026-12-23 20:27:41 UTC, the time this operator assignment was received and recorded.
**Decision provenance:** Operator assignment, “C4.1.1 — Final Operator Decision and Pre-Implementation Checkpoint Preparation.”
**Scope:** The isolated P0 simulated-broker prototype only.

The operator approves this exact existing interpreter:

- Path: `/opt/homebrew/Cellar/python@3.13/3.13.18/Frameworks/Python.framework/Versions/3.13/bin/python3.13`
- Version and architecture: CPython 3.13.18, arm64.
- Expected executable SHA-256: `506f8a19083f841c29a3675a05c66a35a070080571064ac98f9b0ec4615d659d`.

The operator accepts the exact path, version, architecture, executable hash, available local installation metadata, verified isolated environment, and verified dependency closure. The operator expressly supersedes the publisher/signature verification prerequisite for this exact interpreter and this isolated P0 simulated-broker development and testing scope.

This exception does not establish publisher authenticity. It does not approve another interpreter or executable hash, production deployment, real backend qualification, arbitrary generated-code execution, future interpreter upgrades, or retrospective authorization of earlier installation activity. The original requirement and historical evidence remain unchanged.

Current local inspection confirms the recorded executable hash and version; the executable is arm64. Existing local signature evidence is ad hoc and has no TeamIdentifier. Publisher authenticity remains unverified.
