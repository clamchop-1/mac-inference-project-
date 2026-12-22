# Existing component reuse audit

Classification is for the proposed platform contract, not blanket production approval.

| Existing artifact/pattern | Classification | Use/limit |
|---|---|---|
| `runner/execution_contract_v1.py` exact scope, deadline, ordered slots | REUSE WITH ADAPTER | Scope and deadline vocabulary; not a durable cross-platform broker contract |
| `runner/inference_admission_v1.py`, `contract_gateway_v2.py` | REUSE WITH ADAPTER | Trusted request admission and exact body patterns; inference budgets remain separate |
| `runner/contract_transport_v1.py` | REUSE WITH ADAPTER | Bounded transport concepts; not worker isolation/lifecycle |
| `runner/process_supervisor_v1.py` | REQUIRES MODIFICATION | Fixed local supervisor, exclusive records and group cleanup; process group is not security boundary or external owner |
| `runner/evidence_integrity_v1.py` | REUSE WITH ADAPTER | Digest validation; needs durable event/seal/recovery semantics |
| `runner/continuity_snapshot_v1.py` | REUSE WITH ADAPTER | Guarded document snapshots; not broker transaction log |
| One-use authorization records and consumption patterns | REQUIRES MODIFICATION | Exact scope and one-use precedent; atomic durable consume+attempt+dispatch recovery contract needed |
| `knowledge_store/registry.json`, skill registry and provenance lessons | REUSE WITH ADAPTER | Host-only provenance sources; worker gets pinned approved snapshot, never authority |
| Agent/tool registries | UNKNOWN OR UNAVAILABLE | No unified production agent registry found; inspect exact source of truth before integration |
| Telemetry | REQUIRES MODIFICATION | Existing attempt logs/counters useful; define backend lifecycle/resource event schema |
| Windows Broker source/interfaces | UNKNOWN OR UNAVAILABLE | Not present/inspectable in Mac workspace; no capability claims |
| Mac VM proposal `qualification/e21r_worker_recovery_design_v1.md` | REUSE WITH ADAPTER | Architecture requirements and qualification sequence; no qualified launcher/backend |
| Stage B V5-03 frozen diagnostic | REUSE WITH ADAPTER | Narrow future broker/backend probe; preserve unchanged and its hold |
| Backup/evidence manifests | REUSE WITH ADAPTER | Hash manifests and restore evidence patterns; backup is separate from event-store durability |

No new authoritative registry is proposed. Candidate learning remains in candidate records and does not affect policy automatically.
