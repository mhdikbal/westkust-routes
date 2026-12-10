"""Server MCP (stdio, tanpa dependensi) untuk indeks HTR (tools/htr_index/mcp_server.py + service.py). Data uji sintetis.
Aturan: baca-saja, hasil selalu berstatus BELUM_DIPERIKSA_PENELITI, pola pencarian dibatasi, id scan divalidasi ketat.
python3 -B -m unittest tests.test_htr_mcp -v"""
import json, os, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from htr_index import mcp_server as M  # noqa: E402
from htr_index import service as V  # noqa: E402

PAGES = {
    "8365": {"NL-HaNA_1.04.02_8365_0599": "Contract waar bij Radja Gadon, Radja Mantoga en\nRadja Goenong, en zijn broeder Radja mainjati\nin Corlang sullen wonen\n",
             "NL-HaNA_1.04.02_8365_0600": "bij ons Radja Jadong hooft regent tot Corlangh\nen radja Mantoga tweeden regent aldaar\n"},
    "8488": {"NL-HaNA_1.04.02_8488_0018": "den radja sittia moeda en den Tommegon\nom door die van surcam\n"},
}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for inv, pages in PAGES.items():
            with zipfile.ZipFile(self.dir / f"{inv}.zip", "w") as z:
                for sid, text in pages.items():
                    z.writestr(f"txt\\{sid}.txt", text)
        self.srv = M.Server(zip_dir=str(self.dir))

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, name, args=None, srv=None):
        r = (srv or self.srv).handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args or {}}})
        res = r["result"]
        payload = json.loads(res["content"][0]["text"])
        return res.get("isError", False), payload


