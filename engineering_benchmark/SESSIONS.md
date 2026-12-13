# Engineering session history

## E1.6A preparation — 2026-12-04

- Verified E1.5F.10 accepted completion/report/reconciliation and all 417 manifest entries; verified all 20 original pins and all 225 accepted historical location mappings. The accepted cumulative distinct qualification baseline remains 236; E1.5F.10 acceptance and reasoning-v2 version-specific rejection were recorded.
- Read-only fresh local metadata: Ollama 0.40.21 on 127.0.0.1:11434; all four proposed models present with digests matching prior inventory; no loaded models; 96% free memory; 1,408,000,000 KiB available disk. Python 3.13.18, Inspect 0.3.294, httpx2 2.18.0, OpenAI SDK 3.63.0, Node v24.23.0. No generation, model load/unload, downloads or configuration change.
- Added proposed five-condition/200-development-sample matrix and offline matrix authorization/report helpers. Six focused tests passed; one earlier test attempt failed and was preserved. These are not represented as integrated multi-model qualification.
- Captured candidate lessons and a design-only Python semantic evaluation aid. Protected continuity files were updated only after verified exact-byte pre-update snapshots.
- Actual inference requests: zero. Live 200-request execution is NOT READY: a versioned multi-model Inspect/gateway path and synthetic end-to-end qualification, especially thinking-model response/usage behavior, remain necessary. Next safe action: complete and qualify that integration, then obtain architecture/QA review before any live authorization.

## E1.5F.5 implementation authorization

The architecture and QA oversight review accepted the read-only assessment. The operator authorized synthetic implementation, targeted qualification and project-local continuity. The read-only assessment found all 20 pins matching, no integrated runner and no entries in benchmark runs. Production holds and live inference hold persist.

### Disposable rehearsal findings

The sandbox blocked the first disposable loopback bind before a child or HTTP request started. The operator-approved loopback rehearsal then stopped before any HTTP request because Inspect requires registry metadata on its provider API. The binding now uses Inspect's provider registry. The two disposable directories retain failure markers and evidence. The operational runs directory was untouched.

### Synthetic qualification outcome

The corrected disposable rehearsal completed, the focused suite passed 21 tests and the admission and gateway suites passed 55 regression reruns. The operational run `runs/simulated-e15f5-20261204T163800Z/` passed with three successful Inspect logs and 18 one-to-one correlations. Each experiment scored five positive controls as C and one intentional negative as I. Original pin verification passed before and after.

New files include the two versioned runner modules, focused test module, root AGENTS.md, state, architecture, evidence index, this session history, candidate lesson and skill records, baseline and artifact manifests, qualification record, test logs, and operational and disposable run evidence. No pre-existing qualified file was edited. The artifact manifest contains exact paths and hashes. The initial loopback permission denial and provider registration failure remain preserved outside operational runs. Both stopped before HTTP admission. Operational failure markers were absent at close.

No live inference, held-out access, production changes, dependency or model changes, native skill changes, promotion or Git changes were performed. Pending review and authorization boundaries are recorded in STATE.md. Lessons remain CANDIDATE. Local persistence has been verified. Independent backup and restoration remain unverified.

## E1.5F.5 acceptance and E1.5F.6 authorization

Architecture and QA accepted E1.5F.5 for its synthetic scope. The distinct cumulative count is 174, excluding 55 regression reruns. All 115 accepted artifact entries and 20 original pins matched before any continuity edits. A historical location manifest preserves the exact earlier continuity bytes. E1.5F.6 synthetic transport work and GET-only Ollama metadata checks are authorized. Actual generation remains HELD.

### E1.5F.6 synthetic transport qualification

Implemented the versioned Ollama transport, scoped probe admission and one-use launcher. Verified the local Ollama listener, app and server version, expected model digest, loaded-model inventory and point-in-time resources through allowed metadata operations. The actual generation count was zero. The sandbox blocked the first metadata connection. The approved localhost-only GET invocation succeeded.

The 27 focused synthetic tests passed, as did 55 regression reruns of the reused admission and HTTP gateway suites. The accepted historical distinct total remains 174 pending review of the new tests. The focused suite exercised authorization scope and replay, exact prompt identity, digest mismatch, concurrent admission, timeout, redirects, proxy independence, response validation and interruption recovery. Cancelled-client evidence has synthetic client scope. Both historical disposable incomplete markers are retained. No operational probe evidence directory was created.

New files include the two runner modules, focused test module, disabled authorization template, probe procedure, qualification and acceptance records, historical and current manifests, runtime and test evidence, historical continuity copies and a candidate lesson file. Updated AGENTS.md, STATE.md, ARCHITECTURE.md, EVIDENCE.md and this append-only history. Exact paths and hashes are in the current artifact manifest. There were no edits to pinned implementation or qualification artifacts.

Next action is architecture and QA review. A real connectivity probe requires separate operator approval, fresh metadata, the exact scoped authorization and a clear cooperative lock. The benchmark remains held. Local persistence verified. Independent backup and restoration remain unverified.

## E1.5F.7 single live transport probe

Architecture and QA accepted E1.5F.6 for synthetic transport with 201 cumulative distinct qualification cases. Verified all 20 original pins, 115 accepted E1.5F.5 entries and 23 E1.5F.6 entries before and after the probe. Snapshotted five continuity documents before updating them.

Ran the one authorized request through the qualified gateway and transport with an E1.5F.7 wrapper projecting the exact scope into the accepted machine schema. Request UUID and authorization identities are recorded in the qualification. Transport and exact-answer checks passed. Ollama returned LOCAL_TRANSPORT_OK with finish reason stop and provider usage 20 prompt, 5 completion, 25 total. The measured non-streaming exchange took 2.383 seconds. No model was reported loaded before execution and the target model with the expected digest was reported loaded after it.

Created the wrapper, acceptance and qualification records, historical and current manifests, authorization and runtime evidence, probe run artifacts and candidate lessons. Updated AGENTS.md, STATE.md, ARCHITECTURE.md, EVIDENCE.md and this session history. The one-use scope is exhausted. The operational marker cleared normally. Historical failure markers were preserved. No benchmark inference, held-out access, skill promotion, production changes or Git changes occurred. No additional inference is authorized. Next action is review and separate authorization of benchmark-scoped live integration.

## E1.5F.8 synthetic comparative integration

Architecture and QA accepted E1.5F.7 for its single-request live transport scope. The 201 previously accepted distinct qualification cases remain counted separately. The accepted artifact chain was verified and the mutable continuity records were snapshotted before editing.

The first fixture integration run identified that Inspect's OpenAI SDK expands optional nested usage fields. The response join now requires every value present on the wire to match recursively, while tolerating SDK-added keys. The original failing test transcript is retained.

### E1.5F.8 qualification outcome

The corrected fixture integration completed three Inspect evaluations, with 18 ordered admissions, fixture dispatches and correlated scores. Each experiment scored 5 C and 1 I. The fixture controls demonstrated a paired regression and improvement, a truncation, and equal accuracy with increased synthetic token cost. Eight focused tests and 48 affected-component regression reruns passed. The failing initial transcript remains in evidence. All 20 original pins and 115, 23 and 27 historical artifact mappings verified.

Added three versioned comparative runner modules, the focused test module, disabled template and procedure, acceptance and qualification records, historical and current manifests, archived continuity, read-only metadata and synthetic run evidence, and a candidate lesson file. Updated AGENTS.md, STATE.md, ARCHITECTURE.md, EVIDENCE.md and this session history. No accepted artifact was overwritten. Runtime GET metadata confirmed Ollama 0.40.21, the expected model digest and no loaded models at observation. Actual generation was zero. Production, held-out and promotion restrictions remain in place. The next step is review and separately authorized execution under fresh preflight.

## E1.5F.8 acceptance and E1.5F.9 partial live run

Architecture and QA accepted E1.5F.8 for its synthetic comparative scope. Cumulative distinct accepted qualification cases are 209. Verified the E1.5F.8 qualification hash, retained fixture summary hash and complete manifest hash before starting. Verified the 20 baseline pins and historical E1.5F.5, F.6 and F.7 mappings. Fresh Ollama preflight showed version 0.40.21, expected qwen3-coder:30b digest, no loaded model, adequate observed memory and storage, listener on loopback and no conflicting operational incomplete marker.

Created a new private authorization UUID 60d52642-f830-4efd-b64f-98d7197b8dce. The live launcher passed preflight and consumed the authorization. EXP-001 made six HTTP attempts, admissions and upstream dispatches with zero retries. Inspect completed six samples. Four scored correct and two incorrect. Reconciliation failed on EVD-DEV-002 because Inspect's JSON log stores long model-call response content as an attachment reference, although the gateway capture and sample output retain full content. EXP-002 and EXP-003 did not start. No comparative summary was produced.

The operational pilot.incomplete marker, authorization, partial records and terminal artifacts remain. No further request was issued. The one-use authorization is exhausted. Recovery or another execution requires architecture and QA review and a fresh explicit operator authorization. No held-out access, skill promotion, production changes or Git changes occurred. LOCAL PERSISTENCE VERIFIED. INDEPENDENT BACKUP NOT VERIFIED.


## E1.5F.9R offline recovery

Preserved the E1.5F.9 run and operational incomplete marker. Verified the supplied partial qualification, consumed authorization, failure record and artifact manifest hashes. Inspect AI 0.3.294 stores EVD-DEV-002 ModelCall content as `attachment://1f846121851868608b03c39f21197a94`; the full content is present in the sample `attachments` mapping. The supported `read_eval_log(resolve_attachments=True)` restored the exact response. Reconciled all six baseline samples offline; 4 correct, 2 incorrect, zero infrastructure failures, zero retries, and no new model requests. COL-DEV-001 output `[1, 9]` omitted expected `25`; EVD-DEV-002 returned `BLOCKED` where exact taxonomy expected `NOT EXECUTED`. Both were valid, untruncated responses and deterministic scoring failures; no internal reasoning cause is asserted.

Recovered exact historical `AGENTS.md` bytes from the existing project-local `evidence/AGENTS.md` copy and verified its accepted E1.5F.8 hash. Exact accepted bytes for `ARCHITECTURE.md`, `EVIDENCE.md`, `SESSIONS.md`, and `STATE.md` were not found in the project scan and remain an explicit historical evidence gap. No approximate reconstruction was claimed. Before these recovery edits, the current continuity bytes were preserved using the new verify-before-update helper. Nine focused tests passed; no historical qualification suites were rerun. Actual model generation during recovery: zero. Next safe action: architecture and QA review, then operator-guided marker disposition and separate continuation authorization if approved.


### E1.5F.9R qualification addendum

Final focused recovery qualification: 14 tests passed. The affected comparative integration regression suite passed 8/8 when rerun outside the sandbox after its first attempt was denied at ephemeral loopback bind. The offline baseline reconciliation continues to pass and original partial evidence remains unchanged. Iterative focused-test failure transcripts were overwritten by subsequent output redirection; the final pass transcript is preserved, and this evidence-retention gap is disclosed. No model generation occurred.


### Continuation launcher preparation and final test count

Added the versioned `runner/comparative_continuation_e15f9_v1.py` operator-gated continuation entry point. It validates the linked original failure/reconciliation and the full 50-entry partial-artifact historical map, checks the incomplete marker before preflight, claims a new authorization once in private evidence state, restricts execution to EXP-002 then EXP-003 and stores separate continuation artifacts. A focused test covers candidate-only ordered activation. The complete 12-sample synthetic Inspect path was not run, so this launcher is explicitly NOT QUALIFIED for live use. Final focused recovery suite: 15 passing tests. Existing comparative regressions: 8 passing.


### Historical continuity clarification (append-only)

The exact root AGENTS.md bytes match the accepted E1.5F.8 digest because that file was unchanged; it was not one of the E1.5F.9 continuity documents edited without snapshots. The four changed benchmark documents were ARCHITECTURE.md, EVIDENCE.md, SESSIONS.md and STATE.md. Their accepted E1.5F.8 bytes remain unrecovered; only their E1.5F.9-era bytes were snapshotted during recovery. No historical text was reconstructed.


### Accepted-chain verification

Re-ran the local accepted-chain verifier: all 20 original pins and E1.5F.5/.6/.7 historical mappings passed; all 50 E1.5F.9 partial entries verified through the successor mapping; the two historical E1.5F.5 markers and operational incomplete marker remain present. E1.5F.8 retains 140 direct matches, root AGENTS.md accepted bytes are verified, and four modified E1.5F.9 continuity document versions remain unrecovered.


## E1.5F.9R.1 final recovery qualification

Corrected the prior final-report marker-digest transcription by reading the marker directly with `/usr/bin/shasum -a 256`; the actual 64-hex digest matches the integrity-verified E1.5F.9R qualification record. Preserved raw metadata output and exact marker bytes. Added a permanent open exception for the four missing E1.5F.8 benchmark continuity versions; exact bytes remain unrecovered. Implemented a unique test-attempt evidence runner and exact SHA-256 validator. All attempts, including failed development runs, remain in UUID-specific directories; no test log was reused.

The complete synthetic continuation passed: 12 candidate-scope admissions/dispatches/responses/Inspect scores, zero baseline requests, zero retries and zero actual Ollama generation. Five correct EXP-002 fixtures, one incorrect EXP-003 LOG fixture and an incorrect attachment-backed EVD fixture were deterministically reconciled. Combined reporting labels the baseline actual and continuation synthetic and makes no skill-performance claim. Forced upstream failure preserved partial synthetic evidence and only its disposable marker. Seven focused tests passed; eight affected comparative regression cases passed. The 209 earlier accepted distinct cases were not rerun or recounted. Next safe action: architecture/QA review; afterward, an operator must review the historical exception, explicitly disposition the operational marker and issue fresh authorization before the remaining 12 live requests.


## E1.5F.10 controlled recovery and actual continuation

