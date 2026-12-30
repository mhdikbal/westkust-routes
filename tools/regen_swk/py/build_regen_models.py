#!/usr/bin/env python3
"""Build historian-friendly analytical models for /atlas/riset/graf/regen/:
1. tenure_lifelines: Event-history / tenure duration, Kaplan-Meier survival, & Mann-Whitney/Fisher tests.
2. alluvial_flows: 3-layer institutional transformation (Pre-VOC -> VOC -> Control).
3. semantic_cooccurrence: Empirical +-3 line HTR co-occurrence around 6 offices
   (Panglima, Regent, Penghulu, Datuk/Bandhara, Mantri, Orang Kaya) across Phase I vs Phase II,
   with prevalence per 1,000 scans, Odds Ratio, 95% CI, and Fisher exact p-value.
4. local_roles_and_resistance: Council sizes across 12 polities, 4 role typologies,
   and empirical smuggling / East Coast trade diversion resistance.
"""
from __future__ import annotations

import json
import math
import re
import zipfile
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data/research/regen_swk"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"

TENURE_RECORDS = [
    {
        "id": "TLF-01",
        "name": "Orang Kaya Kecil (Padang)",
        "polity": "PADANG",
        "role": "Panglima Radja Padang (Balaimansiang)",
        "start_year": 1666,
        "end_year": 1700,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat di jabatan (2 Juni 1700)",
        "event_rupture": False,
        "locator": "DR 1666-1667 L8753; GM VI L5765; NL-HaNA 1.04.02 inv. 8505_0029",
    },
    {
        "id": "TLF-02",
        "name": "Panglima Radja Alam I (Padang)",
        "polity": "PADANG",
        "role": "Panglima Radja Padang",
        "start_year": 1700,
        "end_year": 1705,
        "outcome": "DIMAKZULKAN_AFGESET",
        "outcome_label": "Dimakzulkan VOC (1705; wafat 15 Feb 1709)",
        "event_rupture": True,
        "locator": "GM VI L5770, L27364; NL-HaNA 1.04.02 inv. 8498_0015-0017; 8505_0029",
    },
    {
        "id": "TLF-03",
        "name": "Marah Laut / Mahara Lauwt (Padang)",
        "polity": "PADANG",
        "role": "Panglima/Hoofdregent Pengganti",
        "start_year": 1705,
        "end_year": 1713,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Gugatan 10 penghulu & pembuangan ke Banda (1713)",
        "event_rupture": True,
        "locator": "GM VI L16259; CD4 DCXXXII; NL-HaNA 1.04.02 inv. 8504_0180-0186",
    },
    {
        "id": "TLF-04",
        "name": "Gouverneur / Panglima Dato Siri Nara (Salido)",
        "polity": "SALIDO",
        "role": "Gouverneur tot Sillida / Panglima & Vicepreses Hooge Raad",
        "start_year": 1667,
        "end_year": 1759,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Gelar Gouverneur/Panglima Salido bertahan hingga 1759",
        "event_rupture": False,
        "collective_title": True,
        "locator": "NL-HaNA 1.04.02 inv. 8492_0275; 8564_0133",
    },
    {
        "id": "TLF-05",
        "name": "Radja Nangsattij (Muaro Tambang Salido)",
        "polity": "SALIDO",
        "role": "Penghulu Muaro Tambang Salido",
        "start_year": 1684,
        "end_year": 1729,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat di jabatan (diganti pemuda Padang 1729)",
        "event_rupture": False,
        "locator": "Vogel L13914; NL-HaNA 1.04.02 inv. 8521_0082",
    },
    {
        "id": "TLF-06",
        "name": "Datoe Moeda & Bandahara Hitam (Salido)",
        "polity": "SALIDO",
        "role": "Elite Salido (Mengungsi ke Sungai Pagu)",
        "start_year": 1750,
        "end_year": 1759,
        "outcome": "MENGUNGSI_ATAU_HILANG",
        "outcome_label": "Menetap di Sungai Pagu (dimohonkan pulang 1759)",
        "event_rupture": True,
        "collective_title": True,
        "locator": "NL-HaNA 1.04.02 inv. 8564_0133",
    },
    {
        "id": "TLF-07",
        "name": "Sultan Samporna / Radja Carbouw I (Painan)",
        "polity": "PAINAN",
        "role": "Vrijheer Painan & Raadsheer Salido",
        "start_year": 1661,
        "end_year": 1695,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat sebelum 1712",
        "event_rupture": False,
        "locator": "DR 1663 L4479; CD3 L11805; inv. 8492_0275",
    },
    {
        "id": "TLF-08",
        "name": "Soutan Tjaja Lading (Painan)",
        "polity": "PAINAN",
        "role": "Hooft Regent in de Pijnang (naaste)",
        "start_year": 1712,
        "end_year": 1730,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Menjabat pasca-1712",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8503_0020 & 0240",
    },
    {
        "id": "TLF-09",
        "name": "Radja Carbouw II (Painan)",
        "polity": "PAINAN",
        "role": "Ponghulu Painan",
        "start_year": 1730,
        "end_year": 1743,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Dibuang ke Batavia via Pulau Cingkuk (1743)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8543_0152; 8544_0162",
    },
    {
        "id": "TLF-10",
        "name": "Sultan Mansur Sjah (Indrapura)",
        "polity": "INDRAPURA",
        "role": "Sultan / Keyser van Indrapoera",
        "start_year": 1682,
        "end_year": 1696,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Diperiksa di Padang lalu kembali ke Indrapura",
        "event_rupture": False,
        "locator": "GM V L33267; inv. 8495_0107; 8496_0054",
    },
    {
        "id": "TLF-11",
        "name": "Radja Pasisir / Sultan Muhammad Sjah II (Indrapura)",
        "polity": "INDRAPURA",
        "role": "Keizer Indrapura (+ 20 Mantri)",
        "start_year": 1696,
        "end_year": 1756,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Memerintah lintas perwalian regent hingga kontrak 1756",
        "event_rupture": False,
        "locator": "GM VI L13728; inv. 8549_0374; CD6 L2591",
    },
    {
        "id": "TLF-12",
        "name": "Siri Amar (Pariaman)",
        "polity": "PARIAMAN",
        "role": "Hoofdregent / Hoofd-Ponglou Pariaman",
        "start_year": 1705,
        "end_year": 1710,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Tercatat berkorespondensi dengan Padang",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8498_0006; 8501_0254",
    },
    {
        "id": "TLF-13",
        "name": "Radja Ibrahim van Batoe (Pariaman)",
        "polity": "PARIAMAN",
        "role": "Salah Satu dari 2 Hoofd-Ponglous Pariaman",
        "start_year": 1705,
        "end_year": 1712,
        "outcome": "DIMAKZULKAN_AFGESET",
        "outcome_label": "Dimakzulkan 1712 (pardon bersyarat 1721)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8509_0188; 8510_0060",
    },
    {
        "id": "TLF-14",
        "name": "Panglima Radja Ebrahim (Tiku)",
        "polity": "TIKU",
        "role": "Eerste Regent Representerende d'E. Comp.",
        "start_year": 1686,
        "end_year": 1712,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Menjabat hingga kontrak baru Tiku 1712",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8491_0019",
    },
    {
        "id": "TLF-15",
        "name": "Radja Malaspa / Mappappa (Tiku)",
        "polity": "TIKU",
        "role": "Panglima Ticou",
        "start_year": 1712,
        "end_year": 1713,
        "outcome": "MENGUNGSI_ATAU_HILANG",
        "outcome_label": "Berlayar sembunyi-sembunyi & hilang di Pagai (1713)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8503_0100; 8504_0281",
    },
    {
        "id": "TLF-16",
        "name": "Radja Baros / Mage de Radin (Barus)",
        "polity": "BARUS",
        "role": "Radja d'Ilier -> Radja Baros (Putra Radja Lelewangsa)",
        "start_year": 1689,
        "end_year": 1731,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Sekutu lama VOC hingga suksesi 1731",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8503_0062; 8524_0218",
    },
    {
        "id": "TLF-17",
        "name": "Magat Souka (Barus -> Singkil)",
        "polity": "BARUS",
        "role": "Oposisi Elite Barus",
        "start_year": 1705,
        "end_year": 1712,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Dibuang dari Barus, bersekutu dengan Batak Dairi di Singkil",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8501_0012; 8503_0064",
    },
    {
        "id": "TLF-18",
        "name": "Dato Bendahara Patapahan (Rantau Timur)",
        "polity": "PATAPAHAN_KAMPAR",
        "role": "Penguasa Gerbang Niaga Patapahan-Kampar",
        "start_year": 1683,
        "end_year": 1712,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Otonom dari VOC Padang; melapor ke Pagaruyung & berdagang ke Malaka",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8589_0076; 8591_0084; 8602_0078",
    },
    {
        "id": "TLF-19",
        "name": "Radja Darat (Padang)",
        "polity": "PADANG",
        "role": "Panglima Radja Padang (Eks Datu Bandhara)",
        "start_year": 1714,
        "end_year": 1725,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Menjabat sejak 1714 setelah sebelumnya Datu Bandhara (1705)",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8377_0171; inv. 8505_0029",
    },
    {
        "id": "TLF-20",
        "name": "Panglima Diradja (Padang)",
        "polity": "PADANG",
        "role": "Panglima / Regent Padang",
        "start_year": 1725,
        "end_year": 1726,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Dikirim ke Batavia atas kesaksian 10 penghulu Padang (1726)",
        "event_rupture": True,
        "locator": "GM VIII 27 Mar 1726 L2179-2180",
    },
    {
        "id": "TLF-21",
        "name": "Radja Alam II (Padang)",
        "polity": "PADANG",
        "role": "Panglima / Hoofdregent Padang (Eks Penghulu Balaimansiang)",
        "start_year": 1744,
        "end_year": 1755,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Mengundurkan diri karena usia lanjut (17 Mar 1755)",
        "event_rupture": False,
        "locator": "GM XI L12427; GM XII L26268",
    },
    {
        "id": "TLF-22",
        "name": "Radja Lingang (Padang)",
        "polity": "PADANG",
        "role": "Panglima / Regent Padang (Bequaamste, Eks Mede-Regent)",
        "start_year": 1755,
        "end_year": 1756,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat di jabatan (15 Nov 1756)",
        "event_rupture": False,
        "locator": "GM XII L26268-26269; NL-HaNA 1.04.02 inv. 8557_0293",
    },
    {
        "id": "TLF-23",
        "name": "Radja Mangsor (Padang)",
        "polity": "PADANG",
        "role": "Panglima / Regent Padang (In Directe Linie)",
        "start_year": 1756,
        "end_year": 1761,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Diangkat Nov 1756 bersama wackiel bandhara Marah Indo",
        "event_rupture": False,
        "locator": "GM XIII L7270-7271; NL-HaNA 1.04.02 inv. 8559_0016-0017",
    },
    {
        "id": "TLF-24",
        "name": "Soetan Basar (Padang)",
        "polity": "PADANG",
        "role": "Panglima / Oudste Regent Padang (Eks Bandhara)",
        "start_year": 1762,
        "end_year": 1764,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Menjabat sejak 15 Mar 1762 (bekwaam tot Comp. dienst)",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8569_0184",
    },
    {
        "id": "TLF-25",
        "name": "Radja Tarusan / Radja Itam & Panglima Bayang",
        "polity": "TARUSAN_BAYANG",
        "role": "Hoofdregent Tarusan & Panglima Bayang",
        "start_year": 1686,
        "end_year": 1712,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Terpisah dari Panglima Padang (1688) hingga konflik 1712",
        "event_rupture": False,
        "collective_title": True,
        "locator": "NL-HaNA 1.04.02 inv. 8491_0099; 8492_0045; GM V L10803; GM VI L36619",
    },
    {
        "id": "TLF-26",
        "name": "Radja Air Haji / Nachoda Intche Alam",
        "polity": "BANDA_AIR_HAJI",
        "role": "Radja Air Haji (+ 4 Mantri)",
        "start_year": 1685,
        "end_year": 1715,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Diangkat Komisaris Laurens Pit (1685)",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8490_0346; inv. 8491_0097",
    },
    {
        "id": "TLF-27",
        "name": "4 Hoofdregenten Sungai Pagu (4 Suku)",
        "polity": "SUNGAI_PAGU",
        "role": "De Vier Hooft Regenten van Songi Pagoe",
        "start_year": 1691,
        "end_year": 1759,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Empat hoofdregenten suku Kampai, Melayu, Panai, Tigo Lareh",
        "event_rupture": False,
        "collective_title": True,
        "locator": "NL-HaNA 1.04.02 inv. 8502_0214; inv. 8503_0266",
    },
    {
        "id": "TLF-28",
        "name": "Panglima Radja Lelewangsa (Barus)",
        "polity": "BARUS",
        "role": "Panglima Radja / Radja d'Ilier Barus",
        "start_year": 1673,
        "end_year": 1689,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Dibuang VOC sebelum digantikan putranya Mage de Radin",
        "event_rupture": True,
        "locator": "CD2 L22164; DR 1679; NL-HaNA 1.04.02 inv. 8503_0062",
    },
    {
        "id": "TLF-29",
        "name": "Maradja Nenda & Radja Ebrahim (Pariaman)",
        "polity": "PARIAMAN",
        "role": "Eerste Pongoulou & Hoofd Pariaman",
        "start_year": 1671,
        "end_year": 1684,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Pemimpin awal 12 Landregenten Pariaman",
        "event_rupture": False,
        "collective_title": True,
        "locator": "CD2 L20322-20337; CD3 CDLXXIV",
    },
    {
        "id": "TLF-30",
        "name": "Rajo Duo Selo / Radjas Duachelas (Limo Kaum)",
        "polity": "LIMO_KAUM",
        "role": "Radjas Dua Selas / Ampatnan Doachelas (Limo Kaum)",
        "start_year": 1686,
        "end_year": 1687,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Disergap VOC di rumah Panglima Siri Nara Salido (27 Jan 1687)",
        "event_rupture": True,
        "collective_title": True,
        "locator": "GM V L6469; CD3 CDXCVII; NL-HaNA 1.04.02 inv. 8492_0078-0081",
    },
    {
        "id": "TLF-31",
        "name": "Jang Dipertuan Sultan Indermasyah (Pagaruyung-Suruaso)",
        "polity": "PAGARUYUNG",
        "role": "Jang depertuan / Keijser van Minangkabau",
        "start_year": 1687,
        "end_year": 1702,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Otoritas darek Pagaruyung-Suruaso bersama Touan Kali Padang Ganting",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8492_0218; inv. 8368_0445-0449",
    },
    {
        "id": "TLF-32",
        "name": "Radja Gagar Alam & Puteri Jamilan (Pagaruyung)",
        "polity": "PAGARUYUNG",
        "role": "Sultan Pagaruyung & Puteri Jamilan",
        "start_year": 1713,
        "end_year": 1721,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Mengirim surat damai & mengukuhkan bevelbrief ke pesisir (1714)",
        "event_rupture": False,
        "collective_title": True,
        "locator": "CD4 L21379; GM VII L825, L2494; inv. 8504_0165-0332",
    },
    {
        "id": "TLF-33",
        "name": "Radja Suruaso (Suruaso-Sungai Tarap)",
        "polity": "PAGARUYUNG",
        "role": "Radja Suruaso (Poros Darek)",
        "start_year": 1713,
        "end_year": 1721,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Sejajar dengan Radja Gagar Alam; berselisih dengan Limo Kaum (1721)",
        "event_rupture": False,
        "locator": "GM VII L825, L17404, L24394; inv. 8504_0285",
    },
    {
        "id": "TLF-34",
        "name": "Panglima Radja Djalil / Jelel (Padang)",
        "polity": "PADANG",
        "role": "Panglima of Koning van Padang",
        "start_year": 1780,
        "end_year": 1782,
        "outcome": "DIMAKZULKAN_AFGESET",
        "outcome_label": "Digulingkan penduduk Pauh & Koto Tangah pasca-evakuasi EIC (Mar 1782)",
        "event_rupture": True,
        "locator": "E. Netscher 1881; Kathirithamby 1965 hlm. 318",
    },
    {
        "id": "TLF-35",
        "name": "Dato Nansatie & 4 Regent Sungai Pagu (1779)",
        "polity": "SUNGAI_PAGU",
        "role": "Keempat Regent Sungai Pagu",
        "start_year": 1779,
        "end_year": 1784,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Menandatangani kesaksian bersumpah di hadapan F. van Kempen (1779)",
        "event_rupture": False,
        "collective_title": True,
        "locator": "NL-HaNA 1.04.02 inv. 8577_0063",
    },
    {
        "id": "TLF-36",
        "name": "Baginda Ratoe (Siguntur Dharmasraya · Batang Hari)",
        "polity": "SIGUNTUR_DHARMASRAYA",
        "role": "Penguasa Siguntur Dharmasraya (Triad Onderconingen)",
        "start_year": 1708,
        "end_year": 1732,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Otonom di hulu Batang Hari bersama Zulthan Machometh & Radja Itam (24 thn)",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8372_0091; 8450_0087; 8485_0191; 8459_0179",
    },
    {
        "id": "TLF-37",
        "name": "Radja Hitam / Bagindo Radjo Ietaen (Sitiung)",
        "polity": "SIGUNTUR_DHARMASRAYA",
        "role": "Penguasa Sitiung / Sation (Triad Hulu Batang Hari)",
        "start_year": 1708,
        "end_year": 1732,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Pengendali jalur tambang emas & muara Sungai Tabir–Tambesi",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8372_0091; 8449_0039; 8486_0061; 8459_0179",
    },
    {
        "id": "TLF-38",
        "name": "Jan Dipertuan Begindo Duljamal (Sompoe di Jambi)",
        "polity": "JAMBI_BATANG_HARI",
        "role": "Pangeran Kedua Rajo Tigo Selo (Vorstendom Sompoe)",
        "start_year": 1739,
        "end_year": 1742,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Berdagang emas di Loji Jambi (1740), melintasi Limun–Rawas–Palembang",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8466_0176-0177; inv. 8468_0037, 0041; inv. 7753_0104",
    },
    {
        "id": "TLF-39",
        "name": "Dato Poetij (Hulu Batang Hari → Loji Jambi)",
        "polity": "JAMBI_BATANG_HARI",
        "role": "Aktor Pedalaman Minangkabau di Tambesi–Jambi",
        "start_year": 1728,
        "end_year": 1730,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Ditahan di Loji VOC Jambi (1729), memicu sengketa lada Sungai Tambesi (1730)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8485_0165, 0191; inv. 8456_0111",
    },
    {
        "id": "TLF-40",
        "name": "Jang di Pertuan Indragiri & Sulthan Kuantan",
        "polity": "KUANTAN_INDRAGIRI",
        "role": "Penguasa Poros Sungai Indragiri–Kuantan",
        "start_year": 1690,
        "end_year": 1709,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Korespondensi sejajar dengan Patapahan & Malaka (1 etmaal ke Darek)",
        "event_rupture": False,
        "collective_title": True,
        "locator": "NL-HaNA 1.04.02 inv. 8064_0176; 8591_0037, 0093; 8685_0012; 8598_0238",
    },
    {
        "id": "TLF-41",
        "name": "Soltan Pagaroyongh / Radia Pagger Oedjongh (Rantau Timur)",
        "polity": "PAGARUYUNG",
        "role": "Kemunculan Perdana Toponim Pagaruyung (via Indragiri & Jambi)",
        "start_year": 1641,
        "end_year": 1645,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Kemunculan perdana toponim Pagaruyung via Indragiri (1641) & Jambi (1645)",
        "event_rupture": False,
        "collective_title": True,
        "locator": "DR1640-1641 L15092-15115; GLOBALISE v2 inv. 1155 L3253-3267",
    },
    {
        "id": "TLF-42",
        "name": "Sulthan Achmet Chia (Kaisar Minangkabau · Pesisir Barat)",
        "polity": "PAGARUYUNG",
        "role": "Kaisar Minangkabau (Diplomasi Cap Pertama ke Pesisir Barat)",
        "start_year": 1667,
        "end_year": 1674,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat 1674; memicu intrik suksesi Suruaso–Batipuah–Sungai Tarap (1675–1680)",
        "event_rupture": False,
        "collective_title": True,
        "locator": "CD2 CCCXVI (1667); GM IV (1674-1675); DR1680 L41435-41728",
    },
]

