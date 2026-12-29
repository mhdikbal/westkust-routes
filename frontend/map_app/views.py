import json
import os
from pathlib import Path
import httpx
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.http import require_safe
from django.views.decorators.cache import never_cache
from django.urls import reverse
from .evidence_registry import load_registry, public_link_context
from .letter_corpus_b6 import load_letter_corpus, letter_by_id
from .het_painan_data import FrozenPackageError, load_het_painan_page_data
from .middleware import is_allowed_penyakit_path, is_penyakit_only_user

API_BASE = os.getenv("API_BASE_URL", "http://voc_backend:8000")


@require_safe
def internal_auth_check(request):
    """Nginx auth_request target; return status only, never redirect or user data."""
    if not request.user.is_authenticated:
        return HttpResponse(status=401)
    if is_penyakit_only_user(request.user):
        orig_uri = request.META.get("HTTP_X_ORIGINAL_URI", "")
        if is_allowed_penyakit_path(orig_uri):
            return HttpResponse(status=204)
        return HttpResponse(status=403)
    return HttpResponse(status=204)

# source_document="CD1".."CD6" (kode file scan internal) -> judul buku asli.
# Baris Dagh-register pakai source_document spt "1624-1629" -- bukan kode CD,
# dibiarkan apa adanya (bukan nama file, sudah label yang benar).
CD_JILID = {"CD1": "I", "CD2": "II", "CD3": "III", "CD4": "IV", "CD5": "V", "CD6": "VI"}


CUSTOM_SOURCE_LABELS = {
    "3962": "NA 1.04.02 inv.nr. 3962 (OBP Sumatra's Westkust)",
    "3985": "NA 1.04.02 inv.nr. 3985 (OBP Sumatra's Westkust)",
    "netscher-1881": "Netscher, Padang in het laatst der XVIIIe eeuw (1881)",
}


def cd_source_label(source_document):
    if source_document in CUSTOM_SOURCE_LABELS:
        return CUSTOM_SOURCE_LABELS[source_document]
    jilid = CD_JILID.get(source_document)
    if jilid is None:
        return source_document
    return f"Corpus Diplomaticum Neerlando-Indicum, Jilid {jilid}"

