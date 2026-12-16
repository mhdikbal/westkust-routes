(() => {
  let DATA = null;
  let CARTO_KEY = "";
  let lastCitation = "";
  let map = null;
  let tileLayer = null;
  let routesLayer = null;
  let portsLayer = null;
  let bandaSapuluahLayer = null;
  let bandaSapuluahGeo = null;
  let routeGeomMod = null;

  const state = {
    activeTab: "peta",
    mapCategory: "ALL",
    mapView: "ocean",
    showBandaSapuluah: true,
    manifestCategory: "ALL",
    manifestSort: "YEAR_ASC",
    manifestSearch: "",
    crossScope: "ALL",
    verdict: "ALL",
    selectedCrossId: null,
    selectedId: null,
    layer: "ALL",
    origin: "ALL",
    corpusSearch: "",
    showHtr: true,
    showVoc7964: true,
    sourceOpen: false,
    theme: "light"
  };

  const $ = (id) => document.getElementById(id);

  const esc = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  function highlight(text, q) {
    const safe = esc(text);
    const term = (q || "").trim();
    if (term.length < 2) return safe;
    const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return safe.replace(new RegExp(`(${escaped})`, "ig"), "<mark>$1</mark>");
  }

  function layerAllowed(layer) {
    if (!state.showHtr && layer === "HTR_UNCHECKED") return false;
    if (!state.showVoc7964 && layer === "VOC_7964_DOCX") return false;
    return true;
  }

  // Exact coordinates aligned with production Atlas (/var/www/salido/dist/js/atlas.js FORT_COORDS)
  // plus wider Indian Ocean slave/cargo transit ports.
  const PORTS = {
    KAAP: { latLng: [-25.9, 39.2], label: "Kaap (Afrika Selatan)", sub: "Keberangkatan ekspedisi Madagaskar" },
    MAURITIUS: { latLng: [-20.16, 57.50], label: "Mauritius", sub: "Transit pasokan & budak (Hazenbergh 1677)" },
    MADAGASKAR: { latLng: [-15.72, 46.32], label: "Teluk Magalage (Madagaskar)", sub: "d'Elisabet 1679 · Sillida 1682 · Djambi 1687" },
    MALABAR_CEYLON: { latLng: [7.50, 79.20], label: "Malabar & Ceylon", sub: "Budak Madura/Malabar (Yselsteyn, Ceylon 1678)" },
    ARAKAN: { latLng: [20.59, 93.19], label: "Arakan (Mrauk-U)", sub: "Pemasok beras & budak ke Batavia (1661, 1663)" },
    BARUS: { latLng: [2.0144566, 98.3993198], label: "Barus", sub: "Jalur kamper & kemenyan Westkust" },
    NIAS: { latLng: [1.10, 97.60], label: "Pulau Nias", sub: "7 kontrak CD 1693 · de Wind 1701 · Residen 1760" },
    AIR_BANGIS: { latLng: [0.1974875, 99.3755554], label: "Air Bangis", sub: "Kontrak CD IV DXLV (1693, fn. 63 Hägerdal)" },
    PADANG: { latLng: [-0.9655545, 100.3538894], label: "Padang", sub: "Hooftcomptoir VOC Westkust" },
    SALIDO: { latLng: [-1.3528370, 100.5599951], label: "Salido & Pulau Cingkuak", sub: "Enklave Tambang Emas VOC & pos Cingkuak", enclave: true },
    INDRAPURA: { latLng: [-2.07, 100.90], label: "Indrapura", sub: "Koridor lada selatan Westkust" },
    JAMBI: { latLng: [-1.0984482, 104.1757178], label: "Jambi", sub: "Casteel van Medenblick (1666)" },
    BATAVIA: { latLng: [-6.1165019, 106.8165121], label: "Batavia (Kasteel & de Bayert)", sub: "Pusat Dagh-Register & faktur cargasoen", hub: true },
    BANDA: { latLng: [-4.52, 129.89], label: "Banda (Neira)", sub: "Wapen van Delft 1636 · Malabar 1661" }
  };

  function resolveWaypoints(m) {
    if (m.manifest_id === "SM-DR1679-ELISABET") return [PORTS.MADAGASKAR.latLng, PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-HTR8488-SILLIDA-1682") return [PORTS.KAAP.latLng, PORTS.MADAGASKAR.latLng, PORTS.PADANG.latLng, PORTS.SALIDO.latLng];
    if (m.manifest_id === "SM-DR1671-SANTLOPER") return [PORTS.KAAP.latLng, PORTS.MADAGASKAR.latLng, PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1677-HASENBERGH-OUT") return [PORTS.BATAVIA.latLng, PORTS.MAURITIUS.latLng, PORTS.MADAGASKAR.latLng];
    if (m.manifest_id === "SM-DR1677-HASENBERGH-RET") return [PORTS.MADAGASKAR.latLng, PORTS.MAURITIUS.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-GM6-DEWIND-1701") return [PORTS.NIAS.latLng, PORTS.PADANG.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1677-DAMACQ" || m.manifest_id === "SM-DR1678-SPARENDAM" || m.manifest_id === "SM-DR1679-WAPENVANDERGOES" || m.manifest_id === "SM-DR1681-GEELEBEER") {
      return [PORTS.PADANG.latLng, PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
    }
    if (m.manifest_id === "SM-DR1663-WAATERHOEN") return [PORTS.KAAP.latLng, PORTS.MADAGASKAR.latLng];
    if (m.manifest_id === "SM-DR1636-WAPENDELFT") return [PORTS.BATAVIA.latLng, PORTS.BANDA.latLng];
    if (m.manifest_id === "SM-DR1661-REMEDIE" || m.manifest_id === "SM-DR1663-ARNEMUYDEN") return [PORTS.ARAKAN.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1666-MEDENBLICK") return [PORTS.JAMBI.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1678-YSELSTEYN" || m.manifest_id === "SM-DR1678-CEYLON") return [PORTS.MALABAR_CEYLON.latLng, PORTS.BATAVIA.latLng];
    return [PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
  }

  // Explicit cross-test pairs linking HTR NA 1.04.02 extractions with printed/VOC7964 corpus baselines
  const HTR_CROSS_PAIRS = [
    {
      cross_id: "HTR-XT-01",
      title: "Jagtje Sillida 1682: Kedatangan 64 penyintas Madagaskar di Padang & Salido",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "ES-HTR-8488-0048",
      htr_summary: "Melaporkan 75 anak muda & perempuan Madagaskar diturunkan sakit di Padang (17 wafat), lalu 64 sisanya diantar Sijlvius ke Berghopman Olitz di tambang emas Salido; menyebut pagger Kaijman dan Lompo.",
      baseline_ids: ["ES-DR1681-SILLIDA-SHIP", "ES-VOC7964-MADA64"],
      baseline_summary: "DR 1681 hlm. 425-426 merekam instruksi Heeren XVII agar yacht Sillida mengambil budak di Madagaskar menuju Sumatra Barat; VOC 7964 (9 Feb 1682) merinci tepat 64 orang (30 volle meijden, 10 halfwasse meijden, 10 volle jongens, 8 halfwasse jongens, 6 cleene kinders)."
    },
    {
      cross_id: "HTR-XT-02",
      title: "Pembukuan nilai kargo & mortalitas pelayaran Sillida 1682 (f 10.509 → f 6.189)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8488-0403",
      htr_summary: "Mencatat 236 budak Madagaskar dibeli seharga f 10.509:4:5, hanya 139 tiba hidup Feb 1682 senilai f 6.189:15:- (41,1% wafat di laut), dan sekitar separuhnya meninggal lagi hingga Juli; mencatat juga krisis pangan Baros-Nias.",
      baseline_ids: ["ES-DR1679-MADAGASCAR", "ES-VOC7964-MADA64"],
      baseline_summary: "Menunjukkan pola mortalitas pelayaran yang sejajar dengan ekspedisi korpus cetak sebelumnya (d'Elisabet DR 1679: 114 dibeli, 65 tiba hidup di Padang = 43,0% wafat di laut). Wajib cek scan sebelum memakai angka f 10.509 dalam model kuantitatif."
    },
    {
      cross_id: "HTR-XT-03",
      title: "Taksonomi etnis bawah tanah Salido 1685 ('el master'/'massrs' vs Niassers & Caffers)",
      verdict: "PERLU_KEPUTUSAN_PENELITI",
      htr_id: "ES-HTR-8490-0270",
      htr_summary: "Laporan dari dalam tambang Salido membandingkan 'el master'/'massrs' (sangat mudah dilatih bekerja tambang), kekurangan 'bequaame niassers', 'Madagascaaren' bertubuh kekar namun takut terowongan, dan 'Caffers' yang cakap menjadi pandai besi.",
      baseline_ids: ["ES-DR1681-MINETAX"],
      baseline_summary: "DR 1681 hlm. 68-69 (Pit de Jonge & Dr. Grim) menolak Melayu, Malabar ('Mallahaarse'), Makassar/Timur serta menilai Madagaskar mahal/mortalitas tinggi dan Nias berguna namun sukar didapat. Pembacaan kata HTR 'el master'/'massrs' sengaja ditahan sampai verifikasi scan."
    },
    {
      cross_id: "HTR-XT-04",
      title: "Kelahiran di dalam enklave & mortalitas di siekenhuijs Salido (1690/1691)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8494-0338",
      htr_summary: "Catatan bulanan tambang Salido (ult. Jul 1690) merekam kelahiran bayi laki-laki dari perempuan Madagaskar ('madagaskerse meyt'), 20-30 orang sakit, dan wafatnya budak Nias di siekenhuijs.",
      baseline_ids: ["ES-GM5-SALIDO-1687"],
      baseline_summary: "Korpus cetak GM V (1687 hlm. 136) mencatat kategori 90 impoten/sakit dan 70 anak di Salido; HTR 8494 memperlihatkan bagaimana kategori anak dan sakit berlangsung di tingkat harian enclave (belum diperiksa scan)."
    },
    {
      cross_id: "HTR-XT-05",
      title: "Kerja upahan Melayu & Nias memperbaiki jalan pagger Salido (Agustus 1732)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8520-0142",
      htr_summary: "Mencatat pembagian upah bagi 'maleijts en niasse arbeijders' bersama pekerja kontrak/sewa untuk memperbaiki jalan dari Sillida hingga ke dalam pagger.",
      baseline_ids: ["ES-PB4-NIAS-MENSCHENVLEYS-1732", "ES-PB3-HOOFD-SILIDA-1679"],
      baseline_summary: "Sezaman dengan larangan Plakaatboek IV (10 Mei 1732) atas penyelundupan budak Nias ('menschenvleys') memakai kapal patroli Padang, menunjukkan koeksistensi kerja paksa dan buruh upahan Nias pada dekade 1730-an."
    },
    {
      cross_id: "HTR-XT-06",
      title: "Kedatangan budak Madagaskar 1738 menghentikan pembelian budak Nias (32 rd)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8535-0096",
      htr_summary: "Kedatangan 'madagaskorse slaeven' pada Jan 1738 langsung dipakai menghentikan pembelian budak Nias (hanya 3 orang terbawa @ 32 rd) dan memberhentikan buruh upahan bendungan serta parit pagger.",
      baseline_ids: ["ES-GM7-NIAS-EIC-1719", "ES-CD6-NATAL-NIAS-1760"],
      baseline_summary: "Memperlihatkan keterlanjutan sirkuit Madagaskar-Nias melampaui batas korpus cetak HTR/GM hingga abad ke-18 sebelum pos residen Nias di CD VI (1760)."
    }
  ];

  async function init() {
    const [encRes, cfgRes, geoRes, geomMod] = await Promise.all([
      fetch("/api/enclosure").then((r) => (r.ok ? r : fetch("/data/enclosure_data.json"))).then((r) => r.json()),
      fetch("/api/config").then((r) => (r.ok ? r.json() : {})).catch(() => ({})),
      fetch("/data/banda_sapuluah_v1.geojson").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      import("/js/atlas-route-geometry.mjs").catch(() => null)
    ]);
    DATA = encRes;
    CARTO_KEY = (cfgRes && cfgRes.carto_basemap_key) || "";
    bandaSapuluahGeo = geoRes;
    routeGeomMod = geomMod;

    initLeafletMap();
    renderAll();
    bindEvents();
    document.body.dataset.ready = "1";
  }

  function applyCartoBasemap() {
    if (!map || !window.L) return;
    if (tileLayer) map.removeLayer(tileLayer);
    const styleName = state.theme === "dark" ? "dark_all" : "light_all";
    const keySuffix = CARTO_KEY ? `?key=${encodeURIComponent(CARTO_KEY)}` : "";
    const url = `https://{s}.basemaps.cartocdn.com/${styleName}/{z}/{x}/{y}{r}.png${keySuffix}`;
    tileLayer = window.L.tileLayer(url, {
      attribution: "&copy; <a href='https://carto.com/'>CARTO</a> &copy; OpenStreetMap contributors",
      subdomains: "abcd",
      maxZoom: 19
    }).addTo(map);
  }

  function initLeafletMap() {
    const el = $("leafletMap");
    if (!el || !window.L) {
      if (el) {
        el.innerHTML = `<div style="padding:18px;color:var(--muted)">Peta Leaflet membutuhkan akses CDN Leaflet/CARTO; gunakan daftar pelayaran di sebelah kanan untuk melihat rute &amp; faktur.</div>`;
      }
      return;
    }
    map = window.L.map("leafletMap", {
      center: [-4.0, 86.0],
      zoom: 4,
      zoomControl: true
    });
    applyCartoBasemap();
    routesLayer = window.L.layerGroup().addTo(map);
    portsLayer = window.L.layerGroup().addTo(map);
    bandaSapuluahLayer = window.L.layerGroup().addTo(map);

    if (bandaSapuluahGeo) {
      window.L.geoJSON(bandaSapuluahGeo, {
        style: () => ({
          color: "#9e2a35",
          weight: 2.2,
          opacity: 0.78,
          dashArray: "5 4"
        }),
        pointToLayer: (feature, latlng) =>
          window.L.circleMarker(latlng, {
            radius: 4.5,
            color: "#9e2a35",
            weight: 1.5,
            fillColor: "#fff",
            fillOpacity: 0.95
          }),
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          const title = p.label_supplied || p.label || "Banda Sapuluah";
          const note = p.geometry_semantics === "NONBOUNDARY_CONTEXT_LINE"
            ? `${title} (koridor konteks peneliti — bukan batas kedaulatan)`
            : `${title} (${p.place_id || "Banda X"} · ${p.port_status || "konteks"})`;
          layer.bindTooltip(note, { direction: "top" });
        }
      }).addTo(bandaSapuluahLayer);
    }

    map.on("zoomend", () => drawLeafletRoutesAndPorts());
    setTimeout(() => map.invalidateSize(), 120);
  }

  function setMapView(view) {
    state.mapView = view;
    document.querySelectorAll("#mapViewPresets .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
    if (!map) return;
    if (view === "salido") {
      map.setView([-1.38, 100.60], 9);
    } else {
      map.setView([-4.0, 86.0], 4);
    }
  }

  function drawLeafletRoutesAndPorts() {
    const manifests = filteredManifests(state.mapCategory, "");
    $("mapVoyageCount").textContent = `${manifests.length} pelayaran tampil`;

    $("mapVoyageList").innerHTML = manifests
      .map((m) => {
        const active = state.selectedId === m.manifest_id ? "active" : "";
        const slavesTag = m.enslaved_in_cargo_count > 0 ? ` · ${m.enslaved_in_cargo_count} budak` : "";
        return `<button type="button" class="voyage-item ${active}" data-mid="${esc(m.manifest_id)}">
          <div class="v-top">
            <strong>${esc(m.year)} · <i>${esc(m.ship_name)}</i></strong>
            <span class="loc">${esc(m.cargo_value_raw.split(" (")[0])}</span>
          </div>
          <div class="v-sub">${esc(m.route_from)} → ${esc(m.route_to)}${esc(slavesTag)}</div>
        </button>`;
      })
      .join("");

    if (!map || !window.L || !routesLayer || !portsLayer) return;
    routesLayer.clearLayers();
    portsLayer.clearLayers();

    if (bandaSapuluahLayer) {
      if (state.showBandaSapuluah && !map.hasLayer(bandaSapuluahLayer)) map.addLayer(bandaSapuluahLayer);
      if (!state.showBandaSapuluah && map.hasLayer(bandaSapuluahLayer)) map.removeLayer(bandaSapuluahLayer);
    }

    // Group parallel corridors cleanly using Atlas route-geometry algorithm
    const corridorGroups = new Map();
    manifests.forEach((m) => {
      const wps = resolveWaypoints(m);
      const key = routeGeomMod
        ? routeGeomMod.corridorKey(wps[0].join(","), wps[wps.length - 1].join(","))
        : `${wps[0]}|${wps[wps.length - 1]}`;
      if (!corridorGroups.has(key)) corridorGroups.set(key, []);
      corridorGroups.get(key).push({ m, wps });
    });

    corridorGroups.forEach((items) => {
      items.forEach(({ m, wps }, idx) => {
        const color =
          m.manifest_category === "WESTKUST_EXTRACTION_CARGO"
            ? "#7c4120"
            : m.manifest_category === "SLAVE_PROCUREMENT_CARGO"
              ? "#3f507a"
              : m.source_layer === "HTR_UNCHECKED"
                ? "#8f4f00"
                : "#1b4d3e";
        const selected = state.selectedId === m.manifest_id;
        const dim = state.selectedId && state.selectedId.startsWith("SM-") && !selected;
        const geom = routeGeomMod && typeof routeGeomMod.buildDisplayPath === "function"
          ? routeGeomMod.buildDisplayPath(map, wps, m.manifest_id, idx, items.length, {
              curvature: 0.04,
              maxCurvePx: 18,
              maxParallelSpreadPx: 16
            })
          : { latLngs: wps, arrow: null };

        const line = window.L.polyline(geom.latLngs, {
          color,
          weight: selected ? 3.4 : 2.1,
          opacity: dim ? 0.2 : selected ? 0.98 : 0.78,
          dashArray: m.source_layer === "HTR_UNCHECKED" ? "6 4" : null
        }).addTo(routesLayer);

        line.bindTooltip(
          `<strong>${m.year} · ${esc(m.ship_name)}</strong><br>${esc(m.route_from)} → ${esc(m.route_to)}<br>${esc(m.cargo_value_raw.split(" (")[0])}`,
          { sticky: true }
        );
        line.on("click", () => showManifestSource(m.manifest_id));

        if (geom.arrow && !dim) {
          const icon = window.L.divIcon({
            className: "route-direction-marker",
            html: `<span class="route-direction-chevron" style="--route-color:${color};transform:rotate(${geom.arrow.angle.toFixed(1)}deg)">›</span>`,
            iconSize: [18, 18],
            iconAnchor: [9, 9]
          });
          window.L.marker(geom.arrow.latLng, { icon, interactive: false, keyboard: false }).addTo(routesLayer);
        }
      });
    });

    Object.entries(PORTS).forEach(([key, pt]) => {
      const color = pt.enclave ? "#9e2a35" : pt.hub ? "#1b4d3e" : "#274c5e";
      const marker = window.L.circleMarker(pt.latLng, {
        radius: pt.enclave ? 7.5 : pt.hub ? 6.5 : 5,
        color: "#ffffff",
        weight: 1.6,
        fillColor: color,
        fillOpacity: 0.95
      }).addTo(portsLayer);

      if (pt.enclave || pt.hub || key === "NIAS" || key === "MADAGASKAR" || key === "MALABAR_CEYLON" || key === "ARAKAN") {
        marker.bindTooltip(pt.label, {
          permanent: map.getZoom() >= 4,
          direction: pt.enclave ? "left" : "top",
          className: "enc-port-label"
        });
      } else {
        marker.bindTooltip(`<strong>${esc(pt.label)}</strong><br>${esc(pt.sub)}`, { direction: "top" });
      }

      marker.on("click", () => {
        const match = manifests.find((m) => resolveWaypoints(m).some((w) => w[0] === pt.latLng[0] && w[1] === pt.latLng[1]));
        if (match) showManifestSource(match.manifest_id);
      });
    });
  }

  function renderAll() {
    renderHeaderStats();
    drawLeafletRoutesAndPorts();
    renderManifestTable();
    renderCrossTest();
    renderDemographySvg();
    renderAttritionSvg();
    renderPotretLists();
    renderCorpusTable();
  }

  function renderHeaderStats() {
    const s = DATA.summary;
    const totalSlaves = (DATA.ship_manifests || []).reduce((a, m) => a + (m.enslaved_in_cargo_count || 0), 0);
    const totalCross = s.total_claims + HTR_CROSS_PAIRS.length;
    $("stats").textContent = `${s.total_evidence} korpus · ${s.total_ship_manifests || 0} faktur kapal (${totalSlaves} budak) · ${totalCross} uji silang (Literatur & HTR)`;
    $("epistemicNote").textContent = "Potret 1681 (214), 1682 (244+64), dan 1687 (510+90+70) terpisah; HTR NA 1.04.02 dipisahkan dari korpus cetak.";
  }

  function filteredManifests(catFilter, searchTerm) {
    const q = (searchTerm || "").trim().toLowerCase();
    const list = (DATA.ship_manifests || []).filter((m) => {
      if (!layerAllowed(m.source_layer)) return false;
      if (catFilter !== "ALL" && m.manifest_category !== catFilter) return false;
      if (q) {
        const hay = `${m.manifest_id} ${m.ship_name} ${m.route_from} ${m.route_to} ${m.cargo_value_raw} ${m.cargo_items_summary} ${m.enslaved_in_cargo_note} ${m.verbatim_quote}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    list.sort((a, b) => {
      if (state.manifestSort === "GUILDERS_DESC") return b.cargo_guilders_approx - a.cargo_guilders_approx || a.year - b.year;
      if (state.manifestSort === "SLAVES_DESC") return b.enslaved_in_cargo_count - a.enslaved_in_cargo_count || a.year - b.year;
      return a.year - b.year || a.manifest_id.localeCompare(b.manifest_id);
    });
    return list;
  }

  function renderManifestTable() {
    const rows = filteredManifests(state.manifestCategory, state.manifestSearch);
    $("manifestMeta").textContent = `${rows.length} dari ${(DATA.ship_manifests || []).length} faktur`;
    if (!rows.length) {
      $("manifestTableBody").innerHTML = `<tr><td colspan="6" class="muted">Tidak ada faktur kapal yang cocok.</td></tr>`;
      return;
    }
    $("manifestTableBody").innerHTML = rows
      .map((m) => {
        const active = state.selectedId === m.manifest_id ? "active" : "";
        return `<tr class="clickable ${active}" data-mid="${esc(m.manifest_id)}">
          <td><strong>${esc(m.year)}</strong><div class="loc">${esc(m.date_label)}</div></td>
          <td>${highlight(m.ship_type, state.manifestSearch)} <i><strong>${highlight(m.ship_name, state.manifestSearch)}</strong></i><div class="loc">${esc(m.manifest_category)}</div></td>
          <td>${highlight(m.route_from, state.manifestSearch)} → ${highlight(m.route_to, state.manifestSearch)}</td>
          <td class="num">${highlight(m.cargo_value_raw.split(" (")[0], state.manifestSearch)}</td>
          <td class="num">${m.enslaved_in_cargo_count > 0 ? `<strong>${m.enslaved_in_cargo_count}</strong>` : "0"}</td>
          <td>
            <span class="badge layer-${esc(m.source_layer)}">${esc(m.source_layer)}</span>
            ${highlight(m.cargo_items_summary, state.manifestSearch)}
            <div class="loc">${esc(m.source_citation)} · ${esc(m.file_path)}:${m.line_start}-${m.line_end}</div>
          </td>
        </tr>`;
      })
      .join("");
  }

  function buildUnifiedCrossItems() {
    const lit = (DATA.claims || []).map((c) => ({
      id: c.claim_id,
      scope: "LITERATUR_CETAK",
      scopeLabel: "Hägerdal (2024) × VOC",
      title: c.hagerdal_theme,
      verdict: c.verdict,
      leftHeading: "Tesis Jurnal Hägerdal (2024)",
      leftBody: c.hagerdal_claim,
      leftLoc: c.hagerdal_locator,
      rightHeading: "Uji Silang Korpus Primer VOC / HTR",
      rightBody: c.corpus_test_summary,
      evidenceIds: c.supporting_evidence_ids
    }));

    const htrItems = state.showHtr
      ? HTR_CROSS_PAIRS.map((h) => ({
          id: h.cross_id,
          scope: "KORPUS_HTR",
          scopeLabel: "HTR NA 1.04.02 × Korpus Cetak",
          title: h.title,
          verdict: h.verdict,
          leftHeading: "Transkrip HTR NA 1.04.02 (HTR_UNCHECKED)",
          leftBody: h.htr_summary,
          leftLoc: `ID HTR: ${h.htr_id} · Status wajib periksa citra scan`,
          rightHeading: "Padanan Korpus Cetak / Model VOC 7964",
          rightBody: h.baseline_summary,
          evidenceIds: [h.htr_id, ...h.baseline_ids]
        }))
      : [];

    return [...lit, ...htrItems];
  }

  function renderCrossTest() {
    const all = buildUnifiedCrossItems();
    const rows = all.filter((x) => {
      if (state.crossScope !== "ALL" && x.scope !== state.crossScope) return false;
      if (state.verdict !== "ALL" && x.verdict !== state.verdict) return false;
      return true;
    });
    $("crossMeta").textContent = `${rows.length} dari ${all.length} entri uji silang`;
    if (!rows.some((r) => r.id === state.selectedCrossId) && rows.length) {
      state.selectedCrossId = rows[0].id;
    }

    $("crossListPane").innerHTML = rows.length
      ? rows
          .map((c) => {
            const active = state.selectedCrossId === c.id ? "active" : "";
            return `<button type="button" class="claim-nav-btn ${active}" data-xid="${esc(c.id)}">
              <div style="display:flex;justify-content:space-between;gap:6px;align-items:center">
                <code>${esc(c.id)}</code>
                <span class="badge verdict-${esc(c.verdict)}">${esc(c.verdict)}</span>
              </div>
              <div style="margin-top:4px;font-weight:600;font-size:12.5px">${esc(c.title)}</div>
              <div class="loc" style="margin-top:2px">${esc(c.scopeLabel)}</div>
            </button>`;
          })
          .join("")
      : `<div style="padding:12px" class="muted">Tidak ada entri uji silang yang cocok.</div>`;

    const sel = rows.find((c) => c.id === state.selectedCrossId) || rows[0];
    if (!sel) {
      $("crossDetailPane").innerHTML = `<p class="muted">Pilih entri di sebelah kiri untuk membaca perbandingan uji silang.</p>`;
      return;
    }
    const chips = sel.evidenceIds
      .map((id) => {
        const cls = id.startsWith("ES-HTR-") ? "ev-link-btn htr-chip" : "ev-link-btn";
        return `<button type="button" class="${cls}" data-eid="${esc(id)}">${esc(id)}</button>`;
      })
      .join("");

    $("crossDetailPane").innerHTML = `
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center">
        <div><code>${esc(sel.id)}</code> · <span class="loc">${esc(sel.scopeLabel)}</span> · <strong>${esc(sel.title)}</strong></div>
        <span class="badge verdict-${esc(sel.verdict)}">${esc(sel.verdict)}</span>
      </div>
      <div class="claim-compare-grid">
        <div class="compare-col">
          <h4>${esc(sel.leftHeading)}</h4>
          <p style="margin:0 0 8px">${esc(sel.leftBody)}</p>
          <div class="loc">${esc(sel.leftLoc)}</div>
        </div>
        <div class="compare-col">
          <h4>${esc(sel.rightHeading)}</h4>
          <p style="margin:0 0 8px">${esc(sel.rightBody)}</p>
          <div class="loc">Sumber penopang (klik untuk buka kutipan di Panel Sumber):</div>
          <div>${chips}</div>
        </div>
      </div>`;
  }

  function renderDemographySvg() {
    const sn = DATA.snapshots;
    const rows = [
      {
        y: 28,
        title: "Feb 1681 (DR 1681)",
        eid: "ES-DR1681-MINETAX",
        segs: [
          { v: sn.dr_1681.enslaved_total, c: "var(--cetak)", l: `${sn.dr_1681.enslaved_total} budak` },
          { v: sn.dr_1681.europeans_and_guards, c: "var(--gold)", l: `${sn.dr_1681.europeans_and_guards} Eropa/militer` }
        ]
      },
      {
        y: 82,
        title: "Jan+Feb 1682 (VOC 7964)",
        eid: "ES-VOC7964-244",
        segs: [
          { v: sn.salido_1682.total_base_jan_1682, c: "var(--voc)", l: `${sn.salido_1682.total_base_jan_1682} dasar Jan` },
          { v: sn.salido_1682.madagascar_feb_1682, c: "var(--cetak)", l: `+${sn.salido_1682.madagascar_feb_1682} Sillida Feb` }
        ]
      },
      {
        y: 136,
        title: "Des 1687 (GM V)",
        eid: "ES-GM5-SALIDO-1687",
        segs: [
          { v: sn.gm5_1687.working_slaves, c: "var(--sea)", l: `${sn.gm5_1687.working_slaves} pekerja` },
          { v: sn.gm5_1687.impotent_or_sick, c: "var(--warn)", l: `${sn.gm5_1687.impotent_or_sick} sakit` },
          { v: sn.gm5_1687.children, c: "var(--muted)", l: `${sn.gm5_1687.children} anak` }
        ]
      }
    ];

    const scale = (v) => Math.round((v / 700) * 290);
    const body = rows
      .map((r) => {
        let cx = 160;
        const rects = r.segs
          .map((s) => {
            const bw = Math.max(8, scale(s.v));
            const out = `<rect x="${cx}" y="${r.y}" width="${bw}" height="20" rx="2" fill="${s.c}" />`;
            cx += bw + 2;
            return out;
          })
          .join("");
        return `<g style="cursor:pointer" data-eid="${r.eid}">
          <text x="4" y="${r.y + 14}" font-size="11.5" font-weight="600" fill="var(--ink)">${esc(r.title)}</text>
          ${rects}
          <text x="${cx + 6}" y="${r.y + 14}" font-size="10.5" font-family="ui-monospace, monospace" fill="var(--muted)">${esc(r.segs.map((s) => s.l).join(" · "))}</text>
        </g>`;
      })
      .join("");

    $("demographySvgWrap").innerHTML = `<svg viewBox="0 0 600 176" xmlns="http://www.w3.org/2000/svg">
      <text x="160" y="13" font-size="10" font-family="ui-monospace, monospace" fill="var(--warn)">TIAP POTRET TERPISAH — KLIK BARIS UNTUK BUKA KUTIPAN</text>
      ${body}
      <line x1="4" y1="64" x2="596" y2="64" stroke="var(--line-strong)" stroke-dasharray="4 4" />
      <line x1="4" y1="118" x2="596" y2="118" stroke="var(--line-strong)" stroke-dasharray="4 4" />
    </svg>`;
  }

  function renderAttritionSvg() {
    const va = DATA.voyage_attrition || [];
    const body = va
      .map((item, i) => {
        const y = 26 + i * 52;
        const tot = Math.round((item.purchased / 245) * 280);
        const surv = Math.round((item.survived_arrival / 245) * 280);
        const isHtr = item.verification_status !== "KORPUS_CETAK";
        return `<g>
          <text x="4" y="${y}" font-size="11" font-weight="600" fill="${isHtr ? "var(--htr)" : "var(--ink)"}">${esc(item.label)}</text>
          <rect x="4" y="${y + 6}" width="${tot}" height="15" rx="2" fill="${isHtr ? "var(--htr)" : "var(--warn)"}" opacity="0.85" />
          <rect x="4" y="${y + 6}" width="${surv}" height="15" rx="2" fill="var(--cetak)" />
          <text x="${tot + 8}" y="${y + 17}" font-size="10.5" font-family="ui-monospace, monospace" fill="var(--muted)">${esc(item.death_rate_label)}</text>
        </g>`;
      })
      .join("");

    $("attritionSvgWrap").innerHTML = `<svg viewBox="0 0 600 182" xmlns="http://www.w3.org/2000/svg">
      <rect x="4" y="4" width="9" height="9" fill="var(--cetak)" /><text x="17" y="12" font-size="10" fill="var(--muted)">Tiba hidup</text>
      <rect x="86" y="4" width="9" height="9" fill="var(--warn)" /><text x="99" y="12" font-size="10" fill="var(--muted)">Wafat di laut (cetak)</text>
      <rect x="218" y="4" width="9" height="9" fill="var(--htr)" /><text x="231" y="12" font-size="10" fill="var(--htr)">HTR_UNCHECKED (belum cek scan)</text>
      ${body}
    </svg>`;
  }

  function renderPotretLists() {
    const sn = DATA.snapshots;
    $("madaCohorts").innerHTML = sn.salido_1682.madagascar_cohorts
      .map((g) => `<span class="cohort-item">${esc(g.label)}: <b>${g.count}</b> (${esc(g.sex_category)})</span>`)
      .join("");

    const ordRows = DATA.evidence.filter(
      (e) => e.source_layer === "PB_CETAK" || (e.source_layer === "CD_CETAK" && e.origin_group === "WESTKUST_ENCLOSURE_REGIME")
    );
    $("ordinanceList").innerHTML = ordRows
      .map(
        (e) => `<li><strong>${esc(e.year)} (${esc(e.source_citation)}):</strong> ${esc(e.analytical_summary)} <span class="loc">[${esc(e.headcount_note)}]</span></li>`
      )
      .join("");

    $("locationChips").innerHTML = sn.salido_1682.locations
      .filter((l) => l.location_id)
      .slice(0, 14)
      .map((l) => `<span class="cohort-item" title="${esc(l.location_type)}">${esc(l.label)}</span>`)
      .join("");
  }

  function renderCorpusTable() {
    const q = state.corpusSearch.trim().toLowerCase();
    const rows = DATA.evidence.filter((e) => {
      if (!layerAllowed(e.source_layer)) return false;
      if (state.layer !== "ALL" && e.source_layer !== state.layer) return false;
      if (state.origin !== "ALL" && e.origin_group !== state.origin) return false;
      if (q) {
        const hay = `${e.evidence_id} ${e.verbatim_quote} ${e.analytical_summary} ${e.source_citation} ${e.place_context}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("corpusMeta").textContent = `${rows.length} dari ${DATA.evidence.length} baris`;
    $("evidenceBody").innerHTML = rows
      .map((e) => {
        const active = state.selectedId === e.evidence_id ? "active" : "";
        return `<tr class="clickable ${active}" data-eid="${esc(e.evidence_id)}">
          <td><strong>${esc(e.year)}</strong><div class="loc">${esc(e.date_label)}</div><div class="loc">${esc(e.date_type)}</div></td>
          <td><span class="badge layer-${esc(e.source_layer)}">${esc(e.source_layer)}</span><div class="loc">${esc(e.verification_status)}</div></td>
          <td><code>${esc(e.origin_group)}</code><div class="loc">${highlight(e.place_context, state.corpusSearch)}</div></td>
          <td>${highlight(e.analytical_summary, state.corpusSearch)}<div class="loc"><b>${esc(e.headcount_note)}</b></div></td>
          <td><p class="quote">"${highlight(e.verbatim_quote, state.corpusSearch)}"</p><div class="loc">${esc(e.source_citation)} · ${esc(e.file_path)}:${e.line_start}-${e.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function openSourcePanel(id, title, html, citation) {
    state.selectedId = id;
    state.sourceOpen = true;
    lastCitation = citation;
    $("sourceTitle").textContent = title;
    $("sourceBody").innerHTML = html;
    $("copyStatus").textContent = "";
    $("btnCopyCitation").disabled = false;
    $("sourcePanel").hidden = false;
    $("workspaceLayout").classList.add("has-source");
    $("btn-toggle-source").setAttribute("aria-pressed", "true");
    drawLeafletRoutesAndPorts();
    renderManifestTable();
    renderCorpusTable();
    if (map) setTimeout(() => map.invalidateSize(), 60);
  }

  function closeSourcePanel() {
    state.sourceOpen = false;
    $("sourcePanel").hidden = true;
    $("workspaceLayout").classList.remove("has-source");
    $("btn-toggle-source").setAttribute("aria-pressed", "false");
    if (map) setTimeout(() => map.invalidateSize(), 60);
  }

  function showEvidenceSource(eid) {
    const ev = DATA.evidence.find((x) => x.evidence_id === eid);
    if (!ev) return;
    const warn =
      ev.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Teks mesin NA 1.04.02 ini belum diperiksa terhadap citra scan asli.</div>`
        : ev.source_layer === "VOC_7964_DOCX"
          ? `<div class="source-warn"><b>DOCX_TIDAK_DIPERIKSA:</b> Model mikro-arsip <code>VOC 7964</code>; terpisah dari korpus cetak Batavia.</div>`
          : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(ev.evidence_id)}</code>
        <span class="badge layer-${esc(ev.source_layer)}">${esc(ev.source_layer)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Tanggal:</strong> ${esc(ev.date_label)} (${esc(ev.date_type)})<br><strong>Tempat:</strong> ${esc(ev.place_context)}</div>
      <div class="source-kv"><strong>Ringkasan:</strong> ${esc(ev.analytical_summary)}<br><strong>Catatan angka/norma:</strong> ${esc(ev.headcount_note)}</div>
      <div class="source-quote">"${esc(ev.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(ev.source_citation)}<br>Berkas: <code>${esc(ev.file_path)}:${ev.line_start}-${ev.line_end}</code></div>`;
    openSourcePanel(ev.evidence_id, `${ev.evidence_id} (${ev.year})`, html, `${ev.source_citation} [${ev.file_path}:${ev.line_start}-${ev.line_end}]`);
  }

  function showManifestSource(mid) {
    const m = (DATA.ship_manifests || []).find((x) => x.manifest_id === mid);
    if (!m) return;
    const warn =
      m.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Pembukuan kapal <i>${esc(m.ship_name)}</i> ini berasal dari ekstrak HTR belum terverifikasi scan.</div>`
        : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(m.manifest_id)}</code>
        <span class="badge layer-${esc(m.source_layer)}">${esc(m.source_layer)}</span>
        <span class="badge">${esc(m.manifest_category)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Kapal:</strong> ${esc(m.ship_type)} <i>${esc(m.ship_name)}</i><br><strong>Rute:</strong> ${esc(m.route_from)} → ${esc(m.route_to)}<br><strong>Tanggal:</strong> ${esc(m.date_label)}</div>
      <div class="source-kv"><strong>Nilai Faktur:</strong> <code>${esc(m.cargo_value_raw)}</code><br><strong>Budak di Kargo:</strong> ${esc(m.enslaved_in_cargo_count)} (${esc(m.enslaved_in_cargo_note)})</div>
      <div class="source-kv"><strong>Isi Muatan:</strong> ${esc(m.cargo_items_summary)}</div>
      <div class="source-quote">"${esc(m.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(m.source_citation)}<br>Berkas: <code>${esc(m.file_path)}:${m.line_start}-${m.line_end}</code></div>`;
    openSourcePanel(
      m.manifest_id,
      `${m.ship_type} ${m.ship_name} (${m.year})`,
      html,
      `${m.ship_type} ${m.ship_name} (${m.date_label}) — ${m.source_citation} [${m.file_path}:${m.line_start}-${m.line_end}]`
    );
  }

  function switchTab(tabName) {
    state.activeTab = tabName;
    document.querySelectorAll(".top-tabs .tab-btn").forEach((b) => {
      const on = b.dataset.tab === tabName;
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.querySelectorAll(".tab-panel").forEach((p) => {
      p.hidden = p.id !== `panel-${tabName}`;
    });
    if (tabName === "peta" && map) {
      setTimeout(() => {
        map.invalidateSize();
        drawLeafletRoutesAndPorts();
      }, 60);
    }
  }

  function bindEvents() {
    document.querySelector(".top-tabs").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-tab]");
      if (btn) switchTab(btn.dataset.tab);
    });

    $("btn-toggle-source").addEventListener("click", () => {
      if (state.sourceOpen) closeSourcePanel();
      else {
        $("sourcePanel").hidden = false;
        state.sourceOpen = true;
        $("workspaceLayout").classList.add("has-source");
        $("btn-toggle-source").setAttribute("aria-pressed", "true");
        if (map) setTimeout(() => map.invalidateSize(), 60);
      }
    });

    $("btnCloseSource").addEventListener("click", closeSourcePanel);
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && state.sourceOpen) closeSourcePanel();
    });

    $("btnCopyCitation").addEventListener("click", async () => {
      if (!lastCitation) return;
      try {
        await navigator.clipboard.writeText(lastCitation);
        $("copyStatus").textContent = "Sitasi disalin";
      } catch {
        $("copyStatus").textContent = lastCitation;
      }
    });

    $("btn-theme").addEventListener("click", () => {
      state.theme = state.theme === "light" ? "dark" : "light";
      document.documentElement.dataset.theme = state.theme === "dark" ? "dark" : "";
      $("btn-theme").textContent = state.theme === "dark" ? "Terang" : "Gelap";
      applyCartoBasemap();
    });

    $("toggleHtr").addEventListener("change", (ev) => {
      state.showHtr = ev.target.checked;
      renderAll();
    });
    $("toggleVoc7964").addEventListener("change", (ev) => {
      state.showVoc7964 = ev.target.checked;
      renderAll();
    });

    $("mapCatFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-mcat]");
      if (!btn) return;
      state.mapCategory = btn.dataset.mcat;
      document.querySelectorAll("#mapCatFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      drawLeafletRoutesAndPorts();
    });

    $("mapViewPresets").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-view]");
      if (btn) setMapView(btn.dataset.view);
    });

    $("toggleBandaSapuluah").addEventListener("change", (ev) => {
      state.showBandaSapuluah = ev.target.checked;
      drawLeafletRoutesAndPorts();
    });

    $("mapVoyageList").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-mid]");
      if (btn) showManifestSource(btn.dataset.mid);
    });

    $("manifestSearch").addEventListener("input", (ev) => {
      state.manifestSearch = ev.target.value;
      renderManifestTable();
    });
    $("manifestCatSelect").addEventListener("change", (ev) => {
      state.manifestCategory = ev.target.value;
      renderManifestTable();
    });
    $("manifestSort").addEventListener("change", (ev) => {
      state.manifestSort = ev.target.value;
      renderManifestTable();
    });
    $("manifestTableBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-mid]");
      if (tr) showManifestSource(tr.dataset.mid);
    });

    $("crossScopeFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-scope]");
      if (!btn) return;
      state.crossScope = btn.dataset.scope;
      document.querySelectorAll("#crossScopeFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      renderCrossTest();
    });
    $("verdictSelect").addEventListener("change", (ev) => {
      state.verdict = ev.target.value;
      renderCrossTest();
    });
    $("crossListPane").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-xid]");
      if (!btn) return;
      state.selectedCrossId = btn.dataset.xid;
      renderCrossTest();
    });
    $("crossDetailPane").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-eid]");
      if (btn) showEvidenceSource(btn.dataset.eid);
    });

    $("demographySvgWrap").addEventListener("click", (ev) => {
      const g = ev.target.closest("[data-eid]");
      if (g) showEvidenceSource(g.dataset.eid);
    });

    $("corpusSearch").addEventListener("input", (ev) => {
      state.corpusSearch = ev.target.value;
      renderCorpusTable();
    });
    $("layerFilter").addEventListener("change", (ev) => {
      state.layer = ev.target.value;
      renderCorpusTable();
    });
    $("originFilter").addEventListener("change", (ev) => {
      state.origin = ev.target.value;
      renderCorpusTable();
    });
    $("evidenceBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-eid]");
      if (tr) showEvidenceSource(tr.dataset.eid);
    });
  }

  init().catch((err) => {
    $("stats").textContent = "Gagal memuat data: " + err;
  });
})();