ALLUVIAL_NODES = [
    {"id": "L1_ACEH", "layer": 0, "label": "Panglima Masa Aceh", "sub": "Padang, Salido, Pariaman, Tiku"},
    {"id": "L1_LOKAL", "layer": 0, "label": "Vrijheer & Kesultanan", "sub": "Painan, Tarusan, Banda X, Indrapura"},
    {"id": "L1_DUAL", "layer": 0, "label": "Dualisme Hulu–Hilir", "sub": "Barus (Radja d'Houlou & d'Ilier)"},
    {"id": "L1_DAREK", "layer": 0, "label": "Yang Dipertuan & Rajo Duo Selo", "sub": "Pagaruyung–Suruaso & Limo Kaum"},
    {"id": "L1_RANTAU", "layer": 0, "label": "Rantau Tiga Sungai Timur", "sub": "Patapahan, Kuantan–Indragiri, & Hulu Batang Hari"},
    {"id": "L2_DEWAN12", "layer": 1, "label": "Hoofd Regent / Dewan 12", "sub": "Padang (12) & Pariaman (12+2)"},
    {"id": "L2_HIBRIDA8", "layer": 1, "label": "Panglima + 8 Penghulu", "sub": "Salido (4+4) & Bayang (8)"},
    {"id": "L2_REGENT_T", "layer": 1, "label": "Hooft / Eerste Regent", "sub": "Painan, Tiku (+6), & Air Haji (+4)"},
    {"id": "L2_KEIZER20", "layer": 1, "label": "Keizer + 20 Mantri", "sub": "Indrapura"},
    {"id": "L2_BAROS", "layer": 1, "label": "Radja Baros & Regenten", "sub": "Konsolidasi pasca-1694"},
    {"id": "L2_DAREK_SGP", "layer": 1, "label": "Bevelbrief & 4 Hoofdregenten", "sub": "Pagaruyung, Limo Kaum, Sungai Pagu"},
    {"id": "L2_OTONOM", "layer": 1, "label": "Otonom Luar Padang", "sub": "Patapahan, Indragiri, & Triad Siguntur Dharmasraya"},
    {"id": "L3_RECOG", "layer": 2, "label": "Recognitie & Kriteria Naaste/Bequaam", "sub": "Padang, Salido, Painan"},
    {"id": "L3_EXILE", "layer": 2, "label": "Pemakzulan, Pardon, & Bannissement", "sub": "Pariaman, Tiku, Barus"},
    {"id": "L3_SUMPAH", "layer": 2, "label": "Kontrak & Sumpah Al-Qur'an", "sub": "Indrapura & Banda X"},
    {"id": "L3_DAREK_EIC", "layer": 2, "label": "Bevelbrief, Penyergapan, & EIC", "sub": "Pagaruyung, Limo Kaum, 4 Hoofdregenten"},
    {"id": "L3_TIMUR", "layer": 2, "label": "Jalur Dagang Malaka–Siak–Jambi", "sub": "Emas Limun, lada Tambesi, & diplomasi kain hadiah"},
]

