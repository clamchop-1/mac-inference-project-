# P0 fixture ownership and reset boundary

P0 is trusted prototype code operating on inert synthetic contract and grant inputs. It is not an OS sandbox and must not execute arbitrary generated code.

## Ownership and locations

- Source owner: project engineering, under `engineering_benchmark/prototypes/simulated_broker_v1/`, import package `broker_v1`.
- Future dedicated venv: `engineering_benchmark/prototypes/simulated_broker_v1/.venv-p0/`; never use the shared project `.venv`.
- Temporary fixture parent: `/private/tmp/c4-p0-fixtures/`. For each test run, create one unique child named by a random run identifier and one child per test. Do not create these directories until implementation and fixture authorization.
- Fixture files and IDs are synthetic constants; no production data, credentials, authorization stores, service endpoints, or host capability discovery.

## Isolation and deterministic behavior

Each test receives fresh immutable fixture records and a distinct temporary directory. No shared mutable grant/request state is permitted. Inject a fixed clock and deterministic identities. Enforce conservative byte, nesting, item-count and file-count limits. Tests must not access network, process/VM APIs, model APIs, production stores, or home-directory credential paths.

## Cleanup and failure evidence

Before cleanup, verify the exact run root is owned by the current test owner, is a real directory (not a symlink), and resolves beneath the configured fixture parent. Remove only that exact authorized run root. Never use a broad parent cleanup or a wildcard. If cleanup fails, preserve the root, write a small failure receipt outside it identifying the path and reason, and stop; do not retry deletion automatically. If a test fails, preserve only bounded synthetic failure evidence in the run root pending review; successful-run cleanup may occur only after its receipt is written and the owner-approved retention rule allows it.

## Verification required before use

The operator must explicitly name the fixture owner and retention/cleanup policy. A future test preflight must verify parent ownership and permissions, reject symlinked roots, generate a unique run marker, assert resolved paths stay under the exact parent, record byte/count quotas, and prove cleanup targets only the marked run root. Review a failed-cleanup path without deleting its evidence. These checks verify filesystem boundaries; they do not claim OS sandboxing.

No fixture path or directory was created in this prerequisite assignment.
