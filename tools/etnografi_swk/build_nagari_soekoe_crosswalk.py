#!/usr/bin/env python3
"""Membangun matriks uji silang sebaran suku per nagari (`swk_nagari_soekoe_crosswalk.csv`)
yang menyandingkan korpus VOC XVII–XVIII, L.C. Westenenk (1918), dan Darwis Thaib (1965)
secara terpisah tanpa proyeksi mundur.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_CSV = ROOT / "data/research/etnografi_swk/swk_nagari_soekoe_crosswalk.csv"

HEADERS = [
    "crosswalk_id",
    "nagari_or_corridor",
    "luhak_or_zone",
    "place_id_graf_v2",
    "voc_xvii_xviii_evidence",
    "westenenk_1918_soekoe",
    "darwis_thaib_1965_layer",
    "overlap_status",
    "source_locators",
    "epistemic_note",
]

ROWS = [
    (
        "XW-NAGARI-01",
        "Koto Lawèh (VI Koto, Batipuah–X Koto)",
        "Luhak Agam / Afdeeling Batipoeh en X Koto",
        "PL-BATIPUAH",
        "Hitung kolektif souccos di 9 nagari Batipuah–Singkarak (1713) tanpa rincian nama suku; 7+7 regent Batipuah (1712).",
        "I. Koto (III niniek), II. Si Koembang (III niniek), III. Goetji (III niniek), IV. Pisang (III niniek) — 12 penghulu suku adat.",
        "Tradisi 7 suku Batipuah: Panjalai, Sikumbang, Malaju, Gutji, Koto, Pisang, Djambak.",
        "COUNT_ONLY_IN_VOC",
        "NA 8504_0106–0107; NA 8503_0339; westenenk_nagari.md L2506–2520; darwis-thaib-1965 L79–80",
        "Sumber VOC 1713 hanya mencatat jumlah suku per nagari di jalur Batipuah–Singkarak; rincian nama Koto, Sikumbang, Guci, dan Pisang berasal dari lapisan etnografi 1918/1965.",
    ),
    (
        "XW-NAGARI-02",
        "Panjalajan (VI Koto, Batipuah–X Koto)",
        "Luhak Agam / Afdeeling Batipoeh en X Koto",
        "PL-BATIPUAH",
        "Berada di orbit Batipuah–X Koto (NA 8502_0278, 8504_0106); nama Panjalajan tidak dirinci per suku dalam arsip VOC.",
        "I. Koto (IV niniek), II. Panjalai (VIII niniek), III. Djambak (IV niniek), IV. Si Pisang (IV niniek), V. Si Koembang (I niniek) — total 21 penghulu.",
        "Lima dari tujuh suku tradisi Batipuah (Koto, Panjalai, Djambak, Pisang, Sikumbang).",
        "VOC_SILENT_TRADITION_ONLY",
        "westenenk_nagari.md L2531–2545; darwis-thaib-1965 L79–80",
        "Kelima suku Panjalajan (1918) beririsan leksikal dengan lima gelar suku pada NA 8553 (Panyalai, Jambak, Sikumbang), namun arsip VOC 1711–1713 tidak merinci suku Panjalajan secara terpisah.",
    ),
    (
        "XW-NAGARI-03",
        "Pariangan – Padang Panjang",
        "Luhak Tanah Datar",
        "PL-SURUASO",
        "Dato Bhandara van Priangan turun ke Padang (Feb 1715, NA 8083_0415); Pariangan tercatat dalam daftar koalisi Darek (NA 8083_0487) tanpa rincian nama suku.",
        "Pariangan (8 suku): Dalimo, Dalimo Pandjang, Pidang Lawèh, Paliang (Piliang), Malajoe, Pisang, Koto, Si Koembang; Padang Panjang (5 suku): Dalimo, Piliang Sani, Piliang Lawèh, Koeantan, Dalimo Pandjang.",
        "Pusat tradisi awal Minangkabau di lereng selatan Marapi.",
        "COUNT_ONLY_IN_VOC",
        "NA 8083_0415, 0487; westenenk_nagari.md L2438–2504",
        "VOC merekam kehadiran utusan Dato Bandhara Pariangan (1715), sementara daftar delapan suku Pariangan termasuk Piliang dan Sikumbang hanya tercatat dalam Westenenk (1918).",
    ),
    (
        "XW-NAGARI-04",
        "Sumpur Kudus (Soempoe Koedoeih)",
        "Luhak Tanah Datar",
        "PL-SURUASO",
        "0 penyebutan rincian suku Sumpur Kudus dalam sapuan 2.012 zip HTR VOC (dibedakan dari Sompo/Sumpur di tepi Danau Singkarak pada NA 8366_0090 & 8504_0106).",
        "4 suku utama: I. Malajoe (Kampai, Malajoe), II. Domo (Bendang, Mandahilieng), III. Piliang (Patapang, 2 Piliang), IV. Tjaniago.",
        "Kedudukan Rajo Ibadat dalam tradisi Rajo nan Tigo Selo.",
        "VOC_SILENT_TRADITION_ONLY",
        "westenenk_nagari.md L2363–2388; westenenk_nagari.md L1529–1535",
        "Catatan Westenenk memisahkan struktur empat suku Sumpur Kudus (Malayu, Domo, Piliang, Caniago) dari Sompo/Sumpur di koridor Batipuah–Singkarak (1695/1713).",
    ),
    (
        "XW-NAGARI-05",
        "Tigo Balai (Pagaruyung)",
        "Luhak Tanah Datar",
        "PL-PAGARUYUNG",
        "Vorst van Paggerroeijang dan Sultan Raja Gagar Alam aktif dalam korespondensi 1687–1757 tanpa penyebutan nama suku internal Pagaruyung.",
        "3 suku/kelompok: I. Goedam (kedudukan radjo alam), II. Kampoeng Tangah (asal radjo adat), III. Balai Djanggo.",
        "Kedudukan Rajo Alam Pagaruyung dalam tradisi.",
        "VOC_SILENT_TRADITION_ONLY",
        "NA 8083_0487; NA 8553_0209; westenenk_nagari.md L2547–2565",
        "Arsip VOC mencatat istana dan gelar raja Pagaruyung, sedangkan pembagian Gudam–Kampung Tangah–Balai Janggo berasal dari Westenenk (1918).",
    ),
    (
        "XW-NAGARI-06",
        "Soeliki & Koto Lawèh (Luhak Limo Puluah)",
        "Luhak Limo Puluah Koto",
        "PL-PAGARUYUNG",
        "0 penyebutan rinci suku-suku Soeliki maupun klasifikasi Nan IX / Nan IV / Nan V / Nan VI di korpus VOC abad XVII–XVIII.",
        "Soeliki: Nan IX (Koto, Piliang, Tandjoeng, Si Maboea, Si Koembang, Si Pisang, Goetji, dll.), Nan IV (Bodi, Tjaniago, Si Pandjang, Singkoeang), Nan V (Djambak, Patapang, Koeti Anjir, Salo, Banoe Hampoe); Koto Lawèh menambah Nan VI & Malajoe/Bendang/Kampai.",
        "Pembanding konfederasi suku di Luhak Limo Puluah.",
        "VOC_SILENT_TRADITION_ONLY",
        "westenenk_nagari.md L2194–2235",
        "Menjelaskan ketimpangan leksikal: Piliang, Caniago, Bodi, Guci, dan Bendang sangat menonjol di Luhak Limo Puluah versi Westenenk (1918), namun mencatat 0 hit di korpus SWK VOC.",
    ),
    (
        "XW-NAGARI-07",
        "Pariaman – Pakandangan – VIII Koto",
        "Pasisia Utara / VII–VIII Koto",
        "PL-PARIAMAN",
        "5 gelar suku pada NA 8553_0209/0451 (1757): Dato de Paniale (Panyalai), Paducca Maget (Magek), Dato Dijomba (Jambak), Dato Ditanjong (Tanjuang), dan Dato Sicombang (Sikumbang).",
        "Westenenk mencatat kelompok suku pesisir/pendatang kemudian: Malajoe, Koeti Anjir, Panai, Si Koembang, Kampai (umum nagari).",
        "Poros VII/VIII Koto dan Pariaman dalam jaringan rantau pesisir.",
        "PARTIAL_CLAN_OVERLAP",
        "NA 8553_0209, 0451; westenenk_nagari.md L945–946",
        "Suku Sikumbang hadir baik di berkas VOC 1757 (Dato Sicombang) maupun di daftar suku Westenenk (1918); empat gelar lainnya (Panyalai, Magek, Jambak, Tanjuang) melampaui ringkasan pesisir umum.",
    ),
    (
        "XW-NAGARI-08",
        "Tiku – Masang – 5 Nagari Agam",
        "Luhak Agam & Pasisia Utara",
        "PL-AGAM",
        "GM VII hlm. 752 (1725) menyebut kolektif 'die van Jambak' (Suku Jambak) di Tiku–Masang; NA 8377_0153 (1714) menyebut 5 kepala nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) tanpa label suku.",
        "Luhak Agam pada Westenenk bercirikan kombinasi Koto, Sikumbang, Guci, Jambak, Panyalai, Pisang (serupa Panjalajan & Koto Lawèh VI Koto).",
        "Agam sebagai salah satu Luhak nan Tigo dalam Tambo.",
        "PARTIAL_CLAN_OVERLAP",
        "GeneraleMissiven_7.md L31341–31345; NA 8377_0153; westenenk_nagari.md L2506–2541",
        "VOC mencatat Suku Jambak secara eksplisit di koridor Tiku–Masang (1725), sejajar dengan kehadiran Jambak pada daftar nagari tradisi Agam di Westenenk.",
    ),
    (
        "XW-NAGARI-09",
        "Danau Maninjau (X Koto)",
        "Luhak Agam (Danau)",
        "PL-DANAU",
        "NA 8564_0113 (1759) menyebut pasukan 'Danau' bersama Agam menyerang Tiku; toponim 'Maninjau' dan rincian suku bernilai 0 di korpus VOC XVII–XVIII.",
        "X Koto Danau Maninjau dikenal dalam etnografi kolonial sebagai konfederasi 10 nagari di sekeliling danau.",
        "Darwis Thaib (1965): IV Koto di mudiak (Maninjau, Sungai Batang, Tanjung Sani, Bayur) & VI Koto di hilir.",
        "VOC_SILENT_TRADITION_ONLY",
        "NA 8564_0113; darwis-thaib-1965 L216–224",
        "Arsip VOC merekam aksi militer kelompok 'Danau' (1759), sedangkan pemetaan IV Koto di mudiak + VI Koto di hilir sepenuhnya bersumber dari lapisan adat 1965.",
    ),
    (
        "XW-NAGARI-10",
        "Banda Sapuluah (Salido – Pelangai – Air Haji)",
        "Pasisia Selatan (7 Paksi)",
        "PL-BANDA_SAPULUAH",
        "CD III (1687) & NA 7619_0530 menyebut 4 suku utama: Maleyo (Malayu), Tigalares (Tiga Laras), Panny (Panai), Campey (Kampai); NA 8502_0281/0306 menyebut Sikumbang Nan Ampek di Pelangai; NA 8501_0185 & 8504_0126 menyebut Ampat Soekoe & Tiga Ibu di Air Haji.",
        "Westenenk (L945–946) mencatat Malajoe, Panai, Si Koembang, Kampai sebagai suku-suku pesisir barat serta pembedaan tanah soekoe di benedenlanden (L729).",
        "Darwis Thaib (1965): Bayang nan Tujuh, Salido–Batang Kapas, dan keterkaitan dengan Sungai Pagu.",
        "VOC_AND_TRADITION_ALIGNED_STRUCTURE",
        "CD3.md L19050–19052; NA 7619_0530; NA 8502_0281; westenenk_nagari.md L729, L945–946",
        "Korpus VOC 1687–1713 dan Westenenk 1918 sama-sama menampilkan Malayu, Panai, Kampai, dan Sikumbang di pesisir selatan, sementara Tiga Laras & Tiga Ibu khas dalam arsip VOC.",
    ),
    (
        "XW-NAGARI-11",
        "Sungai Pagu",
        "Rantau Selatan / Pedalaman",
        "PL-SUNGAI_PAGU",
        "NA 8368_0185–0186 (1702): 'radja soucco ampat' dengan empat wakil geslagten (Maleijo, Panij, Tigalaras, Campij).",
        "Struktur rantau selatan dalam kerangka empat suku atau penghulu utama di pesisir dan hulu.",
        "Darwis Thaib (1965): 4 Basa Andiko Sungai Pagu / Yang Dipertuan nan Berempat (Melayu, Caniago/Jambak/Sikumbang, Kampai, Panai).",
        "VOC_AND_TRADITION_ALIGNED_STRUCTURE",
        "NA 8368_0185–0186; darwis-thaib-1965; UndangAdatLembagaMinang.md L3607–3627",
        "Pola empat komponen pada NA 8368 (1702: Malayu, Panai, Tiga Laras, Kampai) berkorespondensi struktural dengan pola empat unsur adat Sungai Pagu, meski nama Caniago/Jambak hanya muncul pada lapisan tradisi.",
    ),
    (
        "XW-NAGARI-12",
        "Sungai Tarab (Songy Tarap)",
        "Luhak Tanah Datar",
        "PL-SUNGAI_TARAB",
        "GM III–V dan DR 1669 mencatat gelar Bandhara Sungai Tarab & utusan Bunga Setangkai dalam diplomasi ke Padang tanpa merinci nama suku internal nagari.",
        "Westenenk (1918) mencatat pembagian nagari-nagari inti Tanah Datar di sekitar Sungai Tarab dalam jaringan Bodi–Tjaniago dan Koto–Piliang.",
        "Kedudukan Tuan Titah / Bandaro Putiah Sungai Tarab dalam struktur Basa Ampek Balai.",
        "VOC_SILENT_TRADITION_ONLY",
        "DR1668–1669 L14166–14203; westenenk_nagari.md L2363–2504; darwis-thaib-1965",
        "Arsip VOC mencatat posisi diplomatik Sungai Tarab sejak 1669, sedangkan rincian suku internal dan peran adatnya bersumber dari lapisan etnografi 1918 dan 1965.",
    ),
    (
        "XW-NAGARI-13",
        "Padang Ganting",
        "Luhak Tanah Datar",
        "PL-PADANG_GANTING",
        "NA 8368_0420–0450 (1702) mencatat penghulu Padang Ganting bersama Touan Kali Machamedsa merumuskan kesetaraan kuasa 'een gelijck gesag' serta hadiah kain halus tanpa daftar suku.",
        "Westenenk (1918, L1562) menyebut aliran kali Padang Ganting dalam pemetaan nagari Luhak Tanah Datar.",
        "Kedudukan Tuan Kadhi Padang Ganting dalam tradisi peradilan adat Minangkabau.",
        "VOC_SILENT_TRADITION_ONLY",
        "NA 8368_0420–0450; westenenk_nagari.md L1562; darwis-thaib-1965",
        "Arsip VOC 1702 merekam peran peradilan dan diplomasi penghulu Padang Ganting, sedangkan rincian suku internal berada di luar rekaman VOC.",
    ),
    (
        "XW-NAGARI-14",
        "Padang Kota & Pauh (Koto Tangah – Nan XX)",
        "Pasisia Tengah (Padang)",
        "PL-PADANG",
        "CD IV DXCVII (1698) memisahkan jabatan Panglima-radja, Dato Bandhara, Radja d'Ilier, Radja de Padang, dan Radja Darat; akta Padang mencatat koalisi Pauh–Koto Tangah.",
        "Netscher (1881, L827) mencatat Padang sebagai perhimpunan penduduk dari Pauh, Koto Tangah, Tigabelas Kota, dan perajin emas-perak asal Agam; Westenenk mencatat suku pesisir (Malajoe, Panai, Kampai, Si Koembang).",
        "Tradisi Nan Sapuluah / Nan Duopuluah di Padang–Pauh dengan penghulu suku pesisir.",
        "VOC_AND_TRADITION_ALIGNED_STRUCTURE",
        "CD4.md L6305–6314; Padang in het laatst der XVIIIe.md L827; westenenk_nagari.md L945–946",
        "Dewan kota Padang 1698 dan komposisi kampung abad XVIII–XX sama-sama memperlihatkan pertemuan kelompok pesisir dan perantau pedalaman tanpa meleburkannya ke satu suku tunggal.",
    ),
]


def main():
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        w.writerows(ROWS)
    print(f"Wrote {OUT_CSV.relative_to(ROOT)} ({len(ROWS)} rows)")


if __name__ == "__main__":
    main()