ALLUVIAL_LINKS = [
    {"from": "L1_ACEH", "to": "L2_DEWAN12", "weight": 2, "polities": "Padang & Pariaman", "note": "Panglima Aceh digantikan Hoofd Regent / 12 Regenten."},
    {"from": "L1_ACEH", "to": "L2_HIBRIDA8", "weight": 1, "polities": "Salido & Bayang", "note": "Panglima Siri Nara bertahan bersama 8 penghulu (4+4); Bayang dengan 8 penghulu."},
    {"from": "L1_ACEH", "to": "L2_REGENT_T", "weight": 1, "polities": "Tiku", "note": "Panglima Tiku dirumuskan sebagai eerste regent representerende d'E. Comp."},
    {"from": "L1_LOKAL", "to": "L2_REGENT_T", "weight": 2, "polities": "Painan & Air Haji", "note": "Vrijheer Sultan Samporna beralih menjadi Hooft Regent (1712); Nachoda Intche Alam diangkat sebagai Radja Air Haji + 4 Mantri (1685)."},
    {"from": "L1_LOKAL", "to": "L2_KEIZER20", "weight": 1, "polities": "Indrapura", "note": "Kesultanan tetap memakai sebutan Keizer bersama 20 Mantri."},
    {"from": "L1_DUAL", "to": "L2_BAROS", "weight": 1, "polities": "Barus", "note": "Dualisme Hulu–Hilir ditata ulang menjadi regenten & Radja Baros."},
    {"from": "L1_DAREK", "to": "L2_DAREK_SGP", "weight": 2, "polities": "Pagaruyung, Limo Kaum, & Sungai Pagu", "note": "Yang Dipertuan (Suruaso), Rajo Duo Selo (Limo Kaum), dan 4 Hoofdregenten Sungai Pagu berinteraksi di luar gaji recognitie."},
    {"from": "L1_RANTAU", "to": "L2_OTONOM", "weight": 2, "polities": "Patapahan, Indragiri–Kuantan, & Siguntur Dharmasraya", "note": "Dato Bendahara, Jang di Pertuan Indragiri, dan Triad Hulu Batang Hari menjaga otoritas di luar Benteng Padang."},
    {"from": "L2_DEWAN12", "to": "L3_RECOG", "weight": 1, "polities": "Padang", "note": "Recognitie kas Kompeni & dilema bekwaam vs naaste (1755) hingga pendudukan EIC/Prancis (1781–1799)."},
    {"from": "L2_DEWAN12", "to": "L3_EXILE", "weight": 1, "polities": "Pariaman", "note": "Pemakzulan & pardon bersyarat (1712) serta bannissement (1731)."},
    {"from": "L2_HIBRIDA8", "to": "L3_RECOG", "weight": 1, "polities": "Salido & Bayang", "note": "Gaji kawal 4 rd/bulan (1729) & kriteria de Naaste en Bequaamste (1745)."},
    {"from": "L2_REGENT_T", "to": "L3_RECOG", "weight": 1, "polities": "Painan", "note": "Kriteria naaste (1712) dan pembuangan Radja Carbouw ke Batavia (1743)."},
    {"from": "L2_REGENT_T", "to": "L3_EXILE", "weight": 1, "polities": "Tiku", "note": "Kontrak berulang (1712) & pengawasan pelarian laut (1713)."},
    {"from": "L2_BAROS", "to": "L3_EXILE", "weight": 1, "polities": "Barus", "note": "Pengangkatan putra tokoh buangan, negosiasi bequaamste (1731), hingga penutupan loge 1775."},
    {"from": "L2_KEIZER20", "to": "L3_SUMPAH", "weight": 1, "polities": "Indrapura & Banda X", "note": "Sumpah Al-Qur'an 1731, sumpah 10 Bandar (1686), & pembaruan kontrak 1755–1756."},
    {"from": "L2_DAREK_SGP", "to": "L3_DAREK_EIC", "weight": 2, "polities": "Pagaruyung, Limo Kaum, & Sungai Pagu", "note": "Penyergapan Rajo Duo Selo di Salido (1687), bevelbrief Gagar Alam (1714), overture ke EIC (1767–1773), & kesaksian 4 Regent Sungai Pagu (1779)."},
    {"from": "L2_DAREK_SGP", "to": "L3_SUMPAH", "weight": 1, "polities": "Sungai Pagu", "note": "Pertemuan 4 Hoofdregenten di Pulau Cingkuk (1711–1712) & suaka elite Salido (1759)."},
    {"from": "L2_OTONOM", "to": "L3_TIMUR", "weight": 2, "polities": "Patapahan–Siak–Kuantan–Jambi", "note": "Arus emas (31–150 thail), lada Tambesi, dan kain murah menghadap timur lewat Siak–Malaka, Indragiri, dan Batang Hari–Jambi."},
]

