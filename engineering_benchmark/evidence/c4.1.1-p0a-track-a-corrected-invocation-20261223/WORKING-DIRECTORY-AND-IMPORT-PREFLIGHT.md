# Corrected invocation preflight

## Parser suite

- The test module is `test_request_parsing.py` in the exact parser test directory. `unittest` identifiers therefore use `test_request_parsing.<Class>.<method>`.
- The tool's `workdir` parameter is set to `/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/prototypes/simulated_broker_v1/tests`. A separate `pwd -P` call using that exact tool parameter returned the same canonical path.
- The `broker_v1` package is a sibling of `tests` under the prototype root. The child environment explicitly sets `PYTHONPATH` to `/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/prototypes/simulated_broker_v1`, so implementation imports resolve without package installation.
- Static source inspection confirms `broker_v1/__init__.py` and `broker_v1/contract/__init__.py` exist. The test directory contains only `test_request_parsing.py`; there is no competing importable test module. No test package initializer is needed for this direct module identifier.

## Fake-process controller case

- The test module is `test_p0a_controller_qualification.py` in its exact controller test directory. Its identifier is `test_p0a_controller_qualification.ControllerSupervisedIntegrationQualificationTests.test_ambiguous_group_cleanup_is_inconclusive`.
- The tool `workdir` is `/Users/clamchop/Workspaces/AgentEval/InspectAITrial/engineering_benchmark/prototypes/bounded_test_controller_v1/tests`; an exact `pwd -P` preflight call returned that path.
- The test imports `p0a_controller.py` using an explicit path relative to its own `__file__`; no additional `PYTHONPATH` is required. The directory contains only the intended qualification test module.

## Execution-tool binding

Each later `exec_command` call must carry the fixed `workdir` field above. The prior failure occurred because this field was set to the workspace root; the corrected invocation will not rely on a shell intention or a prose-only cwd. No Python dynamic import probe was run. Static import resolution and exact cwd were verified before authorization consumption.
