# `xcrun_db` provenance note

The 499-byte artifact (`767b97e4e6c44f3e9a7b2496c54bcc1c3901650873f4fc67d811e051bd9f6e8b`) is manifested in both D1 runtime attempts and is byte-identical. Read-only content inspection observed XR1L magic, an Apple CommandLineTools SDK path, manpath/MANPATH metadata, and a python3 reference. These strings support content-based attribution to Apple xcrun developer tooling. They do not identify the process that created the file.

No retained evidence attributes creation to the tested pure workload. No effect on the test results or demonstrated pure-workload boundary violation was found. This is not causal provenance, and it does not establish that the tested workload could not create such a file. The raw artifact was neither executed, deleted, nor regenerated; it is excluded from publication. This note is append-only review material and does not alter either sealed `ATTEMPT-ARTIFACT-OBSERVATIONS.json`.
