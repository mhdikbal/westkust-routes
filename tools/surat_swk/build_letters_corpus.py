#!/usr/bin/env python3
"""Pembangun Korpus Surat Penguasa Lokal Terpadu (`Darek × Rantau × Pasisia`, 1615–1758).

Menggabungkan tanpa mengubah `letter_corpus_b6.json` (kontrak 13/230/340 tetap beku):
- 13 surat kanonik Pasisia dari Batch 6 (`frontend/map_app/data/letter_corpus_b6.json`)
- 14 surat/korespondensi kunci dari Darek (1667–1743)
- 9 surat/utusan kunci dari Rantau Timur & Selatan (1641–1758)
- 7 surat kunci Pasisia di luar Batch 6 (1615 & 1673–1757)
Total: 43 surat kanonik terverifikasi.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B6_PATH = ROOT / "frontend/map_app/data/letter_corpus_b6.json"
OUT_CSV = ROOT / "data/research/surat_swk/swk_letters_corpus.csv"

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)

HEADERS = [
    "letter_id",
    "batch_origin",
    "zone",
    "year",
    "date_label",
    "sender_label",
    "sender_place_id",
    "recipient_label",
    "recipient_place_id",
    "direction",
    "language_of_record",
    "source_layer",
    "source_citation",
    "na_scan_url",
    "verbatim_text_orig",
    "summary_id",
    "seal_authenticity_note",
    "epistemic_note",
    "document_type",
]


def extract_md_snippet(rel_path: str, start_line: int, end_line: int, max_chars: int = 420) -> str:
    """Ambil kutipan teks arsip primer dari berkas Markdown Dagh-Register / Corpus Diplomaticum."""
    p = ROOT / rel_path
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    chunk = lines[max(0, start_line - 1) : min(len(lines), end_line)]
    cleaned = []
    for ln in chunk:
        s = re.sub(r"\|\s*-{2,}\s*", " ", ln)
        s = s.replace("|", " ")
        s = re.sub(r"\s+", " ", s).strip()
        if s and not re.fullmatch(r"[-:\s]+", s):
            cleaned.append(s)
    text = " ".join(cleaned)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        text = text[: max_chars - 3].rsplit(" ", 1)[0] + "..."
    return text


DAGHREGISTER_SPECS = [
    ("DR-1636-01", "PASISIA", 1636, "1636", "Orang Panglima Indrapura", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1636.md", 18694, 18725, "Terjemahan surat Melayu Panglima Indrapura kepada Gubernur Jenderal di Batavia mengenai hubungan niaga pesisir."),
    ("DR-1636-02", "PASISIA", 1636, "1636", "Para Pembesar Pariaman", "PL-PARIAMAN", "Gouverneur Generaal Antonio van Diemen", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1636.md", 22542, 22575, "Terjemahan surat para pembesar Pariaman kepada Gubernur Jenderal Van Diemen yang melaporkan keluhan terhadap pedagang VOC Barij."),
    ("DR-1640-01", "RANTAU", 1640, "1640", "Raja Tua Inderagiri (Oude Coninck van Andragirj)", "PL-INDERAGIRI", "Kapitein & Kompeni di Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1640-1641.md", 14230, 14265, "Terjemahan surat Melayu Raja Tua Inderagiri mengenai pengiriman utusan dan hubungan dagang Kompeni."),
    ("DR-1640-02", "RANTAU", 1640, "1640", "Coninck der Manicabersen in Andragirj", "PL-INDERAGIRI", "Kompeni di Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1640-1641.md", 15386, 15420, "Terjemahan surat penguasa Minangkabau di Inderagiri kepada VOC tentang lalu lintas orang dan niaga pedalaman-rantau."),
    ("DR-1641-02", "RANTAU", 1641, "1641", "Pangeran Anum Jambi", "PL-JAMBI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1640-1641.md", 25672, 25709, "Terjemahan surat Melayu Pangeran Anum Jambi kepada Gubernur Jenderal mengenai persahabatan dan niaga lada."),
    ("DR-1641-03", "RANTAU", 1641, "1641", "Ratu Mas (Oude Coninginne van Jamby)", "PL-JAMBI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1640-1641.md", 25710, 25740, "Terjemahan surat Ratu Mas Jambi kepada Gubernur Jenderal di Batavia mengenai pengiriman bingkisan dan niaga."),
    ("DR-1647-01", "PASISIA", 1647, "1647", "Radja Magsorssa (Raja Indrapura)", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1647-1648.md", 1474, 1510, "Terjemahan surat Radja Magsorssa dari Indrapura kepada Gubernur Jenderal di Batavia tentang niaga lada dan persahabatan."),
    ("DR-1648-01", "PASISIA", 1648, "1648", "Orang Kaya Maradia Deessa (Panglima Pariaman)", "PL-PARIAMAN", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1647-1648.md", 2744, 2785, "Terjemahan surat Panglima Pariaman Orang Kaya Maradia Deessa kepada Gubernur Jenderal di Batavia mengenai izin niaga."),
    ("DR-1656-01", "RANTAU", 1656, "1656", "Pangeran Jambi", "PL-JAMBI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1656-57.md", 9879, 9915, "Terjemahan surat Melayu Pangeran Jambi kepada Gubernur Jenderal mengenai kapal, lada, dan kesepakatan dagang."),
    ("DR-1661-03", "PASISIA", 1661, "1661", "Panglima dan Para Pembesar Padang", "PL-PADANG", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR166.md", 1227, 1265, "Terjemahan surat Melayu Panglima dan para pembesar Padang kepada Gubernur Jenderal mengenai niaga pesisir dan perlindungan."),
    ("DR-1663-06", "RANTAU", 1663, "1663", "Pangeran Adipati Anum Jambi", "PL-JAMBI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1663.md", 11077, 11115, "Terjemahan surat Pangeran Adipati Anum Jambi kepada Gubernur Jenderal mengenai pengiriman utusan dan dagang."),
    ("DR-1664-02", "PASISIA", 1664, "1664", "Para Panglima Pantai Barat (Westkust)", "PL-PADANG", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1664.md", 3610, 3655, "Terjemahan surat para panglima Pantai Barat yang diserahkan oleh juru tulis (juredatche) kepada Batavia."),
    ("DR-1665-01", "RANTAU", 1665, "1665", "Raja Inderagiri", "PL-INDERAGIRI", "Gouverneur Generaal ende Raeden van India", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1665.md", 522, 565, "Terjemahan surat Melayu Raja Inderagiri kepada Gubernur Jenderal mengenai peneguhan persahabatan dan dagang."),
    ("DR-1668-01", "DAREK", 1668, "18-19 Mar 1668", "Siry Sulthan Agmettha (Coninck van Maningcabo)", "PL-PAGARUYUNG", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "DAREK_TO_VOC", "docs/DR/DR1668-1669.md", 14174, 14203, "Terjemahan surat Raja Minangkabau Sultan Agmettha dari garis Sultan Iskandar mengenai otoritas alam Minangkabau dan hubungan dengan Kompeni."),
    ("DR-1668-02", "PASISIA", 1668, "19 Mar 1668", "Strandt Heeren (Sultan Indrapura, 20 Raetsheeren, Padang, Painan, Salido)", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1668-1669.md", 14204, 14250, "Terjemahan surat kolektif para penguasa pesisir (Strandt Heeren) mengenai posisi mereka terhadap Kompeni."),
    ("DR-1672-01", "PASISIA", 1672, "3 Nov 1672", "Sultan Mohammatsa, Radja Zeleman, Radja Mansorsa & Pembesar Pantai Barat", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1672.md", 15638, 15685, "Terjemahan surat para pembesar Indrapura dan Pantai Barat kepada Batavia mengenai situasi politik dan dagang."),
    ("DR-1673-L01", "PASISIA", 1673, "20 Jun 1673", "Sultan Mahometsia, Radja Seleman, Radja Malafarcha (Surat Ke-1)", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1673.md", 7995, 8064, "Terjemahan surat pertama Indrapura tentang awal kedatangan kapal Belanda, persekutuan lama, dan tekanan Aceh di pesisir."),
    ("DR-1673-L02", "PASISIA", 1673, "20 Jun 1673", "Para Pembesar Indrapura (Surat Ke-2)", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1673.md", 8066, 8120, "Terjemahan surat kedua Indrapura mengenai sejarah hubungan pesisir, utusan ke Tiku, dan tuntutan Aceh."),
    ("DR-1673-L03", "PASISIA", 1673, "20 Jun 1673", "Para Pembesar Indrapura (Surat Ke-3)", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/DR/DR1673.md", 8238, 8290, "Terjemahan surat ketiga Indrapura yang menyampaikan keberatan atas perintah Radja Bezaer."),
    ("DR-1678-01", "RANTAU", 1678, "1678", "Paducca Siry Sulthan van Andragiri", "PL-INDERAGIRI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1678.md", 39935, 39965, "Terjemahan surat Paduka Seri Sultan Inderagiri kepada Gubernur Jenderal mengenai persahabatan dan niaga sungai."),
    ("DR-1679-01", "RANTAU", 1679, "1679", "Oude Conink & Jandepertuan Moeda van Andragiry", "PL-INDERAGIRI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/DR/DR1679.md", 20659, 20755, "Terjemahan dua surat dari Raja Tua dan Yang Dipertuan Muda Inderagiri kepada Gubernur Jenderal tentang pembaharuan hubungan dagang."),
]

CD_CONTRACT_SPECS = [
    ("CD2-CCXLI", "PASISIA", 1660, "8 Agu 1660", "Utusan Painan, Salido, Indrapura, Tiku, Pariaman & Padang", "PL-PAINAN", "VOC Batavia (via Bantam)", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD2.md", 7905, 7945, "Kontrak awal Corpus Diplomaticum II nr. CCXLI (8 Agustus 1660) mengenai niaga Pantai Barat dengan Kompeni."),
    ("CD2-CCXLII", "PASISIA", 1660, "16 Agu 1660", "Penguasa Pantai Barat & Kompeni (konteks Aceh)", "PL-PAINAN", "VOC Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD2.md", 7999, 8040, "Perjanjian Corpus Diplomaticum II nr. CCXLII (16 Agustus 1660) terkait pengaturan niaga Pantai Barat dan Aceh."),
    ("CD2-CCLXXV", "PASISIA", 1663, "27 Jul 1663", "Para Raja dan Pembesar Painan, Indrapura, Salido, Padang & Tiku", "PL-PAINAN", "VOC Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD2.md", 11782, 11830, "Traktat Painan Corpus Diplomaticum II nr. CCLXXV (27 Juli 1663): monopoli lada/emas dan perlindungan VOC atas pesisir."),
    ("CD2-CCXC", "RANTAU", 1664, "28 Okt 1664", "Penguasa Inderagiri", "PL-INDERAGIRI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD2.md", 13447, 13490, "Kontrak dagang Inderagiri CD II nr. CCXC (28 Oktober 1664) mengenai perdagangan lada dan emas di Sungai Inderagiri."),
    ("CD2-CCCXVI", "PASISIA", 1667, "25 Jul 1667", "Penguasa Salido dan Pesisir", "PL-TAMBANG_SALIDO", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD2.md", 16824, 16868, "Kontrak tambang emas Salido CD II nr. CCCXVI (25 Juli 1667) mengenai konsesi tambang dan penunjukan opperhoofd Padang."),
    ("CD2-CCCXIX", "PASISIA", 1668, "29 Apr 1668", "Penguasa Baros dan Pesisir Utara", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD2.md", 17462, 17505, "Perjanjian CD II nr. CCCXIX (29 April 1668) mengenai batas pengaruh Aceh di pesisir barat laut dan niaga kapur barus."),
    ("CD2-CCCXXV", "RANTAU", 1668, "1668", "Para Penghulu Kerinci (Korintie)", "PL-KERINCI", "Pos Manjuto / Kompeni", "PL-MANJUTO", "RANTAU_TO_VOC", "docs/cd/CD2.md", 18624, 18665, "Kesepakatan CD II nr. CCCXXV (1668) dengan pihak Kerinci tentang pengiriman emas ke Manjuto."),
    ("CD2-CCCXXX", "PASISIA", 1671, "1 Agu 1671", "Para Pembesar Pariaman", "PL-PARIAMAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD2.md", 19795, 19840, "Kontrak Pariaman CD II nr. CCCXXX (1 Agustus 1671) mengenai perdamaian, persahabatan, dan monopoli dagang."),
    ("CD2-CCCXXXVI", "PASISIA", 1672, "19 Mar 1672", "Utusan Singkil (Sinkol)", "PL-SINGKIL", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD2.md", 20980, 21020, "Perjanjian Singkil CD II nr. CCCXXXVI (19 Maret 1672) mengenai pengakuan aliansi dagang dengan Padang."),
    ("CD3-CCCLXV", "RANTAU", 1676, "11-14 Jan 1676", "Para Penghulu Melayu Cottarana, Cabon & Gitty (Siak)", "PL-SIAK_KUANTAN", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD3.md", 689, 735, "Kontrak Siak CD III nr. CCCLXV (Januari 1676) mengenai pengiriman timah dan hasil hulu ke Malaka."),
    ("CD3-CDXXI", "PASISIA", 1678, "22 Sep 1678", "Para Penghulu Pariaman", "PL-PARIAMAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 7417, 7460, "Pembaruan kontrak Pariaman CD III nr. CDXXI (22 September 1678) setelah kontrak 1671."),
    ("CD3-CDXXVI", "PASISIA", 1679, "18 Apr 1679", "Para Penghulu Bayang dan Salido", "PL-BAYANG", "Pos Salido / Kompeni", "PL-SALIDO", "PASISIA_TO_VOC", "docs/cd/CD3.md", 8113, 8155, "Perjanjian damai Bayang–Salido CD III nr. CDXXVI (18 April 1679) untuk mengakhiri perseteruan lokal."),
    ("CD3-CDXXXII", "PASISIA", 1679, "20 Nov 1679", "Penguasa Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 8999, 9045, "Kontrak Baros CD III nr. CDXXXII (20 November 1679) mengenai pengaturan niaga kapur barus dan kemenyan."),
    ("CD3-CDXXXIX", "DAREK", 1680, "29 Agu 1680", "Raja Koto Tangah, Pauh & Empat Bandhara Pedalaman (Raja Inderma)", "PL-KOTO_TANGAH", "Kompeni di Padang", "PL-PADANG", "DAREK_TO_VOC", "docs/cd/CD3.md", 10008, 10130, "Kontrak CD III nr. CDXXXIX (29 Agustus 1680) yang mengaitkan Koto Tangah–Pauh dengan empat bandhara pedalaman dan Raja Inderma."),
    ("CD3-CDXLVI", "PASISIA", 1681, "27 Feb 1681", "Para Pembesar Salido", "PL-TAMBANG_SALIDO", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 11660, 11705, "Akta batas tanah tambang emas Salido CD III nr. CDXLVI (27 Februari 1681) memperjelas konsesi 1667."),
    ("CD3-CDXLVII", "PASISIA", 1681, "10 Mar 1681", "Para Pembesar Painan", "PL-PAINAN", "Benteng Pulau Cingkuk (VOC)", "PL-PULAU_CINGKUK", "PASISIA_TO_VOC", "docs/cd/CD3.md", 11796, 11838, "Kontrak wilayah Painan–Pulau Cingkuk CD III nr. CDXLVII (10 Maret 1681) mengenai jalur pasokan dan keamanan pos."),
    ("CD3-CDLXX", "RANTAU", 1683, "29 Agu 1683", "Sultan dan Pembesar Inderagiri", "PL-INDERAGIRI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 14743, 14785, "Pembaruan kontrak Inderagiri CD III nr. CDLXX (29 Agustus 1683) pasca-insiden loji tahun 1679."),
    ("CD3-CDLXXV", "PASISIA", 1684, "20-21 Jun 1684", "Para Penghulu Tiku", "PL-TIKU", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 15871, 15915, "Kontrak Tiku CD III nr. CDLXXV (20–21 Juni 1684) pasca-perlawanan kelompok pro-Aceh tahun 1683."),
    ("CD3-CDXCVIII", "PASISIA", 1687, "9 Jun 1687", "Para Kepala Sapuluh Buah Bandar", "PL-BANDA_SAPULUAH", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 18923, 18968, "Kontrak pelepasan jalur pantai Sapuluh Buah Bandar CD III nr. CDXCVIII (9 Juni 1687) untuk membendung penetrasi EIC."),
    ("CD3-DXXXII", "PASISIA", 1690, "18 Okt 1690", "Radja d'Hoeloe & Radja d'Ilir Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 23540, 23585, "Kontrak dwitunggal Baros CD III nr. DXXXII (18 Oktober 1690) antara Radja d'Hoeloe, Radja d'Ilir, dan Kompeni."),
    ("CD4-DXLV", "PASISIA", 1693, "22 Jan 1693", "Para Penghulu Air Bangis", "PL-AIR_BANGIS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 1054, 1095, "Kontrak Air Bangis CD IV nr. DXLV (22 Januari 1693) setelah ketegangan pesisir utara tahun 1692."),
    ("CD4-DLXII", "PASISIA", 1694, "12 Mar-5 Apr 1694", "Para Pembesar Baros & Pedalaman", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 3579, 3625, "Kontrak Baros CD IV nr. DLXII (Maret–April 1694) terkait sengketa antara Radja d'Hoeloe dan Radja d'Ilir."),
    ("CD4-DXCVII", "PASISIA", 1698, "19 Jun 1698", "Landraad Padang & Gezaghebber Cornelis Beerningh", "PL-PADANG", "VOC Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD4.md", 6228, 6275, "Ketetapan Landraad Padang CD IV nr. DXCVII (19 Juni 1698) mengenai tata pemerintahan dan hukum adat pesisir."),
    ("CD4-DCCXV", "DAREK", 1716, "21 Mar 1716", "Sultan Minangkabau Radja Gagar Alam & Pembesar Pesisir", "PL-PAGARUYUNG", "Kompeni di Padang", "PL-PADANG", "DAREK_TO_VOC", "docs/cd/CD4.md", 21377, 21425, "Perjanjian CD IV nr. DCCXV (21 Maret 1716) pasca-perselisihan sejak 1713 antara VOC dan Sultan Radja Gagar Alam."),
    ("CD4-DCCXVI", "PASISIA", 1716, "Mar 1716", "Penguasa Indrapura", "PL-INDRAPURA", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 21607, 21655, "Kontrak pembaruan Indrapura CD IV nr. DCCXVI (Maret 1716) merujuk perjanjian awal 1660 dan 1663."),
    ("CD5-DCCLIV", "DAREK", 1727, "11 Mar 1727", "Para Kepala XIII Koto & XX Koto", "PL-XIII_KOTO", "Kompeni di Padang", "PL-PADANG", "DAREK_TO_VOC", "docs/cd/CD5.md", 1047, 1095, "Perjanjian konfederasi XIII Koto dan XX Koto CD V nr. DCCLIV (11 Maret 1727) mengenai keamanan jalur dagang ke pesisir."),
    ("CD5-DCCLXXX", "PASISIA", 1731, "22 Mar 1731", "Penduduk Pasaribu & Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD5.md", 4685, 4730, "Perjanjian damai Pasaribu–Baros CD V nr. DCCLXXX (22 Maret 1731) mengenai sengketa antara wilayah bukit dan pelabuhan Baros."),
    ("CD5-DCCCLXX", "RANTAU", 1743, "13 Feb 1743", "Sultan Astra Ingalaga & Penerus Takhta Jambi", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD5.md", 15577, 15620, "Akta suksesi dan pembaruan kontrak Jambi CD V nr. DCCCLXX (13 Februari 1743)."),
    ("CD6-CMLXI", "PASISIA", 1755, "2 Feb 1755", "3 Kepala & 12 Regent Bayang", "PL-BAYANG", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 1828, 1864, "Kontrak dan pasal-pasal baru Bayang CD VI nr. CMLXI (2 Februari 1755) bersama Kompeni di Padang."),
    ("CD6-CMLXIII", "PASISIA", 1755, "5 Feb 1755", "Raja Salido & 8 Penghulu", "PL-SALIDO", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 1886, 1930, "Kontrak Raja Salido dan delapan penghulu CD VI nr. CMLXIII (5 Februari 1755) mengenai niaga dan kewajiban adat."),
    ("CD6-CMLXVIII", "PASISIA", 1755, "9-14 Feb 1755", "Para Kepala Sapuluh Buah Bandar", "PL-BANDA_SAPULUAH", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 2119, 2165, "Pembaruan kontrak Sapuluh Buah Bandar CD VI nr. CMLXVIII (9–14 Februari 1755) merujuk kontrak 1687."),
    ("CD6-CMLXX", "PASISIA", 1755, "15 Feb 1755", "Sulthaan Mamet-chia, Manca-boemie & 20 Menteri Indrapura", "PL-INDRAPURA", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 2527, 2570, "Kontrak Indrapura CD VI nr. CMLXX (15 Februari 1755) bersama Sultan, Mangkubumi, dan Dewan Dua Puluh Menteri."),
    ("CD6-CMLXXIII", "PASISIA", 1755, "31 Mar 1755", "Para Penghulu Koto Tangah", "PL-KOTO_TANGAH", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 2719, 2760, "Kontrak dan pasal-pasal Koto Tangah CD VI nr. CMLXXIII (31 Maret 1755) mengenai tata niaga dengan Padang."),
    ("CD6-MXXXI", "PASISIA", 1760, "6 Okt 1760", "Dua Penghulu Natal (dengan surat kuasa)", "PL-NATAL", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 9177, 9220, "Perjanjian Natal CD VI nr. MXXXI (6 Oktober 1760) berdasarkan surat kuasa tertulis para penghulu Natal."),
    ("CD6-MXXXVII", "DAREK", 1763, "5 Jun 1763", "Para Penghulu XIII Koto & Pesisir", "PL-XIII_KOTO", "Kompeni di Padang", "PL-PADANG", "DAREK_TO_VOC", "docs/cd/CD6.md", 9875, 9920, "Perjanjian rekonsiliasi XIII Koto dan penduduk pesisir CD VI nr. MXXXVII (5 Juni 1763)."),
    ("CD6-MLVI", "PASISIA", 1767, "19 Jul 1767", "Para Kepala Pasaman", "PL-PASAMAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 12386, 12430, "Kontrak Pasaman CD VI nr. MLVI (19 Juli 1767) mengenai pengaturan muara Sungai Pasaman dan niaga lada."),
    ("CD6-MXCIX", "PASISIA", 1775, "23 Jan 1775", "Para Penghulu Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 16506, 16550, "Kontrak akhir Baros CD VI nr. MXCIX (23 Januari 1775) mengenai kelanjutan loji Kompeni di Baros."),
    # --- PAKET 1A: Pantai Timur & Poros Malaka–Siak–Johor–Naning–Rembau–Jambi–Palembang (41 kontrak CD3–CD6) ---
    ("CD3-CDXII", "RANTAU", 1678, "20 Apr-3 Jul 1678", "Sultan Ratu Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 6377, 6425, "Kontrak Palembang CD III nr. CDXII (1678) mengenai pembaruan perjanjian lada dan timah."),
    ("CD3-CDL", "RANTAU", 1681, "19 Mei 1681", "Sultan dan Para Pangeran Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 12120, 12165, "Kontrak Palembang CD III nr. CDL (19 Mei 1681) hasil perundingan utusan di Batavia."),
    ("CD3-CDLI", "RANTAU", 1681, "Mei 1681", "Para Pangeran Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 12259, 12305, "Ratifikasi kontrak Palembang CD III nr. CDLI (Mei 1681) mengenai niaga lada."),
    ("CD3-CDLII", "RANTAU", 1681, "24 Mei 1681", "Sultan Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 12347, 12395, "Pasal tambahan kontrak Palembang CD III nr. CDLII (24 Mei 1681)."),
    ("CD3-CDLIV", "RANTAU", 1681, "Agu-Sep 1681", "Sultan Palembang & Pangeran Jambi", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 12478, 12525, "Perjanjian Palembang–Jambi CD III nr. CDLIV (Agustus–September 1681) dengan mediasi Kompeni."),
    ("CD3-CDLV", "RANTAU", 1681, "20 Agu 1681", "Sultan Jambi", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 12722, 12765, "Pembaruan kontrak Jambi CD III nr. CDLV (20 Agustus 1681) oleh Komisaris Tack merujuk kontrak 1643."),
    ("CD3-CDLVII", "RANTAU", 1681, "15 Sep 1681", "Sultan Ratu Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 12895, 12940, "Amandemen kontrak Palembang CD III nr. CDLVII (15 September 1681)."),
    ("CD3-CDLXVIII", "RANTAU", 1683, "12 Jul 1683", "Sultan Muda Jambi", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 14453, 14495, "Kontrak Jambi CD III nr. CDLXVIII (12 Juli 1683) mengenai pertahanan terhadap Palembang dan niaga lada."),
    ("CD3-CDLXIX", "RANTAU", 1683, "11 Agu 1683", "Sultan Jambi", "PL-JAMBI", "Komisaris Willem Hartsinck (VOC)", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 14576, 14620, "Perjanjian Jambi CD III nr. CDLXIX (11 Agustus 1683) bersama Komisaris Willem Hartsinck."),
    ("CD3-CDLXXI", "RANTAU", 1683, "7-10 Sep 1683", "Penguasa Jambi & Palembang", "PL-JAMBI", "Komisaris Willem Hartsinck (VOC)", "PL-PALEMBANG", "RANTAU_TO_VOC", "docs/cd/CD3.md", 14808, 14855, "Mediasi perdamaian Jambi–Palembang CD III nr. CDLXXI (7–10 September 1683)."),
    ("CD3-CDLXXXI", "RANTAU", 1685, "6 Apr 1685", "Penguasa Johor & Siak", "PL-SIAK_KUANTAN", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD3.md", 16903, 16950, "Kontrak Malaka–Johor–Siak CD III nr. CDLXXXI (6 April 1685) mengenai pelayaran dan niaga di Sungai Siak."),
    ("CD3-DXVII", "RANTAU", 1689, "9 Apr 1689", "Penguasa Johor & Siak", "PL-JOHOR_RIAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD3.md", 21733, 21780, "Pembaruan kontrak Malaka–Johor–Siak CD III nr. DXVII (9 April 1689)."),
    ("CD3-DXXXV", "RANTAU", 1691, "15-19 Jan 1691", "Sultan Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD3.md", 24057, 24100, "Perjanjian Palembang CD III nr. DXXXV (15–19 Januari 1691) mengenai penyerahan lada dan timah."),
    ("CD4-DCLXXVI", "RANTAU", 1709, "12 Nov 1709", "Sultan Jambi", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD4.md", 15012, 15060, "Kontrak Jambi CD IV nr. DCLXXVI (12 November 1709) di tengah konflik internal keluarga kesultanan Jambi."),
    ("CD4-DCLXXXIX", "RANTAU", 1711, "10 Sep 1711", "Sultan Pringgabaya (Jambi)", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD4.md", 17298, 17345, "Kontrak Jambi CD IV nr. DCLXXXIX (10 September 1711) dengan Sultan Pringgabaya."),
    ("CD4-DCCVII", "RANTAU", 1713, "19 Agu 1713", "Kesultanan Johor", "PL-JOHOR_RIAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD4.md", 19750, 19795, "Pembaruan kontrak Johor CD IV nr. DCCVII (19 Agustus 1713) merujuk perjanjian 1689."),
    ("CD4-DCCXXXV", "RANTAU", 1719, "Des 1719", "Sultan Astra Ingalaga (Jambi)", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD4.md", 23441, 23485, "Kontrak suksesi Jambi CD IV nr. DCCXXXV (Desember 1719) setelah wafatnya Sultan Kiahi Gedeh."),
    ("CD5-DCCCXCIV", "RANTAU", 1746, "24 Mei 1746", "Utusan Naning (Rantau Semenanjung)", "PL-NANING_REMBAU", "Gubernur & Dewan Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD5.md", 18989, 19035, "Perjanjian Malaka–Naning CD V nr. DCCCXCIV (24 Mei 1746) mengenai pengakuan adat penghulu Naning dan upeti."),
    ("CD6-CMLVII", "RANTAU", 1754, "3 Nov 1754", "Penguasa Johor & Siak", "PL-SIAK_KUANTAN", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 1424, 1470, "Kontrak Malaka–Johor–Siak CD VI nr. CMLVII (3 November 1754) di tengah tekanan Bugis di Selat Malaka."),
    ("CD6-CMLXXVI", "RANTAU", 1755, "10 Sep 1755", "Sultan Palembang", "PL-PALEMBANG", "Komisaris Paravicini / VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD6.md", 2945, 2990, "Kontrak Palembang CD VI nr. CMLXXVI (10 September 1755) yang dirundingkan oleh Komisaris Paravicini."),
    ("CD6-CMXCIII", "RANTAU", 1756, "19 Jan 1756", "Penguasa Johor & Siak", "PL-SIAK_KUANTAN", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 3643, 3690, "Pasal tambahan kontrak Malaka–Johor–Siak CD VI nr. CMXCIII (19 Januari 1756)."),
    ("CD6-CMXCVI", "RANTAU", 1756, "1 Jun 1756", "Raja Jambi", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD6.md", 3991, 4035, "Perjanjian Jambi CD VI nr. CMXCVI (1 Juni 1756) pasca-ketegangan dengan residen Belanda."),
    ("CD6-MVIII", "RANTAU", 1757, "12 Des 1757", "Penguasa Johor", "PL-JOHOR_RIAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 6633, 6675, "Kontrak Malaka–Johor CD VI nr. MVIII (12 Desember 1757)."),
    ("CD6-MIX", "RANTAU", 1758, "1 Jan 1758", "Sultan & Penghulu Linggi–Rembau", "PL-NANING_REMBAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 6686, 6730, "Perjanjian Malaka–Linggi–Rembau CD VI nr. MIX (1 Januari 1758) setelah penguasaan kembali Linggi."),
    ("CD6-MXIII", "RANTAU", 1758, "1 Okt 1758", "Penguasa Inderagiri", "PL-INDERAGIRI", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 7050, 7095, "Kontrak Malaka–Inderagiri CD VI nr. MXIII (1 Oktober 1758) terkait pembukaan kembali pos Inderagiri."),
    ("CD6-MXXIII", "RANTAU", 1759, "11 Nov 1759", "Penghulu & Pembesar Rembau", "PL-NANING_REMBAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 8075, 8120, "Kontrak Malaka–Rembau CD VI nr. MXXIII (11 November 1759) mengenai tata hubungan dengan komunitas Minangkabau di Rembau."),
    ("CD6-MXXVII", "RANTAU", 1760, "14 Apr 1760", "Penghulu Naning", "PL-NANING_REMBAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 8724, 8768, "Pembaruan kontrak Malaka–Naning CD VI nr. MXXVII (14 April 1760)."),
    ("CD6-MXXXII", "RANTAU", 1761, "16 Jan 1761", "Radja Mohamad (Siak)", "PL-BENGKALIS_KAMPAR", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 9358, 9405, "Kontrak Malaka–Siak CD VI nr. MXXXII (16 Januari 1761) bersama Radja Mohamad di koridor Siak–Bengkalis."),
    ("CD6-MXXXV", "RANTAU", 1763, "12 Mar 1763", "Mohammad Ali (Putra Mahkota Siak)", "PL-SIAK_KUANTAN", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 9602, 9648, "Sumpah dan perjanjian Putra Mahkota Siak Mohammad Ali CD VI nr. MXXXV (12 Maret 1763)."),
    ("CD6-MXXXVI", "RANTAU", 1763, "26 Mei-15 Jun 1763", "Sultan Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD6.md", 9658, 9705, "Pembaruan kontrak Palembang CD VI nr. MXXXVI (Mei–Juni 1763) mengenai timah Bangka dan lada."),
    ("CD6-MXXXVIII", "RANTAU", 1763, "16 Okt 1763", "Sultan Jambi", "PL-JAMBI", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD6.md", 10060, 10105, "Kontrak baru Jambi CD VI nr. MXXXVIII (16 Oktober 1763)."),
    ("CD6-MXLIV", "RANTAU", 1764, "20 Nov 1764", "Penghulu Rembau", "PL-NANING_REMBAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 10606, 10648, "Perjanjian ekstradisi Malaka–Rembau CD VI nr. MXLIV (20 November 1764)."),
    ("CD6-MC-PLM", "RANTAU", 1775, "25 Des 1775", "Sultan Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD6.md", 16546, 16590, "Kontrak Palembang CD VI nr. MC (25 Desember 1775) mengenai tunggakan dan penyerahan lada serta timah."),
    ("CD6-MCV", "RANTAU", 1776, "25 Des 1776", "Sultan Najamuddin (Palembang)", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD6.md", 16940, 16985, "Kontrak Palembang CD VI nr. MCV (25 Desember 1776) dengan Sultan Najamuddin."),
    ("CD6-MCXIII", "RANTAU", 1779, "11 Agu 1779", "Penghulu Rembau", "PL-NANING_REMBAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 17761, 17805, "Perjanjian Malaka–Rembau CD VI nr. MCXIII (11 Agustus 1779) terkait pergantian penghulu Rembau."),
    ("CD6-MCXLVII", "RANTAU", 1782, "1 Agu 1782", "Habib Umar Asagaf & Kesultanan Siak", "PL-BENGKALIS_KAMPAR", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 21257, 21300, "Perjanjian Malaka–Siak CD VI nr. MCXLVII (1 Agustus 1782)."),
    ("CD6-MCLVI", "RANTAU", 1784, "1 Nov 1784", "Kesultanan Johor–Riau", "PL-JOHOR_RIAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 22968, 23015, "Traktat Malaka–Johor CD VI nr. MCLVI (1 November 1784) setelah pengusiran kekuatan Bugis dari Riau."),
    ("CD6-MCLVII", "RANTAU", 1784, "10 Nov 1784", "Kesultanan Johor–Riau", "PL-JOHOR_RIAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 23054, 23100, "Kontrak lanjutan Malaka–Johor CD VI nr. MCLVII (10 November 1784)."),
    ("CD6-MCLVIII", "RANTAU", 1785, "19 Feb 1785", "Penghulu & Raja Rembau", "PL-NANING_REMBAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 23397, 23440, "Perjanjian Malaka–Rembau CD VI nr. MCLVIII (19 Februari 1785) mengenai pengangkatan raja Rembau."),
    ("CD6-MCLXV", "RANTAU", 1787, "7 Feb 1787", "Kesultanan Johor–Riau–Pahang", "PL-JOHOR_RIAU", "Kompeni di Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "docs/cd/CD6.md", 24218, 24265, "Kontrak Malaka–Johor–Pahang CD VI nr. MCLXV (7 Februari 1787)."),
    ("CD6-MCLXXXII", "RANTAU", 1791, "31 Agu 1791", "Sultan Palembang", "PL-PALEMBANG", "VOC Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "docs/cd/CD6.md", 27345, 27390, "Kontrak Palembang CD VI nr. MCLXXXII (31 Agustus 1791) mengenai perdagangan timah dan lada."),
    # --- PAKET 2A: Sisa Kontrak Sumatra's Westkust & Pulau Nias (34 kontrak CD3–CD6) ---
    ("CD3-CDXLII", "PASISIA", 1681, "1 Jan 1681", "Radja Ilir Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 10332, 10378, "Kontrak Baros CD III nr. CDXLII (1 Januari 1681) bersama Radja Ilir mengenai niaga kapur barus dan kemenyan."),
    ("CD3-CDXLIV", "PASISIA", 1681, "27 Jan-31 Mar 1681", "Radja Ilir & Pembesar Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 11109, 11155, "Ratifikasi kontrak Baros CD III nr. CDXLIV (Januari–Maret 1681)."),
    ("CD3-CDXLV", "PASISIA", 1681, "12 Feb 1681", "Para Penghulu Singkil", "PL-SINGKIL", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 11477, 11520, "Kontrak Singkil CD III nr. CDXLV (12 Februari 1681) di utara Baros."),
    ("CD3-CDLIX", "PASISIA", 1682, "17 Mar 1682", "Para Penghulu Pariaman", "PL-PARIAMAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 13113, 13158, "Akta ketundukan dan pembaruan niaga Pariaman CD III nr. CDLIX (17 Maret 1682)."),
    ("CD3-CDLXIII", "PASISIA", 1682, "5 Jul 1682", "Komandan Jan van Leenen & Pembesar Padang", "PL-PADANG", "VOC Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD3.md", 13435, 13480, "Perjanjian Padang CD III nr. CDLXIII (5 Juli 1682) sekembalinya Komandan Jan van Leenen ke Padang."),
    ("CD3-CDLXXIV", "PASISIA", 1684, "19-20 Jun 1684", "Para Penghulu Pariaman", "PL-PARIAMAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 15682, 15725, "Perundingan dan kontrak Pariaman CD III nr. CDLXXIV (19–20 Juni 1684)."),
    ("CD3-CDLXXXV", "PASISIA", 1686, "15 Mar 1686", "Para Kepala Sapuluh Buah Bandar", "PL-BANDA_SAPULUAH", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 18087, 18130, "Kontrak Sapuluh Buah Bandar CD III nr. CDLXXXV (15 Maret 1686) atas nama Komandan Sumatra's Westkust."),
    ("CD3-CDXCVII", "PASISIA", 1687, "23 Jan 1687", "Para Pembesar Pesisir Barat", "PL-PAINAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD3.md", 18804, 18848, "Pembaruan sumpah dan perjanjian pesisir CD III nr. CDXCVII (23 Januari 1687)."),
    ("CD3-D", "PASISIA", 1687, "22 Des 1687", "Para Pembesar Pesisir Barat & VOC", "PL-PADANG", "VOC Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD3.md", 19581, 19625, "Kontrak pertahanan pesisir CD III nr. D (22 Desember 1687) menghadapi aktivitas Inggris di pantai barat."),
    ("CD3-DXIII", "PASISIA", 1689, "23 Jan 1689", "Panglima Radja Padang & Komandan Salomon Lesage", "PL-PADANG", "VOC Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD3.md", 21186, 21230, "Perjanjian keliling pesisir oleh Komandan Salomon Lesage dan Panglima Radja Padang CD III nr. DXIII (23 Januari 1689)."),
    ("CD4-DXLVI", "PASISIA", 1693, "29 Jan 1693", "Para Penghulu Batahan", "PL-AIR_BANGIS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 1242, 1285, "Kontrak Batahan CD IV nr. DXLVI (29 Januari 1693) di sebelah utara Air Bangis."),
    ("CD4-DIL", "PASISIA", 1693, "23 Mar 1693", "Para Kepala Pulau Nias", "PL-NIAS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 1561, 1605, "Kontrak pertama Pulau Nias CD IV nr. DIL (23 Maret 1693) oleh utusan Sas."),
    ("CD4-DL", "PASISIA", 1693, "31 Mar 1693", "Radja Kolang & Radja Sorkam", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 1775, 1820, "Perjanjian antara penguasa Kolang dan Sorkam di koridor Baros CD IV nr. DL (31 Maret 1693)."),
    ("CD4-DLI", "PASISIA", 1693, "3 Apr 1693", "Para Kepala Pesisir Timur–Selatan Nias", "PL-NIAS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 1964, 2008, "Kontrak Nias Selatan CD IV nr. DLI (3 April 1693)."),
    ("CD4-DLII", "PASISIA", 1693, "15 Apr 1693", "Para Regent Malakerre & Telok Dalam (Nias)", "PL-NIAS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 2144, 2188, "Kontrak Telok Dalam Nias CD IV nr. DLII (15 April 1693)."),
    ("CD4-DLIII", "PASISIA", 1693, "26 Apr 1693", "Para Kepala Kepulauan Hinako (Nias Barat)", "PL-NIAS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 2297, 2340, "Kontrak Kepulauan Hinako Nias CD IV nr. DLIII (26 April 1693)."),
    ("CD4-DLV", "PASISIA", 1693, "3 Mei 1693", "Para Regent Goenoeng Jarroe (Nias)", "PL-NIAS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 2670, 2715, "Kontrak Goenoeng Jarroe Nias CD IV nr. DLV (3 Mei 1693)."),
    ("CD4-DLVI", "PASISIA", 1693, "3 Mei 1693", "Para Kepala Gomboe (Nias)", "PL-NIAS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 2733, 2775, "Kontrak Gomboe Nias CD IV nr. DLVI (3 Mei 1693)."),
    ("CD4-DLXIII", "PASISIA", 1694, "5 Apr 1694", "Para Kepala Batak Toba Barat & Komandan Bouden", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 4105, 4150, "Perjanjian dengan komunitas Batak di barat Danau Toba CD IV nr. DLXIII (5 April 1694)."),
    ("CD4-DC", "PASISIA", 1698, "1 Okt 1698", "Para Kepala Batak Dairi", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 6572, 6618, "Kontrak Batak Dairi CD IV nr. DC (1 Oktober 1698) terkait pasokan kapur barus dan kemenyan ke Baros."),
    ("CD4-DCXXXII", "PASISIA", 1705, "13 Agu 1705", "Para Penghulu Sumatra's Westkust", "PL-PADANG", "Kompeni di Padang", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD4.md", 10814, 10858, "Kontrak pembaruan pasca-keresahan 1704 di Sumatra's Westkust CD IV nr. DCXXXII (13 Agustus 1705)."),
    ("CD4-DCXLI", "PASISIA", 1707, "17 Mei 1707", "Radja d'Ilir & Pembesar Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 11911, 11955, "Kontrak Baros CD IV nr. DCXLI (17 Mei 1707) setelah penghapusan pemerintahan dua raja di Baros."),
    ("CD4-DCXLII", "PASISIA", 1707, "8 Jun 1707", "Para Pembesar Baros", "PL-BAROS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD4.md", 11995, 12038, "Kontrak lanjutan Baros CD IV nr. DCXLII (8 Juni 1707)."),
    ("CD4-DCXCI", "PASISIA", 1712, "19 Mar 1712", "Para Penghulu Sumatra's Westkust", "PL-PADANG", "Kompeni di Padang", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD4.md", 17422, 17465, "Perjanjian CD IV nr. DCXCI (19 Maret 1712) terkait penolakan kewajiban kerja paksa dan niaga awal abad XVIII."),
    ("CD5-DCCCLXII", "PASISIA", 1741, "21 Okt 1741", "Para Penghulu Sumatra's Westkust", "PL-PADANG", "Kompeni di Padang", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD5.md", 14572, 14615, "Kontrak Sumatra's Westkust CD V nr. DCCCLXII (21 Oktober 1741) saat muncul kembali ketegangan pesisir."),
    ("CD6-CMLX", "PASISIA", 1755, "2 Feb 1755", "Komandan Thymon Pieter van Herzeele & Pembesar Bayang", "PL-BAYANG", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 1723, 1768, "Kontrak pembuka rangkaian perjalanan Komandan Van Herzeele di selatan Padang CD VI nr. CMLX (2 Februari 1755)."),
    ("CD6-CMLXII", "PASISIA", 1755, "2 Feb 1755", "Para Regent Bayang", "PL-BAYANG", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 1865, 1885, "Renovasi sumpah dan perjanjian tambahan Bayang CD VI nr. CMLXII (2 Februari 1755)."),
    ("CD6-CMLXIV", "PASISIA", 1755, "6 Feb 1755", "Radja Carbouw & 3 Penghulu", "PL-PAINAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 1962, 2008, "Kontrak Radja Carbouw dan tiga penghulunya CD VI nr. CMLXIV (6 Februari 1755)."),
    ("CD6-CMLXV", "PASISIA", 1755, "9 Feb 1755", "Para Kepala Batang Kapas", "PL-BATANG_KAPAS", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 2018, 2054, "Pengukuhan perjanjian Batang Kapas CD VI nr. CMLXV (9 Februari 1755)."),
    ("CD6-CMLXVI", "PASISIA", 1755, "9 Feb 1755", "Para Penghulu Tello (Telok)", "PL-BANDA_SAPULUAH", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 2055, 2092, "Kontrak para penghulu Tello CD VI nr. CMLXVI (9 Februari 1755)."),
    ("CD6-CMLXVII", "PASISIA", 1755, "9 Feb 1755", "Para Penghulu Tarato", "PL-BANDA_SAPULUAH", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 2093, 2118, "Kontrak para penghulu Tarato CD VI nr. CMLXVII (9 Februari 1755)."),
    ("CD6-CMLXXI", "PASISIA", 1755, "3 Mar 1755", "Para Penghulu Nagari Pauh", "PL-PAUH", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 2597, 2642, "Akta perikatan para penghulu Nagari Pauh CD VI nr. CMLXXI (3 Maret 1755)."),
    ("CD6-CMLXXVII", "PASISIA", 1755, "13 Okt 1755", "Komandan Van Herzeele & Pembesar Utara Padang", "PL-PARIAMAN", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "docs/cd/CD6.md", 3146, 3190, "Kontrak perjalanan utara Komandan Van Herzeele CD VI nr. CMLXXVII (13 Oktober 1755)."),
    ("CD6-MXXVI", "PASISIA", 1760, "6-7 Mar 1760", "Para Penghulu Sumatra's Westkust", "PL-PADANG", "Kompeni di Padang", "PL-BATAVIA", "PASISIA_TO_VOC", "docs/cd/CD6.md", 8639, 8685, "Perjanjian pertahanan Sumatra's Westkust CD VI nr. MXXVI (6–7 Maret 1760) pada masa Perang Tujuh Tahun."),
]

EXTRA_ARCHIVE_LETTERS = [
    # --- PAKET 1B: Pantai Timur & Poros Pagaruyung ↔ Malaka (DR + GM 4–7) ---
    ("DR-1659-01", "RANTAU", 1659, "1659", "Pangeran Jambi", "PL-JAMBI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR1659.md", 6935, 6975, "Terjemahan surat Pangeran Jambi kepada Gubernur Jenderal di Batavia mengenai niaga lada dan kapal."),
    ("DR-1665-02", "RANTAU", 1665, "1665", "Pangeran Adipati Anum Jambi", "PL-JAMBI", "Gouverneur Generaal Joan Maetsuyker", "PL-BATAVIA", "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1665.md", 12101, 12145, "Terjemahan surat Pangeran Adipati Anum Jambi kepada Gubernur Jenderal Joan Maetsuyker tentang persahabatan."),
    ("DR-1667-ANDRAGIRY-A", "RANTAU", 1667, "1667", "Paducca Siry Sulthan (Raja Inderagiri)", "PL-INDERAGIRI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1666-1667.md", 491, 545, "Terjemahan surat Raja Inderagiri kepada Batavia mengenai hubungan dagang dan pengiriman utusan."),
    ("DR-1667-ANDRAGIRY-C", "RANTAU", 1667, "1667", "Dato Bandhara van Andragiry", "PL-INDERAGIRI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1666-1667.md", 16027, 16070, "Terjemahan surat Dato Bendahara Inderagiri kepada Gubernur Jenderal mengenai urusan dagang sungai."),
    ("DR-1674-JAMBI", "RANTAU", 1674, "1674", "Dato Laxamana (Jambi / Johor)", "PL-JAMBI", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1674.md", 11213, 11275, "Terjemahan surat Dato Laksamana mengenai situasi politik Jambi dan pelayaran Selat Malaka."),
    ("DR-1674-PALEMBANG", "RANTAU", 1674, "1674", "Residen Johannes Schilhoorn & Istana Palembang", "PL-PALEMBANG", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "RANTAU_TO_VOC", "BELANDA_CETAK_DR", "KORPUS_CETAK", "docs/DR/DR1674.md", 5262, 5280, "Laporan korespondensi Palembang tahun 1674 oleh Residen Johannes Schilhoorn kepada Batavia."),
    ("GM4-1682-SIAK", "RANTAU", 1682, "1682", "Penguasa Siak", "PL-SIAK_KUANTAN", "Gouverneur & Dewan Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "BELANDA_CETAK_GM", "KORPUS_CETAK", "docs/GM/GeneraleMissiven_4.md", 24578, 24595, "Catatan surat-surat pendek (briefjes) dari Siak ke Malaka yang menawarkan perdagangan bebas di Sungai Siak di tengah perang."),
    ("GM4-1684-OOSTKUST", "RANTAU", 1684, "1684", "Sultan & Pegawai Pantai Timur Sumatra", "PL-BENGKALIS_KAMPAR", "Gouverneur & Dewan Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "BELANDA_CETAK_GM", "KORPUS_CETAK", "docs/GM/GeneraleMissiven_4.md", 30380, 30398, "Laporan ketegangan di Pantai Timur Sumatra ketika Sultan menyatakan tidak terikat pada kontrak."),
    ("GM7-1713-MALAKA", "DAREK", 1713, "1713", "Utusan Minangkabau di Malaka", "PL-PAGARUYUNG", "Gouverneur & Dewan Malaka", "PL-MALAKA", "DAREK_TO_MALAKA", "BELANDA_CETAK_GM", "KORPUS_CETAK", "docs/GM/GeneraleMissiven_7.md", 9440, 9458, "Laporan utusan Minangkabau yang diutus untuk memperbarui perjanjian persahabatan dengan Malaka."),
    ("GM7-1717-BENGKALIS", "RANTAU", 1717, "1717", "Radja Ketjil (dari Bengkalis–Siak–Minangkabau)", "PL-BENGKALIS_KAMPAR", "Malaka & Johor", "PL-MALAKA", "RANTAU_TO_MALAKA", "BELANDA_CETAK_GM", "KORPUS_CETAK", "docs/GM/GeneraleMissiven_7.md", 16244, 16262, "Catatan penguasaan Bengkalis dan gerakan Radja Ketjil ke Selat Malaka."),
    ("GM7-1718-OOSTKUST", "RANTAU", 1718, "1718", "Penguasa Minangkabau di Pantai Timur (Radja Ketjil)", "PL-BENGKALIS_KAMPAR", "Malaka & Riau", "PL-MALAKA", "RANTAU_TO_MALAKA", "BELANDA_CETAK_GM", "KORPUS_CETAK", "docs/GM/GeneraleMissiven_7.md", 17612, 17628, "Catatan tentang penguasa Minangkabau di Pantai Timur Sumatra (diduga Radja Ketjil) dalam jaringan Malaka."),
    ("GM7-1720-MALAKA", "RANTAU", 1720, "1720", "Komunitas Minangkabau di Sekitar Malaka", "PL-NANING_REMBAU", "Gouverneur & Dewan Malaka", "PL-MALAKA", "RANTAU_TO_MALAKA", "BELANDA_CETAK_GM", "KORPUS_CETAK", "docs/GM/GeneraleMissiven_7.md", 21712, 21728, "Laporan ketegangan antara kelompok Minangkabau pengembara dan Johor di sekitar Malaka."),
    # --- PAKET 2B: Saksi Surat SWK Tambahan (Bayang, Manjuto, Indrapura 1670–1695) ---
    ("DR-1667-BAYANG", "PASISIA", 1667, "1667", "Jan de Pertuan / Soutan Bayang & Pembesar", "PL-BAYANG", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1666-1667.md", 14803, 14835, "Terjemahan surat kolektif Sultan Bayang kepada Gubernur Jenderal di Batavia."),
    ("DR-1668-MENJUTA", "PASISIA", 1668, "1668", "Radja Adil & Para Regent Manjuto", "PL-MANJUTO", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1666-1667.md", 22982, 23010, "Terjemahan surat Radja Adil dan para regent Manjuto kepada Gubernur Jenderal di Batavia."),
    ("DR-1670-L02", "PASISIA", 1670, "1670", "Para Pembesar Pesisir Barat", "PL-PADANG", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1670-1671.md", 8794, 8826, "Terjemahan surat dari Pantai Barat dalam Dagh-Register 1670 (saksi DR1670-L02)."),
    ("DR-1670-L03", "PASISIA", 1670, "1670", "Para Pembesar Pesisir Barat (Seri 1670)", "PL-PADANG", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1670-1671.md", 11077, 11120, "Terjemahan surat kedua tahun 1670 dari Pantai Barat dalam Dagh-Register."),
    ("DR-1671-L03", "PASISIA", 1671, "1671", "Para Pembesar Pesisir Barat (Seri 1671)", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1670-1671.md", 16054, 16084, "Terjemahan surat tahun 1671 dalam Dagh-Register mengenai dinamika pesisir."),
    ("DR-1671-L04", "PASISIA", 1671, "Agu 1671", "Sultan & Pembesar Indrapura", "PL-INDRAPURA", "Gouverneur Generaal tot Batavia", "PL-BATAVIA", "PASISIA_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK", "docs/DR/DR1670-1671.md", 21591, 21640, "Terjemahan surat Indrapura Agustus 1671 dalam Dagh-Register mengenai posisi politik kesultanan."),
    ("HTR-1691-PARAMPOEAN", "PASISIA", 1691, "9 Mei 1691", "Radja Parampoean (Indrapura)", "PL-INDRAPURA", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "BELANDA_HTR", "HTR_DIVERIFIKASI_PENELITI", "outputs/painan-letter-pilot-v1/20261118T200034WIB/acquired_sources/dataversenl/transcriptions_selected/50ZYWS__1498.txt", 41975, 41995, "Transkripsi HTR surat Radja Parampoean Indrapura (9 Mei 1691) pada NL-HaNA 1.04.02 inv. 1498."),
    ("HTR-1691-MAHAMETCHA-A", "PASISIA", 1691, "18 Agu 1691", "Sultan Mahametcha (Indrapura)", "PL-INDRAPURA", "Kompeni di Padang (Haveman)", "PL-PADANG", "PASISIA_TO_VOC", "BELANDA_HTR", "HTR_DIVERIFIKASI_PENELITI", "outputs/painan-letter-pilot-v1/20261118T200034WIB/acquired_sources/dataversenl/transcriptions_selected/50ZYWS__1498.txt", 42785, 42815, "Transkripsi HTR surat terkait Sultan Mahametcha Indrapura (1691) pada NL-HaNA 1.04.02 inv. 1498."),
    ("HTR-1691-MAHAMETCHA-B", "PASISIA", 1691, "18 Agu 1691", "Sultan Mahametcha (Indrapura)", "PL-INDRAPURA", "Komandan Salomon Lesage (Padang)", "PL-PADANG", "PASISIA_TO_VOC", "BELANDA_HTR", "HTR_DIVERIFIKASI_PENELITI", "outputs/painan-letter-pilot-v1/20261118T200034WIB/acquired_sources/dataversenl/transcriptions_selected/50ZYWS__1498.txt", 43065, 43095, "Transkripsi HTR surat Sultan Mahametcha kepada Komandan di Padang (1691) pada inv. 1498."),
    ("HTR-1695-PARAMPOEAN", "PASISIA", 1695, "27 Okt 1695", "Radja Parampoean (Indrapura)", "PL-INDRAPURA", "Kompeni di Padang", "PL-PADANG", "PASISIA_TO_VOC", "BELANDA_HTR", "HTR_DIVERIFIKASI_PENELITI", "outputs/painan-letter-pilot-v1/20261118T200034WIB/acquired_sources/dataversenl/transcriptions_selected/50ZYWS__8366.txt", 6419, 6447, "Transkripsi HTR surat Radja Parampoean Indrapura (1695) pada NL-HaNA 1.04.02 inv. 8366."),
]

B6_META_MAP = {
    "CAN-DR1661-L01": (1661, "1661", "PL-PAINAN", "PL-BATAVIA", "Sutan Sampurna (Painan) menyurat kepada Gubernur Jenderal di Batavia mengenai niaga dan persekutuan awal."),
    "CAN-DR1661-L02": (1661, "1661", "PL-SALIDO", "PL-BATAVIA", "Para pembesar Salido dan Radja Pariaman menyurat ke Batavia membahas bea, timbangan (waeggeld), dan cukai pelabuhan."),
    "CAN-DR1663-L01": (1663, "1663", "PL-PAINAN", "PL-BATAVIA", "Empat Raja dan pembesar Painan melapor ke Batavia bahwa kesepakatan dagang belum sepenuhnya rampung."),
    "CAN-DR1663-L02": (1663, "1663", "PL-PAINAN", "PL-BATAVIA", "Maharadja Leyla, Radja Coassa, dan Radja Carbao memohon perlindungan VOC di tengah tekanan pesisir."),
    "CAN-DR1663-L03": (1663, "1663", "PL-INDRAPURA", "PL-BATAVIA", "Sultan Muhammad Syah dan pembesar Indrapura meneguhkan kontrak tetap bersama Gubernur Jenderal dan Dewan Hindia."),
    "CAN-DR1663-L04": (1663, "1663", "PL-TIKU", "PL-BATAVIA", "Para penguasa Tiku / Bandar Chalifah menyatakan masuk dalam perjanjian tetap dengan VOC."),
    "CAN-DR1663-L05": (1663, "1663", "PL-PADANG", "PL-BATAVIA", "Para pembesar Padang menegaskan kesepakatan politik dan dagang dengan Kompeni."),
    "CAN-DR1664-L01": (1664, "1664", "PL-PARIAMAN", "PL-BATAVIA", "Pembesar Pariaman (Maharaja Indra, Panglima, dll.) mengirim surat perdamaian di tengah ancaman pasukan Aceh."),
    "CAN-DR1666-L01": (1666, "1666", "PL-INDRAPURA", "PL-BATAVIA", "Sultan Muhammad Syah, Radja Malafarsha, Radja Suliman, dan 20 pembesar Indrapura melaporkan konflik perang melawan Pauh."),
    "CAN-DR1666-L02": (1666, "1666", "PL-PADANG", "PL-BATAVIA", "Para regent Padang dan Koto Tangah melaporkan pengusiran dan tercerai-berainya pasukan Aceh."),
    "CAN-DR1667-L01": (1667, "1667", "PL-INDRAPURA", "PL-BATAVIA", "Koalisi Sultan Muhammad Syah, Radja Adil, dan regent Pantai Barat menegaskan persahabatan sebagai kawan Kompeni."),
    "CAN-DR1670-L01": (1670, "1670", "PL-INDRAPURA", "PL-BATAVIA", "Sultan Indrapura, Panglima Radja Padang, Sri Nara Salido, dan Orang Kaya Puti Koto Tangah memohon bantuan armada kapal VOC."),
    "CAN-GM-B2-01": (1735, "1735", "PL-BAROS", "PL-BATAVIA", "Radja Baros mengirim surat pengangkatan kuasa resmi (gemagtigden) kepada Raad Extraordinaris Abraham Patras."),
}

ADDITIONAL_LETTERS = [
    # DAREK (14)
    (
        "SUR-DRK-1667-01", "DAREK_CORE", "DAREK", 1667, "1667",
        "Paducca Siery Sulthan Agha Metcha (Pagaruyung)", "PL-PAGARUYUNG",
        "Gouverneur Generael & VOC (Batavia/Padang)", "PL-BATAVIA",
        "DAREK_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1666–1667 (Ranji: RANJI:H:AGHA_METCHA_LETTER_1667)", "",
        "Brieff van Paducca Siery Sulthan Agha Metcha geschreven met vrundschap ende broederschap uijt het gebergte van Maninghcabos",
        "Surat resmi Paducca Siery Sulthan Agha Metcha dari pedalaman Minangkabau yang menyampaikan salam persahabatan dan persaudaraan kepada Kompeni.",
        "Surat istana awal berformulaik persahabatan Melayu–VOC.",
        "Sumber cetak Dagh-Register; gelar Agha Metcha dijaga terpisah dari figur sesudah wafatnya 1674.",
    ),
    (
        "SUR-DRK-1667-02", "DAREK_CORE", "DAREK", 1667, "1667",
        "Nansaty van de stadt Sieronkam Songey Kapayangh (Kubuang/XIII Koto)", "PL-XIII_KOTO",
        "Komandan VOC & Pesisir Padang", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1666–1667 (RANJI:H:NANSATY_SIRUKAM_KUBUANG_1667)", "",
        "Nansaty van de stadt Sieronkam Songey Kapayangh laat weeten in vriendschap over de negotie en vrede tussen gebergte en strand",
        "Surat Nansaty dari Sirukam–Sungai Kapayang (Kubuang/XIII Koto) mengenai kelancaran perdagangan dan perdamaian antara darat dan pantai.",
        "Korespondensi jalur Kubuang XIII Koto menuju pesisir.",
        "Sumber cetak DR 1666–1667; bukti awal keterlibatan tokoh Sirukam dalam korespondensi tertulis.",
    ),
    (
        "SUR-DRK-1669-01", "DAREK_CORE", "DAREK", 1669, "19 Mar 1669 (26 Sep 1076 H)",
        "Siry Sulthan Agmettha, Coninck onder de wolcken van Maninghcabos", "PL-PAGARUYUNG",
        "Gouverneur Generael / Jacob Pits (Padang)", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1668–1669 L14166–14203", "",
        "Siry Sulthan Agmettha gezeten op den throon een bondel bloemkens ... affstammende van Iskandar Sulcornenny ... Jacob Pits als onsen gesant en stadhouder aan het strand",
        "Surat dari takhta 'Een Bondel Bloemkens' (Bunga Setangkai) yang menautkan silsilah Iskandar Zulkarnain dan mengakui Jacob Pits (Panglima Tsiaya Radja) di Padang.",
        "Memakai formula legitimasi leluhur Iskandar Zulkarnain dan simbol takhta Bunga Setangkai.",
        "Sumber cetak DR 1668–1669; menegaskan pemisahan otoritas pedalaman dan perwakilan pesisir.",
    ),
    (
        "SUR-DRK-1686-01", "DAREK_CORE", "DAREK", 1686, "12 Apr – 10 Okt 1686",
        "Radja Pagger Roeijong en Sulten Iscander Zulcornijn", "PL-PAGARUYUNG",
        "Otoritas EIC Batang Kapas & Negeri Pesisir", "PL-BATANG_KAPAS",
        "DAREK_TO_EIC_PASISIA", "BELANDA_TRANSLAAT_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8491, scan 0295–0323", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8491/file/NL-HaNA_1.04.02_8491_0295",
        "Translaet uijt een Maleijse brieff van radja pager roeijong en sulten Jscander Zulcornijn ... den tijtel van Panglijma Tsjaia Radja over Baros en Sillebaar op de Engelschen",
        "Proklamasi tertulis yang memindahkan gelar Panglijma Tsjaia Radja (Baros–Silebar) dari wakil VOC ke pihak Inggris (EIC) di Batang Kapas.",
        "Keabsahannya diperdebatkan keras oleh VOC dan EIC (Bloome menyebutnya manuver tanpa kekuatan nyata).",
        "HTR telah diverifikasi konteksnya pada paket paleografi 8491_0290; kemunculan perdana toponim Pagaruyung di Pantai Barat.",
    ),
    (
        "SUR-DRK-1686-02", "DAREK_CORE", "DAREK", 1686, "10 Okt 1686",
        "Komandan Jacobus Couper (VOC)", "PL-PADANG",
        "Datou Bandara Panjang & Penghulu Batipuah (Orangkaija Nang Gadang, Datou Sontan Moeda, Datou Satij, Datou Giddang)", "PL-BATIPUAH",
        "VOC_TO_DAREK", "BELANDA_OBP_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8491, scan 0290", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8491/file/NL-HaNA_1.04.02_8491_0290",
        "dat alle de pamgleus van loeboejllang met de salapan als 9. cotas, mitsgaders de poungleus van batipo orankana nang gadang, datou sontanmoeda, datou satij en datou giddang genegen waren te komen",
        "Korespondensi Komandan Jacobus Couper ke Datou Bandara Panjang dan penghulu Batipuah terkait kesediaan penghulu Lubuk Alung, IX Koto, dan Batipuah berunding.",
        "Menampilkan pengakuan tertulis jabatan kolektif penghulu Batipuah dan IX Koto.",
        "HTR terverifikasi (PALEO-004, VERIFIED_MATCH oleh Muhammad Ikbal 2026-12-26).",
    ),
    (
        "SUR-DRK-1702-01", "DAREK_CORE", "DAREK", 1702, "25 Sep 1702",
        "Touan Kali Machamedsa & Penghulu Lima Jangs Padang Ganting", "PL-PADANG_GANTING",
        "Gezaghebber Padang & Penghulu Pesisir", "PL-PADANG",
        "DAREK_TO_PASISIA_VOC", "BELANDA_TRANSLAAT_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8368, scan 0420–0450 (scan 0448)", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8368/file/NL-HaNA_1.04.02_8368_0448",
        "Translaet uijt het Maleijts ... de getrouwe ambtenaren en ponglous van Padang Gantingh verklaren een gelijck gesag en dat de gepresenteerde bevelbrieven valsch zijn",
        "Surat pembesar Padang Ganting yang membongkar surat perintah palsu (valsche bevelbrieven) dan merumuskan doktrin kesetaraan kuasa (een gelijck gesag) antara raja darat dan panglima pesisir.",
        "Surat paling eksplisit mengenai audit keaslian materai dan doktrin kesetaraan kewenangan Darek–Pasisia.",
        "Berpasangan dengan kiriman hadiah kain halus pada inv. 8368 scan 0448.",
    ),
    (
        "SUR-DRK-1710-01", "DAREK_CORE", "DAREK", 1710, "23 Agt & 3 Nov 1710",
        "Sultan Indramachia (Campong paggar roeijang)", "PL-PAGARUYUNG",
        "Gezaghebber & Raad di Padang", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_TRANSLAAT_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8501, scan 0213–0214", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8501/file/NL-HaNA_1.04.02_8501_0213",
        "Translaet brieff van Sulthan Indramachia uijt Campong paggar roeijang ... herinnerende aan de oude piagam van Goenong Perappi en het contract met Padang",
        "Surat Sultan Indramachia dari Kampung Pagaruyung yang merekonstruksi ulang memori piagam moyangnya (Goenong Perappi) atas kontrak Padang–VOC.",
        "Menegaskan legitimasi historis berdasar memori piagam leluhur Gunung Merapi.",
        "Merujuk langsung pada paket paleografi 8501_0187 dalam bundel arsip 1710.",
    ),
    (
        "SUR-DRK-1711-01", "DAREK_CORE", "DAREK", 1711, "16 Nov 1711 (Mei–Jul 1711)",
        "Gezaghebber Padang & Empat Kepala Regent Batipuah (Dato Bandhara Panjang, Bandhara Gomok, Orangkaija Nang Gadang, Dato Smarra)", "PL-BATIPUAH",
        "Dewan Empat Regent Batipuah & IX Koto", "PL-IX_KOTO",
        "VOC_DAREK_BILATERAL", "BELANDA_OBP_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8502, scan 0218, 0235, 0278", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8502/file/NL-HaNA_1.04.02_8502_0218",
        "Missive van den gesaghebber en raad aan de vier hooft regenten tot batipoe datou bandhara panjang datou bandhara gommok, orangkaija nang gadang en datou smarra ... vrede tussen Pitalah en Sumpur",
        "Korespondensi antara gezaghebber VOC dan 4 kepala regent Batipuah dalam misi perdamaian konflik Pitalah–Bungo Tanjuang–Gunuang Rajo melawan Sumpur–Malalo.",
        "Menyebut lengkap empat nama jabatan kepala regent Batipuah pada 1711.",
        "Sumber HTR ekstrak 8502_0218 & 8502_0278; mencatat arsitektur mediasi konflik internal Darek.",
    ),
    (
        "SUR-DRK-1712-01", "DAREK_CORE", "DAREK", 1712, "25 Nov 1712",
        "Tujuh Regent Bawah & Tujuh Regent Atas Batipuah (14 Regent)", "PL-BATIPUAH",
        "Gezaghebber Padang & Opperhooft Pulau Cingkuk", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_TRANSLAAT_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8503, scan 0339, 0357, 0376", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8503/file/NL-HaNA_1.04.02_8503_0339",
        "desen briev hebben wij op vrijdag gesonden ende brengers derselver ... radja mananti toua en mara bongsou, wasalamoe bilgair tamat. Translaet uijt een maleijtse briev der 14 regenten van Batipoe",
        "Surat resmi berbahasa Melayu (ditutup formula 'wasalamoe bilgair tamat') dari 14 regent Batipuah (7 bawah + 7 atas) yang dikirim melalui utusan ke pesisir.",
        "Mempertahankan penutup epistoler Arab-Melayu ('wasalamoe bilgair tamat') meski masuk terjemahan Belanda.",
        "Menunjukkan tata organisasi kolektif 14 regent Batipuah menjelang krisis 1713.",
    ),
    (
        "SUR-DRK-1713-01", "DAREK_CORE", "DAREK", 1713, "22 Mar 1713",
        "Dewan Adat Sambilang Cottas (IX Koto) – Batipuah – Loubou Agam", "PL-BATIPUAH",
        "Regenten Pariaman & Gezaghebber VOC", "PL-PARIAMAN",
        "DAREK_TO_PASISIA", "BELANDA_TRANSLAAT_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8504, scan 0106–0107, 0146–0148", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8504/file/NL-HaNA_1.04.02_8504_0107",
        "souccos tot Compoe, douablas souccos tot malala, ampat souccos tot batou tabal, salapan souccos tot goenong bongsoe ... mitsgaders de gesamentlijke regenten van Sambilang Cottas af tot aan Loubou agam toe",
        "Korespondensi lintas 9 nagari (Malala, Batu Tabal, Gunung Bongsu, Pincuran Tujuh, Sabu, Andalas, IX Koto, hingga Lubuk Agam) lengkap dengan rincian hitungan suku per nagari.",
        "Arsip korespondensi paling awal yang mencantumkan cacah jumlah suku di jalur Batipuah–Singkarak.",
        "HTR terverifikasi (PALEO-009, VERIFIED_MATCH 8504_0106 oleh Muhammad Ikbal 2026-12-26).",
    ),
    (
        "SUR-DRK-1713-02", "DAREK_CORE", "DAREK", 1713, "Feb–Nov 1713",
        "Sultan Achmetchia, Radja Gagar Alam, & Putri Jamilan (Pagaruyung)", "PL-PAGARUYUNG",
        "Gezaghebber Padang & Pesisir Pariaman", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_CETAK_GM", "KORPUS_CETAK",
        "GM VII hlm. 15 (L825–849) & pendamping NA 8504_0033–0368", "https://resources.huygens.knaw.nl/generale_missiven",
        "Achmetchia eyscht twee grafsteenen tot Priaman ... maar Putri Jamilan schrijft een vriendelijke brief tot vrede en verzoening onder de nieuwe vorst Radja Gagar Alam",
        "Rangkaian surat kontras selama krisis suksesi Pagaruyung 1713: tuntutan keras dua batu nisan Pariaman oleh Achmetchia diimbangi surat perdamaian Putri Jamilan.",
        "Memperlihatkan peran diplomatik tokoh perempuan istana (Putri Jamilan) dalam meredakan ketegangan Darek–VOC.",
        "Korpus cetak GM VII dengan pendamping HTR NA 8504.",
    ),
    (
        "SUR-DRK-1714-01", "DAREK_CORE", "DAREK", 1714, "26 Apr 1714",
        "Gezaghebber Padang (bersama Soutan Ibrahim V Koto)", "PL-PADANG",
        "Lima Kepala Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo)", "PL-AGAM",
        "PASISIA_VOC_TO_DAREK", "BELANDA_OBP_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8377, scan 0153–0154 & NA 8083_0425", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8377/file/NL-HaNA_1.04.02_8377_0153",
        "brieff aan de vijf regenten van Agam: Datoe Bandhara Poetie, Touankalie, Datou Bongsoe, Datou Moeda en Siri Bandhara ... tegen Radja Sijoenjang en opening van den handel naar het strand",
        "Surat resmi dari Padang ke 5 kepala nagari Agam yang memuji penolakan mereka atas koalisi Radja Sijoenjang dan mendukung pembukaan kembali jalur dagang ke pesisir.",
        "Memperlihatkan konsolidasi lima nagari Agam secara kolektif dalam korespondensi 1714.",
        "HTR terverifikasi (PALEO-005 & PALEO-006, VERIFIED_MATCH 8377_0153–0154).",
    ),
    (
        "SUR-DRK-1714-02", "DAREK_CORE", "DAREK", 1714, "19 Jul 1714",
        "Gezaghebber Coenraad Fredrik Hofman (Padang)", "PL-PADANG",
        "Sultan Radja Gagar Alam & Poetri Jamilang (Pagaruyung)", "PL-PAGARUYUNG",
        "PASISIA_VOC_TO_DAREK", "BELANDA_OBP_HTR", "HTR_UNCHECKED",
        "NA VOC 1.04.02 inv. 8377, scan 0156–0158", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8377/file/NL-HaNA_1.04.02_8377_0156",
        "Missive van den Gesaghebber Coenraad Fredrik Hofman aen den sultan van minangcabou Radja Gakar Alam en de poetrij Jamilang desselfs schoon moeder ... in handen van Radja Mangsor ... zes poungoulous van Lima Caoen ... flesjes roosewater en twee cattijs cassumba",
        "Balasan resmi Gezaghebber Hofman via Radja Mangsor kepada Radja Gagar Alam dan ibu mertuanya Poetri Jamilang: mengungkap penghasutan Dato du Pillan di Salayo atas utusan Lima Kaum (6 penghulu tetap ke Padang) serta hadiah air mawar dan 2 kati kasumba.",
        "Menunjukkan diplomasi timbal-balik dan hadiah resmi VOC langsung kepada Putri Jamilan sebagai ko-otoritas Pagaruyung.",
        "Status HTR_UNCHECKED (transkripsi mesin NA 8377_0156–0158; belum diverifikasi visual IIIF).",
    ),
    (
        "SUR-DRK-1714-03", "DAREK_CORE", "DAREK", 1714, "30 Nov 1714 (reg.)",
        "Jang Dipertuan Jagar Alam & Jang Dipertuan Poetri Jamilan (Pagaruyung)", "PL-PAGARUYUNG",
        "Gezaghebber Hofman, Panglima Radja, Bandhara, & 12 Penghulu Padang", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_TRANSLAAT_HTR", "HTR_UNCHECKED",
        "NA VOC 1.04.02 inv. 8377, scan 0171", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8377/file/NL-HaNA_1.04.02_8377_0171",
        "Dese bevel brief van Jang di pertuan Jagar alam en Jang dipertuan poetri Jamilan ... dewijl bandhara tot panglima Radja en Maradja bazaar tot bandhara verheven zijn ... de pounglous van Lima Caoum van boven Goenong Berapi aff tot beneden toe en van beneden Boekit Gombak aff tot boven toe ... groot zegel in't swart gedrukt",
        "Bevelbrief bersama berstempel hitam besar Pagaruyung yang mengukuhkan pengangkatan Bandhara menjadi Panglima Radja dan Maradja Bazaar menjadi Bandhara di Padang, serta menegaskan ketaatan penghulu Lima Kaum (Gunung Berapi–Bukit Gombak).",
        "Bukti primer gelar ko-penguasa 'Jang dipertuan poetri Jamilan' dalam surat perintah resmi berstempel hitam.",
        "Status HTR_UNCHECKED (transkripsi mesin NA 8377_0171; belum diverifikasi visual IIIF).",
    ),
    (
        "SUR-DRK-1714-04", "DAREK_CORE", "DAREK", 1714, "30 Nov 1714 (reg.)",
        "Radja Poetri Jamilan & Radja Gagar Alam (Pagaruyung)", "PL-PAGARUYUNG",
        "12 Penghulu & Gezaghebber VOC Padang", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_TRANSLAAT_HTR", "HTR_UNCHECKED",
        "NA VOC 1.04.02 inv. 8377, scan 0165", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8377/file/NL-HaNA_1.04.02_8377_0165",
        "Naar een korte voorreden int Arabisch ... Dit Briefje van Radja poetri Jamilan Radja Gagar alam gewerde als onse ordre door Siri Maradja en Moulano bazaar ... een onderdaen van den Radja is door een bouginees vermoort geworden omtrent de barrong van Radja Parampouan",
        "Surat Melayu berpembukaan Arab melalui utusan Siri Maradja dan Moulano Bazaar yang menuntut pertanggungjawaban 12 Penghulu dan Gezaghebber Padang atas pembunuhan seorang rakyat Pagaruyung oleh seorang Bugis di dekat barrong milik Radja Parampouan.",
        "Memperlihatkan intervensi yudisial langsung Putri Jamilan dan Sultan Pagaruyung dalam perkara pidana lintas-yurisdiksi di pesisir.",
        "Status HTR_UNCHECKED (transkripsi mesin NA 8377_0165; belum diverifikasi visual IIIF).",
    ),
    (
        "SUR-DRK-1715-01", "DAREK_CORE", "DAREK", 1715, "18 Apr – 3 Des 1715",
        "Dato Bhandara Pariangan, Suruaso, Sumanik, & Sungai Tarab", "PL-SURUASO",
        "Gezaghebber & Dewan Padang", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_TRANSLAAT_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8083, scan 0415 & 0487", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8083/file/NL-HaNA_1.04.02_8083_0415",
        "Dato Bhandara van Priangan, Sourouassa, Soumanik en Songij Tarap afgevaardigt na Padang om het verbond en de vrede met de E. Compagnie te vernieuwen",
        "Korespondensi dan misi diplomatik gabungan pembesar empat nagari inti Tanah Datar (Pariangan, Suruaso, Sumanik, Sungai Tarab) ke Padang.",
        "Menandai pembaruan perjanjian Darek–Padang pasca-krisis 1713–1714.",
        "HTR terverifikasi (PALEO-007 & PALEO-008, VERIFIED_MATCH 8083_0415 & 0487).",
    ),
    (
        "SUR-DRK-1743-01", "DAREK_CORE", "DAREK", 1743, "1743",
        "Utusan Gabungan Batipuah & Limo Kaum ('mentrie cadsa')", "PL-LIMO_KAUM",
        "Komandan & Dewan Padang", "PL-PADANG",
        "DAREK_TO_VOC", "BELANDA_OBP_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 (Linimasa L407 / HTR Batipuah–Limo Kaum 1743)", "",
        "afgesanten van Batipoe en Limo Kouwen genaamt mentrie cadsa brengen een brief van vriendschap en verzoek tot veilige handelsweg na Padang",
        "Surat dan perutusan gabungan Batipuah serta Limo Kaum ('mentrie cadsa') ke Padang untuk menjaga keamanan jalur niaga darat–pantai.",
        "Memperlihatkan koordinasi lintas dua pusat kekuasaan Darek di pertengahan abad ke-18.",
        "Merujuk entri Linimasa baris 407; sumber HTR abad ke-18.",
    ),

    # RANTAU TIMUR & SELATAN (9)
    (
        "SUR-RNT-1641-01", "RANTAU_TRACK", "RANTAU", 1641, "10 Mei 1641",
        "Soltan Pagaroyongh (via utusan Nachoda Poete di Inderagiri)", "PL-INDERAGIRI",
        "Gouverneur Generael Antonio van Diemen (Batavia)", "PL-BATAVIA",
        "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1640–1641 L15092–15115", "",
        "Soltan Pagaroyongh, Coninck der Manicabersen in Andragirj, schrijft door Nachoda Poete dat Batavia is Pagaroyongh ende Pagaroyongh is Batavia",
        "Surat perdana yang menyebut toponim Pagaruyung di korpus cetak VOC melalui Rantau Timur (Inderagiri), menyatakan 'Batavia is Pagaroyongh ende Pagaroyongh is Batavia'.",
        "Formula retoris penyetaraan persahabatan Batavia–Pagaruyung melalui pelabuhan timur Sumatra.",
        "Sumber cetak DR 1640–1641 (33 tahun sebelum wafatnya Kaisar 1674).",
    ),
    (
        "SUR-RNT-1668-01", "RANTAU_TRACK", "RANTAU", 1668, "1668",
        "Jang de Pertuan (Inderagiri)", "PL-INDERAGIRI",
        "VOC Batavia / Malaka", "PL-BATAVIA",
        "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1668 (RANJI:H:JDP_INDRAGIRI_1668)", "",
        "brieff van Jang de Pertuan uijt Andragirj versoeckende vriendschap, vrijheden van tollen en onderlinge handel langs de rivier",
        "Surat Jang de Pertuan di Inderagiri mengenai kelancaran perdagangan emas/lada dan pembebasan bea di alur sungai Rantau Timur.",
        "Menunjukkan peran Rantau Timur sebagai koridor komunikasi alternatif ke pedalaman.",
        "Sumber cetak Dagh-Register 1668.",
    ),
    (
        "SUR-RNT-1679-01", "RANTAU_TRACK", "RANTAU", 1679, "5 Jun 1679",
        "Zulthan Califatoela & Sulthan Ahhmadschaah (Hulu Batang Hari / Jambi)", "PL-JAMBI",
        "Gouverneur Generael & Raden van India (Batavia)", "PL-BATAVIA",
        "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1679 L14732–14761", "",
        "Zulthan Califatoela en Sulthan Ahhmadschaah senden twee gesanten over Jamby om jaarlijkse gerechtigheijt van Baros en Sillebaar te vorderen; na audit van Padang afgewezen",
        "Surat tuntutan dua duta melalui Jambi yang menagih uang tahunan (gerechtigheid) Baros–Silebar; ditolak Batavia setelah audit dari Padang.",
        "Kasus nyata benturan klaim antara surat utusan Rantau Timur dan verifikasi pesisir barat.",
        "Sumber cetak DR 1679; menjaga keterpisahan figur Califatoela dari raja di Suruaso/Pagaruyung.",
    ),
    (
        "SUR-RNT-1680-01", "RANTAU_TRACK", "RANTAU", 1680, "1680",
        "Jang de Pertuan Indragiri & Radja Jamby", "PL-JAMBI",
        "VOC Batavia / Malaka", "PL-BATAVIA",
        "RANTAU_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1680 (RANJI:H:JDP_INDRAGIRI_1680 & RADJA_JAMBY_1680)", "",
        "brieven van Jang de Pertuan in Andragirj en den Radja van Jamby wegens de bovenlandse onlusten en den goud- en peperhandel",
        "Korespondensi penguasa Inderagiri dan Jambi yang melaporkan dinamika keamanan hulu sungai serta arus perdagangan emas dan lada.",
        "Menghubungkan jalur Jambi–Inderagiri dengan gejolak pedalaman sekitar 1680.",
        "Sumber cetak Dagh-Register 1680.",
    ),
    (
        "SUR-RNT-1683-01", "RANTAU_TRACK", "RANTAU", 1683, "1 Mei – 16 Sep 1683",
        "Sulthan Siri Pada Moeda Coning van paggar Oejong & Dato Bhandara", "PL-SIAK_KUANTAN",
        "Gubernur VOC Malaka & Pekerja Lada Patapahan–Palembang", "PL-MALAKA",
        "RANTAU_TO_VOC", "BELANDA_OBP_HTR", "HTR_UNCHECKED",
        "NA VOC 1.04.02 inv. 8589, scan 0076, 0080–0081, 0103", "",
        "paspoort of brief van Sulthan Siri Pada Moeda Coning van paggar Oejong over Patapahan na Malakka, dreigende met het terugtrekken van vier tot vijf duijsend peperwerckers",
        "Surat jalan dan korespondensi di koridor Siak–Patapahan–Malaka disertai ancaman penarikan 4.000–5.000 pekerja lada bila kepentingan jalur timur terganggu.",
        "Contoh langka surat Rantau Timur yang memadukan izin lintas dengan ancaman ekonomi tenaga kerja.",
        "Menunggu cek citra penuh untuk inv. 8589; dipisahkan dari klaim di pantai barat.",
    ),
    (
        "SUR-RNT-1684-01", "RANTAU_TRACK", "RANTAU", 1684, "2 Nov 1684",
        "Penguasa Pagger Oudjangh (dibawa Thomas Dias)", "PL-SIAK_KUANTAN",
        "Komunitas Rembau & Gubernur VOC Malaka", "PL-MALAKA",
        "RANTAU_TO_MALAKA", "BELANDA_CETAK_GM", "KORPUS_CETAK",
        "GM IV L33960–33986", "",
        "Thomas Dias komt van Pagger Oudjangh na Malakka medebrengende twee gesegelde blanco's voor die van Rombouw",
        "Ekspedisi Thomas Dias kembali ke Malaka membawa dua lembar surat kosong bermaterai resmi (twee gesegelde blanco's) untuk keperluan diplomatik Rembau.",
        "Bukti otentik penggunaan blanco bermaterai sebagai instrumen kepercayaan politik Rantau Timur.",
        "Sumber cetak GM IV; pada 1685 Panglima Radja menyanggah bahwa Dias hanya sampai ke Kuantan.",
    ),
    (
        "SUR-RNT-1702-01", "RANTAU_TRACK", "RANTAU", 1702, "5 Feb 1702",
        "Radja Soucco Ampat & 4 Geslagten Sungai Pagu (Maleijo, Panij, Tigalaras, Campij)", "PL-SUNGAI_PAGU",
        "Komandan VOC Padang / Salido", "PL-SALIDO",
        "RANTAU_TO_VOC", "BELANDA_TRANSLAAT_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8368, scan 0185–0186", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8368/file/NL-HaNA_1.04.02_8368_0186",
        "presentie van onse vermaagtschapten ... onder t roocken van reuckwercken en benzuin met eede te bevestigen, onderteekent door radja soucco ampat en vier geslagten Maleijo, Panij, Tigalaras, Campij",
        "Surat perjanjian pembesar Sungai Pagu yang dikukuhkan dengan sumpah membakar kemenyan dan dupa (reuckwercken en benzuin) atas nama empat suku.",
        "Memadukan diplomasi tertulis dengan ritus sumpah adat kemenyan khas pedalaman selatan.",
        "HTR terverifikasi (PALEO-003, VERIFIED_MATCH 8368_0186 oleh Muhammad Ikbal 2026-12-26).",
    ),
    (
        "SUR-RNT-1708-01", "RANTAU_TRACK", "RANTAU", 1708, "19 Nov 1708 – 10 Jan 1714",
        "Poetri Djamelang (Opperste Coningin der Manacabers, Pagaruyung)", "PL-PAGARUYUNG",
        "Sultan Kiai Gede & Residen VOC Jambi", "PL-JAMBI",
        "DAREK_TO_VOC", "BELANDA_OBP_HTR", "HTR_UNCHECKED",
        "NA VOC 1.04.02 inv. 8372, scan 0169–0170; inv. 8445, scan 0189; GM VII hlm. 96–97", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8372/file/NL-HaNA_1.04.02_8372_0169",
        "door poetri djamelang opperste Coningin der manacabers affgesonden ... een briefje vande maningcabase Coninginne poetrie djamelang aan zulthan kiaij gede herw:ts gesonden",
        "Jejaring diplomasi Putri Djamilan ke koridor Jambi: utusan Braijan/Nadoor memantau perundingan Kiai Gede–Pringabaya (1708), disusul surat intersesi kepada Sultan Kiai Gede mengenai Radja Ibrahim (1714).",
        "Memperlihatkan jangkauan korespondensi diplomatik Putri Jamilan di Pantai Timur (Batang Hari) sejajar dengan Pantai Barat.",
        "Status HTR_UNCHECKED (NA 8372_0169–0170 & NA 8445_0189) dengan pembanding cetak GM VII hlm. 96–97.",
    ),
    (
        "SUR-RNT-1717-01", "RANTAU_TRACK", "RANTAU", 1717, "15–20 Ags 1717 (diterima Batavia 27 Okt 1717)",
        "Jang Dipertoewan Baginda Poetrie Djamilan (Pagaruyung) via Hadji Abdul Rachman & Nachoda Boeijong", "PL-PAGARUYUNG",
        "Gubernur Willem Moerman & Dewan VOC Malaka", "PL-MALAKA",
        "DAREK_TO_MALAKA", "BELANDA_TRANSLAAT_HTR", "KORPUS_CETAK",
        "NA VOC 1.04.02 inv. 8603, scan 0088–0089 (HTR_UNCHECKED); GM VII hlm. 300–301 (KORPUS_CETAK)", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8603/file/NL-HaNA_1.04.02_8603_0088",
        "komt desen briev van jang diper toewan baginda poetrie djamilan die het hoogste en opperste gebied en Coninglijke heerschappije voerd, binnen de negori: pagar rojong ... mitsdien Djohor en Pagger Rojong, bij voorbeelt maer als een landschap is ... een swart paert en ieder een rottang",
        "Surat penuh Putri Djamilan dari Pagaruyung ke Malaka melalui Hadji Abdul Rachman dan Nachoda Boeijong (disertai hadiah seekor kuda hitam dan 4 batang rotan), menegaskan Johor dan Pagaruyung bagaikan satu negeri serta memprotes serangan orang Bugis.",
        "Menghubungkan diplomasi istana Minangkabau langsung dengan politik maritim Selat Malaka menjelang penaklukan Johor oleh Radja Ketjil (1718).",
        "Penggabungan transkrip penuh HTR NA 8603_0088–0089 (HTR_UNCHECKED) dan saksi cetak GM VII hlm. 300–301.",
    ),
    (
        "SUR-RNT-1758-01", "RANTAU_TRACK", "RANTAU", 1758, "1 Jan 1758 – 11 Nov 1759",
        "Radja Hadil, Dain Cambodia, & Ampat Soekoh's Rembau", "PL-MALAKA",
        "Gubernur VOC Malaka", "PL-MALAKA",
        "RANTAU_TO_MALAKA", "BELANDA_CETAK_CD", "KORPUS_CETAK",
        "CD6 L8075–8140, L8810–8815 & GM XIII L12461–12487", "",
        "contract en brieven tussen Malakka, Linggi en Rombouw met Radja Hadil en de Ampat Soekoh's over den tinhandel van Sirimenanting en onderlinge vrede",
        "Korespondensi dan kontrak antara Malaka, Linggi, dan Rembau dengan Radja Hadil serta Ampat Soekoh mengenai timah Sri Menanti dan perdamaian.",
        "Menunjukkan peran lembaga Ampat Suku di rantau Semenanjung pada pertengahan abad ke-18.",
        "Sumber cetak CD VI & GM XIII.",
    ),

    # PASISIA LANJUTAN DI LUAR BATCH 6 (7)
    (
        "SUR-PAS-1615-01", "PASISIA_EXTENDED", "PASISIA", 1615, "1615 (1024 H)",
        "Sultan Iskandar Muda (Aceh Darussalam)", "PL-ACEH",
        "Raja James I (Inggris)", "PL-SILEBAR",
        "ACEH_TO_EIC", "MELAYU_JAWI_ASLI", "KORPUS_CETAK",
        "MS. Laud Or. b. I (R); biostor-176520.md L1215–1240", "",
        "Surat emas Iskandar Muda ke Raja James I menyebut daerah takluk Barus, Pasaman, Tiku, Priaman, Padang, dan Silebar tanpa Pagaruyung; Tiku–Pariaman disebut negri dusun",
        "Surat emas berkaligrafi Sultan Iskandar Muda kepada Raja James I yang mengklaim pantai barat Sumatra sebagai wilayah maghrib Aceh dan menolak izin dagang Inggris di Tiku–Pariaman.",
        "Naskah asli berhias emas (MS. Laud Or. b. I); nol penyebutan Pagaruyung.",
        "Korpus cetak primer Melayu-Jawi tertua dalam atlas ini (1615).",
    ),
    (
        "SUR-PAS-1673-01", "PASISIA_EXTENDED", "PASISIA", 1673, "20 Jun 1673",
        "Sultan Muhammad Syah (Indrapura)", "PL-INDRAPURA",
        "Gouverneur Generael & Dewan Batavia", "PL-BATAVIA",
        "PASISIA_TO_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1673 hlm. 158–164 (L8140–8435)", "",
        "historische brieff van Sultan Mohammad Cha van Indrapoura verhalende de genealogie met Aetchin, Radja Boedjongh, Radja Malaforcha en den oorsprong van Siri Nara en Panglima Radja",
        "Surat historis panjang Sultan Muhammad Syah yang mengurai asal-usul dinasti Indrapura–Aceh, peran Sri Nara di Salido, serta latar belakang Panglima Radja.",
        "Salah satu surat narasi sejarah paling kaya di Pantai Barat abad ke-17.",
        "Sumber cetak Dagh-Register 1673; melengkapi 6 surat Indrapura pada Batch 6.",
    ),
    (
        "SUR-PAS-1680-01", "PASISIA_EXTENDED", "PASISIA", 1680, "20–24 Agt 1680",
        "Penghulu Padang & Dewan Kota (Nader Verbond)", "PL-PADANG",
        "Komisaris VOC & Utusan Suruaso", "PL-SURUASO",
        "PASISIA_TO_DAREK_VOC", "BELANDA_TERJEMAHAN_DR", "KORPUS_CETAK",
        "DR1680 L41434–41830", "",
        "de ponglous van Padang examineeren het zegel van den brieff uijt Sourouassa en verwerpen alle valsche bevelbrieven en buitensporige jaarlijkse somba",
        "Berita acara Nader Verbond Padang: para penghulu mengaudit materai surat dari Suruaso, menolak surat perintah palsu (valsche bevelbrieven), dan membatasi upeti somba.",
        "Menunjukkan peran aktif penghulu pesisir sebagai auditor keaslian materai surat pedalaman.",
        "Sumber cetak DR 1680.",
    ),
    (
        "SUR-PAS-1686-01", "PASISIA_EXTENDED", "PASISIA", 1686, "18 & 22 Sep 1686",
        "Samuel Potts & Benjamin Bloome (EIC York Fort / Batang Kapas)", "PL-SILEBAR",
        "Dewan EIC & Otoritas Batang Kapas–Indrapura", "PL-BATANG_KAPAS",
        "EIC_TO_PASISIA", "INGGRIS_EIC_ASLI", "KORPUS_CETAK",
        "BL IOR G/35/198 ff. 87–90 (docs/BL_IOR_G_35_198.txt)", "",
        "Bloome writes from York Fort exposing the pretended grant of Baros to Sillebar by one styling himself Raja Manacabo, calling the Batang Capas post mere Bravado against VOC first Possession",
        "Surat internal Inggris (BL IOR G/35/198) yang membongkar kelemahan klaim surat konsesi 'Raja Manacabo' di Batang Kapas–Silebar sebagai sekadar gertakan menghadapi VOC.",
        "Triangulasi arsip Inggris (EIC) terhadap arsip Belanda (NA 8491–8492) pada bulan yang sama.",
        "Korpus cetak/transkripsi arsip British Library; dipisahkan dari catatan resmi VOC.",
    ),
    (
        "SUR-PAS-1694-01", "PASISIA_EXTENDED", "PASISIA", 1694, "25 Jan 1694",
        "Mahorom (Utusan Dato Sirinarra, Agam) & Boekhouder Steur", "PL-PARIAMAN",
        "Gezaghebber Padang & Komandan Pariaman", "PL-AGAM",
        "DAREK_PASISIA_BILATERAL", "BELANDA_OBP_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 1557, scan 0860–0862", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@1557/file/NL-HaNA_1.04.02_1557_0860",
        "de Regent uijt het agamse geberghte mahorom afgesant van den hooft Regent Dato Sirinarra ... belofte wegens den gevlugten slaaf en herstel van rijs en zout pakhuijs tot Priaman",
        "Laporan perundingan utusan Agam (Mahorom, wakil Dato Sirinarra) di Pariaman mengenai pengembalian budak pelarian, pedagang Moor Bengkulu, dan pemulihan gudang beras–garam.",
        "Menghubungkan diplomasi Agam–Pariaman dengan logistik pangan pokok.",
        "HTR terverifikasi (PALEO-001, VERIFIED_MATCH 1557_0860 oleh Muhammad Ikbal 2026-12-26).",
    ),
    (
        "SUR-PAS-1698-01", "PASISIA_EXTENDED", "PASISIA", 1698, "19 Jun 1698",
        "Panglima-radja, Dato Bandhara, Radja d'Ilier, Radja de Padang, & Radja Darat", "PL-PADANG",
        "Kompeni VOC (Akta Bersama CD4 DXCVII)", "PL-PADANG",
        "PASISIA_TO_VOC", "BELANDA_CETAK_CD", "KORPUS_CETAK",
        "CD4 DXCVII L6305–6314", "",
        "acte onderteekent door Panglima-radja, Dato Bandhara Padang, Radja d'Ilier, Radja de Padang en Radja Darat over den peperprijs en de afschaffing van het salimoet-recht",
        "Akta perjanjian bersama Dewan Kota Padang yang meneken penghapusan pungutan salimoet demi kenaikan harga lada — lima pejabat meneken serentak dalam satu dokumen.",
        "Bukti anti-konflasi terkuat bahwa kelima gelar dewan kota Padang adalah jabatan terpisah.",
        "Sumber cetak Corpus Diplomaticum Jilid IV.",
    ),
    (
        "SUR-PAS-1757-01", "PASISIA_EXTENDED", "PASISIA", 1757, "27 Des 1757",
        "Komandan Padang & Lima Penghulu Suku (Panyalai, Magek, Jambak, Tanjuang, Sikumbang)", "PL-PARIAMAN",
        "Dewan VII/VIII Koto & Vorst van Paggerroeijang", "PL-VII_KOTO",
        "PASISIA_DAREK_BILATERAL", "BELANDA_OBP_HTR", "HTR_DIVERIFIKASI_PENELITI",
        "NA VOC 1.04.02 inv. 8553, scan 0209–0210, 0214, 0451", "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@8553/file/NL-HaNA_1.04.02_8553_0209",
        "den bewusten Roervink en Stokebrand Radja Akkat sig aande Generaale hoop afgekomen Berg volkeren off t leger vanden Vorst van Paggerroeijang gescheijden hadde ... vijf ponglous Dato de Paniale, Maget, Dijomba, Ditanjong, Sicombang",
        "Korespondensi mengenai episode Radja Akkat (kandidat bacaan Raja Adat) dan lima penghulu suku di Pakandangan–VIII Koto–Pariaman di tengah mobilisasi pasukan Pagaruyung.",
        "Merekam lima gelar suku secara lengkap dalam satu rangkaian laporan arsip abad ke-18.",
        "HTR terverifikasi (PALEO-013 s.d. PALEO-016, VERIFIED_MATCH oleh Muhammad Ikbal 2026-12-26).",
    ),
]


def _b6_direction(sender_pid: str) -> str:
    return "PASISIA_TO_VOC"


def _extract_b6_labels(items: list) -> str:
    out = []
    for it in items or []:
        if isinstance(it, dict):
            val = it.get("label") or it.get("topic") or it.get("speechAct") or it.get("name") or it.get("code") or ""
            if val:
                out.append(str(val))
        else:
            out.append(str(it))
    return ", ".join(out)


def build_corpus() -> list[list]:
    rows: list[list] = []

    # 1. Import 13 Batch 6 canonical Pasisia letters untouched
    b6 = json.loads(B6_PATH.read_text(encoding="utf-8"))
    for rec in b6["records"]:
        cid = rec["canonicalLetterId"]
        yr, dt_lbl, s_pid, r_pid, summary_id = B6_META_MAP[cid]
        src_corpus = rec.get("sourceCorpus", "Daghregister")
        topics = _extract_b6_labels(rec.get("approvedTopics", []))
        acts = _extract_b6_labels(rec.get("approvedSpeechActs", []))
        verbatim = f"{rec.get('excerptMinimum', '')} ({rec.get('safeTitle', '')})"
        rows.append([
            cid,
            "BATCH_6_FROZEN",
            "PASISIA",
            yr,
            dt_lbl,
            rec.get("sender", ""),
            s_pid,
            rec.get("recipient", ""),
            r_pid,
            _b6_direction(s_pid),
            "BELANDA_TERJEMAHAN_DR" if src_corpus == "Daghregister" else "BELANDA_CETAK_GM",
            "KORPUS_CETAK",
            rec.get("sourceLocator", ""),
            "",
            verbatim,
            f"{summary_id} [Topik B6: {topics}; Tindak tutur: {acts}]",
            "Surat kanonis Batch 6 teradjudikasi (tidak mengubah berkas sumber beku).",
            rec.get("archivalMediationNote", "Korpus cetak resmi VOC."),
            "SURAT_MELAYU_TERJEMAHAN",
        ])

    # 2. Add 30 Darek / Rantau / Extended Pasisia letters
    for item in ADDITIONAL_LETTERS:
        rows.append(list(item) + ["SURAT_MELAYU_TERJEMAHAN"])

    # 2b. Add 21 verbatim Dagh-Register translated Malay letters
    for (lid, zone, yr, d_lbl, snd, s_pid, rcp, r_pid, drc, rel_p, l1, l2, sum_id) in DAGHREGISTER_SPECS:
        snippet = extract_md_snippet(rel_p, l1, l2)
        rows.append([
            lid,
            "DAGHREGISTER_TRANSLAET",
            zone,
            yr,
            d_lbl,
            snd,
            s_pid,
            rcp,
            r_pid,
            drc,
            "BELANDA_TERJEMAHAN_DR",
            "KORPUS_CETAK",
            f"{rel_p}:L{l1}-L{l2}",
            "",
            snippet,
            sum_id,
            "Terjemahan kontemporer sekretariat Kastil Batavia (Dagh-Register).",
            "Korpus cetak resmi VOC; terjemahan Belanda atas surat Melayu asli.",
            "SURAT_MELAYU_TERJEMAHAN",
        ])

    # 2c. Add 37 Corpus Diplomaticum trade contracts & treaties
    for (lid, zone, yr, d_lbl, snd, s_pid, rcp, r_pid, drc, rel_p, l1, l2, sum_id) in CD_CONTRACT_SPECS:
        snippet = extract_md_snippet(rel_p, l1, l2)
        rows.append([
            lid,
            "CORPUS_DIPLOMATICUM",
            zone,
            yr,
            d_lbl,
            snd,
            s_pid,
            rcp,
            r_pid,
            drc,
            "BELANDA_KONTRAK_CD",
            "KORPUS_CETAK",
            f"{rel_p}:L{l1}-L{l2}",
            "",
            snippet,
            sum_id,
            "Instrumen perjanjian/kontrak dagang resmi (Corpus Diplomaticum Neerlando-Indicum).",
            "Teks traktat/kontrak bilateral versi VOC cetak (Heeres/Stapel).",
            "KONTRAK_DAGANG_CD",
        ])

    # 2d. Add Paket 1B + 2B extra DR/GM/HTR letters
    for (lid, zone, yr, d_lbl, snd, s_pid, rcp, r_pid, drc, lang, src_ly, rel_p, l1, l2, sum_id) in EXTRA_ARCHIVE_LETTERS:
        snippet = extract_md_snippet(rel_p, l1, l2)
        rows.append([
            lid,
            "PAKET1_2_ARCHIVE",
            zone,
            yr,
            d_lbl,
            snd,
            s_pid,
            rcp,
            r_pid,
            drc,
            lang,
            src_ly,
            f"{rel_p}:L{l1}-L{l2}",
            "",
            snippet,
            sum_id,
            "Saksi arsip primer (Dagh-Register / Generale Missiven / HTR NL-HaNA).",
            "Ekstraksi langsung dari sumber primer/cetak lokal pada repositori.",
            "SURAT_MELAYU_TERJEMAHAN",
        ])

    # 3. Validate clean fields & zero banned overclaim words
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    for r in rows:
        assert len(r) == len(HEADERS), f"Column mismatch on {r[0]}"
        joined = " ".join(str(x) for x in r)
        m = BANNED_RE.search(joined)
        assert not m, f"Overclaim term {m.group(0)!r} found in {r[0]}"

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        w.writerows(rows)

    return rows


if __name__ == "__main__":
    out = build_corpus()
    from collections import Counter
    z = Counter(r[2] for r in out)
    print(f"Wrote {OUT_CSV} ({len(out)} letters: {dict(z)})")
