# Candidate engineering lessons — P0-B runtime failure investigation

Status: CANDIDATE; not authoritative policy.

- Runtime verification can reveal integration defects that static inspection misses; retain exact output and tracebacks.
- A shared positive-control fixture can cause failures across schema and semantic tests before the semantic rule is reached.
- Format callbacks in a validation library may receive values outside the format's string domain; keep format and type validation responsibilities separate.
- Positive-control fixtures must be valid against the complete authoritative schema, including nullable formats and identifiers.
- Negative tests must identify the constraint actually specified by the schema and the layer responsible for rejection.
- Distinguish implementation defects from invalid test expectations before changing source.
- Preserve passing test bodies and previously accepted parser behavior while correcting a shared cause.

Evidence boundary: these lessons derive from the seven tracebacks in one fixed P0-B run and the referenced schema and validator source. They do not establish runtime success after correction.
