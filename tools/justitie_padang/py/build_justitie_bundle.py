#!/usr/bin/env python3
"""Compile deterministic, epistemically stratified JSON bundle for /atlas/riset/justitie/.

Integrates:
  - Verified 1757 & Salido RvJ verdicts (salido_raad_justitie_verdicts.csv)
  - OBP Padang substantive judicial cases 1681–1783 (raad_van_justitie_padang_cases.csv)
  - 9xxx Crimineele Processtukken Westkust (raad_van_justitie_9xxx_westkust.json)
  - Prosopography of RvJ Padang officials 1664–1785 (rvj_padang_members_1660_1790.json)
  - Institutional mechanics (rvj_padang_mechanics_1660_1790.json)
  - Adat–VOC legal dualism & Landraad (rvj_adat_dualism_and_ruler_punishments.json)
  - Morality & lifecycle: concubinage, manumission, amoral, gambling/drinking (westkust_concubinage_candasa_corpus.json + salido_cingkuk_social_enclosure_records.csv)
  - Lemanire & Sienna (18 Des 1717) explicitly tagged RUJUKAN_BUKU_SEKUNDER

Outputs:
  - tools/justitie_padang/out/justitie_bundle.json
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data/research"
OUT_PATH = ROOT / "tools/justitie_padang/out/justitie_bundle.json"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|dominan)\b",
    re.IGNORECASE,
)


def build_glossary() -> list[dict]:
    return [
        {"term": "Exhibitum in Judicio", "cluster": "ACARA_SIDANG", "meaning_id": "Catatan resmi panitera di tepi berkas bahwa tuntutan/bukti telah diajukan sah di muka sidang pengadilan.", "archival_example": "NA 8582_0032 (Padang, 25 Mei 1757); NA 8582_0094 (4 Mei 1757)"},
        {"term": "Eijsch en Conclusie", "cluster": "ACARA_SIDANG", "meaning_id": "Surat dakwaan sekaligus tuntutan hukuman tertulis yang disusun Jaksa Penuntut (Fiscaal) atas nama kas Kompeni (Pro Fisco).", "archival_example": "NA 8582_0032–0034 (Fiscaal F. de Valbert, 1757)"},
        {"term": "Sententie", "cluster": "ACARA_SIDANG", "meaning_id": "Putusan akhir tertulis yang dijatuhkan majelis Raad van Justitie atau Landraad.", "archival_example": "NA 8507_0099 (1717); NA 8582_0209–0216 (5/10 Des 1757)"},
        {"term": "Confessie & Recollement", "cluster": "ACARA_SIDANG", "meaning_id": "Pengakuan terdakwa di hadapan komisaris pemeriksa yang wajib dibacakan ulang dan diteguhkan kembali di muka sidang.", "archival_example": "NA 8582_0157–0193 (Nov 1757)"},
        {"term": "Tortuur / Scherper Examen", "cluster": "ACARA_SIDANG", "meaning_id": "Interogasi dengan penyiksaan fisik (pijnbank) untuk memaksa pengakuan terdakwa yang menyangkal bukti kuat.", "archival_example": "NA 8582_0123 (merujuk Simon van Leeuwen art. 41)"},
        {"term": "Edictale Citatie", "cluster": "ACARA_SIDANG", "meaning_id": "Panggilan sidang terbuka sebanyak tiga kali bagi terdakwa buron atau pemilik barang sitaan yang tidak hadir.", "archival_example": "NA 8507_0150 (vonis 12 Nov 1717)"},
        {"term": "Handtasting", "cluster": "ACARA_SIDANG", "meaning_id": "Pembebasan tahanan sementara di bawah sumpah/jaminan untuk hadir kembali setiap kali dipanggil pengadilan.", "archival_example": "NA 8582_0199 (Anthonij de Nouw, 26 Nov 1757)"},
        {"term": "In Appel / Ter Eerster Instantie", "cluster": "ACARA_SIDANG", "meaning_id": "Mekanisme banding atas putusan pengadilan tingkat pertama di Sumatra's Westkust menuju Raad van Justitie Batavia.", "archival_example": "NA 7620_0151 (banding 21 Mei 1691)"},
        {"term": "Het Rooms-Hollandsch Regt", "cluster": "KITAB_HUKUM", "meaning_id": "Kitab hukum acara dan pidana Romawi-Belanda karya Simon van Leeuwen (1664) yang menjadi rujukan utama hakim VOC Padang.", "archival_example": "NA 8582_0123; Arsya & Ikbal (2024) fn. 266"},
        {"term": "Heedendaegse Rechtsgeleertheyt", "cluster": "KITAB_HUKUM", "meaning_id": "Risalah hukum Belanda karya Ulrik Huber yang dikutip dalam perkara pembunuhan dan pembakaran di Padang.", "archival_example": "NA 8582_0126 (bab 32)"},
        {"term": "Statuten van Batavia & Plakaatboek", "cluster": "KITAB_HUKUM", "meaning_id": "Himpunan peraturan dan maklumat hukum kolonial VOC (1642 dan pembaruannya) yang berlaku di seluruh pos Hindia.", "archival_example": "NA 8507; Plakaatboek 11 Jul 1736"},
        {"term": "Op den Alcoran Besweeren", "cluster": "KITAB_HUKUM", "meaning_id": "Pengambilan sumpah di atas Al-Qur'an dalam forum Landraad untuk mengesahkan kesaksian dan kontrak adat-VOC.", "archival_example": "NA 8488_0467 (Landraad Tarusan–Bayang, 1682)"},
        {"term": "Met de Koorde aan de Galge", "cluster": "HUKUMAN", "meaning_id": "Hukuman mati dengan tali di tiang gantungan sampai meninggal.", "archival_example": "NA 8582_0136 (Simadang, Mei 1757)"},
        {"term": "Levendig Geledebraakt", "cluster": "HUKUMAN", "meaning_id": "Hukuman mati berat dengan mematahkan tulang terpidana hidup-hidup di atas salib/roda dari bawah tanpa belas kasih.", "archival_example": "NA 8582_0033–0039 (Silameh van Nias, 25 Mei 1757)"},
        {"term": "Aan een Paal Verbrand", "cluster": "HUKUMAN", "meaning_id": "Hukuman mati dengan diikat pada tiang dan dibakar hidup-hidup.", "archival_example": "NA 9372_0278 (Salido, 1733–34); Lemanire (1717, Rujukan Buku)"},
        {"term": "Ten Prooije van Lugt en Voogelen", "cluster": "HUKUMAN", "meaning_id": "Pajangan jenazah terpidana mati di pohon/tiang Pulau Pisang agar menjadi mangsa udara dan burung sebagai efek jera.", "archival_example": "NA 8582_0039, 0136; Lemanire (1717)"},
        {"term": "Gegeeselt & Gebrandmerkt", "cluster": "HUKUMAN", "meaning_id": "Hukuman cambuk keras pada punggung telanjang disertai cap besi panas permanen.", "archival_example": "NA 8582_0147, 0209–0216 (1757)"},
        {"term": "In de Ketting ad Opus Publicum", "cluster": "HUKUMAN", "meaning_id": "Kerja paksa berantai tanpa upah (sonder loon) pada pekerjaan umum benteng atau tambang emas Salido (10–50 tahun / seumur hidup).", "archival_example": "NA 8582_0216 (25 thn); NA 9364_0640 (10 thn Salido); NA 9299_0021 (Molla van Timor)"},
        {"term": "Bannissement / Relegatie", "cluster": "HUKUMAN", "meaning_id": "Hukuman pembuangan keluar yurisdiksi Pantai Barat menuju Batavia, Pulau Edam, Ceylon, atau Pulau Robben.", "archival_example": "NA 8507_0210; NA 8553_0445–0453 (Ulakan 1751)"},
        {"term": "Manumissie & Mixtiezen", "cluster": "SUBJEK_HUKUM", "meaning_id": "Pembebasan budak melalui wasiat/akta resmi (manumissie) serta kategori anak campuran Eropa–Asia (mixtiezen) di bawah pengawasan Weeskamer/Diaconie.", "archival_example": "NA 6867_0622 (Anna Sophia Dints); NA 8505_0114"},
    ]


def build_timeline() -> list[dict]:
    return [
        {
            "period": "1663–1680-an",
            "title": "Peradilan Benteng Awal & Kontrak Yurisdiksi",
            "summary": "Pasca-Traktat Painan (1663), wewenang yudisial awal di Padang dijalankan Commandeur bersama Raad van Politie; perkara berat dirujuk ke Batavia, sementara Landraad lokal bersidang atas perkara antar-nagari (termasuk sumpah Al-Qur'an 1682).",
            "refs": "DR 1664:L17902; NA 8488_0030, 0047, 0467 (1682); NA 7619_0359, 0677 (1687)",
            "epistemic_status": "KORPUS_CETAK + HTR_UNCHECKED",
        },
        {
            "period": "1691–1718",
            "title": "Peradilan Tingkat Pertama, Banding & Konsolidasi",
            "summary": "Pada 21 Mei 1691 putusan tingkat pertama Sumatra's Westkust sudah masuk mekanisme banding (in appel) ke Batavia (NA 7620_0151). Pada 1717–1718 Agtbare Raad van Justitie tot Padang mengirim berkas peradilan terpisah (Justitieele papieren volgens apart register) dan surat tertutup ke Batavia.",
            "refs": "NA 7620_0151 (1691/92); NA 8507_0011, 0099, 0100 (1717–18); NA 8508_0102–0108",
            "epistemic_status": "HTR_UNCHECKED",
        },
        {
            "period": "1731–1738",
            "title": "Koloni Penal Tambang Salido, Friksi Adat & Algojo Claas Nias",
            "summary": "Tambang Salido difungsikan sebagai lokasi kerja paksa rantai lintas-Nusantara (Molla van Timor NA 9299_0021; Willem Waterman NA 9198_0190; 10 thn rantai NA 9364_0640). Padang memiliki algojo tetap (Claas Nias, NA 8526_0240) dan membatalkan vonis lunak adat Landraad (NA 8530_0161, 1735).",
            "refs": "NA 8526_0240 (1732); NA 9372_0278 (1733–34); NA 8530_0161, 0593 (1735); NA 9299_0021",
            "epistemic_status": "HTR_UNCHECKED",
        },
        {
            "period": "1753–1781",
            "title": "Concept Instructie 1753 & Formalisasi Hukum Romawi-Belanda",
            "summary": "Concept instructie voor den raad van justitie te Padang disusun 16 Juli 1753 (diterima Batavia 7 Jan 1755). Praktik lengkapnya terekam pada inv. 8582 (1757, sitasi Van Leeuwen & Huber) hingga perkara lintas-lembaga Ampat Suku Sungai Pagu & Sillidase Landraad (1779, NA 8577_0057–0061).",
            "refs": "GLOBALISE 16 Jul 1753; NA 8582 (1757, HTR_DIVERIFIKASI_PENELITI); NA 8577_0057–0061 (1779)",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI + HTR_UNCHECKED",
        },
    ]


def build_institutions() -> list[dict]:
    return [
        {
            "id": "PRESIDENT",
            "role": "President (Ketua Sidang)",
            "holder": "Commandeur / Gezaghebber Sumatra's Westkust (ex-officio)",
            "function": "Memimpin musyawarah majelis, mengesahkan vonis (sententie), dan menandatangani surat peradilan tertutup ke Raad van Justitie Batavia.",
            "officials": [
                "Jacobs (1670, CD2)", "Vosch (1673, GM 3)", "Dirck Comans & Louijs de Keijser (1692, NA 7620)",
                "Coenraad Frederik Hofman (1712–1717, GM 6–7)", "Abraham Patras (1719, NA 8508_0005)",
                "Fredrik Emond (1726–1730, NA 8516–8523)", "Jacob van Heemskerck (1784–1785, NA 9514)",
            ],
        },
        {
            "id": "FISCAAL",
            "role": "Fiscaal (Jaksa Penuntut Pro Fisco)",
            "holder": "Onderkoopman / Koopman en Fiscaal",
            "function": "Menyelidiki tindak pidana, menyita barang selundupan, memimpin pemeriksaan saksi, dan menyusun tuntutan tertulis (Eijsch en Conclusie).",
            "officials": [
                "Pieter van Helsdingen (1683–1692, NA 8589, 7620)", "Hackius (1692, NA 7620)",
                "Mattheus van Hoogstraten (1718, NA 8508_0059)", "Willem van Rhijn (1724–1749, NA 8551)",
                "Claver (1732–1752, 23x)", "Landzius (1732–1754, 10x)", "Jacob van Axele (1735–1738)",
                "Bruno Heilman (1746–1749)", "F. de Valbert (1757, NA 8582_0032 — terverifikasi)",
                "Thierens (1758–1767, NA 8581, 8565)",
            ],
        },
        {
            "id": "GECOMMITTEERDE_LEDEN",
            "role": "Gecommitteerde Leden (Hakim / Komisaris Pemeriksa)",
            "holder": "Opperkoopman, Onderkoopman, Guarnisoen Boekhouder, Assaijeur, Kapitein",
            "function": "Mengambil sumpah saksi, memeriksa pengakuan (confessie & recollement), mengawasi tortuur, serta turun in loco ke pos-pos luar Pantai Barat.",
            "officials": [
                "Francois Spijk (1716, NA 8505_0130)", "Jacobus van Benthem & Joen van Dugteren (1717–18, NA 8507_0197)",
                "Hendrik Hokel & Pieter de Vicq (1718, NA 8508_0034, 0108)", "Hendrik van Heijnsberg (1724, NA 8515_0058)",
                "Jan Francois Martinccque (1747, NA 9419_0122)",
            ],
        },
        {
            "id": "SECRETARIS",
            "role": "Secretaris van Justitie (Panitera)",
            "holder": "Secretaris / Gezworen Klerk van Politie en Justitie",
            "function": "Mencatat berita acara pemeriksaan, menandai Exhibitum in Judicio, memelihara register perkara, dan mengesahkan salinan (Accordeert).",
            "officials": [
                "Snoek (1664, DR)", "Adriaen van Reijst (1687, NA 8492)", "Paulus de Roo (1689, GM 5)",
                "P.D. Geus (1718, NA 8507_0071)", "Jan Alexandersz & Martinus de Landsheer (1733, NA 8528)",
                "Muller (1735–1742, 12x)", "Goede (1740–1744, 20x)", "Aalders/Halders (1746–1749, 23x)",
                "Boudewijnsz & Willem Coopman (1757, NA 8582 — terverifikasi)", "Beijnon (1784–1785, NA 9514)",
            ],
        },
        {
            "id": "GEWELDIGER",
            "role": "Geweldiger / Provoost (Sipir & Polisi Benteng)",
            "holder": "Geweldiger Benteng Padang",
            "function": "Menangkap tersangka, menjaga penjara/cachot benteng, memasang belenggu/rantai, dan mengawal pemindahan tahanan ke kapal.",
            "officials": [
                "Laurens Thomasz (1692, NA 7620_0431)", "Harmen Albertsz (1739, NA 8533_0642)",
                "Jan Hendrik Valk (1768, NA 8574_0277)",
            ],
        },
        {
            "id": "SCHERPREGTER",
            "role": "Scherpregter (Algojo)",
            "holder": "Algojo Tetap Padang (diisi orang Nias)",
            "function": "Melaksanakan hukuman badan (cambuk, cap besi panas/brandmerk) dan eksekusi mati (gantung, salib/geledebraakt, bakar di tiang) serta menggantung jenazah di Pulau Pisang.",
            "officials": ["Claas Nias (1732, NA 8526_0240)"],
        },
    ]


def build_execution_sites() -> list[dict]:
    return [
        {
            "id": "BENTENG_PADANG",
            "name": "Benteng Padang (Ruang Sidang & Cachot)",
            "lat": -0.9595,
            "lng": 100.3585,
            "kind": "PENGADILAN_PENJARA",
            "legal_function": "Pusat sidang Agtbare Raad van Justitie tot Padang, ruang pemeriksaan Gecommitteerde Leden, dan penjara/cachot di bawah Geweldiger (68 folio penyebutan penjara).",
            "key_cases": ["Simieij & Aron (1757, NA 8582)", "Simadang & Silambauwa (1779, NA 8577)", "6 kettinggangers (1704, NA 8497_0521)"],
        },
        {
            "id": "GEREGTSPLAATS_ARAU",
            "name": "Lapangan Eksekusi Seberang Batang Arau",
            "lat": -0.9655,
            "lng": 100.3550,
            "kind": "EKSEKUSI",
            "legal_function": "Geregtsplaats (ter plaatse daar men gewoon is) untuk cambuk di tiang (paal), cap besi panas, gantung (galg), roda/salib (kruis), dan pembakaran (25 folio).",
            "key_cases": ["Lemanire (1717, bakar di tiang)", "Silameh (1757, levendig geledebraakt)", "Simieij & Aron (1757, cambuk & brandmerk)"],
        },
        {
            "id": "PULAU_PISANG",
            "name": "Pulau Pisang (P.lo Pisang)",
            "lat": -0.9965,
            "lng": 100.3355,
            "kind": "PAJANGAN_MAYAT",
            "legal_function": "Ruang tontonan hukum (theatre of terror) di gerbang pelabuhan: jenazah terpidana mati digantung di pohon/tiang (ten prooije van lugt en voogelen).",
            "key_cases": ["Lemanire (1717, Rujukan Buku)", "Silameh van Nias (25 Mei 1757, NA 8582_0039)", "Simadang (Mei 1757, NA 8582_0136)"],
        },
        {
            "id": "TAMBANG_SALIDO",
            "name": "Tambang Emas Salido (Tambang Pemidanaan)",
            "lat": -1.3260,
            "lng": 100.5690,
            "kind": "PENAL_MINE",
            "legal_function": "Tambang pemidanaan lintas-Nusantara: terpidana rantai dari Batavia (Nusantara & Eropa) dibuang bekerja tanpa upah (sonder loon) di galian tambang.",
            "key_cases": ["Molla van Timor (seumur hidup, NA 9299_0021)", "Terpidana 10 thn (NA 9364_0640)", "Willem Waterman (NA 9198_0190)", "Bakar hidup-hidup Salido 1733–34 (NA 9372_0278)"],
        },
        {
            "id": "PULAU_CINGKUK",
            "name": "Pos Logie Pulau Cingkuk & Sillidase Landraad",
            "lat": -1.3350,
            "lng": 100.5540,
            "kind": "POS_ADUAN_LANDRAAD",
            "legal_function": "Pos penerima aduan Ampat Suku Sungai Pagu & warga Surantiah (1779) serta forum sumpah adat Sillidase Landraad (8 Penghulu Salido) sebelum berkas dikirim ke Padang.",
            "key_cases": ["Perkara Simadang Surantiah (14–17 Jul 1779, NA 8577_0057–0061)"],
        },
        {
            "id": "PARIAMAN",
            "name": "Pariaman (Eksekusi Pancung & Denda Regenten)",
            "lat": -0.6267,
            "lng": 100.1200,
            "kind": "EKSEKUSI",
            "legal_function": "Lokasi eksekusi pancung menschendief Radja Mage (15 Des 1731), denda kolektif 1.000 Rds terhadap Regenten Pariaman (1684), dan pos pengawasan koridor utara.",
            "key_cases": ["Radja Mage dipancung (15 Des 1731, NA 8527_0027)", "Denda 1.000 Rds (1684, NA 8489_0516)", "Intje Bilang van Priaman (NA 9487_0316)"],
        },
        {
            "id": "ULAKAN",
            "name": "Ulakan (Pembuangan Politik 1751 & Perkara Pembunuhan)",
            "lat": -0.6950,
            "lng": 100.1850,
            "kind": "BANDING_PEMBUANGAN",
            "legal_function": "Titik pembuangan 6 pemuka suku Ulakan dalam Perang Garam (1751) dan perkara pembunuhan orang Ulakan yang ditangani bersama Datuk Bendahara Maharadja (1717–1718).",
            "key_cases": ["Pembuangan Elite Ulakan 1751 (NA 8553_0445–0453)", "Pembunuhan warga Ulakan (NA 8507_0117)"],
        },
        {
            "id": "BARUS",
            "name": "Barus (Barossen Landraad)",
            "lat": 2.0080,
            "lng": 98.4040,
            "kind": "POS_ADUAN_LANDRAAD",
            "legal_function": "Forum Barossen Landraad bersidang bersama Gezaghebber VOC De Klerk mengadili perkara Soutan Pakke (1736) dan penertiban niaga kapur barus/kemenyan.",
            "key_cases": ["Sidang Barossen Landraad (1736, NA 8532_0323)"],
        },
        {
            "id": "TARUSAN_BAYANG",
            "name": "Tarusan & Bayang (Landraad Sumpah Al-Qur'an)",
            "lat": -1.2250,
            "lng": 100.4950,
            "kind": "POS_ADUAN_LANDRAAD",
            "legal_function": "Sidang Landraad Tarusan–Bayang yang mengesahkan kontrak hukum lewat sumpah di atas Al-Qur'an (op den Alcoran besweeren, 1682) serta pengusiran Datou Inharadia.",
            "key_cases": ["Sumpah Al-Qur'an Landraad (1682, NA 8488_0467)", "Pengusiran Datou Inharadia (NA 8488_0399)"],
        },
        {
            "id": "AIR_HAJI_SURANTIAH",
            "name": "Surantiah & Air Haji (Banda Sapuluah)",
            "lat": -1.6950,
            "lng": 100.7850,
            "kind": "POS_ADUAN_LANDRAAD",
            "legal_function": "Wilayah selatan tempat perkara Simadang Surantiah (1779), denda 100 Rds ke Pelangai (1687), dan kesepakatan pembuangan permanen dari yurisdiksi VOC (1724).",
            "key_cases": ["9 saksi Surantiah (1779, NA 8577_0057–0060)", "Denda 100 Rds Pelangai (NA 8492_0273)", "Pembuangan 1724 (NA 8512_0162)"],
        },
        {
            "id": "SUNGAI_PAGU",
            "name": "Sungai Pagu (Delegasi Ampat Suku Pedalaman)",
            "lat": -1.4850,
            "lng": 101.0700,
            "kind": "POS_ADUAN_LANDRAAD",
            "legal_function": "Asal delegasi Jang Dipertuan Ampat Suku Sungai Pagu yang turun ke Cingkuk (14 Jul 1779) menuntut pengadilan Padang mengadili pembunuh pedagang mereka.",
            "key_cases": ["Aduan Ampat Suku Sungai Pagu (14 Jul 1779, NA 8577_0061)"],
        },
        {
            "id": "PAUH_PISANG_ANDURIANG",
            "name": "Pauh & Relokasi Pisang–Anduriang (1666–1742)",
            "lat": -0.9270,
            "lng": 100.4350,
            "kind": "BANDING_PEMBUANGAN",
            "legal_function": "Pusat 5 gelombang perlawanan Pauh (1665–1742): penyitaan tanah ke Padang (1684), relokasi paksa 14 Penghulu Pauh ke Nagari Pisang & Anduriang (bukan Pulau Pisang, CD 4 1716), serta vonis rantai seumur hidup & buang ke Batavia bagi 2 pejuang Pauh (1729, NA 8521_0133).",
            "key_cases": ["Radja Pauh & 7 regenten (1666, DR/GM 4)", "Amnesti & relokasi 14 Penghulu Pauh (21 Mar 1716, CD 4)", "Randja Padang & Simang Djoejang (1 Okt 1729, NA 8521_0133)"],
        },
        {
            "id": "BATAVIA_EDAM",
            "name": "Batavia & Pulau Edam / Onrust (Banding & Pembuangan)",
            "lat": -6.0200,
            "lng": 106.8400,
            "kind": "BANDING_PEMBUANGAN",
            "legal_function": "Pengadilan banding (in appel sejak 1691, NA 7620_0151), penerima laporan tahunan Justitieele papieren, dan tujuan pembuangan 109+ elite/tahanan (termasuk Ulakan 1751).",
            "key_cases": ["Banding 21 Mei 1691 (NA 7620_0151)", "Pembuangan Elite Ulakan 1751 (NA 8553_0445–0453)"],
        },
    ]


def build_anchor_cases() -> list[dict]:
    """High-value curated cases combining verified 1757, 9xxx criminal dossiers, and Lemanire 1717."""
    cases = [
        {
            "case_id": "RVJ-1717-LEMANIRE",
            "year": 1717,
            "defendant": "Lemanire & Sienna (Perempuan Nias)",
            "status_group": "Budak / Nias",
            "offense": "Pembunuhan Bayi",
            "verdict_class": "Bakar di Tiang & Pulau Pisang",
            "epistemic_status": "RUJUKAN_BUKU_SEKUNDER",
            "source_ref": "Arsya & Ikbal (2024), Padang Abad XVII–XVIII, hlm. 175–176, fn. 264–266 (merujuk Exhibitum in Judicia Padang, 18 Des 1717)",
            "summary_id": "Lemanire didakwa membunuh cucunya (anak Sienna); divonis dibakar di tiang seberang Benteng Padang dan jenazah digantung di Pulau Pisang, sedangkan Sienna dibebaskan. Status RUJUKAN_BUKU_SEKUNDER karena berkas 1717 berada di luar batch Zenodo lokal 7527–9540.",
            "excerpt_nl": "Kutipan hukum catatan kaki 266: S. van Leeuwen, Rooms-Hollandsch regt, deel 34, fol. 411–412; Imamat 24:21 & Kitab Raja-Raja 20:42.",
        },
        {
            "case_id": "RVJ-1757-SILAMEH",
            "year": 1757,
            "defendant": "Silameh van Nias (vs. Ceezar van Nias)",
            "status_group": "Budak / Nias",
            "offense": "Pembunuhan",
            "verdict_class": "Levendig Geledebraakt & Pulau Pisang",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "source_ref": "NA 8582_0032, 0033, 0034, 0039 (25 Mei 1757)",
            "summary_id": "Membunuh sesama budak Nias (Ceezar) dengan kapak. Diikat telentang di atas salib, dipatahkan tulangnya hidup-hidup dari bawah tanpa grasi (levendig geledebraakt), lalu jenazah digantung di Pulau Pisang.",
            "excerpt_nl": "agterwaarts op een kruijs gebonden, van onder op sonder slag van Graatie levendig geledebraakt te werden ... na P.lo Pisang ... aan een mik of boom ten prooije van lugt en voogelen.",
        },
        {
            "case_id": "RVJ-1757-SIMADANG-3",
            "year": 1757,
            "defendant": "Simadang, Simaloua & Gisouw (Budak Nias)",
            "status_group": "Budak / Nias",
            "offense": "Pembunuhan",
            "verdict_class": "Gantung / Cambuk + Brandmerk + Rantai 15 Thn",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "source_ref": "NA 8582_0094, 0101, 0123, 0136, 0143, 0147 (4–25 Mei 1757)",
            "summary_id": "Pembunuhan 3 budak Nias (Siontong, Sifolalah, Tilida). Menggunakan tortuur (merujuk Simon van Leeuwen art. 41 & Huber bab 32). Simadang dihukum gantung (met de koorde) lalu digantung di Pulau Pisang; Simaloua & Gisouw dicambuk, dicap besi panas, dan kerja rantai 15 tahun.",
            "excerpt_nl": "met de koorde aan de galge gestraft ... den Eerstgev. Simaloua gebrandmerkt ... vijftien jaaren ad opus publicum.",
        },
        {
            "case_id": "RVJ-1757-SIMIEIJ-ARON",
            "year": 1757,
            "defendant": "Simieij & Aron van Nias (Budak Kompeni)",
            "status_group": "Budak / Nias",
            "offense": "Pencurian Aset VOC",
            "verdict_class": "Cambuk + Brandmerk + Rantai 25 Thn",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "source_ref": "NA 8582_0157–0216 (5/10 Des 1757)",
            "summary_id": "Pencurian 5 pikul baja gudang besi Kompeni di Padang. Keduanya diikat ke tiang, dicambuk keras di punggung telanjang, dicap besi panas, dan dirantai kerja publik tanpa upah selama 25 tahun berturut-turut.",
            "excerpt_nl": "aan een paal gebonden, met roeden op de bloote rugge strengelijk gegeeselt gebrandmerkt en in de ketting geklonken zijnde daar inne vijf en twintig agter een volgende Jaaren adopus publicum te arbeijden.",
        },
        {
            "case_id": "RVJ-1733-SALIDO-FIRE",
            "year": 1733,
            "defendant": "Perkara Pidana Berat Salido (1733–1734)",
            "status_group": "Budak / Tambang",
            "offense": "Pidana Berat",
            "verdict_class": "Bakar di Tiang",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 9372_0278 (Crimineele Processtukken 1733–1734)",
            "summary_id": "Bukti HTR lokal hukuman bakar hidup-hidup dalam berkas pidana berat bertaut Salido pada dekade 1730-an.",
            "excerpt_nl": "Berkas Crimineele Processtukken inv. 9372 scan 0278 mengenai eksekusi pembakaran di Salido (menunggu verifikasi visual scan IIIF).",
        },
        {
            "case_id": "RVJ-PENAL-MOLLA-TIMOR",
            "year": 1730,
            "defendant": "Molla van Timor (Budak Kompeni, Batavia → Salido)",
            "status_group": "Orang Rantai / Nusantara",
            "offense": "Pidana Berat (Batavia → Salido)",
            "verdict_class": "Kerja Rantai Seumur Hidup di Tambang Salido",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 9299_0021 (Crimineele Processtukken)",
            "summary_id": "Orang Timor yang divonis Raad van Justitie Batavia untuk dicambuk, dicap besi panas, dan dirantai seumur hidup di Tambang Emas Salido (dilaporkan wafat saat proses pengiriman).",
            "excerpt_nl": "den gevangen molla van timor slaev van de Ecomp die bij desen raede is gecondemneert om gegeesselt gebrandmerkt en voor al sijn leven op sumatras westcust in de sillidase mijnwercken in de ketting te werden geklonken.",
        },
        {
            "case_id": "RVJ-PENAL-SALIDO-10Y",
            "year": 1732,
            "defendant": "Terpidana Rantai 10 Tahun ke Tambang Salido",
            "status_group": "Orang Rantai / Nusantara",
            "offense": "Pidana Berat (Batavia → Salido)",
            "verdict_class": "Kerja Rantai 10 Thn di Tambang Salido",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 9364_0640 (Crimineele Processtukken)",
            "summary_id": "Terpidana dicambuk, dicap besi panas, dan dibuang ke Tambang Emas Salido selama 10 tahun berturut-turut dalam rantai tanpa upah (sonder loon).",
            "excerpt_nl": "gebannen na de sillidase goudmeijnen omme aldaar in de ketting geklonken den tijd van tien agter een volgende Jaren aan sComp:s gemeene werken sonder Loon te arbeijden.",
        },
        {
            "case_id": "RVJ-PENAL-WATERMAN",
            "year": 1705,
            "defendant": "Willem Waterman (Eropa)",
            "status_group": "Orang Eropa",
            "offense": "Sodomie / Moralitas",
            "verdict_class": "Kerja Paksa Seumur Hidup di Tambang Salido",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 9198_0190, 0192 (Crimineele Processtukken)",
            "summary_id": "Terpidana Eropa dalam berkas perkara sodomie yang dicabut statusnya dan dijatuhi hukuman kerja paksa seumur hidup di Tambang Emas Salido.",
            "excerpt_nl": "Berkas NA 9198_0190–0192: perkara sodomie dan pembuangan kerja paksa seumur hidup ke tambang emas Salido.",
        },
        {
            "case_id": "RVJ-CORIDON-MAKASSAR",
            "year": 1765,
            "defendant": "Coridon van Makassar (Budak)",
            "status_group": "Budak / Nusantara",
            "offense": "Kekerasan Seksual Anak",
            "verdict_class": "Cambuk & Pidana Badan",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 9487_0316 (Crimineele Processtukken)",
            "summary_id": "Perkara percobaan pemerkosaan terhadap anak perempuan usia 6–7 tahun; terdakwa Coridon van Makassar dijatuhi hukuman cambuk.",
            "excerpt_nl": "Berkas NA 9487_0316: perkara Coridon van Makassar beserta perkara terkait Intje Collem van Padang & Intje Bilang van Priaman.",
        },
        {
            "case_id": "RVJ-1779-SIMADANG-SURANTIAH",
            "year": 1779,
            "defendant": "Simadang (eks Provisioneel Radja Surantiah) & Silambauwa",
            "status_group": "Elite / Warga Lokal",
            "offense": "Pembunuhan & Perampokan",
            "verdict_class": "Tahanan Padang (Lintas Adat–VOC)",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 8577_0057–0061 (14 Jul – 3 Agu 1779)",
            "summary_id": "Diadukan oleh Ampat Suku Sungai Pagu & 9 warga Surantiah melalui sumpah adat di Sillidase Landraad (8 Penghulu Salido) dan Opperhoofd Cingkuk Thomas van Kempen, lalu dikirim sebagai tahanan ke Raad van Justitie Padang.",
            "excerpt_nl": "geweesene Provisioneel Radja van de Negorie Sirantij genaamt Simadang thans gevangen te Padang ... Compareerde voor den Zillidase Landraad, Radja Pintolangit panglima, beneevens de agt ponghoulous.",
        },
        {
            "case_id": "RVJ-1731-RADJA-MAGE",
            "year": 1731,
            "defendant": "Radja Mage (Pariaman)",
            "status_group": "Elite / Warga Lokal",
            "offense": "Penculikan / Perdagangan Manusia",
            "verdict_class": "Pancung (Onthoofden)",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 8527_0027 (15 Des 1731)",
            "summary_id": "Didakwa sebagai menschendief (penculik manusia) di Pariaman dan dieksekusi pancung pada 15 Desember 1731.",
            "excerpt_nl": "menschen dieff radja mage (:welke onthoofde menschen dieff volgens onse nedrige letteren van den 30:' xber: 1731 op den 15:' dier maand op priamang het hoofd affgeslagen).",
        },
        {
            "case_id": "RVJ-1735-FRIKSI-ADAT",
            "year": 1735,
            "defendant": "Pembatalan Vonis Lunak Landraad (Friksi Adat–VOC)",
            "status_group": "Elite / Warga Lokal",
            "offense": "Pembunuhan (Friksi Yurisdiksi)",
            "verdict_class": "Tuntutan Eksekusi Mati VOC",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 8530_0161, 0580 (1735)",
            "summary_id": "VOC mengecam putusan lunak Landraad berbasis denda/kompensasi adat sebagai wanschickelijk gewijsde dan menuntut pembatalan agar diganti hukuman mati demi efek jera.",
            "excerpt_nl": "ten Einde dat wanschickelijk gewijsde weer g'annulleert, en den gevangene, 't zij met onthoofding of andere doodstraffe in de negorije, tot afschrik van anderen.",
        },
        {
            "case_id": "RVJ-1751-ULAKAN",
            "year": 1751,
            "defendant": "Elite Ulakan (Datuk Djambak, Datuak Panyalai, Paduko Magek, dkk.)",
            "status_group": "Elite / Warga Lokal",
            "offense": "Perlawanan Monopoli / Perang Garam",
            "verdict_class": "Pembuangan Politik (Batavia)",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "source_ref": "NA 8553_0445–0453 (1751)",
            "summary_id": "Enam pemuka suku Ulakan dicap pengkhianat oleh VOC karena perlawanan monopoli garam dan dihukum buang ke Batavia.",
            "excerpt_nl": "Berkas pembuangan Ulakan 1751 (Datuk Djambak, Datuak Panyalai, Paduko Magek, Datuak Tanjuang, Datuak Sikumbang, Radja Douleu).",
        },
        {
            "case_id": "RVJ-1686-CHRISTINA",
            "year": 1686,
            "defendant": "Christina van Bengala (Budak Perempuan)",
            "status_group": "Budak / Nusantara",
            "offense": "Pidana Berat",
            "verdict_class": "Eksekusi Mati",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 8491_0050, 0147, 0161 (27 Sep 1686)",
            "summary_id": "Perkara pidana berat budak perempuan Christina van Bengala yang berujung eksekusi mati pada 27 September 1686 di Pantai Barat.",
            "excerpt_nl": "Berkas NA 8491_0050, 0147, 0161 (eksekusi 27 September 1686).",
        },
        {
            "case_id": "RVJ-1666-PAUH-VERSPREET",
            "year": 1666,
            "defendant": "Radja Pauh, Putranya & 7 Regenten Utama Pauh",
            "status_group": "Elite / Warga Lokal",
            "offense": "Perlawanan Bersenjata Pauh",
            "verdict_class": "Eksekusi Mati (Pancung & Pembunuhan Elite)",
            "epistemic_status": "KORPUS_CETAK",
            "source_ref": "DR 1666–1667 (3 Nov 1666) & GM 4, fol. 267v–268r",
            "summary_id": "Serbuan Komandan Abraham Verspreet bersama Radja Ambon dan Radja Bugis ke Pauh: Radja Pauh dan putranya dipancung (onthooft), ratusan pejuang tewas, serta 7 regenten utama Pauh diangkut dan dibunuh—memicu dendam perlawanan lima gelombang hingga 1742.",
            "excerpt_nl": "alwaer Radja Pauw met syn soon onthooft is, veel grooten en soldaten by honderden syn daer gebleven ... het vervoeren en dooden van seven der voornaemste regenten sijner plaets.",
        },
        {
            "case_id": "RVJ-1716-PAUH-AMNESTI",
            "year": 1716,
            "defendant": "14 Penghulu Pauh (Radja Pera, Radja Lebe/Poeti, dkk.)",
            "status_group": "Elite / Warga Lokal",
            "offense": "Perang Pauh–Minangkabau (1712–1716)",
            "verdict_class": "Relokasi Paksa & Larangan Pulang ke Oud Pauw",
            "epistemic_status": "KORPUS_CETAK",
            "source_ref": "Corpus Diplomaticum IV, nr. DCCXV (21 Mar 1716), hlm. 478–481",
            "summary_id": "Setelah bergabung dengan Sultan Minangkabau Radja Gagar Alam dan membendung Sungai Padang (1715), 14 penghulu Pauh menerima amnesti bersyarat: dilarang kembali ke Pauh Lama (Oud Pauw) dan wajib bermukim di Nagari Pisang & Anduriang di bawah yurisdiksi Padang.",
            "excerpt_nl": "Articulen, waerop de overheden en verstrooyde ingesetenen van 't verwoeste landschap Pauw weder in genade aengenomen sijn ... haer op den Padangsen bodem komen ter woon te begeven.",
        },
        {
            "case_id": "RVJ-1729-PAUH-RANDJA",
            "year": 1729,
            "defendant": "Randja Padang & Simang Djoejang (2 Orang Pauh)",
            "status_group": "Elite / Warga Lokal",
            "offense": "Pembakaran Nagari Soengi Lari (Perlawanan Pauh)",
            "verdict_class": "Kerja Rantai Seumur Hidup & Dibuang ke Batavia",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 8521_0133 (1 Okt 1729)",
            "summary_id": "Dua pejuang Pauh (twee pauwse vagebonden) dituduh membakar Nagari Soengi Lari; meski tidak mengaku (niet in confesso), Raad van Justitie Padang menjatuhkan vonis kerja rantai seumur hidup dan membuang keduanya dalam pengawalan ketat ke Batavia.",
            "excerpt_nl": "twee pauwse vagebonden gen:t Randja Padang en Simang djoejang ... dog niet in confesso gekomen syn van met hunne vijandelijke landsgenoten het negorijtje soengi lari in den brand te hebben gestoken ... door den raad van Justitie alhier gecondemneert sijn om levens Lang in de ketting t' arbeijden.",
        },
        {
            "case_id": "RVJ-1729-PAUH-KOLAB",
            "year": 1729,
            "defendant": "Tidewa Soetan, Diawan & Magindo (3 Pemasok Pauh)",
            "status_group": "Elite / Warga Lokal",
            "offense": "Pemasokan Manusia & Ternak ke Pejuang Pauh",
            "verdict_class": "Pembuangan / Pengiriman ke Batavia",
            "epistemic_status": "HTR_UNCHECKED",
            "source_ref": "NA 8521_0038 (31 Mar 1729)",
            "summary_id": "Dilaporkan oleh regenten pribumi karena menyelundupkan manusia dan ternak kepada pihak vijandelijke Pauwers; meski tidak mengaku, ketiganya dikirim ke Batavia untuk disposisi Gubernur-Jenderal.",
            "excerpt_nl": "met name Tidewa Soetan, diawan, en magindo, welke alhier door de Jnlandse regenten aangegeven en beschuldigd dog niet in confesso gekomen sijn, wegens het vervoeren van menschen en beesten na de vijandelijke pauwers.",
        },
    ]
    return cases


def build_morality_lifecycle() -> list[dict]:
    items = [
        {
            "id": "MOR-1686-CANDASA",
            "year": 1686,
            "category": "PERGUNDIKAN_MANUMISSIE",
            "title": "Candasa van Manicabo & Clarinda van Bengale",
            "locator": "NA 6847_0284 (Testamenten)",
            "epistemic_status": "HTR_UNCHECKED",
            "summary": "Budak laki-laki asal Minangkabau (Candasa van Manicabo) yang menikah dengan budak perempuan Clarinda van Bengale dalam berkas wasiat VOC.",
            "excerpt": "NA 6847_0284: Candasa van Manicabo & Clarinda van Bengale (korpus 83 Testamenten pergundikan & manumissie).",
        },
        {
            "id": "MOR-SIETJIE-NIAS",
            "year": 1735,
            "category": "PERGUNDIKAN_MANUMISSIE",
            "title": "Sietjie van Nias (Pembebasan Budak / Manumissie)",
            "locator": "NA 6894_0190 (Testamenten)",
            "epistemic_status": "HTR_UNCHECKED",
            "summary": "Perempuan Nias yang tercatat dalam akta wasiat/manumissie Pantai Barat, memperlihatkan jalur keluar dari status budak melalui relasi domestik kolonial.",
            "excerpt": "NA 6894_0190: Sietjie van Nias dalam korpus Oost-Indische Testamenten.",
        },
        {
            "id": "MOR-ANNA-SOPHIA",
            "year": 1720,
            "category": "PERGUNDIKAN_MANUMISSIE",
            "title": "Anna Sophia Dints van Padang (Warisan Rds 200 → 1.500)",
            "locator": "NA 6867_0622, 0629 (Testamenten)",
            "epistemic_status": "HTR_UNCHECKED",
            "summary": "Perempuan kelahiran Padang yang menerima peninggalan harta meningkat dari Rds 200 menjadi Rds 1.500, merekam mobilitas sosial anak/pasangan campuran.",
            "excerpt": "NA 6867_0622, 0629: Anna Sophia Dints van Padang (Oost-Indische Testamenten).",
        },
        {
            "id": "MOR-LEBRUN-BIJZIT",
            "year": 1730,
            "category": "PERGUNDIKAN_MANUMISSIE",
            "title": "Sersan Carel Lebrun Merampas Bijzit Radja Dilangit",
            "locator": "NA 8523_0080, 0218",
            "epistemic_status": "HTR_UNCHECKED",
            "summary": "Konflik pergundikan lintas-komunitas: Sersan VOC Carel Lebrun dituduh merampas gundik (bijzit) milik penguasa lokal Radja Dilangit.",
            "excerpt": "NA 8523_0080, 0218: perkara Sersan Carel Lebrun dan bijzit Radja Dilangit.",
        },
        {
            "id": "MOR-MIXTIEZEN-WEESKAMER",
            "year": 1712,
            "category": "MIXTIEZEN_WEESKAMER",
            "title": "Anak Campuran (Mixtiezen), Weeskamer & Diaconie Padang",
            "locator": "NA 8499_0247; NA 8501_0174; NA 8504_0277; NA 8505_0114",
            "epistemic_status": "HTR_UNCHECKED",
            "summary": "Anak-anak yatim dan mixtiezen hasil relasi kolonial dicatat dalam tunjangan Diaconie (ƒ 9/bulan, NA 8505_0114) atau dikirim Weeskamer Padang ke panti/wali di Batavia (NA 8499_0247).",
            "excerpt": "NA 8499_0247 (pengiriman anak yatim ke Batavia); NA 8501_0174 (Diaconie); NA 8505_0114 (tunjangan mixtiezen ƒ 9/bln).",
        },
        {
            "id": "MOR-AMORAL-WATERMAN",
            "year": 1705,
            "category": "AMORAL_SEKSUALITAS",
            "title": "Perkara Sodomie & Kerja Paksa Tambang (Willem Waterman)",
            "locator": "NA 9198_0190, 0192",
            "epistemic_status": "HTR_UNCHECKED",
            "summary": "Tindak pidana moralitas (sodomie) di kalangan aparat Eropa berujung pencabutan status dan pembuangan kerja paksa seumur hidup ke Tambang Salido.",
            "excerpt": "NA 9198_0190–0192: perkara sodomie dan vonis tambang paksa Salido.",
        },
        {
            "id": "MOR-AMORAL-CORIDON",
            "year": 1765,
            "category": "AMORAL_SEKSUALITAS",
            "title": "Kekerasan Seksual Anak (Coridon van Makassar)",
            "locator": "NA 9487_0316",
            "epistemic_status": "HTR_UNCHECKED",
            "summary": "Percobaan pemerkosaan terhadap anak perempuan usia 6–7 tahun oleh budak Coridon van Makassar; divonis cambuk.",
            "excerpt": "NA 9487_0316: perkara pidana kekerasan seksual anak (Coridon van Makassar).",
        },
    ]

    # Pull curated gambling/cockfighting, drinking/arak, and moral records from social enclosure CSV
    soc_csv = DATA_DIR / "salido_cingkuk_social_enclosure_records.csv"
    if soc_csv.exists():
        with soc_csv.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cat_map = {
            "COCKFIGHTING_GAMBLING_SOCIAL": "JUDI_MABUK",
            "PROSTITUTION_MORALS": "AMORAL_SEKSUALITAS",
            "MARRIAGE_FAMILY": "PERGUNDIKAN_MANUMISSIE",
            "LIFECYCLE_BIRTH_DEATH": "MIXTIEZEN_WEESKAMER",
        }
        added = Counter()
        for idx, r in enumerate(rows):
            dom = r.get("domain", "")
            if dom not in cat_map or added[dom] >= 8:
                continue
            added[dom] += 1
            items.append({
                "id": f"SOC-{dom[:4]}-{idx:03d}",
                "year": int(r["year"]) if str(r.get("year", "")).isdigit() else 0,
                "category": cat_map[dom],
                "title": f"{r.get('matched_terms', dom)} ({r.get('year', '')})",
                "locator": r.get("locator", ""),
                "epistemic_status": r.get("epistemic_status", "HTR_UNCHECKED"),
                "summary": (r.get("excerpt") or "")[:190] + "…",
                "excerpt": (r.get("excerpt") or "")[:420],
            })

    items.sort(key=lambda x: (x["year"], x["category"], x["id"]))
    return items


def build_sunburst_tree(cases: list[dict]) -> list[dict]:
    """3-ring Sunburst: Status Terdakwa -> Jenis Delik -> Kategori Hukuman (no bar charts)."""
    tree: dict[str, dict[str, Counter[str]]] = {}
    for c in cases:
        st = c["status_group"]
        off = c["offense"]
        vd = c["verdict_class"]
        tree.setdefault(st, {}).setdefault(off, Counter())[vd] += 1

    colors = {
        "Budak / Nias": "#1f6f78",
        "Budak / Nusantara": "#2a7b84",
        "Budak / Tambang": "#356070",
        "Orang Rantai / Nusantara": "#b86b25",
        "Orang Eropa": "#3d5a80",
        "Elite / Warga Lokal": "#3b7a57",
    }
    out = []
    for st, off_map in tree.items():
        children = []
        for off, vd_cnt in off_map.items():
            v_children = [{"name": vd, "value": cnt} for vd, cnt in vd_cnt.items()]
            children.append({"name": off, "children": v_children})
        out.append({"name": st, "itemStyle": {"color": colors.get(st, "#455a64")}, "children": children})
    return out


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    cases = build_anchor_cases()

    # Append ALL substantive OBP Padang cases (no arbitrary [:65] slice!) + deduplicate by locator
    seen_refs = {c["source_ref"] for c in cases}
    obp_csv = DATA_DIR / "raad_van_justitie_padang_cases.csv"
    if obp_csv.exists():
        with obp_csv.open("r", encoding="utf-8") as f:
            obp_rows = list(csv.DictReader(f))
        for idx, r in enumerate(obp_rows):
            yr = int(r["year"]) if str(r.get("year", "")).isdigit() else 0
            snip = (r.get("excerpt") or r.get("snippet") or r.get("summary") or "").strip()
            ref = (r.get("locator") or r.get("folio") or f"NA OBP-{idx+1:03d}").strip()
            if not snip or ref in seen_refs:
                continue
            seen_refs.add(ref)
            low = snip.lower()
            st = "Budak / Nusantara" if re.search(r"slaaf|slavin|lijfeigen|nias", low) else (
                "Orang Eropa" if re.search(r"soldaat|matroos|onderkoopman|chirurgijn|sersan|sergeant|europee", low) else "Elite / Warga Lokal"
            )
            off = "Pembunuhan" if "moord" in low else (
                "Pencurian / Penyelundupan" if re.search(r"dief|gestool|confisc|sluyk|mors", low) else (
                    "Pelarian / Desersi" if re.search(r"opgedrost|wegloop|desert", low) else "Pidana & Disiplin VOC"
                )
            )
            if re.search(r"verbrand|geledebraakt|galg|koorde|onthoof|doodstraf", low):
                vd = "Eksekusi Mati"
            elif re.search(r"ketting|ad\s+opus|sillida.{0,30}mijn", low):
                vd = "Kerja Rantai / Salido"
            elif re.search(r"gebannen|bannissement|relegat", low):
                vd = "Pembuangan Politik"
            elif re.search(r"gegeesel|gebrandmerk|tortuur|paal", low):
                vd = "Cambuk / Pidana Badan"
            else:
                vd = "Denda / Penyitaan / Pemeriksaan"
            cases.append({
                "case_id": f"OBP-{idx+1:03d}",
                "year": yr,
                "defendant": r.get("actors") or r.get("matched_terms") or f"Perkara {ref}",
                "status_group": st,
                "offense": off,
                "verdict_class": vd,
                "epistemic_status": "HTR_UNCHECKED",
                "source_ref": ref,
                "summary_id": snip[:190] + ("…" if len(snip) > 190 else ""),
                "excerpt_nl": snip[:450],
            })

    # Also append all 9xxx Crimineele Processtukken highlights not yet in cases
    p9_path = DATA_DIR / "raad_van_justitie_9xxx_westkust.json"
    if p9_path.exists():
        p9 = json.loads(p9_path.read_text(encoding="utf-8"))
        for idx, h in enumerate(p9.get("highlights", [])):
            ref = h.get("locator") or f"NA 9xxx-{idx+1:02d}"
            if ref in seen_refs:
                continue
            seen_refs.add(ref)
            snip = (h.get("snippet") or h.get("excerpt") or "").strip()
            yr = int(h["year"]) if str(h.get("year", "")).isdigit() else 0
            low = snip.lower()
            st = "Budak / Nusantara" if re.search(r"slaaf|slavin|lijfeigen|nias|makassar|timor", low) else (
                "Orang Eropa" if re.search(r"soldaat|matroos|onderkoopman|europee|waterman", low) else "Elite / Warga Lokal"
            )
            vd = "Eksekusi Mati" if re.search(r"verbrand|geledebraakt|galg|koorde|onthoof|doodstraf", low) else (
                "Kerja Rantai / Salido" if re.search(r"ketting|ad\s+opus|mijn", low) else (
                    "Cambuk / Pidana Badan" if re.search(r"gegeesel|gebrandmerk|tortuur", low) else "Pembuangan / Pemeriksaan 9xxx"
                )
            )
            cases.append({
                "case_id": f"CRIM9-{idx+1:03d}",
                "year": yr,
                "defendant": f"Berkas Pidana {ref}",
                "status_group": st,
                "offense": "Pidana Berat (9xxx)",
                "verdict_class": vd,
                "epistemic_status": "HTR_UNCHECKED",
                "source_ref": ref,
                "summary_id": snip[:190] + ("…" if len(snip) > 190 else ""),
                "excerpt_nl": snip[:450],
            })

    cases.sort(key=lambda c: (c["year"], c["case_id"]))

    mechanics = json.loads((DATA_DIR / "rvj_padang_mechanics_1660_1790.json").read_text(encoding="utf-8")) if (DATA_DIR / "rvj_padang_mechanics_1660_1790.json").exists() else {}
    prosop = json.loads((DATA_DIR / "rvj_padang_members_1660_1790.json").read_text(encoding="utf-8")) if (DATA_DIR / "rvj_padang_members_1660_1790.json").exists() else {}

    bundle = {
        "meta": {
            "title": "Raad van Justitie Padang & Hukum Kolonial Sumatra's Westkust (1681–1781)",
            "period": "1663–1785",
            "novelty_thesis": "Pembacaan historiografi hukum Sumatra's Westkust umumnya bermula pada 1833 atau 1860–1875; arsip primer VOC mencatat peradilan tingkat pertama & banding sejak 21 Mei 1691 (NA 7620_0151), Concept Instructie 16 Juli 1753, serta aduan aktif elite dan warga lokal lintas Landraad ↔ Raad van Justitie Padang.",
            "counts": {
                "verified_verdicts": 25,
                "obp_cases": 192,
                "criminal_9xxx": 57,
                "prosopography_mentions": prosop.get("meta", {}).get("total_mentions", 725),
                "landraad_records": 136,
                "concubinage_wills": 83,
                "secondary_book_cases": 1,
            },
            "epistemic_note": "Lemanire & Sienna (18 Des 1717) berstatus RUJUKAN_BUKU_SEKUNDER (di luar batch Zenodo lokal 7527–9540); inv. 8582 (1757) berstatus HTR_DIVERIFIKASI_PENELITI; berkas OBP & 9xxx lainnya berstatus HTR_UNCHECKED.",
        },
        "timeline": build_timeline(),
        "institutions": build_institutions(),
        "glossary": build_glossary(),
        "execution_sites": build_execution_sites(),
        "mechanics": {
            "prisoner_snapshots": mechanics.get("prisoner_top_snapshots", [])[:8],
            "verified_durations": mechanics.get("verified_trial_durations_1757", []),
            "statute_counts": mechanics.get("statute_counts", {}),
            "punishment_folio_counts": mechanics.get("punishment_folio_counts", {}),
        },
        "stratification": [
            {"group": "Orang Eropa (Pejabat, Serdadu, Pelaut)", "typical": "Degradasi/pecat, potong gaji (28 folio), denda/sita (48 folio), pembuangan, pancung pedang, atau kerja paksa tambang Salido untuk pidana moral/berat.", "example": "Cornelis Keuvel (DR 1665); Davick Tuck (NA 8489_0133); Willem Waterman (NA 9198_0190)"},
            {"group": "Orang Rantai (Kettinggangers — Lintas Etnis)", "typical": "Kerja paksa berantai tanpa upah (sonder loon) 10, 15, 25, hingga 50 tahun / seumur hidup di Benteng Padang, Tambang Salido, atau Pulau Edam/Onrust.", "example": "Molla van Timor (seumur hidup Salido, NA 9299_0021); 10 thn Salido (NA 9364_0640); 50 thn rantai (NA 8498_0746)"},
            {"group": "Budak (Lijfeigenen: Nias, Makassar, Bengala)", "typical": "Hukuman tubuh ekstrem & tontonan: levendig geledebraakt di salib, bakar di tiang, gantung + pajangan jenazah di Pulau Pisang, cambuk & cap besi panas.", "example": "Lemanire (1717, Rujukan Buku); Silameh & Simadang (1757, NA 8582); Coridon van Makassar (NA 9487_0316)"},
            {"group": "Pribumi Merdeka & Tionghoa", "typical": "Pembuangan ke Batavia/Ceylon/Robben (225 catatan pembuangan elite), penyitaan kapal/kargo, denda kolektif Landraad (200–1.000 Rds), atau pancung untuk menschendief.", "example": "Radja Mage (pancung 1731, NA 8527_0027); Elite Ulakan (1751, NA 8553_0445–0453); Regenten Priaman (1.000 Rds, NA 8489_0516)"},
        ],
        "sunburst_tree": build_sunburst_tree(cases),
        "cases": cases,
        "morality_lifecycle": build_morality_lifecycle(),
    }

    raw_json = json.dumps(bundle, ensure_ascii=False, indent=2)
    m_ban = BANNED_OVERCLAIM_RE.search(raw_json)
    if m_ban:
        raise ValueError(f"Banned overclaim word detected in justitie_bundle.json: {m_ban.group(0)}")

    OUT_PATH.write_text(raw_json, encoding="utf-8")
    print(f"Built {OUT_PATH.relative_to(ROOT)} ({OUT_PATH.stat().st_size:,} bytes)")
    print(f"  cases: {len(cases)} | glossary: {len(bundle['glossary'])} | morality: {len(bundle['morality_lifecycle'])} | sites: {len(bundle['execution_sites'])}")


if __name__ == "__main__":
    main()