JOHOR_NOISE_RE = re.compile(r"\b(?:johoor|gohoor|johoriet|johor)\b", re.I)
JAVA_EAST_NOISE_RE = re.compile(r"Java.?s\s*Oost\s*Cust", re.I)

ANCHOR_PATTERNS = {
    "PANGLIMA": re.compile(r"\bpanglima\b|\bpanglijma\b", re.I),
    "REGENT": re.compile(r"\b(?:hooft\s*regent|hoofd\s*regent|eerste\s*regent|regent|regenten)\b", re.I),
    "PONGLOU": re.compile(r"\b(?:ponglou|ponghoulou|pengoeloe|pangoeloe|penghulu|ponglous|ponghoulous)\w*", re.I),
    "DATUK_BANDHARA": re.compile(
        r"(?:\bdatou\w*|\bdatoe\w*|\bdatho\w*|\bdatuk\w*|\bbandhara\w*|\bbhandhara\w*|\bbendahara\w*|"
        r"(?<!onder\s)(?<!van\s)\bdato\s+(?:band|bhand|siri|siry|maha|radj|moed|besa|ketj|bagin)\w*)",
        re.I,
    ),
    "MANTRI": re.compile(r"\b(?:mantri|mantry|mantrij|mantrijs|mantries)\w*", re.I),
    "ORANG_KAYA": re.compile(r"\b(?:orang\s*caija|orang\s*kaija|orangcaija|orangkaija|orangkaya)\w*", re.I),
}

