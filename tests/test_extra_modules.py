"""10 yeni temel ve ekstra modül için birim ve güvenlik testleri."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODS = ROOT / "modules"


def _load(name: str):
    p = MODS / name / "__init__.py"
    spec = importlib.util.spec_from_file_location(f"spectra_mod_{name}", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ExtraModulesTests(unittest.TestCase):
    def test_01_all_10_manifests_valid(self):
        names = ["settings", "crypto", "archive", "process", "log", "net", "sysinfo", "scheduler", "csv_tools", "markdown"]
        for name in names:
            man = json.loads((MODS / name / "module.json").read_text(encoding="utf-8"))
            self.assertEqual(man["id"], name)
            self.assertEqual(man["version"], "1.0.0")
            self.assertEqual(man["entry"], "__init__.py")
            self.assertTrue((MODS / name / "__init__.py").is_file())

    def test_02_settings_dotpath_and_reset(self):
        mod = _load("settings")
        with tempfile.TemporaryDirectory() as td:
            mod.configure(Path(td) / "settings.json", defaults={"ui": {"theme": "dark"}})
            self.assertEqual(mod.get("ui.theme"), "dark")
            mod.set("ui.font.size", 14)
            self.assertEqual(mod.get("ui.font.size"), 14)
            self.assertTrue(mod.delete("ui.font.size"))
            self.assertIsNone(mod.get("ui.font.size"))
            mod.set("ui.theme", "light")
            mod.reset()
            self.assertEqual(mod.get("ui.theme"), "dark")

    def test_03_crypto_hash_hmac_pbkdf2_token(self):
        mod = _load("crypto")
        h = mod.hash_text("spectra")
        self.assertEqual(h, hashlib.sha256(b"spectra").hexdigest())
        sig = mod.hmac_sign("hello", "secret")
        self.assertTrue(mod.hmac_verify("hello", "secret", sig))
        self.assertFalse(mod.hmac_verify("hello", "wrong", sig))
        enc = mod.pbkdf2_hash("p@ssw0rd", iterations=20_000)
        self.assertTrue(mod.pbkdf2_verify("p@ssw0rd", enc))
        self.assertFalse(mod.pbkdf2_verify("wrong", enc))
        self.assertGreaterEqual(len(mod.random_token(16)), 16)
        self.assertEqual(len(mod.uuid4()), 36)
        self.assertEqual(mod.b64_decode(mod.b64_encode("merhaba ğüşıöç")), "merhaba ğüşıöç")

    def test_04_archive_roundtrip_and_zip_slip_blocked(self):
        mod = _load("archive")
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = base / "src"
            src.mkdir()
            (src / "a.txt").write_text("hello", encoding="utf-8")
            zpath = base / "out.zip"
            info = mod.create(str(src), str(zpath), fmt="zip")
            self.assertEqual(info["files"], 1)
            entries = mod.list_entries(str(zpath))
            self.assertEqual(entries[0]["name"], "a.txt")
            dest = base / "dest"
            ex = mod.extract(str(zpath), str(dest))
            self.assertEqual(ex["files"], 1)
            self.assertEqual((dest / "a.txt").read_text(encoding="utf-8"), "hello")

            # Zip-slip mutasyon testi
            evil = base / "evil.zip"
            with zipfile.ZipFile(evil, "w") as zf:
                zf.writestr("../escape.txt", "pwn")
            with self.assertRaises(ValueError):
                mod.extract(str(evil), str(base / "safe"))
            self.assertFalse((base / "escape.txt").exists())

    def test_05_process_run_and_allowlist(self):
        mod = _load("process")
        mod.set_allowlist([Path(sys.executable).name])
        try:
            r = mod.run([sys.executable, "-c", "print('ok-proc')"])
            self.assertEqual(r["returncode"], 0)
            self.assertIn("ok-proc", r["stdout"])
            with self.assertRaises(PermissionError):
                mod.run(["definitely_not_allowed_cmd"])
        finally:
            mod.set_allowlist(None)

    def test_06_log_write_rotate_tail(self):
        mod = _load("log")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "app.log.jsonl"
            mod.configure(p, max_bytes=4096)
            mod.write("info", "started", {"pid": 1})
            mod.write("error", "boom")
            tail = mod.read_tail(10)
            self.assertEqual(len(tail), 2)
            self.assertEqual(tail[1]["level"], "error")
            self.assertTrue(mod.clear())
            self.assertEqual(mod.read_tail(10), [])

    def test_07_net_ports_and_verified_download(self):
        mod = _load("net")
        payload = b"spectra-net-download-payload"
        digest = hashlib.sha256(payload).hexdigest()

        class _H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), _H)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            self.assertTrue(mod.port_check("127.0.0.1", port))
            self.assertGreater(mod.free_port(), 0)
            with tempfile.TemporaryDirectory() as td:
                dst = Path(td) / "file.bin"
                res = mod.download(f"http://127.0.0.1:{port}/f", str(dst), sha256=digest)
                self.assertEqual(res["bytes"], len(payload))
                self.assertEqual(dst.read_bytes(), payload)
                # Hatalı SHA-256 reddedilmeli
                with self.assertRaises(ValueError):
                    mod.download(f"http://127.0.0.1:{port}/f", str(Path(td) / "bad.bin"), sha256="0" * 64)
                self.assertFalse((Path(td) / "bad.bin").exists())
        finally:
            srv.shutdown()
            srv.server_close()

    def test_08_sysinfo_basics(self):
        mod = _load("sysinfo")
        self.assertIn("system", mod.os_info())
        self.assertGreaterEqual(mod.cpu_count(), 1)
        du = mod.disk_usage(".")
        self.assertGreater(du["total"], 0)
        mem = mod.memory_info()
        self.assertIn("total", mem)

    def test_09_scheduler_after_and_cancel(self):
        mod = _load("scheduler")
        events: list[tuple[str, dict]] = []
        ev = threading.Event()

        def _emit(name, data):
            events.append((name, data))
            ev.set()

        mod.set_emitter(_emit)
        try:
            jid = mod.after(0.03, "ping", {"x": 1})
            self.assertTrue(ev.wait(2.0))
            self.assertEqual(events[0][0], "scheduler:tick")
            self.assertEqual(events[0][1]["id"], jid)

            long_id = mod.every(10.0, "slow")
            self.assertTrue(any(j["id"] == long_id for j in mod.list_jobs()))
            self.assertTrue(mod.cancel(long_id))
            self.assertFalse(any(j["id"] == long_id for j in mod.list_jobs()))
        finally:
            mod.set_emitter(None)

    def test_10_csv_tools_bom_and_json(self):
        mod = _load("csv_tools")
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cpath = base / "data.csv"
            jpath = base / "data.json"
            rows = [{"ad": "Ali", "şehir": "İstanbul"}, {"ad": "Ayşe", "şehir": "İzmir"}]
            mod.write(str(cpath), rows, bom=True)
            self.assertEqual(mod.read(str(cpath)), rows)
            mod.to_json(str(cpath), str(jpath))
            cpath2 = base / "data2.csv"
            mod.from_json(str(jpath), str(cpath2))
            self.assertEqual(mod.read(str(cpath2)), rows)

    def test_11_markdown_render_xss_frontmatter_toc(self):
        mod = _load("markdown")
        doc = "---\ntitle: Test\n---\n# Başlık 1\nMerhaba **dünya** <script>alert(1)</script> [link](javascript:alert(1)) [ok](https://example.com)\n- öğe 1\n"
        fm = mod.frontmatter(doc)
        self.assertEqual(fm["meta"]["title"], "Test")
        self.assertEqual(mod.toc(doc)[0]["title"], "Başlık 1")
        html_out = mod.render(doc)
        self.assertIn("<h1>Başlık 1</h1>", html_out)
        self.assertIn("<strong>dünya</strong>", html_out)
        self.assertNotIn("<script>", html_out)
        self.assertNotIn("javascript:alert", html_out)
        self.assertIn('href="https://example.com"', html_out)
        self.assertIn("<li>öğe 1</li>", html_out)
        self.assertIn("Merhaba dünya", mod.strip(doc))

    def test_12_device_and_ttl_cache_modules(self):
        dev = _load("device")
        di = dev.info()
        self.assertIn("platform", di)
        self.assertIn("is_mobile", di)
        self.assertIn("percent", dev.battery())

        cm = _load("cache")
        with tempfile.TemporaryDirectory() as td:
            cm.configure(Path(td) / "ttl_cache.json")
            cm.set("k1", {"a": 1}, ttl_seconds=60)
            self.assertEqual(cm.get("k1"), {"a": 1})
            cm.set("short", "bye", ttl_seconds=0.02)
            time.sleep(0.05)
            self.assertIsNone(cm.get("short"))
            self.assertEqual(cm.stats()["active"], 1)
            self.assertTrue(cm.delete("k1"))
            self.assertEqual(cm.clear(), 0)

    def test_13_mobile_ready_modules(self):
        import os
        conn = _load("connectivity")
        self.assertIsInstance(conn.local_ip(), str)
        unreachable = conn.can_reach("127.0.0.1", port=1, timeout=0.2)
        self.assertIn("reachable", unreachable)

        prefs = _load("preferences")
        with tempfile.TemporaryDirectory() as td:
            old = os.environ.get("FW_DATA_DIR")
            os.environ["FW_DATA_DIR"] = td
            try:
                prefs.set("theme", "dark", namespace="app")
                self.assertEqual(prefs.get("theme", namespace="app"), "dark")
                self.assertEqual(prefs.all(namespace="app"), {"theme": "dark"})
                self.assertTrue(prefs.remove("theme", namespace="app")["removed"])
                self.assertIsNone(prefs.get("theme", namespace="app"))
                prefs.set("x", 1, namespace="app")
                self.assertTrue(prefs.clear(namespace="app")["cleared"])
                self.assertEqual(prefs.all(namespace="app"), {})
            finally:
                if old is None:
                    os.environ.pop("FW_DATA_DIR", None)
                else:
                    os.environ["FW_DATA_DIR"] = old

        perms = _load("permissions")
        self.assertIn("camera", perms.supported())
        self.assertIn("biometric", perms.supported())
        self.assertEqual(perms.check("storage")["permission"], "storage")
        self.assertEqual(perms.check("biometric")["permission"], "biometric")
        self.assertEqual(perms.check("android.permission.USE_BIOMETRIC")["permission"], "android.permission.USE_BIOMETRIC")
        self.assertIn("notifications", perms.check_all())
        with self.assertRaises(ValueError):
            perms.check("invalid_perm")

        sh = _load("share")
        with self.assertRaises(ValueError):
            sh.open_url("javascript:alert(1)")
        empty_res = sh.share_text("")
        self.assertFalse(empty_res["shared"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
