"""Server MCP (stdio, JSON-RPC per baris, tanpa dependensi) untuk indeks HTR Nationaal Archief. Baca-saja.
Lingkungan: HTR_ZIP_DIR = folder zip HTR massal (satu zip per inventaris, berisi .txt per scan).
Daftarkan: claude mcp add --scope local htr-index -e HTR_ZIP_DIR=<folder> -- python3 <path>/tools/htr_index/mcp_server.py
stdout hanya berisi JSON-RPC; log ke stderr."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from htr_index import service as V  # noqa: E402

PROTOCOL = "2024-11-05"
TOOLS = [
    {"name": "htr_search", "description": "Cari pola (regex, tidak peka huruf besar) pada transkripsi HTR VOC. Hasil = halaman kandidat berstatus BELUM_DIPERIKSA_PENELITI, bukan bacaan. Pakai 'inventories' untuk membatasi (pencarian penuh lambat).",
     "inputSchema": {"type": "object", "properties": {"patterns": {"type": "array", "items": {"type": "string"}, "description": "regex, maksimal 8 pola, 200 karakter"},
                                                       "near": {"type": "array", "items": {"type": "string"}, "description": "opsional: kata/regex yang harus ada dalam konteks 3 baris"},
                                                       "inventories": {"type": "array", "items": {"type": "string"}, "description": "nomor inventaris 4 digit, mis. 8365"},
                                                       "max_results": {"type": "integer", "description": "1-200, bawaan 50"}}, "required": ["patterns"]}},
    {"name": "htr_run_target", "description": "Jalankan target terdaftar (mis. KOLANG_SORKAM, AIR_HAJI, BANDA_SAPULUAH) dengan ejaan varian dan kata peran yang sudah diuji.",
     "inputSchema": {"type": "object", "properties": {"target_id": {"type": "string"}, "inventories": {"type": "array", "items": {"type": "string"}}, "max_results": {"type": "integer"}}, "required": ["target_id"]}},
    {"name": "htr_list_targets", "description": "Daftar target pencarian terdaftar.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "htr_get_page", "description": "Ambil seluruh baris satu halaman HTR menurut scan_id, mis. NL-HaNA_1.04.02_8365_0599. Bila HTR_LEXICON diatur, token yang diragukan ditandai ('ragu'); teks tidak pernah diubah.",
     "inputSchema": {"type": "object", "properties": {"scan_id": {"type": "string"}}, "required": ["scan_id"]}},
]


class Server:
    def __init__(self, zip_dir=None, lexicon=None):
        self.zip_dir = os.environ.get("HTR_ZIP_DIR", "") if zip_dir is None else zip_dir
        if lexicon is None and os.environ.get("HTR_LEXICON"):
            from htr_index import clean
            lexicon = clean.load_lexicon(os.environ["HTR_LEXICON"])
        self.lexicon = lexicon

    def _call(self, name, a):
        if name == "htr_search":
            return V.search_text(self.zip_dir, a.get("patterns"), near=a.get("near"), inventories=a.get("inventories"), max_results=a.get("max_results", 50))
        if name == "htr_run_target":
            return V.run_target(self.zip_dir, a.get("target_id"), inventories=a.get("inventories"), max_results=a.get("max_results", 50))
        if name == "htr_list_targets":
            return V.list_targets()
        if name == "htr_get_page":
            return V.get_page(self.zip_dir, a.get("scan_id"), lexicon=self.lexicon)
        raise V.ToolError(f"alat tidak dikenal: {name}")

    def handle(self, req):
        rid, method = req.get("id"), req.get("method")
        if rid is None:  # notifikasi: tidak dijawab
            return None
        if method == "initialize":
            return {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": {"name": "htr-index", "version": "0.1.0"}}}
        if method == "ping":
            return {"jsonrpc": "2.0", "id": rid, "result": {}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
        if method == "tools/call":
            p = req.get("params") or {}
            try:
                payload, err = self._call(p.get("name"), p.get("arguments") or {}), False
            except V.ToolError as e:
                payload, err = {"pesan": str(e)}, True
            except Exception as e:  # jangan membocorkan jejak tumpukan
                print(f"galat internal: {e!r}", file=sys.stderr)
                payload, err = {"pesan": "galat internal; lihat stderr server"}, True
            return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}], "isError": err}}
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"metode tidak dikenal: {method}"}}

    def handle_line(self, line):
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            return json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON tidak valid"}})
        if not isinstance(req, dict):
            return json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "permintaan tidak valid"}})
        resp = self.handle(req)
        return json.dumps(resp, ensure_ascii=False) if resp is not None else None


def main():
    srv = Server()
    for line in sys.stdin:
        if not line.strip():
            continue
        out = srv.handle_line(line)
        if out is not None:
            sys.stdout.write(out + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
