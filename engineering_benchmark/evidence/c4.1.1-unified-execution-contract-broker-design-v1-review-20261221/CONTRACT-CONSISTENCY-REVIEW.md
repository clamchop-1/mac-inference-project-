# Contract consistency review

Reviewed actual design files: `EXECUTION-CONTRACT-V1.md`, `EXECUTION-CONTRACT-V1.schema.json`, `BROKER-STATE-MACHINE.md`, `STATE-TRANSITIONS.json`, `BACKEND-CAPABILITIES.schema.json`, `THREAT-MODEL.md`, `EVIDENCE-AND-RECOVERY.md`, `FAILURE-RECOVERY-MATRIX.md`, `QUALIFICATION-ROADMAP.md`.

Both schemas and transition JSON parse and deny unknown top-level/nested request properties in several objects. Semantic validation still has gaps: JSON Schema format may be annotation-only; `environment_allowlist` carries names only; backend/image/policy bindings are not normatively covered by grant scope; capability names are open-ended; capability evidence references have no required qualified revision or expiry; resource network policy is a free string. No definition says whether digest fields use lowercase SHA-256 over canonical JSON or how Unicode, number forms, arrays, defaults and omitted fields normalize.

Cross-artifact mismatch: prose lifecycle includes `CONSUMED_NOT_DISPATCHED`, `DISPATCH_ACKNOWLEDGED`, `DISPATCH_UNKNOWN`, terminal outcomes and `DISPOSED`; transition JSON has none of those names except some prose-equivalent error text. JSON transitions omit duplicate/out-of-order event handling and cancellation/revocation serialization. `ADMITTED` consumes authorization before `PREPARING`, while intent-before-side-effect requires clarity for allocation and dispatch.

Required corrections are in UEC-HIGH-01..03. This is a consistency review, not a validator implementation or runtime qualification.