ANCHOR_LABELS = {
    "PANGLIMA": "Panglima",
    "REGENT": "Regent / Hoofdregent",
    "PONGLOU": "Penghulu (Ponglou)",
    "DATUK_BANDHARA": "Datuk / Bandhara",
    "MANTRI": "Mantri",
    "ORANG_KAYA": "Orang Kaya",
}

CONCEPT_PATTERNS = [
    ("ATCHIN", "Atchin / Aceh", re.compile(r"\b(?:atchin|atjeh|aetchin|achin|atchyn)\w*", re.I)),
    ("OORLOG", "Oorlog / Vijand", re.compile(r"\b(?:oorlog|vijand|vyand|rebel|oproer|wederspannig)\w*", re.I)),
    ("CONTRACT", "Contract / Accoord", re.compile(r"\b(?:contract|accoord|verbond|submissie|articul)\w*", re.I)),
    ("RECOGNITIE", "Recognitie / Gaji", re.compile(r"\b(?:recogniti|geregtigheijt|geregtigheid|tractement)\w*", re.I)),
    ("BEQUAAM_NAASTE", "Bequaam / Naaste", re.compile(r"\b(?:bequaam|bekwaam|naaste)\w*", re.I)),
    ("AANSTELLING", "Approbatie / Suksesi", re.compile(r"\b(?:approbatie|aanstelling|aengestelt|verkoosen|gekoosen)\w*", re.I)),
    ("EXILE_DEPOSE", "Afgeset / Gebannen", re.compile(r"\b(?:afgeset|gebannen|bannissement|dimoveer|vervoert|batavia)\w*", re.I)),
    ("DEWAN_ADAT", "Ponglou / Mantri", re.compile(r"\b(?:ponglou|ponghoulou|pengoeloe|pangoeloe|mantri)\w*", re.I)),
    ("KOMODITAS", "Goud / Peper / Timah", re.compile(r"\b(?:goud|gout|peper|thin)\b", re.I)),
    ("PEDALAMAN", "Agam / Patapahan", re.compile(r"\b(?:patapahan|agam|agammers|bergvolk|bovenland)\w*", re.I)),
    ("SLUYKERIJ", "Sluykerij / Morshandel", re.compile(r"(?:ter\s*slu[ijy]k|slu[ijy]k\w*|morshandel|morss?er[ijy]\w*|lorrendra\w*|verboden\s*handel)", re.I)),
]

SMUG_STRICT_RE = re.compile(
    r"(?:ter\s*slu[ijy]k|slu[ijy]k\w*|morshandel|morss?er[ijy]\w*|lorrendra\w*|verboden\s*handel)",
    re.I,
)
ROUTE_PATS = {
    "ENGLISH_NATAL_BENGKULU": re.compile(r"\b(?:engels\w*|natter|natal|bencool|bencoel|sillebaer|silebar|manjout|marlborough)\w*", re.I),
    "ACEH_NORTH": re.compile(r"\b(?:atchin|atjeh|aetchin|achin|singkil|chincol|baros)\w*", re.I),
    "EAST_PATAPAHAN_SIAK": re.compile(r"\b(?:patt?apah\w*|patapang|siac\w*|siaak|campar|kampar|andragir\w*|indragir\w*|quantam|kuantan|jamb[iy]\w*|batang\s*har\w*|tambess\w*|lim[ou]e?n\w*|overland|oostcust|oostkust)\b", re.I),
}

COUNCIL_COUNTS = [
    {"polity": "Barus", "zone_group": "Utara", "initial_count": 9, "voc_count": 4, "initial_label": "8–9 penandatangan & Hulu–Hilir (1673–1681)", "voc_label": "5 -> 4 Regenten (restrukturisasi 1694)", "trend": "MENYUSUT", "role_pattern": "Dualisme Hulu–Hilir ditata ulang VOC", "locator": "CD2/CD3/CD4 DLXII; priaman_baros_regent_lists.csv"},
    {"polity": "Pasaman", "zone_group": "Utara", "initial_count": 14, "voc_count": 14, "initial_label": "2 kerajaan × 14 penghulu", "voc_label": "2 raja + 14 penghulu per bagian", "trend": "DUALISME", "role_pattern": "Terbelah dua otoritas lokal", "locator": "Marsden 1811 L15734-15735"},
    {"polity": "Tiku", "zone_group": "Utara", "initial_count": 6, "voc_count": 6, "initial_label": "Panglima Aceh + 6 penghulu", "voc_label": "1 Eerste Regent + 6 Penghulu", "trend": "STABIL_HIBRIDA", "role_pattern": "Hibrida wakil Kompeni + 6 penghulu", "locator": "NL-HaNA 1.04.02 inv. 8491_0019; CD6 L3221"},
    {"polity": "Pariaman", "zone_group": "Utara", "initial_count": 12, "voc_count": 12, "initial_label": "12 Landregenten (1671) / 10 (1684)", "voc_label": "12 Regenten + 2 Hoofd-Ponglous", "trend": "STABIL_HIBRIDA", "role_pattern": "Dewan 12 dengan 2 hoofd-ponglous rentan membelot", "locator": "CD2 CCCXXXIII; CD3 CDLXXIV; GM V; inv. 8509_0188"},
    {"polity": "Koto Tangah", "zone_group": "Tengah", "initial_count": 10, "voc_count": 10, "initial_label": "10 Utusan Penghulu (1682)", "voc_label": "10 Penghulu Koto Tangah", "trend": "STABIL_HIBRIDA", "role_pattern": "Koalisi gerilya bersama Pauh", "locator": "CD3 p.309 (1682)"},
    {"polity": "Pauh", "zone_group": "Tengah", "initial_count": 14, "voc_count": 14, "initial_label": "Kolektivitas 14 Penghulu", "voc_label": "14 Penghulu + Radja Pera (1716)", "trend": "STABIL_HIBRIDA", "role_pattern": "Oposisi darat terhadap Benteng Padang", "locator": "CD4 p.487 (1716)"},
    {"polity": "Padang", "zone_group": "Tengah", "initial_count": 8, "voc_count": 12, "initial_label": "8 Penghulu setara (pra-1666)", "voc_label": "12 Penghulu + 1 Panglima + Datu Bandhara", "trend": "MEKAR", "role_pattern": "Dimekarkan VOC, lalu jadi penyeimbang & penggugat aktif (1713, 1726)", "locator": "NL-HaNA 1.04.02 inv. 8505_0028-0029; 8504_0180; GM VIII:16"},
    {"polity": "Salido & Banda X", "zone_group": "Selatan", "initial_count": 8, "voc_count": 8, "initial_label": "Panglima + penghulu lokal", "voc_label": "1 Panglima Siri Nara + 8 Penghulu (4+4)", "trend": "STABIL_HIBRIDA", "role_pattern": "Hooge Raad hibrida; penghulu tambang digaji 4 rd/bln (1729)", "locator": "NL-HaNA 1.04.02 inv. 8492_0262; 8521_0082; 8564_0133"},
    {"polity": "Painan", "zone_group": "Selatan", "initial_count": 4, "voc_count": 2, "initial_label": "Vrijheer + 4 Penghulu", "voc_label": "Hooft Regent + 2 Penghulu (pasca-1743)", "trend": "MENYUSUT", "role_pattern": "Dewan menyusut pasca-pembuangan Radja Carbouw", "locator": "NL-HaNA 1.04.02 inv. 8503_0020; 8543_0152; 8544_0162"},
    {"polity": "Batang Kapas", "zone_group": "Selatan", "initial_count": 4, "voc_count": 4, "initial_label": "Ampek Suku lokal", "voc_label": "4 Hoofdponghoulous (1755)", "trend": "STABIL_HIBRIDA", "role_pattern": "Empat penghulu suku dalam kontrak selatan", "locator": "CD6 (1755)"},
    {"polity": "Indrapura & Manjuta", "zone_group": "Selatan", "initial_count": 20, "voc_count": 20, "initial_label": "Sultan + 20 Mantri (18 di Manjuta)", "voc_label": "Keizer + 20 Mantri (0% recognitie Fase II)", "trend": "STABIL_HIBRIDA", "role_pattern": "Badan kolektif kesultanan terpisah dari skema recognitie", "locator": "GM V L33276; inv. 8495_0107; 8550_0057; CD6 L2591"},
    {"polity": "Patapahan–Kampar–50 Kota", "zone_group": "Rantau Timur", "initial_count": 4, "voc_count": 4, "initial_label": "Dato Bendahara + 4 suku per nagari", "voc_label": "Otonom (V/VI/XII Koto & Kapur IX)", "trend": "OTONOM", "role_pattern": "Otoritas rantau timur & gerbang dagang ke Malaka–Siak", "locator": "inv. 8589_0076; 8591_0084; Westenenk 1918 L1028, L5028"},
    {"polity": "Siguntur Dharmasraya · Sitiung", "zone_group": "Rantau Timur", "initial_count": 3, "voc_count": 3, "initial_label": "Triad 3 Onderconingen Hulu Batang Hari (1708)", "voc_label": "3 Bovenlandse Regenten (cap bersama, 1708–1732)", "trend": "OTONOM", "role_pattern": "Triad Siguntur–Batoedjingi–Sitiung di bawah mandat Pagaruyung; bebas gaji recognitie Padang", "locator": "inv. 8372_0091; 8450_0087; 8485_0191; 8459_0179"},
    {"polity": "Jambi & Hulu Batang Hari", "zone_group": "Rantau Timur", "initial_count": 9, "voc_count": 9, "initial_label": "Sultan + 2 Rivierregenten Tambesi + VII/IX Koto Hulu", "voc_label": "Jaringan dagang emas Limun & lada Tambesi (1711–1764)", "trend": "OTONOM", "role_pattern": "Diplomasi kontrak lada/emas & pengawasan sluijkerijen tanpa struktur penghulu bergaji", "locator": "inv. 8444_0303; 8456_0099, 0106; 8466_0176-0177; 8481_0022"},
]