# Babak naratif /linimasa Fase 1 (docs/prd/prd-linimasa-kronik-pantai-barat.md).
# Copy editorial (label/headline/summary) SENGAJA dipisah dari data event
# bersumber (linimasa_events.era_slug, backend/models.py) -- interpretasi vs
# fakta tersitasi tak boleh campur di satu tempat. Urutan list = urutan babak
# kronologis, dipakai langsung utk grouping di bawah (bukan alfabetis).
LINIMASA_ERAS = [
    {
        "slug": "klaim-awal",
        "label": "Kontrak Pertama & Kekuasaan Iskandar Muda",
        "range": "1600–1637",
        "headline": "Sebelum satu meriam pun ditembakkan, VOC dan Atjeh sudah menandatangani kontrak dagang pertama mereka.",
        "summary": (
            "Dari kontrak lada pertama VOC-Atjeh (Desember 1600) dan traktat formal pertama (17 Januari "
            "1607) — sumber Corpus Diplomaticum — sampai risalah VOC sendiri (1625) yang mengakui "
            "yurisdiksi Atjeh atas “seluruh pantai timur dan barat Sumatra”, titah tol Sultan Iskandar "
            "Muda (1632), dan wafatnya yang penuh gejolak (1637) — pondasi kekuasaan yang akan bertahan "
            "tiga dekade lebih diletakkan di sini."
        ),
    },
    {
        "slug": "ratu-puncak",
        "label": "Ratu Atjeh & Puncak Kekuasaan",
        "range": "1641–1650",
        "headline": "Iskandar Thani wafat, seorang perempuan naik takhta — dan VOC mencatatnya dengan hormat yang jarang diberikan pada penguasa lain.",
        "summary": (
            "Iskandar Thani wafat 15 Februari 1641, digantikan Ratu (konsisten dengan Sultana "
            "Safiatuddin), yang langsung menegaskan ulang privilese VOC di Ticou, Priaman, Indrapoura, "
            "dan Padang. Dalam dekade berikutnya monopoli dagang diformalkan tertulis — lada di tiga "
            "pelabuhan westkust (1649) dan timah Perak (1650) — puncak kendali Atjeh atas jaringan "
            "dagang pantai barat sebelum retak."
        ),
    },
    {
        "slug": "perang-damai",
        "label": "Perang & Perdamaian",
        "range": "1655–1659",
        "headline": "Ratu memerintahkan penangkapan setiap orang VOC di pantai barat. Tiga tahun kemudian, ia mengirim surat perdamaian dengan upacara penuh.",
        "summary": (
            "Dimulai dari damai Perak 1655 (ganti rugi 50.000 real, jadwal tol timah paling rinci di "
            "korpus ini), perang terbuka VOC-Atjeh 1656–57 meninggalkan kerugian terbesar dalam catatan "
            "ini — personel Belanda ditangkap dan disiksa, sebagian tak pernah kembali. Perdamaian 1659 "
            "menutup babak ini, tapi luka yang ditinggalkan tidak."
        ),
    },
    {
        "slug": "retak-painan",
        "label": "Retak & Pemberontakan Painan",
        "range": "1660–1663",
        "headline": "Panglima yang dulu dipaksa menyerang VOC atas nama Atjeh, kini memilih memberontak dari Atjeh sendiri.",
        "summary": (
            "Dalam tiga tahun, kesetiaan pantai barat runtuh: Ticco dan Indrapoura melepaskan diri, dan "
            "pada 27 Juli 1663 konfederasi Songypagouers (Indrapoura, Painan, Padang, Tico) menandatangani "
            "Traktat Painan dengan VOC — “kuk tak tertahankan” dari kekuasaan Atjeh dibuang, titik resmi "
            "berakhirnya kekuasaan Atjeh atas wilayah ini."
        ),
    },
    {
        "slug": "pengusiran-penataan",
        "label": "Pengusiran & Penataan Ulang",
        "range": "1664–1793",
        "headline": "Satu demi satu, pelabuhan pantai barat membuang kuk kekuasaan Atjeh — sampai ancaman berganti wajah dari Atjeh menjadi Inggris, dan VOC sendiri mulai mundur.",
        "summary": (
            "Kampanye militer & diplomasi menuntaskan apa yang dimulai Traktat Painan: Sillida & Pulau "
            "Cingkuak diserahkan ke VOC (1667), Barus resmi lepas dari Atjeh (1668), dan pada 29 Agustus "
            "1680 seluruh penguasa pantai barat — Indrapoura, Padang, Kottatenga, Sillida — bersatu dalam "
            "satu aliansi umum dari Seblat sampai Air Bangis. Tapi kesetiaan tak pernah final: Priaman dan "
            "Tiku memberontak lagi (1678, 1684), Barus baru benar-benar tuntas lepas Atjeh 1 Januari 1681 "
            "(radja Ilir menyerahkan senjata terakhir bermahkota Atjeh), dan Inggris — diusir dari Bantam — "
            "sempat mencoba pijakan di westkust yang sama. Penataan berlanjut jauh melampaui 1690: ekspedisi "
            "vaandrig Johannes Sas (1693) memburu penyelundup Atjeh sampai menyerbu benteng mereka di pulau "
            "Nias, Baros direstrukturisasi total pasca-pembunuhan pegawai VOC (1694), Padang & Sillida "
            "melepas hak pungut kuno mereka sendiri demi harga peper (1698), dan Priaman kembali sempat "
            "berpaling ke Atjeh selama hampir dua dekade sebelum ditundukkan ulang (1712) — sampai Indrapoera, "
            "yang sempat berpihak ke Inggris, akhirnya kembali meminta perlindungan VOC sendiri (1716). Ancaman "
            "berganti wajah menjelang pertengahan abad ke-18: pemberontakan besar 1740 menyatukan Paoeh, "
            "Kotta-Tengah, dan Priaman di bawah pemimpin pedalaman Abdul Jalil — bukan lagi faksi pro-Atjeh, "
            "tapi cukup kuat memaksa VOC melepas benteng Priaman — sementara sekutu lama Tigablas & "
            "Doeapoeloeh-Kotta membuktikan kesetiaan mereka dengan memperbarui aliansi di tengah krisis itu (1741). "
            "Dari 1755, ancaman berubah wajah lagi: kekhawatiran atas Inggris memicu VOC merenovasi aliansi dengan "
            "hampir seluruh pantai barat dalam waktu kurang dari setahun, dan Perang Tujuh Tahun Eropa (1756–1763) "
            "ikut merembet — benteng Natal berpindah tangan dari Inggris ke Prancis lalu ke VOC. Tapi keunggulan "
            "itu tak bertahan: menjelang 1775 VOC sendiri terpaksa menutup logenya yang berusia satu abad di "
            "Barus, kalah bersaing dagang dengan Inggris dari Bengkulu — tanda awal kemunduran VOC di pantai "
            "barat menjelang akhir abad ke-18. Pada 1781–1784 Padang sempat dikuasai Inggris (EIC) sebelum "
            "diserahterimakan kembali kepada VOC (1785), lalu terjerembab dalam krisis fiskal dan moral aparat "
            "akhir VOC (1791–1793) yang berujung pada pendudukan singkat korsair Prancis François Le Même (6–22 Des 1793)."
        ),
    },
]


