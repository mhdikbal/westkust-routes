"""Ekspor data untuk prototipe visualisasi pohon adat (three.js).

Membaca benih terlacak `data/research/adat_tree/adat_tree_seed.json`, memvalidasinya, lalu menulis
`tools/adat_viz/data/viz_data.json` dengan tata letak deterministik:
  - waktu = sumbu vertikal (y), satu satuan per tahun dari YEAR_MIN;
  - garis gelar = kolom; dikelompokkan per GROUPS (pengelompokan tata letak, BUKAN klaim historis);
  - lapisan eksonim VOC (L1) berada di bidang z terpisah dari gelar lokal;
  - pemegang tanpa garis gelar ditambatkan dekat pemegang yang terhubung dengannya.
Tidak ada identitas yang dikonfirmasi; ekspor hanya menyalin bukti dari benih.

Pemakaian: python3 -B tools/adat_viz/export_viz.py   (menulis berkas data di atas)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CLAIMS = ROOT / "data/research/adat_tree/secondary_claims.json"
VOC_AFF = ROOT / "data/research/adat_tree/voc_affiliation.json"
PLACE_CTX = ROOT / "data/research/adat_tree/place_context.json"
ROSTER = ROOT / "data/research/adat_tree/roster_attestations.csv"
POLITICAL = ROOT / "data/research/adat_tree/political_relations.csv"
PLACE_GLOSSES = ROOT / "data/research/adat_tree/place_glosses.json"
AHMAD_SYAH = ROOT / "data/research/adat_tree/ahmad_syah_contexts.csv"
ALLIANCE_PRIMARY = ROOT / "data/research/adat_tree/alliance_primary_evidence.csv"
ALLIANCE_DL = ROOT / "data/research/adat_tree/secondary_alliances_deleeuw1926.csv"
BENDAHARA_OFFICES = ROOT / "data/research/adat_tree/bendahara_offices_evidence.csv"
MELAKA_BENDAHARA = ROOT / "data/research/adat_tree/melaka_bendahara_evidence.csv"
CD_OFFICES_MANUAL = ROOT / "data/research/adat_tree/cd_office_documents_manual.csv"
RANJI_GRAPH_CAND = ROOT / "data/research/adat_tree/ranji_graph_candidates.csv"
TITLE_FORM_CAND = ROOT / "data/research/adat_tree/title_form_candidates.csv"
GRAPH_SRC = ROOT / "data/research/graph/person_place_graph_source.json"
LINIMASA_CSV = ROOT / "data/research/linimasa_events.csv"
CROSSREAD_CSV = ROOT / "data/research/adat_tree/indrapura_line_crossread.csv"
# Tabel penautan eksplisit pembacaan silang garis raja Indrapura (DR1673) ke entitas ranji.
# TITLE:SIRY_NARA = 8 baris; PLACE:REVIER_PAGO = 5 baris (termasuk CR03); 4 baris tidak ditautkan (CR06, CR08, CR09, CR13).
CROSSREAD_LINKS = {
    "CR01": ["TITLE:SIRY_NARA", "PLACE:REVIER_PAGO"],
    "CR02": ["TITLE:SIRY_NARA", "PLACE:REVIER_PAGO"],
    "CR03": ["PLACE:REVIER_PAGO"],
    "CR04": ["TITLE:SIRY_NARA", "PLACE:REVIER_PAGO"],
    "CR05": ["TITLE:SIRY_NARA"],
    "CR06": [],
    "CR07": ["H:RADJA_MAMOELIA_1673"],
    "CR08": [],
    "CR09": [],
    "CR10": ["TITLE:SIRY_NARA", "PLACE:REVIER_PAGO"],
    "CR11": ["TITLE:SIRY_NARA"],
    "CR12": ["H:BENDAHARA_INDRAPURA_SACOMBACK_1673", "H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673"],
    "CR13": [],
    "CR14": ["TITLE:SIRY_NARA"],
    "CR15": ["TITLE:SIRY_NARA"],
}
TIMELINE_VOLUME_MAP = {
    "CD1": "CD1",
    "CD2": "CD2",
    "CD3": "CD3",
    "CD4": "CD4",
    "CD5": "CD5",
    "CD6": "CD6",
    "DR1640-1641": "1640-1641",
    "DR1647-1648": "1647-1648",
    "DR1663": "1663",
    "DR1664": "1664",
    "DR1666-1667": "1666-1667",
    "DR1673": "1673",
    "DR1681": "1681",
    "GM04": "gm-vol04-05",
    "GM05": "gm-vol04-05",
    "GM06": "GM6",
    "GM07": "GM7",
    "GM08": "GM8",
    "GM09": "GM9",
    "GM10": "GM10",
    "GM14": "GM14",
    "NA1557": "1557",
    "NA7531": "7531",
    "NA7536": "7536",
    "NA7612": "7612",
    "NA7619": "7619",
    "NA7654": "7654",
    "NA7936": "7936",
    "NA8083": "8083",
    "NA8364": "8364",
    "NA8365": "8365",
    "NA8366": "8366",
    "NA8368": "8368",
    "NA8377": "8377",
    "NA8436": "8436",
    "NA8488": "na-8488",
    "NA8490": "8490",
    "NA8491": "8491",
    "NA8492": "8492",
    "NA8493": "8493",
    "NA8494": "8494",
    "NA8495": "8495",
    "NA8496": "8496",
    "NA8498": "8498",
    "NA8499": "8499",
    "NA8500": "8500",
    "NA8501": "8501",
    "NA8502": "8502",
    "NA8503": "8503",
    "NA8504": "8504",
    "NA8505": "8505",
    "NA8506": "8506",
    "NA8509": "8509",
    "NA8514": "8514",
    "NA8515": "8515",
    "NA8518": "8518",
    "NA8520": "8520",
    "NA8526": "8526",
    "NA8527": "8527",
    "NA8528": "8528",
    "NA8531": "8531",
    "NA8533": "8533",
    "NA8535": "8535",
    "NA8539": "8539",
    "NA8541": "8541",
    "NA8543": "8543",
    "NA8545": "8545",
    "NA8547": "8547",
    "NA8548": "8548",
    "NA8552": "8552",
    "NA8553": "8553",
    "NA8556": "8556",
    "NA8557": "8557",
    "NA8564": "8564",
    "NA8565": "8565",
    "NA8569": "8569",
    "NA8577": "8577",
    "NA8580": "8580",
    "NA8589": "8589",
}
GRAPH_V2_DATA = ROOT / "tools/graph_v2/web/data/graph_v2_data.json"
OUT = ROOT / "tools/adat_viz/data/viz_data.json"
MATH_PACK_OUT = ROOT / "tools/adat_viz/data/math_pack.json"
_LAST_MATH_PACK = None
YEAR_MIN, YEAR_MAX = 1600, 1799
Z_ATTEST = 3.0
Z_LOCAL, Z_EXONYM = 0.0, -8.0
COL_GAP, GROUP_GAP = 4.0, 6.0
NOTICE = ("Pohon adat kandidat dari sumber VOC. Garis gelar bukan orang; pemegang adalah atestasi pada satu waktu. "
          "Tautan 'mungkin sama' dan alias bukan identitas; tidak ada identitas yang dikonfirmasi. "
          "Istilah kerabat Belanda adalah lapisan sumber, bukan silsilah adat terkonfirmasi.")
# Pengelompokan tata letak (wilayah atestasi utama). Garis gelar baru WAJIB ditambahkan di sini (dijaga tes).
GROUPS = [
    ("MINANGKABAU", "Minangkabau (pedalaman)", ["TITLE:ACHMET_CHIA_MINANGKABAU", "TITLE:KEYSER_MINANCABO", "TITLE:CONINCK_MINANCABO"]),
    ("LINTAS", "Rumus dan garis lintas tempat", ["TITLE:JANG_DE_PERTUAN", "TITLE:POETY", "TITLE:MAMOULIA", "TITLE:BENDAHARA"]),
    ("INDRAPURA", "Indrapura", ["TITLE:RADJA_MALAFARCHA", "TITLE:RADJA_MANSOR_CHIA", "TITLE:RADJA_BESAER",
                                 "TITLE:KONINCQ_VAN_INDRAPOERA", "TITLE:KEYSER_INDRAPOERA", "TITLE:RADJA_PARAMPOWAN"]),
    ("PAINAN", "Painan dan Sillida (Banda X)", ["TITLE:SAMPORNA", "TITLE:RADJA_PANJANG", "TITLE:RADJA_CARBOU", "TITLE:SIRY_NARA", "TITLE:RADJA_NANGSATTI"]),
    ("PADANG_UTARA", "Padang, Priaman, Tiku, Barus", ["TITLE:MAHARADJA_NENDA_PRIAMAN", "TITLE:PANGLIMA_RADJA_PADANG", "TITLE:PANGLIMA_TSIAYA_RADJA", "TITLE:PANGLIMA_ACEH_PESISIR", "TITLE:RADJA_SWARRA", "TITLE:SIRI_NARA_PESISIR_UTARA", "TITLE:TOMMONGON_PESISIR_UTARA"]),
    ("PESISIR_LAIN", "Pesisir lain / tempat tak tentu", ["TITLE:PENGHULU_PONGLOU", "TITLE:MANTRI", "TITLE:REGENT"]),  # jabatan kolektif 1700-1790 (lintas tempat)
]
# Pemetaan tempat atestasi roster ke kelompok tata letak (pola ejaan sumber; urutan penting).
PLACE_GROUPS = [
    ("INDRAPURA", r"indra|indera|majut|menjut|manjut|batan?g?\s*-?capas|bantaen|ajer\s*hadj|ayer\s*haji|corin|crintj|kerinc|korint"),
    ("PAINAN", r"pa[iy]n[ae]n|pienen|pynang|pynen|peynang|paijnang|pajenan|payenang|sill?ida|selida|salida|bunga|bong[ae]|banda|songy|sungai\s*pagu|pagou|ba[yj]ang|tarus|troes|trous|chinco|sinco"),
    ("PADANG_UTARA", r"padang|cott?a\s*-?t[ae]ng|cotat|koto|pauw|pauh|pr[iy]?aman|pariaman|ti[ck]+o|tiku|ticou|calip|galiff|pasaman|baros|barus|sinckel|singkel|bangis"),
]


# Tempat kanonik untuk menunjukkan lokasi pemegang dan atestasi (pola ejaan sumber; urutan = prioritas bila posisi sama).
# Glosa berstatus HYPOTHESIS_RESEARCHER mengikuti catatan tempat benih; bukan temuan sumber.
PLACE_DEFS = [
    ("PLACE:BONGA_PASSAN", "Bonga Passan", r"bong[ae]\s*-?pas+an|bunga\s*pasang|bungo\s*pasang",
     "Bungo Pasang, kawasan Salido dalam Federasi Banda X (Banda Sapuluh), menurut peneliti", "HYPOTHESIS_RESEARCHER"),
    ("PLACE:COTTATENGA", "Cottatenga", r"cott?a\s*-?t[ae]ng|cotat|cota\s*tenga|kota\s*teng|koto",
     "Koto Tangah (kini kecamatan di Kota Padang), menurut peneliti", "HYPOTHESIS_RESEARCHER"),
    ("PLACE:SILLIDA", "Sillida / Salida", r"[sz]ill?[ie]da|selida|sileda|salida|salido|cillida", "Salido (Banda X); ejaan sumber Sillida/Selida/Salida", "SUMBER"),
    ("PLACE:MENJUTA", "Menjuta / Majuta", r"menj?utt?a|mandj?utt?a|manjutt?a|ma?j[ul]+[tl][tl]?[ae]|muko-?muko", "Menjuta (ejaan sumber); Majutte dicatat 'Muko-Muko?' oleh pembaca, belum pasti", "SUMBER"),
    ("PLACE:BATANGCAPAS", "Batangcapas", r"bat+an?g?\s*-?[ck]app?as|bantaen\s*capas|bantancapas",
     "Batang Kapas (Pesisir Selatan, negari terkemuka 10 Bandar / Sapuluah Buah Banda & de spijskamer van de Zuijd); ejaan sumber Batancapas/Batang Capas/Battang Cappas", "SUMBER"),
    ("PLACE:PAINAN", "Painan", r"pa[iy]n[ae]n|pienen|pynang|pynen|peynang|paijnang|pajenan|payenang|pajnan|4\s*kwartier",
     "Painan; varian sumber Paijnang, Pienen, Pynen, Pajenan", "SUMBER"),
    ("PLACE:PADANG", "Padang", r"padang(?!\s*(?:sibusuk|siboessoe))|padaug|padatig", "Padang", "SUMBER"),
    ("PLACE:PRIAMAN", "Priaman / Pariaman", r"pr[iy]?aman|pariaman|priamon", "Pariaman; ejaan sumber Priaman", "SUMBER"),
    ("PLACE:TIKU", "Tiku", r"ty?[ck]+ou?|ti[ck]+ou?|tiku|tico|chalif|calip|galiff|bandaer\s*cal|bandhaer\s*gal", "Tiku; 'Bandar Chaliepha/Galiffa' = Tiku menurut catatan kaki penerjemah", "SUMBER"),
    ("PLACE:SURUASO", "Suruaso / Saruaso", r"suruas+o|saruas+o|soeroeas+o",
     "Suruaso (Saruaso), pusat salah satu cabang keluarga penguasa Minangkabau (bergantian dengan Pagarujung sekitar 1680); Putri Djamilan = gelar ibu para penguasa kedua tempat (catatan editor GM VII, baris 859 dan 4516); 'Surasoan' tidak termasuk (gelar kehormatan Banten)", "SUMBER"),
    ("PLACE:LIMO_KAUM", "Limo Kaum (limo kouwen / Limacaon)", r"lim[oa]\s*k[ao]uw?e?n|limacaon|limakaum|limo\s*kaum",
     "Limo Kaum (pedalaman Tanah Datar), disebut 'limo kouwen' yang menjaga perimbangan ('het tegen wigt') terhadap Minangkabau-Suruaso (NA 8492 f.0068, 1687) dan berseteru dengan Suruaso pada 1721 (GM VII)", "SUMBER"),
    ("PLACE:SUNGAI_TARAP", "Sungai Tarap", r"(?:sungai|sungei|songy|songey|soungy|soengai)\s*tara[pb]|(?:songy|soungy|songij|iongij)\s*tr?o?a[pb]",
     "Sungai Tarap, pusat Bandaharo/Tuanku Tilah, yang pertama dari empat pembesar kerajaan Minangkabau (Basa Ampek Balai); 4 km di utara Batu Sangkar (catatan editor GM VII baris 4799-4801, GM IV baris 24840)", "SUMBER"),
    ("PLACE:SUNGAI_PAGU", "Sungai Pagu", r"songy|songey|sungai\s*pagu|pagou|zongipago", "Sungai Pagu; ejaan sumber Songy Pagou, Songy Pagy (glosa peneliti 16 Des 2026)", "SUMBER"),
    ("PLACE:SIGUNTUR", "Siguntur (Segoentor)", r"(?!.*(?:dharmasraya|batang\s*hari|sitiung))(?:s[ei]go[eu]nt[eo]u?r|siguntur|pegoeintour|sagounter|regontor|higontor)",
     "Siguntur (ejaan sumber Segoentor/Sigountor/Sigoentor), wilayah Pesisir Selatan di atas Tarusan (dipisahkan tegas dari Kerajaan Siguntur Dharmasraya di Hulu Batang Hari)", "SUMBER"),
    ("PLACE:TARUSAN", "Tarusan", r"tarus|troes+an|trous+an|troessang|trusan|trou?sh?an", "Tarusan; ejaan sumber Troessangh", "SUMBER"),
    ("PLACE:BAYANG", "Bayang", r"b[aq][yj]ang", "Bayang", "SUMBER"),
    ("PLACE:INDRAPURA", "Indrapura", r"[iïf]?ndra\s*-?\s*p[a-z]{0,3}r|indera", "Indrapura; ejaan sumber Indrapoura/Indrapoera", "SUMBER"),
    ("PLACE:BAROS", "Barus (Baros)", r"baros|barus", "Barus; ejaan sumber Baros", "SUMBER"),
    ("PLACE:SINGKIL", "Singkil", r"sinckel|singkel|singkil", "Singkil / Sinckel (korpus VOC & kontrak pesisir utara)", "SUMBER"),
    ("PLACE:NATAL", "Natal", r"\bnatal\b|\bnatter\b", "Natal / Natter (persaingan dagang pantai barat utara & kontrak 1760)", "SUMBER"),
    ("PLACE:AIR_BANGIS", "Air Bangis", r"a[iy][eo]?r\s*-?\s*bang[iy]s|aijerbangij", "Air Bangis (pos pesisir utara & niaga minyak/lada)", "SUMBER"),
    ("PLACE:AIR_HAJI", "Air Haji", r"air\s*haji|airha\(\^i|aijerhadja", "Air Haji (Aijerhadja, paksi selatan Banda Sapuluah)", "SUMBER"),
    ("PLACE:SILEBAR", "Silebar", r"sillebar|silebar|celebar", "Silebar (batas selatan formula Baros–Silebar & krisis EIC–Banten)", "SUMBER"),
    ("PLACE:AGAM", "Agam", r"agammers|agamse|agamsche|loeboe\s*agamm?e?|saloeboe\s*agam|selveboe\s*agam|loubou\s*agam|\bvan\s+agg?am\b|\buijt\s+agg?am\b|\bagam\b(?!ath|etchia)",
     "Agam (Luhak Darek di atas Tiku–Pariaman; tambang emas, garam, beras, kapas & 5 nagari Agam 1676–1780)", "SUMBER"),
    ("PLACE:BATIPUAH", "Batipuah", r"\bb[ae]tip[ou]e?h?|\bbatinpoe|\bbalipoe|saboe\s+andalas|sompoe\s+malala",
     "Batipuah (poros 4 hoofdregenten & 7+7 regent; Sabu–Andaleh hingga Sumpur–Malalo 1686–1713)", "SUMBER"),
    ("PLACE:V_KOTO", "V Koto (Lima Cotta)", r"lima\s*c[oa]tt?a|\bv\s*koto\b",
     "V Koto (Lima Cotta), wilayah penyangga Pariaman–Agam (Soutan Jbrahim 1714 & sengketa pasar 1726)", "SUMBER"),
    ("PLACE:VII_KOTO", "VII Koto (Toedjoe Cottas)", r"toedj[ou]e?\s*[ck]ott?a|toesjoe\s*cotta|tousjou\s*cotta|toije\s*kotta|\bvii\s*koto\b",
     "VII Koto (Toedjoe Cottas / Pakandangan), penyangga antara Pariaman dan Agam", "SUMBER"),
    ("PLACE:IX_KOTO", "VIII–IX Koto (Salappan & Sambilang Cottas)", r"samb[ie]+lang\s*c[oa]tt?a|salappan\s*cotta|\bix\s*koto\b",
     "VIII–IX Koto (Salappan & Sambilang Cottas), koridor naik Pariaman–Batipuah–Agam", "SUMBER"),
    ("PLACE:DANAU", "Danau (Maninjau)", r"\bdann?auw(?:ers)?\b|danau\s*maninjau",
     "Danau Maninjau (Dannauw), sekutu Agam menyerang pos Tiku (Mei 1759)", "SUMBER"),
    ("PLACE:PAGARUYUNG", "Pagaruyung", r"\bpagaruyung\b|sumpur\s*kudus|\bsompoe\b(?!\s*malala)|\bbuo\b|\bboeo\b|padang\s*sibusuk|padang\s*siboessoe|sumanik|soemanik",
     "Pagaruyung & poros Darek Inti (termasuk Sumpur Kudus/Sompoe, Buo/Boeo, Padang Sibusuk, Sumanik)", "SUMBER"),
    ("PLACE:MINANGKABAU", "Minangkabau (pedalaman)", r"man[ia]c\w*ab|maning\w*ab|minang\w*ab|manincab|m[ea]nang\w*[ck]ab|pagar|pagaroy|pagaru", "Minangkabau (pedalaman); ejaan sumber Manicabo/Maningcabo", "SUMBER"),
    ("PLACE:BANDAR_X", "Bandar X",
     r"thien\s+bandaer|10\s+bandaer|sapoula\s+boa|sapuluh|10\s+bant?hars|thien\s+handel|10\s+handel|10\s+negotie|4\s+steden\s+en\s+10|4\s+negoryen|4\s+negereyen|4\s+coningen\s+van\s+de\s+thi"
     r"|lakith?[ae]n(?!\s*/\s*bong)|lakitay|a[iy]?j?e?r\s*-?had[gj]|[ck]ambang|pal[ae]ng[ei]y|pelangij|plangley|pengashan|pangasan|songeytouna|zongij\s*toenoe|sungai\s*tunu|stoeno|spoeno|telho|s[ck]?hi?erante|serante",
     "Bandar X: sepuluh bandar antara Indrapura dan Padang di bawah empat Koning (DR1663 L4488-4525; Wells 1976 hlm. 75). Nama bandar diambil dari daftar DR1663 L4491-4502; 'Serante' dicocokkan dengan Schierante (ejaan berbeda, kepercayaan sedang)", "SUMBER"),
    ("PLACE:KUBUANG_TIGO_BALEH", "Kubuang Tigo Baleh", r"tigablas|tiga\s*blas|13\s*kota|\btello\b|\bsolock\b|\bgougo\b|siero[mn]?kam|kapayang|tchoupac|moorha\s*panas|\banou\b|\btalang\b|kubuang|cubuang",
     "Kubuang Tigo Baleh, wilayah pedalaman; arsip VOC menulis 'tiga blas kota' (Tigablas Cotas)", "HYPOTHESIS_RESEARCHER"),
    ("PLACE:LUBUK_ALUNG", "Lubuk Alung (Loubou-Alang)", r"l[ou]+[be]+[ou]+k?\s*-?\s*al[aou]n?g|lubuk\s*alam|louboualong",
     "Lubuk Alung (ejaan sumber Loubou-Alang/Sintoe Louboualong), utara Padang (keputusan peneliti 16 Des 2026)", "SUMBER"),
    ("PLACE:PAUH", "Pauw / Pauh", r"pa+e?uw|pauh|paoeh", "Pauw (ejaan sumber); kemungkinan Pauh, identifikasi belum diverifikasi", "SUMBER"),
    ("PLACE:PASAMAN", "Pasaman / Passaman", r"pa+ssaman|pasaman|patiou?pangen|patiopangen", "Pasaman (ejaan sumber Passaman/Patioupangen)", "SUMBER"),
    ("PLACE:ULAKAN", "Ulakan", r"ulakan|olakan|ou?lacc?[ak]n?|ulaka\b|vlakan", "Ulakan (dekat Priaman menurut Wells 1970 hlm. 60)", "SUMBER"),
    ("PLACE:KERINCI", "Kerinci (Corincien / Corintise)", r"corin\w*|crintj\w*|kerinc\w*|korint\w*",
     "Kerinci; ejaan sumber Corincien, Corintise gebergte, Corintsche, Crintjesse, Corintijs gebergte", "SUMBER"),
    ("PLACE:SIAK_KUANTAN", "Siak, Patapahan, Kampar & Hulu Batang Hari", r"patapahan|petapahan|\bsiak\b|\bsijak\b|\bkampar\b|\bkuantan\b|lima\s*puluh|dharmasraya|batang\s*hari|sitiung",
     "Koridor Rantau Timur (Lima Puluh Kota–Patapahan–Kampar–Siak–Kuantan & Hulu Batang Hari: Siguntur Dharmasraya, Sitiung)", "SUMBER"),
    ("PLACE:LUAR", "Di luar pesisir barat (Indragiri, Aceh, Jambi)", r"andragiry|indragiri|jambi|atjeh|aceh|atchin|amanack|\bmanna\b", "Tempat di luar jalur pesisir barat dan pedalaman Minangkabau; dipisah, bukan dibuang", "SUMBER"),
    ("PLACE:UMUM", "Pesisir barat (tempat tak tentu)", r"$^", "Sebutan umum 'Pantai Barat' atau tempat tidak dinyatakan", "SUMBER"),
]


# Tata letak klaster: 5 Zona Geografis × 3 jalur kedalaman Z (z=+4 Pasisia & Pulau, z=-8 Darek, z=-18 Rantau Timur & Eksternal).
ZONES = [
    {"id": "PASISIA_UTARA", "label": "Pasisia Utara", "z": 4},
    {"id": "PASISIA_TENGAH", "label": "Pasisia Tengah", "z": 4},
    {"id": "ENKLAVE_SELATAN", "label": "Enklave & Selatan", "z": 4},
    {"id": "DAREK", "label": "Darek / Pedalaman", "z": -8},
    {"id": "RANTAU_LUAR", "label": "Rantau Timur & Luar", "z": -18},
]

EXTRA_GRAF_V2_PLACES = [
    ("PLACE:NIAS", "Pulau Nias", "Pulau Nias (7 traktat Vaandrig Sas 1693 & rantai pasok budak)", "KORPUS_CETAK", "PL-NIAS"),
    ("PLACE:PULAU_CINGKUK", "Pulau Cingkuk", "Pulau Cingkuk (Poulo Chinco, loji berbenteng & pelabuhan enclave Salido)", "KORPUS_CETAK", "PL-PULAU_CINGKUK"),
    ("PLACE:TAMBANG_SALIDO", "Tambang Emas Salido", "Tambang Emas Salido (Sillida Mijn, 1680–1738)", "KORPUS_CETAK", "PL-TAMBANG_SALIDO"),
    ("PLACE:KROONENBURG", "Pos Kroonenburg", "Pos Kroonenburg (pos penjagaan pasca-likuidasi Salido 1721–1742)", "HTR_UNCHECKED", "PL-KROONENBURG"),
    ("PLACE:KAMBANG", "Kambang", "Kambang (koridor keluar emas Sungai Pagu & Banda Sapuluah)", "KORPUS_CETAK", "PL-KAMBANG"),
    ("PLACE:TIGA_LURAH_TAPAN", "Tiga Lurah (Tapan–Lunang–Silaut)", "Tiga Loeras / Tappang (penyangga selatan di luar Basa Ampek Balai)", "HTR_UNCHECKED", "PL-TIGA_LURAH_TAPAN"),
    ("PLACE:PADANG_GANTING", "Padang Ganting", "Padang Ganting (Tuan Kadi & doktrin kesetaraan kuasa 'een gelijck gesag' 1702)", "HTR_UNCHECKED", "PL-PADANG_GANTING"),
    ("PLACE:ACEH", "Aceh", "Kesultanan Aceh (panglima pesisir barat pra-1663 & Surat Emas 1615)", "KORPUS_CETAK", "PL-ACEH"),
    ("PLACE:INDERAGIRI", "Inderagiri", "Inderagiri (koridor Rantau Timur: Soltan Pagaroyongh 10 Mei 1641)", "KORPUS_CETAK", "PL-INDERAGIRI"),
    ("PLACE:JAMBI", "Jambi", "Jambi (koridor hulu Batang Hari: Radja Pagger Oedjong 1663 & Zulthan Califatoela 1679)", "KORPUS_CETAK", "PL-JAMBI"),
    ("PLACE:MALAKA", "Malaka", "Malaka (poros VOC Malaka, Rembau, & Radja Ketjil 1717–1785)", "KORPUS_CETAK", "PL-MALAKA"),
    ("PLACE:BATAVIA", "Batavia", "Batavia (markas besar VOC, pengadilan & tujuan deportasi budak)", "KORPUS_CETAK", "PL-BATAVIA"),
    ("PLACE:MADAGASKAR", "Madagaskar", "Madagaskar (asal pelayaran budak Binnewijsend 1732 & 't Huijs ten Donk 1733)", "KORPUS_CETAK", "PL-MADAGASKAR"),
    ("PLACE:AMBON", "Ambon", "Ambon (lokasi emansipasi Dina van Padang 1782)", "HTR_DIVERIFIKASI_PENELITI", "PL-AMBON"),
]
EXTRA_GV2_PROJECTION_PIDS = {
    "PL-AGAM": "PLACE:AGAM",
    "PL-BATIPUAH": "PLACE:BATIPUAH",
    "PL-V_KOTO": "PLACE:V_KOTO",
    "PL-VII_KOTO": "PLACE:VII_KOTO",
    "PL-IX_KOTO": "PLACE:IX_KOTO",
    "PL-DANAU": "PLACE:DANAU",
    "PL-PASAMAN": "PLACE:PASAMAN",
    "PL-SINGKIL": "PLACE:SINGKIL",
    "PL-NATAL": "PLACE:NATAL",
    "PL-AIR_BANGIS": "PLACE:AIR_BANGIS",
    "PL-AIR_HAJI": "PLACE:AIR_HAJI",
    "PL-SILEBAR": "PLACE:SILEBAR",
    "PL-PAGARUYUNG": "PLACE:PAGARUYUNG",
    "PL-SIAK_KUANTAN": "PLACE:SIAK_KUANTAN",
}

PLACE_ZONE = {
    "PLACE:SINGKIL": "PASISIA_UTARA", "PLACE:BAROS": "PASISIA_UTARA", "PLACE:NATAL": "PASISIA_UTARA",
    "PLACE:AIR_BANGIS": "PASISIA_UTARA", "PLACE:PASAMAN": "PASISIA_UTARA", "PLACE:TIKU": "PASISIA_UTARA",
    "PLACE:ULAKAN": "PASISIA_UTARA", "PLACE:PRIAMAN": "PASISIA_UTARA", "PLACE:LUBUK_ALUNG": "PASISIA_UTARA",
    "PLACE:NIAS": "PASISIA_UTARA",
    "PLACE:COTTATENGA": "PASISIA_TENGAH", "PLACE:PADANG": "PASISIA_TENGAH", "PLACE:PAUH": "PASISIA_TENGAH",
    "PLACE:TARUSAN": "ENKLAVE_SELATAN", "PLACE:SIGUNTUR": "ENKLAVE_SELATAN", "PLACE:BAYANG": "ENKLAVE_SELATAN",
    "PLACE:SILLIDA": "ENKLAVE_SELATAN", "PLACE:PULAU_CINGKUK": "ENKLAVE_SELATAN", "PLACE:TAMBANG_SALIDO": "ENKLAVE_SELATAN",
    "PLACE:KROONENBURG": "ENKLAVE_SELATAN", "PLACE:PAINAN": "ENKLAVE_SELATAN", "PLACE:BONGA_PASSAN": "ENKLAVE_SELATAN",
    "PLACE:BANDAR_X": "ENKLAVE_SELATAN", "PLACE:BATANGCAPAS": "ENKLAVE_SELATAN", "PLACE:KAMBANG": "ENKLAVE_SELATAN",
    "PLACE:AIR_HAJI": "ENKLAVE_SELATAN", "PLACE:INDRAPURA": "ENKLAVE_SELATAN", "PLACE:TIGA_LURAH_TAPAN": "ENKLAVE_SELATAN",
    "PLACE:MENJUTA": "ENKLAVE_SELATAN", "PLACE:SILEBAR": "ENKLAVE_SELATAN",
    "PLACE:PAGARUYUNG": "DAREK", "PLACE:MINANGKABAU": "DAREK", "PLACE:SURUASO": "DAREK", "PLACE:AGAM": "DAREK", "PLACE:DANAU": "DAREK",
    "PLACE:V_KOTO": "DAREK", "PLACE:VII_KOTO": "DAREK", "PLACE:IX_KOTO": "DAREK",
    "PLACE:SUNGAI_TARAP": "DAREK", "PLACE:LIMO_KAUM": "DAREK", "PLACE:BATIPUAH": "DAREK",
    "PLACE:PADANG_GANTING": "DAREK", "PLACE:KUBUANG_TIGO_BALEH": "DAREK", "PLACE:SUNGAI_PAGU": "DAREK",
    "PLACE:KERINCI": "DAREK",
    "PLACE:ACEH": "RANTAU_LUAR", "PLACE:INDERAGIRI": "RANTAU_LUAR", "PLACE:JAMBI": "RANTAU_LUAR",
    "PLACE:SIAK_KUANTAN": "RANTAU_LUAR", "PLACE:MALAKA": "RANTAU_LUAR", "PLACE:BATAVIA": "RANTAU_LUAR",
    "PLACE:MADAGASKAR": "RANTAU_LUAR", "PLACE:AMBON": "RANTAU_LUAR", "PLACE:LUAR": "RANTAU_LUAR",
    "PLACE:UMUM": "RANTAU_LUAR",
}

PLACE_GRAF_V2_ID = {
    "PLACE:BONGA_PASSAN": "PL-BUNGO_PASANG", "PLACE:COTTATENGA": "PL-KOTO_TANGAH", "PLACE:SILLIDA": "PL-SALIDO",
    "PLACE:MENJUTA": "PL-MANJUTO", "PLACE:BATANGCAPAS": "PL-BATANG_KAPAS", "PLACE:PAINAN": "PL-PAINAN",
    "PLACE:PADANG": "PL-PADANG", "PLACE:PRIAMAN": "PL-PARIAMAN", "PLACE:TIKU": "PL-TIKU",
    "PLACE:SURUASO": "PL-SURUASO", "PLACE:LIMO_KAUM": "PL-LIMO_KAUM", "PLACE:SUNGAI_TARAP": "PL-SUNGAI_TARAB",
    "PLACE:SUNGAI_PAGU": "PL-SUNGAI_PAGU", "PLACE:SIGUNTUR": "PL-SIGUNTUR", "PLACE:TARUSAN": "PL-TARUSAN",
    "PLACE:BAYANG": "PL-BAYANG", "PLACE:INDRAPURA": "PL-INDRAPURA", "PLACE:BAROS": "PL-BAROS",
    "PLACE:MINANGKABAU": "PL-PAGARUYUNG", "PLACE:BANDAR_X": "PL-BANDA_SAPULUAH",
    "PLACE:KUBUANG_TIGO_BALEH": "PL-XIII_KOTO", "PLACE:LUBUK_ALUNG": "PL-LUBUK_ALUNG", "PLACE:PAUH": "PL-PAUH",
    "PLACE:PASAMAN": "PL-PASAMAN", "PLACE:ULAKAN": "PL-ULAKAN", "PLACE:KERINCI": "PL-KERINCI",
    "PLACE:AGAM": "PL-AGAM", "PLACE:BATIPUAH": "PL-BATIPUAH", "PLACE:V_KOTO": "PL-V_KOTO",
    "PLACE:VII_KOTO": "PL-VII_KOTO", "PLACE:IX_KOTO": "PL-IX_KOTO", "PLACE:DANAU": "PL-DANAU",
    "PLACE:LUAR": "PL-BATAVIA", "PLACE:UMUM": "PL-PADANG",
    "PLACE:PAGARUYUNG": "PL-PAGARUYUNG", "PLACE:SIAK_KUANTAN": "PL-SIAK_KUANTAN",
    **{pid: gid for pid, _, _, _, gid in EXTRA_GRAF_V2_PLACES},
}

PLACE_SLOTS = {
    # Jalur 1: Pasisia & Pulau (z = +4) — Utara -> Tengah -> Selatan
    "PLACE:SINGKIL": (-18, 4), "PLACE:BAROS": (-10, 4), "PLACE:NATAL": (-4, 4), "PLACE:AIR_BANGIS": (2, 4),
    "PLACE:PASAMAN": (8, 4), "PLACE:TIKU": (14, 4), "PLACE:ULAKAN": (20, 4), "PLACE:PRIAMAN": (26, 4),
    "PLACE:LUBUK_ALUNG": (32, 4), "PLACE:NIAS": (-14, 9),
    "PLACE:PADANG": (38, 4), "PLACE:PAUH": (44, 4), "PLACE:COTTATENGA": (50, 4),
    "PLACE:TARUSAN": (56, 4), "PLACE:SIGUNTUR": (62, 4), "PLACE:BAYANG": (68, 4),
    "PLACE:PAINAN": (74, 4), "PLACE:BANDAR_X": (80, 4), "PLACE:SILLIDA": (86, 4),
    "PLACE:PULAU_CINGKUK": (86, 9), "PLACE:TAMBANG_SALIDO": (92, 4), "PLACE:KROONENBURG": (98, 4),
    "PLACE:BONGA_PASSAN": (104, 4), "PLACE:BATANGCAPAS": (110, 4), "PLACE:KAMBANG": (116, 4),
    "PLACE:AIR_HAJI": (122, 4), "PLACE:INDRAPURA": (128, 4), "PLACE:TIGA_LURAH_TAPAN": (134, 4),
    "PLACE:MENJUTA": (140, 4), "PLACE:SILEBAR": (146, 4),
    # Jalur 2: Darek / Pedalaman (z = -8) & Penyangga (z = -2)
    "PLACE:DANAU": (10, -8), "PLACE:V_KOTO": (14, -2), "PLACE:VII_KOTO": (20, -2), "PLACE:IX_KOTO": (26, -2),
    "PLACE:AGAM": (18, -8), "PLACE:BATIPUAH": (26, -8), "PLACE:SUNGAI_TARAP": (34, -8), "PLACE:LIMO_KAUM": (42, -8),
    "PLACE:SURUASO": (50, -8), "PLACE:PAGARUYUNG": (58, -8), "PLACE:MINANGKABAU": (66, -8),
    "PLACE:PADANG_GANTING": (74, -8), "PLACE:KUBUANG_TIGO_BALEH": (82, -8),
    "PLACE:SUNGAI_PAGU": (94, -8), "PLACE:KERINCI": (110, -8),
    # Jalur 3: Rantau Timur & Eksternal (z = -18)
    "PLACE:ACEH": (-14, -18), "PLACE:SIAK_KUANTAN": (22, -18), "PLACE:MALAKA": (36, -18),
    "PLACE:INDERAGIRI": (52, -18), "PLACE:JAMBI": (68, -18), "PLACE:BATAVIA": (84, -18),
    "PLACE:MADAGASKAR": (100, -18), "PLACE:AMBON": (114, -18),
    "PLACE:LUAR": (128, -18), "PLACE:UMUM": (156, -18),
    "PLACE:ANAK_SUNGAI": (136, 4),
}
GOLDEN = 2.399963229728653


# Varian ejaan tempat yang terbukti pada korpus (daftar tertulis; bukan hasil pencocokan pola).
PLACE_VARIANTS = {
    "PLACE:PAINAN": ["Painan", "Paijnang (CD2)", "Pienen", "Pynen", "Pynang", "Pajenan", "Peynang"],
    "PLACE:COTTATENGA": ["Cottatenga", "Cotatenga", "Cotta Tenga", "Cota Tenga", "Cottatengers (penduduk)"],
    "PLACE:BONGA_PASSAN": ["Bonga Passan"],
    "PLACE:SILLIDA": ["Sillida", "Selida", "Sileda", "Salida"],
    "PLACE:TIKU": ["Tiku", "Ticou", "Tico", "Bandaer Calipha", "Bandhaer Galiffa"],
    "PLACE:MENJUTA": ["Menjuta", "Manjuta", "Majutte", "Majuta"],
    ("PLACE:INDRAPURA"): ["Indrapura", "Indrapoura", "Indrapoera", "Indrapouri"],
    "PLACE:BATANGCAPAS": ["Batang Capas", "Batancapas", "Batangcapas", "Battang Cappas", "Batang kappar"],
    "PLACE:SUNGAI_PAGU": ["Sungai Pagu", "Songy Pagou", "Songy Pagy", "Zongipago", "Songipagou", "Songe pagoe", "songij pago"],
    "PLACE:LIMO_KAUM": ["Limo Kaum", "limo kouwen", "Limacaon", "Limakaum"],
    "PLACE:KERINCI": ["Corincien", "Corintise gebergte", "Corintsise gebergte", "Corintsche", "Crintjesse", "Corintijs gebergte"],
}


def _place_of(*texts):
    text = " ".join(t for t in texts if t).lower()
    best = None
    for pid, _, pat, _, _ in PLACE_DEFS:
        m = re.search(pat, text)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), pid)
    return best[1] if best else "PLACE:UMUM"


def _place_of_holder(place_hint, source_form):
    pid = _place_of(place_hint)
    return pid if pid != "PLACE:UMUM" else _place_of(source_form)


OCR_DISPLAY_CLEAN = {
    "H:SOUIAN_ABDUI_JAHL_PADANG_1717": "Sultan Abdul Jalil [OCR: Souian AbduI Jahl]",
    "H:RAC_A_PASISIR_BARAT_NOPLACE_1718": "Radja Pasisir Barat [OCR: Rac^a]",
    "H:RA_JA_IBRAHIM_PADANG_1724": "Radja Ibrahim [OCR: Ra^ja ïbrahim]",
    "H:RA_JA_MINANGKELANG_AIR_HAJI_1724": "Radja Minangkelang [OCR: Ra^ja]",
    "H:RA4IA_GELUMAT_ANAK_SUNGAI_1719": "Radja Gelumat [OCR: Ra4ia]",
    "H:RADJA_GAGAR_ALAM_OOK_RA_JA_SURASOAN_GEHETEN_WESTKUST_1715": "Radja Gagar Alam / Radja Surasoan [OCR: Ra^ja]",
    "H:IMAN_MAHARADJA_SULTHAN_I_AWI_APY_GAMPONG_ALAM_SINARO_SOETAN_MOEDO_NOPLACE_1767": "Iman Maharadja Sulthan Lawi Apy Gampong Alam Sinaro Soetan-moedo [OCR: I.awi]",
    "H:MAHARADJA_LEUI_PADANG_1705": "Maharadja Lela [OCR: LeUi]",
    "H:MAHARADJA_HESAR_PADANG_1706": "Maharadja Besar [OCR: Hesar]",
    "H:RADJA_AGMEICHA_OURY_1717": "Radja Agmetcha (hooftregent Urai) [OCR: Agmeicha]",
    "H:RADJA_PARAMPOAN_JONGE_PADANG_1705": "Jonge Radja Parampoang [OCR: Jangeradja]",
    "H:JDP_INDRAGIRI_1680": "Jang de Pertuan dan saudaranya (Indragiri) [OCR: brander]",
    "H:DUA_BELAS_DEPATI_CORINCIEN_1668": "12 Depati / outsten Corincien [OCR: depaus]",
    "H:DATO_BANDHARA_POUTI_NANG_SATTIJ_SUNGAI_TARAB_1757": "Dato Bandhara Pouti nang Moeto alias nang Sattij (Sungai Tarab)",
    "H:RADJA_MANORSSA_PADANG_1705": "Radja Mansur / Manorssa [OCR]",
}


def _clean_holder_label(hid, raw_sf):
    return OCR_DISPLAY_CLEAN.get(hid, raw_sf)


def _norm_card_name(s):
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", (s or "").lower())
    s = re.split(r"[,/;]", s)[0]
    s = s.replace("orangkaija", "orangkaya").replace("orangcaya", "orangkaya").replace("orangkaja", "orangkaya")
    s = s.replace("radia", "radja").replace("dj", "j").replace("ij", "i").replace("y", "i")
    s = s.replace("cc", "k").replace("ck", "k").replace("c", "k").replace("oe", "u").replace("ou", "u").replace("ph", "f").replace("dh", "d")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _dedup_card_names(ms):
    from difflib import SequenceMatcher
    ordered = sorted(ms, key=lambda t: (-t[0], t[1]))  # holders (1) terlebih dahulu daripada attestations (0)
    kept = []  # (norm_name, display_name)
    for kind, _id, rec, raw_name in ordered:
        txt = (raw_name or "").strip()
        if not txt:
            continue
        low = txt.lower()
        if low in ("(tanpa nama)", "(kolektif)", "tanpa nama"):
            if not any(kn in ("tanpa nama", "kolektif") for kn, _ in kept):
                kept.append((low.strip("()"), txt))
            continue
        is_toc = kind == 0 and "daftar isi editor" in (rec.get("notes") or "").lower()
        nn = _norm_card_name(txt)
        if not nn:
            continue
        dup = False
        for kn, _ in kept:
            if nn == kn:
                dup = True; break
            if len(nn) >= 6 and len(kn) >= 6 and (nn in kn or kn in nn):
                dup = True; break
            if SequenceMatcher(None, nn, kn).ratio() >= (0.72 if is_toc else 0.82):
                dup = True; break
        if not dup:
            kept.append((nn, txt[:30]))
    names = [d for _, d in kept]
    return names[:6], len(names)


def _norm(s):
    return re.sub(r"[\W_]+", "", (s or "").lower())


def _period(p):
    a, b = S.period_range(p)
    return [a, b]


def _corpus(loc):
    v = loc.get("volume", "")
    return (
        "DR" if v.startswith("DR")
        else "CD" if v.startswith("CD")
        else "GM" if v.startswith("GM")
        else "NA" if v.startswith("NA")
        else "LIT" if v.startswith("LIT")
        else "?"
    )


def _ev(e):
    loc = dict(e["locator"])
    loc["corpus"] = _corpus(loc)
    return {"quote": e["quote"], "locator": loc}


GENERIC_FORMS = [
    ("POETY", "Poety", r"poet[iy]", "JABATAN_TANPA_NAMA_KECIL", "Menurut peneliti: jabatan tanpa nama kecil atau pribadi."),
    ("MARADJA", "Maradja", r"maradj|maradia|maraja", "BELUM_DIKLASIFIKASI", ""),
    ("RADJA_LELA", "Radja Lela / Lilla", r"radja\s*lell?a|radja\s*lill?[ae]|maharadja\s*lell?a|lilla\s*sitt", "BELUM_DIKLASIFIKASI", ""),
    ("RADJA_BESAER", "Radja Besaer", r"besa[ei]r|bezaer", "BELUM_DIKLASIFIKASI", "Besaer = besar."),
    ("MOEDA", "Moeda (muda)", r"\bmoe?da\b", "BELUM_DIKLASIFIKASI", "Moeda dibaca muda. Muncul sebagai 'Radja Moeda', 'Radja Indra Moeda', 'Jang de Pertuan nang moeda'. Tidak berarti jabatan Raja Muda Indragiri (menurut catatan peneliti baru muncul akhir abad ke-19); sumber 1664 hanya menyebut koning tua dan muda."),
    ("PADUCCA", "Paducca / Paduka", r"paduc+a|paduka|padoeka|padueca", "BELUM_DIKLASIFIKASI", "Paduka = sebutan kehormatan umum untuk penguasa Melayu (Aceh, Ternate, Buton, Minangkabau)."),
    ("PANGLIMA", "Panglima", r"p[ao]ngl[ij]m|panghlim|panglima", "BELUM_DIKLASIFIKASI", ""),
    ("PONGELOU", "Pongelou / Ponglou", r"pong[eo]lou|ponglou|poungl|pangoeloes|panghloes|ponglous", "BELUM_DIKLASIFIKASI", ""),
    ("ORANGKAYA", "Orangkaya", r"orangca|orang\s*kaya|orangkaij", "BELUM_DIKLASIFIKASI", ""),
    ("DATO", "Dato / Datto", r"\bdat[o]+\b|\bdatto|\bdatoe", "BELUM_DIKLASIFIKASI", ""),
]


def generic_forms(attestations):
    """Bentuk jabatan/gelar umum yang muncul di banyak tempat pada roster. Sebaran ini bukan bukti satu garis atau satu orang."""
    out = []
    for fid, label, pat, status, note in GENERIC_FORMS:
        rx = re.compile(pat, re.I); places = {}; years = []
        for a in attestations:
            if rx.search(a["actor"] + " " + (a.get("title") or "")):
                places[a["place_id"]] = places.get(a["place_id"], 0) + 1; years.append(a["year"])
        if not places:
            continue
        out.append({"id": fid, "label": label, "status": status, "n": sum(places.values()), "n_places": len([p for p in places if p != "PLACE:UMUM"]),
                    "places": dict(sorted(places.items())), "years": [min(years), max(years)], "note": note,
                    "caution": "Bentuk umum yang muncul di banyak tempat: jangan ditautkan sebagai satu garis atau satu orang tanpa pernyataan tertulis di sumber."})
    return sorted(out, key=lambda x: -x["n_places"])


def cross_place_titles(holders, title_lines):
    """Garis gelar yang pemegangnya tercatat di lebih dari satu tempat. Sebaran tempat BUKAN bukti satu garis atau satu orang."""
    tl = {t["id"]: t for t in title_lines}
    by = {}
    for h in holders:
        if h.get("title_line_id") and h.get("place_id") and h["place_id"] != "PLACE:UMUM":
            by.setdefault(h["title_line_id"], []).append(h)
    out = []
    for tid, hs in by.items():
        pids = sorted({h["place_id"] for h in hs})
        pols = {h.get("polity") for h in hs if h.get("polity")}
        n_places = len(pids) if len(pids) > 1 else (len(pols) if len(pols) > 1 else 1)
        if n_places < 2:
            continue
        out.append({"title_line_id": tid, "label": tl.get(tid, {}).get("label", tid), "n_places": max(len(pids), len(pols)), "place_ids": pids,
                    "holders": [{"id": h["id"], "label": h["label"], "period": h["period"], "place_id": h["place_id"], "polity": h.get("polity")} for h in sorted(hs, key=lambda x: x["id"])],
                    "caution": ("Bentuk ini kemungkinan sebutan kehormatan (Maha Mulia) menurut Djajadiningrat (julukan 'Radja Mahamoelia' dalam surat Indrapura 1673), bukan gelar garis atau nama pribadi; kesamaan nama bukan bukti satu garis atau satu orang."
                                if tid == "TITLE:MAMOULIA" else
                                "Gelar yang sama di tempat berbeda belum membuktikan satu garis atau satu orang; hubungan harus tertulis di sumber.")})
    return sorted(out, key=lambda x: (-x["n_places"], x["title_line_id"]))


def build_ahmad_syah():
    import csv as _csv
    with open(AHMAD_SYAH, newline="", encoding="utf-8") as fh:
        rows = list(_csv.DictReader(fh))
    ctx = [{"id": r["id"], "context": r["context"], "place": r["place"], "year": int(r["year"]), "form": r["form_as_written"], "quote": r["quote"], "note": r["note"],
            "locator": {"corpus": "CD" if r["volume"].startswith("CD") else "DR", "volume": r["volume"], "line_start": int(r["line"]), "line_end": int(r["line"])}} for r in rows]
    groups = {}
    for c in ctx:
        g = groups.setdefault(c["context"], {"id": c["context"], "n": 0, "place": c["place"], "years": []})
        g["n"] += 1; g["years"].append(c["year"])
    for g in groups.values():
        g["years"] = sorted(set(g["years"]))
    return {"note": "Konteks tempat nama bergelar Ahmad/Agmetchia muncul di sumber. Pembawa namanya belum disatukan: ejaan serupa tidak membuktikan satu orang.", "contexts": ctx, "groups": sorted(groups.values(), key=lambda g: g["years"][0])}


def build_alliances(claims):
    """Tepi aliansi struktural antarpolity: hanya dari bukti tertulis (kutipan persis); lapisan PRIMER vs SEKUNDER dibedakan."""
    import csv as _csv
    with open(ALLIANCE_PRIMARY, newline="", encoding="utf-8") as fh:
        ap = {r["id"]: r for r in _csv.DictReader(fh)}
    with open(ALLIANCE_DL, newline="", encoding="utf-8") as fh:
        dl = {r["id"]: r for r in _csv.DictReader(fh)}
    cl = {c["claim_id"]: c for c in claims}

    def prim(i):
        r = ap[i]
        return {"quote": r["quote"], "layer": r["layer"], "claim": r["claim"], "locator": {"corpus": r["corpus"], "volume": r["volume"], "line_start": int(r["line"]), "line_end": int(r["line"])}}

    def wells(i):
        c = cl[i]
        return {"quote": c["quote"], "layer": "SEKUNDER_WELLS1976", "claim": c["summary_id"], "locator": {"corpus": "Wells 1976", "volume": "Indonesia 21", "line_start": c["page"], "line_end": c["page"]}}

    def deleeuw(i):
        r = dl[i]
        return {"quote": r["quote"], "layer": "SEKUNDER_DELEEUW1926", "claim": r["note"] or r["kind"], "locator": {"corpus": "De Leeuw 1926", "volume": "Het Painansch Contract", "line_start": int(r["line_start"]), "line_end": int(r["line_end"])}}

    E = []
    def add(eid, a, b, kind, year, label, layer, evidence, claim_ids=(), identity_hypothesis=False):
        E.append({"id": eid, "from": a, "to": b, "kind": kind, "year": year, "y": round(year - YEAR_MIN, 3), "label": label, "layer": layer,
                  "evidence": evidence, "claim_ids": list(claim_ids), "identity_hypothesis": identity_hypothesis})
    add("AL:DESCENT_1663", "SUNGAI_PAGU", "BANDA_X", "DESCENT_CLAIM", 1663, "empat Koning 'afkomstig van de oude Songypagouers'", "PRIMER", [prim("AP001"), prim("AP002")])
    add("AL:FOLLOWER_1673", "SUNGAI_PAGU", "BANDA_X", "FOLLOWER", 1673, "Siry Narra disebut abdi Radja Zongipago", "PRIMER", [prim("AP016"), prim("AP017")])
    add("AL:VOC_1663", "BANDA_X", "VOC", "ALLIANCE", 1663, "empat Koning 10 Bandaers terikat pada Kompeni; pasal saling bantu", "PRIMER", [prim("AP013"), prim("AP008")])
    add("AL:ANTIACEH_1663", "BANDA_X", "ACEH", "HOSTILE", 1663, "pasal 12: Songypagou mengusir Aceh dari negeri dan Sillida", "PRIMER", [prim("AP009")])
    add("AL:ACEH_PANGLIMA_1630S", "ACEH", "BANDA_X", "OVERLORDSHIP", 1633, "Aceh menempatkan panglima di Salida (Iskandar Muda)", "SEKUNDER", [wells("W-ACEH-PANGLIMA-SALIDA")], ["W-ACEH-PANGLIMA-SALIDA"])
    add("AL:REFUGE_1662", "INDRAPURA", "BANDA_X", "REFUGE", 1662, "sultan Indrapura mengungsi ke Salida (kepercayaan rendah)", "SEKUNDER", [deleeuw("DL046")])
    add("AL:PLAN_1667", "INDRAPURA", "BANDA_X", "PLAN", 1667, "rencana VOC menggabungkan Adilas (Bandar X) ke Indrapura; tidak terwujud", "SEKUNDER", [wells("W-ADILAS-INDRAPURA-PLAN")], ["W-ADILAS-INDRAPURA-PLAN"])
    add("AL:BAYANG_SONGY_1663", "SUNGAI_PAGU", "BAYANG_LOCAL", "HOSTILE", 1663, "Songy Pagou dan Sire Nare bersiap membantu menjarah Bayang (perang Bayang 1663)", "PRIMER", [prim("AP023")])
    add("AL:BAYANG_PADANG_1663", "PADANG_LOCAL", "BAYANG_LOCAL", "HOSTILE", 1663, "Padang, musuh lama Bayang, mengerahkan Dousang, Trossang, Pauw, Cottetenge", "PRIMER", [prim("AP024"), prim("AP025")])
    add("AL:ACEH_ANGKAT_MAMOULIA_1665", "ACEH", "BANDA_X", "OVERLORDSHIP", 1665, "ratu Aceh mengangkat Radja Mamoelja sebagai Coning Sillida (laporan J. Cau 13 Jan 1665 dalam lampiran De Leeuw; bukan di DR1663-1664)", "PRIMER", [prim("AP032"), prim("AP033"), prim("AP034")])
    add("AL:BAYANG_SONGY_1665", "SUNGAI_PAGU", "BAYANG_LOCAL", "HOSTILE", 1665, "perselisihan Songey Pagouse berggasten dan Padang dengan Bayang belum selesai", "PRIMER", [prim("AP030"), prim("AP031")])
    add("AL:BAYANG_13FORTEN_1667", "KUBUANG_TIGO_BALEH", "BAYANG_LOCAL", "HOSTILE", 1667, "perkara terbuka '13 forten' dengan Bayang diserahkan kepada gubernur pesisir (13 forten = Tigablas Kota: hipotesis peneliti)", "PRIMER", [prim("AP026")], identity_hypothesis=True)
    gaps = [{"id": "KUBUANG_BAYANG_MOBILITY", "label": "Pergerakan orang Tigablas Kota (Anau, Muaro Paneh, dll.) ke Bayang pada 1660-an",
             "note": "Tidak ada teks yang menyebut Anau, Muaro Paneh, Solok, Guguak, Sirukam, Cupak atau Telo bergerak ke Bayang. Yang tertulis: perang Bayang 1663 melibatkan Padang, Songy Pagou dan Sire Nare; 1664 Bayang diserang 'landcapiteyn'; 1665 perang belum selesai; Desember 1667 perkara '13 forten' dengan Bayang; 1669 Songeytrap dan '12 forten' berperang. Istilah Tigablas Cottas tidak ada di Dagh-Register 1660-an, tetapi dipakai di Generale Missiven IV sejak 1683-1684 (bersama Tellang, Moare Pane, Goegoe, Cotta Anou dalam satu paragraf), lalu GM VIII 1727 dan CD5 1727. Pada GM X (1738) beberapa ponguls Tigablas Cottas bersengketa di Bayang dengan raja Poulout, dan di GM X (1740-an) 'Cotte Anoe' dinyatakan bagian Tigablas Cottas. GM IV (19 Maret 1683, hlm. 667): dua pongulu dari Morepane (Muaro Paneh) dan dua dari Cotta Anou 'die voor desen Bajang beheerscht hebben'; catatan editor: Muarapane dan Kota Anau dekat Bayang, dan Tigabelas (dertien) Kota berpusat di Solok. Itu bukti untuk 1683 yang mengaitkan Muaro Paneh dan Koto Anau dengan pemerintahan Bayang sebelumnya, tanpa tanggal. Tafsir '13 forten' (1667) sebagai Tigabelas Kota tetap hipotesis; pergerakan ke Bayang pada 1660-an tidak tertulis."},
            {"id": "TWO_AHMAD_SYAH_MINANGKABAU", "label": "Satu atau dua 'Ahmad Syah' di Minangkabau (1667-1691)",
             "note": "Wells 1970 hlm. 54: 'Ahmad Shah' (yang 1685 dilaporkan membawa 200 orang; Raja Sakti) 'very likely' naik takhta sesudah wafat raja 1674, 'insufficient evidence' apakah anak atau kemenakan dari pihak ibu; jadi di sana Ahmad Shah adalah PENERUS. "
                     "Wells 1976 hlm. 73: wafatnya 'Sultan Ahmad Syah, ruler at Pagar Ruyung' 1676, gelar Raja Alam diperebutkan antara anak dan kemenakannya, selesai 1683 menurut sistem matrilineal (sumber: Andaya 1972/73, tidak tersedia); di sana Ahmad Syah adalah yang WAFAT. "
                     "Sumber VOC: surat 'Siry Sulthan Agmettha, Coninck onder de wolcken van Maninghcabos' (DR1666-1667 L35353, 1667-1669) menamai raja Minangkabau Agmettha; kabar wafat 1674 (GM III) dan pembagian anak/sepupu 1676 (GM IV); DR1679: raja lama wafat, kerajaan dibagi anak angkat dan neve; Califatoela/Ahhmadschaah 1679 adalah vassal raja lama, bukan raja itu; GM IV 1685 (catatan editor): Raja Sakti/Sri Paduka Achmadsjah adalah petualang. "
                     "Ini hipotesis kerja (bukan temuan): dua orang, Ahmad Syah I (Pagaruyung, surat 1667-1669, wafat 1674 atau 1676) dan Ahmad Syah II (Califatoela 1679, kemungkinan Raja Sakti 1685-1691). Belum ada teks yang menyatakan kedua hal itu."},
            {"id": "KEYSER_DEATH_DATE", "label": "Tanggal wafat Keyser Minangkabau (Pagaruyung) & 3 Tahap Legal Boomerang",
             "note": "Tiga tanggal yang tidak cocok: kabar wafat 17 Nov 1674 dengan penerus susterszone (GM III) dan Wells 1970 (1674); Wells 1976 (1676) dan GM IV 28 Nov 1676 (empat bandhaars membagi antara anak dan sepupu); Marsden 1811 dan Bickmore 1868: 'sultan Alif' wafat 1680 tanpa ahli waris. "
                     "Audit korpus DR1670–1680 & CD III menemukan 7 kemunculan kata 'Alif' seluruhnya merujuk pada penanggalan tahun windu Hijriah ('t jaar Alif, 1089–1091 H / 1678–1680 M), sedangkan DR1680 (L41436–41438) menyebut Sultan Agmetchia sudah wafat beberapa tahun sebelum 1680 (hipotesis filologis, bukan kesimpulan final). "
                     "Akta 27 Feb 1681 (CD3 CDXLVI) ditandatangani sultan Bayang, Indrapura, dan Troesang, bukan raja Minangkabau, jadi bukan bukti hidupnya. "
                     "Sementara itu, formula Stadhouder Baros–Silebar baru dirakit pada era Jacob Pits 1667 (belum ada pada Traktat Painan 1663), diproyeksikan mundur oleh VOC pada 1687 (CD III CDXCVII), dan dibalikkan oleh penantang 1679, 1686, 1702, dan 1713."},
            {"id": "SUNGAI_PAGU_INDRAPURA", "label": "Hubungan Sungai Pagu dengan Indrapura",
             "note": "Belum ada teks yang menghubungkan keduanya. Satu-satunya petunjuk adalah letak geografis (Vogel: pegunungan emas Songy Pagoe di belakang Indrapura dan Majutta)."}]
    return E, gaps


def _verify_quote_in_file(rel_file, line_start, line_end, quote, row_id):
    p = ROOT / rel_file
    if not p.exists():
        return
    lines = p.read_text(encoding="utf-8").split("\n")
    if not (1 <= line_start <= line_end <= len(lines)):
        raise ValueError(f"rentang baris di luar berkas untuk {row_id}: {rel_file}:{line_start}-{line_end}")
    seg_raw = "".join(lines[line_start - 1:line_end]).replace("\u00ad", "")
    seg_clean = re.sub(r"\s+", " ", " ".join(lines[line_start - 1:line_end])).replace("\u00ad", "").replace("- ", "")
    nq = re.sub(r"\s+", "", quote.replace("\u00ad", "").replace("- ", "")).lower()
    if nq not in re.sub(r"\s+", "", seg_raw).lower() and nq not in re.sub(r"\s+", "", seg_clean).lower():
        raise ValueError(f"kutipan tidak ditemukan untuk {row_id} di {rel_file}:{line_start}-{line_end}")


def _office_corpus_info(rel_file):
    name = Path(rel_file).stem
    if rel_file.startswith("docs/cd/"):
        return "CD", name
    if rel_file.startswith("docs/DR/"):
        return "DR", name
    if rel_file.startswith("docs/GM/"):
        return "GM", "GM04" if "GeneraleMissiven_4" in name else name
    if "Leyden1821" in name:
        return "Tradisi", "Leyden 1821 (Malay Annals)"
    if "winstedt1953" in name:
        return "Sekunder", "Winstedt 1953"
    return "Literatur", name


def build_offices(seed):
    """Bangun data lapisan Bandaharo Lintas Kerajaan (glosa editor CD3 'eerste staatsdienaar') dari dua CSV dan benih, dengan 3 kelas bukti terpisah."""
    import csv as _csv
    if not any(t["title_line_id"] == "TITLE:BENDAHARA" for t in seed.get("title_lines", [])):
        raise ValueError("TITLE:BENDAHARA tidak ditemukan di benih")
    holder_by_loc = {}
    for h in seed.get("holders", []):
        if h.get("title_line_id") == "TITLE:BENDAHARA":
            for ev in h.get("evidence", []):
                loc = ev["locator"]
                holder_by_loc[(loc["file"], int(loc["line_start"]), int(loc["line_end"]))] = h["holder_id"]

    note_ids = {"BM02", "BM09", "BM12", "BM13", "BM14"}
    editor_note_ids = {"BM02", "BM12"}   # catatan editor modern (GM IV; CD3): bukan bukti sezaman meski berkas sumbernya korpus abad ke-17
    offices = {}

    def add_entry(polity, ent):
        offices.setdefault(polity, []).append(ent)

    if BENDAHARA_OFFICES.exists():
        with open(BENDAHARA_OFFICES, newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                ls, le = int(r["line_start"]), int(r["line_end"])
                _verify_quote_in_file(r["file"], ls, le, r["quote"], r["id"])
                is_note = r["id"] in note_ids
                corpus, volume = _office_corpus_info(r["file"])
                add_entry(r["polity"], {
                    "id": r["id"],
                    "polity": r["polity"],
                    "evidence_class": "SEZAMAN" if (r["file"].startswith(("docs/cd/", "docs/DR/", "docs/GM/")) and r["id"] not in editor_note_ids) else "SEKUNDER",
                    "quote": r["quote"],
                    "file": r["file"],
                    "line_start": ls,
                    "line_end": le,
                    "header_or_source": r["header"],
                    "claim": r["claim"],
                    "note_or_comparison": is_note,
                    "badge": "catatan/pembanding" if is_note else None,
                    "badges": ["catatan/pembanding"] if is_note else [],
                    "holder_id": None if is_note else holder_by_loc.get((r["file"], ls, le)),
                    "locator": {"corpus": corpus, "volume": volume, "file": r["file"], "line_start": ls, "line_end": le},
                })

    if MELAKA_BENDAHARA.exists():
        with open(MELAKA_BENDAHARA, newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                ls, le = int(r["line_start"]), int(r["line_end"])
                _verify_quote_in_file(r["file"], ls, le, r["quote"], r["id"])
                ecls = "TRADISI" if r["id"].startswith("SM") else "SEKUNDER"
                corpus, volume = _office_corpus_info(r["file"])
                add_entry("Melaka", {
                    "id": r["id"],
                    "polity": "Melaka",
                    "evidence_class": ecls,
                    "quote": r["quote"],
                    "file": r["file"],
                    "line_start": ls,
                    "line_end": le,
                    "header_or_source": r["source"],
                    "claim": r["claim"],
                    "note_or_comparison": False,
                    "badge": None,
                    "badges": [],
                    "holder_id": None,
                    "locator": {"corpus": corpus, "volume": volume, "file": r["file"], "line_start": ls, "line_end": le},
                })

    if CD_OFFICES_MANUAL.exists():
        with open(CD_OFFICES_MANUAL, newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                ls, le = int(r["line_start"]), int(r["line_end"])
                _verify_quote_in_file(r["file"], ls, le, r["quote"], r["id"])
                cid = r["id"]
                src_cls = r["source_class"].strip()
                ecls = "SEZAMAN" if src_cls == "KONTRAK_SEZAMAN" else "SEKUNDER"
                is_note = src_cls == "PENGANTAR_EDITOR"
                pol_raw = r["polity_reading"].strip()
                if pol_raw.startswith("Sumatra's Westkust"):
                    pol_group = "Pesisir barat (kerajaan tidak ditetapkan)"
                else:
                    pol_group = pol_raw.split("(")[0].strip()
                badges = []
                if is_note:
                    badges.append("catatan/pembanding")
                if cid in ("CM08", "CM11"):
                    badges.append("tommagon = juru tulis VOC, bukan temenggung kerajaan")
                if cid == "CM02":
                    badges.append("header berkas tidak cocok dengan isi; kerajaan dibaca dari isi")
                if cid in ("CM07", "CM14", "CM21"):
                    badges.append("bentuk gelar sama dengan Sillida; TIDAK ditautkan")
                corpus, volume = _office_corpus_info(r["file"])
                add_entry(pol_group, {
                    "id": cid,
                    "doc_id": r["doc_id"],
                    "polity": pol_group,
                    "polity_reading": pol_raw,
                    "reading_basis": r["reading_basis"].strip(),
                    "title": r["title"].strip(),
                    "source_class": src_cls,
                    "evidence_class": ecls,
                    "quote": r["quote"],
                    "file": r["file"],
                    "line_start": ls,
                    "line_end": le,
                    "header_or_source": r["header"],
                    "claim": r["role_note"],
                    "role_note": r["role_note"],
                    "note_or_comparison": is_note,
                    "badge": "catatan/pembanding" if is_note else None,
                    "badges": badges,
                    "holder_id": None,
                    "locator": {"corpus": corpus, "volume": volume, "file": r["file"], "line_start": ls, "line_end": le},
                })
    return offices


def _parse_line_span(s):
    m = re.match(r"^\s*(\d+)(?:\s*[-–]\s*(\d+))?\s*$", str(s or ""))
    if not m:
        return None, None
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    return a, b


def build_graph_links(seed, holders):
    """Bangun tautan kandidat ranji-graf (dua semantik terpisah) dan cakupan graf secara dinamis."""
    import csv as _csv
    nodes_by_id = {}
    actor_place = {}
    coverage = {
        "total_nodes": 0,
        "total_edges": 0,
        "edges_with_lines": 0,
        "edges_without_locator": 0,
        "approved_edges": 0,
        "passage_pairs": 0,
    }
    if GRAPH_SRC.exists():
        g = json.loads(GRAPH_SRC.read_text(encoding="utf-8"))
        nodes = g.get("nodes", [])
        edges = g.get("edges", [])
        nodes_by_id = {n["id"]: n for n in nodes}
        coverage["total_nodes"] = len(nodes)
        coverage["total_edges"] = len(edges)
        coverage["edges_without_locator"] = sum(1 for e in edges if not e.get("source_locator"))
        coverage["edges_with_lines"] = sum(
            1 for e in edges if e.get("source_locator") and e["source_locator"].get("fragment")
        )
        coverage["approved_edges"] = sum(1 for e in edges if e.get("status") == "APPROVED")
        for e in edges:
            src, tgt = e.get("source", ""), e.get("target", "")
            if src.startswith("ACT-") and tgt.startswith("TOPONYM:") and src not in actor_place:
                pl_node = nodes_by_id.get(tgt, {})
                actor_place[src] = (tgt, pl_node.get("label"))

    passage = []
    if RANJI_GRAPH_CAND.exists():
        with open(RANJI_GRAPH_CAND, newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                ls, le = _parse_line_span(r["ranji_lines"])
                passage.append({
                    "ranji_kind": r["ranji_kind"],
                    "ranji_id": r["ranji_id"],
                    "ranji_period": r["ranji_period"],
                    "join_semantics": r["join_semantics"],
                    "mapping_status": r["mapping_status"],
                    "graph_status": r["graph_status"],
                    "graph_edge": r["graph_edge"],
                    "graph_actor": r["graph_actor"],
                    "graph_actor_label": r["graph_actor_label"],
                    "graph_place": r["graph_place"] or None,
                    "graph_place_label": r["graph_place_label"] or None,
                    "graph_interval": r["graph_interval"],
                    "graph_lines": r["graph_lines"],
                    "join_basis": r["join_basis"],
                    "ranji_quote": r["ranji_quote"],
                    "ranji_locator": {"volume": r["volume"], "lines": r["ranji_lines"], "line_start": ls, "line_end": le},
                })

    title_loc = {}
    for h in sorted(holders, key=lambda x: (x["period"][0], x["id"])):
        tid = h.get("title_line_id")
        if tid and tid not in title_loc and h.get("evidence"):
            loc = h["evidence"][0]["locator"]
            title_loc[tid] = {
                "volume": loc["volume"],
                "line_start": loc["line_start"],
                "line_end": loc["line_end"],
            }

    title_form = []
    if TITLE_FORM_CAND.exists():
        with open(TITLE_FORM_CAND, newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                aid = r["graph_actor"]
                anode = nodes_by_id.get(aid, {})
                gplace, gplabel = actor_place.get(aid, (None, None))
                title_form.append({
                    "title_line": r["title_line"],
                    "join_semantics": r["join_semantics"],
                    "mapping_status": r["mapping_status"],
                    "graph_status": anode.get("status", "UNRESOLVED"),
                    "graph_actor": aid,
                    "graph_actor_label": r["graph_label"],
                    "matched_form": r["matched_form"],
                    "note": r["note"],
                    "graph_place": gplace,
                    "graph_place_label": gplabel,
                    "ranji_locator": title_loc.get(r["title_line"]),
                })

    coverage["passage_pairs"] = len(passage)
    graf_v2_meta = {}
    if GRAPH_V2_DATA.exists():
        gv2 = json.loads(GRAPH_V2_DATA.read_text(encoding="utf-8"))
        gv2_sum = gv2.get("summary", {})
        graf_v2_meta = {
            "schema": gv2.get("schema"),
            "total_places": len(gv2.get("places", [])),
            "total_nodes": len(gv2.get("nodes", [])),
            "total_edges": len(gv2.get("edges", [])),
            "g6_decisions": gv2.get("adjudication_summary", {}).get("g6_total_decisions_in_csv", 125),
            "place_crosswalk": PLACE_GRAF_V2_ID,
        }
    return {"passage": passage, "title_form": title_form, "coverage": coverage, "graph_v2": graf_v2_meta}


def build_timeline(holders):
    """Bangun linimasa peristiwa per tahun dan tautan kecocokan periode eksplisit (bukan peristiwa yang sama)."""
    import csv as _csv
    timeline = {}
    all_events = []
    if LINIMASA_CSV.exists():
        with open(LINIMASA_CSV, newline="", encoding="utf-8") as fh:
            for idx, r in enumerate(_csv.DictReader(fh), 1):
                yr = int(r["year"])
                ev = {
                    "id": f"LM-{idx:03d}",
                    "source_document": r["source_document"],
                    "source_page": r["source_page"],
                    "year": yr,
                    "title": r["title"],
                    "event_type": r["event_type"],
                }
                all_events.append(ev)
                timeline.setdefault(str(yr), []).append(ev)

    timeline_links = {}
    unmapped_vols = set()
    for h in sorted(holders, key=lambda x: x["id"]):
        lo, hi = h["period"][0] - 1, h["period"][1] + 1
        mapped_vols = set()
        mapped_docs = set()
        for ev in h.get("evidence", []):
            vol = ev["locator"].get("volume")
            if not vol:
                continue
            if vol in TIMELINE_VOLUME_MAP:
                mapped_vols.add(vol)
                mapped_docs.add(TIMELINE_VOLUME_MAP[vol])
            else:
                unmapped_vols.add(vol)
        if not mapped_docs:
            continue
        matched = [
            e["id"] for e in all_events
            if e["source_document"] in mapped_docs and lo <= e["year"] <= hi
        ]
        if matched:
            timeline_links[h["id"]] = {
                "basis": "KECOCOKAN_PERIODE",
                "volumes": sorted(mapped_vols),
                "source_documents": sorted(mapped_docs),
                "event_ids": matched,
            }

    return timeline, timeline_links, sorted(unmapped_vols)


READING_SOURCES = [
    ("padang_offices_1666_1697", "form_as_written", "role_as_written", "place_as_written"),
    ("padang_offices_1698_1715", "form_as_written", "role_as_written", "place_as_written"),
    ("coastal_head_successions_1666_1715", "form_as_written", "role_as_written", "negeri"),
    ("indrapura_1693_1699_gm", "actors", None, None),
    ("padang_office_successions", "new_holder", "office", None),
]
PATTERN_GROUP = "POLA_LINTAS_DUA_TEMPAT"
PATTERN_STATUS = "gejala, belum uji"
PATTERN_ROWS = {  # baris tabel docs/lintas-dua-tempat.jpg -> id penanda anggota (gejala, bukan aturan)
    "Indrapura 1692": ["CH017", "PQ111"],
    "Padang 1700": ["PO005", "PO006", "PS02"],
    "Padang 1698": ["PO002"],
    "Padang 1689": ["PQ100", "PQ102"],
    "Padang 1701": ["PO008"],
}


def _read_layer(name):
    """Lapisan turunan jabatan/lokasi (dibangun oleh tools/adat_tree/build_office_layer.py); kosong bila belum dibangun."""
    import csv as _csv
    p = ROOT / "data/research/adat_tree" / name
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as fh:
        return [dict(r) for r in _csv.DictReader(fh)]


def build_reading_markers(holders):
    """Penanda 'bacaan ranji' dari CSV pembacaan peneliti apa adanya (bukan peristiwa linimasa; tanpa klaim identitas).
    Tautan ke pemegang hanya bila lokator beririsan (file sama, rentang baris beririsan): basis TUMPANG_LOKATOR."""
    import csv as _csv
    pat_of = {mid: row for row, ids in PATTERN_ROWS.items() for mid in ids}
    ev_loc = {}
    for h in holders:
        for e in h.get("evidence", []):
            lc = e["locator"]
            if lc.get("file") and lc.get("line_start") is not None:
                ev_loc.setdefault(h["id"], []).append((lc["file"], int(lc["line_start"]), int(lc["line_end"])))
    out = []
    for name, f_label, f_role, f_place in READING_SOURCES:
        with open(ROOT / f"data/research/adat_tree/{name}.csv", newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                if "file" in r:
                    loc = {"file": r["file"], "line_start": int(r["line_start"]), "line_end": int(r["line_end"])}
                else:
                    fpath, rng = r["locator"].rsplit(":", 1)
                    a, b = rng.split("-")
                    loc = {"file": fpath, "line_start": int(a), "line_end": int(b)}
                label = r[f_label]
                if f_role and r.get(f_role) and name != "padang_office_successions":
                    label = f"{label} ({r[f_role]})"
                elif f_role and r.get(f_role):
                    label = f"{label} [{r[f_role]}]"
                place = r.get(f_place, "") if f_place else ""
                m = {"id": r["id"], "layer": "BACAAN_RANJI", "source_csv": f"{name}.csv", "year": int(r["year"]),
                     "locator": loc, "status": r["status"], "label": label, "place": place,
                     "quote": r["quote"], "caveat": r["caveat"]}
                if r.get("reading") or r.get("note"):
                    m["reading"] = r.get("reading") or r.get("note")
                if r["id"] in pat_of:
                    m["pattern_group"] = PATTERN_GROUP
                    m["pattern_status"] = PATTERN_STATUS
                    m["pattern_row"] = pat_of[r["id"]]
                links = sorted(hid for hid, locs in ev_loc.items()
                               if any(f == loc["file"] and a <= loc["line_end"] and loc["line_start"] <= b for f, a, b in locs))
                if links:
                    m["holder_links"] = [{"holder_id": hid, "basis": "TUMPANG_LOKATOR"} for hid in links]
                out.append(m)
    out.sort(key=lambda x: (x["year"], x["id"]))
    return out


def build_crossread(seed, claims):
    """Bangun daftar pembacaan silang surat raja-raja Indrapura (DR1673) dengan tautan ranji eksplisit."""
    import csv as _csv
    if not CROSSREAD_CSV.exists():
        return []
    seed_ids = (
        {h["holder_id"] for h in seed.get("holders", [])}
        | {t["title_line_id"] for t in seed.get("title_lines", [])}
        | {p["place_note_id"] for p in seed.get("place_notes", [])}
    )
    claims_by_id = {c["claim_id"]: c for c in claims}
    out = []
    with open(CROSSREAD_CSV, newline="", encoding="utf-8") as fh:
        for r in _csv.DictReader(fh):
            cid = r["id"].strip()
            lls, lle = int(r["letter_line_start"]), int(r["letter_line_end"])
            _verify_quote_in_file("docs/DR/DR1673.md", lls, lle, r["letter_quote"], cid)
            okind = r["other_kind"].strip()
            ofoc = r["other_file_or_claim"].strip()
            other_locator = None
            claim_id = None
            if okind in ("SEKUNDER_LITERATUR", "REISBERICHT_SEZAMAN"):
                ols, ole = int(r["other_line_start"]), int(r["other_line_end"])
                _verify_quote_in_file(ofoc, ols, ole, r["other_quote"], cid)
                other_locator = {"file": ofoc, "line_start": ols, "line_end": ole}
            elif okind == "SEKUNDER_KLAIM_TERCATAT":
                claim_id = ofoc
                if claims_by_id and claim_id not in claims_by_id:
                    raise ValueError(f"claim_id tidak ditemukan untuk {cid}: {claim_id}")
            links = list(CROSSREAD_LINKS.get(cid, []))
            for lid in links:
                if lid not in seed_ids:
                    raise ValueError(f"tautan crossread tidak ada di benih untuk {cid}: {lid}")
            out.append({
                "id": cid,
                "topic": r["topic"],
                "letter_quote": r["letter_quote"],
                "letter_locator": {
                    "corpus": "DR",
                    "volume": "DR1673",
                    "file": "docs/DR/DR1673.md",
                    "line_start": lls,
                    "line_end": lle,
                },
                "other_source": r["other_source"],
                "other_kind": okind,
                "other_quote": r["other_quote"],
                "other_locator": other_locator,
                "claim_id": claim_id,
                "other_search_scope": ofoc if okind == "PENCARIAN" else None,
                "relation": r["relation"].strip(),
                "independence": r["independence"],
                "note": r["note"],
                "links": links,
            })
    return out


_PG = json.loads(PLACE_GLOSSES.read_text(encoding="utf-8")) if PLACE_GLOSSES.exists() else {"glosses": [], "source": ""}
PLACE_GLOSS_LIST = _PG["glosses"]
PLACE_GLOSS_SRC = _PG["source"]
PLACE_ASSIGN = {rid: a for a in _PG.get("assignments", []) for rid in a["roster_ids"]}
for _g in PLACE_GLOSS_LIST:
    _g.setdefault("status", "HYPOTHESIS_RESEARCHER"); _g.setdefault("note", "")


UI_FINDINGS = ROOT / "data/research/adat_tree/ui_findings.csv"
NA8492_AUDIT = ROOT / "data/research/adat_tree/na8492_htr_verification_audit.csv"
MULTICLAIM_KEYSER = ROOT / "data/research/adat_tree/multiclaim_keyser_jdp_1680_1692.csv"
PADANG_SUCC = ROOT / "data/research/adat_tree/padang_office_successions.csv"
PADANG_SUCC_SUMMARY = ROOT / "data/research/adat_tree/padang_office_successions_summary.csv"
PADANG_SUCC_1713_1762 = ROOT / "data/research/adat_tree/padang_office_successions_1713_1762.csv"
ROYAL_RESULT = ROOT / "data/research/adat_tree/royal_succession_result.json"
ROYAL_DR = ROOT / "data/research/adat_tree/royal_succession_statements_dr.csv"
ROYAL_CD = ROOT / "data/research/adat_tree/royal_succession_statements_cd.csv"
COASTAL_SUCC = ROOT / "data/research/adat_tree/coastal_head_successions_table.csv"
COASTAL_SUCC_SUMMARY = ROOT / "data/research/adat_tree/coastal_head_successions_summary.csv"


def _read_csv(path):
    import csv
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def build_findings(holder_ids):
    """Kartu 'Temuan penting' dari ui_findings.csv; id pemegang harus ada pada benih."""
    out = []
    for r in _read_csv(UI_FINDINGS):
        hs = [x for x in r["holder_ids"].split(";") if x]
        missing = [x for x in hs if x not in holder_ids]
        if missing:
            raise ValueError("ui_findings: pemegang tidak ada: %s" % missing)
        out.append({"id": r["id"], "title": r["title"], "summary": r["summary"], "badge": r["badge"], "holder_ids": hs,
                    "caution": r["caution"], "evidence": json.loads(r["evidence"])})
    return out


def build_multiclaim_keyser(holder_ids):
    """Lapisan komparatif multi-klaim Keyser / Jang de Pertuan (1680-1692) beserta audit silang NA 8492."""
    arenas = []
    for r in _read_csv(MULTICLAIM_KEYSER):
        hs = [x for x in r["holder_ids"].split(";") if x]
        missing = [x for x in hs if x not in holder_ids]
        if missing:
            raise ValueError("multiclaim_keyser: pemegang tidak ada: %s" % missing)
        arenas.append({
            "id": r["arena_id"],
            "label": r["arena_label"],
            "period": r["period"],
            "places": [x.strip() for x in r["places"].split(";") if x.strip()],
            "polity_scope": [x.strip() for x in r["polity_scope"].split(";") if x.strip()],
            "title_forms_source": r["title_forms_source"],
            "holder_ids": hs,
            "epistemic_layer": r["epistemic_layer"],
            "relation_to_pagaruyung_claim": r["relation_to_pagaruyung_claim"],
            "quote": r["quote"],
            "locator": {
                "file": r["locator_file"],
                "line_start": int(r["locator_line_start"]),
                "line_end": int(r["locator_line_end"]),
            },
            "caution": r["caution"],
        })
    na_audit = []
    for r in _read_csv(NA8492_AUDIT):
        na_audit.append({
            "id": r["audit_id"],
            "scan_id": r["scan_id"],
            "key_phrase_group": r["key_phrase_group"],
            "htr_file": r["htr_file"],
            "htr_line_start": int(r["htr_line_start"]),
            "htr_line_end": int(r["htr_line_end"]),
            "htr_quote_verbatim": r["htr_quote_verbatim"],
            "zip_parity_ok": r["zip_parity_ok"] == "TRUE",
            "cross_corpus_status": r["cross_corpus_status"],
            "corroborating_source": r["corroborating_source"],
            "corroborating_file": r["corroborating_file"],
            "corroborating_line_start": int(r["corroborating_line_start"]),
            "corroborating_line_end": int(r["corroborating_line_end"]),
            "corroborating_quote": r["corroborating_quote"],
            "epistemic_status": r["epistemic_status"],
            "paleographic_caveat": r["paleographic_caveat"],
        })
    return {
        "note": (
            "Gelar 'Keyser' dan 'Jang de Pertuan' (1680-1692) hadir lintas enam arena yang terpisah: "
            "poros Minangkabau-Suruaso, poros Limo Kaum ke Batang Kapas-Painan-Salido, akta Painan 23 Jan 1687, "
            "poros Indrapura-Menjuta, gelar pesisir Bayang-Troesang, dan lintasan Ahmad Shah / Raja Sakti. "
            "Pemetaan ini memisahkan kursi struktur dari individu biologis dan mencatat tegas bagian NA 8492 yang "
            "telah disilangkan terhadap korpus cetak vs yang masih menunggu cek citra scan folio NA."
        ),
        "arenas": arenas,
        "na8492_audit": na_audit,
    }


def _succ_table(rows_path, summary_path, label, lead, reading=None):
    rows = _read_csv(rows_path)
    summ = _read_csv(summary_path)
    return {"label": label, "lead": lead, "n": len(rows),
            "reading": reading or ("n = %d: terlalu kecil untuk disimpulkan; tidak ada klaim dominasi" % len(rows) if len(rows) < 10 else "lihat dokumen metode"),
            "rows": [{"id": r["id"], "layer": r["layer"], "year": r["year"], "office": r.get("office", ""), "negeri": r.get("negeri", ""), "new_holder": r["new_holder"], "predecessor": r["predecessor"],
                      "route_class": r["route_class"], "quote": r["quote"], "locator": r["locator"], "note": r["note"]} for r in rows],
            "summary": [{"layer": s["layer"], "route_class": s["route_class"], "count": int(s["count"]), "n": int(s["n"])} for s in summ]}


def build_succession_patterns():
    """Tabel pola peralihan (Bagian 11, 13, 14) dari berkas hasil; deskriptif, tanpa klaim dominasi."""
    res = json.loads(ROYAL_RESULT.read_text(encoding="utf-8"))
    g = res["primary"]["gabungan"]
    excl = set(res["excluded_primary"])
    ev = []
    for path, vol in ((ROYAL_DR, "DR"), (ROYAL_CD, "CD")):
        for r in _read_csv(path):
            if r["claim_status"] != "DINYATAKAN" or r["id"] in excl:
                continue
            ev.append({"id": r["id"], "year": r["year"], "polity": r["polity"], "route_class": r["route_class"], "quote": r["quote"],
                       "locator": "%s:%s-%s" % (r["file"], r["line_start"], r["line_end"])})
    b11 = {"label": "Bagian 11: peralihan raja pada sumber VOC, 1650-1700", "n": g["n"], "anak": g["anak"], "saudara": g["saudara"], "kemenakan": g["kemenakan"],
           "wilson95": g["wilson95"], "interpretation": g["interpretation"], "rows": ev,
           "lead": "Hasil menurut aturan terkunci: tidak menentukan (batas bawah Wilson untuk garis anak 0,47 < 0,5); satu peristiwa duplikat dan satu peristiwa dua jalur dikeluarkan."}
    b13 = _succ_table(PADANG_SUCC, PADANG_SUCC_SUMMARY, "Bagian 13: Panglima Radja dan Datou Bandhara Padang, 1666-1715",
                      "Lapisan 1698-1715 eksploratif (aturan ditulis setelah Tugas 26 dibaca); lapisan 1666-1697 pra-terdaftar.")
    b14 = None
    if COASTAL_SUCC.exists() and COASTAL_SUCC_SUMMARY.exists():
        b14 = _succ_table(COASTAL_SUCC, COASTAL_SUCC_SUMMARY, "Bagian 14: kepala negeri Indrapura, Priaman, Baros, Tiku, 1666-1715",
                          "Indrapura (semua peristiwa) berlabel eksploratif karena dibaca sebelum aturan ditulis; Priaman, Baros, dan Tiku pra-terdaftar. 56 baris Tugas 28 dikecualikan dengan alasan tertulis.",
                          reading="n = 14: 8 tanpa pernyataan kerabat, 4 lewat kemenakan, 1 anak, 1 saudara. Aturan tidak mendefinisikan uji untuk n >= 10, sehingga hanya hitungan deskriptif; tidak ada klaim dominasi.")
    return {"bagian_11": b11, "bagian_13": b13, "bagian_14": b14}


CROSSTEST_CSV = ROOT / "data/research/adat_tree/crosstest_phenomena.csv"


def _loc_text(loc):
    if not loc:
        return ""
    f, rng = loc.rsplit(":", 1)
    return "%s · baris %s" % (f.split("/")[-1], rng.replace("-", "–"))


def build_crosstest():
    """Panel 'Uji silang naskah': delapan gejala x dua naskah (Bagian 15); kosakata tetap, tanpa skor."""
    rows = _read_csv(CROSSTEST_CSV)
    groups = []
    for g in dict.fromkeys(r["gejala"] for r in rows):
        sub = [r for r in rows if r["gejala"] == g]
        groups.append({"id": g, "label": sub[0]["gejala_label"], "cells": [
            {"naskah": r["naskah"], "result": r["result"], "read_flag": r["read_flag"], "punct_flag": r["punct_flag"], "searched": r["searched"], "note": r["note"],
             "voc": {"ref": r["voc_ref"], "quote": r["voc_quote"], "locator_text": _loc_text(r["voc_locator"])},
             "naskah_side": {"ref": r["naskah_ref"], "quote": r["naskah_quote"], "locator_text": _loc_text(r["naskah_locator"])}} for r in sub]})
    summary = {k: sum(1 for r in rows if r["result"] == k) for k in ("SEJALAN", "PERLU_UJI", "BERBEDA", "TIDAK_ADA_PADANAN")}
    return {"label": "Uji silang delapan gejala: register VOC dan dua naskah lokal (Bagian 15)", "summary": summary, "groups": groups,
            "caveat": "Kesejalanan bukan identitas dan bukan konfirmasi; naskah adalah gejala; hasil negatif bukan bukti ketiadaan; hasil tidak diberi angka penilaian atau urutan."}


def build_paksi_corridor(places, holders, attestations):
    """Peta koridor 7 paksi Pesisir Selatan (Utara -> Selatan) sesuai pemetaan paksi Tarusan-Indrapura (2026)."""
    specs = [
        ("PAKSI_1_TARUSAN", 1, "Tarusan & Siguntur", ["PLACE:TARUSAN", "PLACE:SIGUNTUR"], "PLACE:TARUSAN",
         "Poros hulu XIII Koto · Sultan Besar & Radja Hitam · kontrak terpisah 22 Des 1687 (CD3 D/DI); kayu palisade & kuota 12 coijangs garam."),
        ("PAKSI_2_BAYANG", 2, "Bayang & Lumpo", ["PLACE:BAYANG"], "PLACE:BAYANG",
         "Poros XIII Koto · Sultan Achmet-chia & 12-16 penghulu · pewaris tua tanah Salido (CDXLVI); kuota 8 coijangs garam & penawaran sewa tambang 1706."),
        ("PAKSI_3_SALIDO", 3, "Enklave Salido & Pulau Cingkuk", ["PLACE:SILLIDA"], "PLACE:SILLIDA",
         "Struktur hibrida 4 penghulu Sungai Pagu + 4 XIII Koto di bawah Gubernur Sri Nara ('Mamma' = Mamak, DR1673); pusat assay tambang, budak, & Hooge Raad 1687."),
        ("PAKSI_4_PAINAN", 4, "Painan & Bungo Pasang", ["PLACE:PAINAN", "PLACE:BONGA_PASSAN"], "PLACE:PAINAN",
         "Dipegang Radja Carbouw / Sultan Sampurna (non-trah Bayang-Indrapura-Tarusan, CDXLVII 1681); celah jalan tambang, kuota 5 coijangs garam, tuan rumah Radjas Duachelas 1687."),
        ("PAKSI_5_BANDA_SAPULUAH", 5, "Banda Sapuluah (Batang Kapas → Punggasan)", ["PLACE:BANDAR_X", "PLACE:BATANGCAPAS"], "PLACE:BATANGCAPAS",
         "4 suku (Maleyo, Tigalares, Panny, Campey) & 10-11 bandar muara · pintu keluar emas Sungai Pagu & arena EIC-Limo Kaum 1686 sebelum sabuk 100 roeden (CDXCVIII)."),
        ("PAKSI_6_AIR_HAJI", 6, "Air Haji (Zona Penyangga VOC)", ["PLACE:BANDAR_X"], "PLACE:BANDAR_X",
         "Diklaim 'van outs eijgen aende Ecomp=e' (NA 8492_0260); 8 regenten & pos residen selatan VOC; Radia Aijeradja ikut menangani perkara Tapan Kitsjil (1704)."),
        ("PAKSI_7_INDRAPURA", 7, "Indrapura, Tiga Lurah (Tapan–Lunang–Silaut), & Manjuto", ["PLACE:INDRAPURA", "PLACE:MENJUTA", "PLACE:KERINCI"], "PLACE:INDRAPURA",
         "Sultan Mametchia + 20 mantri + peroatin Tiga Lurah (adat sepusako / gelar gadang berlega) vs 16-18 peroatin Manjuto; lada selatan, emas Tapan, dan tarik-ulur VOC-EIC 1685-1716."),
    ]
    pl_by = {p["id"]: p for p in places}
    out = []
    for pid, order, label, place_ids, focus_id, summary in specs:
        pset = set(place_ids)
        hs = [h for h in holders if h["place_id"] in pset]
        ats = [a for a in attestations if a["place_id"] in pset]
        yrs = [a["year"] for a in ats] + [y for h in hs for y in h["period"]]
        # Air Haji dihitung terpisah bila dicari teksnya pada atestasi/pemegang
        if pid == "PAKSI_6_AIR_HAJI":
            air_rx = re.compile(r"a[iy]?j?e?r\s*-?had[gj]|ayer\s*haji", re.I)
            hs = [h for h in holders if air_rx.search((h.get("place_hint") or "") + " " + h.get("label", ""))]
            ats = [a for a in attestations if air_rx.search((a.get("place") or "") + " " + a.get("actor", ""))]
            yrs = [a["year"] for a in ats] + [y for h in hs for y in h["period"]]
        out.append({
            "id": pid,
            "order": order,
            "label": label,
            "place_ids": place_ids,
            "focus_id": focus_id,
            "slot_x": pl_by[focus_id]["slot_x"] if focus_id in pl_by else 50.0,
            "n_holders": len(hs),
            "n_attestations": len(ats),
            "first_year": min(yrs) if yrs else None,
            "last_year": max(yrs) if yrs else None,
            "summary": summary,
        })
    return out


def _shannon_stats(counts):
    import math
    vals = [c for c in counts.values() if c > 0]
    total = sum(vals)
    k = len(vals)
    if total == 0 or k == 0:
        return 0.0, 0.0
    h = -sum((c / total) * math.log2(c / total) for c in vals)
    j = h / math.log2(k) if k > 1 else 0.0
    return round(h, 3), round(j, 3)


def build_network_metrics(holders, edges, attestations, multiclaim):
    """Hitung Indeks E-I Krackhardt dan Entropi Shannon H(t) deskriptif atas korpus ranji (bukan ukuran kebenaran identitas)."""
    block_of_place = {
        "PLACE:BAROS": "PESISIR_UTARA",
        "PLACE:PASAMAN": "PESISIR_UTARA",
        "PLACE:TIKU": "PESISIR_UTARA",
        "PLACE:PRIAMAN": "PESISIR_UTARA",
        "PLACE:ULAKAN": "PESISIR_UTARA",
        "PLACE:LUBUK_ALUNG": "PESISIR_UTARA",
        "PLACE:COTTATENGA": "PESISIR_UTARA",
        "PLACE:PAUH": "PESISIR_UTARA",
        "PLACE:PADANG": "PESISIR_UTARA",
        "PLACE:TARUSAN": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:SIGUNTUR": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:BAYANG": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:PAINAN": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:SILLIDA": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:BONGA_PASSAN": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:BANDAR_X": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:AIR_HAJI": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:BATANGCAPAS": "PAINAN_SILLIDA_BANDAR_X",
        "PLACE:INDRAPURA": "INDRAPURA_MENJUTA",
        "PLACE:MENJUTA": "INDRAPURA_MENJUTA",
        "PLACE:KERINCI": "INDRAPURA_MENJUTA",
        "PLACE:MINANGKABAU": "DAREK",
        "PLACE:PAGARUYUNG": "DAREK",
        "PLACE:LIMO_KAUM": "DAREK",
        "PLACE:SURUASO": "DAREK",
        "PLACE:SUNGAI_TARAP": "DAREK",
        "PLACE:SUNGAI_PAGU": "DAREK",
        "PLACE:KUBUANG_TIGO_BALEH": "DAREK",
        "PLACE:SIAK_KUANTAN": "RANTAU_TIMUR",
    }
    block_of_polity = {
        "PADANG_LOCAL": "PESISIR_UTARA",
        "PRIAMAN_LOCAL": "PESISIR_UTARA",
        "TIKU_LOCAL": "PESISIR_UTARA",
        "BAYANG_LOCAL": "PAINAN_SILLIDA_BANDAR_X",
        "PAINAN_LOCAL": "PAINAN_SILLIDA_BANDAR_X",
        "BANDA_X": "PAINAN_SILLIDA_BANDAR_X",
        "INDRAPURA": "INDRAPURA_MENJUTA",
        "MINANGKABAU_KING": "DAREK",
        "SUNGAI_PAGU": "DAREK",
        "KUBUANG_TIGO_BALEH": "DAREK",
        "ACEH": "LUAR_ACEH",
        "VOC": "LUAR_VOC",
        "JAMBI": "LUAR_LAIN",
        "BANTEN": "LUAR_LAIN",
        "OTHER": "LUAR_LAIN",
    }

    def ei_calc(items):
        internal = external = 0
        for is_int in items:
            if is_int:
                internal += 1
            else:
                external += 1
        tot = internal + external
        ei = round((external - internal) / tot, 3) if tot > 0 else 0.0
        return {"internal_ties": internal, "external_ties": external, "total_ties": tot, "ei_index": ei}

    pol_all = []
    pol_by_period = []
    period_defs = [("<1660", 0, 1659), ("1660-1663", 1660, 1663), ("1664-1669", 1664, 1669), ("1670-1681", 1670, 1700)]
    polity_entropy_by_period = []

    for pname, lo, hi in period_defs:
        flags = []
        pcounts = {}
        for a in attestations:
            pol = a.get("pol")
            if not (pol and pol.get("political") and lo <= a["year"] <= hi):
                continue
            tgt_pol = pol.get("polity")
            if not tgt_pol or tgt_pol == "NONE":
                continue
            pcounts[tgt_pol] = pcounts.get(tgt_pol, 0) + 1
            src_blk = block_of_place.get(a["place_id"])
            tgt_blk = block_of_polity.get(tgt_pol)
            if src_blk and tgt_blk:
                flags.append(src_blk == tgt_blk)
                pol_all.append(src_blk == tgt_blk)
        st = ei_calc(flags)
        st["period"] = pname
        pol_by_period.append(st)
        h_val, j_val = _shannon_stats(pcounts)
        polity_entropy_by_period.append({
            "period": pname,
            "n_political": sum(pcounts.values()),
            "active_polities": len(pcounts),
            "shannon_entropy_bits": h_val,
            "evenness_j": j_val,
        })

    hmap = {h["id"]: h for h in holders}
    kin_flags = []
    for e in edges:
        if e["type"] != "KIN":
            continue
        ha, hb = hmap.get(e["from"]), hmap.get(e["to"])
        if not ha or not hb:
            continue
        pa, pb = ha.get("place_id"), hb.get("place_id")
        if pa and pb and pa != "PLACE:UMUM" and pb != "PLACE:UMUM":
            kin_flags.append(pa == pb)

    # Entropi geografis per dekade (holders + attestations non-PLACE:UMUM)
    dec_bins = {}
    for a in attestations:
        if a["place_id"] == "PLACE:UMUM":
            continue
        d0 = (a["year"] // 10) * 10
        dec_bins.setdefault(d0, {})[a["place_id"]] = dec_bins.get(d0, {}).get(a["place_id"], 0) + 1
    for h in holders:
        if h["place_id"] == "PLACE:UMUM":
            continue
        d0 = (h["period"][0] // 10) * 10
        dec_bins.setdefault(d0, {})[h["place_id"]] = dec_bins.get(d0, {}).get(h["place_id"], 0) + 1

    geo_by_decade = []
    for d0 in sorted(dec_bins):
        counts = dec_bins[d0]
        h_val, j_val = _shannon_stats(counts)
        geo_by_decade.append({
            "decade": f"{d0}-an",
            "start_year": d0,
            "n_records": sum(counts.values()),
            "active_places": len(counts),
            "shannon_entropy_bits": h_val,
            "evenness_j": j_val,
        })

    mc_counts = {a["id"]: len(a.get("holder_ids", [])) for a in multiclaim.get("arenas", []) if a.get("holder_ids")}
    mc_h, mc_j = _shannon_stats(mc_counts)
    mc_unique = len({hid for a in multiclaim.get("arenas", []) for hid in a.get("holder_ids", [])})

    centrality = _build_networkx_centrality(holders, edges, hmap)
    scipy_checks = _build_scipy_ei_checks(pol_by_period)

    return {
        "formulas": {
            "ei_index": "EI = (E - I) / (E + I), rentang [-1, +1]; -1 = seluruh ikatan di dalam blok sendiri, +1 = seluruh ikatan lintas blok.",
            "shannon_entropy": "H(t) = -sum(p_i * log2(p_i)) dalam bit; J(t) = H(t) / log2(K) kemerataan [0, 1] (0 = terpusat pada 1 simpul, 1 = terbagi merata lintas K simpul).",
        },
        "ei_index": {
            "political_overall": ei_calc(pol_all),
            "political_by_period": pol_by_period,
            "kin_by_place": ei_calc(kin_flags),
        },
        "shannon_entropy": {
            "geo_by_decade": geo_by_decade,
            "political_by_period": polity_entropy_by_period,
            "multiclaim_keyser_1680_1692": {
                "n_arenas": len(mc_counts),
                "n_assignments": sum(mc_counts.values()),
                "unique_holders": mc_unique,
                "shannon_entropy_bits": mc_h,
                "evenness_j": mc_j,
            },
        },
        "centrality": centrality,
        "scipy_checks": scipy_checks,
        "cross_model_note": (
            "Metrik jaringan deskriptif ini mendampingi halaman /riset/pemodelan/ "
            "(Model 2 Rantai Markov dalam audit denominator dan Model 3 jalur temporal "
            "deskriptif bebas-jitter; jalur Hawkes waktu-titik terdahulu berstatus arsip eksploratif)."
        ),
        "caution": (
            "Metrik E-I dan Shannon H(t) adalah ukuran deskriptif atas korpus VOC yang dibaca, bergantung pada kepadatan "
            "inventaris yang diekstrak, dan bukan bukti hubungan kausal ataupun penyatuan identitas biologis."
        ),
    }


def _build_networkx_centrality(holders, edges, hmap):
    """Hitung betweenness centrality aktor & proyeksi tempat serta modularitas komunitas dengan networkx."""
    try:
        import networkx as nx
    except ImportError:
        return {"available": False, "top_bridging_holders": [], "top_bridging_places": [], "communities": {"n_communities": 0, "modularity_q": 0.0, "groups": []}, "caution": "networkx tidak tersedia."}

    G = nx.Graph()
    for h in holders:
        G.add_node(h["id"])
    Gp = nx.Graph()
    place_labels = {pid: lbl for pid, lbl, *_ in PLACE_DEFS}

    for e in edges:
        if e.get("type") not in ("KIN", "TITLE_CHAIN", "CANDIDATE_SAME_HOLDER", "SAME_PASSAGE", "PLACE_LINK"):
            continue
        u, v = e.get("from"), e.get("to")
        if u not in hmap or v not in hmap or u == v:
            continue
        G.add_edge(u, v)
        pu, pv = hmap[u].get("place_id"), hmap[v].get("place_id")
        if pu and pv and pu != pv and "PLACE:UMUM" not in (pu, pv):
            w = Gp[pu][pv]["weight"] + 1 if Gp.has_edge(pu, pv) else 1
            Gp.add_edge(pu, pv, weight=w)

    # Hubungkan tempat yang berbagi garis gelar (title_line_id) yang sama
    by_title = {}
    for h in holders:
        tid, pid = h.get("title_line_id"), h.get("place_id")
        if tid and pid and pid != "PLACE:UMUM":
            by_title.setdefault(tid, set()).add(pid)
    for pids in by_title.values():
        plist = sorted(pids)
        for i in range(len(plist)):
            for j in range(i + 1, len(plist)):
                pu, pv = plist[i], plist[j]
                w = Gp[pu][pv]["weight"] + 1 if Gp.has_edge(pu, pv) else 1
                Gp.add_edge(pu, pv, weight=w)

    hb = nx.betweenness_centrality(G) if G.number_of_nodes() else {}
    top_holders = [
        {
            "id": hid,
            "label": hmap[hid]["label"],
            "place_id": hmap[hid]["place_id"],
            "period": hmap[hid]["period"],
            "betweenness": round(score, 4),
            "degree": G.degree(hid),
        }
        for hid, score in sorted(hb.items(), key=lambda kv: (-kv[1], -G.degree(kv[0]), kv[0]))[:10]
        if score > 0
    ]

    pb = nx.betweenness_centrality(Gp) if Gp.number_of_nodes() else {}
    top_places = [
        {
            "place_id": pid,
            "label": place_labels.get(pid, pid.replace("PLACE:", "").title()),
            "betweenness": round(score, 4),
            "degree": Gp.degree(pid),
        }
        for pid, score in sorted(pb.items(), key=lambda kv: (-kv[1], -Gp.degree(kv[0]), kv[0]))[:8]
    ]

    comms_out = []
    mod_q = 0.0
    if Gp.number_of_edges() > 0:
        comms = list(nx.algorithms.community.greedy_modularity_communities(Gp, weight="weight"))
        mod_q = round(float(nx.algorithms.community.modularity(Gp, comms, weight="weight")), 3)
        for idx, c in enumerate(comms, 1):
            members = sorted(c)
            comms_out.append({
                "community_id": idx,
                "size": len(members),
                "places": [place_labels.get(p, p.replace("PLACE:", "")) for p in members],
            })

    return {
        "available": True,
        "engine": f"networkx {nx.__version__}",
        "nodes_holders": G.number_of_nodes(),
        "edges_holders": G.number_of_edges(),
        "nodes_places": Gp.number_of_nodes(),
        "edges_places": Gp.number_of_edges(),
        "top_bridging_holders": top_holders,
        "top_bridging_places": top_places,
        "communities": {"n_communities": len(comms_out), "modularity_q": mod_q, "groups": comms_out},
        "caution": "Sentralitas perantara (betweenness) dan modularitas mencerminkan kepadatan atestasi serta garis gelar yang tercatat dalam arsip VOC, bukan peringkat kekuasaan absolut.",
    }


def _build_scipy_ei_checks(pol_by_period):
    """Uji eksak Fisher atas pergeseran ikatan politik internal vs eksternal (pra-1664 vs 1664+)."""
    try:
        from scipy.stats import fisher_exact
    except ImportError:
        return {"available": False}
    pre_ext = sum(p["external_ties"] for p in pol_by_period if p["period"] in ("<1660", "1660-1663"))
    pre_int = sum(p["internal_ties"] for p in pol_by_period if p["period"] in ("<1660", "1660-1663"))
    post_ext = sum(p["external_ties"] for p in pol_by_period if p["period"] in ("1664-1669", "1670-1681"))
    post_int = sum(p["internal_ties"] for p in pol_by_period if p["period"] in ("1664-1669", "1670-1681"))
    if (pre_ext + pre_int) == 0 or (post_ext + post_int) == 0:
        return {"available": False}
    odds_ratio, p_val = fisher_exact([[post_ext, post_int], [pre_ext, pre_int]])
    return {
        "available": True,
        "test": "Fisher exact (ikatan politik eksternal vs internal: 1664+ vs <=1663)",
        "odds_ratio": round(float(odds_ratio), 3),
        "p_value": round(float(p_val), 6),
        "table": {"post_external": post_ext, "post_internal": post_int, "pre_external": pre_ext, "pre_internal": pre_int},
    }


def build(seed_path=SEED):
    raw = Path(seed_path).read_bytes()
    seed = json.loads(raw.decode("utf-8"))
    errs = S.validate(seed)
    if errs:
        raise ValueError("benih tidak valid: " + "; ".join(errs[:5]))
    tl_src = {t["title_line_id"]: t for t in seed["title_lines"]}
    group_of = {tid: gid for gid, _, tids in GROUPS for tid in tids}
    missing = sorted(set(tl_src) - set(group_of))
    if missing:
        raise ValueError(f"garis gelar tanpa kelompok tata letak: {missing}")

    # kolom: lokal dan eksonim pada bidang z berbeda, x berurutan per kelompok
    groups, title_lines, x = [], [], 0.0
    for gid, label, tids in GROUPS:
        gx0 = x
        local = [t for t in tids if t in tl_src and tl_src[t]["layer"] == "LOCAL_GELAR"]
        exo = [t for t in tids if t in tl_src and tl_src[t]["layer"] != "LOCAL_GELAR"]
        width = max(len(local), len(exo), 1)
        for row, z in ((local, Z_LOCAL), (exo, Z_EXONYM)):
            for i, tid in enumerate(row):
                t = tl_src[tid]
                title_lines.append({
                    "id": tid, "label": t["label"], "layer": t["layer"], "group": gid,
                    "x": round(gx0 + i * COL_GAP, 3), "z": z, "source_forms": t["source_forms"],
                    "note": t.get("note"), "exonym_of": t.get("exonym_of"),
                    "exonym_candidate_of": t.get("exonym_candidate_of", []),
                    "holder_model": t["holder_model"], "researcher_gloss": t.get("researcher_gloss")})
        groups.append({"id": gid, "label": label, "x_start": gx0, "x_end": round(gx0 + (width - 1) * COL_GAP, 3)})
        x = gx0 + (width - 1) * COL_GAP + COL_GAP + GROUP_GAP
    tl = {t["id"]: t for t in title_lines}

    def y_of(period):
        return round((period[0] + period[1]) / 2 - YEAR_MIN, 3)

    voc_side = json.loads(VOC_AFF.read_text(encoding="utf-8")) if VOC_AFF.exists() else {"holders": {}, "title_lines": {}}
    place_ctx = json.loads(PLACE_CTX.read_text(encoding="utf-8"))["holders"] if PLACE_CTX.exists() else {}
    holders, pos, voc_excluded = [], {}, []
    for h in sorted(seed["holders"], key=lambda h: h["holder_id"]):
        if h["holder_kind"] == "EUROPEAN_BESTOWED":   # orang Eropa (pejabat VOC) yang disebut diberi gelar: bukan pemegang adat; tetap di seed, tidak di pohon
            voc_excluded.append({"id": h["holder_id"], "label": h["source_form"], "period": h["period"], "reason": "EUROPEAN_BESTOWED"})
            continue
        per = _period(h["period"])
        clean_lbl = _clean_holder_label(h["holder_id"], h["source_form"])
        rec = {"id": h["holder_id"], "label": clean_lbl, "kind": h["holder_kind"], "title_line_id": h.get("title_line_id"),
               "place_id": _place_of_holder(h.get("place_hint"), h["source_form"]),
               "period": per, "y": y_of(per), "place_hint": h.get("place_hint"), "identity_status": h["identity_status"],
               "note": h.get("note"), "polity": h.get("polity"), "evidence": [_ev(e) for e in h.get("evidence", [])],
               "voc": voc_side["holders"].get(h["holder_id"])}
        if clean_lbl != h["source_form"]:
            rec["raw_label"] = h["source_form"]
        if h["holder_id"] in place_ctx:   # tempat dari konteks kalimat (bukan dari kutipan holder sendiri)
            pc = place_ctx[h["holder_id"]]
            rec["place_id"], rec["place_context"] = pc["place_id"], {"status": pc["status"], "basis": pc["basis"]}
        if rec["title_line_id"]:
            col = tl[rec["title_line_id"]]
            rec["x"], rec["z"] = col["x"], col["z"]
        holders.append(rec)
    hmap = {h["id"]: h for h in holders}

    # pemegang tanpa garis gelar: tambatkan pada pemegang bergelar yang terhubung (sisi kerabat atau tautan), geser deterministik
    neigh = {}
    for k in seed["kin_edges"]:
        neigh.setdefault(k["from_id"], []).append(k["to_id"]); neigh.setdefault(k["to_id"], []).append(k["from_id"])
    for lk in seed.get("holder_links", []):
        neigh.setdefault(lk["a"], []).append(lk["b"]); neigh.setdefault(lk["b"], []).append(lk["a"])
    used = {}
    pending = [h for h in holders if "x" not in h]
    for _ in range(4):  # beberapa putaran: tambatan bisa berantai
        for h in pending:
            if "x" in h:
                continue
            anchor = next((hmap[n] for n in sorted(neigh.get(h["id"], [])) if n in hmap and "x" in hmap[n]), None)
            if anchor:
                i = used.get(anchor["id"], 0) + 1; used[anchor["id"]] = i
                h["x"], h["z"], h["anchor"] = round(anchor["x"] + 1.2 * ((i + 1) // 2) * (1 if i % 2 else -1), 3), round(anchor["z"] + 1.5, 3), anchor["id"]
    orphan_x = x
    orphans = sorted((h for h in holders if "x" not in h), key=lambda h: h["id"])
    for i, h in enumerate(orphans):
        h["x"], h["z"], h["anchor"] = round(orphan_x + i * 1.2, 3), Z_LOCAL + 1.5, None
    if orphans:
        groups.append({"id": "TANPA_GARIS", "label": "Nama tanpa garis gelar (tidak tertambat)", "x_start": orphan_x,
                       "x_end": round(orphan_x + (len(orphans) - 1) * 1.2, 3)})
    # pastikan posisi unik (pemegang pada kolom dan tahun yang sama)
    seen = {}
    for h in holders:
        key = (h["x"], h["y"], h["z"])
        if key in seen:
            seen[key] += 1
            h["z"] = round(h["z"] + 0.6 * seen[key], 3)
        else:
            seen[key] = 0

    edges = []
    for k in sorted(seed["kin_edges"], key=lambda k: k["edge_id"]):
        edges.append({"id": k["edge_id"], "type": "KIN", "from": k["from_id"], "to": k["to_id"], "relation_type": k["relation_type"],
                      "kin_term": k["kin_term_source"], "confidence": k["confidence"], "caveat": k.get("interpretation_caveat"),
                      "quote": k["quote"], "locator": dict(k["locator"], corpus=_corpus(k["locator"]))})
    for a in sorted(seed["alias_statements"], key=lambda a: a["alias_id"]):
        own = hmap[a["holder_id"]]["title_line_id"]
        for t in title_lines:
            if t["id"] == own:
                continue
            forms = [_norm(f) for f in t["source_forms"]]
            if any(_norm(af) and any(f and (f == _norm(af) or f in _norm(af)) for f in forms) for af in a["alias_forms"]):
                edges.append({"id": f"{a['alias_id']}->{t['id']}", "type": "ALIAS", "from": a["holder_id"], "to": t["id"],
                              "alias_forms": a["alias_forms"], "scope": a["scope"], "note": a.get("note"),
                              "evidence": [_ev(e) for e in a.get("evidence", [])]})
    for lk in sorted(seed.get("holder_links", []), key=lambda l: l["link_id"]):
        edges.append({"id": lk["link_id"], "type": "CANDIDATE_SAME_HOLDER", "from": lk["a"], "to": lk["b"],
                      "status": lk["status"], "basis": lk.get("basis")})
    for t in title_lines:
        if t.get("exonym_of"):
            edges.append({"id": f"EXO:{t['id']}->{t['exonym_of']}", "type": "EXONYM_OF", "from": t["id"], "to": t["exonym_of"]})
        for c in t.get("exonym_candidate_of", []):
            edges.append({"id": f"EXOC:{t['id']}->{c}", "type": "EXONYM_CANDIDATE", "from": t["id"], "to": c})

    # keterangan hubungan VOC pada garis gelar: sidecar dahulu; eksonim VOC dan garis tanpa pemegang ditandai otomatis
    used = {h["title_line_id"] for h in holders if h["title_line_id"]}
    for t in title_lines:
        t["voc"] = voc_side["title_lines"].get(t["id"])
        if t["voc"] is None and t["id"] not in used:
            t["voc"] = {"relation": "TANPA_PEMEGANG", "explain": "Garis ini ada di benih tetapi belum punya pemegang (tidak ada atestasi pada pemegang)." + (" Bentuk eksonim VOC (L1), bukan gelar lokal." if t["layer"] == "L1_VOC_EXONYM" else "")}
        elif t["voc"] is None and t["layer"] == "L1_VOC_EXONYM":
            t["voc"] = {"relation": "LABEL_VOC", "explain": "Istilah/eksonim VOC (L1): label buatan VOC bagi penguasa lokal, bukan gelar adat; tidak diasumsikan resmi."}

    # garis gelar yang sama: hubungkan pemegang berurutan menurut tahun (bukan suksesi, bukan identitas)
    # Untuk gelar yang unik per lokasi (PER_PLACE_TITLE_LINES), penautan hanya dalam tempat yang sama (tidak lintas lokasi).
    PER_PLACE_TITLE_LINES = {"TITLE:RADJA_NANGSATTI"}
    by_line = {}
    for h in holders:
        tid = h["title_line_id"]
        if not tid:
            continue
        if tid in PER_PLACE_TITLE_LINES:
            if h["place_id"] != "PLACE:UMUM":
                by_line.setdefault((tid, h["place_id"]), []).append(h)
        else:
            by_line.setdefault((tid, None), []).append(h)
    for tid, pid in sorted(by_line, key=lambda k: (k[0], k[1] or "")):
        seq = sorted(by_line[(tid, pid)], key=lambda h: (h["period"][0], h["period"][1], h["id"]))
        for a, b in zip(seq, seq[1:]):
            edge = {"id": f"TC:{a['id']}->{b['id']}", "type": "TITLE_CHAIN", "from": a["id"], "to": b["id"], "title_line_id": tid,
                    "note": ("Urutan tahun pada garis gelar yang sama di lokasi yang sama; bukan suksesi dan bukan pernyataan identitas."
                             if pid else "Urutan tahun pada garis gelar yang sama; bukan suksesi dan bukan pernyataan identitas.")}
            if pid:
                edge["place_id"] = pid
            edges.append(edge)

    # nama tanpa garis gelar dan tanpa sisi lain: hubungkan menurut tempat yang sama (urutan tahun), jelas bukan kerabat
    linked = set()
    for e in edges:
        if e["type"] in ("KIN", "CANDIDATE_SAME_HOLDER", "ALIAS"):
            linked |= {e["from"], e["to"]}
    peers = {}
    for h in holders:
        if not h["title_line_id"] and h["id"] not in linked and h["place_id"] != "PLACE:UMUM":
            peers.setdefault(h["place_id"], []).append(h)
    for pid in sorted(peers):
        seq = sorted(peers[pid], key=lambda h: (h["period"][0], h["period"][1], h["id"]))
        for a, b in zip(seq, seq[1:]):
            edges.append({"id": f"PL:{a['id']}->{b['id']}", "type": "PLACE_LINK", "from": a["id"], "to": b["id"], "place_id": pid,
                          "note": "Disebut di tempat yang sama, urutan tahun; bukan kerabat, bukan identitas, bukan suksesi."})

    # sisa nama tanpa sisi apa pun: hubungkan yang disebut pada kutipan sumber yang sama (berkas sama, jarak baris kecil)
    seen = set()
    for e in edges:
        if e["type"] in ("KIN", "CANDIDATE_SAME_HOLDER", "ALIAS", "TITLE_CHAIN", "PLACE_LINK"):
            seen |= {e["from"], e["to"]}
    rest = [h for h in holders if h["id"] not in seen and h["evidence"]]
    byfile = {}
    for h in holders:
        if h["evidence"]:
            loc = h["evidence"][0]["locator"]
            byfile.setdefault(loc.get("file") or loc.get("corpus") or "", []).append((loc.get("line_start") or 0, h))
    for h in sorted(rest, key=lambda h: h["id"]):
        loc = h["evidence"][0]["locator"]
        cands = [(abs(ln - (loc.get("line_start") or 0)), o["id"], o) for ln, o in byfile.get(loc.get("file") or loc.get("corpus") or "", [])
                 if o["id"] != h["id"] and abs(ln - (loc.get("line_start") or 0)) <= 5]
        if not cands:
            continue
        o = sorted(cands, key=lambda c: (c[0], c[1]))[0][2]
        a, b = sorted((h, o), key=lambda x: (x["period"][0], x["id"]))
        eid = f"SP:{a['id']}->{b['id']}"
        if not any(x["id"] == eid for x in edges):
            edges.append({"id": eid, "type": "SAME_PASSAGE", "from": a["id"], "to": b["id"],
                          "note": "Disebut pada kutipan sumber yang sama (berkas yang sama, baris berdekatan); bukan kerabat, bukan identitas, bukan suksesi."})

    claims = json.loads(CLAIMS.read_text(encoding="utf-8")) if CLAIMS.exists() else {"sources": {}, "claims": []}
    by_id = {}
    for c in claims["claims"]:
        for i in c["links"]:
            by_id.setdefault(i, []).append(c["claim_id"])
    secondary = {"sources": claims["sources"], "claims": claims["claims"], "by_id": {k: sorted(v) for k, v in sorted(by_id.items())}}
    attestations = []
    if ROSTER.exists():
        import csv
        with open(ROSTER, newline="", encoding="utf-8") as fh:
            rows = [r for r in csv.DictReader(fh) if r["region"] in ("WESTCOAST", "INLAND")]
        gx = {g["id"]: g for g in groups}
        slot = {}
        for r in rows:
            if r["region"] == "INLAND":
                gid = "MINANGKABAU"
            else:
                place = (r["polity_or_place"] + " " + r["actor_form_source"]).lower()
                gid = next((g for g, pat in PLACE_GROUPS if re.search(pat, place)), "PESISIR_LAIN")
            year = int(r["year"]); k = slot.get((gid, year), 0); slot[(gid, year)] = k + 1
            g = gx[gid]
            _asg = PLACE_ASSIGN.get(r["roster_id"])
            attestations.append({
                "id": r["roster_id"], "year": year, "y": year - YEAR_MIN, "group": gid,
                "place_id": (_asg["place_id"] if _asg else "PLACE:MINANGKABAU" if r["region"] == "INLAND" and _place_of(r["polity_or_place"]) == "PLACE:UMUM" else _place_of(r["polity_or_place"], r["actor_form_source"])),
                "x": round(g["x_start"] + (k % 6) * 0.9, 3), "z": round(Z_ATTEST + (k // 6) * 0.8, 3),
                "place": r["polity_or_place"], "region": r["region"], "actor": r["actor_form_source"], "title": r["title_form_source"],
                "layer": r["layer"], "role": r["role"], "voice": r["voice"], "relation_phrase": r["relation_phrase"],
                "quote": r["quote"], "notes": r["notes"][:300],
                "locator": {"corpus": "DR", "volume": r["volume"], "line_start": int(r["line_start"]), "line_end": int(r["line_end"])}})
            if _asg:
                attestations[-1]["place_status"] = _asg["status"]; attestations[-1]["place_note"] = _asg["note"]
    POL_CLASSES = {"SUBORDINATION", "OVERLORDSHIP_TRIBUTE", "APPOINTMENT_REPRESENTATION", "ALLIANCE_AGREEMENT", "HOSTILITY_CONFLICT"}
    pol_by = {}
    if POLITICAL.exists():
        import csv as _csv
        with open(POLITICAL, newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                pol_by[r["roster_id"]] = {"relation_class": r["relation_class"], "political": r["relation_class"] in POL_CLASSES, "other_party": r["other_party_form"],
                                          "polity": r["other_party_polity"], "valence": r["valence"], "common_enemy": r["common_enemy_signal"],
                                          "voc_signal": r["voc_pragmatism_signal"], "basis": r["basis_phrase"], "confidence": r["confidence"], "rationale": r["rationale"]}
    for a in attestations:
        if a["id"] in pol_by:
            a["pol"] = pol_by[a["id"]]
    periods = []
    for name, lo, hi in (("<1660", 0, 1659), ("1660-1663", 1660, 1663), ("1664-1669", 1664, 1669), ("1670-1681", 1670, 1700)):
        ps = [a for a in attestations if a.get("pol") and lo <= a["year"] <= hi]
        pp = [a for a in ps if a["pol"]["political"]]
        aceh = [a for a in pp if a["pol"]["polity"] == "ACEH"]
        periods.append({
            "period": name, "n_rows": len(ps), "n_political": len(pp), "aceh_political": len(aceh),
            "aceh_share": round(len(aceh) / len(pp), 3) if pp else 0,
            "aceh_subordination": sum(1 for a in aceh if a["pol"]["relation_class"] == "SUBORDINATION"),
            "aceh_overlordship": sum(1 for a in aceh if a["pol"]["relation_class"] in ("OVERLORDSHIP_TRIBUTE", "APPOINTMENT_REPRESENTATION")),
            "aceh_hostility": sum(1 for a in aceh if a["pol"]["relation_class"] == "HOSTILITY_CONFLICT"),
            "anti_aceh": sum(1 for a in ps if a["pol"]["common_enemy"] == "ANTI_ACEH"),
            "voc_political": sum(1 for a in pp if a["pol"]["polity"] == "VOC"),
            "voc_contract_protection": sum(1 for a in ps if a["pol"]["voc_signal"] in ("SEEKS_VOC_PROTECTION", "VOC_CONTRACT")),
            "voc_trade": sum(1 for a in ps if a["pol"]["voc_signal"] == "VOC_TRADE")})
    political_summary = {
        "note": "Ringkasan deskriptif untuk menguji hipotesis peneliti (teori konflik: musuh bersama Aceh sekitar 1660; pragmatisme penguasa lokal terhadap VOC). Ini bukan kesimpulan: sinyal hanya dihitung bila tertulis, dan roster adalah ekstraksi terarah, bukan sampel acak.",
        "caveats": ["Periode 1664-1669 dibesarkan oleh satu surat 1664 (20 penanda tangan 'wegen de kroone van Aetsji' dicatat sebagai wakil Aceh).",
                    "Sebelum 1660 hampir semua relasi politik adalah ke Aceh sebagai atasan; satu-satunya permusuhan tertulis (1659) menyebut pesisir terbelah: sebagian ingin lepas, sebagian bertahan.",
                    "Jumlah baris per periode mengikuti kepadatan volume yang tersedia dan upaya ekstraksi, jadi bandingkan pangsa, bukan jumlah."],
        "periods": periods}
    alliance_edges, evidence_gaps = build_alliances(claims["claims"])
    pn = {p["place_note_id"]: p for p in seed["place_notes"]}
    places = []
    for pid, label, pat, gloss, status in PLACE_DEFS:
        ats = [a for a in attestations if a["place_id"] == pid]; hs = [h for h in holders if h["place_id"] == pid]
        yrs = [a["year"] for a in ats] + [p for h in hs for p in h["period"]]
        if pid in pn:
            gloss, status = pn[pid]["gloss"], "HYPOTHESIS_RESEARCHER"
        places.append({"id": pid, "label": label, "gloss": gloss, "status": status, "pattern": pat, "n_attestations": len(ats), "n_holders": len(hs),
                       "n_graf_v2": 0, "zone": PLACE_ZONE.get(pid, "RANTAU_LUAR"), "graf_v2_place_id": PLACE_GRAF_V2_ID.get(pid),
                       "first_year": min(yrs) if yrs else None, "last_year": max(yrs) if yrs else None,
                       "slot_x": PLACE_SLOTS[pid][0], "lane_z": PLACE_SLOTS[pid][1], "variants": PLACE_VARIANTS.get(pid, []), "researcher_glosses": [dict(g, source=PLACE_GLOSS_SRC) for g in PLACE_GLOSS_LIST if g["place_id"] == pid], "source_forms": sorted({a["place"] for a in ats if a["place"]})[:12]})
    for pid, label, gloss, status, gv2_pid in EXTRA_GRAF_V2_PLACES:
        places.append({"id": pid, "label": label, "gloss": gloss, "status": status, "pattern": "", "n_attestations": 0, "n_holders": 0,
                       "n_graf_v2": 0, "zone": PLACE_ZONE.get(pid, "RANTAU_LUAR"), "graf_v2_place_id": gv2_pid,
                       "first_year": None, "last_year": None,
                       "slot_x": PLACE_SLOTS[pid][0], "lane_z": PLACE_SLOTS[pid][1], "variants": [], "researcher_glosses": [], "source_forms": []})
    anchors = []
    plx = {p["id"]: p for p in places}
    for polity, (ax, az, label) in {"ACEH": (-14, -18, "Aceh (utara)"), "VOC": (44, 14, "VOC (Padang/Batavia)"), "OTHER": (152, -18, "Pihak luar lain"),
                                    "JAMBI": (68, -18, "Jambi"), "BANTEN": (152, 4, "Banten")}.items():
        anchors.append({"polity": polity, "label": label, "x": ax, "z": az})
    for polity, pid in {"MINANGKABAU_KING": "PLACE:MINANGKABAU", "SUNGAI_PAGU": "PLACE:SUNGAI_PAGU", "BANDA_X": "PLACE:BANDAR_X", "INDRAPURA": "PLACE:INDRAPURA",
                        "PADANG_LOCAL": "PLACE:PADANG", "BAYANG_LOCAL": "PLACE:BAYANG", "KUBUANG_TIGO_BALEH": "PLACE:KUBUANG_TIGO_BALEH", "PRIAMAN_LOCAL": "PLACE:PRIAMAN", "PAINAN_LOCAL": "PLACE:PAINAN", "TIKU_LOCAL": "PLACE:TIKU",
                        "OTHER_LOCAL": "PLACE:UMUM", "NONE": "PLACE:UMUM"}.items():
        anchors.append({"polity": polity, "label": plx[pid]["label"], "x": plx[pid]["slot_x"], "z": plx[pid]["lane_z"]})
    import math
    members = {}
    for a in attestations:
        members.setdefault((a["place_id"], a["year"]), []).append((0, a["id"], a, a["actor"]))
    for h in holders:
        members.setdefault((h["place_id"], h["period"][0]), []).append((1, h["id"], h, h["label"]))
    slot = {p["id"]: (p["slot_x"], p["lane_z"]) for p in places}
    # Proyeksi simpul Graf v2 untuk 20 wilayah baru + PLACE:PASAMAN agar seluruh 48 wilayah kanonik tampil berisi di mode Klaster tempat
    graf_v2_nodes = []
    gv2_members = {}
    if GRAPH_V2_DATA.exists():
        gv2 = json.loads(GRAPH_V2_DATA.read_text(encoding="utf-8"))
        target_gv2_map = {gv2_pid: pid for pid, _, _, _, gv2_pid in EXTRA_GRAF_V2_PLACES}
        target_gv2_map.update(EXTRA_GV2_PROJECTION_PIDS)
        seen_gv2 = set()
        for n in gv2.get("nodes", []):
            if n.get("kind") == "PLACE":
                continue
            ys = n.get("year_start")
            if not isinstance(ys, int) or not (YEAR_MIN <= ys <= YEAR_MAX):
                continue
            for gp in (n.get("place_ids") or []):
                if gp not in target_gv2_map:
                    continue
                rpid = target_gv2_map[gp]
                if (rpid, n["key"]) in seen_gv2:
                    continue
                seen_gv2.add((rpid, n["key"]))
                rec = {
                    "id": f"GV2:{rpid}:{n['key']}",
                    "place_id": rpid,
                    "year": ys,
                    "year_end": n.get("year_end") or ys,
                    "label": n.get("label", n["key"])[:110],
                    "kind": n.get("kind", "ACTOR"),
                    "domain": n.get("domain", "PAINAN_PASISIA"),
                    "epistemic_tier": n.get("epistemic_tier", "KORPUS_CETAK"),
                    "source_locator": n.get("source_locator", "")[:120],
                    "note": (n.get("anti_conflation_note") or "")[:140],
                }
                graf_v2_nodes.append(rec)
                gv2_members.setdefault((rpid, ys), []).append(rec)
                plx[rpid]["n_graf_v2"] += 1
                if plx[rpid]["first_year"] is None or ys < plx[rpid]["first_year"]:
                    plx[rpid]["first_year"] = ys
                ye = rec["year_end"] if isinstance(rec["year_end"], int) else ys
                if plx[rpid]["last_year"] is None or ye > plx[rpid]["last_year"]:
                    plx[rpid]["last_year"] = ye

    for (pid, year), ms in sorted(gv2_members.items()):
        sx, sz = slot[pid]
        for i, rec in enumerate(ms):
            r = 0.55 * math.sqrt(i); ang = i * GOLDEN
            rec["cluster"] = {"x": round(sx + r * math.cos(ang), 3), "y": year - YEAR_MIN, "z": round(sz + r * math.sin(ang), 3)}

    cards = []
    for (pid, year), ms in sorted(members.items()):
        ms.sort(key=lambda t: (t[0], t[1]))
        sx, sz = slot[pid]
        for i, (_, _, rec, _) in enumerate(ms):
            r = 0.55 * math.sqrt(i); ang = i * GOLDEN
            rec["cluster"] = {"x": round(sx + r * math.cos(ang), 3), "y": year - YEAR_MIN, "z": round(sz + r * math.sin(ang), 3)}
        uniq_names, n_unique = _dedup_card_names(ms)
        cards.append({"place_id": pid, "year": year, "n": len(ms), "n_unique": n_unique,
                      "ids": [t[1] for t in ms],
                      "names": uniq_names, "x": sx, "y": year - YEAR_MIN, "z": sz})
    years = [p for h in holders for p in h["period"]]
    tl_by_year, tl_links, tl_unmapped = build_timeline(holders)
    mc_keyser = build_multiclaim_keyser({h["id"] for h in holders})
    return {
        "schema": "adat_viz/1",
        "generated_from": {"seed": str(SEED.relative_to(ROOT)), "seed_sha256": hashlib.sha256(raw).hexdigest()},
        "notice": NOTICE,
        "years": {"min": YEAR_MIN, "max": YEAR_MAX, "attested_min": min(years), "attested_max": max(years)},
        "layout": {"unit_per_year": 1, "z_local": Z_LOCAL, "z_exonym": Z_EXONYM, "z_attest": Z_ATTEST},
        "groups": groups, "title_lines": title_lines, "holders": holders, "voc_excluded": voc_excluded, "edges": edges, "secondary": secondary,
        "attestations": attestations, "places": places, "zones": ZONES, "cluster_cards": cards,
        "graph_v2_cluster_nodes": graf_v2_nodes,
        "paksi_corridor": build_paksi_corridor(places, holders, attestations),
        "political_summary": political_summary, "polity_anchors": anchors,
        "findings": build_findings({h["id"] for h in holders}),
        "multiclaim_keyser": mc_keyser,
        "network_metrics": build_network_metrics(holders, edges, attestations, mc_keyser),
        "succession_patterns": build_succession_patterns(),
        "padang_successions_1713_1762": {
            "label": "Perluasan Suksesi Panglima Radja & Datou Bandhara Padang (1666/1713–1762)",
            "note": "Tabel perluasan deskriptif di luar Bagian 13 (1666–1715); tidak ada klaim dominasi.",
            "rows": _read_csv(PADANG_SUCC_1713_1762) if PADANG_SUCC_1713_1762.exists() else [],
        },
        "crosstest": build_crosstest(),
        "alliance_edges": alliance_edges, "evidence_gaps": evidence_gaps, "ahmad_syah": build_ahmad_syah(),
        "structure": {"structures": [{"id": x["structure_id"], "label": x["label"], "gloss": x.get("researcher_gloss", ""), "note": x.get("note", "")} for x in seed.get("structures", [])],
                      "seats": [{"id": x["seat_id"], "structure_id": x["structure_id"], "label": x["label"], "gloss": x.get("researcher_gloss", ""), "forms": x["source_forms"], "locator": x["evidence"][0]["locator"], "quote": x["evidence"][0]["quote"]} for x in seed.get("seats", [])],
                      "edges": [{"id": x["edge_id"], "kind": x["kind"], "from": x["from_id"], "to": x["to_id"], "quote": x["quote"], "locator": x["locator"], "confidence": x["confidence"], "note": x.get("note", "")} for x in seed.get("structure_edges", [])]},
        "cross_place_titles": cross_place_titles(holders, title_lines),
        "generic_forms": generic_forms(attestations),
        "offices": build_offices(seed),
        "crossread": build_crossread(seed, claims["claims"]),
        "graph_links": build_graph_links(seed, holders),
        "timeline": tl_by_year,
        "timeline_links": tl_links,
        "timeline_unmapped_volumes": tl_unmapped,
        "reading_markers": build_reading_markers(holders),
        "office_statements": _read_layer("office_statements_1700_1790.csv"),
        "place_attributions": _read_layer("place_attributions_1700_1790.csv"),
        "place_notes": [{"id": p["place_note_id"], "source_form": p["source_form"], "gloss": p["gloss"], "status": p["gloss_status"],
                         "decision_note": " ".join(s.strip() for s in re.split(r"(?<=\.)\s+", p.get("note") or "") if "delegasi peneliti" in s),
                         "evidence": [{"quote": e["quote"], "locator": {"volume": e["locator"]["volume"], "file": e["locator"]["file"],
                                                                       "line_start": e["locator"]["line_start"], "line_end": e["locator"]["line_end"]}}
                                      for e in p.get("evidence", [])]}
                        for p in sorted(seed["place_notes"], key=lambda p: p["place_note_id"])],
        "regen_penghulu_model": _load_regen_penghulu_model(holders),
        "math_engine": _build_math_engine_safe(seed, holders, edges, places),
    }


def _build_math_engine_safe(seed, holders, edges, places):
    """Jalankan modul integrasi matematis terpadu secara deterministik (simpan bundel lengkap ke sidecar math_pack.json)."""
    global _LAST_MATH_PACK
    try:
        from adat_viz import math_engine as ME
        manifest, full_pack = ME.build_math_engine(seed, holders, edges, places, YEAR_MIN, YEAR_MAX)
        _LAST_MATH_PACK = full_pack
        return manifest
    except Exception as exc:
        _LAST_MATH_PACK = None
        return {"available": False, "reason": str(exc)}


def _reconcile_spellings_rapidfuzz(elites, lifelines, holders):
    """Cocokkan ejaan tokoh Regen x Penghulu terhadap simpul 3D menggunakan rapidfuzz."""
    node_place_map = {
        "PADANG": {"PLACE:PADANG", "PLACE:PAUH"},
        "SALIDO": {"PLACE:SILLIDA", "PLACE:TAMBANG_SALIDO", "PLACE:PULAU_CINGKUK"},
        "PAINAN": {"PLACE:PAINAN"},
        "INDRAPURA": {"PLACE:INDRAPURA"},
        "PARIAMAN": {"PLACE:PRIAMAN"},
        "TIKU": {"PLACE:TIKU"},
        "BARUS": {"PLACE:BAROS"},
        "PATAPAHAN_KAMPAR": {"PLACE:SIAK_KUANTAN", "PLACE:LUAR"},
        "SIAK_MALAKA": {"PLACE:SIAK_KUANTAN", "PLACE:MALAKA", "PLACE:LUAR"},
        "TARUSAN_BAYANG": {"PLACE:TARUSAN", "PLACE:BAYANG"},
        "BANDA_AIR_HAJI": {"PLACE:AIR_HAJI", "PLACE:BANDAR_X"},
        "SUNGAI_PAGU": {"PLACE:SUNGAI_PAGU"},
        "LIMO_KAUM": {"PLACE:LIMO_KAUM"},
        "PAGARUYUNG": {"PLACE:PAGARUYUNG", "PLACE:SURUASO", "PLACE:MINANGKABAU"},
        "BATAVIA": {"PLACE:BATAVIA", "PLACE:LUAR"},
    }
    try:
        from rapidfuzz import fuzz
    except ImportError:
        return {}, {"available": False, "matched_count": 0, "total_elites": len(elites), "variant_pairs": []}

    def _norm(s):
        return re.sub(r"\([^)]*\)", " ", (s or "").lower()).replace("-", " ").strip()

    def _years_from_label(s):
        ys = [int(x) for x in re.findall(r"\b(1[67]\d{2})\b", s or "")]
        return (min(ys), max(ys)) if ys else (1600, 1799)

    def _best_match(name, node_id, y0, y1):
        target_places = node_place_map.get(node_id, set())
        q = _norm(name)
        best = None
        for h in holders:
            hp = h.get("period") or [0, 0]
            if hp[1] < y0 - 15 or hp[0] > y1 + 15:
                continue
            cand = _norm(h.get("label", ""))
            base = float(fuzz.token_set_ratio(q, cand))
            bonus = 12.0 if h.get("place_id") in target_places else 0.0
            score = base + bonus
            if base >= 64.0 and (best is None or score > best[0]):
                best = (score, base, h)
        return best

    variant_pairs = []
    matched_count = 0
    for e in elites:
        y0, y1 = _years_from_label(e.get("period_label", ""))
        best = _best_match(e.get("display_name", ""), e.get("node_id", ""), y0, y1)
        if best:
            matched_count += 1
            _, raw_score, h = best
            variant_pairs.append({
                "elite_id": e.get("elite_id"),
                "regen_name": e.get("display_name"),
                "holder_id": h["id"],
                "holder_label": h["label"],
                "place_id": h["place_id"],
                "similarity": round(raw_score, 1),
            })

    lf_links = {}
    for r in lifelines:
        best = _best_match(r.get("name", ""), r.get("polity", ""), r.get("start_year", 1600), r.get("end_year", 1799))
        if best:
            _, _, h = best
            lf_links[r["id"]] = {"matched_holder_id": h["id"], "matched_place_id": h["place_id"]}

    variant_pairs.sort(key=lambda x: (-x["similarity"], x["elite_id"]))
    return lf_links, {
        "available": True,
        "engine": "rapidfuzz.fuzz.token_set_ratio",
        "total_elites": len(elites),
        "matched_count": matched_count,
        "unmatched_count": len(elites) - matched_count,
        "variant_pairs": variant_pairs[:16],
        "caution": "Pencocokan ejaan membantu navigasi lintas korpus; kemiripan fonetik/ortografi bukan penyatuan identitas historis.",
    }


def _load_regen_penghulu_model(holders=None):
    bp = ROOT / "tools/regen_swk/out/regen_bundle.json"
    if not bp.exists():
        return {}
    b = json.loads(bp.read_text(encoding="utf-8"))
    models = b.get("models", {})
    tl = models.get("tenure_lifelines", {})
    sem = models.get("semantic_cooccurrence", {})
    lr = models.get("local_roles_and_resistance", {})
    lifelines = tl.get("records", [])
    lf_links, recon = _reconcile_spellings_rapidfuzz(b.get("elites", []), lifelines, holders or [])
    enriched_lifelines = []
    for r in lifelines:
        item = dict(r)
        lk = lf_links.get(r.get("id"))
        if lk:
            item.update(lk)
        enriched_lifelines.append(item)
    return {
        "summary": b.get("summary", {}),
        "survival_summary": tl.get("survival_summary", {}),
        "prevalence_stats": sem.get("prevalence_stats", []),
        "smuggling_stats": lr.get("smuggling_resistance", {}).get("stats", {}),
        "spelling_reconciliation": recon,
        "councils": [
            {
                "polity_id": c.get("polity_id"),
                "polity_name": c.get("polity_name"),
                "node_id": c.get("node_id"),
                "leader_title_pre_voc": c.get("leader_title_pre_voc"),
                "leader_title_voc": c.get("leader_title_voc"),
                "council_size": c.get("council_size"),
                "voc_oversight_mechanism": c.get("voc_oversight_mechanism"),
                "locator": c.get("locator"),
            }
            for c in b.get("councils", [])
        ],
        "lifelines": enriched_lifelines,
    }


def dumps(v):
    return json.dumps(v, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def dumps_compact(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    built = build()
    OUT.write_text(dumps(built), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
    if _LAST_MATH_PACK is not None:
        MATH_PACK_OUT.write_text(dumps_compact(_LAST_MATH_PACK), encoding="utf-8")
        print("wrote", MATH_PACK_OUT.relative_to(ROOT))