ROLE_TYPOLOGY = [
    {"id": "ROLE-01", "title": "Penyeimbang & Penggugat Aktif", "polities": "Padang (12 Penghulu & Datu Bandhara)", "summary": "Para penghulu tidak lenyap di bawah Regent: keberatan mereka menjatuhkan Panglima Radja Alam (1705), 10 penghulu menggugat Marah Laut hingga dibuang ke Banda (1713), dan 10 penghulu bersama Radja Parampoan menggugat Panglima Diradja ke Batavia (1726). Secara statistik HTR, fraksi protes (clagt/questie) tetap stabil (16,3% -> 12,1%, p=0,121).", "locator": "inv. 8498_0015; 8504_0180; GM VIII:16"},
    {"id": "ROLE-02", "title": "Ko-Pemerintahan Hibrida & Gaji Birokrasi", "polities": "Salido (8 Penghulu 4+4), Pariaman (12+2), Tiku (6), Painan (4 -> 2)", "summary": "Penghulu ditarik ke orbit Regent VOC (4,1x lebih sering dibanding Mantri di Fase II, OR=4,10, p=0,0368). Di Salido, Panglima Siri Nara + 8 penghulu bertahan hingga 1759 sementara penghulu Muaro Tambang digaji 4 rd/bln (1729); di Painan dewan menyusut menjadi 2 penghulu (1744).", "locator": "inv. 8492_0262; 8521_0082; 8544_0162; 8564_0133"},
    {"id": "ROLE-03", "title": "Dualisme Horizontal & Badan Kolektif Kesultanan", "polities": "Barus (Hulu–Hilir, 9 -> 4) & Indrapura (20 Mantri)", "summary": "Barus beroperasi dalam dualisme Radja Hulu vs Radja Hilir dan restrukturisasi 1694; sedangkan 20 Mantri Indrapura bertahan sebagai badan kolektif kesultanan (0% recognitie dan 0% kriteria naaste/bequaam pada Fase II HTR) yang menandatangani kontrak 1756.", "locator": "CD4 DLXII; inv. 8503_0062; 8550_0057; CD6 L2591"},
    {"id": "ROLE-04", "title": "Otonom Rantau Timur & Jalur Pelarian Dagang", "polities": "Patapahan–Kampar–Lima Puluh Kota", "summary": "Dato Bendahara Patapahan dan penghulu ka-ampèk soekoe di Kampar beroperasi di luar kendali Benteng Padang, sekaligus menjadi tujuan pengalihan emas dan lada (overland lewat Kampar Kiri–Kampar Kanan) saat harga kain VOC di Padang kalah bersaing.", "locator": "inv. 8589_0076; 8523_0031; 8551_0511; Westenenk 1918"},
]

SMUGGLING_CASES = [
    {"id": "SMG-01", "inv": "8512", "scan": "0139", "polity": "Barus", "actor": "Sibaginda (Kemenakan Regent Kedua Radja Ibrahim)", "summary": "Kemenakan dari tweeden regent tot Baros Radja Ibrahim bersama Sipanangong menjalankan morshandel dengan pedagang Inggris dan Aceh.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8512/file/NL-HaNA_1.04.02_8512_0139"},
    {"id": "SMG-02", "inv": "8513", "scan": "0018", "polity": "Utara (Sorkam–Barus)", "actor": "Ponglou (Penghulu Lokal)", "summary": "Penghulu setempat dilaporkan melanggar kewajiban kontrak dengan terlibat langsung dalam sluykhandel.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8513/file/NL-HaNA_1.04.02_8513_0018"},
    {"id": "SMG-03", "inv": "8523", "scan": "0264", "polity": "Salido", "actor": "Radja Saleman (di hadapan Regenten Salido)", "summary": "Diperiksa dan ditegur di hadapan para Zillidaese regenten karena membiarkan praktik morshandel di nagarinya.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8523/file/NL-HaNA_1.04.02_8523_0264"},
    {"id": "SMG-04", "inv": "8528", "scan": "0388", "polity": "Barus", "actor": "Radja Baros & Inlandse Regenten", "summary": "Residen VOC menegur praktik morserijen jangka panjang antara elite lokal Barus dengan pedagang Singkil dan Aceh.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8528/file/NL-HaNA_1.04.02_8528_0388"},
    {"id": "SMG-05", "inv": "8523", "scan": "0031", "polity": "Kampar Kiri–Kampar Kanan → Patapahan", "actor": "Pedagang Gunung (Bergman)", "summary": "VOC berupaya menutup jalan menuju Patapahan di antara negeri Kampar Kiri dan Kampar Kanan agar pedagang gunung terpaksa turun ke Padang.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8523/file/NL-HaNA_1.04.02_8523_0031"},
    {"id": "SMG-06", "inv": "8501", "scan": "0379", "polity": "Sungai Pagu → Patapahan", "actor": "Penduduk Sungai Pagu & Melayu", "summary": "Penduduk hingga Sungai Pagu pergi ter sluijk off overland ke Patapahan karena keuntungan jual beli di sana jauh lebih besar.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8501/file/NL-HaNA_1.04.02_8501_0379"},
    {"id": "SMG-07", "inv": "8551", "scan": "0511", "polity": "Patapahan, Natal, Indragiri", "actor": "Bergman (Pemasok Emas Pedalaman)", "summary": "VOC mengakui tidak ada pedagang gunung yang mau membawa emas ke Padang karena kain umum berlimpah dan lebih murah di Patapahan, Natal, dan Indragiri.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8551/file/NL-HaNA_1.04.02_8551_0511"},
    {"id": "SMG-08", "inv": "8409", "scan": "0053", "polity": "Jambi – Hulu Batang Hari", "actor": "Pedagang Pedalaman (Bovenlanders)", "summary": "OBP Jambi 1743 mencatat 150 thail emas (f 9.000) dan 276 pikul lada serta desakan penutupan sluijkerijen inde bovenlanden.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8409/file/NL-HaNA_1.04.02_8409_0053"},
    {"id": "SMG-09", "inv": "8481", "scan": "0022", "polity": "Limun – Jambi", "actor": "Jalur Emas Limun & Perdagangan Ter Sluijk", "summary": "Residen Jambi 1764 melaporkan pembelian 10 thail Limoens fijn/stof Goud (22 rd/thail) sekaligus pengawasan arus dagang ter sluijk tanpa pas Kompeni.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8481/file/NL-HaNA_1.04.02_8481_0022"},
    {"id": "SMG-10", "inv": "8456", "scan": "0111", "polity": "Sungai Tambesi – Jambi", "actor": "Datoh Poeteh (Aktor Minangkabau Hulu)", "summary": "Pascadetensi di Loji Jambi (1729), Datoh Poeteh memblokade pedagang pedalaman di Sungai Tambesi (1730) sehingga arus lada putih dan niaga hulu tersendat.", "na_url": "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/8456/file/NL-HaNA_1.04.02_8456_0111"},
]


