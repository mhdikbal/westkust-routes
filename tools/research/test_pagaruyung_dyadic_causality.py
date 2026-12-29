#!/usr/bin/env python3
"""Stage 1: Anti-Overclaim Dyadic Relationship Matrix (Pagaruyung <-> 7 Polities + Negative Control)
and Computational Causality Testing Engine.

Strict Epistemic Discipline:
  1. Five separated analytical axes (never conflated):
     - Axis 1: Biological / Marital Kinship (separated from fictive/adoptive filial patronage)
     - Axis 2: Adat / Customary Council Structure (primary archival witnesses only)
     - Axis 3: Institutional Office, Royal Seal (Cap/Zegel), & Diplomatic Mandate
     - Axis 4: Economic-Commodity & River-Basin (DAS) Corridor
     - Axis 5: Tambo / Collective Memory as Symptom (TAMBO_SEBAGAI_GEJALA, never causal proof)
  2. Five bounded verdicts (zero fabrication, zero 'CONFIRMED'):
     - ATTESTED_PRIMARY
     - ATTESTED_INDIRECT_MEDIATED
     - SYMBOLIC_PATRONAGE_ONLY
     - NON_ATTESTED_IN_CORPUS
     - TAMBO_SYMPTOM_ONLY
  3. Four computational causality & structural tests with negative controls / placebos:
     - Test 1: Temporal Precedence & Placebo Lead-Lag + Granger-style F-test (forward vs reverse)
     - Test 2: Spatial Difference-in-Differences (West VOC Orbit vs East Autonomous Corridor) + Archival Volume Check
     - Test 3: Boolean QCA / Fisher's Exact Necessary-vs-Sufficient Condition Test (16 polities)
     - Test 4: Horizontal vs Vertical Kinship Structure Test (89 kin_edges in adat_tree_seed.json)

Outputs:
  - data/research/pagaruyung_dyadic_matrix.csv
  - data/research/pagaruyung_causality_tests.json
"""
from __future__ import annotations

import csv
import glob
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
ADAT_SEED_PATH = ROOT / "data/research/adat_tree/adat_tree_seed.json"
SURAT_PATH = ROOT / "tools/surat_swk/out/surat_data.json"
TRANSITIONS_PATH = ROOT / "data/research/regen_swk/office_transitions.csv"
COUNCILS_PATH = ROOT / "data/research/regen_swk/council_structures.csv"
OUT_CSV = ROOT / "data/research/pagaruyung_dyadic_matrix.csv"
OUT_JSON = ROOT / "data/research/pagaruyung_causality_tests.json"

BANNED_OVERCLAIM_WORDS = (
    "terbukti",
    "dikonfirmasi",
    "terkonfirmasi",
    "mengonfirmasi",
    "membuktikan",
    "identik",
    "mutlak",
    "tuntas",
    "confirmed",
)

YEAR_RE = re.compile(r"\b(16[2-9]\d|17\d{2})\b")
GM_VOL_YEARS = {
    "GM_1.txt": 1625, "GM_2.txt": 1647, "GM_3.txt": 1665, "GM_4.txt": 1680,
    "GM_5.txt": 1692, "GM_6.txt": 1705, "GM_7.txt": 1719, "GM_8.txt": 1727,
    "GM_9.txt": 1734, "GM_10.txt": 1740, "GM_11.txt": 1746, "GM_12.txt": 1753,
    "GM_13.txt": 1758, "GM_14.txt": 1764,
}

PAGARUYUNG_RE = re.compile(
    r"\bpag+er[oeiu]+j\w*|\bpagar[ou]y\w*|\bsoeroe?as\w*|\bsuruas\w*|\bsong[aei]+t?r?ap\w*|\bmanin[gk]cab\w*|\bmanicab\w*|\bminangkab\w*|\bke[ijy]+ser\b",
    re.I,
)
PAGARUYUNG_STRICT_RE = re.compile(
    r"\bpag+er[oeiu]+j\w*|\bpagar[ou]y\w*|\bsoeroe?as\w*|\bsuruas\w*|\bsong[aei]+t?r?ap\w*|\bmanin[gk]cab\w*|\bmanicab\w*|\bminangkab\w*",
    re.I,
)

AXIS_PATTERNS: dict[str, re.Pattern[str]] = {
    "kinship_bio_marriage": re.compile(
        r"\btrouw\w*|\bgetrouwt\b|\bdochter\b|\bdogter\b|\bbroeder\b|\bsuster\b|\bzuster\b|\bneef\b|\bneve\b|\boom\b|\bzwager\b|\bschoonsoon\b|\bvermaeg\w*|\bgeslaght\w*",
        re.I,
    ),
    "kinship_fictive_adoptive": re.compile(
        r"\baangenomen\b|\bgeadopteer\w*|\bsoon\s+en\s+soons\s+sonen\b|\bmengaku\s+anak\b|\bhun\s+heere\b",
        re.I,
    ),
    "adat_council": re.compile(
        r"\bpongh?o[uo]l\w*|\bpenghulu\b|\borangkai\w*|\bmantr[iy]\b|\bsoekoe\b|\bsuku\b|\bstam\b|\bgeslagten\b|\bdepat[iy]\b|\bdepaus\b|\badat\b|\blaras\b",
        re.I,
    ),
    "institutional_seal": re.compile(
        r"\bt?sjap\b|\btjap\b|\bcap\b|\bzegel\b|\bsegel\b|\bbevelbrief\b|\bvolmagt\b|\bcontract\b|\balkoran\b|\balcoran\b|\beed\b|\bgesant\w*|\bgezant\w*|\bambassad\w*|\bonderconing\w*",
        re.I,
    ),
    "economic_corridor": re.compile(
        r"\bgou[dt]\b|\bpeper\b|\blada\b|\b[zs]out\b|\blijnwae?t\b|\bkleeden\b|\bslu[iy]k\w*|\bsmokkel\w*|\brev[iy]er\b|\brivier\b|\bhandel\b|\btol\b",
        re.I,
    ),
}

SLUIKHANDEL_RE = re.compile(
    r"\bslu[iy]k\w*|\bsmokkel\w*|\bmorshandel\b|\bvervoert\b|\bna(?:er|ar)\s+(?:jamb[iy]|indragir|siak|patapahan|malak)",
    re.I,
)