def index(request):
    """Main map page — VOC Trade Atlas."""
    return render(request, "map_app/index.html", {
        "carto_basemap_key": os.getenv("CARTO_BASEMAP_KEY", ""),
    })


@login_required
def riset_tema(request):
    """SNK-5 — Sankey tema-korpus (thesis-only, /riset/tema).
    Halaman statis: diagram & drill-down ditarik client-side dari /api/research
    (nginx proxy). noindex + tidak di navbar publik (SEC-SNK-2). Identitas visual
    salido.my.id (EB Garamond + Space Grotesk)."""
    return render(request, "map_app/riset_tema.html")


@login_required
def riset_petunjuk_arsip(request):
    """SPLIT-1 — Indeks katalog GLOBALISE (thesis-only, /riset/petunjuk-arsip).
    Dipisah dari /riset/tema (Dagh-register) karena GLOBALISE adalah metadata
    katalog/finding-aid arsip, bukan narasi peristiwa -- menyajikannya sebagai
    'baris' yang sama dgn kutipan Dagh-register menyesatkan pembaca.
    Halaman statis: diagram & drill-down ditarik client-side dari
    /api/research/sankey-tema?corpus_asal=globalise (nginx proxy). noindex +
    tidak di navbar publik. Identitas visual salido.my.id."""
    return render(request, "map_app/riset_petunjuk_arsip.html")


@login_required
def riset_jaringan(request):
    """Network Graph Fase 1 — graf co-occurrence pelabuhan (thesis-only, /riset/jaringan).
    Halaman statis: graf force-directed & drill-down ditarik client-side dari
    /api/research/network-pelabuhan + /sankey-tema/rows (nginx proxy). noindex +
    tidak di navbar publik (konsisten /riset/tema). Identitas visual salido.my.id."""
    return render(request, "map_app/riset_jaringan.html")


@login_required
def riset_atjeh(request):
    """Dagang Atjeh 1643-1644 — laporan dagang dari/ke Atjeh (thesis-only, /riset/atjeh-dagang).
    Halaman statis: tabel ditarik client-side dari /api/research/atjeh-trade (nginx
    proxy). noindex + tidak di navbar publik (konsisten /riset/tema, /riset/jaringan).
    Identitas visual salido.my.id (EB Garamond + Space Grotesk)."""
    return render(request, "map_app/riset_atjeh.html")


@login_required
def riset_kontrak_dagang(request):
    """Static evidence-map review for the frozen CD2-CD6 contract audit."""
    return render(request, "map_app/riset_kontrak_dagang.html")


