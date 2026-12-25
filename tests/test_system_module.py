"""`modules/system` paketinin bağımsız birim testleri."""
import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

MODS_ROOT = Path(__file__).resolve().parents[1] / "modules"
if str(MODS_ROOT) not in sys.path:
    sys.path.insert(0, str(MODS_ROOT))

import system  # noqa: E402
from system import _loader, dialogs, errors, paths, shell  # noqa: E402


class SystemModuleStandaloneTests(unittest.TestCase):
    def test_module_json_matches_version(self):
        mj = json.loads((MODS_ROOT / "system" / "module.json").read_text(encoding="utf-8"))
        self.assertEqual(mj["id"], "system")
        self.assertEqual(mj["version"], system.__version__)
        self.assertEqual(system.__version__, "1.1.0")

    def test_dialog_unavailable_in_errors(self):
        self.assertIs(system.DialogUnavailable, errors.DialogUnavailable)
        self.assertTrue(issubclass(errors.DialogUnavailable, RuntimeError))

    def test_invalid_dialog_kind_raises(self):
        with self.assertRaises(ValueError):
            dialogs.pick("invalid_kind")

    def test_shell_blocks_unsafe_url_and_executable(self):
        with self.assertRaises(ValueError):
            shell.open_url("file:///etc/passwd")
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "run.sh"
            f.write_text("#!/bin/sh\n", encoding="utf-8")
            with self.assertRaises(PermissionError):
                shell.open_path(str(f))

    def test_optional_platform_loader_and_dirs(self):
        stub = _loader.load("unknown_os", "dialogs", "system")
        self.assertIsInstance(stub, _loader._Missing)
        with self.assertRaises(RuntimeError):
            stub.build()
        d = paths.standard_dirs()
        self.assertIn("home", d)
        self.assertIn("temp", d)


if __name__ == "__main__":
    unittest.main()
