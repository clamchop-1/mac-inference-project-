"""Load immutable v8/v9 regressions under isolated package names."""
import importlib.util
from pathlib import Path
from types import ModuleType
import unittest
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def load_package(name, path):
    init = path / "__init__.py"
    if init.exists():
        spec = importlib.util.spec_from_file_location(name, init,
            submodule_search_locations=[str(path)])
        module = importlib.util.module_from_spec(spec)
    else:
        module = ModuleType(name)
        module.__path__ = [str(path)]
    import sys
    sys.modules[name] = module
    if init.exists():
        spec.loader.exec_module(module)


def load_test(name, path, module_name):
    spec = importlib.util.spec_from_file_location(name, path / f"{module_name}.py")
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    v8 = BASE / "apparmorfs_collector_v8"
    v9 = BASE / "apparmorfs_collector_v9"
    load_package("historical_v8", v8)
    load_package("historical_v9", v9)
    modules = [load_test("historical_v8.test_verify_capture_v8", v8,
                         "test_verify_capture_v8"),
               load_test("historical_v9.test_collector_v9", v9, "test_collector_v9"),
               load_test("historical_v9.test_verify_capture_v9", v9, "test_verify_capture_v9")]
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(module)
                               for module in modules)
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