@require_safe
@never_cache
def riset_het_painan(request):
    """Authenticated, read-only participation page over the frozen HPT package."""
    if not request.user.is_authenticated:
        next_url = request.get_full_path()
        # Astro strips the browser-facing /atlas mount before forwarding.
        # Preserve it across Django login so the browser returns to the
        # canonical local route instead of an unproxied backend path.
        if request.META.get("HTTP_X_FORWARDED_PREFIX") == "/atlas":
            next_url = f"/atlas{next_url}"
        return redirect_to_login(next_url, login_url=reverse("login"))
    try:
        page_data = load_het_painan_page_data()
    except (FrozenPackageError, OSError, ValueError):
        # Fail closed without returning local paths, package details, or a traceback.
        return HttpResponse("Paket bukti lokal tidak dapat diverifikasi.", status=503, content_type="text/plain; charset=utf-8")
    page_data["total_locus_rows"] = len(page_data["formal_parties"]) + len(page_data["related_loci"]) + len(page_data["unresolved_loci"])
    # json_script performs the JSON serialization in the template. Passing
    # pre-serialized strings here would double-encode the payload and make the
    # browser parse a string instead of the expected object/array.
    page_data["network_payload"] = {
        "nodes": page_data["network_nodes"],
        "edges": page_data["network_edges"],
    }
    page_data["evidence_payload"] = page_data["evidence"]
    response = render(request, "map_app/riset_het_painan.html", page_data)
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
def riset_letter(request):
    """Read-only, locally generated correspondence corpus and layered network."""
    corpus = load_letter_corpus()
    return render(request, "map_app/riset_letter.html", {
        # Relative URL remains under /atlas/ or /westkust/ when the host proxy
        # strips that external mount before Django resolves the request.
        "letter_data_url": "../letter/data/",
        "letter_count": corpus["canonicalLetterCount"],
        "node_count": corpus["networkNodeCount"],
        "edge_count": corpus["networkEdgeCount"],
    })


@require_safe
@login_required
@never_cache
def letter_corpus_data(request):
    """Serve the frozen letter graph only to authenticated research users."""
    response = JsonResponse(load_letter_corpus())
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
def riset_pemodelan(request):
    """Dashboard Bokeh interaktif Model 2/3/5/6 (thesis-only, /riset/pemodelan).
    Beda dari riset_tema/riset_jaringan/riset_atjeh (client-side fetch JSON):
    SSR httpx.get() sinkron ke /api/research/pemodelan-dashboard (pola sama
    linimasa()), krn payloadnya berupa fragmen HTML/JS Bokeh siap-embed
    (script+div), bukan data mentah yg dirender ulang di JS. noindex + tidak
    di navbar publik (konsisten semua /riset/*). Identitas visual salido.my.id."""
    dashboard = {"markov": None, "hawkes": None, "dynamics": None, "game_theory": None}
    backend_error = False
    try:
        r = httpx.get(f"{API_BASE}/api/research/pemodelan-dashboard", timeout=15.0)
        r.raise_for_status()
        dashboard = r.json()
    except Exception:
        backend_error = True

    context = {
        "dashboard": dashboard,
        "backend_error": backend_error,
        "evidence_links_json": public_link_context(
            lambda evidence_id: reverse("research_evidence_detail", kwargs={"evidence_id": evidence_id})
        ),
    }
    return render(request, "map_app/riset_pemodelan.html", context)


