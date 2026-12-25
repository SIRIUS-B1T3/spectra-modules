"""`spectra-modules` doğrulama, deterministik indeks üretimi ve istemciyle uçtan uca kurulum testi."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_ROOT = Path(os.environ.get("SPECTRA_CORE") or (REPO_ROOT.parent / "spectra")).resolve()
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

from spectra.core.integrity import tree_sha256  # noqa: E402
from spectra.registry import ImmutabilityError, add, assemble, build_registry, restore, validate_module_dir  # noqa: E402


class RegistryBuildTests(unittest.TestCase):
    def test_validate_build_deterministic_and_e2e_install(self):
        mj = validate_module_dir(REPO_ROOT / "modules" / "system")
        self.assertEqual((mj["id"], mj["version"]), ("system", "1.1.0"))

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            out1 = base / "site1"
            out2 = base / "site2"
            idx1 = build_registry(REPO_ROOT / "modules", out1)
            idx2 = build_registry(REPO_ROOT / "modules", out2, previous=out1)
            self.assertEqual(
                idx1["modules"]["system"]["versions"]["1.1.0"]["sha256"],
                idx2["modules"]["system"]["versions"]["1.1.0"]["sha256"],
            )

            # İstemciyle uçtan uca add → restore(--locked) → assemble(linux)
            proj = base / "proj"
            proj.mkdir()
            home = base / "home"
            res = add(proj, "system@^1.1.0", registries=[out1.as_uri()], home=home)
            self.assertEqual(res["version"], "1.1.0")
            restored = restore(proj, locked=True, registries=[out1.as_uri()], home=home)
            self.assertIn("system", restored)

            deployed = base / "deployed"
            lock = assemble(proj, deployed, target_platform="linux", locked=True, registries=[out1.as_uri()], home=home)
            self.assertTrue((deployed / "system" / "platforms" / "linux").is_dir())
            self.assertFalse((deployed / "system" / "platforms" / "windows").exists())
            self.assertFalse((deployed / "system" / "platforms" / "macos").exists())
            self.assertEqual(lock["system"]["tree_sha256"], tree_sha256(deployed / "system"))

            # Değişmezlik: aynı sürümde içerik değişirse hata
            tampered_mods = base / "tampered_mods"
            shutil.copytree(REPO_ROOT / "modules", tampered_mods)
            (tampered_mods / "system" / "extra.py").write_text("X = 1\n", encoding="utf-8")
            with self.assertRaises(ImmutabilityError):
                build_registry(tampered_mods, base / "site3", previous=out1)


if __name__ == "__main__":
    unittest.main()
