"""Inventarisasi sumber dan ekstraksi pernyataan perebutan Padang 1781 (Henry Botham):
kolom kedua CSV, kosakata kind & status, keterhubungan berkas ke inventarisasi,
verifikasi kutipan pada baris (teks polos/transkripsi kasar) dan paragraf (DOCX via zipfile),
caveat wajib, tanpa kata terlarang.
python3 -B -m unittest tests.test_botham_1781 -v"""
import csv
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
SRC_CSV = D / "botham_1781_sources.csv"
STMT_CSV = D / "botham_1781_statements.csv"

SRC_COLS = ["id", "file", "kind", "readable_as_text", "size_bytes", "note"]
STMT_COLS = [
    "id",
    "file",
    "locator",
    "date_stated",
    "actors",
    "kind",
    "quote",
    "reading",
    "status",
    "caveat",
]

SRC_KINDS = {"TEKS_POLOS", "DOCX", "TRANSKRIPSI_KASAR", "GAMBAR", "KOSONG"}
READABLE_VALS = {"YA", "TIDAK"}
STMT_KINDS = {"PERISTIWA", "JABATAN", "TEMPAT", "PERINTAH", "CATATAN_TRANSKRIPSI"}
STMT_STATUSES = {"PERNYATAAN_SUMBER_INGGRIS", "TRANSKRIPSI_KASAR"}
CAVEAT_EXACT = "Surat atau transkripsi Inggris tahun 1781; satu sumber; nama dan jabatan seperti ditulis; tidak ada penggabungan tokoh."

W_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


def _read_docx_paragraphs(path):
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    return ["".join(t.text or "" for t in p.findall(".//w:t", W_NS)) for p in root.findall(".//w:p", W_NS)]


class Botham1781SourcesAndStatements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(SRC_CSV, encoding="utf-8", newline="") as fh:
            cls.sources = list(csv.DictReader(fh))
        with open(STMT_CSV, encoding="utf-8", newline="") as fh:
            cls.statements = list(csv.DictReader(fh))
        cls.src_by_file = {r["file"]: r for r in cls.sources}

    def test_sources_inventory_columns_vocab_and_sizes(self):
        self.assertGreaterEqual(len(self.sources), 6)
        self.assertEqual(list(self.sources[0]), SRC_COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(SRC_COLS).lower())
        ids = [r["id"] for r in self.sources]
        self.assertEqual(ids, [f"BS{i:02d}" for i in range(1, len(self.sources) + 1)])
        self.assertEqual(len(self.src_by_file), len(self.sources))
        for r in self.sources:
            self.assertIn(r["kind"], SRC_KINDS, r["id"])
            self.assertIn(r["readable_as_text"], READABLE_VALS, r["id"])
            size = int(r["size_bytes"])
            self.assertGreaterEqual(size, 0, r["id"])
            self.assertTrue(r["note"].strip(), r["id"])
            if r["kind"] in {"GAMBAR", "KOSONG"}:
                self.assertEqual(r["readable_as_text"], "TIDAK", r["id"])
            p = ROOT / r["file"]
            if p.exists():
                self.assertEqual(size, p.stat().st_size, r["id"])

    def test_statements_columns_vocab_caveat_and_inventory_links(self):
        self.assertGreaterEqual(len(self.statements), 10)
        self.assertEqual(list(self.statements[0]), STMT_COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(STMT_COLS).lower())
        ids = [r["id"] for r in self.statements]
        self.assertEqual(ids, [f"BT{i:03d}" for i in range(1, len(self.statements) + 1)])
        for r in self.statements:
            self.assertIn(r["file"], self.src_by_file, r["id"])
            src = self.src_by_file[r["file"]]
            self.assertEqual(src["readable_as_text"], "YA", f"berkas tidak terbaca dikutip: {r['id']}")
            self.assertTrue(r["locator"].strip(), r["id"])
            self.assertTrue(r["date_stated"].strip(), r["id"])
            self.assertTrue(r["actors"].strip(), r["id"])
            self.assertIn(r["kind"], STMT_KINDS, r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            self.assertTrue(r["reading"].strip(), r["id"])
            self.assertIn(r["status"], STMT_STATUSES, r["id"])
            if src["kind"] == "TRANSKRIPSI_KASAR":
                self.assertEqual(r["status"], "TRANSKRIPSI_KASAR", r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])

    def test_quotes_verified_at_locator(self):
        text_cache = {}
        docx_cache = {}
        checked = 0
        for r in self.statements:
            p = ROOT / r["file"]
            if not p.exists():
                continue
            checked += 1
            src_kind = self.src_by_file[r["file"]]["kind"]
            loc = r["locator"].strip()
            if src_kind == "DOCX":
                m = re.fullmatch(r"paragraf (\d+)(?:-(\d+))?", loc)
                self.assertIsNotNone(m, f"format lokator DOCX tidak valid pada {r['id']}: {loc}")
                a = int(m.group(1))
                b = int(m.group(2)) if m.group(2) else a
                if r["file"] not in docx_cache:
                    docx_cache[r["file"]] = _read_docx_paragraphs(p)
                paras = docx_cache[r["file"]]
                self.assertTrue(1 <= a <= b <= len(paras), (r["id"], a, b, len(paras)))
                seg = _norm(" ".join(paras[a - 1:b]))
                self.assertIn(_norm(r["quote"]), seg, f"kutipan DOCX tidak cocok: {r['id']} ({loc})")
            else:
                m = re.fullmatch(r"baris (\d+)-(\d+)", loc)
                self.assertIsNotNone(m, f"format lokator baris tidak valid pada {r['id']}: {loc}")
                a, b = int(m.group(1)), int(m.group(2))
                if r["file"] not in text_cache:
                    text_cache[r["file"]] = p.read_text(encoding="utf-8").split("\n")
                lines = text_cache[r["file"]]
                self.assertTrue(1 <= a <= b <= len(lines), (r["id"], a, b, len(lines)))
                seg = _norm(" ".join(lines[a - 1:b]))
                self.assertIn(_norm(r["quote"]), seg, f"kutipan tidak cocok: {r['id']} ({loc})")
        if checked == 0:
            self.skipTest("berkas sumber Botham 1781 tidak tersedia di lokal")

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama|identik|sama dengan banam)", re.I)
        for r in self.sources:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")
        for r in self.statements:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")


if __name__ == "__main__":
    unittest.main()