Architecture and QA accepted E1.5F.9R.1. The operator separately accepted the limited historical exception for four unrecovered E1.5F.8 continuity files. Verified the 225-entry recovery manifest, original pins and 50 interrupted-run mappings; confirmed the original authorization was consumed, six baseline samples reconciled at 4/6, and only EXP-002/003 remained. Fresh local preflight observed Ollama 0.40.21 at 127.0.0.1:11434, the expected qwen3-coder:30b digest, adequate memory/storage and no conflicting lock. The genuine marker was copied, hash-verified and archived under the cooperative lock. Its original failure history remains intact.

A narrowly versioned E1.5F.10 authorization envelope was needed because the accepted continuation scope was labeled E1.5F.9R and did not bind the new recovery event/exception disposition. Four authorization controls and the disposable marker-archive control passed; three failed implementation attempts are retained, followed by a five-test pass. The new envelope binds phase, hashes of both operator records, exact continuation scope and private authorization destination, then delegates to the previously qualified continuation engine through its verified scope projection.

Executed exactly 12 actual requests under authorization `59a5e571-2c92-4f96-a442-760db1085a55`. EXP-002 scored 5/6; EXP-003 scored 4/6. No retry, baseline rerun, held-out access, production change or skill promotion occurred. Independent wire, ledger, Inspect log, attachment and deterministic score reconciliation passed. The combined report contains six actual baseline results plus twelve actual continuation results from separate sessions; original E1.5F.9 remains INCOMPLETE. Candidate recommendations and complete responses are in the qualification report. Next safe action: architecture and QA review; no more inference without fresh authorization.

## E1.6B — synthetic multi-model integration (2026-12-04)

Verified the supplied E1.6A acceptance chain, all 20 original pins and all 42 E1.6A artifact entries. Before continuity edits, created exact verified snapshots for root AGENTS.md and the four protected benchmark documents; `qualification/e16b_e16a_historical_locations.sha256` preserves the original mapping. Read-only local preflight observed Ollama 0.40.21 on 127.0.0.1:11434; all four target model digests/sizes matched; no model was loaded; memory_pressure reported 96% free and the workspace volume had 1,441,792,000,000 bytes available. Inspect AI 0.3.294, OpenAI 3.63.0 and httpx2 2.18.0 were observed. No dependency or model changes occurred.

Implemented versioned multi-model matrix admission and Inspect launcher integration, condition-specific model selection, parent authorization consumption, response/reasoning validation, attachment-aware reconciliation, runtime preflight and scoped transition handling, plus sample-level and paired reporting. Root causes encountered and corrected: Inspect's child initially selected first-N instead of authorized IDs; Inspect logs serialize samples sorted by ID rather than dispatch order; larger call content uses supported attachment references; and one expected fixture string in the test assertion was wrong. The final path joins samples by ID, independently verifies gateway order, and resolves call content through `read_eval_log(resolve_attachments=True)`.

Final focused suite after continuity updates: 8/8 passed in `evidence/test-attempts/787ad13a-728f-45e9-88cd-70c80bf5c78f/` (stderr SHA-256 `234edc58352d3b1690b8ff253f24185ec0ca3ae39cdd2c09d82647b1de4a54e3`). Affected E1.6A matrix, Inspect adapter and process-supervisor regression run: 53 passed in `evidence/test-attempts/37bcbf33-d19c-4c7c-8ac2-ba47c87f2e68/` (stderr SHA-256 `1ec34038354b4423f1e0875432550be18463325fed6a7a9aae3d4b94a8693128`). Nine failed attempts remain separately preserved: `edaac2df-0025-461b-8114-3a3c813b4fa0`, `67a141a5-48d3-406f-8647-a31531e41192`, `2adc4ca1-93b3-4cb2-bbc4-c9861f50d8ea`, `f2e9e04b-c9fa-4b1f-8dbf-725967e6b4ae`, `e2a2341c-fbe0-43cc-8035-492ee2171609`, `d9faf9fb-a70a-4642-822f-039b7d7ba9cd`, `1ebb92c8-551d-4d12-ad7c-c605e0f1d29a`, `ef9b5fa8-a9b7-4a50-bf02-6e53194e56a8`, and `339ec7bb-9455-4165-99e7-b2e77175e209`.

The integrated synthetic run at `evidence/test-attempts/787ad13a-728f-45e9-88cd-70c80bf5c78f/synthetic-five-condition-inspect/` covered six representative samples in each of five conditions: 30 simulated Inspect evaluations, admissions, fixture dispatches, responses and correlated deterministic scores. Separate offline admission coverage exercised all 200 ordered slots. No actual model generation or unload occurred. E1.6A's accepted cumulative 242 distinct cases remain the current accepted total; eight new E1.6B cases await architecture/QA acceptance. Regression reruns and synthetic evaluation samples are not added. reasoning-v1 stays an unpromoted candidate; reasoning-v2 retains its prior version-specific rejection.

Created the versioned matrix/launcher, focused test module, private disabled parent-authorization template, operator procedure, E1.6A historical mapping successor, runtime evidence, candidate lessons, qualification record and artifact manifest. Updated AGENTS.md, STATE.md, ARCHITECTURE.md, EVIDENCE.md and this session history using verified pre-update snapshots. The live matrix remains HELD. Next safe action: architecture/QA review; after acceptance, separate explicit operator authorization and fresh preflight are required. Current disabled authorization template does not authorize generation.

LOCAL PERSISTENCE VERIFIED - INDEPENDENT BACKUP NOT VERIFIED.

### E1.6B manifest correction — 2026-12-04

Final verification found that the first generated successor manifest, `qualification/e16b_artifacts_v2.sha256`, contained literal `\\n` separators instead of line breaks. It was never accepted or used to validate artifact state. Preserved its exact bytes at `qualification/e16b_artifacts_v2_failed-line-separator.sha256` (SHA-256 `bdda728b6ef6c9f5acbb119d52310ef1eb349f7916018a9f7549a2413dae1a08`). The accepted original manifest remains unchanged. Created a corrected successor, `qualification/e16b_artifacts_v3.sha256`, and a separate addendum record; final verification must confirm every entry resolves and hashes correctly. Before this continuity update, exact snapshots of EVIDENCE.md and SESSIONS.md were verified under `evidence/continuity-snapshots/e16b-v3-before-successor-*`. This correction changed no code and ran no tests or inference.

LOCAL PERSISTENCE VERIFIED - INDEPENDENT BACKUP NOT VERIFIED.

### E1.6B evidence addendum — 2026-12-04

Added `lessons/candidates/e16b-v2.md` after the final synthetic qualification run to make three evidence-supported lessons explicit: a single parent authorization can enforce condition and global request budgets; extensions can reuse Inspect and the qualified local transport components; and a shared output budget exposes rather than repairs model-specific truncation. These remain candidate lessons and do not authorize live execution or skill use. The final 8-test focused attempt remains `evidence/test-attempts/787ad13a-728f-45e9-88cd-70c80bf5c78f/`; no new tests or inference were run for this documentation addendum. Preserved the prior E1.6B manifest unchanged and created a versioned successor manifest covering the addendum and current continuity state. Next safe action remains architecture/QA review; actual evaluation requires its separate operator authorization.

LOCAL PERSISTENCE VERIFIED - INDEPENDENT BACKUP NOT VERIFIED.

## E1.6C actual development evaluation

Architecture and QA accepted eight distinct E1.6B synthetic cases, bringing the accepted total to 250. E1.6C completed 200 actual dispatches, responses and scores with zero retries and three scoped unloads. Authorization `69f748d9-05d1-493d-ad8e-d0384d062c5f` is consumed. See `runs/e16b-69f748d9-05d1-493d-ad8e-d0384d062c5f/comparison-live.json`, `qualification/e16c_execution_v1.json`, and `lessons/candidates/e16c.md`. The qualified launcher retained a synthetic interpretation label in its original comparison; the live report corrects that label without changing source evidence. Next safe action: architecture and QA review. Further inference requires separate authorization.

LOCAL PERSISTENCE VERIFIED - INDEPENDENT BACKUP NOT VERIFIED.

## E1.6C acceptance and E1.6D gate

E1.6C is accepted for its actual development scope. The original comparison carries a synthetic-only interpretation label; both it and the corrected live comparison remain preserved. See qualification/e16c_acceptance_v1.json. E1.6D stopped before inference at the qualified deadline enforcement gate. See qualification/e16d_gate_v1.json. No inference, unload, or parent authorization was issued.

## E1.6D review and E1.6D.1 partial implementation

E1.6D integrity and safe gate scope accepted. E1.6D.1 added a contract, ordered admission checks, monotonic deadline arithmetic, and provenance checks. Four focused cases and 17 supervisor regression reruns passed. Accepted count remains 250. The contract is not wired into the live launcher. No parent authorization, inference, or unload occurred. See qualification/e16d1_partial_v1.json. Next action: integrate the contract with all execution layers and qualify deadline behavior before live dispatch.

## E1.6D.2 fixture execution

E1.6D.1 offline scope is accepted, bringing the accepted distinct count to 254. E1.6D.2 exercised six fixture conditions through Inspect and observed the two authorized budgets on the fixture wire. Live execution remains gated on absolute deadline supervision, real transport, transitions, and finalization. No actual inference, unload, or parent authorization. See qualification/e16d2_fixture_execution_v1.json.

## E1.6D.3 shared execution path

E1.6D.2 fixture scope is accepted. Accepted distinct cases: 255. The shared launcher reconciled all six representative synthetic conditions and the bounded transport rejected expired and stalled dispatch cases. The live CLI is held pending supervised preflight, transitions, and finalization qualification. Read qualification/E16D3_CHECKPOINT.md. Zero actual dispatches, unloads and live authorizations.

## E1.6D.4 lifecycle qualification and live gate

E1.6D.3 adds two accepted cases, bringing the accepted count to 257. The shared launcher passed six integrated fixture conditions, including supervised metadata and stops, exact reconciliation and durable report finalization. Timeout controls preserved the marker and partial evidence. Live preparation stopped under the cooperative lock because a distinct operational runs/pilot.incomplete marker was present. No live authorization, inference or unload occurred. See qualification/E16D3_CHECKPOINT.md and qualification/e16d4_execution_gate_v1.json. Preserve the marker and reconcile its provenance before fresh preflight.

## E1.6D.5 marker reconciliation

E1.6D.4 synthetic lifecycle scope accepted. Seven focused tests passed, six identities were already accepted, so the newly accepted cumulative count is 258. The current operational marker was produced by the E1.6D.4 setup wrapper: SharedExecutionLock wrote the PID marker, then the wrapper rejected that same marker and exited before preflight or authorization. Controlled fixture failures used private evidence paths. Recommend separately authorized archival after marker identity and lock checks. Before retrying, correct the self-conflicting initialization guard in both wrapper and launcher. Investigation: evidence/e16d5-marker-investigation-4b5069b6-87d5-485c-a8aa-0f3509dce583/investigation.json. No generation, unload or live authorization.

## E1.6D.6 marker recovery and partial live evaluation

The exact E1.6D.4 setup marker was archived and cleared under operator authorization. Setup and launcher now use marker-free cooperative locking and contract-bound marker ownership. The final targeted and regression attempt passed 31 tests; one new distinct case awaits acceptance. Live preflight passed and authorization 0ad0de79-ad34-4e6a-9f0b-49236525e90c was consumed. Both Qwen3.8 conditions reconciled 40 results each, with zero retries. A nonzero Ollama stop exit halted execution before Gemma; 160 requests remain unexecuted. Preserve the new run-specific matrix.incomplete marker. No automatic continuation. Review the transition failure and seek scoped remaining-run authorization only after recovery and qualification. See qualification/e16d6_execution_v1.json and qualification/e16d6_budget_comparison_v1.json.

## E1.6D.7 transition investigation

E1.6D.6 accepted for its demonstrated scope; 259 accepted distinct cases. All 80 Qwen3.8 samples independently reconciled. The original run and consumed authorization remain incomplete and immutable. Original stop cause unresolved because exit code and streams were lost. Diagnostic capture added in the supervised path. The 160-slot continuation scope is disabled and no live execution, unload, clearance, or authorization occurred. See qualification/E16D3_CHECKPOINT.md and evidence/e16d7-investigation/.

## E1.6D.8 completed continuation

E1.6D.7 accepted for one new distinct case; accepted total 260. Exact prior marker archived under operator authorization, original run remains historically incomplete with 80 immutable Qwen3.8 results. Qwen3.8 was absent at recovery, no recovery unload issued. Continuation 849758b3-5914-4b56-bf6f-e1c4e3e5ebea completed 160 actual dispatches, valid responses and scores with zero retries. One verified Gemma unload. Combined report covers 240 actual samples across two executions. No unresolved continuation marker. Read qualification/e16d8_execution_v1.json and qualification/e16d8_budget_comparison_v1.json. Next action: architecture/QA review; no further inference authorized.

## E1.7A evidence-driven skill acquisition

E1.6D.8 accepted for its demonstrated scope. Accepted distinct cases: 262. Combined 240 actual observations preserved across the original incomplete run and completed continuation. E1.7A analyzed 13 development items across both larger caps and created two unpromoted candidates under skills/registry_e17a_v1.json. See evidence/e17a/failure-analysis.json and qualification/e17a_skill_evaluation_plan_v1.json. The 160-slot plan is offline and requires separate authorization and scoped runtime qualification. Zero inference, unloads, live authorizations or held-out access.

## E1.7B controlled candidate development evaluation

E1.7A accepted for evidence analysis, candidate creation and offline plan. Accepted distinct cases remain 262; one new E1.7B focused case awaits review. The 160-request actual experiment completed under consumed authorization 56b342c1-5423-4b93-bbb2-04d0c33b4aa7, with 160 reconciled scores, no retry and one verified Qwen3.8 stop. Qwen3.8 moved 34/40 to 40/40, all six gains exact labels. Gemma moved 32/40 to 39/40, six bare JSON gains and one recovery gain, while one formatting answer truncated. Zero paired regressions. Both remain CANDIDATE. See qualification/e17b_skill_comparison_v1.json and skills/registry_e17b_evaluation_v1.json. Next action: architecture/QA review and separately authorized repeat and fresh-session retrieval evaluation. No further inference authorized.

