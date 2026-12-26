"""Lapisan jabatan Aceh di pantai barat 1641-1673 pada benih ranji, serta 10 baris linimasa (1633-1705).
Prinsip: panglima = jabatan wakil raja Aceh (GM I 9 Des 1637, catatan Coolhaas), bukan gelar adat; nama dari surat 20 Juni 1673 adalah TUTURAN pihak Indrapura tanpa tahun jabatan
(period = tahun dokumen); kesamaan ejaan tidak menyatukan orang (tanpa tautan; kemiripan hanya pada note); orang Belanda yang disebut diberi gelar = EUROPEAN_BESTOWED, bukan pemegang adat.
'Gubernur baru ada sesudah VOC' TIDAK terbukti: 'gouverneur panglima van Cillida' sudah ada pada 1648 (DR1647-1648 baris 4543). Pemegang berbukti HTR (Radja Alam Toboh,
Priaman-Tiku, Palangai 1702-1706) belum dimasukkan: belum ada berkas lokal bernomor baris. Idempoten: python3 -B tools/adat_tree/add_aceh_office_1633_1707.py"""
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
LINIMASA = ROOT / "data/research/linimasa_events.csv"
MARK = "[aceh_office_1633_1707]"
DR41, DR48, DR73, GM6 = "docs/DR/DR1640-1641.md", "docs/DR/DR1647-1648.md", "docs/DR/DR1673.md", "docs/GM/GeneraleMissiven_6.md"
TUT = "TUTURAN pihak Indrapura (surat 20 Juni 1673, pemohon), tanpa tahun jabatan; period = tahun dokumen, bukan tahun jabatan. "