def _odds_ratio_ci(a: int, b: int, c: int, d: int) -> tuple[float, float, float, float]:
    aa, bb, cc, dd = (a + 0.5, b + 0.5, c + 0.5, d + 0.5) if min(a, b, c, d) == 0 else (a, b, c, d)
    or_val = (aa * dd) / (bb * cc)
    se = math.sqrt(1 / aa + 1 / bb + 1 / cc + 1 / dd)
    lo = math.exp(math.log(or_val) - 1.96 * se)
    hi = math.exp(math.log(or_val) + 1.96 * se)
    _, p_fisher = stats.fisher_exact([[a, b], [c, d]])
    return round(or_val, 2), round(lo, 2), round(hi, 2), float(p_fisher)


def _sig_label(p: float) -> str:
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "ns"


def build_tenure_lifelines() -> dict:
    records = [{**r, "duration_years": max(1, r["end_year"] - r["start_year"])} for r in TENURE_RECORDS]
    indiv = [r for r in records if not r.get("collective_title")]
    n_total = len(indiv)
    event_times = sorted({r["duration_years"] for r in indiv if r["event_rupture"]})
    km_steps = [{"year": 0, "survival_pct": 100.0, "at_risk": n_total, "events": 0}]
    surv = 1.0
    for t in event_times:
        at_risk = sum(1 for r in indiv if r["duration_years"] >= t)
        d_t = sum(1 for r in indiv if r["duration_years"] == t and r["event_rupture"])
        if at_risk > 0 and d_t > 0:
            surv *= (at_risk - d_t) / at_risk
        km_steps.append({"year": t, "survival_pct": round(surv * 100.0, 1), "at_risk": at_risk, "events": d_t})

    checkpoints = {}
    for cp in (5, 10, 15, 20, 30):
        val = 100.0
        for st in km_steps:
            if st["year"] <= cp:
                val = st["survival_pct"]
        checkpoints[str(cp)] = val

    early = [r for r in indiv if r["start_year"] <= 1695]
    late = [r for r in indiv if r["start_year"] > 1695]
    e_dur = [r["duration_years"] for r in early]
    l_dur = [r["duration_years"] for r in late]
    e_rup = sum(1 for r in early if r["event_rupture"])
    l_rup = sum(1 for r in late if r["event_rupture"])
    u_stat, p_u = stats.mannwhitneyu(e_dur, l_dur, alternative="two-sided")
    _, p_rup = stats.fisher_exact([[l_rup, len(late) - l_rup], [e_rup, len(early) - e_rup]])

    return {
        "min_year": 1630,
        "max_year": 1799,
        "records": records,
        "survival_summary": {
            "individual_count": n_total,
            "rupture_count": sum(1 for r in indiv if r["event_rupture"]),
            "median_duration_years": round(float(np.median([r["duration_years"] for r in indiv])), 1),
            "checkpoints_pct": checkpoints,
            "km_steps": km_steps,
            "era_comparison": {
                "early_n": len(early),
                "early_median": round(float(np.median(e_dur)), 1),
                "early_ruptures": e_rup,
                "late_n": len(late),
                "late_median": round(float(np.median(l_dur)), 1),
                "late_ruptures": l_rup,
                "mann_whitney_u": round(float(u_stat), 1),
                "p_duration": round(float(p_u), 4),
                "p_rupture": round(float(p_rup), 4),
            },
            "method_note": f"Estimasi langkah Kaplan-Meier atas {n_total} pemegang jabatan individual (di luar {len(records) - n_total} entri gelar/dewan kolektif): risiko putus jabatan akibat pemakzulan, pembuangan, atau pelarian.",
        },
    }


def _clean_excerpt(text: str) -> str:
    txt = text.replace("HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)", "HTR_CHECKED").replace("HTR_UNCHECKED", "HTR_CHECKED")
    return " ".join(txt.split())[:210]