## E1.7C offline cross-process skill retrieval

E1.7B accepted; 263 distinct accepted cases. The isolated deterministic selector passed 40 fresh-process retrieval/control runs with no dataset/scorer opens. Three new focused cases await review, and four contract regression reruns passed. Both candidates remain CANDIDATE. The frozen ten-task exploratory suite and 20-slot counterbalanced plan await independent reference review, separate runtime qualification and operator authorization. No inference, unload, live authorization or protected held-out access. See qualification/e17c_offline_qualification_v1.json and qualification/e17c_retrieval_protocol_v1.md.

## E1.7D independent reference gate

E1.7C offline qualification accepted, 266 distinct cases. E1.7D recomputed R04, R06, R07 and R09. Six judgment items still require independent review; exact-schema concerns are recorded for R06/R07. The frozen tasks and references are unchanged. Runtime integration, synthetic runtime qualification, fresh preflight and live authorization are held at the reference gate. Zero inference and unloads. See evidence/e17d-reference-review/blind-review.md and reference-gate.json. Next action: obtain independent blinded review and reconcile rubric ambiguities.

## E1.7D exploratory execution and unresolved scores

Operator-supplied separate AI reference review accepted, with 266 distinct accepted cases. Versioned exploratory scorer and 20-slot fixture path passed. One-use authorization a1925535-7425-4c51-8eb3-4f8e3371dd33 completed 20 actual requests and one verified Qwen3.8 stop. 18 binary outcomes and two REVIEW REQUIRED R02 responses were correlated. Retrieval: 5/5 relevant and 5/5 irrelevant; clean controls. Both candidates remain CANDIDATE. Next action: blind adjudication of the two exact R02 outputs against the frozen contract, then QA review. No further inference authorized. See qualification/e17d_execution_v1.json.

## E1.7D closure

The exact blinded R02 outputs were independently adjudicated CORRECT under the frozen rubric and reconciled to the existing preserved mapping. The automated REVIEW REQUIRED outcomes remain immutable. Final control 6/10, retrieval 7/10; one improved and nine unchanged pairs, no regressions and no unresolved scores. Accepted distinct cases: 269. Both skills remain CANDIDATE. No inference, unload or live authorization during closure. See qualification/e17d_closure_v1.json and qualification/e18_handoff_v1.md. E1.8 is proposed only.

## E1.8 offline task understanding and reference gate

E1.7D closure verified, 269 accepted distinct cases. E1.8 qualified deterministic classification and a secondary response-contract applicability facet with three new focused cases and three retrieval regressions. Offline frozen dataset contains 20 new synthetic requests. Author-reference matches are not independent validation. Live plan held for blind reference review and then shared-runtime qualification. Zero inference, unload, live authorization or held-out access. See evidence/e18/blind-reference-review.md and qualification/e18_task_understanding_protocol_v1.md.

## E1.8 offline acceptance and reference gate

Three focused cases accepted, for 272 distinct cases. Baseline abstains on T14, T15, T16 and T20. Operator reports three reviewer abstentions, but the completed per-request AI review was not supplied. Reference reconciliation and the live gate remain held. See qualification/e18_offline_acceptance_v1.json. No runtime changes or live actions.

## E1.8 reference reconciliation and live classification

E1.8 completed 20 authorized Gemma classification requests under 77ed6dbc-dece-495e-865f-4facb344a81c with zero retries, transitions, candidate injections or engineering operations. The reviewed T16 is clear out-of-domain intent, while the preserved classifier abstains. T02 and T05 are the other canonical disagreements. Deterministic agreement 20/20 canonical and 17/20 reviewed. Gemma 0/20 on either measure, with nine empty finals and eleven fenced outputs. Two new focused qualifications passed and await acceptance. Accepted cumulative count stays 272. No model-assisted fallback justified on this dataset. See qualification/e18_execution_v1.json and qualification/e18_live_comparison_v1.json. The eight-request structured-output comparison remains separate and requires provider-path qualification and authorization.

## E1.9 structured output evaluation

E1.8 accepted and closed at 274 accepted distinct qualifications. The deterministic baseline remains preferred and the Gemma classifier configuration is unqualified. E1.9 completed eight Gemma requests under e1124a73-b4ae-4897-a279-2c55cb49cfc5, with zero retries, transitions or engineering operations. Ordinary prompting returned no bare JSON, while all six intervention responses were bare and schema-conformant. Two identical R10 explanations await blinded adjudication under the frozen scorer. Three E1.9 qualification cases passed and await acceptance. Neither candidate changed status. See qualification/e19_live_comparison_v1.json and evidence/e19-adjudication/blind-r10.md. No further inference authorized. The disposable-repository plan is proposed only.

## E1.9 final adjudication and closure

E1.9 accepted and closed offline. Exact response identities, response-to-arm mapping and raw digests verified. Both R10 REVIEW REQUIRED automated outcomes remain immutable and separate operator-supplied AI adjudication resolves both CORRECT. Final strict success is 5/8. Zero unresolved. Three new qualification cases accepted, cumulative 277. Both skills remain CANDIDATE. E2.1 is proposed only. See qualification/e19_final_closure_v1.json and qualification/e21_practical_engineering_plan_v1.md.

## E2.1 disposable fixture qualification and isolation hold

E2.1 verified the accepted E1.9 baseline and froze four disposable worker trees. Offline fixture tests passed, including protected test contrasts. Native Qwen tool sandbox rejects Darwin and Docker daemon is unavailable. Partial custom Seatbelt probes are insufficient for the complete native enforcement and accounting gates. Held before live authorization. Zero agent sessions, inference or unloads. Accepted cases remain 277 and two new fixture cases await review. See qualification/e21_isolation_gate_v1.md.

## E2.1R Mac Studio worker recovery assessment

E2.1R verified the 732-entry E2.1 and 452-entry E1.9 manifests and the unchanged four-session fixture. Two offline fixture cases accepted, cumulative 279. Mac hardware and frameworks support virtualization. Docker Desktop is installed/configured but its daemon was unreachable, and no reachable ARM64 worker or independently verified entitled launcher was found. Preferred recovery is a Mac-hosted ARM64 Linux VM with host-controlled inference and independent test/tool boundaries. No VM provisioned, engineering session executed, inference dispatched, or authorization created. E2.1 remains held. See qualification/e21r_worker_recovery_design_v1.md.

## E2.1R.1 pinned provisioning research

E2.1R.1 verified the accepted E2.1R, E2.1 and E1.9 manifests, original pins and unchanged four-session fixtures. Accepted distinct count remains 279. Public research selected vfkit v0.6.4 and Ubuntu Server 24.04.5 LTS ARM64 for a proposed no-NIC virtio socket worker. Provisioning remains held at separate Stage A acquisition authorization. No installation files or images acquired, VM started, engineering executed or model requests issued. See qualification/e21r1_provisioning_proposal_v1.md.

E2.1R.2V performed the narrowly authorized Homebrew GnuPG bootstrap. One sandboxed synthetic attempt failed before execution; a second failed because sandbox policy blocked GPG-agent IPC; the approved isolated local attempt then passed positive and negative checks. GnuPG 2.5.24 plus twelve dependencies were installed. The CA refresh was not installed after dry-run exposed OpenSSL 3/4 upgrades. No release artifacts, keys, VMs, inference, or engineering sessions were created. Stage A remains held. Details and attempt records: evidence/e21r2/e21r2v-bootstrap-report.md.

E2.1R.2C fetched and verified Ubuntu/Node release metadata using SecureTransport, then staged only their signature-qualified payloads. Ubuntu signed package indexes were fetched without .debs. The vfkit binary was inspected without execution, failed codesign/entitlement verification, and remains unqualified. Qwen was not fetched. Stage A is partial and held; Stage B has not begun. No actual model requests, unloads, VMs, or engineering sessions occurred. Full logs and hashes: evidence/e21r2/e21r2c-stage-a-recovery-report.md.

## E2.1R.2D — vfkit and Qwen provenance diagnosis

Verified the accepted 103-entry E2.1R.2C manifest and re-hashed the previously qualified Ubuntu ISO and Node archive without modifying either. Inspected the retained vfkit binary non-executingly and compared its signing/entitlement failures with the tagged Makefile and compile workflow. Reviewed the exact Qwen release workflow, GitHub release/tag metadata, npm package metadata and npm Sigstore/SLSA attestation. Read-only parsed verified Ubuntu indexes and streamed the ISO package manifest/package index; no mount or package download. No payload, executable, `.deb`, VM, inference, unload, engineering session, or live authorization. Wrote `evidence/e21r2d/provenance-diagnosis.md`, `evidence/e21r2d/research-sources.md`, and `qualification/e21r2d_checkpoint.md`. Snapshotted `STATE.md`, `SESSIONS.md`, and `EVIDENCE.md` under `evidence/e21r2d/continuity-before/` before updating them. Accepted distinct count remains 279. Stage A PARTIAL / HELD; Stage B NOT READY. Exact source-vs-binary provenance gaps and next authorization boundaries are recorded in the diagnosis.

## E2.1R.2E — source-build and provenance readiness

Read-only assessment verified the prior manifest and retained Ubuntu/Node artifacts. Host inspection found macOS 27.2.1 arm64, Apple clang/SDK/signing tools, and no Go compiler. vfkit v0.6.4 source build remains an unqualified remediation; no corrected release was identified. Qwen npm's source-ref mismatch remains unexplained and its package attestation does not cover the standalone archive. Ubuntu dependency resolution remains partial. No payload downloads, compilation, install, signing, VM, inference, unload, engineering or authorization. Stage A remains partial/held; Stage B not ready. See `evidence/e21r2e/readiness-assessment.md`.

## E2.1R.2E knowledge capture

Captured the new source/artifact provenance and package-closure lessons as a non-active CANDIDATE record, with evidence and deduplication provenance. No candidate skill or registry changed. See `lessons/candidates/e21r2e_supply_chain.md` and `evidence/e21r2e-learning/lesson-provenance.md`.

## Workspace-local durable knowledge store

Created a local registry and discovery guidance for 38 existing candidate lessons/skills. Candidate content is hash-indexed and remains non-authoritative; default retrieval is approved-only and candidates require experimental authorization. No global integrations or model changes. See `knowledge_store/README.md` and `knowledge_store/registry.json`.

## E2.1R.2F acquisition only

Verified pinned Go toolchain digest and vfkit tag/source signature. Retrieved the exact source snapshot and metadata. Stopped the manual Go module ZIP acquisition after its path validator failed repeatedly; no ZIP was accepted. Toolchain remained unextracted and unexecuted. No build, install, signature, VM, model request, unload or engineering session. Full accounting and failure attempts: `evidence/e21r2f/acquisition-report.md`.


## E2.1R.2J — supervised provisioning preflight stopped

The one-attempt operator authorization was used for preflight only. Reverified Go archive (58,031,199 bytes; SHA-256 `984521ae978a5377c7d782fd2dd953291840d7d3d0bd95781a1f32f16d94a006`), vfkit source snapshot (`e21489ddc438a0058fe1a96166abdba6ac4811caf8f1f7e94e217ad330c7a281`), and frozen go.mod/go.sum hashes. Confirmed private staging tree mode 0700 and empty. `/usr/bin/timeout` cancellation probe returned 124 as expected. `nettop` monitoring failed with exit 70 / `NStatManagerCreate failed`; `df` and `du` only provide snapshots. Stopped before archive inspection/extraction and network access as required. Zero modules acquired; no Go commands, tests, builds or other prohibited operations. Changed: staging preflight evidence files; `evidence/e21r2j/supervised-provisioning-preflight.md`; protected STATE/SESSIONS/EVIDENCE updates with verified snapshots. Source, dependency, configuration, and Git files are unchanged. Candidate lessons are recorded in the preflight report only; none promoted or indexed. No authorization for further network or software execution inferred. See `evidence/e21r2j/supervised-provisioning-preflight.md`.


## E2.1R.2K — operator procedure preparation only

Recorded operator-supplied native Terminal nettop evidence, explicitly distinct from agent-context failure; cause remains unverified. Reverified pinned archive and frozen manifest hashes, inspected archive metadata without extraction, and prepared `evidence/e21r2k/operator-native-go-provision.sh` plus monitoring guidance. Script syntax check `/bin/bash -n` passed (exit 0); script was not executed. No network, module, Go, build, test-suite, install, signing, VM, inference or engineering operations. Toolchain, source-work and cache destinations remain empty; only authorized preflight evidence is present. Candidate lessons are recorded in the preparation report only, not promoted or indexed. Changed files: E2.1R.2K script and report; protected STATE/SESSIONS/EVIDENCE updates via verified snapshots; static archive-preflight evidence under `runs/e21r2i/staging/native-go-acquisition/evidence/preflight/`. Source/dependency/configuration/Git inputs unchanged. Next action requires fresh operator approval before native Terminal execution.


## E2.1R.2K — targeted script corrections and offline validation

Preserved the original operator provisioning script byte-for-byte (SHA-256 `a8b1de85a51d396ca0fe5c6ad3ebc7424f043f3d006c54abf6328be93753915d`). Corrected canonical go.sum lookup, offline GOPROXY replacement, graph/download/target-closure reconciliation, monitor-aware evidence finalization, run ID/path validation, and cancellation/readiness reporting. Corrected provisioning SHA-256: `c98183cd1c4582e35dbef471987238be1793327f732751f088f33607024ffce5`; launcher SHA-256: `73df46076688e2ceca12897432a9570c901fa10be577da068cf01a33bd0b72cd`. Bash syntax checks passed for both scripts and the Terminal 2 monitor; ten offline synthetic checks passed under runner attempt `9a629a7c-a84a-4d9a-b335-f77f6bff1434` (exit 0). Earlier failed synthetic attempts and the initial runner import-path failure remain preserved and documented. No provisioning, extraction, Go execution, download, network access, build, installation, signing, VM, inference, or Stage A acceptance. Candidate lessons recorded only in the E2.1R.2K report; no promotion. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD. Fresh explicit operator approval is required before execution. See `evidence/e21r2k/operator-provisioning-script.md`.


