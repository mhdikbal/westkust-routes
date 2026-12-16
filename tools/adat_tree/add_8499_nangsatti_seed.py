"""Seed 8499 (1706-1707) dan garis gelar Radja Nangsatti (Moro Tambang / Sillida). Bukti = ekstrak HTR (BELUM_DIPERIKSA_PENELITI), kutipan
harfiah. Tanpa tautan identitas. Glosa peneliti 13 Des 2026 (hipotesis): Datou Bandara = Datuk Bandaro; Radja Nang Voetij = Radja Nangsatti.
Idempoten: python3 -B tools/adat_tree/add_8499_nangsatti_seed.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from add_parampoan_1692_1717 import ev, K, SEED, S, HTRNOTE  # noqa: E402

MARK = "[seed_8499_nangsatti]"
TLN = "TITLE:RADJA_NANGSATTI"


def H(hid, kind, form, place, period, evid, note, polity=None, title=None):
    d = {"holder_id": hid, "holder_kind": kind, "identity_status": "UNRESOLVED", "period": period, "place_hint": place, "source_form": form,
         "title_line_id": title, "evidence": evid, "note": f"{MARK} {HTRNOTE}{note}"}
    if polity:
        d["polity"] = polity
    return d


NI = "Tidak ditautkan dengan pemegang lain berejaan mirip. "
HOLDERS = [
    H("H:SULTAN_MUHAMETCHIA_WAFAT_1706", "NAMED_UNBOUND", "den ouden sulthan muhametchia (overleden)", "Indrapura", "1706", [ev("8499", "0086", 23, 24), ev("8499", "0283", 3, 4)],
      "Sultan Indrapura yang wafat menurut kabar Ayer Haji (April 1706). Normalisasi 'Muhammad Syah' ditutup: tidak disamakan dengan Sultan Muhamat Syah lain atau pemegang 1667-1681. " + NI, "INDRAPURA"),
    H("H:RADJA_ACHMETCHIA_INDRAPURA_1707", "NAMED_UNBOUND", "jang dipertuan radia achmetchia (soons van den overleden ouden sulthan muhametchia)", "Indrapura", "1707",
      [ev("8499", "0283", 3, 4), ev("8499", "0254", 14, 15)],
      "Putra sultan yang wafat menurut jawaban Gesaghebber; memakai 'Jang Dipertuan'. Hanya ejaan Achmetchia yang sama dengan atestasi 1667-1681 (H:ACHMETCHIA_SEAL_1667 dan lain-lain): tidak ditautkan; magat Achmetchia di Baros (8499_0259) orang lain. Hubungan dengan Radja Passisir tidak dinyatakan.", "INDRAPURA"),
    H("H:RADJA_PASSISIR_INDRAPURA_1706_1707", "NAMED_UNBOUND", "radja passisier / jongen vorst / jongen keijser van Indrapoera", "Indrapura", "1706-1707",
      [ev("8499", "0086", 24, 26), ev("8499", "0296", 25, 28), ev("8499", "0272", 22, 24)],
      "Penguasa muda Indrapura 1706-1707; 'met bewilliginge van d'E. Comp: daar toegekroont' (dinobatkan dengan persetujuan Kompeni, 0296); memakai 'Jang Dipertuan Sulthan Passisir Barat' (0272); ibunya Radja Parampoan (0279), bibinya satu lagi (0282); Ayer Haji dan Datou Bandara dipakai untuk membujuknya. Tidak ditautkan dengan Radja Passisir Barat 1711/1716 maupun 'Pasisir' lain.", "INDRAPURA"),
    H("H:RADJA_ITAM_TROUSSANG_1707", "NAMED_UNBOUND", "radja jtam koning van troessang", "Troussang", "1707", [ev("8499", "0286", 18, 19), ev("8499", "0272", 22, 24)],
      "Radja Itam, disebut 'koning van troessang' (label VOC, L1) dan ikut menulis bersama Radja Passisir dan Achmetchia. Troussang = Tarusan (peneliti 13 Des 2026: wilayah yang dibuka Solok/Kubuang Tigo Baleh, antara lain Koto Anau dan Kinari). Tidak ditautkan dengan Radja Itam/Hitam 1716, 1718.", "OTHER"),
    H("H:DATOU_BANDARA_PADANG_1706", "TITLED_AT_TIME", "den daton bandara alhier (niet radja passisier vermaagtschapt)", "Padang", "1706", [ev("8499", "0087", 21, 25)],
      "Pejabat Padang yang diutus ke Indrapura sebagai non-kerabat Radja Passisir. Glosa peneliti 13 Des 2026 (hipotesis): Datou Bandara = Datuk Bandaro (gelar adat). Tidak ditautkan dengan Bendahara lain.", "PADANG", "TITLE:BENDAHARA"),
    H("H:SIRI_NARRA_PANGLIMA_ZILLIDA_1671", "TITLED_AT_TIME", "Siri Narra toen Panglima tot Zillida", "Sillida (Salido)", "1671", [ev("8514", "0100", 18, 21)],
      "Disebut sebagai saudara Radja Nangsatti pertama, dalam laporan VOC retrospektif (bertanggal 27 September 1724, dikirim 25 Desember 1724, 8514_0107). Tidak ditautkan dengan pemegang Siry Nara lain.", "BANDAR_X", "TITLE:SIRY_NARA"),
    H("H:RADJA_NANGSATTI_MORO_TAMBANG_1671", "TITLED_AT_TIME", "Radja Nangsatti (eerste regent van negorij Moro Tambang)", "Moro Tambang (Salido/Sillida)", "1671", [ev("8514", "0100", 14, 23), ev("8514", "0101", 7, 11)],
      "Regent/kepala negeri tambang emas Moro Tambang (= Muaro Tambang, Salido, menurut peneliti), dilantik Commandeur Jacob Jits 1670/1671 ('gestabileert'), saudara Siri Narra, panglima Sillida. Menurut laporan VOC retrospektif 27 September 1724 (8514_0107; header 0100-0102 rusak '174.') nama Nangsatti kemudian dipakai 'secundum excellentiam' bagi setiap kepala/regent berikutnya. Kepala kerbau diberikan sebagai bukti independensi terhadap panglima Sillida (0101 L23-27). Peneliti 13 Des 2026: Radja Nan Sati = saudara TIRI Siri Nara/Sinaro (hipotesis; sumber hanya 'broeder'). Pernyataan VOC, bukan sumber lokal.", "BANDAR_X", TLN),
    H("H:RADJA_NANGSATTI_SILLIDA_1728", "TITLED_AT_TIME", "radja nangsattij (g'accrediteerste der pongoulos; hoofdpongoulos deser negorije)", "Sillida (Salido)", "1728", [ev("8520", "0119", 10, 12), ev("8520", "0158", 10, 12)],
      "Penghulu terkemuka di sekitar tambang; wafat 4 Desember 1728 menurut laporan harian (Jumat 3 dan Sabtu 4 'xber' cocok dengan 1728); 10 Januari 1729 para penghulu negeri di pagar tambang mengajukan seorang pemuda Padang sebagai penggantinya (8521_0081;0082; sehari sebelumnya VOC memakai qualificatie Padang untuk mengangkat ponghoulou caweb/Cawel bergaji 4 rd karena kekosongan hoofdpongoulos). " + NI, "BANDAR_X", TLN),
    H("H:RADJA_NANGSATTI_PRIAMAN_1733", "TITLED_AT_TIME", "Radja nangsatti (makker van den dief radja Mage)", "Priaman", "1733", [ev("8527", "0027", 6, 10), ev("8527", "0027", 19, 22)],
      "Radja Nangsatti yang dibuang dari Priaman dan ditahan sebagai gelandangan bersama Simaradja (28 Maret 1733). Orang yang sama dengan pemegang Sillida tidak dinyatakan. " + NI, "OTHER", TLN),
    H("H:RADJA_NANGSATTI_SILLIDA_1740", "TITLED_AT_TIME", "Malim Soetan en Radja Nangsatti (huurders der Sillidale mijnen)", "Sillida (Salido) / Padang", "1740", [ev("8539", "0268", 33, 35)],
      "Penyewa tambang Sillida bersama Malim Soetan (pedagang pribumi yang tinggal di Padang; teks 8539_0268 L36-37 'den Eerstgem: die hier op Padang woonagtig is' merujuk ke Malim Soetan, bukan Radja Nangsatti; bandingkan 8535_0091-0092 dan GM X 96:33 'Ponghoulou van Kleijn Silida'); belum menyetor emas ke gudang VOC. " + NI, "BANDAR_X", TLN),
    H("H:RADJA_NANGSATTI_SEGOENTOR_1707", "TITLED_AT_TIME", "radia nangsattij van segoentor", "Segoentor (Sigountor)", "1707", [ev("8500", "0624", 28, 30)],
      "Hadir di Troussang (Tarusan) bersama semua penghulu Bayang dan Radja Poeti dari Pauw, April 1707. Sigountor 1725 mungkin tempat sama, belum diverifikasi. " + NI, "OTHER", TLN),
    H("H:RADJA_NANGSATTI_AYER_BANGIS_1710", "TITLED_AT_TIME", "radja nang satti datou (regent tot aijerbangij)", "Ayer Bangis", "1710", [ev("8501", "0258", 21, 24)],
      "Satu dari regent Ayer Bangis yang disurati Padang 21 September 1710, bersama Datou Marajo Indo, Radja Phalouwang, Radja Barahiem. Bacaan mesin 'radja nang satti datou'. " + NI, "OTHER", TLN),
    H("H:DATOU_NANG_SATTIJ_TIGALAROS_1712", "TITLED_AT_TIME", "datou nang sattij van tigalaros", "Tigalaros (Sungai Pagu)", "1712", [ev("8503", "0266", 21, 28)],
      "Satu dari empat regent kepala Sungai Pagu yang hadir di Pulau Cingkuak, Mei 1712. Tigalaros belum diidentifikasi. " + NI, "SUNGAI_PAGU", TLN),
    H("H:RADJA_NANG_SATIJ_SIGOUNTOR_1725", "TITLED_AT_TIME", "den outste van sigountor gen: radja nang satij", "Sigountor", "1725", [ev("8515", "0214", 24, 26)],
      "Kepala (tertua) Sigountor yang disurati opsir tambang, Oktober 1725 (tahun dari urutan halaman). " + NI, "OTHER", TLN),
    H("H:RADJA_NANG_VOETIJ_1716_1720", "NAMED_UNBOUND", "radja nang voettij / nangvoeti (panghoeloe)", "Padang", "1716", [ev("8505", "0020", 2, 5), ev("8509", "0045", 19, 22), ev("8509", "0051", 32, 35)],
      "Penghulu (1716 menikah dengan putri saudara Radja Parampoan; dinilai musuh pihak lain; 1720 dicopot ('afsetting'), dua pretendent diajukan). Glosa peneliti 13 Des 2026 (hipotesis): Nang Voetij = Nangsatti; tidak dimasukkan ke garis Nangsatti dan tidak ditautkan. Satu versi VOC menyebut ia dipecat karena beberapa kali membuat kekacauan.", "PADANG"),
    H("H:ISTRI_NANG_VOETIJ_1716", "UNNAMED_RELATIVE", "de broeders dogter van radja parampouan", "Padang", "1716", [ev("8505", "0020", 3, 4)],
      "Istri Radja Nang Voetij, putri saudara Radja Parampoan (tanpa nama; Parampoan yang mana belum ditentukan)."),
]

KIN = [
    K("K:ACHMETCHIA_1707_ANAK_SULTAN_MUHAMETCHIA", "H:SULTAN_MUHAMETCHIA_WAFAT_1706", "H:RADJA_ACHMETCHIA_INDRAPURA_1707", "PARENT_CHILD", "soons",
      ev("8499", "0283", 3, 4, "soons van den overleden ouden sulthan muhametchia"), "HIGH", "Kutipan Gesaghebber tentang Radja Achmetchia; ibu tidak dinyatakan."),
    K("K:PASSISIR_1707_IBU_PARAMPOAN", "H:RADJA_PARAMPOAN_A_INDRAPURA_1707", "H:RADJA_PASSISIR_INDRAPURA_1706_1707", "PARENT_CHILD", "moeder",
      ev("8499", "0279", 4, 4, "zijne moeder radja parompoan"), "MEDIUM", "Teks: 'moeder en moeder suster van radja passisier' = dua Radja Parampoan (0282, 0256); penetapan A = ibu adalah bacaan dari urutan; bacaan mesin."),
    K("K:PASSISIR_1707_BIBI_PARAMPOAN", "H:RADJA_PARAMPOAN_B_INDRAPURA_1707", "H:RADJA_PASSISIR_INDRAPURA_1706_1707", "OTHER", "moeder suster",
      ev("8499", "0282", 34, 35, "moeder en moeder suster van radja passisier"), "MEDIUM", "'moeder suster' = saudari ibu; bukan UNCLE_NEPHEW; bacaan mesin."),
    K("K:NANGSATTI_1671_SAUDARA_SIRI_NARRA", "H:SIRI_NARRA_PANGLIMA_ZILLIDA_1671", "H:RADJA_NANGSATTI_MORO_TAMBANG_1671", "SIBLING", "broeder",
      ev("8514", "0100", 19, 20, "Radja Nangsatti, broeder van Siri Narra"), "MEDIUM", "Laporan VOC retrospektif (27 September 1724, 8514_0107) tentang peristiwa 1670/71; saudara kandung atau satu garis tidak dinyatakan."),
    K("K:NANG_VOETIJ_1716_ISTRI", "H:RADJA_NANG_VOETIJ_1716_1720", "H:ISTRI_NANG_VOETIJ_1716", "MARRIAGE_ALLIANCE", "getrouwt",
      ev("8505", "0020", 3, 4, "getrouwt is aande broeders dogter van radja parampouan"), "MEDIUM", "Teks menyebut Radja Nang Voettij; istri adalah putri saudara Radja Parampoan; bacaan mesin."),
]

TL_NEW = {"title_line_id": TLN, "label": "Radja Nangsatti (Moro Tambang / Sillida)", "layer": "LOCAL_GELAR", "holder_model": "UNKNOWN_SUCCESSIVE_HOLDERS",
          "individual_identity_claimed": False, "source_forms": ["Radja Nangsatti", "Radja Nangsattij", "radja nang satti", "radja nangsatte", "Radja Nang Sati"],
          "note": (f"{MARK} Menurut laporan VOC retrospektif (8514_0101): Nangsatti nama regent pertama negeri tambang Moro Tambang (dilantik 1670/71), "
                   "kemudian dipakai sebagai nama jabatan bagi setiap kepala/regent berikutnya. Atestasi: 1671 (retrospektif), 1707 (Segoentor), 1710 (Ayer Bangis), 1712 (Tigalaros), 1725 (Sigountor), 1728 (meninggal), 1733 (Priaman), 1740. "
                   "Pemegang berganti; bukan satu individu."),
          "researcher_gloss": {"date": "2026-12-16", "status": "HYPOTHESIS_RESEARCHER",
                               "gloss": "Radja Nang Voetij (1716-1720, Padang) kemungkinan Radja Nangsatti (pembacaan HTR berbeda untuk nama yang sama). Hipotesis peneliti, belum diuji; keduanya tidak ditautkan. Peneliti 13 & 16 Des 2026 (hipotesis): gelar Nan Sati tidak tunggal dan ditemukan di setiap tempat (Sirukam/Kubuang Tigo Baleh, Moro Tambang/Salido, Segoentor/Siguntur, Lubuk Alung, Padang, Ayer Bangis, Tigalaros/Sungai Pagu, Priaman, Palangai/Sungai Tunu, Bayang, Sungai Tarab); Raja Nan Sati Moro Tambang = saudara tiri Siri Nara/Sinaro. Menurut Westenenk (docs/westenenk_nagari.md L74-102, L1808-1965), galar adalah pusako tetap per kaum yang diwariskan matrilineal ('patah tomboeah, hilang baganti') dan menyebar/bercabang lewat migrasi darek ke rantau ('mantjantjang malatih, manambang manaroeko', 'gadang manjoesoeai' / 'djaoeah mantjari hindoe, ampieng mantjari soekoe', serta 'gadang manjimpang'); karena itu penautan hanya dilakukan dalam satu lokasi/nagari, bukan lintas tempat."}}


def apply_seed(raw):
    seed = json.loads(raw)
    seed["title_lines"] = [t for t in seed["title_lines"] if t["title_line_id"] != TLN] + [dict(TL_NEW)]
    seed["title_lines"].sort(key=lambda t: t["title_line_id"])
    mine = {h["holder_id"] for h in HOLDERS}
    clash = {h["holder_id"] for h in seed["holders"] if h["holder_id"] in mine and MARK not in (h.get("note") or "")}
    assert not clash, clash
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine] + [dict(h) for h in HOLDERS]
    seed["holders"].sort(key=lambda h: h["holder_id"])
    kids = {k["edge_id"] for k in KIN}
    seed["kin_edges"] = [k for k in seed["kin_edges"] if k["edge_id"] not in kids] + [dict(k) for k in KIN]
    seed["kin_edges"].sort(key=lambda k: k["edge_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply_seed(raw)
    errs = S.validate(json.loads(out))
    assert not errs, errs[:6]
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    d = json.loads(out)
    print("holders:", len(d["holders"]), "| kin:", len(d["kin_edges"]), "| links:", len(d["holder_links"]), "| title_lines:", len(d["title_lines"]))