@require_safe
@login_required
@never_cache
def research_evidence_detail(request, evidence_id):
    """Authenticated read-only detail for a frozen evidence registry record."""
    if not evidence_id.isascii() or ".." in evidence_id or "\\" in evidence_id or "/" in evidence_id:
        raise Http404("Evidence record not found")
    letter = letter_by_id(evidence_id)
    if letter is not None:
        if request.GET.get("format") == "json":
            response = JsonResponse(letter)
        else:
            response = render(request, "map_app/letter_evidence_detail.html", {"letter": letter})
        response["X-Robots-Tag"] = "noindex, nofollow"
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        return response
    record = load_registry().get(evidence_id)
    if record is None:
        raise Http404("Evidence record not found")
    related_edges = [
        {"edge_id": edge_id, "relation_type": relation}
        for edge_id, relation in zip(record["edge_ids"], record["relation_types"])
    ]
    evidence_labels = {
        "D_directness": "Keterusterangan bukti",
        "I_independence": "Independensi sumber",
        "A_actor_attribution": "Atribusi aktor",
        "L_locator_completeness": "Kelengkapan lokator",
        "R_source_role_clarity": "Kejelasan peran sumber",
        "T_temporal_role_clarity": "Kejelasan peran temporal",
    }
    uncertainty_labels = {
        "OCR": "OCR", "Transcription": "Transkripsi", "Translation": "Terjemahan",
        "Actor identity": "Identitas aktor", "Representation scope": "Lingkup representasi",
        "Place identity": "Identitas lokus", "Date": "Tanggal", "Occurrence status": "Status kejadian",
        "Source dependency": "Ketergantungan sumber", "Mechanism support": "Dukungan mekanisme",
    }
    evidence_vector_rows = [{"label": evidence_labels.get(k, k), "value": v} for k, v in record["evidence_vector"].items()]
    uncertainty_rows = [{"label": uncertainty_labels.get(k, k), "value": v} for k, v in record["uncertainty_vector"].items()]
    response = render(request, "map_app/research_evidence_detail.html", {
        "record": record,
        "related_edges": related_edges,
        "evidence_vector_rows": evidence_vector_rows,
        "uncertainty_rows": uncertainty_rows,
        "modeling_url": reverse("riset_pemodelan") + "#jaringan-aktor-lokus-fiskal",
    })
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
def riset_pemodelan_panduan(request):
    """Halaman penjelas awam Model 3 + roadmap pemodelan (thesis-only,
    /riset/pemodelan/panduan). Reuse dashboard.hawkes.params dari endpoint
    yang sama dgn /riset/pemodelan (SSR httpx.get(), pola sama) -- supaya
    enam nilai statistik di §13 (Rumus dan catatan teknis) SATU sumber
    kebenaran dgn halaman utama, tidak ada duplikasi angka. noindex + tidak
    di navbar publik (konsisten semua /riset/*)."""
    dashboard = {"hawkes": None}
    backend_error = False
    try:
        r = httpx.get(f"{API_BASE}/api/research/pemodelan-dashboard", timeout=15.0)
        r.raise_for_status()
        dashboard = r.json()
    except Exception:
        backend_error = True

    context = {"dashboard": dashboard, "backend_error": backend_error}
    return render(request, "map_app/riset_pemodelan_panduan.html", context)


@login_required
def linimasa(request):
    """Linimasa suksesi kekuasaan Atjeh, Iskandar Muda -> Ratu -> Traktat
    Painan 1663 (thesis-only, top-level /linimasa). Fase 1 (docs/prd/prd-linimasa-
    kronik-pantai-barat.md): SSR penuh -- event di-render server-side dari
    httpx.get() sinkron ke /api/research/linimasa (pola sama port_detail di
    bawah), BUKAN client-side fetch() spt riset_tema/riset_jaringan/riset_atjeh.
    Konten utama (judul, kutipan, sumber) harus terbaca tanpa JavaScript;
    JS cuma progressive enhancement (filter jenis, SVG timeline). noindex +
    tidak di navbar publik. Identitas visual salido.my.id, palet arsip
    tersendiri (beda dari 3 halaman riset lain yg putih-polos)."""
    items = []
    meta = {}
    backend_error = False
    try:
        r = httpx.get(f"{API_BASE}/api/research/linimasa", timeout=8.0)
        r.raise_for_status()
        payload = r.json()
        items = payload.get("items", [])
        meta = payload.get("meta", {})
    except Exception:
        backend_error = True

    for it in items:
        it["source_label"] = cd_source_label(it.get("source_document"))

    eras_with_events = []
    for era in LINIMASA_ERAS:
        era_events = [it for it in items if it.get("era_slug") == era["slug"]]
        if not era_events:
            continue
        eras_with_events.append({**era, "events": era_events})

    context = {
        "eras": eras_with_events,
        "meta": meta,
        "n_items": len(items),
        "backend_error": backend_error,
        "items_json": json.dumps(items),
        "eras_meta_json": json.dumps([
            {k: e[k] for k in ("slug", "label", "range", "headline", "summary")}
            for e in eras_with_events
        ]),
    }
    return render(request, "map_app/linimasa.html", context)