## E2.1R.2K — macOS timeout compatibility fix

The operator reported two native Terminal attempts stopped because `/usr/bin/timeout --help` returned 1 despite valid help text. Preserved both attempts and their incomplete markers at `runs/e21r2i/staging/native-go-acquisition/evidence/operator_20261205T153550Z_9441/` and `operator_20261205T153626Z_9756/`; neither advanced to functional probes or provisioning. Changed only timeout compatibility handling in the launcher and provisioning script: help output/exit are informational, while normal and expiration probes are functional acceptance checks. Provisioning hash `bd62a31cde10a27bb6328520bacba5827bf5abc40ca576b341b46ec78652c63f`; launcher hash `41e0392faae4310efaadaa742318617c1cd47d8661da77a00cf3cba25f0be3ba4`. Targeted offline runner attempt `b106034a-79a3-429c-95db-d559d7ab82c7` passed (exit 0): Bash syntax 0/0, help 1 with usage, normal timeout 0, timeout expiry 124, and `-k` expiry 124. Staging work/toolchain/caches are empty; no download, extraction, Go execution, network, build, installation, signing, VM, inference or Git mutation. Candidate lesson recorded in report only. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD. Fresh operator authorization is required.


## E2.1R.2K — single-terminal workflow follow-up

Latest operator attempt `operator_20261205T154645Z_10680` stopped after timeout preflight because `monitor.ready` was missing; operator reports no acquisition. Preserved all partial evidence. Rechecked PIDs 11005/11006 absent; PID 10732 remains interactive zsh and was not signalled. Captured cleanup observation at `runs/e21r2i/staging/native-go-acquisition/evidence/operator_20261205T154645Z_10680/monitor-cleanup-recheck.txt`. The launcher now owns monitor startup/readiness and staging snapshots, eliminating Terminal 2/manual run-ID transfer; INT/TERM handling is installed before monitor child startup and startup cancellation fails before acquisition. Preserved prior current launcher/provisioner versions as `operator-native-go-launch-pre-cancel-fix-v4.sh` (`f46711d131c1c15138c0c2322ba608842383820b37f3f35292a94d7f67c50dfd`) and `operator-native-go-provision-pre-cancel-fix-v4.sh` (`d9dd6aa4d54d2ced21fe4a9cc565a42e8b26932d2303e0ba743dd81ee59d0d0b`). Current launcher SHA-256 `4a4a67a61e8563b268c326fb5442d6334322d704065c31d0079add34bad39dd8`; current provisioner SHA-256 `d9dd6aa4d54d2ced21fe4a9cc565a42e8b26932d2303e0ba743dd81ee59d0d0b`. Runner syntax attempt `3926dfa6-31f4-412c-8329-c7a8f65aaf2b` passed (exit 0); targeted nested-timeout child test `21cc8999-8dba-4762-978a-985d1a9f61e8` passed (1 test, exit 0). Rehashed pinned archives/manifests; staging destinations remain empty and mode 700. No extraction, Go, network, build, test suite, install, signing, VM, inference or hold release. Candidate lesson about automating operator coordination is recorded in the E2.1R.2K report only. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD.


## E2.1R.2K — native Go provisioning evidence review

Reviewed successful operator run `operator_20261205T162615Z_14100`; no acquisition was repeated. Verified completion and sealed inventory: 202 eligible files, all SHA-256 records match, list matches actual eligible files; outer timeout exit 0, launcher signal NONE, monitor shutdown recorded. All 43 timed command records were expected: 41 exit 0; timeout help exit 1 informational; expiry probe 124 expected. Pinned archive/source/manifest identities and archive safety outputs match. Go 1.25.6 darwin/arm64. Frozen manifests unchanged. Module graph 274, downloaded 70, checksum reconciliation PASS; offline go mod verify PASS; target closure 343 unique package records and 33 modules, all acquired. Sampled process-only Go traffic estimate 91,601,989 bytes; no hostname or complete traffic claim. Peak staging 597,724 KiB; launcher elapsed 18s. Added separate post-seal review-time hash manifest for 70 module ZIPs; original run evidence was not changed. Changes: `evidence/e21r2k/native-provisioning-evidence-review.md`, `evidence/e21r2k/reviews/operator_20261205T162615Z_14100/module-archive-review-time.sha256`, and protected STATE/SESSIONS/EVIDENCE updates using verified snapshots. No build, tests, install, signing, VM, inference or hold release. Candidate lessons recorded in review only, not promoted. Recommend accept E2.1R.2K dependency sub-scope; Stage A remains PARTIAL / HELD because Qwen, Ubuntu lock, and vfkit executable blockers persist. Next: exact one-build offline ARM64 authorization.


## E2.1R.2L — offline vfkit build qualification

Operator accepted the E2.1R.2K dependency/offline-verification sub-scope as PASS and authorized one source-pinned, offline Darwin ARM64 vfkit build. Verified Go/source archives, exact 84-file staged source tree, pinned commit, frozen manifests, and isolated module cache. The sole Go build exited 0 in 39.01 seconds real with `GOPROXY=off` under the deny-network profile. Read-only checks found thin ARM64 Mach-O, pinned `gitVersion` linker value and output SHA-256 `025bab5d38521f08b2b360c1d5a9df13cc509907798ec74c3294d0b92864959d`. Final `LC_BUILD_VERSION` inspection found `minos 27.2`, not the requested 13.0; scoped qualification is FAIL and no rebuild was attempted because the one-build authorization is consumed. Go metadata also reports ambient `vcs.modified=true` without a revision from the unrelated home-directory Git root, while staged source bytes exactly match the pinned archive. Linker generated an ad-hoc signature; binary was not executed. No tests, signing operation, installation, VM, inference or Git mutation.

Corrected report and non-active candidate lesson/index entry record the mismatch. Protected continuity updates used verified pre-update snapshots under `evidence/continuity-snapshots/e21r2l-vfkit-target-correction-before-*/`. The original build record remains preserved. Next: separately authorize one corrected offline build and require final load-command verification of macOS 13.0 before any later signing/runtime authorization. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD. Local persistence verified; independent backup not verified.


## E2.1R.2M — corrected offline vfkit build qualification

Diagnosed the E2.1R.2L minos 27.2 result without changing source or dependencies. The Makefile's `CGO_CFLAGS` did not set the final external link target; Apple Clang used SDK 27.2 as its minimum when `MACOSX_DEPLOYMENT_TARGET` was unset. Go 1.25.6 cgo/linker docs, vfkit's Makefile/docs, and pinned vz v3.7.1 source support macOS 13.0. A no-action clang driver trace confirmed that process-local `MACOSX_DEPLOYMENT_TARGET=13.0` emits `ld -platform_version macos 13.0.0 27.2`. Reused accepted Go/source/dependencies/caches and verified source, module cache and frozen manifests; no acquisition or network access. One corrected build completed with exit 0 in 31.97 seconds real. Read-only checks: thin ARM64 Mach-O, `minos 13.0 sdk 27.2`, correct pinned `gitVersion`, linked libraries, and SHA-256 `82cb3aa053dfead07578faf6023747bb4bd4e2ed4a01a053caf1080f93379d05`. Previous E2.1R.2L binary remains unchanged. No tests, signing, installation, binary execution, VM, inference or Git mutation. Added report and non-active candidate lesson/index entry. Protected continuity updates used exact-byte verified snapshots at `evidence/continuity-snapshots/e21r2m-vfkit-build-before-*/`. Stage A remains PARTIAL / HELD; Stage B NOT READY; live inference HELD. Next: separate authorization for signature/entitlement verification and runtime qualification.


## E2.1R.2N — minimal vfkit native launch

Inspected accepted output without modification; before/after hash remained `82cb3aa053dfead07578faf6023747bb4bd4e2ed4a01a053caf1080f93379d05`. Existing linker-signed ad-hoc signature passed strict verification; no TeamIdentifier or embedded entitlements. Pinned Makefile uses its ad-hoc `vf.entitlements` signing recipe for VM support, including `com.apple.security.virtualization`; current binary is not qualified to create VMs. Source control flow confirms Cobra `--version` exits before VM setup. One run under deny-network sandbox and isolated HOME/TMP/cwd exited 0 in 0.349069 seconds with `vfkit version: v0.6.4`, empty stderr, process reaped. Host arm64 macOS 27.2.1. No VM, signing, installation, tests, inference, source/dependency changes, compilation or Git mutation. Evidence/report `runs/e21r2n/evidence/F175A174-4089-4B12-9C3E-524614CE547C/` and `evidence/e21r2n/vfkit-minimal-native-launch.md`; candidate lesson added. Protected continuity updates use exact-byte snapshots in `evidence/continuity-snapshots/e21r2n-vfkit-launch-before-*/`. Stage A remains PARTIAL / HELD; Stage B NOT READY; live inference HELD. Next: separately authorize project entitlements signing on a private copy, then separately authorize a bounded disposable VM launch.


## E2.1R.2O — vfkit ad-hoc entitlement signing and guest readiness

The accepted binary and pinned source archive/entitlement file verified before signing. Pinned `vf.entitlements` byte hash `8cc95eb3bbc7b6d3f76157303e85179c15063acfd30375afa940caa35dba9b98`; exactly three expected keys: virtualization, network client, network server. Performed the one authorized ad-hoc signing operation on a fresh private copy under deny-network. Exit 0 in 0.029618 s. Strict verification and semantic entitlements, thin arm64, minos 13.0, and pinned commit passed. Signed output SHA-256 `9c3694e75343f75170febb55e400fd008ea3378cef4c8dcc8f3a22f68ad54308`; original unchanged at `82cb3aa053dfead07578faf6023747bb4bd4e2ed4a01a053caf1080f93379d05`. Binary not executed; no VM/install/test/compile/inference/Git change. Read-only assessment found the qualified Ubuntu installer ISO can support a no-NIC installer-boot qualification; exact guest apt closure remains absent and private-socket tool unresolved. Evidence `runs/e21r2o/evidence/64019EBA-5B46-432E-8E61-E592AA1DC747/`, report `evidence/e21r2o/vfkit-entitlement-signing-and-guest-readiness.md`. Candidate lesson recorded. Protected docs updated with exact-byte verified snapshots under `evidence/continuity-snapshots/e21r2o-vfkit-sign-before-*/`. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD. Next: separate authorization for one bounded no-NIC installer VM launch using the signed copy and verified ISO; do not install packages until offline closure is qualified.


## E2.1R.2P — first disposable vfkit VM boot attempt

The signed vfkit, pinned commit and qualified Ubuntu ISO identities passed preflight; command config was 2 vCPU/2 GiB, EFI, ISO read-only, no NIC, no shared dirs, no writable guest disk, deny-network. One process invocation exited 1 after 0.555781 s with `operation not supported by device`, before the `virtual machine is running` marker; serial output empty. Static pinned-source diagnosis: `virtio-serial,stdio` calls `termios.Tcgetattr` on stdin; bounded detached stdin `/dev/null` caused failure before VM creation. The source's file-backed serial logging path avoids the TTY requirement. No retry or install. VM creation FAIL, guest boot INCONCLUSIVE, config network isolation/artifact preservation/cleanup PASS. PID and process group absent; signed binary, original and ISO unchanged. Post-run ps spawn denied after process exit; independent liveness probes reconciled cleanup. Evidence: `evidence/e21r2p/vfkit-disposable-vm-boot.md`, `runs/e21r2p/evidence/58A4DFA0-B93C-4182-BD86-F5745FDCF58D/`. Prelaunch-only harness abort kept separately. Candidate lesson added. Protected updates use exact-byte snapshots at `evidence/continuity-snapshots/e21r2p-vfkit-vm-before-*/`. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD. Next: separately authorize a new bounded attempt using `virtio-serial,logFilePath`.


## E2.1R.2Q — file-backed serial disposable VM boot

Executed one authorized bounded offline launch after preserving E2.1R.2P's TTY-dependent stdio failure and the prelaunch abort. Preflight reverified the signed vfkit, ISO, entitlements, architecture, deployment target, source commit, and pinned serial syntax. Configuration was ARM64, 2 vCPUs, 2 GiB, EFI, read-only installer ISO, fresh private EFI vars, file-backed serial, no writable guest disk, network interface, shared directory, or host integration; network-deny profile active. VM-running marker at 0.097657 s. Serial reported Ubuntu 24.04.5 LTS on hvc0 and waiting for cloud-init: guest boot PASS, separate from host VM-running state. Scanner did not recognize the Ubuntu banner and observation ended at 50 s. No EFI/bootloader marker or installer interaction. SIGINT then SIGTERM cleanup stopped and reaped vfkit; exit 0, total 55.017196 s, PID and PGID absent. Signed binary, ISO and accepted original hashes unchanged. All six scoped dispositions PASS; this does not qualify installation, package closure, complete isolation, Stage A/B, or inference. Evidence/report: `evidence/e21r2q/vfkit-disposable-vm-boot.md`, sealed run `runs/e21r2q/evidence/3689F422-4C5E-4BD2-8483-B5F5E0F48B58/`. Existing candidate lesson received a validation addendum, not a duplicate. Next step: resolve the exact Ubuntu ARM64 package closure and offline apt simulation before separately authorized disposable-disk installation. Protected documents updated after exact-byte snapshots in `evidence/continuity-snapshots/e21r2q-vfkit-vm-before-*/`.


## E2.1R.2R — Offline Ubuntu package closure work

