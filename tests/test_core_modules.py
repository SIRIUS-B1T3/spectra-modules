"""Temel modüller (`fs`, `kv`, `http`) birim testleri."""
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"

MODS_ROOT = Path(__file__).resolve().parents[1] / "modules"
if str(MODS_ROOT) not in sys.path:
    sys.path.insert(0, str(MODS_ROOT))

import fs as fs_mod  # noqa: E402
import http as _stdlib_http  # noqa: F401
import importlib.util  # noqa: E402
import kv as kv_mod  # noqa: E402


def _load_http_mod():
    spec = importlib.util.spec_from_file_location("spectra_mod_http", MODS_ROOT / "http" / "__init__.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class CoreModulesTests(unittest.TestCase):
    def test_fs_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            fs_mod._BASE_DIR = base
            fs_mod.mkdir("sub")
            fs_mod.write_text("sub/hello.txt", "merhaba")
            self.assertTrue(fs_mod.exists("sub/hello.txt"))
            self.assertEqual(fs_mod.read_text("sub/hello.txt"), "merhaba")
            self.assertEqual(fs_mod.stat("sub/hello.txt")["is_file"], True)
            self.assertEqual(len(fs_mod.list_dir("sub")), 1)
            self.assertTrue(fs_mod.remove("sub", recursive=True))
            self.assertFalse(fs_mod.exists("sub"))

    def test_kv_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            kv_mod._DB_PATH = Path(td) / "kv.db"
            self.assertEqual(kv_mod.get("missing", "def"), "def")
            kv_mod.set("theme", {"dark": True})
            kv_mod.set("user.name", "ali")
            self.assertEqual(kv_mod.get("theme"), {"dark": True})
            self.assertEqual(kv_mod.list_keys("user."), ["user.name"])
            self.assertTrue(kv_mod.delete("user.name"))
            self.assertEqual(kv_mod.clear(), 1)

    def test_http_module_roundtrip_and_scheme_guard(self):
        http_mod = _load_http_mod()
        with self.assertRaises(ValueError):
            http_mod.get("file:///etc/passwd")

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length") or "0")
                body = self.rfile.read(n)
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            res = http_mod.post_json(f"http://127.0.0.1:{srv.server_address[1]}/echo", {"ok": 1})
            self.assertEqual(res["status"], 200)
            self.assertEqual(json.loads(res["text"]), {"ok": 1})
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