DYAD_SPECS: list[dict[str, Any]] = [
    {
        "dyad_id": "PAGARUYUNG_INDRAPURA",
        "polity_label": "Indrapura (termasuk Anak Sungai / Manjuta)",
        "regex": re.compile(r"\bindrap[oeu]+ra\b|\banak\s*s[ou]ng[ae]i\b|\bmadj?o?uta\b|\bmanjuta\b", re.I),
        "seed_place_re": re.compile(r"indrapura|majut|anak\s*song|loenang|ayer\s*haji", re.I),
        "verdicts": {
            "kinship_bio": "NON_ATTESTED_IN_CORPUS",
            "kinship_fictive": "SYMBOLIC_PATRONAGE_ONLY",
            "adat_structure": "ATTESTED_INDIRECT_MEDIATED",
            "institutional_seal": "ATTESTED_PRIMARY",
            "economic_corridor": "ATTESTED_PRIMARY",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Relasi biologis langsung Pagaruyung-Indrapura tidak terverifikasi di korpus primer; "
            "sapaan 'myn soon en soons sonen' (DR 1666-1667) bersifat epistolari/patronase, sedangkan "
            "perkawinan dinastik Indrapura yang terverifikasi justru berporos ke Aceh (DR 1673) dan Padang (NA 8496 1692). "
            "Kesetaraan gelar 'Keizer' (VOC) dan adopsi titulatur Minangkabau abad ke-19 (Gallop #1414/#1853) "
            "menunjukkan kompetisi legitimasi diplomatik, bukan garis darah tunggal."
        ),
        "anchors": [
            {
                "file": "docs/DR/DR1666-1667.md",
                "needle": "myn soon en soons sonen, Sulthan Monghametsa, Radja Malasharsa en Radja Suleman in Indrapoura",
                "label": "DR 1666-1667 (sapaan epistolari Agha Metcha -> Indrapura)",
            },
            {
                "file": "docs/DR/DR1673.md",
                "needle": "Radja Malafarcha",
                "label": "DR 1673 (poros dinastik Aceh-Indrapura)",
            },
            {
                "file": "docs/2015-IMW-Minangkabau seals.md",
                "needle": "Ujung Pagaruyung",
                "label": "Gallop 2015 (klaim Ujung Pagaruyung & adopsi titulatur abad ke-19)",
            },
        ],
    },
    {
        "dyad_id": "PAGARUYUNG_SUNGAI_PAGU",
        "polity_label": "Sungai Pagu",
        "regex": re.compile(r"\b[sz]ong[aei]+\s*pag[oeu]+\b|\bsungai\s*pagu\b|\brivier\s*pago\b|\bpagoe\b", re.I),
        "seed_place_re": re.compile(r"sungai\s*pagu|zongipago|pago", re.I),
        "verdicts": {
            "kinship_bio": "NON_ATTESTED_IN_CORPUS",
            "kinship_fictive": "NON_ATTESTED_IN_CORPUS",
            "adat_structure": "ATTESTED_INDIRECT_MEDIATED",
            "institutional_seal": "ATTESTED_INDIRECT_MEDIATED",
            "economic_corridor": "ATTESTED_PRIMARY",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Tidak ditemukan saksi arsip primer kekerabatan biologis maupun cap langsung Pagaruyung <-> Sungai Pagu "
            "dalam korpus VOC. Sebaliknya, yang terverifikasi kuat adalah struktur adat lokal ('Radja Soucco Ampat' & "
            "'4 Geslagten', 1702), hubungan asal-usul & layanan elite Sungai Pagu ke Salido ('geslaghte van Mamma Siry Narra', DR 1673), "
            "dan jalur tambang emas pedalaman ke pesisir barat serta hulu sungai timur."
        ),
        "anchors": [
            {
                "file": "docs/DR/DR1673.md",
                "needle": "het geslaghte van Mamma Siry Narra is oorspronckelyck van de luyden uyt hetgeberghteaende revierPago",
                "label": "DR 1673 (asal-usul Mamma Siry Narra Salido dari Sungai Pagu)",
            },
            {
                "file": "data/research/regen_swk/office_transitions.csv",
                "needle": "SUNGAI_PAGU",
                "label": "Rekam kelembagaan Sungai Pagu (Radja Soucco Ampat / 4 Geslagten)",
            },
        ],
    },
    {
        "dyad_id": "PAGARUYUNG_PADANG",
        "polity_label": "Padang (Panglima & 12 Penghulu)",
        "regex": re.compile(r"\bpadang\b", re.I),
        "seed_place_re": re.compile(r"\bpadang\b|pauh|cottatenga", re.I),
        "verdicts": {
            "kinship_bio": "ATTESTED_INDIRECT_MEDIATED",
            "kinship_fictive": "NON_ATTESTED_IN_CORPUS",
            "adat_structure": "ATTESTED_PRIMARY",
            "institutional_seal": "ATTESTED_PRIMARY",
            "economic_corridor": "ATTESTED_PRIMARY",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Dinasti Panglima Padang (Balaimansiang / Orang Kaya Kecil) tidak memiliki garis keturunan biologis dari Pagaruyung; "
            "rumor pernikahan 1718 sempat dicatat VOC 'ten deele onwaar bevonden' sebelum GM VII mencatat pernikahan 'een andere Radja Pasisir, neef van Suruaso' "
            "dengan putri Panglima (aliansi pernikahan lateral, bukan asal-usul dinasti). Relasi utama Pagaruyung/Suruaso-Sungai Tarap dengan Padang "
            "bersifat kelembagaan-diplomatik dan ritual: kunjungan Sultan Abdul Jalil (1716-1717), utusan 10 Des 1752, dan saksi kontrak bersumpah Al-Qur'an (1779-1789)."
        ),
        "anchors": [
            {
                "file": "docs/GM/GeneraleMissiven_7.md",
                "needle": "dog dit berigt is ten deele onwaar bevonden",
                "label": "GM VII 1718 (koreksi VOC atas rumor pernikahan utusan Suruaso)",
            },
            {
                "file": "docs/GM/GeneraleMissiven_7.md",
                "needle": "een andere Radja Pasisir, neef van Suruaso, trouwde te Padang met de dochter van den panglima",
                "label": "GM VII 1718 (aliansi pernikahan lateral neef Suruaso <-> putri Panglima)",
            },
            {
                "file": "data/research/globalise_v2_out_of_window_scan.json",
                "needle": "Huijzen Soeroeasse",
                "label": "GLOBALISE v2 inv. 8303/3583/3908 (1779-1789 saksi kontrak Al-Qur'an di Padang)",
            },
        ],
    },
    {
        "dyad_id": "PAGARUYUNG_SALIDO_PAINAN_BANDAR_X",
        "polity_label": "Salido, Painan, Tarusan, Bayang, & Banda Sapuluah",
        "regex": re.compile(r"\bsal+id[oa]\b|\bsillida\b|\bpainan\b|\bpijnang\b|\bbajang\b|\bbayang\b|\btaroesan\b|\btarusan\b|\bbandar\s*x\b|\bbanda\s*sapuluah\b|\bbatang\s*capas\b", re.I),
        "seed_place_re": re.compile(r"salido|sillida|painan|pienen|bayang|tarusan|batangcapas|bandar", re.I),
        "verdicts": {
            "kinship_bio": "NON_ATTESTED_IN_CORPUS",
            "kinship_fictive": "NON_ATTESTED_IN_CORPUS",
            "adat_structure": "ATTESTED_PRIMARY",
            "institutional_seal": "ATTESTED_INDIRECT_MEDIATED",
            "economic_corridor": "ATTESTED_PRIMARY",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Tidak ada bukti kekerabatan biologis Pagaruyung dengan elite Salido/Painan/Banda Sapuluah; jaringan kekerabatan "
            "yang terverifikasi justru bersifat horizontal pesisir-kaki bukit (Salido <-> Sungai Pagu, Salido <-> Bayang <-> Indrapura, "
            "Tarusan <-> Padang). Otoritas lokal digerakkan dewan penghulu (8/12/14 penghulu) yang bernegosiasi langsung dengan kas recognitie VOC."
        ),
        "anchors": [
            {
                "file": "docs/DR/DR1664.md",
                "needle": "vermaegschapt",
                "label": "DR 1664 (kekerabatan horizontal Salido <-> Bayang & Indrapura)",
            },
            {
                "file": "data/research/regen_swk/council_structures.csv",
                "needle": "Salido",
                "label": "Struktur dewan penghulu Salido/Painan/Banda Sapuluah",
            },
        ],
    },
    {
        "dyad_id": "PAGARUYUNG_PARIAMAN_TIKU_BARUS_AGAM",
        "polity_label": "Pariaman, Ulakan, Tiku, Barus, & Agam",
        "regex": re.compile(r"\bpr[iy]aman\b|\bpariaman\b|\boelac+an\b|\boulaccan\b|\btik[oeu]+\b|\bbaros\b|\bbarus\b|\bagam\b|\bbatipoe\b|\bvii\s*koto\b", re.I),
        "seed_place_re": re.compile(r"priaman|pariaman|ulakan|tiku|baros|agam|batipu", re.I),
        "verdicts": {
            "kinship_bio": "NON_ATTESTED_IN_CORPUS",
            "kinship_fictive": "ATTESTED_PRIMARY",
            "adat_structure": "ATTESTED_PRIMARY",
            "institutional_seal": "ATTESTED_PRIMARY",
            "economic_corridor": "ATTESTED_PRIMARY",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Relasi Pagaruyung dengan koridor utara (Ulakan-Pariaman) memperlihatkan mekanisme adopsi politik-adat yang eksplisit "
            "('als haar Eijgen soon, heeft aangenomen' oleh Putri Jamilan atas Radja Jonhan di Ulakan, NA 8504_0349, 1713) — bukan "
            "kekerabatan biologis. Di Tiku dan Pariaman, garis keturunan yang terverifikasi justru bertaut ke Panglima Padang (GM V 1684-1695), "
            "sementara Barus berporos pada persaingan Aceh-VOC dan otonomi penghulu lokal."
        ),
        "anchors": [
            {
                "file": "data/research/htr_extracts/NL-HaNA_1.04.02_8504_0349.txt",
                "needle": "als haar Eijgen soon, heeft aangenomen",
                "label": "NA 8504_0349 (1713 adopsi politik-adat Putri Jamilan -> Radja Jonhan Ulakan)",
            },
            {
                "file": "docs/GM/GeneraleMissiven_5.md",
                "needle": "Priaman",
                "label": "GM V (jaringan anak Panglima Padang di Pariaman & Tiku)",
            },
        ],
    },
    {
        "dyad_id": "PAGARUYUNG_SIGUNTUR_SITIUNG_JAMBI",
        "polity_label": "Siguntur Dharmasraya, Sitiung, & Jambi (Hulu Batang Hari)",
        "regex": re.compile(r"\bsigoent\w*|\bsigunt\w*|\bsegoent\w*|\bsitij?ong\w*|\bsitiung\b|\bjamb[iy]\b|\bbatang\s*hari\b|\bdharmasraya\b", re.I),
        "seed_place_re": re.compile(r"siguntur|segoentor|sigoentor|sitiung|jambi|batang\s*hari", re.I),
        "verdicts": {
            "kinship_bio": "NON_ATTESTED_IN_CORPUS",
            "kinship_fictive": "ATTESTED_PRIMARY",
            "adat_structure": "ATTESTED_PRIMARY",
            "institutional_seal": "ATTESTED_PRIMARY",
            "economic_corridor": "ATTESTED_PRIMARY",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Koridor Batang Hari merupakan bukti paling awal dan paling konsisten atas otoritas politik-dagang Pagaruyung: "
            "1645 Sitiung menyebut 'radia pagger Oedjongh' sebagai 'hun Heere' dan mengalihkan lada ke Indragiri (GLOBALISE v2 inv. 1155); "
            "1723 formula batas 'de voeten der brandende bergen' muncul sejajar dengan cap Gallop Fig. 5 (NA 8450_0087); dan "
            "1726-1732 triad 'Manongcabosse onderconingen' (Siguntur-Sitiung-Batudjingi) beroperasi sebagai simpul hulu. "
            "Meski demikian, relasi ini adalah hierarki politik-kelembagaan & patronase ('onderconingen'/'confrater'), bukan bukti biologis."
        ),
        "anchors": [
            {
                "file": "data/research/htr_extracts/GLOBALISE_V2_1155_1645_SITIJONGH.txt",
                "needle": "hun Heere",
                "label": "GLOBALISE v2 inv. 1155 (1645 Sitiung -> Pagger Oedjongh 'hun Heere')",
            },
            {
                "file": "data/research/htr_extracts/NL-HaNA_1.04.02_8450_0087.txt",
                "needle": "brandende bergen",
                "label": "NA 8450_0087 (1723 formula kaki Gunung Berapi <-> Gallop Fig. 5)",
            },
            {
                "file": "data/research/htr_extracts/NL-HaNA_1.04.02_8459_0179.txt",
                "needle": "Tambessie van Limon",
                "label": "NA 8459_0179 (1732 laporan Hulu Batang Hari / Limun)",
            },
        ],
    },
    {
        "dyad_id": "PAGARUYUNG_EAST_RANTAU",
        "polity_label": "Indragiri, Patapahan/Kampar, Siak, Batu Bara, & Rembau",
        "regex": re.compile(r"\bindragir\w*|\bandragir\w*|\bpatapahan\b|\bkampar\b|\bsiak\b|\bsiaca\b|\bbat[ou]e?\s*baha?ra\b|\bremb[ou]w\b|\brembau\b|\bkuantan\b|\bbengkalis\b", re.I),
        "seed_place_re": re.compile(r"indragiri|patapahan|kampar|siak|batu\s*bara|rembau|kuantan|buantan", re.I),
        "verdicts": {
            "kinship_bio": "NON_ATTESTED_IN_CORPUS",
            "kinship_fictive": "SYMBOLIC_PATRONAGE_ONLY",
            "adat_structure": "ATTESTED_PRIMARY",
            "institutional_seal": "ATTESTED_PRIMARY",
            "economic_corridor": "ATTESTED_PRIMARY",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Koridor rantau timur memperlihatkan kepadatan tertinggi patronase cap/bevelbrief ('wakil al-mutlaq', 'mengaku anak', "
            "surat Sultan Abdul Jalil 1716-1717, Radja Ketjil Siak/Buantan 1718-1732, Dato Bendahara Patapahan, Batu Bara 1737, Rembau). "
            "Hubungan ini bersifat kelembagaan-sigilografis dan ekonomi lintas DAS (jalur lada/emas/kain yang memintas monopoli Padang), "
            "bukan rantai komando fiskal atau kekerabatan darah terverifikasi."
        ),
        "anchors": [
            {
                "file": "data/research/crosstest_gallop_drakard_voc.json",
                "needle": "ABDUL_JALIL",
                "label": "Cross-test Gallop-Drakard-VOC (Sultan Abdul Jalil, Buantan, Batu Bara)",
            },
            {
                "file": "docs/2015-IMW-Minangkabau seals.md",
                "needle": "wakilmutlak",
                "label": "Gallop 2015 (patronase cap wakil al-mutlaq / mengaku anak)",
            },
        ],
    },
    {
        "dyad_id": "PAGARUYUNG_JAMBU_LIPO_CTRL",
        "polity_label": "Jambu Lipo [Kontrol Negatif Sirkuit Pusaka]",
        "regex": re.compile(r"\bd?jamb[ou]e?\s*l[iy]p[oeu]|\bjambulipo\b", re.I),
        "seed_place_re": re.compile(r"jambu\s*lipo", re.I),
        "verdicts": {
            "kinship_bio": "NON_ATTESTED_IN_CORPUS",
            "kinship_fictive": "NON_ATTESTED_IN_CORPUS",
            "adat_structure": "NON_ATTESTED_IN_CORPUS",
            "institutional_seal": "NON_ATTESTED_IN_CORPUS",
            "economic_corridor": "NON_ATTESTED_IN_CORPUS",
            "tambo_symptom": "TAMBO_SYMPTOM_ONLY",
        },
        "summary_id": (
            "Kontrol negatif metodologis: 0 atestasi terverifikasi lintas ~3,86 juta unit teks (DR, GM, CD, HTR VOC, "
            "GLOBALISE v2, EIC, Testamenten, & katalog cap Gallop 2015). Ketidakmunculan ini dibaca secara hati-hati sebagai "
            "batas sirkuit arsip eksternal (non-attested in corpus), bukan klaim ketiadaan historis."
        ),
        "anchors": [
            {
                "file": "data/research/journal_computational_evidence_pack.json",
                "needle": "Jambu Lipo",
                "label": "Model 1-2 Computational Evidence Pack (0/4 stream, p_det=0.9557)",
            },
        ],
    },
]


def verify_anchors(spec: dict[str, Any]) -> tuple[int, int, list[str]]:
    ok = 0
    details: list[str] = []
    for a in spec["anchors"]:
        fp = ROOT / a["file"]
        if fp.exists():
            txt = re.sub(r"\s+", " ", fp.read_text(encoding="utf-8", errors="ignore")).lower()
            needle = re.sub(r"\s+", " ", a["needle"]).lower()
            if needle in txt:
                ok += 1
                details.append(f"OK: {a['label']} [{a['file']}]")
            else:
                details.append(f"MISSING_NEEDLE: {a['label']} [{a['file']}]")
        else:
            details.append(f"MISSING_FILE: {a['file']}")
    return ok, len(spec["anchors"]), details


def scan_printed_dyads_and_annual_series() -> tuple[dict[str, dict[str, Any]], dict[int, dict[str, int]]]:
    corpora = [
        ("DR", sorted(glob.glob(str(ROOT / "docs/DR/*.md")))),
        ("GM", sorted(glob.glob(str(ROOT / "docs/GM/GLOBALISE/GM_*.txt")))),
        ("CD", sorted(glob.glob(str(ROOT / "docs/CD*.md")))),
    ]
    dyad_stats: dict[str, dict[str, Any]] = {
        d["dyad_id"]: {
            "cooccur_windows": 0,
            "years": [],
            "axis_hits": Counter(),
            "corpora": Counter(),
            "sample_locators": [],
        }
        for d in DYAD_SPECS
    }
    annual: dict[int, dict[str, int]] = defaultdict(lambda: {
        "printed_total_lines": 0,
        "pag_mentions": 0,
        "pag_cap_mentions": 0,
        "east_sluik_mentions": 0,
    })

    for cname, files in corpora:
        for fp in files:
            fname = Path(fp).name
            fn_years = [int(y) for y in YEAR_RE.findall(fname)]
            cur_year = fn_years[0] if fn_years else GM_VOL_YEARS.get(fname)
            lines = Path(fp).read_text(encoding="utf-8", errors="ignore").splitlines()
            for idx, ln in enumerate(lines, 1):
                ym = YEAR_RE.findall(ln)
                if ym:
                    cand = int(ym[0])
                    if 1615 <= cand <= 1799:
                        cur_year = cand
                if cur_year and 1660 <= cur_year <= 1789:
                    annual[cur_year]["printed_total_lines"] += 1

                is_pag = bool(PAGARUYUNG_STRICT_RE.search(ln))
                if is_pag and cur_year and 1660 <= cur_year <= 1789:
                    annual[cur_year]["pag_mentions"] += 1
                    ctx_small = " ".join(lines[max(0, idx - 2):min(len(lines), idx + 2)])
                    if AXIS_PATTERNS["institutional_seal"].search(ctx_small):
                        annual[cur_year]["pag_cap_mentions"] += 1

                if cur_year and 1660 <= cur_year <= 1789 and SLUIKHANDEL_RE.search(ln):
                    annual[cur_year]["east_sluik_mentions"] += 1

                if not is_pag:
                    continue

                ctx_win = " ".join(lines[max(0, idx - 4):min(len(lines), idx + 3)])
                for d in DYAD_SPECS:
                    if d["regex"].search(ctx_win):
                        st = dyad_stats[d["dyad_id"]]
                        st["cooccur_windows"] += 1
                        st["corpora"][cname] += 1
                        if cur_year:
                            st["years"].append(cur_year)
                        for ak, arx in AXIS_PATTERNS.items():
                            if arx.search(ctx_win):
                                st["axis_hits"][ak] += 1
                        if len(st["sample_locators"]) < 5:
                            st["sample_locators"].append(f"{cname}:{fname}:L{idx} ({cur_year or '?'})")

    return dyad_stats, annual


def analyze_kinship_horizontal_vs_vertical() -> dict[str, Any]:
    """Test 4: Compare biological/marital vs fictive/political kinship in adat_tree_seed.json."""
    seed = json.loads(ADAT_SEED_PATH.read_text(encoding="utf-8"))
    holders = {h["holder_id"]: h for h in seed["holders"]}

    pag_re = re.compile(r"pagaruy|suruaso|soeroe?as|minangkab|buo|boeo|sumpur|sompoe|sungai\s*tarap", re.I)
    fictive_re = re.compile(r"aangenomen|geadopteer|soon en soons sonen|heere|onderconing|regenten|confrater", re.I)
    internal_visiting_suruaso_ids = {
        "K:ABDUL_JALIEL_SOUROUASSA_1718",
        "K:SOUIAN_ABDUI_JAHL_SOEROEASSA_1717",
        "K:PASISSIR_SOUROUASSA_NEEF_1718",
    }
    explicit_vertical_outer_ids = {
        "K:DJAMILANG_AANGENOMEN_SOON_RADJA_JONHAN_1713",
        "KIN:SITIJONGH_SUBORDINATE_PAGGER_OEDJONGH_1645",
    }

    counts = {
        "vertical_pagaruyung_cross_polity": {"bio_marriage": 0, "fictive_or_political": 0, "edges": []},
        "horizontal_coastal_foothill": {"bio_marriage": 0, "fictive_or_political": 0, "edges": []},
        "internal_same_polity_or_darek": {"bio_marriage": 0, "fictive_or_political": 0},
    }
    dyad_kin_counts: dict[str, dict[str, int]] = {
        d["dyad_id"]: {"bio_marriage": 0, "fictive_or_political": 0} for d in DYAD_SPECS
    }

    for ke in seed["kin_edges"]:
        fh = holders.get(ke["from_id"], {})
        th = holders.get(ke["to_id"], {})
        fp = f"{fh.get('polity') or ''} {fh.get('place_hint') or ''}".strip()
        tp = f"{th.get('polity') or ''} {th.get('place_hint') or ''}".strip()
        term = f"{ke.get('kin_term_source') or ''} {ke.get('interpretation_caveat') or ''}"
        is_fictive = bool(fictive_re.search(term))
        is_bio_mar = (ke["relation_type"] in {"PARENT_CHILD", "SIBLING", "MARRIAGE_ALLIANCE", "SUCCESSION_WITHIN_KIN"} or "vermaeg" in term.lower() or "neef" in term.lower() or "oom" in term.lower()) and not is_fictive

        f_pag = bool(pag_re.search(fp))
        t_pag = bool(pag_re.search(tp))
        same_place = (fh.get("place_hint") == th.get("place_hint")) and (fh.get("polity") == th.get("polity"))

        if ke["edge_id"] in internal_visiting_suruaso_ids:
            bucket = "bio_marriage" if is_bio_mar else "fictive_or_political"
            counts["internal_same_polity_or_darek"][bucket] += 1
        elif (f_pag != t_pag) or (ke["edge_id"] in explicit_vertical_outer_ids):
            bucket = "bio_marriage" if is_bio_mar else "fictive_or_political"
            counts["vertical_pagaruyung_cross_polity"][bucket] += 1
            counts["vertical_pagaruyung_cross_polity"]["edges"].append({
                "edge_id": ke["edge_id"],
                "bucket": bucket,
                "from": fp,
                "to": tp,
                "term": ke.get("kin_term_source"),
            })
            other_txt = f"{fp} {tp}"
            for d in DYAD_SPECS:
                if d["seed_place_re"].search(other_txt):
                    dyad_kin_counts[d["dyad_id"]][bucket] += 1
        elif (not f_pag) and (not t_pag) and (not same_place):
            bucket = "bio_marriage" if is_bio_mar else "fictive_or_political"
            counts["horizontal_coastal_foothill"][bucket] += 1
            counts["horizontal_coastal_foothill"]["edges"].append({
                "edge_id": ke["edge_id"],
                "bucket": bucket,
                "from": fp,
                "to": tp,
                "term": ke.get("kin_term_source"),
            })
        else:
            bucket = "bio_marriage" if is_bio_mar else "fictive_or_political"
            counts["internal_same_polity_or_darek"][bucket] += 1

    table = [
        [
            counts["vertical_pagaruyung_cross_polity"]["bio_marriage"],
            counts["vertical_pagaruyung_cross_polity"]["fictive_or_political"],
        ],
        [
            counts["horizontal_coastal_foothill"]["bio_marriage"],
            counts["horizontal_coastal_foothill"]["fictive_or_political"],
        ],
    ]
    odds_ratio, p_val = stats.fisher_exact(table, alternative="two-sided")
    return {
        "contingency_table_2x2": {
            "rows": ["vertical_pagaruyung_cross_polity", "horizontal_coastal_foothill"],
            "cols": ["bio_marriage", "fictive_or_political"],
            "values": table,
        },
        "fisher_exact_odds_ratio": None if np.isinf(odds_ratio) or np.isnan(odds_ratio) else round(float(odds_ratio), 4),
        "fisher_exact_p_value": round(float(p_val), 6),
        "vertical_edges_detail": counts["vertical_pagaruyung_cross_polity"]["edges"],
        "horizontal_edges_count": len(counts["horizontal_coastal_foothill"]["edges"]),
        "internal_same_polity_or_darek": counts["internal_same_polity_or_darek"],
        "dyad_kin_counts": dyad_kin_counts,
        "anti_overclaim_note": (
            "Uji Fisher membandingkan proporsi relasi biologis/perkawinan vs relasi adopsi/epistolari/politik "
            "pada edge lintas-politi dalam adat_tree_seed.json (89 kin_edges). Menunjukkan perbedaan struktur relasi "
            "antara jaringan horizontal pesisir-kaki bukit vs poros vertikal Pagaruyung, bukan sensus genealogis lengkap."
        ),
    }


def granger_f_test(y: np.ndarray, x: np.ndarray, max_lag: int = 3) -> dict[str, Any]:
    """OLS Granger-style F-test: does X(t-1..t-L) improve prediction of Y(t) beyond Y(t-1..t-L)?"""
    n = len(y)
    rows_y = y[max_lag:]
    r_cols = [np.ones(n - max_lag)]
    for lag in range(1, max_lag + 1):
        r_cols.append(y[max_lag - lag : n - lag])
    X_r = np.column_stack(r_cols)

    u_cols = list(r_cols)
    for lag in range(1, max_lag + 1):
        u_cols.append(x[max_lag - lag : n - lag])
    X_u = np.column_stack(u_cols)

    beta_r, *_ = np.linalg.lstsq(X_r, rows_y, rcond=None)
    beta_u, *_ = np.linalg.lstsq(X_u, rows_y, rcond=None)
    rss_r = float(np.sum((rows_y - X_r @ beta_r) ** 2))
    rss_u = float(np.sum((rows_y - X_u @ beta_u) ** 2))

    df1 = max_lag
    df2 = len(rows_y) - X_u.shape[1]
    if rss_u <= 1e-12 or df2 <= 0:
        return {"f_stat": 0.0, "p_value": 1.0, "df1": df1, "df2": df2}
    f_stat = max(0.0, ((rss_r - rss_u) / df1) / (rss_u / df2))
    p_val = float(stats.f.sf(f_stat, df1, df2))
    return {"f_stat": round(f_stat, 4), "p_value": round(p_val, 6), "df1": df1, "df2": df2}


def circular_lead_lag_test(x: np.ndarray, y: np.ndarray, rng: np.random.Generator, n_perm: int = 5000) -> dict[str, Any]:
    """Lead-lag Pearson r for lags -5..+5 with circular-shift permutation p-values (preserving autocorrelation)."""
    lags = list(range(-5, 6))
    results: dict[str, Any] = {}
    n = len(x)
    for lag in lags:
        if lag > 0:
            xs, ys = x[:-lag], y[lag:]
        elif lag < 0:
            xs, ys = x[-lag:], y[:lag]
        else:
            xs, ys = x, y
        if np.std(xs) < 1e-12 or np.std(ys) < 1e-12:
            results[str(lag)] = {"r": 0.0, "p_perm": 1.0}
            continue
        obs_r = float(np.corrcoef(xs, ys)[0, 1])
        shifts = rng.integers(1, n, size=n_perm)
        exceed = 0
        for sh in shifts:
            xr = np.roll(x, int(sh))
            if lag > 0:
                xrs = xr[:-lag]
            elif lag < 0:
                xrs = xr[-lag:]
            else:
                xrs = xr
            r_p = float(np.corrcoef(xrs, ys)[0, 1])
            if abs(r_p) >= abs(obs_r):
                exceed += 1
        p_perm = (exceed + 1) / (n_perm + 1)
        results[str(lag)] = {"r": round(obs_r, 4), "p_perm": round(p_perm, 5)}
    return results


def run_temporal_causality_tests(annual_printed: dict[int, dict[str, int]]) -> dict[str, Any]:
    """Test 1: VOC Institutional Shocks -> Pagaruyung Diplomacy & East-Coast Sluikhandel (1660-1789)."""
    years = list(range(1660, 1790))
    idx_map = {y: i for i, y in enumerate(years)}
    n = len(years)

    x_voc_shock = np.zeros(n, dtype=float)
    y_pag_dipl = np.zeros(n, dtype=float)
    y_east_sluik = np.zeros(n, dtype=float)
    archive_vol = np.zeros(n, dtype=float)

    with TRANSITIONS_PATH.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            yr = int(r["year"])
            if yr not in idx_map:
                continue
            i = idx_map[yr]
            cat = r["category"]
            if cat in {"DEPOSITION_EXILE", "CONTRACT_RITUAL", "RECOGNITIE_FISCAL", "CRITERIA_SELECTION"}:
                x_voc_shock[i] += 1.0
            if cat in {"PAGARUYUNG_LINK"}:
                y_pag_dipl[i] += 1.0
            if cat in {"EAST_RANTAU_LINK"}:
                y_east_sluik[i] += 1.0

    surat = json.loads(SURAT_PATH.read_text(encoding="utf-8"))["letters"]
    for lt in surat:
        yr = lt.get("year")
        if not yr or int(yr) not in idx_map:
            continue
        i = idx_map[int(yr)]
        if lt.get("document_type") == "KONTRAK_DAGANG_CD":
            x_voc_shock[i] += 1.0
        if lt.get("document_type") == "SURAT_MELAYU_TERJEMAHAN" and lt.get("zone") in {"DAREK", "RANTAU"}:
            y_pag_dipl[i] += 1.0

    for yr, i in idx_map.items():
        ap = annual_printed.get(yr, {})
        archive_vol[i] = float(ap.get("printed_total_lines", 0))
        y_pag_dipl[i] += float(ap.get("pag_cap_mentions", 0))
        y_east_sluik[i] += float(ap.get("east_sluik_mentions", 0))

    rng = np.random.default_rng(20261230)

    def eval_pair(name: str, x: np.ndarray, y: np.ndarray) -> dict[str, Any]:
        ll = circular_lead_lag_test(x, y, rng, n_perm=4000)
        g_fwd = granger_f_test(y, x, max_lag=3)
        g_rev = granger_f_test(x, y, max_lag=3)
        fwd_sig = g_fwd["p_value"] < 0.05 or any(ll[str(k)]["p_perm"] < 0.05 and ll[str(k)]["r"] > 0 for k in (1, 2, 3))
        rev_sig = g_rev["p_value"] < 0.05 or any(ll[str(-k)]["p_perm"] < 0.05 and ll[str(-k)]["r"] > 0 for k in (1, 2, 3))
        if fwd_sig and not rev_sig:
            verdict = "TEMPORAL_PRECEDENCE_CONSISTENT"
        elif fwd_sig and rev_sig:
            verdict = "OBSERVATIONAL_CORRELATION_CONFOUNDED"
        else:
            verdict = "NULL_OR_INSUFFICIENT_POWER"
        return {
            "pair": name,
            "x_sum": int(x.sum()),
            "y_sum": int(y.sum()),
            "granger_forward_X_to_Y": g_fwd,
            "granger_reverse_placebo_Y_to_X": g_rev,
            "lead_lag_circular_perm": ll,
            "verdict": verdict,
        }

    # Archival volume confounder check: correlation with raw printed line volume
    vol_corr_x = float(np.corrcoef(x_voc_shock, archive_vol)[0, 1]) if np.std(archive_vol) > 0 else 0.0
    vol_corr_pag = float(np.corrcoef(y_pag_dipl, archive_vol)[0, 1]) if np.std(archive_vol) > 0 else 0.0
    vol_corr_east = float(np.corrcoef(y_east_sluik, archive_vol)[0, 1]) if np.std(archive_vol) > 0 else 0.0

    return {
        "window": "1660-1789 (N=130 annual bins)",
        "tests": [
            eval_pair("VOC_INSTITUTIONAL_SHOCK -> PAGARUYUNG_DIPLOMACY_SEAL", x_voc_shock, y_pag_dipl),
            eval_pair("VOC_INSTITUTIONAL_SHOCK -> EAST_COAST_SLUIKHANDEL", x_voc_shock, y_east_sluik),
            eval_pair("PAGARUYUNG_DIPLOMACY_SEAL -> EAST_COAST_SLUIKHANDEL", y_pag_dipl, y_east_sluik),
        ],
        "archival_volume_confounder_check": {
            "corr_voc_shock_with_archive_volume": round(vol_corr_x, 4),
            "corr_pag_diplomacy_with_archive_volume": round(vol_corr_pag, 4),
            "corr_east_sluik_with_archive_volume": round(vol_corr_east, 4),
            "warning": (
                "Korelasi dengan volume baris cetak (DR/GM/CD) wajib dilaporkan; "
                "lonjakan bersamaan dapat mencerminkan kepadatan pencatatan VOC, bukan kausalitas murni."
            ),
        },
    }


def run_spatial_did_test() -> dict[str, Any]:
    """Test 2: Spatial Difference-in-Differences (West VOC Orbit vs East Autonomous Corridor, 1665-1704 vs 1705-1760)."""
    west_zones = {"PADANG", "SALIDO", "PAINAN", "PARIAMAN", "BARUS", "TIKU", "TARUSAN_BAYANG", "BANDA_AIR_HAJI", "INDRAPURA"}
    east_zones = {"SIGUNTUR_DHARMASRAYA", "JAMBI_BATANG_HARI", "PATAPAHAN_KAMPAR", "KUANTAN_INDRAGIRI", "SIAK_MALAKA", "LIMA_PULUH_KOTA"}
    voc_ctrl_cats = {"DEPOSITION_EXILE", "RECOGNITIE_FISCAL", "CRITERIA_SELECTION", "CONTRACT_RITUAL"}

    groups: dict[str, list[int]] = {
        "west_pre": [],
        "west_post": [],
        "east_pre": [],
        "east_post": [],
    }
    with TRANSITIONS_PATH.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            yr = int(r["year"])
            z = r["polity_zone"]
            is_ctrl = 1 if r["category"] in voc_ctrl_cats else 0
            if 1665 <= yr <= 1704:
                period = "pre"
            elif 1705 <= yr <= 1760:
                period = "post"
            else:
                continue
            if z in west_zones:
                groups[f"west_{period}"].append(is_ctrl)
            elif z in east_zones:
                groups[f"east_{period}"].append(is_ctrl)

    def rate(arr: list[int]) -> float:
        return float(np.mean(arr)) if arr else 0.0

    w_pre, w_post = rate(groups["west_pre"]), rate(groups["west_post"])
    e_pre, e_post = rate(groups["east_pre"]), rate(groups["east_post"])
    did_est = (w_post - w_pre) - (e_post - e_pre)

    rng = np.random.default_rng(20261230)
    boots = []
    for _ in range(10000):
        b_wp = float(np.mean(rng.choice(groups["west_pre"], size=len(groups["west_pre"]), replace=True)))
        b_wo = float(np.mean(rng.choice(groups["west_post"], size=len(groups["west_post"]), replace=True)))
        b_ep = float(np.mean(rng.choice(groups["east_pre"], size=len(groups["east_pre"]), replace=True)))
        b_eo = float(np.mean(rng.choice(groups["east_post"], size=len(groups["east_post"]), replace=True)))
        boots.append((b_wo - b_wp) - (b_eo - b_ep))
    ci_lo, ci_hi = float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))

    # Post-period Fisher test West vs East
    post_table = [
        [sum(groups["west_post"]), len(groups["west_post"]) - sum(groups["west_post"])],
        [sum(groups["east_post"]), len(groups["east_post"]) - sum(groups["east_post"])],
    ]
    _, p_post = stats.fisher_exact(post_table, alternative="two-sided")

    verdict = (
        "MEDIATED_INSTITUTIONAL_ASSOCIATION"
        if (ci_lo > 0 or p_post < 0.05)
        else "NULL_OR_INSUFFICIENT_POWER"
    )
    return {
        "pre_window": "1665-1704",
        "post_window": "1705-1760",
        "counts": {k: {"n": len(v), "voc_control_events": sum(v), "share": round(rate(v), 4)} for k, v in groups.items()},
        "did_estimate": round(did_est, 4),
        "bootstrap_95_ci": [round(ci_lo, 4), round(ci_hi, 4)],
        "post_period_west_vs_east_fisher_p": round(float(p_post), 6),
        "verdict": verdict,
        "confounder_caveat": (
            "Sampel koridor timur pada periode pre (1665-1704) kecil karena fokus pencatatan VOC SWK berada di Benteng Padang; "
            "hasil DiD ini mengukur perbedaan komposisi mekanisme kelembagaan yang terekam, bukan eksperimen acak."
        ),
    }