Read the existing guest requirements, six-entry signed Noble ARM64 index lock, previous partial package candidates, ISO, and accepted E2.1R.2Q serial evidence. Read-only gpgv passed all three InRelease signatures, and each compressed index matched its frozen size/hash. Parsed candidate package records from the signed indexes without implementing dependency resolution. Bubblewrap 0.9.0-1ubuntu0.3 arm64 is a direct candidate (49,976 bytes; SHA-256 dce3a2e5f0302eab717a64fe9c9411fe2d40469e2a7946e0f2ce1420a61025c3; noble-security/main). It depends on libc6, libcap2 and libselinux1, and Recommends procps. Base manifest reports compatible versions but is not the target guest dpkg status. python3.12-venv is optional with no identified project requirement; socat is unnecessary if the private VSOCK relay uses Python AF_VSOCK, pending runtime checks. Qwen archive is unstaged and native dependencies remain unknown.

Host is Darwin arm64 with no apt/apt-get/dpkg/dpkg-deb or QEMU. Docker CLI exists, but even read-only daemon inspection found no running daemon; no container or VM was started. No `.deb` files were downloaded; no apt simulation ran. Installer ISO casper manifests are live/installer inventories rather than exact post-install status. Dependency resolution INCONCLUSIVE; package lock incomplete; `.deb` availability FAIL; index provenance/integrity PASS; package integrity and APT simulation INCONCLUSIVE. Full details/candidate metadata: `evidence/e21r2r/ubuntu-package-closure-assessment.md` and `runs/e21r2r/staging/package-closure/8CD92AF3-B665-4816-BE0B-855B8DDF21E6/`.

Added `runner/serial_console_classifier_e21r2r_v1.py` with the exact observed Ubuntu hvc0 and cloud-init wait markers. Offline validation against E2.1R.2Q preserved bytes passed; firmware/bootloader remain separate and unobserved, guest readiness not established. The earlier first validation failure due to the host Python type-hint version is preserved. Updated existing candidate lessons e21r2e (package closure) and e21r2p (serial handling), without duplicates. Continuity documents updated after exact-byte snapshots under `evidence/continuity-snapshots/e21r2r-package-closure-before-*/`.

Next requires separate authorization for one bounded, network-denied disposable Ubuntu ARM64 base installation from the qualified ISO, followed by a no-download native APT simulation against actual dpkg status and frozen indexes. Then request exact bounded `.deb` acquisition for solver output. No acquisition, install, VM launch, inference, global configuration or Git changes. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD.

## E2.1R.2S prelaunch disposition

Qualified inputs reverified. The qualified EFI path needs installer boot menu input for unattended installation. No VM or disk was created. See `evidence/e21r2s/prelaunch-disposition.md`. Stage A PARTIAL / HELD. Stage B NOT READY. Live inference HELD.

## E2.1R.2T operator handoff

Prepared and sealed the graphical launcher and local NoCloud seed. The supervised run is pending the operator GRUB step. See `evidence/e21r2t/operator.md`. Stage A PARTIAL / HELD. Stage B NOT READY. Live inference HELD.

## E2.1R.2T interrupted run and retry handoff

Subiquity rejected reserved account name operator before installation. VM stopped and the original attempt verified. Retry kit uses locked account e21local and a fresh destination. See `evidence/e21r2t-retry/recovery.md`. Stage A PARTIAL / HELD. Stage B NOT READY. Live inference HELD.

## E2.1R.2T attempt-03 installed base

Base install, disk boot, and package-state capture PASS. The guest mounted CIDATA and verified archive.gpg, but nine nested repository paths were absent as spelled in the manifest. APT resolution and simulation did not run. Preserve the installed disk and use the recovered actual dpkg status in a future native resolver session. See evidence/e21r2t-attempt-03/serial-recovery and runs/e21r2t/attempt-03/result.json. Stage A PARTIAL / HELD. Stage B NOT READY. Live inference HELD.

## E2.1R.2U local repository media

Corrected ISO names verified in the guest and all package inventory rows matched the accepted base. Native APT update stopped on missing optional AppStream DEP-11 metadata before simulation. Preserve the base and clone. See `runs/e21r2u/outcome.md`. Stage A PARTIAL / HELD. Stage B NOT READY. Live inference HELD.


## E2.1R.2V — Isolated APT target correction attempt

Accepted the E2.1R.2U scope and preserved its base guest, repository media, previous clone and historical evidence. Prepared one new APFS clone and a read-only private repository ISO. Preflight reverified the signed vfkit, accepted base disk, six frozen Packages index identities, three InRelease signatures, and media manifest. The attached ISO's `capture` script was privately patched to compare the 466-package inventory and set isolated DEP-11 target overrides. A first launcher stopped before vfkit because it treated the accepted EFI variable-store file as a directory. The next supervisor invocation stopped before vfkit because `sandbox-exec` returned `sandbox_apply: Operation not permitted` under Codex's restricted shell. Both failures were preserved. An approved run outside that shell restriction invoked the same `(deny network*)` profile.

vfkit reported VM running; the guest evidence service ran. Independently normalized serial output matched all 466 installed inventory rows against the accepted inventory digest. The service's actual APT trace showed no added target options and requested DEP-11 Components. Source inspection identified why: autoinstall late-commands copied the original seed script into `/usr/local/sbin/e21-capture`, and the installed unit executes that path; editing the later attached CIDATA copy has no effect on it. APT reached `Reading package lists... Done` after fetching six Packages payloads but failed on three absent DEP-11 Components files. The service stopped before simulation. No package transaction, package lock, acquisition list or install was produced.

The guest-initiated VM shutdown exited 0 after 156.954 seconds; vfkit logged `VM is stopped` and its process group was absent. The accepted base guest hash remained unchanged; the disposable clone and private EFI mutation are preserved. The preboot continuation manifest differs only for the EFI file because firmware updated the private copy; the final manifest covers the postboot state. Evidence and final scope dispositions are in `runs/e21r2v/attempt-01/qualification.md`. Existing holds remain. No Git mutation, package acquisition, package install, Qwen run or inference occurred.

Captured a deduplicated candidate addendum in `lessons/candidates/e21r2e_supply_chain.md`: installed guest service copies are runtime authority; verify actual commands; COW clones preserve accepted base identity. No candidate promotion or policy change.

Next: separately authorize one bounded offline resolution boot on a fresh clone after correcting and hash-verifying the installed service path before execution, using a verified local guest-file modification mechanism. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD.


## E2.1R.2W — installed-service deployment preflight

Preserved all E2.1R.2V and earlier evidence. Rehashed the accepted base guest at `890dc181afaeca72b85d9f40f24a3880159eb52af98445593ba87c5d226d8d13`; no write or clone was made. Inspected the exact unit and installer configuration: `ExecStart=/usr/local/sbin/e21-capture`; install late-commands copy the seed capture script to that path and enable the oneshot unit. The preserved unit gives no explicit cloud-init ordering. Cloud-init package 26.1 and the original seed ID are known, but no current guest `/var/lib/cloud` state, effective config/unit output, or installed service executable hash/owner/mode is available. Targeted host tool lookup found only hdiutil/diskutil among relevant disk tools; debugfs, guestfish, virt-customize, e2fsck, ext4fuse, guestmount, virt-filesystems, qemu-nbd and qemu-img were absent.

No currently available supported offline mechanism establishes deployed identity and fail-closed service ordering. Cloud-init remains a hypothesis; a VM launch solely to discover whether it replays the seed or wins the service race is prohibited. Therefore no disposable clone or VM was created, and no APT update, resolver, simulation, package lock, or acquisition request was produced. Deployment readiness INCONCLUSIVE; conditional execution NOT EXECUTED; base preservation PASS. Full evidence: `runs/e21r2w/prelaunch-disposition.md` and `runs/e21r2w/source-inspection.md`.

Extended the existing E2.1R.2E candidate lesson with deployment identity verification for agent-generated software and automated QA. No candidate promotion, package acquisition, install, network, inference, or Git mutation. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD; Qwen runtime dependencies unresolved.


## E2.1R.2X — offline maintenance prelaunch

Preserved all earlier attempts and the accepted Ubuntu base. Read-only inspection of the pinned ISO found the EFI `Try or Install Ubuntu Server` entry, Subiquity live image, and native e2fsprogs/util-linux/bash/systemd packages. Created one fresh APFS clone and private EFI copy; clone SHA-256 matches accepted base `890dc181afaeca72b85d9f40f24a3880159eb52af98445593ba87c5d226d8d13`. Built a private read-only correction ISO with exact service source, checksum, unchanged unit and accepted inventory; every extracted member matches its staged source. The one-use launcher verifies accepted input identities, signed repository metadata, isolated device topology, no NIC/shared directory and per-boot deadlines. It pauses only for the operator's TTY2 shell command, then gates the second authorized APT boot on successful maintenance markers and clean shutdown. No VM or package operation has yet occurred. See `runs/e21r2x/attempt-01/prelaunch-disposition.md`.

Maintenance boot, filesystem inspection, service correction, installed-system boot, APT update/resolution/simulation, package-lock qualification and runtime cleanup remain NOT EXECUTED. Accepted artifacts and historical evidence are preserved. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD.


## E2.1R.2X path diagnosis and preflight correction

Preserved the operator's prelaunch error. `ROOT` correctly resolved to the InspectAITrial project root, but the launcher constructed accepted inputs under `ROOT/runs` and `ROOT/evidence`, omitting `engineering_benchmark`. The reported path was missing; it was not evidence of corrupt bytes or a wrong expected hash. Located and independently hashed the accepted base guest and prepared clone; both matched `890dc181afaeca72b85d9f40f24a3880159eb52af98445593ba87c5d226d8d13`. The vfkit, ISO, repository media, inventory and index-lock locations were checked and matched their accepted/current frozen identities. EFI and inventory lookups in the pin map also needed Path keys instead of strings. Both defects are fixed without modifying pins or artifacts.

The new non-launching preflight completed successfully: strict signature, complete repository manifest, six frozen Packages index hashes, three signed InRelease records, and exact auxiliary-media membership/label passed. It did not create `attempt.started`, invoke vfkit, or start a VM. Codex's process query remains unavailable under sandbox; the exact-binary process check runs in the operator's native Terminal before execution. Details: `runs/e21r2x/attempt-01/launcher-path-failure.txt` and `preflight-only.json`.

Added the deferred Strata/Ollama/MLX evaluation requirements to the architecture roadmap. No internet access, downloads, installation, inference, Git changes, or qualification-hold changes occurred.


## E2.1R.2X — maintenance boot path diagnosis

Reconciled the one-use attempt-01. vfkit ran and exited 0 after 156.66 seconds; serial shows the installed Ubuntu 24.04.5 ARM64 guest's capture service, not the live Subiquity environment. The service could not mount CIDATA, emitted `E21_CAPTURE_FAILED`, and the VM shut down before maintenance interaction. The likely boot-selection cause is the copied installed EFI variables reused without `,create`, compounded by placing the writable disk before the installer ISO; the prior successful installer launcher uses fresh EFI with `,create` and ISO-first ordering. The result JSON's `deadline` label is a supervisor-classification bug because elapsed time was far below the 900-second limit. The clone and its EFI changed; the accepted base and qualified artifacts did not. No current vfkit/launcher process remains. Diagnosis evidence: `evidence/e21r2x-maintenance-failure/diagnosis.md`. No VM was launched during diagnosis, and no retry is authorized. Existing holds remain.


## E2.1R.2X attempt-02 preparation

Preserved attempt-01 and the accepted base. Created one fresh `/bin/cp -c` APFS clone and verified its SHA-256 against the accepted 16 GiB base pin. Copied the accepted EFI variable state only for the later installed-system boot; left a separate fresh maintenance EFI path for vfkit `,create`. Reused the successful attempt-03 ISO-first GUI boot recipe and existing attempt-01 bounded launcher/evidence behavior. Added a pure shared argv builder and exit classifier, then passed 12 synthetic offline regression cases through `test_evidence_v1.py`, including the actual attempt-01 scenario. No VM was launched. Final non-launching preflight and knowledge-manifest verification are pending. Next safe action is complete that preflight, then have the operator run the prepared one-copy Terminal command and follow the exact live-installer marker/TTY2 instruction. No retry if either preflight or runtime gate fails; existing holds remain.


## E2.1R.2X attempt-02 final preflight and handoff

The failed attempt-01 remains unchanged. Attempt-02 uses a fresh `/bin/cp -c` APFS clone and passed all 12 offline synthetic classification/argv/installer-marker cases. The non-launching preflight verified pinned inputs, strict vfkit signature, repository member hashes and signed metadata, corrected E21FIX media, exact separate EFI/device configurations, private staging, the host network-deny profile, native no-active-vfkit check, and continuity manifest integrity. Its machine-readable result and exact argv are in `runs/e21r2x/attempt-02/preflight-only-final.json`; the 27-file preparation seal is `preflight-evidence-final.sha256`. The knowledge manifest was refreshed and verified after the final continuity snapshots and preparation seals were recorded. No VM was launched and no attempt marker exists. Next step is the operator's one-copy command and TTY2 action only after Terminal reports all three positive live-installer markers. Any incorrect boot or failed gate ends this one-use attempt without retry. APT work remains conditional and unexecuted. Existing holds remain unchanged.


## E2.1R.2X attempt-02 live maintenance diagnosis

Inspected attempt-02 read-only after the operator's sudo TTY2 command. Maintenance script executed but failed closed on an unexpected capture-service enablement link after filesystem checks and base inventory verification, before target verification or writes. No evidence records the actual link target; do not guess it. Accepted base and clone hashes match. Supervisor recorded explicit guest failure, clean VM stop, exit 0 at 656.82/900 seconds, no deadline trigger and no remaining process group; no installed-system APT boot began. The 44-entry attempt seal verifies with zero mismatches. Confirmed that missing live-installer announcement came from a literal `subiquity` serial-marker requirement absent from serial despite operator-visible Subiquity GUI, not buffering. Recorded candidate lessons for TTY2 privilege assumptions, captured symlink preconditions and phase-appropriate live-installer evidence. No retry, VM operation or attempt-evidence modification. Next safe action: preserve this failed attempt; separately authorize targeted inspection/correction of the actual symlink precondition and classifier before any new launch. Holds unchanged.


## E2.1R.2X comprehensive maintenance precondition review