class TestProtocol(Fixture):
    def test_initialize_and_tools_list(self):
        r = self.srv.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}})
        self.assertEqual(r["id"], 1)
        self.assertIn("tools", r["result"]["capabilities"])
        self.assertEqual(r["result"]["serverInfo"]["name"], "htr-index")
        r = self.srv.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {t["name"] for t in r["result"]["tools"]}
        self.assertEqual(names, {"htr_search", "htr_run_target", "htr_list_targets", "htr_get_page"})
        for t in r["result"]["tools"]:
            self.assertEqual(t["inputSchema"]["type"], "object")
            self.assertTrue(t["description"])

    def test_notification_gets_no_response_and_unknown_method_errors(self):
        self.assertIsNone(self.srv.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        r = self.srv.handle({"jsonrpc": "2.0", "id": 5, "method": "bukan/ada"})
        self.assertEqual(r["error"]["code"], -32601)
        self.assertEqual(self.srv.handle({"jsonrpc": "2.0", "id": 6, "method": "ping"})["result"], {})

    def test_malformed_line_gives_parse_error(self):
        out = self.srv.handle_line("{bukan json")
        self.assertEqual(json.loads(out)["error"]["code"], -32700)


class TestSearchTool(Fixture):
    def test_search_finds_pages_with_locator_and_status(self):
        err, p = self.call("htr_search", {"patterns": ["radja goenong"]})
        self.assertFalse(err)
        self.assertEqual(p["status"], "BELUM_DIPERIKSA_PENELITI")
        self.assertIn("bukan bacaan", p["catatan"])
        self.assertEqual([h["scan_id"] for h in p["hasil"]], ["NL-HaNA_1.04.02_8365_0599"])
        h = p["hasil"][0]
        self.assertEqual(h["locator"], "NL-HaNA_1.04.02_8365_0599 baris L2")
        self.assertIn("Radja Mantoga", h["context"])

    def test_inventory_filter_and_near_and_cap(self):
        err, p = self.call("htr_search", {"patterns": ["corlangh?"], "near": ["regent"], "inventories": ["8365"]})
        self.assertEqual([h["scan_id"][-4:] for h in p["hasil"]], ["0600"])
        err, p = self.call("htr_search", {"patterns": ["radja"], "max_results": 2})
        self.assertEqual(len(p["hasil"]), 2)
        self.assertTrue(p["terpotong"])

    def test_unsafe_patterns_are_rejected(self):
        for bad in (["a" * 201], ["(a+)+$"], ["x"] * 9, [], ["(?P<n>"], "bukan list"):
            err, p = self.call("htr_search", {"patterns": bad})
            self.assertTrue(err, bad)
            self.assertIn("pesan", p)

    def test_bad_inventory_ids_are_rejected(self):
        err, p = self.call("htr_search", {"patterns": ["radja"], "inventories": ["../etc"]})
        self.assertTrue(err)

    def test_unconfigured_data_dir_is_a_clear_error(self):
        err, p = self.call("htr_search", {"patterns": ["radja"]}, srv=M.Server(zip_dir=""))
        self.assertTrue(err)
        self.assertIn("HTR_ZIP_DIR", p["pesan"])


class TestPageAndTargets(Fixture):
    def test_get_page_returns_lines(self):
        err, p = self.call("htr_get_page", {"scan_id": "NL-HaNA_1.04.02_8365_0600"})
        self.assertFalse(err)
        self.assertEqual(p["baris"][0], {"id": "L1", "teks": "bij ons Radja Jadong hooft regent tot Corlangh"})
        self.assertEqual(p["status"], "BELUM_DIPERIKSA_PENELITI")

    def test_get_page_validates_id_and_missing(self):
        for bad in ("../../etc/passwd", "NL-HaNA_1.04.02_8365_0600.txt", "8365_0600", ""):
            err, p = self.call("htr_get_page", {"scan_id": bad})
            self.assertTrue(err, bad)
        err, p = self.call("htr_get_page", {"scan_id": "NL-HaNA_1.04.02_8365_9999"})
        self.assertTrue(err)
        self.assertIn("tidak ditemukan", p["pesan"])

    def test_list_targets_and_run_target(self):
        err, p = self.call("htr_list_targets")
        ids = {t["id"] for t in p["target"]}
        self.assertTrue({"KOLANG_SORKAM", "SILLIBO", "REGENT"} <= ids)
        err, p = self.call("htr_run_target", {"target_id": "KOLANG_SORKAM", "inventories": ["8365", "8488"]})
        self.assertFalse(err)
        self.assertEqual({h["scan_id"][-9:] for h in p["hasil"]}, {"8365_0599", "8365_0600", "8488_0018"})
        err, p = self.call("htr_run_target", {"target_id": "TIDAK_ADA"})
        self.assertTrue(err)


class TestFlagsInPage(Fixture):
    def test_get_page_adds_flags_only_when_lexicon_present_and_keeps_text(self):
        from collections import Counter
        lex = Counter({"radja": 100, "hooft": 80, "regent": 90, "tweeden": 60, "aldaar": 50, "corlangh": 10})
        srv = M.Server(zip_dir=str(self.dir), lexicon=lex)
        err, p = self.call("htr_get_page", {"scan_id": "NL-HaNA_1.04.02_8365_0600"}, srv=srv)
        self.assertFalse(err)
        self.assertEqual(p["baris"][0]["teks"], "bij ons Radja Jadong hooft regent tot Corlangh")
        flagged = {t["token"] for l in p["baris"] for t in l.get("ragu", [])}
        self.assertIn("Jadong", flagged)
        self.assertIn("ragu", p["catatan_ragu"])
        err, p0 = self.call("htr_get_page", {"scan_id": "NL-HaNA_1.04.02_8365_0600"})
        self.assertTrue(all("ragu" not in l for l in p0["baris"]))


class TestStdioSmoke(Fixture):
    def test_subprocess_roundtrip(self):
        env = dict(os.environ, HTR_ZIP_DIR=str(self.dir))
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "htr_get_page", "arguments": {"scan_id": "NL-HaNA_1.04.02_8488_0018"}}}]
        p = subprocess.run([sys.executable, "-B", str(ROOT / "tools/htr_index/mcp_server.py")], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                           capture_output=True, text=True, env=env, timeout=30)
        lines = [json.loads(l) for l in p.stdout.splitlines() if l.strip()]
        self.assertEqual([l["id"] for l in lines], [1, 2])  # notifikasi tidak dijawab; stdout hanya JSON
        self.assertIn("sittia moeda", lines[1]["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
