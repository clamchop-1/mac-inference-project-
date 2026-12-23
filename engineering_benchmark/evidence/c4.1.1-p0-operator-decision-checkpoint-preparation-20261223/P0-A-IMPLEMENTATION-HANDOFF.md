# P0-A implementation handoff — parser and typed records

**Status:** Prepared for a separate implementation authorization. This handoff is not itself implementation authorization.

## Permitted source and test paths

- Source root: `engineering_benchmark/prototypes/simulated_broker_v1/broker_v1/`
- Tests: `engineering_benchmark/prototypes/simulated_broker_v1/tests/test_request_parsing.py` and narrowly related parser/record tests in that same `tests/` directory.
- Use the already verified environment at `engineering_benchmark/prototypes/simulated_broker_v1/.venv-p0/`.
- Do not create or modify files outside these exact source and test paths, apart from a separately authorized evidence output location.

## Scope

Implement bounded JSON input handling; strict UTF-8 decoding; duplicate object-key rejection before ordinary mapping construction; project numeric-domain enforcement; Unicode scalar validity and lone-surrogate rejection; typed request records; deterministic parser unit tests; structured errors that do not leak protected data; and fail-closed behavior.

Tests must use inert synthetic fixtures and deterministic injected values. A completed preflight receipt is required before any future protected write or test action.

## Excluded work

Do not add canonicalization or digest computation, transactional admission, grant consumption, persistence, worker allocation, backend dispatch, process or VM execution, live inference, production authorization, or real execution authority. Timestamp checker and canonicalization comparison remain acceptance requirements at their applicable later gates; they do not block implementation of the unaffected parser components.

## Minimum acceptance evidence

Record exact source/test paths, interpreter and environment identity, test commands and results, deterministic fixture boundaries, parser rejection behavior, and unresolved limitations. Do not claim full P0 acceptance from parser tests alone.