Read attempt-02 and full staged maintenance workflow. Confirmed the script failed on a raw symlink-text assumption after read-only topology, ext4 and package-state checks; it did not reach writes. The actual symlink target remains unknown. Reviewed service unit, executable path, APT source, cloud-init and shutdown behavior. Confirmed the host lacks ext4 reader tools; only the qualified Ubuntu live maintenance path can inspect the guest, and attempt-02 is not a corrective target. Added a read-only diagnostic collector with guest-root symlink resolution and aggregate findings, corrected live-installer detection using the actual serial-console phrase, and made sudo explicit in the shared operator instruction helper. The latest regression suite passed 23/23 via `runner/test_evidence_v1.py`, evidence `test-attempts/d75520eb-5a62-4736-bdc0-7bf0ca74cc22/`; earlier attempts remain preserved. Refreshed the assessment and candidate lesson through verified snapshots. No VM boot, disk/media change, package operation, external access, or Git mutation. Next: obtain a separate bounded authorization for new private clone/media and one maintenance plus one installed-system APT sequence; preserve holds.


## E2.1R.2X comprehensive maintenance precondition review

Read attempt-02 and full staged maintenance workflow. Confirmed the script failed on a raw symlink-text assumption after read-only topology, ext4 and package-state checks; it did not reach writes. The actual symlink target remains unknown. Reviewed service unit, executable path, APT source, cloud-init and shutdown behavior. Confirmed the host lacks ext4 reader tools; only the qualified Ubuntu live maintenance path can inspect the guest, and attempt-02 is not a corrective target. Added a read-only diagnostic collector with guest-root symlink resolution and aggregate findings, corrected live-installer detection using the actual serial-console phrase, and made sudo explicit in the shared operator instruction helper. The latest regression suite passed 23/23 via `runner/test_evidence_v1.py`, evidence `test-attempts/eb50a1b0-07ba-4269-9e08-a2a74ff03515/`; earlier attempts remain preserved. Refreshed the assessment and candidate lesson through verified snapshots. No VM boot, disk/media change, package operation, external access, or Git mutation. Next: obtain a separate bounded authorization for new private clone/media and one maintenance plus one installed-system APT sequence; preserve holds.


## E2.1R.2X comprehensive maintenance precondition review

Read attempt-02 and full staged maintenance workflow. Confirmed the script failed on a raw symlink-text assumption after read-only topology, ext4 and package-state checks; it did not reach writes. The actual symlink target remains unknown. Reviewed service unit, executable path, APT source, cloud-init and shutdown behavior. Confirmed the host lacks ext4 reader tools; only the qualified Ubuntu live maintenance path can inspect the guest, and attempt-02 is not a corrective target. Added a read-only guest-root-aware diagnostic collector with aggregate findings, corrected live-installer detection using the actual serial-console phrase, and made sudo explicit in the shared operator instruction helper. The latest regression suite passed 23/23 via `runner/test_evidence_v1.py`, evidence `test-attempts/01941eef-eec1-4b43-92c1-c8d52d2751fa/`; earlier attempts remain preserved. Refreshed the assessment and candidate lesson through verified snapshots. No VM boot, disk/media change, package operation, external access, or Git mutation. Next: obtain a separate bounded authorization for new private clone/media and one maintenance plus one installed-system APT sequence; preserve holds.


## E2.1R.2X comprehensive maintenance precondition review

Read attempt-02 and full staged maintenance workflow. Confirmed the script failed on a raw symlink-text assumption after read-only topology, ext4 and package-state checks; it did not reach writes. The actual symlink target remains unknown. Reviewed service unit, executable path, APT source, cloud-init and shutdown behavior. Confirmed the host lacks ext4 reader tools; only the qualified Ubuntu live maintenance path can inspect the guest, and attempt-02 is not a corrective target. Added a read-only guest-root-aware diagnostic collector with aggregate findings, corrected live-installer detection using the actual serial-console phrase, and made sudo explicit in the shared operator instruction helper. The latest regression suite passed 24/24 via `runner/test_evidence_v1.py`, evidence `test-attempts/c500839e-8690-426e-9fc1-f63faff9204a/`; earlier attempts remain preserved. Refreshed the assessment and candidate lesson through verified snapshots. No VM boot, disk/media change, package operation, external access, or Git mutation. Next: obtain a separate bounded authorization for new private clone/media and one maintenance plus one installed-system APT sequence; preserve holds.


## E2.1R.2X comprehensive maintenance precondition review

Read attempt-02 and full staged maintenance workflow. Confirmed the script failed on a raw symlink-text assumption after read-only topology, ext4 and package-state checks; it did not reach writes. The actual symlink target remains unknown. Reviewed service unit, executable path, APT source, cloud-init and shutdown behavior. Confirmed the host lacks ext4 reader tools; only the qualified Ubuntu live maintenance path can inspect the guest, and attempt-02 is not a corrective target. Added a read-only guest-root-aware diagnostic collector with aggregate findings, corrected live-installer detection using the actual serial-console phrase, and made sudo explicit in the shared operator instruction helper. The latest regression suite passed 24/24 via `runner/test_evidence_v1.py`, evidence `test-attempts/c500839e-8690-426e-9fc1-f63faff9204a/`; earlier attempts remain preserved. Refreshed the assessment and candidate lesson through verified snapshots. No VM boot, disk/media change, package operation, external access, or Git mutation. Next: obtain a separate bounded authorization for new private clone/media and one maintenance plus one installed-system APT sequence; preserve holds.


## E2.1R.2X attempt-03 preparation and final preflight

Prepared one fresh private clone, final labeled read-only E21FIX media, distinct maintenance and installed EFI states, and an attempt-03 launcher derived from the previously qualified attempt-02 supervisor and shared argv/classifier components. The maintenance path gathers the complete guest-root-aware diagnostics before any write, verifies exact service deployment identity, and fails closed on safety-critical mismatches. It uses the actual attempt-02 live-installer serial fixture and displays the authorized sudo command for the unprivileged TTY2 shell. The installed boot remains conditional on maintenance success and cleanup. The 28-case regression suite passed; the full non-launching preflight passed after preserving and correcting the fixture-path and Joliet-label findings. No VM, package install/acquisition, network access, or inference occurred. Next: operator runs the one-use Terminal command and follows the printed live-installer/TTY2 gate; do not retry after material failure. APT qualification remains pending. Holds unchanged.


## E2.1R.2X attempt-03 review and engineering direction change

Reviewed the actual attempt-03 runtime, not just its passing preflight. The VM started the live installer; the maintenance TTY2 command ran and captured the actual ext4 guest state read-only. The only failed finding was missing cloud-init boot-finished with status errors count zero. No write phase, correction, installed-system APT boot, package install, or acquisition occurred. Attempt clone and accepted base remained at the same pinned digest. The supervisor later misclassified diagnostic source text as an installed-service runtime marker; monitor and serial chronology prove this was a false positive. Evidence seal: 38/38 entries match; VM stopped, process cleanup passed. Reassessment found that the autoinstall intentionally creates a locked account, disables SSH/network, and enables a one-shot poweroff capture service. Recommended path is a separate fresh conventional installation with local administrator setup and, after separate authorization, a bounded NAT-connected trusted provisioning period. Restricted agent clones must omit the network device and keep the host deny-network profile. No VM was launched during this reassessment. Holds unchanged. See `evidence/e21r2x-reassessment/conventional-provisioning-plan.md`.


## E2.1R.2Y operational Ubuntu direction

Prepared, but did not start, a fresh conventional Ubuntu Server graphical installation. Existing accepted and historical guest disks remain untouched. Chose 4 vCPU, 8192 MiB RAM, and a sparse 64-GiB raw disk on the Mac Studio; installer and disk identities are pinned, and the non-launching preflight passed. No NIC, shared directory, agent, network, package download, or inference is part of this install. Temporary vfkit NAT is documented only as a future separately authorized trusted-operator provisioning phase; it must be removed before any restricted execution clone. Preserve attempt-03 lesson: arbitrary diagnostic payload text can resemble runtime marker strings, so supervisors need structured runtime events or standalone marker records. Candidate lessons remain candidates. Stage A PARTIAL / HELD; Stage B NOT READY; live inference HELD.


## E2.1R.2Y serial operation and initial health review

The operator reports completing local login/sudo, filesystem, dpkg, APT consistency, RAM/swap, LVM, loopback-only network, SSH absence, custom-service absence, and cloud-init-disabled checks on the fresh operational Ubuntu installation. `systemd-networkd-wait-online` timed out without a NIC, so systemd reports degraded. A non-blocking PAM lastlog module warning appeared; do not modify authentication configuration before read-only package/module ownership diagnosis. The graphical window became unreliable. Pinned vfkit logs have only nonfatal AppKit window-move warnings; the installed guest's hvc0 serial login worked. Prepared a direct native-Terminal `virtio-serial,stdio` launcher that requires TTY stdin/stdout, omits GUI/GPU and output piping, and retains the no-NIC network-deny profile. Host process-table check found no vfkit or launcher. No VM was launched and no disk/config/package/network change occurred in this review. Graceful guest shutdown remains unconfirmed by saved logs. See `runs/e21r2y/operational-base-v1/operational-verification.md`.


## E2.1R.2Y trusted provisioning readiness

After operator-reported reboot/login/sudo checks, host process inspection found no vfkit. A recovery checkpoint was created by the established APFS `cp -c -p` method; disk and EFI copies passed bytewise comparison. The original disk remains preserved as the last operator-verified offline base. The operator reported PAM 1.5.3-5ubuntu5.7 and optional `pam_lastlog.so` config with module absent; no auth changes. The only failed unit is no-network wait-online, cloud-init is disabled. Qualified Node 24.23.0 ARM64 is locally available but not installed; Qwen package/archive is unqualified and its exact Node/runtime requirements remain open. A single bounded trusted provisioning request now specifies official Ubuntu Noble sources, conditional DHCP via standard netplan, package roots, network/resource/time bounds, rollback, and offline verification. NAT and APT have not run. Candidate console lesson remains unpromoted. See `runs/e21r2y/operational-base-v1/trusted-provisioning-authorization.md`.


## E2.1R.2Y trusted provisioning completed

The operator reports that one approved network-enabled trusted session provisioned the designated APFS checkpoint using normal Netplan and APT, installed the authorized package set, rebooted and verified login/sudo, then launched the same checkpoint offline with the NIC omitted and host network denial applied. Offline login/sudo, systemd, dpkg/APT checks, tool versions and Python venv use reportedly passed. No agents, inference, Node, or Qwen ran. The interactive serial stream was not retained; exact transaction output, guest shutdown code, and elapsed time therefore remain operator-reported or inconclusive. Independent host checks found no remaining vfkit/launcher processes and recorded disk/EFI and accepted media hashes. Bubblewrap's simple unprivileged smoke failed at loopback configuration due enforced AppArmor `net_admin` denial; no policy change was made. A PAM lastlog warning persists without auth changes. The administrator credential was reported compromised: no value was recorded, the candidate remains stopped and unsealed, and both original/checkpoint copies are restricted until rotation or retirement. See `runs/e21r2y/operational-base-v1/trusted-provisioning-outcome.md`.

## E2.1R.2Y local runtime qualification preparation

The signed Node release checksum and staged Linux ARM64 archive were rechecked; archive structure and ELF ABI metadata were inspected without extraction or execution. Qwen v0.29.4 acquisition/provenance gaps were reconciled from existing local records, without network research. The authorized offline password-rotation/PAM/AppArmor session has a validated preflight and concise operator procedure but is awaiting native Terminal interaction; no VM has launched in this stage. Current checkpoint raw/EFI digests match the recorded identities. PAM/AppArmor guest findings remain pending. No package, security policy, authentication configuration, Node/Qwen, network, or inference changes occurred. Existing holds unchanged.


## E2.1R.2Y offline credential remediation completed

The operator reports private password change, successful fresh login and sudo authentication, and a stopped guest. Independent process inspection found no vfkit/launcher. Session start/end and exact shutdown status were not captured, so the 20-minute timing disposition is inconclusive. The unchanged original and potentially credential-bearing historical images remain restricted. The rotated checkpoint is sealed as a read-only development-base candidate, and a separate writable APFS clone is prepared but not booted. Operator-reported offline health checks passed. Bubblewrap remains blocked at enforced AppArmor; PAM's optional missing-module warning is documented and unchanged. Node runtime and Qwen remain unqualified. Next proposed execution is a bounded offline Node install/runtime test on the writable clone plus read-only AppArmor evidence collection; no policy change is proposed until distribution syntax/scope evidence is sufficient. Existing holds unchanged.


## E2.1R.2Y continuity safeguard implementation

After a continuity overwrite defect was identified, the existing snapshot helper was extended rather than replaced. The guarded update checks the current manifest and tracked target, snapshots exact prior record and manifest bytes, verifies hashes, stages the changed record plus new manifest, and rolls back when commit verification fails. Four disposable fixture tests pass; no authentication data or VM was used. Candidate lesson `e21r2y_continuity_preservation_guard_v1` documents the missed snapshot, preserved prior digest, corrective controls, and limitations. The safeguard is not promoted; tests do not establish power-loss atomicity or multi-writer safety.


## E2.1R.2Y Node.js offline runtime qualification preparation

The accepted sealed development-base candidate and prepared writable clone passed a non-launching offline preflight. Clone disk and EFI starting identities match the preserved seal record; the prior full comparison remains the basis for sealed-disk identity. Read-only media-v2 SHA-256 is 639dcc530b75ec8e368845def37236a0d7d98f6bada32a30940398363e0c52d8, containing the previously qualified Node 24.23.0 ARM64 archive pinned at 2887a787e600588c0bac69748f8544b5627aff1e6957634225e6f59940297d7b. Preflight confirmed a single writable clone disk, read-only media, serial stdio, no NIC/shared directories, and host network denial. No VM launched and no guest installation or runtime execution occurred; the operator must launch from native Terminal for private interactive authentication. Attempt evidence: runs/e21r2y/operational-base-v1/node-runtime-qualification-v1/preparation-result.json. Node installation/runtime, AppArmor remediation, restricted executor, Qwen, inference, and production platform remain unqualified; all holds unchanged.


