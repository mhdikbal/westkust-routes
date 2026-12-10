"""Pencarian longgar pada transkripsi PAGE XML. Setiap hasil berstatus BELUM_DIPERIKSA_PENELITI."""
import bisect
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adat_tree import office_place as O  # noqa: E402
from htr_index.pagexml import page_text_map  # noqa: E402

COLUMNS = ["target_id", "label", "scan_id", "inventory", "line_id", "matched", "context", "pemberian", "peran_dekat", "locator",
           "baseline_x", "baseline_y", "source_kind", "status", "keputusan_peneliti"]
_KEEP = re.compile(r"[^0-9a-zà-ÿ'\- „=]")


def fold(s):
    s = (s or "").replace("­", "").lower()
    return re.sub(r"\s+", " ", _KEEP.sub(" ", s)).strip()


def search(scans, targets, source_kind="HTR_TANGAN_ARSIP", context_lines=1):
    compiled = [(t, [re.compile(r, re.I) for r in t["regexes"]], [re.compile(r, re.I) for r in t.get("near", [])]) for t in targets]
    hits = []
    for s in scans:
        lines = s["lines"]
        if not lines:
            continue
        folded = [{"text": fold(l["text"]) or " "} for l in lines]
        text, spans = page_text_map(folded)
        starts = [a for a, _ in spans]
        for t, rxs, near in compiled:
            seen = set()
            for rx in rxs:
                for m in rx.finditer(text):
                    i = max(0, bisect.bisect_right(starts, m.start()) - 1)
                    if i in seen:
                        continue
                    seen.add(i)
                    lo, hi = max(0, i - context_lines), min(len(lines), i + context_lines + 1)
                    context = " | ".join(l["text"] for l in lines[lo:hi])
                    roles = []
                    if near:
                        fc = fold(context)
                        roles = sorted({m2.group(0).strip() for r2 in near for m2 in r2.finditer(fc)})
                        if not roles:
                            continue
                    ln = lines[i]
                    hits.append({"target_id": t["id"], "label": t.get("label", ""), "scan_id": s["scan_id"], "inventory": s["inventory"],
                                 "line_id": ln["id"], "matched": m.group(0), "context": context, "pemberian": O.conferral(context), "peran_dekat": roles,
                                 "locator": f'{s["scan_id"]} baris {ln["id"]}', "baseline_start": ln["baseline_start"],
                                 "source_kind": source_kind, "status": "BELUM_DIPERIKSA_PENELITI"})
    return hits


def write_csv(hits, fh):
    w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    for h in hits:
        bx, by = h["baseline_start"] if h["baseline_start"] else ("", "")
        row = {k: h.get(k, "") for k in COLUMNS}
        row.update({"pemberian": "|".join(h["pemberian"]), "peran_dekat": "|".join(h.get("peran_dekat", [])), "baseline_x": bx, "baseline_y": by, "keputusan_peneliti": ""})
        w.writerow(row)


def summarize(hits, years_by_inv):
    """Halaman unik per target dan dekade (dekade dari MEDIAN tahun inventaris); inventaris tanpa estimasi dilewati."""
    seen, counts = set(), {}
    for h in hits:
        y = years_by_inv.get(h["inventory"])
        if not y or (h["target_id"], h["scan_id"]) in seen:
            continue
        seen.add((h["target_id"], h["scan_id"]))
        key = (h["target_id"], str(y[1] // 10 * 10))
        counts[key] = counts.get(key, 0) + 1
    return [{"target_id": t, "dekade": d, "halaman_unik": n} for (t, d), n in sorted(counts.items())]
