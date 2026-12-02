"""Bangun data/research/graph/adjudication/title_lines.json dari tabel pelacakan (agregat) + pernyataan alias/suksesi yang dikurasi.

Gelar Minangkabau diwariskan: satu gelar = satu garis gelar dengan pemegang berurutan yang tidak diketahui.
Garis gelar BUKAN orang. Pernyataan 'alias' menautkan satu pemegang pada satu waktu ke garis gelar.
Pemakaian: python3 build_title_lines.py <poety_occurrences.csv> <radja_carbou_occurrences.csv>  (tulis ke berkas data di atas)
"""
import collections
import csv
import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "data/research/graph/adjudication/title_lines.json"
NOTE = ("Garis gelar, bukan orang. Gelar pusako diwariskan; pemegang ke berapa tidak diketahui. Kemunculan berjarak puluhan tahun tidak menyiratkan satu orang. "
        "Pernyataan alias menautkan satu pemegang pada satu waktu ke gelar, bukan seluruh garis ke satu orang.")


def _agg(path, exclude_volumes=()):
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if r["volume"] not in exclude_volumes]
    years = sorted({int(y) for r in rows for y in re.findall(r"\d{4}", r["year"])})
    pl = collections.Counter(p for r in rows for p in r["places_within_400"].split(";") if p and p != "Batavia")
    return dict(attestation_count=len(rows), first_year=years[0], last_year=years[-1],
                volumes=dict(sorted(collections.Counter(r["volume"].replace(".md", "") for r in rows).items())),
                accompanying_titles=dict(collections.Counter(r["title_before"] or "(tanpa)" for r in rows).most_common()),
                places_within_400_chars=dict(pl.most_common()),
                source_forms=sorted({r["form"].strip() for r in rows if len(r["form"].strip()) <= 14}))  # buang artefak OCR yang menyambung


def build(poety_csv, carbou_csv):
    p = _agg(poety_csv)
    c = _agg(carbou_csv, exclude_volumes=("DR1640-1641.md",))  # 'oesse carbou' = kain, positif palsu
    return dict(
        schema="title_lines/1", note=NOTE, source="docs/DR korpus Daghregister (tabel pelacakan outputs/poety-radja-carbou-tracing-v1)",
        title_lines=[
            dict(title_line_id="TITLE:POETY", label="Poety", kind="TITLE_LINE", holder_model="UNKNOWN_SUCCESSIVE_HOLDERS", individual_identity_claimed=False,
                 member_candidates=["ACT-CAND-000014", "ACT-CAND-000030", "ACT-CAND-000046"], excluded_homonym="Assenina Poety (pedagang Moor/Kedah, bukan Pantai Barat)",
                 location_status="OPEN_TRACING", **p,
                 roles_by_period=[
                     dict(period="1663", role="Radja Poety", place="Bayang", note="satu dari 5 tuan Bayang, kuasa Dato Pekepia (DR1663)"),
                     dict(period="1666-1669", role="Nachoda Poeti", place="Cottatenga", note="penerima kuasa 7 raetsheeren (DR1666-1667, DR1668-1669)"),
                     dict(period="1670-1671", role="orangcaya gouverneur Poety", place="Sillida-Padang", note="bersama Siry Narra (Sillida) dan Panglima Radja (Padang) (DR1670-1671)"),
                     dict(period="1673", role="Radja Poety, Konincq van Indrapoera", place="Indrapura", note="saudara dan pengganti Radja Besaer (DR1673)"),
                     dict(period="1672-1681", role="gouverneur Poety", place="Cottatenga/Padang", note="DR1672-DR1681")],
                 succession_hints=[dict(volume="DR1673", statement="Radja Besaer meninggal; saudaranya Radja Poety menggantikan sebagai Konincq van Indrapoera", kind="SUCCESSION_WITHIN_KIN")],
                 alias_statements=[]),
            dict(title_line_id="TITLE:RADJA_CARBOU", label="Radja Carbou", kind="TITLE_LINE", holder_model="UNKNOWN_SUCCESSIVE_HOLDERS", individual_identity_claimed=False,
                 layer="L1_VOC_EXONYM", exonym_of="TITLE:SAMPORNA (garis nama; lihat data/research/adat_tree/adat_tree_seed.json)", decision_ref="G6-DEC-085 opsi 1",
                 member_candidates=["ACT-CAND-000047", "ACT-CAND-000056"], location_status="OPEN_TRACING", **c,
                 exonym_origin=dict(volume="DR166", statement="de Hollanders [hebben] hem de naem gegeven van Radja Carbou ofte Koning van de buffels", layer="L1_VOC_EXONYM",
                                    applied_to="Soutan Samporna in 't land van Painan (DR166 L7005-L7009: 'hem' = de Soutan Samporna)",
                                    note="nama pemberian Belanda yang menurut surat Samporna (25 Mei 1661) dikenakan padanya; padanan gelar lokal belum diketahui. Surat yang sama menyebut 'Radja Crabou' sebagai orang ketiga (L7013, L7017): bisa rujukan diri dalam terjemahan Melayu-Belanda atau pemegang lain, belum diputuskan"),
                 roles_by_period=[dict(period="1636-1645 (narasi retrospektif)", role="Soutan Samporna (oleh Belanda dinamai Radja Carbou) mengirim dua putra ke GG Van Diemen", place="Painan", note="DR166 L7005-L7011; surat bertanggal 25 Mei 1661 menceritakan kembali; atestasi langsung hanya 1661, 1662-63, 1666-69, 1681"),
                                  dict(period="1663", role="Sultan Samporna alias Radja Carbou", place="Sillida", note="DR1663; Radja Panjang disebut putra Radja Carbao"),
                                  dict(period="1666-1669", role="Radja Carbou in Peynang/Pienen", place="Painan", note="DR1666-1667, DR1668-1669"),
                                  dict(period="1681", role="Sultan Sampurna alias Radja Carbauw, ponglou/raadsheer Sillida", place="Painan/Sillida", note="akta penyerahan tanah Pynang 7 Feb dan 10 Mar 1681 (DR1681)")],
                 succession_hints=[dict(volume="DR166/DR1663", statement="Radja Panjang disebut putra (sulung) Radja Carbou/Carbao: sedikitnya dua generasi", kind="PARENT_CHILD")],
                 alias_statements=[
                     dict(volume="DR1663", year=1663, holder_form="Sultan Samporna", quote="Sultan Samporna, alias Radja Carbou, beyde in Sillida woonachtig", scope="HOLDER_AT_TIME", links_candidate="ACT-CAND-000047"),
                     dict(volume="DR1681", year=1681, holder_form="Sulthan Sampourna", quote="Sulthan Sampourna alias Radja Carbauw, vryheer en wettigh erfbesitter ... ponglou off raadsheer tot Sillida", scope="HOLDER_AT_TIME", links_candidate="ACT-CAND-000047")])])


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT)