def ev(f, a, b, vol, q):
    return {"quote": q, "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol}}


TITLE_LINES = [
    {"title_line_id": "TITLE:PANGLIMA_ACEH_PESISIR", "label": "Panglima (wakil raja Aceh) di Tiku, Priaman, Sillida, Indrapura, Padang", "layer": "ACEH_OFFICE_OBSERVED",
     "holder_model": "UNKNOWN_SUCCESSIVE_HOLDERS", "individual_identity_claimed": False, "multi_polity": True,
     "source_forms": ["Panglima", "Panghlymas off Gouverneurs van de Westcust", "gouverneur panglima van Cillida", "Orangh Panglima van Indrapoera"],
     "note": "Jabatan perwakilan Aceh, bukan gelar adat (GM I 9 Des 1637: catatan Coolhaas 'titel van de vertegenwoordigers van den Atjohsen vorst ter Westkust'). 'Gouverneur' sudah dipakai untuk jabatan ini pada 1640 dan 1648, sebelum Siry Nara 1663 dan sebelum pos VOC tetap di Sillida. Nama pemegang berlainan ejaan dan tidak disatukan. Orang Belanda dapat disebut berjabatan ini (Dolingh, tuturan 1673; EUROPEAN_BESTOWED)."},
    {"title_line_id": "TITLE:RADJA_SWARRA", "label": "Swarra radja (penguasa tanah dan bandar Galiffa / Tiku)", "layer": "LOCAL_GELAR",
     "holder_model": "UNKNOWN_SUCCESSIVE_HOLDERS", "individual_identity_claimed": False, "multi_polity": False,
     "source_forms": ["Swarra radja"],
     "note": "Satu kemunculan 1648 (DR1647-1648 L2755-2758, L2782). Bacaan HTR mentah inv. 7610 (BELUM_DIPERIKSA_PENELITI) memberi 'warca radja'. Korespondensi Bandaer Calipha = Ticou = bandhaer Galiffa didukung teks internal Firman Ratu Aceh 7 Sep 1641 (DR1640-1641 L22823-22844: empat kota alamat 'Bandaer Calipha, Priaman, Indra Poura, Padangh' dirujuk 10 baris di bawahnya sebagai 'Ticou, Priaman, Indrapoura en Padangh — dese vier genoemde steeden', dan surat 9 Sep 1641 L22992-23003 memakai 'bandhaer Galiffa') serta daftar 6 panglima Aceh 1664 (DR1664 L3614-3623, 'Bandar Chalifah'). Kontras dengan panglima wakil Aceh (Sirij Paducka Maradja, 1648), Swarra radja disebut penguasa tanah dan bandar lokal ('die het lant ende de bandhaer Galiffa toecompt'). Catatan pembanding tanpa penyatuan individu: 'Soure Radja van Tikoe' (1662-1663, DR1663/De Leeuw) dan 'orangcaya Souradja' (CD4)."},
]


def H(hid, kind, form, place, period, title, polity, evidence, note):
    d = {"holder_id": hid, "holder_kind": kind, "identity_status": "UNRESOLVED", "period": period, "place_hint": place, "source_form": form,
         "title_line_id": title, "evidence": evidence, "note": f"{MARK} {note}"}
    if polity:
        d["polity"] = polity
    return d


PA = "TITLE:PANGLIMA_ACEH_PESISIR"
HOLDERS = [
    H("H:PADUCCA_SIRY_PANGLIMA_TIKU_1641", "TITLED_AT_TIME", "Orangcava Paducca Siry, radja Panglima", "Tiku", "1641", PA, "OTHER",
      [ev(DR41, 22823, 22823, "DR1640-1641", "aenden Orangcava Paducca Siry, radja Panglima")],
      "Alamat firman ratu Aceh (registrasi 7 Sep 1641). Penempatan di Tiku dari urutan alamat dan catatan kaki 'Ticou', tidak dinyatakan eksplisit."),
    H("H:SIRIBIDJ_PANGLIMA_PRIAMAN_1641", "TITLED_AT_TIME", "Siribidj d'radja Panglima Priaman", "Priaman", "1641", PA, "OTHER",
      [ev(DR41, 22826, 22826, "DR1640-1641", "aen Siribidj d'radja Panglima Priaman")], "Mirip 'Ziribieje de Radja' (tuturan 1673, Sillida): HANYA catatan, tidak ditautkan."),
    H("H:INDRA_WANGHSA_PANGLIMA_INDRAPURA_1641", "TITLED_AT_TIME", "radja Indra Wanghsa Panglima Indra Poura", "Indrapura", "1641", PA, "INDRAPURA",
      [ev(DR41, 22830, 22830, "DR1640-1641", "radja Indra Wanghsa Panglima Indra Poura en radja Mangsor")], "Tidak disatukan dengan 'Radja Indrawangsa' pada urutan tuturan 1673."),
    H("H:BENDHARA_SEGOL_KSELAM_PANGLIMA_PADANG_1641", "TITLED_AT_TIME", "Bendhara Segol Kselam Panglima Padangh", "Padang", "1641", "TITLE:BENDAHARA", "PADANG",
      [ev(DR41, 22831, 22832, "DR1640-1641", "aen Bendhara Segol Kselam Panglima Padangh")], "Mirip 'Radja Bandara Zeychie Zalam' (H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673, tuturan 1673): HANYA catatan, bukan tautan; tempat berbeda dan tidak dinyatakan satu orang."),
    H("H:SIRIJ_PADUCCA_MARADJA_PANGLIMA_TIKU_1648", "TITLED_AT_TIME", "Sirij Paducka Maradja, panglima van de bandhaer Galiffa", "Tiku", "1648", PA, "OTHER",
      [ev(DR48, 2596, 2597, "DR1647-1648", "orangkaija Sirij Paducka, panglima van de bandhaer Galiffa")],
      "Galiffa = Tiku (catatan kaki 1641 dan paralel urutan bandar). Tidak disatukan dengan 'Paducca Siry' 1641."),
    H("H:MARADJA_DEESSA_PANGLIMA_PRIAMAN_1648", "TITLED_AT_TIME", "orangkaija Maradja Deessa, panglima van Priaman", "Priaman", "1648", PA, "OTHER",
      [ev(DR48, 2690, 2690, "DR1647-1648", "den orangkaija Maradja Deessa, panglima van Priaman")], "Surat terpisah dari surat Galiffa."),
    H("H:SWARRA_RADJA_GALIFFA_1648", "TITLED_AT_TIME", "orangkaija Swarra radja", "Tiku", "1648", "TITLE:RADJA_SWARRA", None,
      [ev(DR48, 2757, 2758, "DR1647-1648", "orangkaija Swarra radja, die het lant ende de bandhaer Galiffa toecompt")], "Penguasa tanah dan bandar (political_relations R6-062)."),
    H("H:ZIRIBIEJE_DE_RADJA_SILLIDA_TUTURAN_1673", "TITLED_AT_TIME", "Ziribieje de Radja", "Sillida", "1673", PA, "BANDAR_X",
      [ev(DR73, 8384, 8385, "DR1673", "stelde noch tot Panglima op Sillida Ziribieje de Radja")],
      TUT + "Tidak ada tautan ke Siry Nara (hubungan tidak dinyatakan)."),
    H("H:ZIRY_INDRA_PHALAWAN_PANGLIMA_TUTURAN_1673", "TITLED_AT_TIME", "Ziry Indra Phalawan", "Indrapura", "1673", PA, "INDRAPURA",
      [ev(DR73, 8399, 8399, "DR1673", "heeft de Koninck van Atchin Ziry Indra Phalawan tot Panglima gestelt")],
      TUT + "Tahun lain (mis. dari literatur sekunder) tidak ada pada teks dan tidak dipakai."),
]
EUR = [
    ("H:GROENEWEGEN_OULEBALANG_RADJA_TUTURAN_1673", "Jan Groen Oulebalangh Radja", "Padang/Sillida", ev(DR73, 8178, 8179, "DR1673", "Jan Groen Oulebalangh Radja van den Koninck van Atchin gemaeckt"),
     "Orang Belanda yang diberi gelar oleh raja Aceh; identitas Jan van Groenewegen = pernyataan peneliti (cocok DR1661 dan DR1656-1657). Bukan pemegang adat. "),
    ("H:MOOR_RADJA_AMAT_TIMOR_TUTURAN_1673", "Radja Amat Timor", "Indrapura", ev(DR73, 8082, 8084, "DR1673", "den naem van Radja Amat Timor"),
     "Nama pemberian raja Indrapura untuk kapten Moor; bukan jabatan adat. "),
    ("H:DOLINGH_PANGLIMA_VOC_TUTURAN_1673", "koopman Dolingh die Panglima was", "Majutta", ev(DR73, 8214, 8215, "DR1673", "de koopman, Dolingh, die Panglima was"),
     "Orang Belanda yang disebut berjabatan panglima. "),
]
for hid, form, place, e, note in EUR:
    HOLDERS.append(H(hid, "EUROPEAN_BESTOWED", form, place, "1673", None, None, [e], TUT + note))
LINKS = []   # tidak ada tautan baru: tes bendahara mengunci pemegang bandara Indrapura tanpa tautan; kandidat Segol Kselam~Zeychie Zalam dan Siribidj~Ziribieje hanya dicatat pada note pemegang
KIN = []   # sisi kerabat Radja Alam 1700 sudah ditangani pada benih sebelumnya (pemegang H:RADJA_ALAM_PADANG_1700 sudah ada)

LCOLS = "source_document,source_page,book_page,event_date_raw,year,event_type,ruler_actor,title,text_asli,notes,era_slug,fort_name,dominion_status,tags".split(",")
LIN = [
    ("GM1", "", "412-413", "15 Desember 1633", "1633", "konflik", "Armada Aceh (raja Aceh) -> Indrapura", "Armada Aceh menghukum Indrapura: raja dan favorit Kompeni dibunuh, tol 408 real dipaksakan",
     "den Coninck ende principale negotianten, mitsgaders de oude favoriten van den Compag. gemassacreert, de regeeringe omgekeert ... 408 realen van achten, oock in Indrapura ingevoert",
     "OCR GM I (Coolhaas); source_page diisi saat verifikasi. Angka 408/100 bahar dan 209 uang labuh sama dengan CD II CCXLII (1660).", "klaim-awal", "Inderapura", "aceh_dominion", "sumber-primer|aceh|tol"),
    ("1640-1641", "", "4-5 (entri 10 September 1640)", "September 1640 (Wichtmans berangkat dari Aceh Juni 1640)", "1640", "administratif", "Raja Aceh -> panghlymas/gouverneurs Westkust; komisaris De Meere",
     "Dua firman raja Aceh kepada para panglima pantai: utang raja dipotong dari tol, 50 bahar lada lewat panglima Tiku",
     "aende Panghlymas off Gouverneurs van de Westcust by 2 firmans ... geordonneert ... 5e dat den Coninck 50 bharen peper aen d'Ed. heer Gouverneur Generael vereert, die de Panglima van Ticou leveren sal",
     "DR1640-1641.md baris ~540-566. 'Gouverneurs' sebagai padanan panglima, 1640, sebelum pos VOC tetap di Sillida.", "klaim-awal", "Tiku", "aceh_dominion", "sumber-primer|aceh|panglima"),
    ("1640-1641", "439", "425-426", "1641 (firman tanpa tanggal; diregister 7 September 1641)", "1641", "administratif", "Ratu Aceh -> penguasa Ticou, Priaman, Indrapoura, Padangh",
     "Firman ratu Aceh mengukuhkan hak Kompeni; alamat daftar panglima dan orangkaya di empat bandar",
     "aenden Orangcava Paducca Siry, radja Panglima, (*) Bandaer Calipha ... Siribidj d'radja Panglima Priaman ... radja Indra Wanghsa Panglima Indra Poura ... Bendhara Segol Kselam Panglima Padangh",
     "Melengkapi CD1 372. Catatan kaki '(*) Ticou.' menempel pada 'Bandaer Calipha' (bacaan OCR); surat ratu 9 Sep 1641 memakai urutan 'Galiffa ofte Priaman ofte Indrapoura ofte Padangh' untuk bandar yang sama. Gelar ratu memuat 'Jala Chalipha Tolla'.", "ratu-puncak", "Tiku", "aceh_dominion", "sumber-primer|aceh|panglima|firman"),
    ("1647-1648", "56-60", "41-45", "sebelum Maret 1648 (dibawa Hendrick Craijer)", "1648", "diplomasi", "Sirij Paducca Maradja (panglima bandhaer Galiffa/Tiku); orangkaya Swarra radja; Maradja Deessa (panglima Priaman)",
     "Surat tiga penguasa Tiku-Priaman kepada Gubernur Jenderal, saling menuduh soal kapten Hendrick",
     "panglima van de bandhaer Galiffa ... die het lant ende de bandhaer Galiffa toecompt ... brieff die van Priaman gesonden is",
     "Salinan HTR naskah Batavia: inv. 7610 scan 0115-0125 (BELUM_DIPERIKSA_PENELITI). Galiffa = Tiku didukung catatan kaki 1641 dan paralel urutan bandar. Berbeda dari baris 'Panglima Salida undang VOC'.", "ratu-puncak", "Tiku", "aceh_dominion", "sumber-primer|aceh|panglima|htr"),
    ("1661", "", "451-452", "5 Desember 1661", "1661", "konflik", "Panglima Priaman; Padang; Pauh; Jan van Groenewegen",
     "Laporan: panglima Priaman dibenci, orang Pauh dihasut melawan Padang empat tahun, Groenewegen di Padang",
     "De panglima is aldaer in den haet; ende de grooten leggen met malkander over hoop. Eens was de panglima tot Achin op ontboden, maer is daer naegepardonneert en herstelt ... die van Padang behouden altyd het veld.",
     "Berkas docs/DR/DR166.md = Dagh-Register Anno 1661 (kepala baris 22294). Peristiwa 1660-61 sesudah komisaris Bort dari Aceh.", "ratu-puncak", "Padang", "internal_conflict", "sumber-primer|aceh|retakan"),
    ("1673", "", "154-164", "20 Juni 1673", "1673", "diplomasi", "Sultan Mahometchia (Indrapura), Radja Seleman, Radja Malafarcha, Radja Mansourcha, 20 raetsheer",
     "Tiga surat Indrapura kepada Batavia: sejarah panglima Aceh dan permohonan memulihkan wilayah",
     "daerna is de Panglima van Atchin op Padangh en Sillida gestelt ... Marhabath tot Panglima op Padangh gestelt ... Ziribieje de Radja ... Ponsadapoera tot Panglima tot Indrapoera ... Zeychie Zalam ... Ziry Indra Phalawan tot Panglima gestelt",
     "TUTURAN pihak Indrapura (pemohon); urutan panglima tanpa tahun, dijangkarkan hanya relatif (sesudah kapten Gillis, 1637+). Jangan dipakai sebagai daftar pejabat bertahun.", "pengusiran-penataan", "Inderapura", "voc_alliance", "sumber-primer|tuturan|panglima"),
    ("CD3", "", "426-430", "9 Juni 1687", "1687", "perjanjian", "Sapoulo Boabandaars / VOC",
     "Kontrak Sapuluh Buah Bandar: empat suku, empat penghulu, pergantian dewan Sillida hanya dengan persetujuan Kompeni",
     "(pasal 5) geen lid van de hooge raad te Sillida ... vervangen ... als met voorkennisse en toestemminge van d'E. Comple",
     "Suku: Maleyo, Tigalares, Panny, Campey (ejaan Heeres). Ditegaskan ulang Feb 1755 (CD VI).", "pengusiran-penataan", "Salido", "voc_alliance", "sumber-primer|suksesi|approbatie"),
    ("8498", "0295;0301", "", "30 Maret 1705", "1705", "administratif", "Utusan Tobo, Bintongantingi, Oulaccan, Tiku; penghulu Padang",
     "Daftar penghulu Toboh-Ulakan-Tiku di Padang; tiga penghulu Padang termasuk Radia Alam, perselisihan dengan panglima",
     "van Tobo: Radia alam, zoon van den hooft poungl: Radia moeda ... Radia Sittia Jndra / Radia alam en / Datou Gapon",
     "HTR (BELUM_DIPERIKSA_PENELITI). Dua 'Radia alam' berbeda tempat (Toboh; Padang). Gelar tidak unik.", "pengusiran-penataan", "Padang", "voc_alliance", "htr|radja-alam"),
    ("GM6", "", "360-362; 395", "Juni-Juli 1705 (surat 30 Nov 1705, 26 Jan 1706)", "1705", "suksesi", "Radja Alam (panglima Padang); Maharadja Indra; Mara Laut; Radja Darat",
     "Panglima Padang Radja Alam dipecat; Maharadja Indra dibunuh; Marah Laut dipilih; Radja Darat datu bendahara",
     "(ringkasan editor Coolhaas) de afgezette panglima Radja Alam ... kwam met enige honderden volgelingen uit de 13 Kota terug",
     "Teks editor. Sumpah Marah Laut: 21 Juli (GM) vs 13 Agustus 1705 (CD IV DCXXXII). Radja Alam dipilih 'provisionelijk' 1700 sebagai 'susters soon' panglima radja yang wafat 2 Jun 1700 dan disetujui VOC (GM 6 hlm. 125).", "pengusiran-penataan", "Padang", "voc_alliance", "sumber-primer|suksesi|radja-alam"),
    ("8498", "0128", "118", "November 1705", "1705", "diplomasi", "Penghulu Bayang; penghulu tigablas Cottas; penghulu Songi Pagu; radia Alam",
     "Surat Gubernur Jenderal dibawa ke Bayang; penghulu Bayang disebut hanya pengawas, pemilik tambang Salida di gunung",
     "inhanden van radia dileer paducca radia, en radia Alam ... de pounglous van tigablas Cottas ende van songij pagu ... volmagt en toesienders",
     "HTR (BELUM_DIPERIKSA_PENELITI). Identitas 'radia Alam' belum pasti; 8498_0090 menyebut VOC tidak mengenal 'radia alam' di Priaman.", "pengusiran-penataan", "Bayang", "internal_conflict", "htr|solok|bandar-x"),
]


def apply_seed(raw):
    seed = json.loads(raw)
    mine_t = {t["title_line_id"] for t in TITLE_LINES}
    seed["title_lines"] = [t for t in seed["title_lines"] if t["title_line_id"] not in mine_t] + [dict(t) for t in TITLE_LINES]
    seed["title_lines"].sort(key=lambda t: t["title_line_id"])
    mine = {h["holder_id"] for h in HOLDERS}
    taken = {h["holder_id"] for h in seed["holders"]}
    clash = {h["holder_id"] for h in seed["holders"] if h["holder_id"] in mine and MARK not in (h.get("note") or "")}
    assert not clash, f"id bentrok: {clash}"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine] + [dict(h) for h in HOLDERS]
    seed["holders"].sort(key=lambda h: h["holder_id"])
    ids = {l["link_id"] for l in LINKS} | {"L:BENDHARA_SEGOL_KSELAM_1641__ZEYCHIE_ZALAM_1673", "L:SIRIBIDJ_1641__ZIRIBIEJE_1673"}   # dua id ini sempat ditambahkan lalu ditarik
    seed["holder_links"] = [l for l in seed["holder_links"] if l["link_id"] not in ids] + [dict(l) for l in LINKS]
    seed["holder_links"].sort(key=lambda l: l["link_id"])
    kids = {k["edge_id"] for k in KIN}
    seed["kin_edges"] = [k for k in seed["kin_edges"] if k["edge_id"] not in kids] + [dict(k) for k in KIN]
    seed["kin_edges"].sort(key=lambda k: k["edge_id"])
    return S.canonical_dumps(seed)


def apply_linimasa(raw):
    rows = list(csv.DictReader(io.StringIO(raw, newline="")))
    keys = {(r["source_document"], r["event_date_raw"]) for r in rows}
    new = [dict(zip(LCOLS, r)) for r in LIN if (r[0], r[3]) not in keys]
    if not new:
        return raw
    nl = "\r\n" if "\r\n" in raw else "\n"
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=LCOLS, lineterminator=nl)
    w.writerows(new)
    return raw + ("" if raw.endswith(("\n", "\r\n")) else nl) + buf.getvalue()


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply_seed(raw)
    errs = S.validate(json.loads(out))
    assert not errs, errs[:5]
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    d = json.loads(out)
    print("title_lines:", len(d["title_lines"]), "| holders:", len(d["holders"]), "| links:", len(d["holder_links"]), "| kin:", len(d["kin_edges"]))
    lraw = LINIMASA.read_bytes().decode("utf-8")
    lout = apply_linimasa(lraw)
    if lout != lraw:
        LINIMASA.write_bytes(lout.encode("utf-8"))
    print("linimasa baris:", len(list(csv.DictReader(io.StringIO(lout, newline="")))))