## E2.1R.2Y Node runtime attempt-01 media and supervisor failure

The offline guest session failed closed before Node archive verification or installation because Ubuntu mounted the hybrid media with nojoliet and exposed ISO9660 primary name node-v24230-linux-arm64tar.xz, while the script expected node-v24.23.0-linux-arm64.tar.xz. The original archive digest remains valid; this was a transport-name defect, not a Node runtime failure. Operator reports guest poweroff at 2026-12-07T04:07:01Z and vfkit 'VM is stopped'. The lifecycle start record contains PID 21357 and deadline 04:35:00.529Z, but the supervisor raised PermissionError probing /bin/ps before writing a result; historical exit code and elapsed time remain INCONCLUSIVE. An independent host scan found no vfkit/launcher/supervisor process. Attempt clone v1 changed and is preserved as consumed; sealed development base remains unchanged. A fresh clone v2 and corrected media pass non-launching preflight. See node-runtime-qualification-v1/execution-failure-reconciliation.json and node-runtime-qualification-v2/attempt-02-preparation.json. No VM was launched in attempt-02.


## E2.1R.2Y Node attempt-02 corrections and final offline validation

Node attempt-01 failed at the media manifest before archive verification or installation; it was a filename transport defect, not a Node runtime failure. The guest-visible name was node-v24230-linux-arm64tar.xz under ISO9660/nojoliet, whereas the host hybrid listing exposed the long Joliet name. Attempt-01 lifecycle evidence lacks an exit code/result because its supervisor ran inside sandbox-exec and /bin/ps was denied. Independent process cleanup later passed; historical elapsed time and process exit remain inconclusive. The sealed base is unchanged; clone v1 is consumed and preserved. A fresh clone v2 and media v3 pass nonlaunch preflight; the v3 PVD primary namespace and host/Joliet view both contain node.tar with the original 31,143,308-byte archive digest. Linux guest mount behavior remains unverified until a new authorized execution. Supervisor tests passed 8/8 and sandbox boundary reproduction passed; media tests passed 7/7. Task-relevant retrieval test passed 2/2 after the prior E2.1R.2U outcome was registered with the supply-chain candidate; the candidate remains CANDIDATE. Seven continuity-guard tests pass, including explicit mutable-artifact reconciliation. All historical test failures remain preserved. See node-runtime-qualification-v1/execution-failure-reconciliation.json, node-runtime-qualification-v2/knowledge-retrieval-validation.json, and node-runtime-qualification-v2/attempt-02-authorization-request.md. No VM was launched in the corrective work. Existing qualification holds unchanged.
## E2.1R.2Y Node runtime attempt-02 execution outcome

One authorized offline interactive session ran from 2026-12-08T01:55:58.094Z to 2026-12-08T01:59:31.563Z (213.455 seconds). vfkit exited 0; the lifecycle supervisor reported PASS, no deadline, and an empty process group after cleanup. The operator reported guest systemctl poweroff; its initiation timestamp was not captured. The guest excerpt supplied no read-only mount, media manifest, filename, or qualification evidence. The shutdown helper path was reported unavailable. Guest media compatibility is NOT VERIFIED; Node installation/runtime and AppArmor, Bubblewrap, and PAM diagnostics are NOT EXECUTED. Host-side media v3 static verification remains PASS. The sealed base disk digest is 34c485c6af9d70c87d6fb2caaa080ff608029a834be1663f3cc1a9a4ab6c7719 and its EFI digest is 91c49e43f6805006872bb2a82e5fe47bdcb2a9431d05540aa4228fc840795d61; both match prepared identities. The writable clone changed during boot and is preserved. The ISO namespace correction was prepared and statically qualified, but guest-side application of the retrieved e21r2e_supply_chain candidate was not demonstrated. The lesson remains CANDIDATE; no promotion. The one-session authorization is consumed. A fresh clone and separate authorization are required for another guest media gate. Qwen Code research/acquisition and existing platform holds remain unchanged. See runs/e21r2y/operational-base-v1/node-runtime-qualification-v2/attempt-02-execution-outcome.json and lifecycle-start.json/lifecycle-result.json. Credential-bearing console input was excluded from project evidence.

## E2.1R.2Y Node runtime attempt-03 partial execution

A fresh APFS COW clone v3 and separate EFI were prepared from the sealed base; attempt-03 preflight passed with corrected read-only media v3, no NIC, no host directory sharing, and the trusted host supervisor applying the unchanged network-deny profile only to vfkit. One authorized session ran from 2026-12-08T02:41:32.586Z to 2026-12-08T02:44:29.622Z (177.021 seconds). The supervisor reported PASS, vfkit exit 0, no deadline, and an empty process group. Operator-reported credential rotation succeeded and `sudo -k; sudo -v` succeeded; a post-rotation fresh login is NOT VERIFIED. The guest reached the read-only media gate and reported tar listing and archive extraction exit 0, verifying corrected `node.tar` transport for this Ubuntu guest. `node_version`, platform/arch, Corepack, ELF/shared-library, and JavaScript filesystem/module/child checks reported exit 0. `npm_version` and `npx_version` reported exit 1. The marker-delimited final evidence block was not reached/received; offline npm lifecycle and AppArmor/Bubblewrap/PAM results are NOT VERIFIED. The operator used `sudo poweroff`; the shutdown timestamp was not emitted. The sealed base remained read-only at its prepared identity. Attempt-03 clone v3 is preserved as a restricted recovery artifact. No Node-enabled base was sealed. The ISO lesson now has actual guest correction evidence but remains CANDIDATE pending full review; no promotion. Attempts 01 and 02 remain preserved. Qwen Code research/acquisition and all existing holds remain unchanged. Independent backup is NOT VERIFIED. See runs/e21r2y/operational-base-v1/node-runtime-qualification-v3/attempt-03-execution-outcome.json.



## E2.1R.2Y Node runtime Attempt 04 reconciliation and Attempt 05 preparation

Reconciled Attempt 04 without changing its historical clone or EFI. Guest media verification, credential checks, and evidence finalization were operator-reported PASS; runtime integrity stopped because complete sha256sum presentation strings were compared despite identical digest fields. The lifecycle supervisor reported PASS and the sealed base was preserved. Attempt 05 corrected digest parsing and verified shell status propagation through 16 disposable tests using actual host commands. A fresh writable continuation clone, separate EFI, corrected read-only media, existing supervisor, and non-launching preflight are ready. No VM was launched and no execution authorization was created. npm/npx root cause and all downstream runtime/security results remain unknown or unexecuted. The exact single-session authorization request is in the Attempt-05 run directory. Credential material and authentication-console output were not recorded. Independent backup verification remains outstanding; all platform holds persist.


## E2.1R.2Y Node.js Attempt 05 reconciliation and Attempt 06 preparation

Attempt 05 actual outcome was reconciled from operator-provided complete results and independent lifecycle evidence. Bundled npm source review established the shared npm/npx/lifecycle error as reuse of `/dev/null` for both user and global config paths. A separate demonstrated access issue came from root-owned runtime files created with restrictive modes. Ten offline host regression tests pass against bundled npm JavaScript and actual filesystem permission operations; no Linux binary was executed on macOS. Attempt 06 continues the existing installed runtime on a fresh clone copied from the preserved Attempt-05 post-run artifact. The latest read-only media and its manifest passed host verification, and the non-launch preflight passed identity, storage, signature, process, and isolation checks. No VM has launched and no execution authorization exists. Await private interactive authentication and operator authorization. Credential and console data are excluded. Independent backup verification and all existing platform holds remain outstanding.


## E2.1R.2Y Attempt 06 authorization handoff

The operator explicitly authorized the prepared offline Attempt 06 session. A one-use record is created and linked to the passed preflight, existing Node installation, fresh continuation clone, corrected read-only media, qualified supervisor and unchanged network-deny boundary. The VM has not yet launched: the next step is operator execution of the exact native Terminal launch command, followed by private login/sudo authentication and the focused guest qualification script. Only marker-delimited qualification summary and shutdown/lifecycle confirmations are requested. Maximum runtime is 30 minutes; shutdown begins by minute 25. Guest acceptance, lifecycle reconciliation, and candidate sealing remain pending.


## E2.1R.2Y Attempt 06 outcome and Attempt 07 readiness

Attempt 06 shut down cleanly in 83.185 seconds; no deadline triggered, the process group was empty, independent host process inspection was clear, storage stayed within its bound, and the sealed base remained unchanged. Twelve guest command checks were operator-reported PASS, but the finalizer exited 25 at the archive/install Node digest assertion after the runtime identity command. The supplied claim that both digest operands match conflicts with that failed assertion; exact operands are absent and binary corruption is not established. npm symlink mode 0777 is expected for a Linux symlink inode and is distinct from its target and parent-directory access. Attempt 07 preserves the Attempt-06 disk/EFI in a fresh COW clone, keeps the installed runtime, and adds assertion diagnostics, exact symlink-target checks, non-root runtime modification probes, and offline lifecycle tests. Final host suite passed 18/18. A process-scan self-match was corrected before final non-launch preflight; final readiness status is in `node-runtime-qualification-v7/preflight.json` and `attempt-07-readiness.json`. No Attempt-07 VM launch is authorized or recorded. Candidate lesson remains unpromoted; all existing holds remain.


## 2026-12-10 — Restricted executor evidence compile v2 session hold

The v2 one-use authorization was consumed. Supervisor records show vfkit exit
0, no deadline, empty process group, and `PASS`; independent process scan was
clear. The result has no guest shutdown timestamp/action, so closure is held
as incomplete confirmation. The operator reports a complete 213-frame serial
export and successful revised compilation, but the raw envelope is absent
from the run directory and independent reconstruction/compilation review is
pending. No Linux policy enforcement was performed. Preserve the run and do
not reuse its authorization. On explicit resumption, obtain the raw envelope,
reconstruct it, verify all compile/parser/ABI/include evidence and reconcile
shutdown; then request approval before deployment. Details:
`runs/e21r2y/operational-base-v1/executor-evidence-compile-v2/session-hold-handoff.md`.


## Evidence session reconciliation skill candidate

Added `engineering-evidence-session-reconciliation-v1` as a versioned project
candidate. Exact source and limitations are pinned in `skills/registry.json`;
the previous skill registry and candidate index bytes are preserved under the
executor evidence compile v2 run's pre-update snapshot. The candidate is not
approved, active, natively installed, or behaviorally validated. No tests or
qualification runs were performed for this documentation-only record.


## Restricted executor v2 local resumption

Reverified the accepted v8 implementation and v2 host evidence seals. Host process cleanup and one-use authorization consumption are confirmed. The exact v2 serial envelope and original guest shutdown evidence are required for reconstruction and formal lifecycle closeout. STATE.md records the expected digest identities and open compatibility gates. The previous hold record and interrupted continuity snapshots remain preserved. No new VM launch, deployment or qualification was performed. Candidate status and platform holds remain in force. Independent backup remains unverified.


## V2 serial export recovered and verified

The pinned decoder reconstructed 100 artifacts from the preserved operator file. Independent host checks verified compilation repeatability, identical loaded-profile inventories, the exported ABI and exact include closure. Findings, the parser ownership disposition and remaining deployment gates are in STATE.md and the [reconciliation record](runs/e21r2y/operational-base-v1/executor-evidence-compile-v2/host-evidence-reconciliation.json). Guest shutdown remains UNVERIFIED; a v2-only host-lifecycle closure exception is proposed for operator review. No new VM, policy load or qualification run occurred.

Evidence capture follow-up for the existing bounded independent review and serial evidence candidate: automatically persist the allowlisted serial evidence envelope and timestamped lifecycle events when the authorized capture path supports it. Keep private console authentication out of capture. Preserve independent exit and cleanup records when an in-guest event is absent, and keep the missing event explicit. The v2 supervisor had console capture disabled and recorded no shutdown action. Host reconstruction was possible only after the operator supplied the retained envelope. This is a candidate lesson with no promotion or implementation change.



## V2 historical closure and consolidated read-only compatibility preparation

Recorded the explicit operator exception in [operator-accepted-v2-closure.json](runs/e21r2y/operational-base-v1/executor-evidence-compile-v2/operator-accepted-v2-closure.json). The 213 frames, 100 artifacts, successful repeat compilation, profile inventories, ABI and include verification retain their accepted scope. Prepared the pinned compatibility media and disposable clone, validated host preflight and passed the three host collector tests. No VM was launched and no one-use record was created. See [procedure](runs/e21r2y/operational-base-v1/executor-compatibility-v2/operator-procedure.md) and STATE.md for exact boundaries, evidence and remaining deployment inputs.

Extended the existing evidence-reconciliation candidate lesson in session evidence: baseline path spelling and same-inode executable identity are separate observations. Capture both in one bounded run alongside the other prerequisites for the next receipt. Keep a historical exception scoped to its named evidence-only run, retain the unknown facts, and use automatic lifecycle records with credential-free serial retention where feasible. These observations add no authoritative skill or general exception.


## Read-only compatibility capture authorized

Created exclusive one-use record bound to preflight 1cd1fd63798aec7b7bd07d3ca1e0bcf754c966856767dd97401de7d5e9191de6, SHA-256 55131c183506584df7687bc2ab2192627f8a374ecb294a87a4fb02604c3b5018 after `launch.py --verify` passed. Session scope is read-only collection and shutdown only. It has not launched. Guest serial evidence and shutdown timestamp must be retained without authentication interaction. Full instructions: [runs/e21r2y/operational-base-v1/executor-compatibility-v2/operator-procedure.md](runs/e21r2y/operational-base-v1/executor-compatibility-v2/operator-procedure.md).


## Compatibility-v2 capture reconciled

