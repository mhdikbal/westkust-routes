"""Paket C — Lapisan Pembanding Tambo / Adat (Rajo Tigo Selo, Basa Ampek Balai, Sapiah Balahan / Kuduang Karatan).

Dipisahkan secara ketat dari korpus arsip VOC sezaman (`KORPUS_CETAK` dan `HTR_UNCHECKED`) agar:
1. Pengguna dapat menyalakan/mematikan lapisan `Tambo / Adat` di atas Peta Sumatera 3D untuk
   membandingkan wacana kelembagaan tradisi/historiografi terhadap jejaring nyata arsip abad XVII-XVIII.
2. Tidak pernah mencampur klaim tambo/tambo-kolonial ke dalam simpul `holders` maupun `kin_edges` arsip VOC.
"""
from __future__ import annotations

from typing import Any


def build_tambo_adat_layer(seed: dict[str, Any]) -> dict[str, Any]:
    """Bangun muatan deterministik `tambo_adat_layer` untuk Peta Sumatera 3D dan Panel Pagaruyung."""
    seats_by_id = {s["seat_id"]: s for s in seed.get("seats", [])}

    # 1. Lembaga Inti Darek menurut Tambo / Tradisi & perbandingan langsung terhadap arsip VOC 1671-1754
    institutions: list[dict[str, Any]] = [
        {
            "id": "TAMBO:RAJO_ALAM_PAGARUYUNG",
            "group": "RAJO_TIGO_SELO",
            "label": "Raja Alam (Pagaruyung)",
            "role": "Rajo Tigo Selo — pemerintahan umum & hubungan rantau",
            "lat": -0.471,
            "lon": 100.621,
            "region_id": "DAREK_INTI",
            "epistemic_layer": "TAMBO_DAN_ARSIP",
            "tambo_note": "Dalam tradisi Rajo Tigo Selo & Wikipedia/historiografi modern: pucuk pemerintahan umum Pagaruyung.",
            "voc_contrast": "Arsip VOC mencatat 'Soltan Pagaroyongh' (DR1640-1641), 'Sulthan Achmet Chia' (1667-1674), 'Sulthan Indrama/Inderma' (1683-1722), 'Sulthan Gagar Alam' (1713-1715), serta memori '3 Rijken: Suruaso, Pagaruyung, Sungai Tarap' (NA 8555_0141, 1752).",
            "sources": ["DR1640-1641", "CD2 CCCXVI (1667)", "GM VII (1713-1715)", "NA 8555_0141 (1752 HTR)", "Drakard 1999", "Gallop"],
        },
        {
            "id": "TAMBO:RAJO_ADAT_BUO",
            "group": "RAJO_TIGO_SELO",
            "label": "Raja Adat (Buo)",
            "role": "Rajo Tigo Selo — pemutus perkara adat (tercatat pada OBP Jambi 1740)",
            "lat": -0.472,
            "lon": 100.785,
            "region_id": "DAREK_TIMUR_SIJUNJUNG",
            "epistemic_layer": "TAMBO_DAN_ARSIP",
            "tambo_note": "Dalam skema Rajo Tigo Selo (tambo & catatan abad ke-19): kedudukan Raja Adat di Buo.",
            "voc_contrast": "Absen di OBP Padang 1660-1760, tetapi DITEMUKAN di OBP Jambi 2 Feb 1740 (NA 8466_0177 HTR): Dato Melokang menerangkan bahwa kerajaan Minangkabau terdiri dari 3 vorstendommen — 'paggerCoejong, sompoe, en boeo' (44 tahun sebelum Marsden 1784!), kontras dengan OBP Padang 1752 yang mencatat poros barat (Suruaso–Pagaruyung–Sungai Tarap).",
            "sources": ["NA 8466_0177 (OBP Jambi 1740 HTR_UNCHECKED)", "NA 8555_0141 (kontras OBP Padang 1752)", "Marsden 1784", "Tambo / Literatur Adat"],
        },
        {
            "id": "TAMBO:RAJO_IBADAT_SUMPUR_KUDUS",
            "group": "RAJO_TIGO_SELO",
            "label": "Raja Ibadat (Sumpur Kudus)",
            "role": "Rajo Tigo Selo — otoritas syariat & poros timur (tercatat pada OBP Jambi 1740)",
            "lat": -0.535,
            "lon": 100.935,
            "region_id": "DAREK_TIMUR_SIJUNJUNG",
            "epistemic_layer": "TAMBO_DAN_ARSIP",
            "tambo_note": "Dalam skema Rajo Tigo Selo (tambo & catatan abad ke-19): kedudukan Raja Ibadat di Sumpur Kudus.",
            "voc_contrast": "Sunyi di OBP Padang, namun DITEMUKAN di OBP Jambi Jan-Feb 1740 (NA 8466_0176-0177 HTR): 'Jan dipertuan beginde duljawal' berkunjung langsung ke Loji VOC Jambi sebagai penguasa kedua dari 3 vorstendommen ('paggerCoejong, sompoe, en boeo'). Di sisi barat (1683, NA 8589_0139), VOC Padang justru menyapa Sultan Inderma di Suruaso sebagai 'den priesterlijcken coning'.",
            "sources": ["NA 8466_0176-0177 (OBP Jambi 1740 HTR_UNCHECKED)", "NA 8589_0139 (kontras OBP Padang 1683)", "Tambo / Literatur Adat"],
        },
        {
            "id": "TAMBO:BAB_BANDAHARO_SUNGAI_TARAP",
            "group": "BASA_AMPEK_BALAI",
            "label": "Bandaharo / Titah (Sungai Tarap)",
            "role": "Basa Ampek Balai — Pamuncak Koto Piliang / Panitahan",
            "lat": -0.431,
            "lon": 100.562,
            "region_id": "DAREK_INTI",
            "epistemic_layer": "TAMBO_DAN_ARSIP",
            "tambo_note": "Kedudukan pertama Basa Ampek Balai menurut Westenenk (1918) dengan lingkup rantau Bayang & Banda Sapuluah.",
            "voc_contrast": "Kuat terverifikasi arsip VOC: '4 hoofdbandhares' (GM IV 1675), 'Datou Bandhara Poutij in Songij Trap' (NA 8589_0139 1683 HTR), 'Mang Poeti' (NA 8504_0349 1713 HTR), 'Radja Bandhare' (GM VII 1714), dan 'Dato Bandhara Puthij' (NA 8556_0243 1754 HTR).",
            "sources": ["Westenenk 1918", "GM IV hlm. 66 (1675)", "GM VII hlm. 103 (1714)", "NA 8589_0139 / 8504_0349 / 8556_0243 (HTR)"],
            "seed_seat_id": "SEAT:BAB:BANDAHARO_TITAH" if "SEAT:BAB:BANDAHARO_TITAH" in seats_by_id else None,
        },
        {
            "id": "TAMBO:BAB_INDOMO_SURUASO",
            "group": "BASA_AMPEK_BALAI",
            "label": "Indomo (Suruaso)",
            "role": "Basa Ampek Balai — pemelihara adat & jalur Padang–Pariaman",
            "lat": -0.503,
            "lon": 100.625,
            "region_id": "DAREK_INTI",
            "epistemic_layer": "TAMBO_DAN_ARSIP",
            "tambo_note": "Anggota Basa Ampek Balai di Suruaso dengan lingkup rantau Padang–Pariaman (Westenenk; GM V hlm. 228).",
            "voc_contrast": "Suruaso merupakan pusat istana paling aktif bersurat ke VOC Padang (1680-1752: Sultan Inderma, Radja Suruaso, Putri Jamilan, Radja Pasisir yang menikahi putri Panglima Padang 1718).",
            "sources": ["Westenenk 1918", "DR1680", "GM V hlm. 228", "GM VII (1713-1721)"],
            "seed_seat_id": "SEAT:BAB:INDOMO" if "SEAT:BAB:INDOMO" in seats_by_id else None,
        },
        {
            "id": "TAMBO:BAB_KALI_PADANG_GANTING",
            "group": "BASA_AMPEK_BALAI",
            "label": "Tuan Kadi (Padang Ganting)",
            "role": "Basa Ampek Balai — pelita hukum ('t ligt van jang de pertuan)",
            "lat": -0.562,
            "lon": 100.688,
            "region_id": "DAREK_INTI",
            "epistemic_layer": "TAMBO_DAN_ARSIP",
            "tambo_note": "Anggota Basa Ampek Balai bidang hukum/agama di Padang Ganting (Westenenk 1918).",
            "voc_contrast": "Tercatat langsung pada surat 26 Jul 1702 (NA 8368_0448-0449 HTR): 'Touan Kali Machamedsa' menyatakan Yang Dipertuan tidak mengadili tanpa pelitanya ('t ligt van jang de pertuan) dan merumuskan kesetaraan kuasa darat-pantai (een gelijck gesag).",
            "sources": ["Westenenk 1918", "NA 8368_0448-0449 (1702 HTR)", "NA 8507_0125 (1718 HTR)"],
            "seed_seat_id": "SEAT:BAB:KALI" if "SEAT:BAB:KALI" in seats_by_id else None,
        },
        {
            "id": "TAMBO:BAB_MAKHUDUM_SUMANIK",
            "group": "BASA_AMPEK_BALAI",
            "label": "Makhudum (Sumanik)",
            "role": "Basa Ampek Balai — penghubung rantau & tamu luar",
            "lat": -0.422,
            "lon": 100.648,
            "region_id": "DAREK_INTI",
            "epistemic_layer": "TAMBO_ADAT",
            "tambo_note": "Anggota Basa Ampek Balai di Sumanik (Westenenk 1918).",
            "voc_contrast": "Toponim 'soemanik' muncul sekali dalam daftar laras Koto Piliang pada memorandum adat VOC Jan 1716 (NA 8505_0025 HTR), namun jabatan/gelar 'Makhudum Sumanik' sendiri mencatat 0 hit di seluruh 1.055.539 halaman VOC (1681-1780).",
            "sources": ["Westenenk 1918", "NA 8505_0025 (1716 HTR_UNCHECKED)", "Audit penuh 2.012 ZIP HTR"],
            "seed_seat_id": "SEAT:BAB:MACHOEDOEM" if "SEAT:BAB:MACHOEDOEM" in seats_by_id else None,
        },
        {
            "id": "TAMBO:KERAJAAN_JAMBU_LIPO",
            "group": "SAPIAH_BALAHAN_TIMUR",
            "label": "Kerajaan Jambu Lipo (Lubuk Tarok · Sijunjung)",
            "role": "Sapiah Balahan Pagaruyung di poros timur (keheningan arsip VOC 1681-1780)",
            "lat": -0.715,
            "lon": 100.995,
            "region_id": "DAREK_TIMUR_SIJUNJUNG",
            "epistemic_layer": "TAMBO_ADAT",
            "tambo_note": "Kerajaan tradisi di Lubuk Tarok (Sijunjung) dengan struktur cermin Rajo Tigo Selo & Ampang Limo Rajo; termuat dalam Kitab Salasilah Rajo-Rajo di Minangkabau (KSRRM) dan tradisi Rajo Manjalang Rantau.",
            "voc_contrast": "Keheningan arsip terukur: 0 hit di seluruh 1.055.539 halaman VOC (2.012 ZIP 1681-1780, termasuk OBP Padang, Jambi, Palembang, Malaka), padahal tetangganya di poros timur (Padang Sibusuk 1712/1716, Sumpur Kudus–Buo 1740, Siguntur Dharmasraya–Sitiung 1708-1723) tercatat di VOC. Pagar anti-konflasi: sebutan 'Manicabers'/'bovenlanders' di arsip VOC Jambi (mis. NA 8480_0022) merujuk pada migran/utusan pedalaman koridor Batang Hari–Jambi dan TIDAK boleh diasumsikan sebagai bagian dari Jambu Lipo.",
            "sources": ["KSRRM (Guguak/BRIN)", "Gallop 2014", "Audit penuh 2.012 ZIP HTR (0 hit)"],
        },
        {
            "id": "TAMBO:BAB_TUAN_GADANG_BATIPUAH",
            "group": "BASA_AMPEK_BALAI",
            "label": "Tuan Gadang (Batipuah)",
            "role": "Harimau Campo Koto Piliang — panglima & penjaga gerbang Darek",
            "lat": -0.501,
            "lon": 100.461,
            "region_id": "AGAM_BATIPUAH",
            "epistemic_layer": "TAMBO_DAN_ARSIP",
            "tambo_note": "Panglima/penjaga gerbang Luhak Tanah Datar di Batipuah (Westenenk 1918).",
            "voc_contrast": "Tercatat sangat aktif di arsip VOC 1680-1713: menolak Kaisar baru Suruaso 1680 (DR1680), turun bersama Sungai Tarap 1683 (GM IV), 4 hoofdregenten Batipuh (1686-1713), dan pernyataan piagam Groenewegen (NA 8504_0146, 1713 HTR).",
            "sources": ["Westenenk 1918", "DR1680", "GM IV (1683)", "NA 8504_0146 (1713 HTR)"],
            "seed_seat_id": "SEAT:BAB:TOEAN_GADANG" if "SEAT:BAB:TOEAN_GADANG" in seats_by_id else None,
        },
    ]

    # 2. Jejaring Doktrin Sapiah Balahan, Kuduang Karatan, & Rantau Pengaruh (wacana tambo vs uji silang VOC)
    doctrine_links: list[dict[str, Any]] = [
        {
            "id": "TD:PAGARUYUNG_INDRAPURA",
            "from_region": "DAREK_INTI",
            "to_region": "INDRAPURA_SELATAN",
            "doctrine": "SAPIAH_BALAHAN_DISENGKETAKAN",
            "label": "Sapiah Balahan (Disengketakan Tambo Inderapura)",
            "status_badge": "DISENGKETAKAN",
            "tambo_claim": "Historiografi kolonial (Francis 1839, Netscher 1850) menjuluki Indrapura 'Ujung Pagar Ruyung'; namun Tambo Inderapura (L6462-6510) justru membalik narasi 'sapih balahan' dan sisipan hlm. 139 menolak tunduk kepada 'Tuan Sayyidina'.",
            "voc_evidence": "Arsip VOC 1663-1716 memperlihatkan otonomi transaksional: Indrapura mengaktifkan simbol Pagaruyung saat terdesak (1687, 1713), tetapi menyerahkan surat perang Pagaruyung kepada sersan VOC di Air Haji (1705) dan memakai adat sepusako (bukan adat sako Darek).",
            "sources": ["Tambo Inderapura L4546-4555, L6462-6510, L8550-8576", "NA 8492_0194 (1687)", "NA 8498_0114 (1705)", "NA 8504_0166 (1713)"],
        },
        {
            "id": "TD:PAGARUYUNG_SUNGAI_PAGU",
            "from_region": "DAREK_INTI",
            "to_region": "SUNGAI_PAGU_KERINCI",
            "doctrine": "SAPIAH_BALAHAN_SERAMBI",
            "label": "Serambi Pagaruyung & Jalur Migrasi Kubuang XIII → Sungai Pagu",
            "status_badge": "KORELASI_ADAT_ARSIP",
            "tambo_claim": "Darwis Thaib (1965 hlm. 116-118) menyebut Sungai Pagu sebagai 'serambi keradjaan Pagarujung' dari jalur Solok/Kubuang XIII, sekaligus hulu migrasi ke Banda Sapuluah dan Salido.",
            "voc_evidence": "Selaras dengan DR1673 L8420-8438 (asal kaum Mamma Siry Narra Salido dari Sungai Pagu / Radja Zongipago) dan surat 1686 (NA 8491_0323 HTR) yang menggambarkan rute turun dari Pagaruyung lewat Sungai Pagu ke Banda Sapuluah.",
            "sources": ["Darwis Thaib 1965 hlm. 116-118", "DR1673 L8420-8438", "NA 8491_0323 (1686 HTR)"],
        },
        {
            "id": "TD:TITAH_BANDAR_X",
            "from_region": "DAREK_INTI",
            "to_region": "SALIDO_PAINAN",
            "doctrine": "RANTAU_BANDAHARO_TITAH",
            "label": "Rantau Bandaharo Sungai Tarap → Bayang & Banda Sapuluah",
            "status_badge": "TRADISI_DAN_EDITOR_GM",
            "tambo_claim": "Tradisi (Westenenk 1918) dan catatan editor Coolhaas (GM IV hlm. 66) memetakan Bayang dan Bandar nan Sapuluah dalam lingkup pengaruh Bandaharo/Titah Sungai Tarap.",
            "voc_evidence": "Di lapangan abad ke-17/18, Salido–Painan–Banda Sapuluah bersifat polisentris (4 penghulu Sungai Pagu + 4 XIII Koto di Salido, Radja Carbouw di Painan, Hooge Raad 1687, serta kontrak bilateral VOC).",
            "sources": ["Westenenk 1918", "GM IV hlm. 66 (catatan editor)", "Vogel L23660-23665", "CD3 CDXCVIII (1687)"],
        },
        {
            "id": "TD:INDOMO_PADANG_PARIAMAN",
            "from_region": "DAREK_INTI",
            "to_region": "PADANG_PAUH",
            "doctrine": "RANTAU_INDOMO",
            "label": "Rantau Indomo Suruaso → Padang · Pariaman",
            "status_badge": "TRADISI_DAN_ARSIP",
            "tambo_claim": "Westenenk (1918) dan catatan editor GM V (hlm. 228) mengaitkan Indomo Suruaso dengan kawasan pantai tengah dan utara (Padang–Pariaman).",
            "voc_evidence": "Arsip VOC mencatat hubungan timbal balik yang dinamis: regent Padang berani menolak surat Suruaso tanpa upacara/cap sah (DR1680), namun pernikahan Radja Pasisir (neef Suruaso) dengan putri Panglima Padang terjadi di Padang (GM VII 1718) dan Putri Jamilan mengangkat Radja Jonhan Ulakan sebagai anak angkat (1713).",
            "sources": ["Westenenk 1918", "DR1680 L41715-41830", "GM V hlm. 228", "GM VII (1718)", "NA 8504_0349 (1713 HTR)"],
        },
        {
            "id": "TD:PAGARUYUNG_RANTAU_TIMUR",
            "from_region": "DAREK_INTI",
            "to_region": "RANTAU_TIMUR",
            "doctrine": "RANTAU_NAN_TIGO_JURAI",
            "label": "Rantau nan Tigo Jurai (Batang Hari · Kuantan · Kampar–Siak)",
            "status_badge": "KUAT_DI_ARSIP_DAN_TAMBO",
            "tambo_claim": "Westenenk (L3043-3064) menegaskan tiga rantau inti Minangkabau adalah aliran sungai timur (Batang Hari, Kuantan/Indragiri, Kampar–Siak), mencakup Kerajaan Siguntur (Dharmasraya) dan tradisi Sapiah Balahan Jambu Lipo.",
            "voc_evidence": "Tercatat di OBP Pantai Timur: surat 1641 lewat Indragiri (DR1640-1641), Dato Bendahara Patapahan 1683 (NA 8589_0076), Baginda Ratoe Kerajaan Siguntur Dharmasraya & Sitiung 1708-1723 di bawah mandat Pagaruyung (NA 8372/8450 OBP Jambi), serta kunjungan Jan Dipertuan Sompoe & kesaksian 3 vorstendommen Pagaruyung–Sompoe–Boeo 1740 (NA 8466_0176-0177 OBP Jambi); sementara Kerajaan Jambu Lipo sendiri mencatat 0 hit dan TIDAK disamakan dengan 'Manicabers' di Jambi.",
            "sources": ["Westenenk L3043-3064", "DR1640-1641", "NA 8589_0076 (1683)", "NA 8372/8450 (Jambi 1708-1723 HTR)", "NA 8466_0176-0177 (Jambi 1740 HTR)"],
        },
        {
            "id": "TD:PAGARUYUNG_PARIAMAN_ULAKAN",
            "from_region": "DAREK_INTI",
            "to_region": "PARIAMAN_TIKU",
            "doctrine": "KUDUANG_KARATAN_ADOPSI",
            "label": "Poros Darek → Ulakan · Pariaman · Tiku (Adopsi & Jalur Garam)",
            "status_badge": "KORELASI_ADAT_ARSIP",
            "tambo_claim": "Jalur tradisional turun dari Tanah Datar/Agam menuju pelabuhan Pariaman, Ulakan, dan Tiku; juga terkait silsilah kuduang karatan/penghubung rantau utara.",
            "voc_evidence": "Tercatat langsung pada 1713 (NA 8504_0349 HTR): Putri Jamilan mengangkat Radja Jonhan di Ulakan sebagai anak angkat (als haar eijgen soon) melalui Dato Bandhara Sungai Tarap untuk menghidupkan niaga Ulakan–Pariaman–Tiku.",
            "sources": ["NA 8504_0349 (1713 HTR)", "NA 8587_0384 (1749 HTR)", "Drakard 1999"],
        },
    ]

    return {
        "epistemic_notice": (
            "Lapisan pembanding Tambo/Adat & Historiografi (Rajo Tigo Selo, Basa Ampek Balai, Sapiah Balahan, "
            "Kuduang Karatan) dipisahkan secara ketat dari simpul dan sisi arsip sezaman VOC agar tidak terjadi anakronisme."
        ),
        "institutions": institutions,
        "doctrine_links": doctrine_links,
        "counts": {
            "institutions": len(institutions),
            "doctrine_links": len(doctrine_links),
        },
    }