def port_detail(request, slug):
    """Detail page for a single VOC port/fort."""
    # Convert slug to title-cased name (e.g. "pulau-cingkuak" → "Pulau Cingkuak")
    name = slug.replace("-", " ").title()

    try:
        r = httpx.get(f"{API_BASE}/api/forts/", timeout=8.0)
        r.raise_for_status()
        forts = r.json()
    except Exception:
        raise Http404("Backend tidak dapat dihubungi")

    fort_summary = next((f for f in forts if f["name"].lower() == name.lower()), None)
    if not fort_summary:
        raise Http404(f"Pelabuhan '{name}' tidak ditemukan")

    # Fetch enrichment detail (US-02 / US-03 fields)
    fort_id = fort_summary["id"]
    try:
        enr = httpx.get(f"{API_BASE}/api/forts/{fort_id}/enrichment", timeout=8.0)
        enr.raise_for_status()
        enrichment = enr.json()
    except Exception:
        enrichment = {}

    # Merge summary + enrichment; enrichment keys win on conflict
    fort = {**fort_summary, **enrichment}
    return render(request, "map_app/port_detail.html", {"fort": fort})


@login_required
def riset_enclave_1682(request):
    """
    Enklave Tambang Salido 1682 — rekonstruksi sosial-teknis berbasis arsip VOC.

    Server-side rendering with enclave_data adapter.
    Thesis-only: noindex, nofollow, excluded from public navbar.
    """
    from .enclave_data import get_adapter, EnclaveDataError

    adapter = get_adapter()

    # Validate dataset
    is_valid, issues = adapter.validate_dataset()
    if not is_valid:
        context = {
            "title": "Enklave Tambang Salido 1682",
            "subtitle": "Rekonstruksi sosial-teknis berbasis arsip VOC",
            "source_archive": "Nationaal Archief, Den Haag",
            "source_access": "Access 1.04.02",
            "source_inventory": "Inventory 7964",
            "dataset_error": True,
            "dataset_issues": issues,
            "summary": None,
            "scenario_snapshot_status": adapter.paths.scenario_snapshot_status,
            "petri_net_status": "Specification in development",
            "petri_net_simulation": "Simulation not yet enabled",
        }
        return render(request, "map_app/riset_enclave_1682.html", context)

    # Get summary and scenario snapshot
    summary = adapter.get_summary()
    scenario_snapshot = adapter.load_scenario_snapshot()
    restraint_evidence = adapter.load_restraint_evidence()
    visibility_explorer = adapter.load_visibility_explorer()
    group_hierarchy_explorer = adapter.load_group_hierarchy_explorer()
    location_topology_explorer = adapter.load_location_topology_explorer()

    context = {
        "title": "Enklave Tambang Salido 1682",
        "subtitle": "Rekonstruksi sosial-teknis berbasis arsip VOC",
        "source_archive": "Nationaal Archief, Den Haag",
        "source_access": "Access 1.04.02",
        "source_inventory": "Inventory 7964",
        "dataset_error": False,
        "dataset_issues": [],
        "summary": summary,
        "restraint_evidence": restraint_evidence,
        "visibility_explorer": visibility_explorer,
        "group_hierarchy_explorer": group_hierarchy_explorer,
        "location_topology_explorer": location_topology_explorer,
        "scenario_snapshot": scenario_snapshot,
        "scenario_snapshot_status": adapter.paths.scenario_snapshot_status,
        "petri_net_status": "Specification in development",
        "petri_net_simulation": "Simulation not yet enabled",
    }
    return render(request, "map_app/riset_enclave_1682.html", context)


@require_safe
@login_required
@never_cache
def signout_confirm(request):
    """Authenticated GET confirmation page submitting a CSRF-protected POST logout."""
    response = render(request, "map_app/signout.html")
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@require_safe
@never_cache
def enclosure_config(request):
    """Authenticated JSON config for static /riset/enclosure/ (never expose CARTO key to anon)."""
    if not request.user.is_authenticated:
        response = JsonResponse({"detail": "Authentication required"}, status=401)
    else:
        response = JsonResponse({"carto_basemap_key": os.getenv("CARTO_BASEMAP_KEY", "")})
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