def run_qca_necessary_sufficient() -> dict[str, Any]:
    """Test 3: Boolean QCA / Fisher's Exact Necessary-vs-Sufficient Conditions across 16 polities."""
    rows = []
    with COUNCILS_PATH.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            p = r["polity_name"]
            leader_voc = (r["leader_title_voc"] or "").lower()
            ov = (r["voc_oversight_mechanism"] or "").lower()
            pid = r["polity_id"]

            coopted_regen = 1 if ("regen" in leader_voc and "tidak ada" not in leader_voc and "otonom" not in leader_voc) else 0
            has_voc_recognitie = 1 if any(k in ov for k in ("recognitie", "gaji", "kontrak", "benteng", "padang", "kompeni")) and ("di luar" not in ov and "tidak terikat" not in ov and "otonom" not in ov) else 0
            has_east_das = 1 if any(k in p.lower() for k in ("jambi", "siguntur", "patapahan", "kampar", "siak", "kuantan", "indragiri", "lima puluh", "sungai pagu")) else 0
            has_pag_cap = 1 if any(k in p.lower() for k in ("pagaruyung", "limo kaum", "padang", "pariaman", "siguntur", "jambi", "patapahan", "siak", "kuantan", "indragiri", "indrapura")) else 0
            has_council = 1 if (r["council_size"] and r["council_size"].strip() not in {"", "0", "-"}) else 0

            rows.append({
                "polity_id": pid,
                "polity_name": p,
                "coopted_regen": coopted_regen,
                "has_voc_recognitie": has_voc_recognitie,
                "has_east_das": has_east_das,
                "has_pag_cap": has_pag_cap,
                "has_council": has_council,
            })

    conditions = ["has_voc_recognitie", "has_east_das", "has_pag_cap", "has_council"]
    cond_results = {}
    for c in conditions:
        a = sum(1 for r in rows if r[c] == 1 and r["coopted_regen"] == 1)
        b = sum(1 for r in rows if r[c] == 1 and r["coopted_regen"] == 0)
        c_n = sum(1 for r in rows if r[c] == 0 and r["coopted_regen"] == 1)
        d = sum(1 for r in rows if r[c] == 0 and r["coopted_regen"] == 0)
        _, p_val = stats.fisher_exact([[a, b], [c_n, d]], alternative="two-sided")
        nec_consistency = a / (a + c_n) if (a + c_n) else 0.0
        suf_consistency = a / (a + b) if (a + b) else 0.0
        cond_results[c] = {
            "table_2x2": [[a, b], [c_n, d]],
            "necessity_consistency": round(nec_consistency, 4),
            "sufficiency_consistency": round(suf_consistency, 4),
            "fisher_exact_p": round(float(p_val), 6),
        }

    return {
        "n_polities": len(rows),
        "n_coopted_regen": sum(r["coopted_regen"] for r in rows),
        "conditions": cond_results,
        "polity_coding": rows,
        "anti_overclaim_note": (
            "QCA pada N=16 politi mengidentifikasi syarat perlu/cukup deskriptif dalam sampel terverifikasi; "
            "bukan klaim deterministik di luar politi yang terekam."
        ),
    }


