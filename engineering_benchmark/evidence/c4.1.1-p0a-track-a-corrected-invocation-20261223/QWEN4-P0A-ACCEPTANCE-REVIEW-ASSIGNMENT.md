# Focused Qwen4 P0-A acceptance review

Review the actual P0-A parser implementation and its exact passing execution evidence. This is an independent technical acceptance review request; the implementation agent does not self-accept P0-A.

## Pinned implementation and test inputs

- `engineering_benchmark/prototypes/simulated_broker_v1/broker_v1/__init__.py` — `e1e2a2be090a5fa75ab0e58cd1ddfdc3e9bab0e29e2f996ffea988685ab7342f`
- `engineering_benchmark/prototypes/simulated_broker_v1/broker_v1/contract/__init__.py` — `a3d4c32afa503808666f05aa823739928e51d7aba0ad8d5707b4316cf4657edd`
- `engineering_benchmark/prototypes/simulated_broker_v1/broker_v1/contract/types.py` — `10ed4f6fa5941844a7c5b71b647fcc472c0fd28532096413adc8d84fb4d9c423`
- `engineering_benchmark/prototypes/simulated_broker_v1/broker_v1/contract/validation.py` — `54adf58f23bc6379973eb77ecf9a02946fb874cc6ee9f545397cce7ad1d3300b`
- `engineering_benchmark/prototypes/simulated_broker_v1/tests/test_request_parsing.py` — `7dc65e11e08a158dfcf380bc3435f7a20dd1a5f96b06f8ac1ab21df50dba5d91`
- Exact 33 identifiers: `PURE-TEST-INVENTORY.json`, SHA-256 `d5b0d592b804e090dfb62eb8b84f5c582a31f56b7b3e4ae99c464700b1146a28`.
- Parser result: `parser-attempt-01/EXECUTION-RESULT.json`, output SHA-256 `e7f3520c224bed4d824644f17b234681480ad76934711fb4547da0387cb2b2af`.

## Review questions

Assess strict UTF-8 decoding and BOM rejection; duplicate-key rejection; numeric-domain enforcement including floats, non-finite values, negative zero, and safe-integer bounds; Unicode and lone-surrogate handling; input/nesting/container/string/aggregate bounds; immutable typed records and nested collections; structured non-disclosing errors; and whether the 33 passing tests meaningfully cover these boundaries.

Report defects with exact source evidence, or state any scope limitation. Confirm that P0-A parsing does not imply schema validation, qualification, authorization, persistence, or execution.

## Scope boundaries

The fixed test run used CPython 3.13.18 arm64 and the existing `.venv-p0`; it executed only the 33 named parser methods, with zero skips/errors/failures. The one fake-process controller test also passed separately. Seven real-process controller tests remain unexecuted and Track B remains held. This review does not authorize P0-B, P0-C, real execution, or production use.
