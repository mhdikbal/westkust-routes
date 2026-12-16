(() => {
  let DATA = null;
  let lastCitationText = "";

  const state = {
    verdict: "ALL",
    layer: "ALL",
    origin: "ALL",
    manifestCat: "ALL",
    manifestSort: "YEAR_ASC",
    manifestView: "cards",
    showHtr: true,
    showVoc7964: true,
    search: ""
  };

  const $ = (id) => document.getElementById(id);

  const esc = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  function highlight(text) {
    const safe = esc(text);
    const q = state.search.trim();
    if (!q || q.length < 2) return safe;
    const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return safe.replace(new RegExp(`(${escaped})`, "ig"), "<mark>$1</mark>");
  }

  function layerAllowed(layer) {
    if (!state.showHtr && layer === "HTR_UNCHECKED") return false;
    if (!state.showVoc7964 && layer === "VOC_7964_DOCX") return false;
    if (state.layer !== "ALL" && layer !== state.layer) return false;
    return true;
  }

  function formatGuilders(n) {
    return "f " + Number(n || 0).toLocaleString("id-ID");
  }

  async function init() {
    let res = await fetch("/api/enclosure");
    if (!res.ok) res = await fetch("/data/enclosure_data.json");
    DATA = await res.json();
    $("epistemicText").textContent = DATA.epistemic_guard;
    renderAll();
    bindEvents();
  }

  function renderAll() {
    renderKpis();
    renderMapStats();
    renderActiveFilterStrip();
    renderManifests();
    renderDemographySvg();
    renderAttritionSvg();
    renderSnapshots();
    renderClaims();
    renderEvidence();
  }

  function renderKpis() {
    const s = DATA.summary;
    const sn = DATA.snapshots;
    const totalSlavesInManifests = (DATA.ship_manifests || []).reduce(
      (acc, m) => acc + (m.enslaved_in_cargo_count || 0),
      0
    );
    const maxWestkust = Math.max(
      0,
      ...(DATA.ship_manifests || [])
        .filter((m) => m.manifest_category === "WESTKUST_EXTRACTION_CARGO")
        .map((m) => m.cargo_guilders_approx || 0)
    );
    const cards = [
      { k: s.total_evidence, l: "Total Catatan Korpus (6 Lapisan)", cls: "" },
      { k: s.total_ship_manifests || 0, l: "Manifest Kapal DR · GM · HTR", cls: "gold" },
      { k: totalSlavesInManifests, l: "Budak Dibukukan dalam Kargo", cls: "gold" },
      { k: formatGuilders(maxWestkust), l: "Puncak Kargo Balik Westkust (1681)", cls: "" },
      { k: s.total_claims, l: "Klaim Hägerdal Diuji Silang", cls: "" },
      { k: `${sn.dr_1681.enslaved_total} | ${sn.salido_1682.total_base_jan_1682}+${sn.salido_1682.madagascar_feb_1682} | ${sn.gm5_1687.working_slaves}`, l: "Potret Terpisah 1681 | 1682 | 1687", cls: "" },
      { k: s.by_layer.HTR_UNCHECKED || 0, l: "Pembanding HTR_UNCHECKED", cls: "htr" }
    ];
    $("kpiTiles").innerHTML = cards
      .map((c) => `<div class="tile"><div class="k ${c.cls}">${esc(c.k)}</div><div class="l">${esc(c.l)}</div></div>`)
      .join("");
  }

  function renderMapStats() {
    const origins = ["MADAGASCAR", "MALABAR", "NIAS", "MULTI_ORIGIN_TAXONOMY", "WESTKUST_ENCLOSURE_REGIME"];
    origins.forEach((orig) => {
      const evCount = DATA.evidence.filter((e) => e.origin_group === orig).length;
      const manCount = (DATA.ship_manifests || []).filter((m) => m.origin_group === orig).length;
      const el = $(`nodeStat-${orig}`);
      if (el) el.textContent = `${evCount} catatan · ${manCount} manifest`;
    });

    document.querySelectorAll("#circuitSvg .svg-node").forEach((g) => {
      const active = state.origin !== "ALL" && g.dataset.origin === state.origin;
      const dimmed = state.origin !== "ALL" && g.dataset.origin !== state.origin;
      g.classList.toggle("is-active", active);
      g.classList.toggle("is-dimmed", dimmed);
    });
    document.querySelectorAll("#circuitSvg .route-line").forEach((p) => {
      const dimmed = state.origin !== "ALL" && p.dataset.route !== state.origin;
      p.style.opacity = dimmed ? "0.18" : "0.88";
    });
  }

  function renderActiveFilterStrip() {
    const chips = [];
    if (state.origin !== "ALL") chips.push(`<span>Sirkuit: <code>${esc(state.origin)}</code></span>`);
    if (state.layer !== "ALL") chips.push(`<span>Lapisan: <code>${esc(state.layer)}</code></span>`);
    if (state.manifestCat !== "ALL") chips.push(`<span>Manifest: <code>${esc(state.manifestCat)}</code></span>`);
    if (state.verdict !== "ALL") chips.push(`<span>Verdict: <code>${esc(state.verdict)}</code></span>`);
    if (!state.showHtr) chips.push(`<span><code>HTR_UNCHECKED</code> disembunyikan</span>`);
    if (!state.showVoc7964) chips.push(`<span><code>VOC_7964_DOCX</code> disembunyikan</span>`);
    if (state.search.trim()) chips.push(`<span>Cari: "${esc(state.search.trim())}"</span>`);

    $("activeFilterStrip").innerHTML = chips.join(" · ");
    $("resetFiltersBtn").hidden = chips.length === 0;
  }

  function filteredManifests() {
    const q = state.search.trim().toLowerCase();
    const list = (DATA.ship_manifests || []).filter((m) => {
      if (!layerAllowed(m.source_layer)) return false;
      if (state.origin !== "ALL" && m.origin_group !== state.origin) return false;
      if (state.manifestCat !== "ALL" && m.manifest_category !== state.manifestCat) return false;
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

  function renderManifests() {
    const rows = filteredManifests();
    $("manifestCountTag").textContent = `${rows.length} dari ${(DATA.ship_manifests || []).length} kapal`;

    const slavesSum = rows.reduce((a, m) => a + (m.enslaved_in_cargo_count || 0), 0);
    const extractSum = rows
      .filter((m) => m.manifest_category === "WESTKUST_EXTRACTION_CARGO")
      .reduce((a, m) => a + (m.cargo_guilders_approx || 0), 0);
    const slaveCargoSum = rows
      .filter((m) => m.manifest_category !== "WESTKUST_EXTRACTION_CARGO")
      .reduce((a, m) => a + (m.cargo_guilders_approx || 0), 0);

    $("manifestSummaryBar").innerHTML = `
      <span><b>${rows.length}</b> pelayaran tampil</span>
      <span>·</span>
      <span>Budak tercatat dalam muatan: <b>${slavesSum}</b> orang</span>
      <span>·</span>
      <span>Nilai kargo budak/barter (termasuk non-HTR): <b>${formatGuilders(slaveCargoSum)}</b></span>
      <span>·</span>
      <span>Nilai kargo balik ekstraksi Westkust: <b>${formatGuilders(extractSum)}</b></span>`;

    if (rows.length === 0) {
      $("manifestCards").innerHTML = `<div class="plate">Tidak ada manifest kapal yang cocok dengan filter saat ini.</div>`;
      $("manifestTableBody").innerHTML = `<tr><td colspan="5">Tidak ada data manifest cocok.</td></tr>`;
      return;
    }

    $("manifestCards").hidden = state.manifestView !== "cards";
    $("manifestTableWrap").hidden = state.manifestView !== "table";

    $("manifestCards").innerHTML = rows
      .map((m) => {
        const slaveBadge =
          m.enslaved_in_cargo_count > 0
            ? `<span class="slave-pill">Budak dlm Kargo: ${m.enslaved_in_cargo_count}</span>`
            : `<span class="extract-pill">${m.manifest_category === "SLAVE_PROCUREMENT_CARGO" ? "Kargo Barter Budak" : "Ekstraksi Salido/Westkust"}</span>`;
        return `<article class="m-card" data-mid="${esc(m.manifest_id)}" tabindex="0">
          <div class="m-card-head">
            <div>
              <div class="m-ship-title">${highlight(m.ship_type)} <i>${highlight(m.ship_name)}</i></div>
              <div class="loc">${esc(m.date_label)} · ${esc(m.source_citation)}</div>
            </div>
            <span class="badge layer-${esc(m.source_layer)}">${esc(m.source_layer)}</span>
          </div>
          <div class="m-route">${highlight(m.route_from)} → ${highlight(m.route_to)}</div>
          <div class="m-badges">
            <span class="guilder-pill">${highlight(m.cargo_value_raw)}</span>
            ${slaveBadge}
          </div>
          <p class="m-items">${highlight(m.cargo_items_summary)}</p>
          <div class="m-note">${highlight(m.enslaved_in_cargo_note)}</div>
        </article>`;
      })
      .join("");

    $("manifestTableBody").innerHTML = rows
      .map(
        (m) => `<tr class="clickable-row" data-mid="${esc(m.manifest_id)}">
          <td><strong>${esc(m.year)}</strong> · <i>${highlight(m.ship_name)}</i><div class="loc">${esc(m.ship_type)} · ${esc(m.date_label)}</div></td>
          <td><code>${highlight(m.route_from)}</code> → <code>${highlight(m.route_to)}</code></td>
          <td><span class="guilder-pill">${highlight(m.cargo_value_raw)}</span></td>
          <td>${m.enslaved_in_cargo_count > 0 ? `<span class="slave-pill">${m.enslaved_in_cargo_count} orang</span>` : "0 (komoditas/barter)"}<div class="loc">${highlight(m.enslaved_in_cargo_note)}</div></td>
          <td><span class="badge layer-${esc(m.source_layer)}">${esc(m.source_layer)}</span> ${highlight(m.cargo_items_summary)}<div class="loc">${esc(m.file_path)}:${m.line_start}-${m.line_end}</div></td>
        </tr>`
      )
      .join("");
  }

  function renderDemographySvg() {
    const sn = DATA.snapshots;
    const w = 620;
    const h = 190;
    const maxVal = 700;
    const scaleX = (v) => Math.round((v / maxVal) * 350);

    const bars = [
      {
        y: 26,
        title: "Feb 1681 (DR 1681)",
        segs: [
          { v: sn.dr_1681.enslaved_total, c: "#2C5364", l: `${sn.dr_1681.enslaved_total} budak` },
          { v: sn.dr_1681.europeans_and_guards, c: "#9A6B16", l: `${sn.dr_1681.europeans_and_guards} Eropa/militer` }
        ]
      },
      {
        y: 82,
        title: "Jan+Feb 1682 (VOC 7964)",
        segs: [
          { v: sn.salido_1682.total_base_jan_1682, c: "#4A6B53", l: `${sn.salido_1682.total_base_jan_1682} dasar` },
          { v: sn.salido_1682.madagascar_feb_1682, c: "#2D6A4F", l: `+${sn.salido_1682.madagascar_feb_1682} Sillida` }
        ]
      },
      {
        y: 138,
        title: "Des 1687 (GM V)",
        segs: [
          { v: sn.gm5_1687.working_slaves, c: "#3B5B6D", l: `${sn.gm5_1687.working_slaves} pekerja` },
          { v: sn.gm5_1687.impotent_or_sick, c: "#B0562A", l: `${sn.gm5_1687.impotent_or_sick} sakit` },
          { v: sn.gm5_1687.children, c: "#7E6B8F", l: `${sn.gm5_1687.children} anak` }
        ]
      }
    ];

    const svgBars = bars
      .map((row) => {
        let curX = 165;
        const rects = row.segs
          .map((s) => {
            const bw = Math.max(8, scaleX(s.v));
            const out = `<rect x="${curX}" y="${row.y}" width="${bw}" height="24" rx="3" fill="${s.c}"><title>${esc(row.title)}: ${esc(s.l)}</title></rect>`;
            curX += bw + 2;
            return out;
          })
          .join("");
        const summary = row.segs.map((s) => s.l).join(" · ");
        return `<text x="6" y="${row.y + 16}" font-size="11.5" font-weight="600" fill="#161614">${esc(row.title)}</text>
          ${rects}
          <text x="${curX + 6}" y="${row.y + 16}" font-size="10.5" font-family="ui-monospace, monospace" fill="#444">${esc(summary)}</text>`;
      })
      .join("");

    $("demographySvgWrap").innerHTML = `<svg viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg">
      ${svgBars}
      <line x1="8" y1="66" x2="612" y2="66" stroke="#C98B5E" stroke-dasharray="5 4" />
      <line x1="8" y1="122" x2="612" y2="122" stroke="#C98B5E" stroke-dasharray="5 4" />
      <text x="165" y="12" font-size="10" font-family="ui-monospace, monospace" fill="#B0562A">TIAP BARIS POTRET TERPISAH — DILARANG DIJUMLAHKAN SEBAGAI AGREGAT</text>
    </svg>`;
  }

  function renderAttritionSvg() {
    const va = DATA.voyage_attrition || [];
    const h = 188;
    const rows = va
      .map((item, i) => {
        const y = 26 + i * 54;
        const maxPurchased = 240;
        const totalW = Math.round((item.purchased / maxPurchased) * 320);
        const survW = Math.round((item.survived_arrival / maxPurchased) * 320);
        const isHtr = item.verification_status !== "KORPUS_CETAK";
        const diedColor = isHtr ? "#D97706" : "#B0562A";
        return `<g>
          <text x="4" y="${y}" font-size="11" font-weight="600" fill="${isHtr ? "#9A3412" : "#161614"}">${esc(item.label)}</text>
          <rect x="4" y="${y + 7}" width="${totalW}" height="18" rx="3" fill="${diedColor}" opacity="0.88"><title>Dibeli/dikirim: ${item.purchased}</title></rect>
          <rect x="4" y="${y + 7}" width="${survW}" height="18" rx="3" fill="#2D6A4F"><title>Tiba hidup: ${item.survived_arrival}</title></rect>
          <text x="${totalW + 12}" y="${y + 20}" font-size="10.5" font-family="ui-monospace, monospace" fill="#333">${esc(item.death_rate_label)}</text>
        </g>`;
      })
      .join("");

    $("attritionSvgWrap").innerHTML = `<svg viewBox="0 0 620 ${h}" xmlns="http://www.w3.org/2000/svg">
      <rect x="4" y="4" width="10" height="10" fill="#2D6A4F" rx="2" /><text x="18" y="13" font-size="10" fill="#333">Tiba Hidup</text>
      <rect x="92" y="4" width="10" height="10" fill="#B0562A" rx="2" /><text x="106" y="13" font-size="10" fill="#333">Wafat di Laut (Korpus Cetak)</text>
      <rect x="266" y="4" width="10" height="10" fill="#D97706" rx="2" /><text x="280" y="13" font-size="10" fill="#9A3412">HTR_UNCHECKED (Belum Diperiksa Scan)</text>
      ${rows}
    </svg>`;
  }

  function renderSnapshots() {
    const sn = DATA.snapshots;
    $("snapshotCards").innerHTML = `
      <div class="snap-card">
        <h4>Jan–Feb 1682 — Model VOC 7964 (<code>DOCX_TIDAK_DIPERIKSA</code>)</h4>
        <div><b>${sn.salido_1682.total_base_jan_1682}</b> jiwa dasar Januari + <b>${sn.salido_1682.madagascar_feb_1682}</b> penyintas Madagaskar dari <i>Sillida</i> (mayoritas gadis &amp; anak-anak).</div>
      </div>
      <div class="snap-card">
        <h4>Des 1687 — Ikhtisar GM V (<code>KORPUS_CETAK</code>)</h4>
        <div><b>${sn.gm5_1687.europeans_non_mil}</b> Eropa tambang · <b>${sn.gm5_1687.working_slaves}</b> budak pekerja · <b>${sn.gm5_1687.impotent_or_sick}</b> sakit · <b>${sn.gm5_1687.children}</b> anak (kiriman <i>Djambi</i> <b>${sn.gm5_1687.djambi_madagascar_total}</b> + Nias <b>${sn.gm5_1687.nias_purchased}</b>).</div>
      </div>`;

    $("madaCohorts").innerHTML = `<div class="cohort-grid">${sn.salido_1682.madagascar_cohorts
      .map((g) => `<div class="mini-chip">${esc(g.label)}: <b>${g.count}</b> (${esc(g.sex_category)})</div>`)
      .join("")}</div>`;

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
      .map((l) => `<span class="mini-chip" title="${esc(l.location_type)}">${esc(l.label)}</span>`)
      .join("");
  }

  function renderClaims() {
    const all = DATA.claims || [];
    const counts = DATA.summary.by_verdict || {};
    const total = Math.max(1, all.length);
    const segments = [
      { k: "TERDUKUNG_CD_DR", c: "#2D6A4F" },
      { k: "DILENGKAPI_DR_GM_PB", c: "#2C5364" },
      { k: "TIDAK_TERCAKUP_HAGERDAL", c: "#6B4E71" },
      { k: "PERLU_KEPUTUSAN_PENELITI", c: "#D97706" }
    ];
    $("verdictProgressBar").innerHTML = segments
      .map((s) => {
        const pct = ((counts[s.k] || 0) / total) * 100;
        return `<div style="width:${pct}%;background:${s.c}" title="${s.k}: ${counts[s.k] || 0}"></div>`;
      })
      .join("");

    const rows = all.filter((c) => state.verdict === "ALL" || c.verdict === state.verdict);
    $("claimsCountTag").textContent = `${rows.length} dari ${all.length} klaim`;
    $("claimsCards").innerHTML = rows
      .map((c) => {
        const chips = c.supporting_evidence_ids
          .map((id) => `<button type="button" class="ev-chip" data-eid="${esc(id)}">${esc(id)}</button>`)
          .join("");
        return `<article class="claim-card">
          <div class="claim-head">
            <div><code>${esc(c.claim_id)}</code> · <strong>${esc(c.hagerdal_theme)}</strong></div>
            <span class="badge verdict-${esc(c.verdict)}">${esc(c.verdict)}</span>
          </div>
          <div class="claim-cols">
            <div class="claim-col">
              <div class="col-kicker">Klaim Jurnal Hägerdal (2024)</div>
              <div>${highlight(c.hagerdal_claim)}</div>
              <div class="loc" style="margin-top:6px">${esc(c.hagerdal_locator)}</div>
            </div>
            <div class="claim-col">
              <div class="col-kicker">Hasil Uji Silang Korpus Primer</div>
              <div>${highlight(c.corpus_test_summary)}</div>
              <div style="margin-top:6px">${chips}</div>
            </div>
          </div>
        </article>`;
      })
      .join("");
  }

  function renderEvidence() {
    const q = state.search.trim().toLowerCase();
    const rows = DATA.evidence.filter((e) => {
      if (!layerAllowed(e.source_layer)) return false;
      if (state.origin !== "ALL" && e.origin_group !== state.origin) return false;
      if (q) {
        const hay = `${e.evidence_id} ${e.verbatim_quote} ${e.analytical_summary} ${e.source_citation} ${e.place_context}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("evidenceCountTag").textContent = `${rows.length} dari ${DATA.evidence.length} baris`;
    $("evidenceBody").innerHTML = rows
      .map((e) => {
        const isHtr = e.source_layer === "HTR_UNCHECKED";
        const warn = isHtr ? ` <span class="badge layer-HTR_UNCHECKED">BELUM DIPERIKSA SCAN</span>` : "";
        return `<tr class="clickable-row" data-eid="${esc(e.evidence_id)}">
          <td><strong>${esc(e.year)}</strong><div class="loc">${esc(e.date_label)}</div><div class="loc"><code>${esc(e.date_type)}</code></div></td>
          <td><span class="badge layer-${esc(e.source_layer)}">${esc(e.source_layer)}</span>${warn}<div class="loc">${esc(e.verification_status)}</div></td>
          <td><code>${esc(e.origin_group)}</code><div class="loc">${highlight(e.place_context)}</div></td>
          <td>${highlight(e.analytical_summary)}<div class="loc"><b>${esc(e.headcount_note)}</b></div></td>
          <td><p class="quote">"${highlight(e.verbatim_quote)}"</p><div class="loc">${esc(e.source_citation)} · ${esc(e.file_path)}:${e.line_start}-${e.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function openDrawerWithHtml(title, bodyHtml, citationText) {
    lastCitationText = citationText;
    $("drawerTitle").textContent = title;
    $("drawerBody").innerHTML = bodyHtml;
    $("drawerCopyStatus").textContent = "";
    $("inspectorBackdrop").hidden = false;
    $("inspectorDrawer").hidden = false;
    $("drawerCloseBtn").focus();
  }

  function closeDrawer() {
    $("inspectorBackdrop").hidden = true;
    $("inspectorDrawer").hidden = true;
  }

  function showEvidenceDetail(eid) {
    const ev = DATA.evidence.find((x) => x.evidence_id === eid);
    if (!ev) return;
    const warnBox =
      ev.source_layer === "HTR_UNCHECKED"
        ? `<div class="drawer-warn"><b>PERINGATAN HTR_UNCHECKED:</b> Teks transkripsi mesin HTR ini belum diperiksa terhadap citra scan asli. Jangan satukan angkanya ke potret korpus cetak.</div>`
        : ev.source_layer === "VOC_7964_DOCX"
          ? `<div class="drawer-warn"><b>CATATAN DOCX_TIDAK_DIPERIKSA:</b> Berasal dari model mikro-arsip <code>salido_hdt_model_v0_4_1</code>, dipisahkan dari korpus cetak Batavia.</div>`
          : "";

    const bodyHtml = `
      <div class="m-badges">
        <code>${esc(ev.evidence_id)}</code>
        <span class="badge layer-${esc(ev.source_layer)}">${esc(ev.source_layer)}</span>
        <span class="badge">${esc(ev.verification_status)}</span>
      </div>
      ${warnBox}
      <div><strong>Tanggal:</strong> ${esc(ev.date_label)} (<code>${esc(ev.date_type)}</code>) · <strong>Tempat:</strong> ${esc(ev.place_context)}</div>
      <div><strong>Catatan Demografi/Norma:</strong> <b>${esc(ev.headcount_note)}</b></div>
      <div><strong>Ringkasan Analitis:</strong> ${highlight(ev.analytical_summary)}</div>
      <div class="drawer-quote-box">"${highlight(ev.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(ev.source_citation)}<br>Locator Verbatum: <code>${esc(ev.file_path)}:${ev.line_start}-${ev.line_end}</code></div>`;

    openDrawerWithHtml(
      `${ev.evidence_id} (${ev.year})`,
      bodyHtml,
      `${ev.source_citation} [${ev.file_path}:${ev.line_start}-${ev.line_end}]`
    );
  }

  function showManifestDetail(mid) {
    const m = (DATA.ship_manifests || []).find((x) => x.manifest_id === mid);
    if (!m) return;
    const warnBox =
      m.source_layer === "HTR_UNCHECKED"
        ? `<div class="drawer-warn"><b>PERINGATAN HTR_UNCHECKED:</b> Pembukuan kapal <i>Sillida</i> 1682 ini berasal dari ekstrak HTR <code>8488_0403</code> yang belum diperiksa pada citra scan.</div>`
        : "";
    const bodyHtml = `
      <div class="m-badges">
        <code>${esc(m.manifest_id)}</code>
        <span class="badge layer-${esc(m.source_layer)}">${esc(m.source_layer)}</span>
        <span class="badge">${esc(m.manifest_category)}</span>
      </div>
      ${warnBox}
      <div class="m-route"><b>${esc(m.ship_type)} ${esc(m.ship_name)}</b> · ${esc(m.route_from)} → ${esc(m.route_to)}</div>
      <div class="m-badges">
        <span class="guilder-pill">Nilai Faktur: ${esc(m.cargo_value_raw)}</span>
        <span class="slave-pill">Budak dalam Kargo: ${esc(m.enslaved_in_cargo_count)}</span>
      </div>
      <div><strong>Isi Muatan:</strong> ${highlight(m.cargo_items_summary)}</div>
      <div><strong>Catatan Kargo &amp; Manusia Terperbudak:</strong> ${highlight(m.enslaved_in_cargo_note)}</div>
      <div class="drawer-quote-box">"${highlight(m.verbatim_quote)}"</div>
      <div class="loc">Tanggal: ${esc(m.date_label)} · Sumber: ${esc(m.source_citation)}<br>Locator Verbatum: <code>${esc(m.file_path)}:${m.line_start}-${m.line_end}</code></div>`;

    openDrawerWithHtml(
      `${m.ship_type} ${m.ship_name} (${m.year})`,
      bodyHtml,
      `${m.ship_type} ${m.ship_name} (${m.date_label}) — ${m.source_citation} [${m.file_path}:${m.line_start}-${m.line_end}]`
    );
  }

  function bindEvents() {
    $("verdictFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-verdict]");
      if (!btn) return;
      state.verdict = btn.dataset.verdict;
      document.querySelectorAll("#verdictFilters .pill").forEach((b) => b.classList.toggle("active", b === btn));
      renderActiveFilterStrip();
      renderClaims();
    });

    $("manifestCatFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-mcat]");
      if (!btn) return;
      state.manifestCat = btn.dataset.mcat;
      document.querySelectorAll("#manifestCatFilters .pill").forEach((b) => b.classList.toggle("active", b === btn));
      renderActiveFilterStrip();
      renderManifests();
    });

    $("manifestSort").addEventListener("change", (ev) => {
      state.manifestSort = ev.target.value;
      renderManifests();
    });

    document.querySelectorAll(".view-switch .v-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.manifestView = btn.dataset.mview;
        document.querySelectorAll(".view-switch .v-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderManifests();
      });
    });

    $("manifestCards").addEventListener("click", (ev) => {
      const card = ev.target.closest("[data-mid]");
      if (card) showManifestDetail(card.dataset.mid);
    });
    $("manifestTableBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-mid]");
      if (tr) showManifestDetail(tr.dataset.mid);
    });
    $("claimsCards").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-eid]");
      if (btn) showEvidenceDetail(btn.dataset.eid);
    });
    $("evidenceBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-eid]");
      if (tr) showEvidenceDetail(tr.dataset.eid);
    });

    const svg = $("circuitSvg");
    const tip = $("mapTooltip");
    svg.addEventListener("click", (ev) => {
      const g = ev.target.closest(".svg-node[data-origin]");
      if (!g) return;
      const orig = g.dataset.origin;
      state.origin = state.origin === orig ? "ALL" : orig;
      $("originFilter").value = state.origin;
      renderMapStats();
      renderActiveFilterStrip();
      renderManifests();
      renderEvidence();
    });

    svg.addEventListener("mousemove", (ev) => {
      const g = ev.target.closest(".svg-node[data-origin]");
      if (!g) {
        tip.hidden = true;
        return;
      }
      const orig = g.dataset.origin;
      const evCount = DATA.evidence.filter((e) => e.origin_group === orig).length;
      const manCount = (DATA.ship_manifests || []).filter((m) => m.origin_group === orig).length;
      const title = g.querySelector(".svg-title")?.textContent || orig;
      tip.innerHTML = `<strong>${esc(title)}</strong><br>${evCount} catatan korpus · ${manCount} manifest kapal<br><em>Klik untuk filter aktif / reset</em>`;
      const rect = svg.parentElement.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 260, Math.max(12, ev.clientX - rect.left + 14)) + "px";
      tip.style.top = Math.max(10, ev.clientY - rect.top - 12) + "px";
      tip.hidden = false;
    });
    svg.addEventListener("mouseleave", () => {
      tip.hidden = true;
    });

    $("layerFilter").addEventListener("change", (ev) => {
      state.layer = ev.target.value;
      renderActiveFilterStrip();
      renderManifests();
      renderEvidence();
    });
    $("originFilter").addEventListener("change", (ev) => {
      state.origin = ev.target.value;
      renderMapStats();
      renderActiveFilterStrip();
      renderManifests();
      renderEvidence();
    });
    $("toggleHtr").addEventListener("change", (ev) => {
      state.showHtr = ev.target.checked;
      renderActiveFilterStrip();
      renderManifests();
      renderEvidence();
    });
    $("toggleVoc7964").addEventListener("change", (ev) => {
      state.showVoc7964 = ev.target.checked;
      renderActiveFilterStrip();
      renderManifests();
      renderEvidence();
    });
    $("searchBox").addEventListener("input", (ev) => {
      state.search = ev.target.value;
      renderActiveFilterStrip();
      renderManifests();
      renderClaims();
      renderEvidence();
    });

    $("resetFiltersBtn").addEventListener("click", () => {
      state.verdict = "ALL";
      state.layer = "ALL";
      state.origin = "ALL";
      state.manifestCat = "ALL";
      state.showHtr = true;
      state.showVoc7964 = true;
      state.search = "";
      $("layerFilter").value = "ALL";
      $("originFilter").value = "ALL";
      $("toggleHtr").checked = true;
      $("toggleVoc7964").checked = true;
      $("searchBox").value = "";
      document.querySelectorAll("#verdictFilters .pill, #manifestCatFilters .pill").forEach((b) => {
        b.classList.toggle("active", b.dataset.verdict === "ALL" || b.dataset.mcat === "ALL");
      });
      renderAll();
    });

    $("drawerCloseBtn").addEventListener("click", closeDrawer);
    $("inspectorBackdrop").addEventListener("click", closeDrawer);
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && !$("inspectorDrawer").hidden) closeDrawer();
    });
    $("drawerCopyBtn").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(lastCitationText);
        $("drawerCopyStatus").textContent = "Sitasi disalin!";
      } catch {
        $("drawerCopyStatus").textContent = lastCitationText;
      }
    });
  }

  init().catch((err) => {
    $("epistemicText").textContent = "Gagal memuat data Enclosure Salido: " + err;
  });
})();