def main() -> None:
    dyad_printed, annual_printed = scan_printed_dyads_and_annual_series()
    kin_test = analyze_kinship_horizontal_vs_vertical()
    temporal_test = run_temporal_causality_tests(annual_printed)
    did_test = run_spatial_did_test()
    qca_test = run_qca_necessary_sufficient()

    # Count curated letters per dyad
    surat = json.loads(SURAT_PATH.read_text(encoding="utf-8"))["letters"]
    dyad_surat_counts: dict[str, int] = {d["dyad_id"]: 0 for d in DYAD_SPECS}
    for lt in surat:
        blob = " ".join(str(lt.get(k) or "") for k in ("sender_label", "sender_place_label", "recipient_label", "recipient_place_label", "verbatim_text_orig", "summary_id"))
        if PAGARUYUNG_STRICT_RE.search(blob) or lt.get("zone") == "DAREK":
            for d in DYAD_SPECS:
                if d["regex"].search(blob):
                    dyad_surat_counts[d["dyad_id"]] += 1

    # Write CSV matrix + verify every anchor & zero banned overclaim words
    csv_rows: list[dict[str, Any]] = []
    anchor_audit: dict[str, Any] = {}
    for d in DYAD_SPECS:
        did = d["dyad_id"]
        st = dyad_printed[did]
        ok_a, tot_a, det_a = verify_anchors(d)
        anchor_audit[did] = {"verified": ok_a, "total": tot_a, "details": det_a}
        yrs = st["years"]
        span = f"{min(yrs)}-{max(yrs)}" if yrs else "NONE"
        row = {
            "dyad_id": did,
            "polity_label": d["polity_label"],
            "printed_cooccur_windows": st["cooccur_windows"],
            "printed_year_span": span,
            "curated_surat_hits": dyad_surat_counts[did],
            "seed_kin_bio_marriage": kin_test["dyad_kin_counts"][did]["bio_marriage"],
            "seed_kin_fictive_political": kin_test["dyad_kin_counts"][did]["fictive_or_political"],
            "axis1_kinship_bio_verdict": d["verdicts"]["kinship_bio"],
            "axis1b_kinship_fictive_verdict": d["verdicts"]["kinship_fictive"],
            "axis2_adat_structure_verdict": d["verdicts"]["adat_structure"],
            "axis3_institutional_seal_verdict": d["verdicts"]["institutional_seal"],
            "axis4_economic_corridor_verdict": d["verdicts"]["economic_corridor"],
            "axis5_tambo_symptom_verdict": d["verdicts"]["tambo_symptom"],
            "printed_hits_kin_bio": st["axis_hits"]["kinship_bio_marriage"],
            "printed_hits_kin_fictive": st["axis_hits"]["kinship_fictive_adoptive"],
            "printed_hits_adat": st["axis_hits"]["adat_council"],
            "printed_hits_seal_inst": st["axis_hits"]["institutional_seal"],
            "printed_hits_econ": st["axis_hits"]["economic_corridor"],
            "anchors_verified": f"{ok_a}/{tot_a}",
            "sample_locators": " | ".join(st["sample_locators"]),
            "anti_overclaim_summary": d["summary_id"],
        }
        # Self-guard against banned words
        joined = " ".join(str(v) for v in row.values()).lower()
        for bw in BANNED_OVERCLAIM_WORDS:
            if re.search(rf"\b{re.escape(bw)}\b", joined):
                raise ValueError(f"Banned overclaim word '{bw}' detected in dyad {did}")
        csv_rows.append(row)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    payload = {
        "schema": "pagaruyung_dyadic_causality_v1",
        "anti_overclaim_policy": {
            "banned_words": list(BANNED_OVERCLAIM_WORDS),
            "verdict_scale": [
                "ATTESTED_PRIMARY",
                "ATTESTED_INDIRECT_MEDIATED",
                "SYMBOLIC_PATRONAGE_ONLY",
                "NON_ATTESTED_IN_CORPUS",
                "TAMBO_SYMPTOM_ONLY",
            ],
            "causality_scale": [
                "TEMPORAL_PRECEDENCE_CONSISTENT",
                "MEDIATED_INSTITUTIONAL_ASSOCIATION",
                "OBSERVATIONAL_CORRELATION_CONFOUNDED",
                "NULL_OR_INSUFFICIENT_POWER",
            ],
        },
        "anchor_verification": anchor_audit,
        "dyadic_matrix": csv_rows,
        "test1_temporal_causality": temporal_test,
        "test2_spatial_did": did_test,
        "test3_qca_necessary_sufficient": qca_test,
        "test4_kinship_horizontal_vs_vertical": kin_test,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote {OUT_CSV} ({len(csv_rows)} dyads) and {OUT_JSON}")
    for r in csv_rows:
        print(
            f"  {r['dyad_id']:36s} | coocc={r['printed_cooccur_windows']:4d} | surat={r['curated_surat_hits']:2d} "
            f"| kin(bio/fic)={r['seed_kin_bio_marriage']}/{r['seed_kin_fictive_political']} "
            f"| anchors={r['anchors_verified']} | bio={r['axis1_kinship_bio_verdict']}"
        )
    print("\n--- TEST 1: TEMPORAL CAUSALITY ---")
    for t in temporal_test["tests"]:
        print(
            f"  {t['pair']}: fwd_F={t['granger_forward_X_to_Y']['f_stat']} (p={t['granger_forward_X_to_Y']['p_value']}), "
            f"rev_F={t['granger_reverse_placebo_Y_to_X']['f_stat']} (p={t['granger_reverse_placebo_Y_to_X']['p_value']}), "
            f"verdict={t['verdict']}"
        )
    print("  Archive vol corr:", temporal_test["archival_volume_confounder_check"])
    print("\n--- TEST 2: SPATIAL DiD ---")
    print("  DiD:", did_test["did_estimate"], "95% CI:", did_test["bootstrap_95_ci"], "post Fisher p:", did_test["post_period_west_vs_east_fisher_p"], "verdict:", did_test["verdict"])
    print("\n--- TEST 3: QCA (N=16) ---")
    for ck, cv in qca_test["conditions"].items():
        print(f"  {ck:20s}: nec={cv['necessity_consistency']}, suf={cv['sufficiency_consistency']}, p={cv['fisher_exact_p']}")
    print("\n--- TEST 4: HORIZONTAL vs VERTICAL KINSHIP ---")
    print("  2x2:", kin_test["contingency_table_2x2"]["values"], "OR:", kin_test["fisher_exact_odds_ratio"], "p:", kin_test["fisher_exact_p_value"])


if __name__ == "__main__":
    main()