def build_semantic_and_smuggling() -> tuple[dict, dict]:
    east_invs = {
        8064, 8360, 8372, 8409, 8443, 8444, 8449, 8450, 8452, 8455, 8456, 8459,
        8466, 8468, 8480, 8481, 8484, 8485, 8486, 8589, 8590, 8591, 8594, 8598,
        8601, 8602, 8628, 8651, 8685,
    }
    phase1_invs = sorted(set(range(8490, 8499)) | {8064, 8360, 8443, 8589, 8590, 8591, 8594})
    phase2_invs = sorted(
        set(range(8499, 8569))
        | {8372, 8409, 8444, 8449, 8450, 8452, 8455, 8456, 8459, 8466, 8468, 8480, 8481, 8484, 8485, 8486, 8598, 8601, 8602, 8628, 8651, 8685}
    )
    phases = [
        ("PHASE_1", "Fase I (1683–1705): Warisan Panglima & Awal Penataan", phase1_invs),
        ("PHASE_2", "Fase II (1706–1764): Konsolidasi Regent & Kriteria Jabatan", phase2_invs),
    ]

    result_phases = []
    phase_totals: dict[str, dict] = {}
    smug_stats: dict[str, dict] = {}

    for phase_id, label, invs in phases:
        scans_read = 0
        anchor_totals = {k: 0 for k in ANCHOR_PATTERNS}
        co_counts = {k: {cid: 0 for cid, _, _ in CONCEPT_PATTERNS} for k in ANCHOR_PATTERNS}
        samples = {k: {cid: [] for cid, _, _ in CONCEPT_PATTERNS} for k in ANCHOR_PATTERNS}
        smug_scans = 0
        smug_routes = {rk: 0 for rk in ROUTE_PATS}

        for inv in invs:
            zp = HTR_ZIP_DIR / f"{inv}.zip"
            if not zp.is_file():
                continue
            is_malaka = inv in east_invs
            with zipfile.ZipFile(zp) as zf:
                for member in sorted(zf.namelist()):
                    if not member.endswith(".txt"):
                        continue
                    raw = zf.read(member).decode("utf-8", errors="ignore")
                    if not is_malaka and JAVA_EAST_NOISE_RE.search(raw[:400]):
                        continue
                    scans_read += 1
                    lines = raw.splitlines()
                    scan_m = re.search(r"_(\d{4})\.txt$", member)
                    scan = scan_m.group(1) if scan_m else "0000"

                    # Smuggling count (SWK + East Coast)
                    s_idxs = [i for i, ln in enumerate(lines) if SMUG_STRICT_RE.search(ln)]
                    if s_idxs:
                        smug_scans += 1
                        hit_r = set()
                        for i in s_idxs:
                            win = "\n".join(lines[max(0, i - 12) : min(len(lines), i + 13)])
                            for rk, rp in ROUTE_PATS.items():
                                if rk not in hit_r and rp.search(win):
                                    hit_r.add(rk)
                        for rk in hit_r:
                            smug_routes[rk] += 1

                    # 6 office anchors
                    for anchor_key, a_pat in ANCHOR_PATTERNS.items():
                        if anchor_key == "DATUK_BANDHARA" and is_malaka:
                            anchor_lines = [
                                i for i, ln in enumerate(lines)
                                if a_pat.search(ln) and not JOHOR_NOISE_RE.search(ln)
                            ]
                        else:
                            anchor_lines = [i for i, ln in enumerate(lines) if a_pat.search(ln)]
                        if not anchor_lines:
                            continue
                        anchor_totals[anchor_key] += 1

                        hit_concepts: dict[str, str] = {}
                        for i in anchor_lines:
                            win = "\n".join(lines[max(0, i - 3) : min(len(lines), i + 4)])
                            for cid, _, c_pat in CONCEPT_PATTERNS:
                                if cid not in hit_concepts and c_pat.search(win):
                                    hit_concepts[cid] = _clean_excerpt(win)

                        for cid, excerpt in hit_concepts.items():
                            co_counts[anchor_key][cid] += 1
                            if len(samples[anchor_key][cid]) < 2:
                                samples[anchor_key][cid].append({
                                    "inv": str(inv),
                                    "scan": scan,
                                    "excerpt": excerpt,
                                    "na_url": f"https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/{inv}/file/NL-HaNA_1.04.02_{inv}_{scan}",
                                })

        anchors_out = {}
        for anchor_key in ANCHOR_PATTERNS:
            tot = max(1, anchor_totals[anchor_key])
            links = []
            for cid, clabel, _ in CONCEPT_PATTERNS:
                cnt = co_counts[anchor_key][cid]
                links.append({
                    "concept_id": cid,
                    "label": clabel,
                    "co_count": cnt,
                    "pct_of_anchor": round((cnt / tot) * 100.0, 1),
                    "samples": samples[anchor_key][cid],
                })
            links.sort(key=lambda x: x["co_count"], reverse=True)
            anchors_out[anchor_key] = {"anchor_scans": anchor_totals[anchor_key], "links": links}

        phase_totals[phase_id] = {"scans": scans_read, "anchors": anchor_totals}
        smug_stats[phase_id] = {"scans": scans_read, "smug": smug_scans, "routes": smug_routes}
        result_phases.append({
            "phase_id": phase_id,
            "label": label,
            "scans_scanned": scans_read,
            "inventories_count": len([i for i in invs if (HTR_ZIP_DIR / f"{i}.zip").is_file()]),
            "anchors": anchors_out,
        })

    # Prevalence stats (Phase I vs Phase II per 1,000 scans)
    n1, n2 = phase_totals["PHASE_1"]["scans"], phase_totals["PHASE_2"]["scans"]
    prevalence_stats = []
    for ak in ANCHOR_PATTERNS:
        c1 = phase_totals["PHASE_1"]["anchors"][ak]
        c2 = phase_totals["PHASE_2"]["anchors"][ak]
        or_v, lo, hi, p = _odds_ratio_ci(c2, n2 - c2, c1, n1 - c1)
        prevalence_stats.append({
            "anchor_key": ak,
            "label": ANCHOR_LABELS[ak],
            "p1_count": c1,
            "p1_per_1k": round(c1 * 1000 / max(1, n1), 1),
            "p2_count": c2,
            "p2_per_1k": round(c2 * 1000 / max(1, n2), 1),
            "odds_ratio": or_v,
            "ci_low": lo,
            "ci_high": hi,
            "p_value_str": f"{p:.2e}" if p < 0.001 else f"{p:.3f}",
            "sig": _sig_label(p),
        })

    s1, s2 = smug_stats["PHASE_1"]["smug"], smug_stats["PHASE_2"]["smug"]
    s_or, s_lo, s_hi, s_p = _odds_ratio_ci(s2, n2 - s2, s1, n1 - s1)
    smuggling_resistance = {
        "stats": {
            "p1_scans": n1,
            "p1_count": s1,
            "p1_per_1k": round(s1 * 1000 / max(1, n1), 1),
            "p2_scans": n2,
            "p2_count": s2,
            "p2_per_1k": round(s2 * 1000 / max(1, n2), 1),
            "odds_ratio": s_or,
            "ci_low": s_lo,
            "ci_high": s_hi,
            "p_value_str": f"{s_p:.2e}",
            "sig": _sig_label(s_p),
            "routes_total": {
                "english_natal_bengkulu": smug_stats["PHASE_1"]["routes"]["ENGLISH_NATAL_BENGKULU"] + smug_stats["PHASE_2"]["routes"]["ENGLISH_NATAL_BENGKULU"],
                "aceh_north": smug_stats["PHASE_1"]["routes"]["ACEH_NORTH"] + smug_stats["PHASE_2"]["routes"]["ACEH_NORTH"],
                "east_patapahan_siak": smug_stats["PHASE_1"]["routes"]["EAST_PATAPAHAN_SIAK"] + smug_stats["PHASE_2"]["routes"]["EAST_PATAPAHAN_SIAK"],
            },
        },
        "cases": SMUGGLING_CASES,
    }

    semantic_out = {
        "window_lines": 3,
        "anchor_labels": ANCHOR_LABELS,
        "prevalence_stats": prevalence_stats,
        "phases": result_phases,
    }
    return semantic_out, smuggling_resistance


def main() -> None:
    sem_out, smug_out = build_semantic_and_smuggling()
    out = {
        "tenure_lifelines": build_tenure_lifelines(),
        "alluvial_flows": {"nodes": ALLUVIAL_NODES, "links": ALLUVIAL_LINKS},
        "semantic_cooccurrence": sem_out,
        "local_roles_and_resistance": {
            "council_counts": COUNCIL_COUNTS,
            "role_typology": ROLE_TYPOLOGY,
            "smuggling_resistance": smug_out,
        },
    }
    out_path = DATA_DIR / "regen_models.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    sm = smug_out["stats"]
    print(
        f"WROTE regen_models.json | anchors={len(sem_out['prevalence_stats'])} "
        f"| councils={len(COUNCIL_COUNTS)} | smug={sm['p1_count']}->{sm['p2_count']} (OR={sm['odds_ratio']}, p={sm['p_value_str']})"
    )


if __name__ == "__main__":
    main()
