# P0 interpreter decision

**Candidate: the existing CPython 3.13.18 arm64 interpreter**, invoked through `/opt/homebrew/bin/python3.13`, resolved to `/opt/homebrew/Cellar/python@3.13/3.13.18/Frameworks/Python.framework/Versions/3.13/bin/python3.13`, SHA-256 `506f8a19083f841c29a3675a05c66a35a070080571064ac98f9b0ec4615d659d`.

Read-only inspection found `json`, `hashlib`, `unittest`, `venv`, `datetime`, `uuid`, `pathlib`, `tempfile`, and `importlib.metadata` in the standard library. The interpreter is CPython 3.13.18 on arm64, has venv support, and pip reports compatible `cp313` macOS arm64 tags. Installed `jsonschema` metadata permits Python >=3.10 and lists 3.13. Installed `rpds-py` metadata supplies a `cp313-cp313-macosx_11_0_arm64` tag, compatible with the host tag set.

Python 3.12 is not required by the P0 contract. Its earlier mention was a proposed version choice. CPython 3.13.18 is preferred over 3.14 because it exists locally, meets metadata compatibility, and is already in the supported project toolchain. The system CPython 3.9.6 is incompatible with the selected validator metadata. Earlier inventory reports 3.14.9 and 3.10.22, but their paths were not found in this bounded recheck; neither is needed.

The project `.venv` uses CPython 3.13.18 and contains AI/service packages including the OpenAI SDK and the exact proposed validator closure. It is shared application infrastructure, not an isolated P0 environment. Do not install into or reuse it. No active-service process or owner map was inspected. Create a separate future venv at `engineering_benchmark/prototypes/simulated_broker_v1/.venv-p0/` only after a separately authorized implementation/acquisition step. Pin the interpreter path and executable digest in the eventual environment receipt and fail preflight if either changes.

This is a technical selection proposal. The Homebrew executable’s publisher/signature chain was not independently verified in this assignment. Existing installation use is not authorization to mutate it.
