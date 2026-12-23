# Interpreter supersession record — scoped, version-bound

**Status:** SUPERSESSION ESTABLISHED for the P0 simulated-broker prototype only.
**Bound to:** `OPERATOR-DECISION-RECORD.md`, decision time 2026-12-23T19:25:39Z.
**Historical artifacts:** preserved unmodified. Nothing in this record edits any requirement text below.

## Approved replacement

CPython 3.13.18 arm64 at `/opt/homebrew/Cellar/python@3.13/3.13.18/Frameworks/Python.framework/Versions/3.13/bin/python3.13`, expected executable SHA-256 `506f8a19083f841c29a3675a05c66a35a070080571064ac98f9b0ec4615d659d`.

## Exact original requirements superseded

Four distinct stale 3.12.x requirements were located by direct inspection. All four are preserved as historical text; none was edited.

| # | Artifact | SHA-256 | Requirement text | Status after this record |
|---|---|---|---|---|
| R1 | `assignment-drafts/c4.1.1-unified-execution-contract-broker-design-v2.1-20261223/P0-ASSIGNMENT-V2.1.md` | `2d92e8dcaa4d90ea988358abc2bdb48931d51114a17bfc48dc7c1cd4d3e004ef` | Prerequisite 1: "Separately authorize installation/acquisition of the exact CPython 3.12.x security-patched arm64 interpreter and record its verified digest." | SUPERSEDED for P0 |
| R2 | `assignment-drafts/.../P0-ASSIGNMENT-V2.1.md` (same file) | `2d92e8dcaa4d90ea988358abc2bdb48931d51114a17bfc48dc7c1cd4d3e004ef` | Prerequisite 2: "…a hash-verified CPython 3.12 wheelhouse; no complete compatible offline wheelhouse is currently available." | SUPERSEDED for P0; wheelhouse requirement itself remains mandatory, re-bound to 3.13 |
| R3 | `assignment-drafts/.../V2.1-IMPLEMENTATION-PREREQUISITES.md` | `8e3f3d988ad143ba6895b6f9cf22ab25610489b81b7e7e5a18bedca7b6dd7c41` | "The proposed runtime remains CPython 3.12.x on Apple Silicon… Do not silently use 3.13 or another version." | SUPERSEDED for P0; note the explicit prohibition on 3.13 is the direct conflict this record resolves |
| R4 | `assignment-drafts/.../V2.1-IMPLEMENTATION-PREREQUISITES.md` (same file) | `8e3f3d988ad143ba6895b6f9cf22ab25610489b81b7e7e5a18bedca7b6dd7c41` | "Proposed exact core closure for CPython 3.12" table, including a `typing-extensions 4.16.0` row. | SUPERSEDED for P0; table is superseded in both version target and membership |

Two further artifacts state the unavailability of 3.12.x as an observation rather than a requirement. They are recorded for completeness and are not superseded, because they assert a historical fact that remains true:

| # | Artifact | SHA-256 | Text | Disposition |
|---|---|---|---|---|
| O1 | `assignment-drafts/.../V2.1-REVIEW-HANDOFF.md` | `7ef4a394f9e67a4a3a6133a277ea421690a721fbe186b73aa2f23e7da8d40a86` | "CPython 3.12.x and a complete verified offline dependency wheelhouse are unavailable locally." | NOT superseded. Historical observation, still accurate. |
| O2 | `assignment-drafts/.../SIMULATED-PROTOTYPE-SPECIFICATION.md` | `762ba68e02c544f22d0840e751c02be5c5b6bd453cb2f08e6d04e66161d81af1` | "Prefer project-supported Python 3.11+ if operator confirms" | NOT superseded. 3.13.18 satisfies the 3.11+ preference it states. |

`OPEN-DECISIONS-V2.md` (`7e78aa6a72667b5f945104d2d65865fe6c1b4ea376c71b32ba9e4efc887289c6`) also carries the version decision as an open item. It is not a requirement and is not edited; this record closes that open decision for P0 scope only.

## Technical compatibility evidence

Independently verified during this reconciliation from the wheelhouse at `c4.1.1-p0-prerequisite-closure-20261223/wheelhouse/` and `P0-REQUIREMENTS-LOCK.txt`:

| Distribution | Wheel tag | `Requires-Python` | Compatible with 3.13.18 arm64 |
|---|---|---|---|
| jsonschema 4.26.0 | `py3-none-any` | >=3.10 | Yes — pure Python |
| attrs 26.1.0 | `py3-none-any` | >=3.9 | Yes — pure Python |
| jsonschema-specifications 2025.9.1 | `py3-none-any` | >=3.9 | Yes — pure Python |
| referencing 0.37.0 | `py3-none-any` | >=3.10 | Yes — pure Python |
| rpds-py 2026.9.1 | `cp313-cp313-macosx_11_0_arm64` | >=3.11 | Yes — tag matches target exactly |

Two points of note:

1. **`typing-extensions` is correctly absent from the approved lock.** R4's proposed table listed it at 4.16.0. The acquired `referencing` wheel guards it with `python_version < '3.13'`, which evaluates false on 3.13.18. Its exclusion is correct, not an omission. `P0-DEPENDENCY-CLOSURE.json` records this same evaluation.
2. **The wheelhouse de facto committed to 3.13.** It contains only a `cp313` wheel for rpds-py. Honoring R1/R2 literally would have required acquiring a `cp312` archive. The supersession therefore aligns recorded authority with an already-fixed technical state rather than reversing it.

`pip check` reported "No broken requirements found." No unexpected distributions were present.

## Governing requirement for future P0 work

**CPython 3.13.18 arm64 with executable SHA-256 `506f8a19083f841c29a3675a05c66a35a070080571064ac98f9b0ec4615d659d` governs all future P0 work.** Any deviation fails closed. Preflight must pin both the interpreter path and the executable digest and abort if either changes.

R1–R4 are superseded for the P0 simulated-broker prototype. They are **not** superseded as general project policy: no central Python version policy exists elsewhere in the project, and none is established by this record. Any non-P0 consumer must obtain its own version decision.

## Limits of this record

- No Python 3.12 was installed. The original requirement's installation intent was abandoned, not satisfied.
- No additional dependencies were acquired.
- No frozen V2 or historical V2.1 artifact was modified. This record is a new successor artifact; every requirement above is quoted from preserved originals.
- The publisher/signature chain of the Homebrew interpreter was not verified. R3's original text asked for that verification; it remains outstanding for this interpreter and is not waived by this record.
- This record does not authorize implementation. See `CONSOLIDATED-P0-READINESS-ASSESSMENT.md`.