_GRAPH_V2_MIME = {
    "index.html": "text/html; charset=utf-8",
    "etnografi.html": "text/html; charset=utf-8",
    "surat.html": "text/html; charset=utf-8",
    "styles.css": "text/css; charset=utf-8",
    "app.js": "application/javascript; charset=utf-8",
    "etnografi.js": "application/javascript; charset=utf-8",
    "surat.js": "application/javascript; charset=utf-8",
    "d3.min.js": "application/javascript; charset=utf-8",
    "data/graph_v2_data.json": "application/json; charset=utf-8",
    "data/paksi_pesisir_selatan_v1.geojson": "application/geo+json; charset=utf-8",
    "data/banda_sapuluah_v1.geojson": "application/geo+json; charset=utf-8",
    "data/etnografi_data.json": "application/json; charset=utf-8",
    "data/surat_data.json": "application/json; charset=utf-8",
    "data/paleography_queue.json": "application/json; charset=utf-8",
    "data/nagari_soekoe_crosswalk.json": "application/json; charset=utf-8",
}


def _graph_v2_web_root() -> Path:
    container_dir = Path("/app/data/graph_v2_web")
    if container_dir.is_dir():
        return container_dir.resolve()
    return (Path(__file__).resolve().parents[2] / "tools/graph_v2/web").resolve()


def _serve_graph_v2_file(request, rel_path: str):
    if not request.user.is_authenticated:
        next_url = request.get_full_path()
        if request.META.get("HTTP_X_FORWARDED_PREFIX") == "/atlas":
            next_url = f"/atlas{next_url}"
        return redirect_to_login(next_url, login_url=reverse("login"))
    if rel_path not in _GRAPH_V2_MIME:
        raise Http404("Aset graf tidak tersedia.")
    root = _graph_v2_web_root()
    target = (root / rel_path).resolve()
    if root not in target.parents or not target.is_file():
        raise Http404("Berkas graf tidak ditemukan.")
    response = HttpResponse(target.read_bytes(), content_type=_GRAPH_V2_MIME[rel_path])
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@require_safe
@never_cache
def riset_graf_slash_redirect(request):
    """Redirect /riset/graf (no trailing slash) cleanly to graf/ with query preserved."""
    from django.http import HttpResponseRedirect

    query_string = request.META.get("QUERY_STRING", "")
    target = f"graf/?{query_string}" if query_string else "graf/"
    return HttpResponseRedirect(target, status=308)


@require_safe
@never_cache
def riset_graf_index(request):
    """Authenticated Graf Wilayah–Aktor–Bukti v2 HTML shell."""
    return _serve_graph_v2_file(request, "index.html")


@require_safe
@never_cache
def riset_graf_asset(request, asset_path: str):
    """Authenticated static/data asset allowlist for /riset/graf/."""
    return _serve_graph_v2_file(request, asset_path)


@require_safe
@never_cache
def riset_etnografi_slash_redirect(request):
    """Redirect /riset/etnografi (no trailing slash) cleanly to etnografi/."""
    from django.http import HttpResponseRedirect

    query_string = request.META.get("QUERY_STRING", "")
    target = f"etnografi/?{query_string}" if query_string else "etnografi/"
    return HttpResponseRedirect(target, status=308)


@require_safe
@never_cache
def riset_etnografi_index(request):
    """Authenticated standalone Ethnography HTML shell."""
    return _serve_graph_v2_file(request, "etnografi.html")


@require_safe
@never_cache
def riset_etnografi_asset(request, asset_path: str):
    """Authenticated static/data asset allowlist for /riset/etnografi/."""
    return _serve_graph_v2_file(request, asset_path)


@require_safe
@never_cache
def riset_surat_slash_redirect(request):
    """Redirect /riset/surat (no trailing slash) cleanly to surat/."""
    from django.http import HttpResponseRedirect

    query_string = request.META.get("QUERY_STRING", "")
    target = f"surat/?{query_string}" if query_string else "surat/"
    return HttpResponseRedirect(target)


@require_safe
@never_cache
def riset_surat_index(request):
    """Authenticated standalone SWK Letters Atlas HTML shell."""
    return _serve_graph_v2_file(request, "surat.html")


@require_safe
@never_cache
def riset_surat_asset(request, asset_path: str):
    """Authenticated static/data asset allowlist for /riset/surat/."""
    return _serve_graph_v2_file(request, asset_path)
