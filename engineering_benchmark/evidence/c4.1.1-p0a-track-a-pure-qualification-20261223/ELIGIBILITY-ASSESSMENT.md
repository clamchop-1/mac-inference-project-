# Pure test eligibility assessment

## P0-A parser suite

The actual test file declares 33 methods: 24 in `StrictJsonBoundaryTests` and nine in `TypedRequestShapeTests`. The five implementation/test files match the identities recorded in the P0-A implementation report. The test module imports only `json`, `unittest`, `dataclasses.FrozenInstanceError`, and `broker_v1.contract`. The implementation imports `json`, typing names, and immutable dataclass records. Static source inspection found no subprocess, process, socket, HTTP, network, model, VM, production-data, authorization-store, or file-write call path. Test fixtures are deterministic in-memory dictionaries and byte strings. Limits are 1,048,576 input bytes, nesting depth 64, 8,192 items per container, 65,536 UTF-8 bytes per string, and a 65,536-node aggregate traversal bound. `-B` prevents bytecode writes. Each case is a fixed parser/record assertion; no setup or teardown performs external work.

## Additional controller case

`ControllerSupervisedIntegrationQualificationTests.test_ambiguous_group_cleanup_is_inconclusive` is a pure fake-process test despite its class name. Test-module import loads the controller module but does not call `main()` or launch a process. The selected test constructs `FakeChild`, patches `_signal_owned_group` to return false, and invokes `_stop_and_reap`; with a zero TERM grace the fake methods settle entirely in memory. It does not invoke `subprocess.Popen`, the real `_run_child`, controller execution, network, authorization records, or production state. Other tests in the same class do launch real synthetic processes and are excluded by exact test identifier.

## Eligibility result

Eligible inventory: all 33 parser methods plus only the named fake-process controller method. The seven real-process methods remain excluded and unexecuted. Eligibility is based on static source/import/call-path inspection; runtime results are reported separately.
