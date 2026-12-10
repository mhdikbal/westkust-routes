"""python3 tools/htr_index/cli.py (--dir <folder PAGE XML> | --zipdir <folder zip TXT>) --targets tools/htr_index/targets_celah_1670_1699.json --out <csv> [--source-kind HTR_TANGAN_ARSIP]
Baca-saja: tidak mengubah folder sumber, tidak menulis ke data/research."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from htr_index import pagexml, search  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="folder PAGE XML (ground truth)")
    ap.add_argument("--zipdir", help="folder zip HTR massal (satu zip per inventaris, berisi .txt); dibaca di memori")
    ap.add_argument("--targets", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary-out", help="CSV ringkasan halaman unik per target dan dekade (hanya mode --zipdir)")
    ap.add_argument("--source-kind", default="HTR_TANGAN_ARSIP", choices=["HTR_TANGAN_ARSIP", "HTR_MESIN"])
    a = ap.parse_args(argv)
    targets = json.load(open(a.targets, encoding="utf-8"))["targets"]
    if bool(a.dir) == bool(a.zipdir):
        ap.error("pilih tepat satu: --dir atau --zipdir")
    stats = {}
    scans = pagexml.iter_scans(a.dir, stats=stats) if a.dir else pagexml.iter_txt_zip_dir(a.zipdir, stats=stats)
    hits = search.search(scans, targets, source_kind=a.source_kind)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        search.write_csv(hits, fh)
    if a.summary_out and a.zipdir:
        years = {}
        for inv in sorted({h["inventory"] for h in hits}):
            zp = Path(a.zipdir) / f"{inv}.zip"
            years[inv] = pagexml.estimate_years(pagexml.iter_txt_zip(zp)) if zp.exists() else None
        rows = search.summarize(hits, years)
        import csv
        with open(a.summary_out, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["target_id", "dekade", "halaman_unik"], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        json.dump({k: v for k, v in years.items()}, open(a.summary_out + ".tahun_inventaris.json", "w", encoding="utf-8"), indent=1)
    per = {}
    for h in hits:
        per[h["target_id"]] = per.get(h["target_id"], 0) + 1
    print(json.dumps({"halaman_dibaca": stats.get("read"), "dilewati": stats.get("skipped"), "zip": stats.get("zips"), "hasil": len(hits), "per_target": per}, ensure_ascii=False))


if __name__ == "__main__":
    main()
