#!/usr/bin/env python3
"""Model 3 DH: Semi-Markov & Competing Risks (Usia Aliansi + Linimasa Kalender Nyata 1600-1785)."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from common import (  # noqa: E402
    LINIMASA_PATH,
    OUT_WEB_DIR,
    PALETTE,
    ROOT,
    configure_matplotlib,
    ensure_dirs,
    save_fig_both,
    write_plotly_web,
)

TRANSITIONS_CSV_PATH = ROOT / "data/research/regen_swk/office_transitions.csv"

STATUS_LBL = {
    "voc_alliance": "Aliansi VOC",
    "voc_diplomacy_trade": "Diplomasi & Niaga VOC (Surat/Loji)",
    "internal_conflict": "Konflik Internal",
    "foreign_orbit": "Orbit Asing (Inggris/Lain)",
    "aceh_dominion": "Dominasi Aceh",
    "independence": "Otonomi Lokal",
    "voc_withdrawal": "Penarikan VOC",
}

STATUS_COL = {
    "voc_alliance": PALETTE["blue"],
    "voc_diplomacy_trade": "#1f7a7a",
    "internal_conflict": PALETTE["brick"],
    "foreign_orbit": PALETTE["ochre"],
    "aceh_dominion": PALETTE["plum"],
    "independence": PALETTE["sage"],
    "voc_withdrawal": PALETTE["slate"],
}

FORT_CANON = {
    "Indrapura": "Inderapura",
    "Indrapoera": "Inderapura",
    "Indrapoura": "Inderapura",
    "Priaman": "Pariaman",
    "Salida": "Salido",
    "Baros": "Barus",
    "Tikoe": "Tiku",
}

ISKANDAR_MUDA_1615_CLAIMS = {
    "Barus": (
        "<b>Barus · Klaim Diplomatik Aceh (1615 / 1024 H)</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), Shellabear 1898 L1202, L1216).<br>"
        "Disebut sebagai kutub utara wilayah <i>pihak maghrib</i> ('negeri yang takluk ke Priaman dan ke Barus').<br>"
        "<i>Catatan metode:</i> Ini klaim kedaulatan surat kerajaan (Lombard cat. 5), bukan catatan garnisun harian."
    ),
    "Tiku": (
        "<b>Tiku · Klaim Diplomatik vs Kendali Jauh (1615 / 1024 H)</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1216, L1236–1240).<br>"
        "Masuk daftar wilayah taklukan, namun sultan justru menolak izin dagang Inggris di Tiku–Priaman<br>"
        "karena <i>'negri itu negri dusun, lagi jauh deri-pada kita'</i>—menunjukkan keterbatasan pengawasan langsung."
    ),
    "Pariaman": (
        "<b>Pariaman · Poros Klaim &amp; Pembatasan Dagang (1615 / 1024 H)</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1202, L1216, L1236–1240).<br>"
        "Disebut sebagai poros taklukan barat ('negeri yang takluk ke Priaman'), tetapi dinyatakan jauh dari pusat<br>"
        "sehingga pedagang Inggris diarahkan berdagang langsung ke bandar Aceh."
    ),
    "Salido": (
        "<b>Salido (Salida) · Klaim Tambang Emas dalam Surat 1615</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1216, L1271).<br>"
        "Disebut eksplisit dalam daftar taklukan serta klaim <i>'gold mines in the country of Priaman in the Salida mountain'</i>.<br>"
        "<i>Catatan metode:</i> Penanda klaim diplomatik sepihak, terpisah dari durasi kendali operasional Semi-Markov."
    ),
    "Inderapura": (
        "<b>Inderapura · Klaim Surat Emas Aceh 1615</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1224; Lombard hlm. 132 cat. 5).<br>"
        "Masuk daftar klaim <i>pihak maghrib</i> bersama Bengkulu, Silebar, Palembang, dan Jambi;<br>"
        "catatan konflik operasional pertama dengan Aceh di korpus VOC baru muncul tahun 1633."
    ),
    "Jambi · Hulu Batang Hari": (
        "<b>Jambi · Klaim Surat Emas Aceh 1615 (1024 H)</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1224; Lombard hlm. 132 cat. 5).<br>"
        "Disebut dalam daftar wilayah barat/timur surat 1615 sebelum munculnya catatan tol lada <i>Manicabers</i> di <i>Dagh-Register</i> 1631–1641."
    ),
}

PRE_ACEH_1500S_WITNESSES = [
    (
        1515,
        "Barus",
        "<b>Barus (Panchur) · Saksi Pra-Aceh 1515</b><br>"
        "Sumber: Tomé Pires, <i>Suma Oriental</i> (1512–1515, docs/tome_pires_1515_sumatra_extract.txt L1549–1575).<br>"
        "Kerajaan otonom kaya emas, kapur barus, &amp; kemenyan ('key to the land of Menangkabau'); 0 kontrol Aceh.",
    ),
    (
        1515,
        "Tiku",
        "<b>Tiku (Tico) · Saksi Pra-Aceh 1515</b><br>"
        "Sumber: Tomé Pires, <i>Suma Oriental</i> (1512–1515, docs/tome_pires_1515_sumatra_extract.txt L1503–1547).<br>"
        "Kerajaan otonom yang berdagang langsung dengan kapal Gujarat; 0 kontrol Aceh.",
    ),
    (
        1515,
        "Pariaman",
        "<b>Pariaman (Priaman) · Saksi Pra-Aceh 1515</b><br>"
        "Sumber: Tomé Pires, <i>Suma Oriental</i> (1512–1515, docs/tome_pires_1515_sumatra_extract.txt L1487–1501).<br>"
        "Kerajaan otonom penghubung Menangkabau–Gujarat–Sunda; 0 kontrol Aceh.",
    ),
    (
        1515,
        "Pagaruyung–Suruaso (Darek)",
        "<b>Menangkabau (Tiga Raja) · Saksi Pra-Aceh 1515</b><br>"
        "Sumber: Tomé Pires, <i>Suma Oriental</i> (1512–1515, docs/tome_pires_1515_sumatra_extract.txt L1729–1747).<br>"
        "'The kings of Menangkabau are three' (Raja Çunci Teras, Raja Bandar, Raja Bongo/Buus); emas keluar via Arcat–Jambi &amp; Priaman–Baros.",
    ),
    (
        1515,
        "Jambi · Hulu Batang Hari",
        "<b>Jambi · Saksi Pra-Aceh 1515 (Di Bawah Demak)</b><br>"
        "Sumber: Tomé Pires, <i>Suma Oriental</i> (1512–1515, docs/tome_pires_1515_sumatra_extract.txt L1114–1128).<br>"
        "Dikuasai <i>pates</i> di bawah Pate Rodim (Demak), bukan Aceh.",
    ),
    (
        1529,
        "Tiku",
        "<b>Tiku (Ticou) · Saksi Prancis Pra-Aceh 1529</b><br>"
        "Sumber: Jean &amp; Raoul Parmentier / Pierre Crignon (1529, docs/lediscoursdelana00parm.md L3198–3347).<br>"
        "Dikelola <i>Seigneurie de Ticou</i> &amp; <i>Chabandaire de Ticou</i>; sumpah bilateral 'Ticou France'; 0 penyebutan Aceh.",
    ),
    (
        1529,
        "Pariaman",
        "<b>Pariaman (Priame) · Saksi Prancis Pra-Aceh 1529</b><br>"
        "Sumber: Parmentier &amp; Crignon (1529, docs/lediscoursdelana00parm.md L3799).<br>"
        "Pelabuhan dagang lada otonom; 0 penyebutan Aceh.",
    ),
    (
        1529,
        "Inderapura",
        "<b>Indrapura (Andripour) · Saksi Prancis Pra-Aceh 1529</b><br>"
        "Sumber: Parmentier &amp; Crignon (1529, docs/lediscoursdelana00parm.md L3745–3856).<br>"
        "Pelabuhan niaga emas &amp; lada otonom; 0 penyebutan Aceh (dan tetap otonom pada Beaulieu 1621).",
    ),
    (
        1561,
        "Pagaruyung–Suruaso (Darek)",
        "<b>Menencabo &amp; Tata Kelola Adat · Saksi Portugis 1561</b><br>"
        "Sumber: Henrique Dias, <i>Nau S. Paulo</i> (Apr 1561, docs/kisah_kapal_karam_sumatra.txt L1150, L1990–2079).<br>"
        "Emas halus <i>Monancabo</i> (12–15 quintais/thn ke Malaka) &amp; raja muda <i>filho d'El-Rei de Menencabo</i> dengan struktur <i>Xabandar</i>, <i>Bendara</i>, dan <i>Baleus</i>.",
    ),
    (
        1561,
        "Patapahan · Kuantan–Siak",
        "<b>Kampar–Menencabo · Jalur Darat ke Malaka (1561)</b><br>"
        "Sumber: Henrique Dias, <i>Nau S. Paulo</i> (Apr 1561, docs/kisah_kapal_karam_sumatra.txt L1991–2063).<br>"
        "Kediaman <i>filho d'El-Rei de Campar</i> yang menawarkan rute darat 10 hari ke Malaka di luar kendali Aceh.",
    ),
]


def _build_episode_hover(fort: str, ep: dict) -> str:
    st_name = STATUS_LBL.get(ep["status"], ep["status"])
    nxt_lbl = STATUS_LBL.get(ep["next_status"], ep["next_status"])
    samples = "<br>• ".join(ep.get("samples", [])[:2])
    cross_note = ""
    if fort == "Inderapura" and ep["start"] <= 1682 <= ep["end"]:
        cross_note = (
            "<br><i>Jejak lintas-pelabuhan:</i> Surat dinasti Indrapura–Aceh 20 Jun 1673 (DR1673); "
            "Vogel 1 Jan 1682 mencatat Sultan Mametchia mengunjungi Pulau Cingkuak menerima uang tahunan VOC."
        )
    sample_block = f"<br><b>Contoh catatan ({ep['n_events']} entri):</b><br>• {samples}" if samples else ""
    return (
        f"<b>{fort}</b> ({ep['start']}–{ep['end']})<br>"
        f"Status operasional: <b>{st_name}</b> · Durasi tercatat: <b>{ep['dur']} thn</b><br>"
        f"Pergeseran berikut: <b>{nxt_lbl}</b>"
        f"{sample_block}{cross_note}"
    )


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()

    by_fort: dict[str, list[tuple[int, int, str, str]]] = defaultdict(list)
    with LINIMASA_PATH.open(encoding="utf-8") as f:
        for idx, r in enumerate(csv.DictReader(f)):
            fort_raw = (r.get("fort_name") or "").strip()
            fort = FORT_CANON.get(fort_raw, fort_raw)
            st = (r.get("dominion_status") or "").strip()
            yr_raw = (r.get("year") or "").strip()
            if not fort or not st or not yr_raw.isdigit():
                continue
            by_fort[fort].append((int(yr_raw), idx, st, (r.get("title") or "").strip()[:75]))

    episodes = []
    dwell_by_status: dict[str, list[int]] = defaultdict(list)
    voc_exit_outcomes = Counter()

    for fort, seq in by_fort.items():
        seq.sort(key=lambda x: (x[0], x[1]))
        if not seq:
            continue
        cur_st = seq[0][2]
        start_yr = seq[0][0]
        last_yr = seq[0][0]
        ep_samples = [f"{seq[0][0]}: {seq[0][3]}"] if seq[0][3] else []
        ep_n = 1
        for yr, _, st, ttl in seq[1:]:
            if st != cur_st:
                dur = max(1, yr - start_yr)
                episodes.append({
                    "fort": fort, "status": cur_st, "next_status": st,
                    "start": start_yr, "end": yr, "dur": dur, "censored": False,
                    "n_events": ep_n, "samples": ep_samples,
                })
                dwell_by_status[cur_st].append(dur)
                if cur_st == "voc_alliance":
                    voc_exit_outcomes[st] += 1
                cur_st = st
                start_yr = yr
                ep_samples = [f"{yr}: {ttl}"] if ttl else []
                ep_n = 1
            else:
                ep_n += 1
                if ttl and len(ep_samples) < 3:
                    ep_samples.append(f"{yr}: {ttl}")
            last_yr = yr
        dur_c = max(1, last_yr - start_yr)
        episodes.append({
            "fort": fort, "status": cur_st, "next_status": "Akhir Catatan (Tersensor)",
            "start": start_yr, "end": last_yr, "dur": dur_c, "censored": True,
            "n_events": ep_n, "samples": ep_samples,
        })
        dwell_by_status[cur_st].append(dur_c)

    # Kurva Usia Aliansi (t=0 = tahun pertama masuk Aliansi VOC di tiap pelabuhan)
    voc_eps = [ep for ep in episodes if ep["status"] == "voc_alliance"]
    n_voc = max(1, len(voc_eps))
    t_grid = list(range(0, 51, 2))
    cif_conflict = [100.0 * sum(1 for ep in voc_eps if not ep["censored"] and ep["next_status"] == "internal_conflict" and ep["dur"] <= t) / n_voc for t in t_grid]
    cif_foreign = [100.0 * sum(1 for ep in voc_eps if not ep["censored"] and ep["next_status"] == "foreign_orbit" and ep["dur"] <= t) / n_voc for t in t_grid]
    cif_remain = [100.0 * sum(1 for ep in voc_eps if ep["censored"] or ep["dur"] > t) / n_voc for t in t_grid]

    # Pilih 12 pelabuhan terpadat untuk Linimasa Kalender Nyata (1600-1799), memastikan 5 pelabuhan klaim 1615 + Pulau Cingkuak hadir
    fort_counts = Counter(ep["fort"] for ep in episodes)
    top_forts = [f for f, _ in fort_counts.most_common(12)]
    for must_have in ("Pariaman", "Inderapura", "Tiku", "Pulau Cingkuak"):
        if must_have in by_fort and must_have not in top_forts:
            top_forts[-1] = must_have

    # Tambah 4 koridor Darek & Rantau Timur ke Panel B dengan segmen status kronologis yang jujur
    # (memisahkan Aliansi Benteng, Diplomasi/Niaga Surat & Loji VOC, Konflik Internal, Orbit Asing/EIC, dan Otonomi Lokal)
    darek_corridor_specs = [
        (
            "Pagaruyung–Suruaso (Darek)",
            [
                (1632, 1640, "independence", "Coninck der Manicabers di Indragiri & utusan Jambi Queaij Wirga (DR1631–1636)", "Diplomasi & Niaga VOC (Surat/Loji)"),
                (1641, 1674, "voc_diplomacy_trade", "Surat Soltan Pagaroyongh ke Batavia (1641), radia pagger Oedjongh (1645/1663), & cap Sulthan Achmet Chia (1667–1674)", "Konflik Internal"),
                (1675, 1685, "internal_conflict", "Intrik suksesi pasca-wafat Kaisar 1674, 4 hoofdbandhares (1675), & krisis Batipuah–Suruaso (DR1680)", "Orbit Asing (Inggris/Lain)"),
                (1686, 1687, "foreign_orbit", "Rajo Duo Selo Limo Kaum berkoalisi dengan EIC di Batang Kapas sebelum disergap VOC di Salido", "Diplomasi & Niaga VOC (Surat/Loji)"),
                (1688, 1726, "voc_diplomacy_trade", "Surat Indermasyah & Touan Kali (1702), bevelbrief (1714), Soutan Abdul Jalil (1716–1717), & duta Prins Bagenda Radja Alam (1726)", "Otonomi Lokal"),
                (1727, 1766, "independence", "Fase minim korespondensi ke Padang; poros timur Rajo Tigo Selo hadir di Jambi (1740)", "Orbit Asing (Inggris/Lain)"),
                (1767, 1773, "foreign_orbit", "Overture Sultan Minangkabau ke EIC menawarkan Pariaman–Natal (Kathirithamby 1965)", "Diplomasi & Niaga VOC (Surat/Loji)"),
                (1774, 1789, "voc_diplomacy_trade", "Kunjungan tahunan & kontrak bersumpah Al-Qur'an Huijzen Soeroeasse & Songetrap bersama VOC Padang (GLOBALISE v2 1779–1789)", "Akhir Catatan (Tersensor)"),
            ],
            {"PAGARUYUNG", "LIMO_KAUM"},
            {"TR-88"},
        ),
        (
            "Jambi · Hulu Batang Hari",
            [
                (1631, 1642, "voc_diplomacy_trade", "Tol lada Jambi & kredit 10.413 pikul pedagang Manicabers (DR1631–1641)", "Aliansi VOC"),
                (1643, 1681, "voc_alliance", "Kontrak lada VOC Jambi (1643) & pembaruan CD3 CDLV (20 Agu 1681) di Loji VOC Jambi", "Diplomasi & Niaga VOC (Surat/Loji)"),
                (1682, 1727, "voc_diplomacy_trade", "Korespondensi & niaga Loji Jambi: Radja Jbrahim (1711) & mediasi Poetri Renno Boulakan (1727)", "Konflik Internal"),
                (1728, 1731, "internal_conflict", "Penahanan Dato Poetij di Loji VOC Jambi (1729) & blokade lada Sungai Tambesi (1730)", "Diplomasi & Niaga VOC (Surat/Loji)"),
                (1732, 1764, "voc_diplomacy_trade", "Barter 31 thail emas Jan Dipertuan Sompoe (1740), 150 thail emas (1743), & Beginda Radja Zullthan + emas Limun (1761–1764)", "Akhir Catatan (Tersensor)"),
            ],
            {"JAMBI_BATANG_HARI"},
            set(),
        ),
        (
            "Siguntur Dharmasraya · Sitiung",
            [
                (1645, 1646, "internal_conflict", "Pemberontakan dorp Sitijongh (Sitiung) & pencegatan surat Jambi ke radia pagger Oedjongh (GLOBALISE v2 inv. 1155)", "Otonomi Lokal"),
                (1647, 1707, "independence", "Otonom di hulu Batang Hari tanpa catatan kontak langsung dengan pos VOC", "Diplomasi & Niaga VOC (Surat/Loji)"),
                (1708, 1725, "voc_diplomacy_trade", "Korespondensi & hadiah kain rode bethilles VOC Jambi ke Triad Baginda Ratoe–Zulthan Machometh–Radja Itam; surat batas 1723", "Konflik Internal"),
                (1726, 1730, "internal_conflict", "Sengketa Baginda Ratoe vs Radja Itam & surat palsu Poetri Smelan (GM VIII 1726); krisis Dato Poetij (1729)", "Diplomasi & Niaga VOC (Surat/Loji)"),
                (1731, 1733, "voc_diplomacy_trade", "Korespondensi lanjutan Triad Hulu Batang Hari di poros Tambesi–Limun hingga Mar 1733 (NA 8459_0179)", "Akhir Catatan (Tersensor)"),
            ],
            {"SIGUNTUR_DHARMASRAYA"},
            set(),
        ),
        (
            "Patapahan · Kuantan–Siak",
            [
                (1683, 1714, "voc_diplomacy_trade", "Dato Bendahara Patapahan (1683), misi Casper Temmer (1685), & korespondensi paralel Malaka–Patapahan–Indragiri–Kuantan (1690–1709)", "Konflik Internal"),
                (1715, 1716, "internal_conflict", "Perang Patapahan melawan Veertig Negorijen / 40 Negeri", "Otonomi Lokal"),
                (1717, 1749, "independence", "Jalur dagang otonom & pengalihan emas/kain ke Pantai Timur di luar monopoli Benteng Padang", "Konflik Internal"),
                (1750, 1761, "internal_conflict", "Desakan penutupan jalan Patapahan (1750) & Perang Kampar (1761)", "Akhir Catatan (Tersensor)"),
            ],
            {"PATAPAHAN_KAMPAR", "KUANTAN_INDRAGIRI", "SIAK_MALAKA", "LIMA_PULUH_KOTA"},
            set(),
        ),
    ]
    tr_rows = []
    if TRANSITIONS_CSV_PATH.exists():
        with TRANSITIONS_CSV_PATH.open(encoding="utf-8") as f:
            tr_rows = list(csv.DictReader(f))
    darek_rows = []
    darek_episodes = []
    for label, segs, zones, extra_ids in darek_corridor_specs:
        matched = [
            r for r in tr_rows
            if (r.get("polity_zone") in zones or r.get("event_id") in extra_ids)
            and str(r.get("year") or "").strip().isdigit()
        ]
        darek_rows.append(label)
        for st_yr, en_yr, st_code, note, nxt in segs:
            darek_episodes.append({
                "fort": label,
                "status": st_code,
                "next_status": nxt,
                "start": st_yr,
                "end": en_yr,
                "dur": max(1, en_yr - st_yr),
                "censored": nxt == "Akhir Catatan (Tersensor)",
                "n_events": len(matched),
                "samples": [f"{st_yr}–{en_yr}: {note}"],
            })

    # Urutan bawah->atas pada Panel B: 4 koridor Darek/Rantau Timur di bawah, lalu 12 pelabuhan Pesisir Barat di atas
    panel_b_rows_rev = darek_rows[::-1] + top_forts[::-1]
    all_panel_b_eps = episodes + darek_episodes

    # Plotly Interaktif: 2 Panel Vertikal (Panel A: Usia Aliansi, Panel B: Linimasa Kalender 1600-1799)
    fig = make_subplots(
        rows=2, cols=1, row_heights=[0.36, 0.64], vertical_spacing=0.19,
        subplot_titles=(
            "A. Kurva Ketahanan Aliansi VOC · t=0 = Tahun Awal Aliansi Tiap Pelabuhan (Painan 1663 · Padang 1665 · Pariaman 1671 · Barus 1679 · Nias 1693)",
            "B. Linimasa Kalender Nyata (1600–1799): 12 Pelabuhan Pesisir Barat vs 4 Koridor Darek &amp; Rantau Timur + Klaim 1615",
        ),
    )

    fig.add_trace(go.Scatter(
        x=t_grid, y=cif_remain, mode="lines+markers", name="Tetap Aliansi / Tersensor (%)",
        line=dict(color=PALETTE["blue"], width=2.4),
        hovertemplate="Usia Aliansi %{x} tahun: <b>%{y:.1f}%</b> masih bertahan<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=t_grid, y=cif_conflict, mode="lines+markers", name="Bergeser ke Konflik Internal (%)",
        line=dict(color=PALETTE["brick"], width=2.2),
        hovertemplate="Usia Aliansi %{x} tahun: <b>%{y:.1f}%</b> bergeser ke Konflik Internal<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=t_grid, y=cif_foreign, mode="lines+markers", name="Bergeser ke Orbit Asing (%)",
        line=dict(color=PALETTE["ochre"], width=2.2, dash="dash"),
        hovertemplate="Usia Aliansi %{x} tahun: <b>%{y:.1f}%</b> bergeser ke Orbit Asing<extra></extra>",
    ), row=1, col=1)

    seen_legend = set()
    for fort in panel_b_rows_rev:
        f_eps = [ep for ep in all_panel_b_eps if ep["fort"] == fort]
        for ep in f_eps:
            st = ep["status"]
            st_name = STATUS_LBL.get(st, st)
            col = STATUS_COL.get(st, PALETTE["slate"])
            x_end = ep["end"] if ep["end"] > ep["start"] else ep["start"] + 1
            show_lg = st not in seen_legend
            seen_legend.add(st)
            hover_txt = _build_episode_hover(fort, ep)
            fig.add_trace(
                go.Scatter(
                    x=[ep["start"], x_end],
                    y=[fort, fort],
                    mode="lines+markers",
                    name=st_name,
                    legendgroup=st,
                    showlegend=show_lg,
                    line=dict(color=col, width=10),
                    marker=dict(size=7, color=col),
                    customdata=[hover_txt, hover_txt],
                    hovertemplate="%{customdata}<extra></extra>",
                ),
                row=2, col=1,
            )

    if darek_rows:
        fig.add_hline(y=len(darek_rows) - 0.5, line_dash="dash", line_color="#8c7d65", line_width=1.0, opacity=0.7, row=2, col=1)

    # Lapisan pra-Aceh 1500-an: Saksi Tomé Pires (1515) & Parmentier (1529)
    pre_rows = [(yr, ft, hv) for yr, ft, hv in PRE_ACEH_1500S_WITNESSES if ft in panel_b_rows_rev]
    if pre_rows:
        for px, plbl, py in [(1515, "1515 · Pires", 1.04), (1529, "1529 · Parmentier", 0.96)]:
            fig.add_vline(x=px, line_dash="dot", line_color=PALETTE["sage"], line_width=1.4, opacity=0.75, row=2, col=1)
            fig.add_annotation(
                x=px, y=py, xref="x2", yref="y2 domain",
                text=plbl, showarrow=False, xanchor="left", xshift=4,
                font=dict(size=9.5, color=PALETTE["sage"]),
            )
        fig.add_trace(
            go.Scatter(
                x=[r[0] for r in pre_rows],
                y=[r[1] for r in pre_rows],
                mode="markers",
                name="★ Saksi Pra-Aceh 1515–1529 (Pires & Parmentier)",
                legendgroup="pre_aceh_1500s",
                showlegend=True,
                marker=dict(
                    symbol="star", size=11, color=PALETTE["sage"],
                    line=dict(width=1.0, color=PALETTE["ink"]),
                ),
                customdata=[r[2] for r in pre_rows],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )

    # Lapisan terpisah: Klaim Surat Emas Sultan Iskandar Muda ke Raja James I (1615 / 1024 H)
    claim_forts = [f for f in panel_b_rows_rev if f in ISKANDAR_MUDA_1615_CLAIMS]
    if claim_forts:
        fig.add_vline(
            x=1615, line_dash="dot", line_color=PALETTE["plum"], line_width=1.6, opacity=0.72,
            row=2, col=1,
        )
        fig.add_annotation(
            x=1615, y=1.04, xref="x2", yref="y2 domain",
            text="1615 · Klaim Surat Emas Aceh→James I",
            showarrow=False, xanchor="left", xshift=4,
            font=dict(size=10, color=PALETTE["plum"]),
        )
        fig.add_trace(
            go.Scatter(
                x=[1615] * len(claim_forts),
                y=claim_forts,
                mode="markers",
                name="◇ Klaim Diplomatik Aceh 1615 (non-operasional)",
                legendgroup="claim_1615",
                showlegend=True,
                marker=dict(
                    symbol="diamond-open", size=11, color=PALETTE["plum"],
                    line=dict(width=2.3, color=PALETTE["plum"]),
                ),
                customdata=[ISKANDAR_MUDA_1615_CLAIMS[f] for f in claim_forts],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )

    med_voc = float(np.median(dwell_by_status["voc_alliance"])) if dwell_by_status["voc_alliance"] else 0.0
    med_conf = float(np.median(dwell_by_status["internal_conflict"])) if dwell_by_status["internal_conflict"] else 0.0
    fig.update_layout(
        title=dict(
            text="<b>Model 3 DH: Usia Aliansi (Semi-Markov) &amp; Linimasa Kalender Nyata (1515–1799)</b><br>"
                 f"<span style='font-size:11.5px;color:#5a6670'>{len(episodes)} episode di {len(by_fort)} pelabuhan + {len(darek_rows)} koridor Darek/Rantau Timur + saksi 1515–1529 · Median Aliansi VOC = {med_voc:.0f} thn vs Konflik = {med_conf:.0f} thn</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.10, x=0.0, font=dict(size=10)),
        margin=dict(l=24, r=24, t=115, b=118),
        height=780,
    )
    fig.update_annotations(font_size=11)
    fig.update_xaxes(title_text="Usia Aliansi (Tahun Sejak Masuk Aliansi VOC · t=0 = Awal Aliansi Tiap Pelabuhan)", gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_yaxes(title_text="Proporsi (%)", range=[0, 105], gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_xaxes(title_text="Tahun Kalender Asli (1515–1799)", range=[1505, 1805], dtick=25, gridcolor=PALETTE["grid"], row=2, col=1)
    fig.update_yaxes(automargin=True, gridcolor=PALETTE["grid"], row=2, col=1)
    write_plotly_web(fig, "m3_semimarkov_survival_interactive.html")

    # Matplotlib cetak 300 DPI (2 panel vertikal sama)
    fig_m, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.4, 8.2), gridspec_kw={"height_ratios": [0.85, 1.65], "hspace": 0.42})
    ax1.plot(t_grid, cif_remain, color=PALETTE["blue"], lw=2.2, label="Tetap Aliansi / Tersensor")
    ax1.plot(t_grid, cif_conflict, color=PALETTE["brick"], lw=2.0, label="Ke Konflik Internal")
    ax1.plot(t_grid, cif_foreign, color=PALETTE["ochre"], lw=2.0, linestyle="--", label="Ke Orbit Asing")
    ax1.set_xlabel("Usia Aliansi (Tahun Sejak Masuk Aliansi VOC · t=0 = Awal Aliansi Tiap Pelabuhan)")
    ax1.set_ylabel("Proporsi (%)")
    ax1.set_ylim(0, 105)
    ax1.set_title("A. Kurva Risiko Pesaing Aliansi VOC (Painan 1663 · Padang 1665 · Pariaman 1671 · Barus 1679 · Nias 1693)", loc="left", fontweight="bold", fontsize=9.8)
    ax1.grid(True, linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(fontsize=7.8, frameon=True, facecolor=PALETTE["surface"])

    y_pos = np.arange(len(panel_b_rows_rev))
    for idx, fort in enumerate(panel_b_rows_rev):
        for ep in all_panel_b_eps:
            if ep["fort"] != fort:
                continue
            w = max(1.5, ep["end"] - ep["start"])
            ax2.barh(idx, w, left=ep["start"], height=0.56, color=STATUS_COL.get(ep["status"], PALETTE["slate"]), edgecolor=PALETTE["paper"], lw=0.5)
    if darek_rows:
        ax2.axhline(len(darek_rows) - 0.5, linestyle="--", color="#8c7d65", lw=0.9, alpha=0.7)
    ax2.axvline(1515, linestyle=":", color=PALETTE["sage"], lw=1.1, alpha=0.8)
    ax2.axvline(1529, linestyle=":", color=PALETTE["sage"], lw=1.1, alpha=0.8)
    ax2.axvline(1615, linestyle=":", color=PALETTE["plum"], lw=1.2, alpha=0.8)
    for px, fort, _ in PRE_ACEH_1500S_WITNESSES:
        if fort in panel_b_rows_rev:
            idx = panel_b_rows_rev.index(fort)
            ax2.scatter([px], [idx], marker="*", s=64, facecolors=PALETTE["sage"], edgecolors=PALETTE["ink"], linewidths=0.7, zorder=5)
    for idx, fort in enumerate(panel_b_rows_rev):
        if fort in ISKANDAR_MUDA_1615_CLAIMS:
            ax2.scatter([1615], [idx], marker="D", s=46, facecolors="white", edgecolors=PALETTE["plum"], linewidths=1.6, zorder=5)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(panel_b_rows_rev, fontsize=8.2, fontweight="bold")
    ax2.set_xlim(1505, 1805)
    ax2.set_xlabel("Tahun Kalender Asli (1515–1799)")
    ax2.set_title("B. Linimasa Kalender Nyata (1515–1799): Saksi Pra-Aceh (★) · Klaim 1615 (◇) · 12 Pelabuhan vs 4 Koridor Darek/Timur", loc="left", fontweight="bold", fontsize=9.5)
    ax2.grid(axis="x", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    patches = [mpatches.Patch(color=STATUS_COL[s], label=STATUS_LBL[s]) for s in ("aceh_dominion", "voc_alliance", "voc_diplomacy_trade", "internal_conflict", "foreign_orbit", "independence")]
    patches.append(
        plt.Line2D([0], [0], marker="D", color="w", label="Klaim Diplomatik 1615 (non-operasional)",
                   markerfacecolor="white", markeredgecolor=PALETTE["plum"], markeredgewidth=1.5, markersize=6.5)
    )
    ax2.legend(handles=patches, loc="lower right", ncol=3, fontsize=7.3, frameon=True, facecolor=PALETTE["surface"])

    fig_m.text(0.01, 0.985, "Model 3 DH: Usia Aliansi (Semi-Markov) & Linimasa Kalender Nyata (1515–1799)", fontsize=13, fontweight="bold", family="Georgia", va="top")
    fig_m.text(0.01, 0.94, f"Menghitung dwell time nyata pada {len(episodes)} episode ({len(by_fort)} pelabuhan) + {len(darek_rows)} koridor Darek/Rantau Timur (otonom).", fontsize=8.8, color=PALETTE["muted"], va="top")
    fig_m.subplots_adjust(left=0.22, right=0.98, top=0.88, bottom=0.09)
    save_fig_both(fig_m, "m3_semimarkov_survival")

    ind_eps = [ep for ep in episodes if ep["fort"] == "Inderapura"]
    ind_span = f"{min(ep['start'] for ep in ind_eps)}–{max(ep['end'] for ep in ind_eps)}" if ind_eps else "n/a"

    summary = {
        "id": "m3",
        "title": "Model 3 · Semi-Markov & Linimasa Kalender",
        "interactive_html": "./assets/dh_models/m3_semimarkov_survival_interactive.html",
        "svg_path": "./assets/dh_models/m3_semimarkov_survival.svg",
        "kpis": [
            {"label": "Episode Status Tercatat", "value": f"{len(episodes)} ({len(by_fort)} pelabuhan) + {len(darek_rows)} koridor Darek/Timur"},
            {"label": "Median Durasi Aliansi VOC", "value": f"{med_voc:.0f} tahun"},
            {"label": "Seri Inderapura Utuh", "value": f"{len(ind_eps)} episode ({ind_span})"},
            {"label": "Keluar Aliansi → Konflik / Asing", "value": f"{voc_exit_outcomes['internal_conflict']} / {voc_exit_outcomes['foreign_orbit']}"},
        ],
        "dyad_spotlight": {
            "title": "Klaim 1615, Seri Inderapura, & Perbandingan 4 Koridor Darek–Rantau Timur (1631–1789)",
            "points": [
                "Panel B kini menyandingkan 12 pelabuhan Pesisir Barat dengan 4 koridor otonom Darek & Rantau Timur: Pagaruyung–Suruaso (1632–1789), Jambi · Hulu Batang Hari (1631–1764), Siguntur Dharmasraya · Sitiung (1645–1733), dan Patapahan · Kuantan–Siak (1683–1761).",
                "Rangkaian saksi awal Eropa pra-VOC (1515–1621): Tomé Pires (1515, docs/tome_pires_1515_sumatra_extract.txt L1487–1747) mencatat Tiga Raja Menangkabau serta kerajaan otonom Baros–Tiku–Pariaman; Parmentier (1529, L3198–3856) merekam 0 penyebutan Aceh di Tiku (Chabandaire de Ticou), Pariaman, & Indrapura; Henrique Dias (1561, docs/kisah_kapal_karam_sumatra.txt L1990–2079) mendokumentasikan struktur Xabandar + Bendara + Baleus berafiliasi Menencabo–Campar; Lancaster (1602) & Middleton/Best (1612–1613) menyaksikan kontrol Aceh di Pariaman–Tiku; Peyton (1616) & Beaulieu (1621) memverifikasi Barus–Padang di bawah Aceh sementara Jambi & Indrapura tetap otonom (menyangkal 2/7 klaim Surat Emas 1615).",
                "Surat Emas Sultan Iskandar Muda ke Raja James I (1024 H / 1615 M, MS. Laud Or. b. I (R); Shellabear 1898, docs/biostor-176520.md L1215–1240, L1271) mencantumkan Barus, Pasaman, Tiku, Priaman, Salida (tambang emas), Indrapura, dan Jambi sebagai wilayah klaim kedaulatan diplomatik (lapisan ◇ non-operasional).",
                "Penyatuan ejaan Indrapura → Inderapura memulihkan seri utuh Inderapura (1633–1783; 36 entri, termasuk surat dinasti Indrapura–Aceh 20 Jun 1673 dalam DR1673 hlm. 158–164) yang sebelumnya terpecah menjadi satu batang terisolasi 1673–1673.",
                "Kesaksian Johann Wilhelm Vogel (1 Jan 1682, docs/bsb10468472.txt L9875–9932) merekam Sultan Mametchia Indrapura datang ke Pulau Cingkuak menerima pembayaran tahunan VOC atas kebebasan dagang lada sebelum retaknya aliansi 1685–1686.",
            ],
        },
        "caution": "Panel A menyelaraskan tiap pelabuhan VOC ke t=0 (tahun awal Aliansi VOC masing-masing); Panel B menampilkan tahun kalender aslinya (1600–1799) dengan memisahkan Aliansi VOC (kontrak/pos langsung) dari Diplomasi & Niaga VOC (surat/loji), Konflik Internal, Orbit Asing (EIC), dan Otonomi Lokal.",
    }
    (OUT_WEB_DIR / "m3_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
