(() => {
  let DATA = null;
  let lastCitation = "";

  const state = {
    activeTab: "peta",
    mapCategory: "ALL",
    manifestCategory: "ALL",
    manifestSort: "YEAR_ASC",
    manifestSearch: "",
    verdict: "ALL",
    selectedClaimId: null,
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

  function formatGuilders(n) {
    return "f " + Number(n || 0).toLocaleString("id-ID");
  }

  // Real equirectangular projection: Lon 38°E..132°E, Lat -28°S..+24°N
  const MAP_W = 920;
  const MAP_H = 500;
  function proj(lon, lat) {
    const x = ((lon - 38) / (132 - 38)) * 844 + 40;
    const y = ((24 - lat) / 52) * 432 + 30;
    return [Math.round(x * 10) / 10, Math.round(y * 10) / 10];
  }
  function polyPath(coords) {
    return coords
      .map((pt, i) => {
        const [x, y] = proj(pt[0], pt[1]);
        return `${i === 0 ? "M" : "L"}${x} ${y}`;
      })
      .join(" ") + " Z";
  }

  // Real simplified geographical landmasses across Indian Ocean & Nusantara
  const LANDMASSES = [
    // East / Southern Africa coast corner
    [[38, 12], [41, 2], [40.5, -6], [40.5, -14], [38, -22], [38, 12]],
    // Madagascar
    [[49.3, -12.0], [50.4, -15.4], [47.5, -24.5], [44.2, -25.2], [43.3, -21.0], [45.0, -16.0], [47.6, -13.2]],
    // Indian subcontinent + Malabar + Bengal
    [[68, 23], [73, 19], [76.2, 9.9], [77.5, 8.1], [80.2, 13.1], [85, 19], [89, 22], [91.5, 22], [91.5, 24], [68, 24]],
    // Ceylon
    [[79.8, 9.6], [81.8, 7.6], [80.6, 5.9], [79.8, 7.2]],
    // Arakan / Burma / Malay Peninsula
    [[91.5, 22.5], [94.5, 18.0], [97.5, 16.0], [98.5, 10.0], [100.3, 6.2], [103.8, 1.3], [104.2, 3.0], [102.0, 12.0], [100.0, 14.0], [98.5, 24.0], [91.5, 24.0]],
    // Sumatra
    [[95.3, 5.5], [98.2, 3.8], [103.5, -0.5], [105.9, -5.8], [104.5, -5.9], [102.1, -3.8], [100.4, -1.0], [97.2, 1.8], [95.2, 4.9]],
    // Pulau Nias
    [[97.1, 1.5], [97.8, 1.4], [97.9, 0.5], [97.3, 0.6]],
    // Java
    [[105.3, -6.1], [108.5, -6.5], [114.4, -7.8], [114.2, -8.7], [108.0, -7.7], [105.6, -7.0]],
    // Kalimantan / Borneo
    [[109.0, 1.5], [115.2, 6.0], [118.9, 4.9], [117.5, -1.0], [115.8, -3.9], [111.5, -3.2], [109.2, -1.3]],
    // Sulawesi
    [[119.0, 1.0], [125.0, 1.6], [122.9, -1.5], [122.4, -4.8], [120.2, -5.5], [119.2, -3.4]],
    // Maluku / Banda schematic
    [[127.3, 1.4], [128.6, 0.5], [127.8, -0.6], [126.9, 0.4]],
    [[128.0, -3.0], [130.6, -3.6], [129.8, -4.0], [127.9, -3.4]]
  ];

  const PORTS = {
    KAAP: { lon: 39.8, lat: -25.8, label: "← Kaap (Afrika Selatan)", sub: "Titik keberangkatan ekspedisi Madagaskar" },
    MAURITIUS: { lon: 57.5, lat: -20.3, label: "Mauritius", sub: "Transit Pasokan & Budak" },
    MADAGASKAR: { lon: 46.3, lat: -15.7, label: "Teluk Magalage (Madagaskar)", sub: "d'Elisabet 1679 · Sillida 1682 · Djambi 1687" },
    MALABAR_CEYLON: { lon: 78.2, lat: 8.6, label: "Malabar & Ceylon", sub: "Budak Madura/Malabar (Yselsteyn, Ceylon 1678)" },
    ARAKAN: { lon: 93.2, lat: 20.4, label: "Arakan", sub: "Pemasok Beras & Budak ke Batavia (1661, 1663)" },
    NIAS: { lon: 97.5, lat: 1.0, label: "Pulau Nias", sub: "7 Kontrak 1693 · de Wind 1701 · Residen 1760" },
    SALIDO: { lon: 100.5, lat: -1.35, label: "Padang · Salido · Cingkuak", sub: "Enklave Tambang Emas VOC (1681–1687)", enclave: true },
    JAMBI: { lon: 103.6, lat: -1.6, label: "Jambi", sub: "Medenblick 1666" },
    BATAVIA: { lon: 106.8, lat: -6.15, label: "Batavia (Kasteel & de Bayert)", sub: "Pusat pembukuan Dagh-Register & lelang budak", hub: true },
    BANDA: { lon: 129.8, lat: -4.6, label: "Banda", sub: "Tujuan budak (Wapen v. Delft 1636 · Malabar 1661)" }
  };

  function resolveRouteEndpoints(m) {
    const f = `${m.route_from} ${m.route_to}`.toLowerCase();
    const rf = m.route_from.toLowerCase();
    const rt = m.route_to.toLowerCase();

    const pick = (txt, fallback) => {
      if (txt.includes("madagaskar") || txt.includes("mayotte")) return PORTS.MADAGASKAR;
      if (txt.includes("mauritius")) return PORTS.MAURITIUS;
      if (txt.includes("kaap")) return PORTS.KAAP;
      if (txt.includes("arakan")) return PORTS.ARAKAN;
      if (txt.includes("ceylon") || txt.includes("colombo")) return PORTS.MALABAR_CEYLON;
      if (txt.includes("nias")) return PORTS.NIAS;
      if (txt.includes("salido") || txt.includes("padang") || txt.includes("poulo") || txt.includes("westkust")) return PORTS.SALIDO;
      if (txt.includes("jambi")) return PORTS.JAMBI;
      if (txt.includes("banda")) return PORTS.BANDA;
      if (txt.includes("batavia")) return PORTS.BATAVIA;
      return fallback;
    };

    // Multi-leg itineraries: show primary slave/cargo leg clearly
    if (m.manifest_id === "SM-DR1679-ELISABET") return [PORTS.MADAGASKAR, PORTS.SALIDO];
    if (m.manifest_id === "SM-HTR8488-SILLIDA-1682") return [PORTS.MADAGASKAR, PORTS.SALIDO];
    if (m.manifest_id === "SM-DR1671-SANTLOPER") return [PORTS.MADAGASKAR, PORTS.SALIDO];
    if (m.manifest_id === "SM-DR1677-HASENBERGH-OUT") return [PORTS.BATAVIA, PORTS.MAURITIUS];
    if (m.manifest_id === "SM-DR1677-HASENBERGH-RET") return [PORTS.MADAGASKAR, PORTS.BATAVIA];
    if (m.manifest_id === "SM-GM6-DEWIND-1701") return [PORTS.NIAS, PORTS.SALIDO];

    return [pick(rf, PORTS.BATAVIA), pick(rt, PORTS.BATAVIA)];
  }

  async function init() {
    let res = await fetch("/api/enclosure");
    if (!res.ok) res = await fetch("/data/enclosure_data.json");
    DATA = await res.json();
    if (!state.selectedClaimId && DATA.claims.length) {
      state.selectedClaimId = DATA.claims[0].claim_id;
    }
    renderAll();
    bindEvents();
    document.body.dataset.ready = "1";
  }

  function renderAll() {
    renderHeaderStats();
    renderMap();
    renderManifestTable();
    renderClaims();
    renderDemographySvg();
    renderAttritionSvg();
    renderPotretLists();
    renderCorpusTable();
  }

  function renderHeaderStats() {
    const s = DATA.summary;
    const totalSlaves = (DATA.ship_manifests || []).reduce((a, m) => a + (m.enslaved_in_cargo_count || 0), 0);
    $("stats").textContent = `${s.total_evidence} korpus · ${s.total_ship_manifests || 0} faktur kapal (${totalSlaves} budak tercatat) · ${s.total_claims} klaim Hägerdal`;
    $("epistemicNote").textContent = "Potret populasi 1681 (214), 1682 (244+64), dan 1687 (510+90+70) terpisah — tidak dijumlahkan.";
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

  function renderMap() {
    const manifests = filteredManifests(state.mapCategory, "");
    $("mapVoyageCount").textContent = `${manifests.length} pelayaran tampil`;

    // Graticule lines every 15 deg lon, 10 deg lat
    const grat = [];
    for (let lon = 45; lon <= 125; lon += 15) {
      const [x1, y1] = proj(lon, 24);
      const [x2, y2] = proj(lon, -28);
      grat.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="var(--line)" stroke-width="0.7" />`);
      grat.push(`<text x="${x1 + 3}" y="22" font-size="9.5" font-family="ui-monospace, monospace" fill="var(--muted)">${lon}°BT</text>`);
    }
    for (let lat = -20; lat <= 20; lat += 10) {
      const [x1, y1] = proj(38, lat);
      const [x2, y2] = proj(132, lat);
      grat.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="var(--line)" stroke-width="0.7" stroke-dasharray="${lat === 0 ? "none" : "3 3"}" />`);
      grat.push(`<text x="6" y="${y1 + 3}" font-size="9.5" font-family="ui-monospace, monospace" fill="var(--muted)">${lat === 0 ? "0°" : lat > 0 ? lat + "°LU" : Math.abs(lat) + "°LS"}</text>`);
    }

    const landSvg = LANDMASSES.map(
      (poly) => `<path d="${polyPath(poly)}" fill="var(--land)" stroke="var(--land-stroke)" stroke-width="1" />`
    ).join("");

    // Group overlapping routes slightly by giving deterministic curve offsets
    const arcsSvg = manifests
      .map((m, idx) => {
        const [p1, p2] = resolveRouteEndpoints(m);
        const [x1, y1] = proj(p1.lon, p1.lat);
        const [x2, y2] = proj(p2.lon, p2.lat);
        const mx = (x1 + x2) / 2;
        const my = (y1 + y2) / 2;
        const dx = x2 - x1;
        const dy = y2 - y1;
        const len = Math.max(1, Math.hypot(dx, dy));
        const offset = ((idx % 5) - 2) * 14 + (m.manifest_category === "WESTKUST_EXTRACTION_CARGO" ? 26 : -22);
        const cx = mx - (dy / len) * offset;
        const cy = my + (dx / len) * offset;

        const stroke =
          m.manifest_category === "WESTKUST_EXTRACTION_CARGO"
            ? "var(--gold)"
            : m.manifest_category === "SLAVE_PROCUREMENT_CARGO"
              ? "var(--voc)"
              : m.source_layer === "HTR_UNCHECKED"
                ? "var(--htr)"
                : "var(--cetak)";
        const dash = m.source_layer === "HTR_UNCHECKED" ? `stroke-dasharray="5 3"` : "";
        const sel = state.selectedId === m.manifest_id ? "selected" : "";

        return `<path d="M ${x1} ${y1} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2} ${y2}"
          fill="none" stroke="${stroke}" stroke-width="${sel ? 3 : 1.7}" stroke-opacity="${sel ? 1 : 0.72}" ${dash}
          marker-end="url(#arrowArc)" class="map-arc ${sel}" data-mid="${esc(m.manifest_id)}" />`;
      })
      .join("");

    const portsSvg = Object.entries(PORTS)
      .map(([key, pt]) => {
        const [x, y] = proj(pt.lon, pt.lat);
        const r = pt.enclave ? 6.5 : pt.hub ? 5.5 : 4;
        const fill = pt.enclave ? "var(--gold)" : pt.hub ? "var(--cetak)" : "var(--sea)";
        const labelDy = key === "SALIDO" ? 16 : key === "NIAS" ? -10 : key === "BATAVIA" ? 16 : key === "JAMBI" ? -7 : -8;
        const labelDx = key === "SALIDO" ? -12 : 7;
        const anchor = key === "SALIDO" ? `text-anchor="end"` : `text-anchor="start"`;
        return `<g class="map-port" data-port="${esc(key)}">
          ${pt.enclave ? `<circle cx="${x}" cy="${y}" r="11" fill="none" stroke="var(--gold)" stroke-width="1.2" stroke-dasharray="3 2" />` : ""}
          <circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="#fff" stroke-width="1.3" />
          <text x="${x + labelDx}" y="${y + labelDy}" ${anchor} font-size="10.5" font-weight="${pt.enclave || pt.hub ? "700" : "600"}" fill="var(--ink)">${esc(pt.label)}</text>
        </g>`;
      })
      .join("");

    $("mapSvgHost").innerHTML = `<svg viewBox="0 0 ${MAP_W} ${MAP_H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Peta pelayaran Samudra Hindia dan Westkust">
      <defs>
        <marker id="arrowArc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor" style="color:var(--ink)" />
        </marker>
      </defs>
      ${grat.join("")}
      ${landSvg}
      ${arcsSvg}
      ${portsSvg}
      <g transform="translate(860, 44)">
        <circle cx="0" cy="0" r="16" fill="var(--surface)" stroke="var(--line-strong)" />
        <text x="0" y="-4" text-anchor="middle" font-size="9" font-weight="700" fill="var(--ink)">U</text>
        <path d="M 0 -13 L 3 -2 L 0 -5 L -3 -2 Z" fill="var(--accent)" />
      </g>
    </svg>`;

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

  function renderClaims() {
    const all = DATA.claims || [];
    const rows = all.filter((c) => state.verdict === "ALL" || c.verdict === state.verdict);
    $("claimsMeta").textContent = `${rows.length} dari ${all.length} klaim`;
    if (!rows.some((c) => c.claim_id === state.selectedClaimId) && rows.length) {
      state.selectedClaimId = rows[0].claim_id;
    }

    $("claimsListPane").innerHTML = rows
      .map((c) => {
        const active = state.selectedClaimId === c.claim_id ? "active" : "";
        return `<button type="button" class="claim-nav-btn ${active}" data-cid="${esc(c.claim_id)}">
          <div style="display:flex;justify-content:space-between;gap:6px;align-items:center">
            <code>${esc(c.claim_id)}</code>
            <span class="badge verdict-${esc(c.verdict)}">${esc(c.verdict)}</span>
          </div>
          <div style="margin-top:4px;font-weight:600;font-size:12.5px">${esc(c.hagerdal_theme)}</div>
        </button>`;
      })
      .join("");

    const sel = rows.find((c) => c.claim_id === state.selectedClaimId) || rows[0];
    if (!sel) {
      $("claimDetailPane").innerHTML = `<p class="muted">Tidak ada klaim yang cocok.</p>`;
      return;
    }
    const chips = sel.supporting_evidence_ids
      .map((id) => `<button type="button" class="ev-link-btn" data-eid="${esc(id)}">${esc(id)}</button>`)
      .join("");

    $("claimDetailPane").innerHTML = `
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center">
        <div><code>${esc(sel.claim_id)}</code> · <strong>${esc(sel.hagerdal_theme)}</strong></div>
        <span class="badge verdict-${esc(sel.verdict)}">${esc(sel.verdict)}</span>
      </div>
      <div class="claim-compare-grid">
        <div class="compare-col">
          <h4>Teks Jurnal Hägerdal (2024)</h4>
          <p style="margin:0 0 8px">${esc(sel.hagerdal_claim)}</p>
          <div class="loc">${esc(sel.hagerdal_locator)}</div>
        </div>
        <div class="compare-col">
          <h4>Uji Silang Korpus Primer</h4>
          <p style="margin:0 0 8px">${esc(sel.corpus_test_summary)}</p>
          <div class="loc">Bukti penopang (klik untuk baca sumber di kanan):</div>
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
    renderMap();
    renderManifestTable();
    renderCorpusTable();
  }

  function closeSourcePanel() {
    state.sourceOpen = false;
    $("sourcePanel").hidden = true;
    $("workspaceLayout").classList.remove("has-source");
    $("btn-toggle-source").setAttribute("aria-pressed", "false");
  }

  function showEvidenceSource(eid) {
    const ev = DATA.evidence.find((x) => x.evidence_id === eid);
    if (!ev) return;
    const warn =
      ev.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Teks mesin ini belum diperiksa terhadap citra scan asli.</div>`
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
      renderMap();
    });

    $("mapVoyageList").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-mid]");
      if (btn) showManifestSource(btn.dataset.mid);
    });

    const host = $("mapSvgHost");
    const tip = $("mapHover");
    host.addEventListener("click", (ev) => {
      const arc = ev.target.closest("[data-mid]");
      if (arc) {
        showManifestSource(arc.dataset.mid);
        return;
      }
      const port = ev.target.closest("[data-port]");
      if (port) {
        const key = port.dataset.port;
        const match = (DATA.ship_manifests || []).find((m) =>
          resolveRouteEndpoints(m).some((p) => p === PORTS[key])
        );
        if (match) showManifestSource(match.manifest_id);
      }
    });
    host.addEventListener("mousemove", (ev) => {
      const arc = ev.target.closest("[data-mid]");
      const port = ev.target.closest("[data-port]");
      if (arc) {
        const m = (DATA.ship_manifests || []).find((x) => x.manifest_id === arc.dataset.mid);
        if (m) {
          tip.innerHTML = `<strong>${esc(m.year)} · ${esc(m.ship_name)}</strong><br>${esc(m.route_from)} → ${esc(m.route_to)}<br><code>${esc(m.cargo_value_raw.split(" (")[0])}</code>`;
        }
      } else if (port) {
        const p = PORTS[port.dataset.port];
        tip.innerHTML = `<strong>${esc(p.label)}</strong><br>${esc(p.sub)}`;
      } else {
        tip.hidden = true;
        return;
      }
      const rect = host.parentElement.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 250, Math.max(8, ev.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, ev.clientY - rect.top - 10) + "px";
      tip.hidden = false;
    });
    host.addEventListener("mouseleave", () => {
      tip.hidden = true;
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

    $("verdictFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-verdict]");
      if (!btn) return;
      state.verdict = btn.dataset.verdict;
      document.querySelectorAll("#verdictFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      renderClaims();
    });
    $("claimsListPane").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-cid]");
      if (!btn) return;
      state.selectedClaimId = btn.dataset.cid;
      renderClaims();
    });
    $("claimDetailPane").addEventListener("click", (ev) => {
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