The captured observations verified parser alias device/inode, package state, Bubblewrap and supporting executable hashes, user namespace maps and cgroup configuration. The evidence lists 117 loaded profiles with raw exports for 109; eight loaded child identities required by the accepted executor are absent. No local source was treated as the loaded raw identity. The exact receipt remains held in a draft, and a fresh separate qualification clone is hashed and preserved. Lifecycle host cleanup is verified and the operator saw “VM is stopped,” but no guest shutdown method/timestamp was retained. Future acceptance criteria have not been waived. See STATE.md and the reconciliation record.

Reusable evidence lesson added to this checkpoint: collect child-profile kernel exports, profile listing, inventory and shutdown timestamp together in the same bounded observation before reporting the collection complete. Bind both file paths and device/inode when package ownership uses usrmerge aliases. Host-side receipt generation should fail closed when any baseline profile identity is missing.


## Compatibility v2 lifecycle exception and child-profile identity investigation

Operator acceptance closes the read-only v2 lifecycle on host evidence only; guest shutdown method/time remain unverified and criteria for future sessions remain unchanged. Investigation found eight missing child raw_data entries whose apparent parent names have exported objects. Existing evidence omits raw bytes and export paths, so it cannot demonstrate shared policy-object membership or child coverage. The accepted v8 code requires one raw object per foreign loaded profile. No implementation changes or policy relaxation were made. A read-only export capture is the minimum evidence needed before a separately reviewed representation change. Details and affected names are in STATE.md and the linked reconciliation.


## E2.1R.2Y — AppArmor baseline identity capture preparation

The v8 baseline identity question remains open for eight child profiles. The
retained compatibility-v2 evidence cannot prove child-to-parent policy object
identity. A single offline read-only capture package now records the complete
AppArmor profiles, policy and features trees before/after, directory/file
metadata, symlink targets and resolved object identities, small metadata bytes,
raw_data bytes/hashes and exact name-to-export candidates. The host verifier
does not infer identity from parent names and leaves missing/ambiguous data
ineligible. Runtime read limits cover pseudo-files that report zero size.

The supervisor forwards short serial prompts promptly, excludes stdin, stores
only the framed evidence block plus a separate guest UTC shutdown marker, and
retains host lifecycle/cleanup records. The guest workflow attempts poweroff
even after collection errors, with a separately marked mount-failure fallback.
Ten host tests passed; the pinned launch preflight passed. An independent
reviewer approved preflight `7ed7186f200a1584a69bd1147673b9f9666854f09804ccfcb38b721efdc8e704`
for a read-only capture only. No authorization record or VM launch exists.

Next action: operator approval of the exact capture-only request. Linux
securityfs traversal, actual child/export relationships, payload fit and guest
shutdown marker delivery remain pending. No policy load, privileged
deployment, executor workload, Qwen execution or inference was authorized.
Candidate learning remains unpromoted. Independent backup remains unverified.

## 2026-12-11 Pacific — v3f consumed, capture INCOMPLETE, deployment HELD

Supersedes the pending approval below. Preflight 7ed7186f200a1584a69bd1147673b9f9666854f09804ccfcb38b721efdc8e704. Authorization d89afc245d1d0cadbfdf133cc63fbc22e12f64a6a52bd8b3e9a2721fdb9dce98 consumed once. Host process PASS only, exit 0 in 145.199 s, no deadline or signals, empty group 4005 and clear independent scan. Maximum sampled free-space decrease 14,487,552 bytes. Both sealed bases and EFI verified. Preserve changed disposable disk and EFI, consumed marker and lifecycle files. No retry or shutdown exception.

Only count and digest survive for 18,247 buffered bytes. No wire, collector exit or guest shutdown timestamp recovered. Pinned verifier BLOCKED. All 46 frames and both declared hashes remain unverified. No new Linux identity or stability conclusions. Eight children unresolved, receipt blocked. Accepted v8 and eight members verified. Existing holds including policy, deployment, workload, Qwen and inference continue.

Candidate lesson v1 (unpromoted) from v3f supervisor and operator report. Final stdout EAGAIN followed lifecycle persistence. Descriptor inheritance, restoration, backpressure and actual line endings unknown. v3f discarded buffered bytes without both markers. Persist bounded credential-excluded frames before display, retain partial bytes independently, tolerate verified CRLF framing, drain through EOF, track partial writes and EAGAIN separately and restore terminal settings and flags. Never infer qualification from display or exit.

Local correction under runs/e21r2y/operational-base-v1/executor-compatibility-v2/terminal-capture-v4/ only. Four wrapped attempts (fixture path failure, two flag assertions failed, 10 passed, 12 passed in 59cb164a-83b8-46a5-ac43-d2d08591dbc0). No pre-test source pin established. Post-run index reconciliation.json SHA-256 c758638cb6105c88d80473ed39496a24c3379f03c9ca3870cc99ccb89cd7e14e. Candidate remains BLOCKED. LF-only matching, synchronous display before spool, post-END retention, stderr cap drain, terminal restoration and finalizer delivery coupling require follow-up. No independent approval. Next recover any authentic full export if available, otherwise obtain further local correction and review budget before any new capture request. No new launch. Local files persisted, independent backup unverified.


## 2026-12-11 Pacific — v4 r2 host transport verified, operator approval pending

Independent security/QA reviewer /root/review approved one offline read-only AppArmor observation request for preflight 4a8bbc32dcf2742e7c0db87f2a2bcc2a06d727e3741237811f844a79e1b04799. CLI --verify passed. No v4 VM authorization or consumption, no boot. Preserve v3f as consumed and incomplete. No qualified offline reader found (prior STATE recovery findings and stdout-only collector). Cause of inherited flags unknown. Eight identities unresolved. Deployment, policy, workloads, Qwen, inference and all existing holds continue.

See runs/e21r2y/operational-base-v1/executor-compatibility-v2/terminal-capture-v4/r2/qualification.json SHA-256 85e19c309d00b39b61f4abe478fffb3c842b4cd79197e5fe03c07e910b313f77 for exact CLI, launcher, supervisor, transport, fixture, tests, procedure, preflight and retained test hashes. Fresh disposable copy verified. Existing ISO reused. Wrapped attempts failed 13 (fixture cwd and size), passed 13, 15 and 17. Final c3e4c455-1ba2-4747-bf87-2a98aa57d792 exit 0. Prior review holds addressed. Both sealed bases, v8 and knowledge records verified. Next obtain explicit one-use approval before creating authorization. No automatic continuation. Local persistence verified. Independent backup unverified.

## AppArmorfs v8 host verifier and nonlaunching capture preflight

Resolved the independent v4 verifier findings through separately versioned
v5-v8 copies; the v4 collector, v4 ISO, v4 r2 transport, accepted v8 executor,
and historical findings remain unchanged. Iterations 1-3 were held for
additional false-eligibility or false-negative findings. Review iterations 4
and 5 approved v8 for static/synthetic host verification and approved the
nonlaunching preflight. Full dispositions and exact hashes are in
`runs/e21r2y/operational-base-v1/executor-compatibility-v2/apparmorfs_collector_v8/independent-review-log.md`.

The final combined v4+v8 run passed 38 tests in
`6c414409-307a-4db9-86fa-395a0f553698`. Prior failures/corrections remain in
the separate evidence roots: v5 `706a5196-3ad5-48c8-93d6-8f77454a3d7f` then
`07eb60ed-d016-49f1-9460-e81bc18e6c97`; v4 invocation error
`1da06ca8-2f04-4d0f-a29b-531091541132` then pass
`c37a36a3-73d0-4a48-856a-8b1332f5fb32`; v6
`235280fa-2e97-4fb3-9125-7c575dc741b6` then
`f480fd1a-d3fa-49ab-aaf5-4022a5e32e96`; v7
`7f68d3c5-1b57-451b-8c9a-cbbac500a014`; v8 initial failure
`7dc6e9a8-5b3d-4e18-9792-902cc79891e4`, focused pass
`4bded043-c7cb-44e0-be9c-cecc7d1778d1`, combined 37-case pass
`afb6d7e5-473f-4f8e-a976-e69928b7e7bb`, then final 38-case pass. All use
simulated filesystem/evidence fixtures. They do not establish Linux kernel
compatibility.

The ISO audit verified ISO9660 primary and Joliet members and contents. The
disposable disk/EFI matched the sealed-base SHA-256 values. A fresh exact
preflight pins the currently observed APFS device/inode identities because the
device number differs from the earlier readiness record. The current preflight
`--verify` passed 45.990 seconds, exit 0, with no stderr; evidence is
`capture-preflight-v1/test-evidence/d115fbc8-f2e3-4bd7-906e-bb2005a6ce51`.
Independent review approved that package-preflight scope. The old terminal
capture CLI and its preflight were not reused because they bind other media;
the new adapter pins and reuses only the unchanged r2 launcher, supervisor,
and evidence transport modules.

Prepared digest-bound request `capture-authorization-request-v1.md` for one
read-only collection/shutdown session, at most 1800 seconds with shutdown
initiation by 1500 seconds. The request is not an authorization record. No
authorization/consumed/incomplete markers exist; no matching vfkit or
preflight process was present during host scan. No VM, policy load, deployment,
workload, Qwen execution or inference occurred. Next safe action: obtain
separate operator approval for the exact request before creating a single-use
authorization record. All other platform holds remain. Independent backup is
unverified.

Candidate lesson `e21r2y_fail_closed_evidence_verifier_v1` is indexed as
CANDIDATE, deduplicated against the existing AppArmorfs kernel-link lesson by
focusing on verifier identity binding, full inventory reconciliation,
partial-read accounting and independent review controls. It is not promoted.

## AppArmorfs v8 closeout digests

Host qualification report SHA-256 `bfec8511cbb656de6c92c1065d8f362750a84f1d643e685308cfd6aac1e8779a`; authorization request SHA-256 `2a04f7373e8a612497bac04f2fb555e44c48d80a648186a21903bc842681e2d7`; independent review log SHA-256 `cd5d82a7e4a1a11e975adc69dbb7e5e0d5790aef346d27ea0f2acf669c6ef915`. Final v8 combined test completion SHA-256 `cbb9632a100d77811c6aeb299033d76fff7bbb1bfc4044b86106cf27297d3ea5`


## 2026-12-12 — AppArmorfs capture reconciliation and diagnostic successor

Reconciled the consumed v4 authorization and retained session. The lifecycle
record reports supervisor/process exit 0 and clean process-group cleanup, but
the guest evidence collector was unarmed and received zero bytes. No raw
serial envelope, decoded report, or guest shutdown marker exists in the durable
capture directory. Therefore the transcript-reported compressed/decoded
hashes and root identity `device=6,inode=1067` remain unverified against
retained evidence. The cause of the `/Users/clamchop` Python error is unknown;
credentials were not retained. The disposable clone is modified, remains
distinct from the sealed bases, and must not be reused as fresh media.

v9 iterations 1–6 preserved every reviewer hold and correction. Final tests:
collector 24 (`3bea4f3e-7fcc-49ea-b1e9-0c3f78521014`), verifier 15
(`2cde15fb-2946-4817-b28e-d5f80935dcda`), v8 regression 19
(`343a8b0f-5b46-4e79-b58e-19125d22e4ce`), ISO package audit PASS
(`0c001362-c20e-4c83-829e-818f869113ed`). Exact ISO SHA-256
`41d1faa0be834f3ea7690cf33c2ebdc031bb248dfd18502260f91b70ca679968`.
Independent iteration 6 remains HOLD for recursive walk/read identity failures
that retain only generic errors, without expected/observed identities,
predicate, or errno. No host qualification, fresh disposable clone, capture
request, authorization, or VM launch. Preserve accepted v8 and v4 r2 unchanged.
The six review iterations are exhausted. New candidate lesson remains
CANDIDATE. Local persistence verified; independent backup unverified.


## 2026-12-12 AppArmorfs v10 diagnostic coverage and admission review

Completed the authorized v10 successor cycle. The v9 generic directory identity
failure was reproduced; recursive collector diagnostics now retain bounded
operation, predicate, identity, syscall/errno, phase, path-safety, and byte-count
evidence. The v10 host verifier binds compared filesystem/object identity values
to those records and rejects incomplete evidence for qualification. Independent
review approved the corrected diagnostic/verifier implementation after fixing
predicate binding, unavailable directory root identity fields, and file drift
comparison handling.

Final regressions: collector 25 (exit 0, attempt
`6ad1caa1-a4f5-4f08-9351-014e304eb911`), verifier 19 (exit 0,
`2c05b354-920f-47ce-b5c1-96ab8f082dee`), actual macOS host subprocess/PTY
admission and persistence 3 (exit 0, `7171661d-1f04-4a19-8a2b-63036819d022`),
serialization 2 (exit 0, `11941beb-be76-41a5-aa9c-2c4be2ceed9d`), unchanged v8/v9
regressions 58 (exit 0, `6bacaeac-f1bd-4ed4-a8fb-1a10c5500ea6`). The host tests
prove r2 can run the child without a gate and after raw spool creation failure;
terminal presentation failure preserves the raw durable prefix. Therefore
admission is not safe. r2 remains unchanged and package qualification is HOLD.
No v10 ISO, fresh clone, authorization request, authorization, or VM launch.
All findings and failed attempts remain in `apparmorfs_collector_v10/` and the
shared test-attempt evidence root. Candidate lesson was extended without
promotion. Knowledge manifest and registry integrity were checked; independent
backup remains unverified.


Serialization and media manifest regression was subsequently expanded to three tests and passed (exit 0, attempt `f57af4b0-0599-42fc-bc60-0b0d5efda415`). This supersedes the earlier two-test count above.


Recursive identity matrix expansion passed 27 tests, exit 0 (attempt `466a3be4-b0dd-4205-bc70-8fc902006259`), superseding the earlier 25-test collector count. The expanded test matrix covers injected recursive directory and file gates and validates retained diagnostics with the host verifier.


After independent QA noted the directory entry close failure path, it was added to the injected matrix. The 27-test collector suite passed again, exit 0, attempt `02d9c45f-6ad1-49a5-b309-a230a1add729`.
