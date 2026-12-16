(() => {
  let DATA = null;
  let state = {
    verdict: "ALL",
    layer: "ALL",
    origin: "ALL",
    showHtr: true,
    search: ""
  };

  const $ = (id) => document.getElementById(id);
  const esc = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  async function init() {
    let res = await fetch("/api/enclosure");
    if (!res.ok) res = await fetch("/data/enclosure_data.json");
    DATA = await res.json();
    $("epistemicText").textContent = DATA.epistemic_guard;
    renderKpis();
    renderSnapshots();
    renderClaims();
    renderEvidence();
    bindEvents();
  }

  function renderKpis() {
    const s = DATA.summary;
    const sn = DATA.snapshots;
    const cards = [
      { k: s.total_evidence, l: "Total Catatan Korpus (6 Lapisan)" },
      { k: s.total_claims, l: "Klaim Hägerdal Diuji Silang" },
      { k: s.by_origin.NIAS || 0, l: "Jejak Nias (CD · DR · GM · PB · HTR)" },
      { k: s.by_origin.MADAGASCAR || 0, l: "Jejak Madagaskar (1679–1738)" },
      { k: `${sn.dr_1681.enslaved_total} vs ${sn.dr_1681.europeans_and_guards}`, l: "Potret 1681 (DR): Budak vs Penjaga" },
      { k: `${sn.salido_1682.total_base_jan_1682} + ${sn.salido_1682.madagascar_feb_1682}`, l: "Potret 1682 (VOC 7964): Dasar + Sillida" },
      { k: s.by_layer.HTR_UNCHECKED || 0, l: "Pembanding HTR_UNCHECKED" }
    ];
    $("kpiTiles").innerHTML = cards
      .map((c) => `<div class="tile"><div class="k">${esc(c.k)}</div><div class="l">${esc(c.l)}</div></div>`)
      .join("");
  }

  function renderClaims() {
    const rows = DATA.claims.filter((c) => state.verdict === "ALL" || c.verdict === state.verdict);
    $("claimsBody").innerHTML = rows
      .map((c) => {
        const chips = c.supporting_evidence_ids
          .map((id) => `<button type="button" class="ev-chip" data-eid="${esc(id)}">${esc(id)}</button>`)
          .join("");
        return `<tr>
          <td><code>${esc(c.claim_id)}</code></td>
          <td><strong>${esc(c.hagerdal_theme)}</strong><br>${esc(c.hagerdal_claim)}<div class="loc">${esc(c.hagerdal_locator)}</div></td>
          <td><span class="badge verdict-${esc(c.verdict)}">${esc(c.verdict)}</span></td>
          <td>${esc(c.corpus_test_summary)}</td>
          <td>${chips}</td>
        </tr>`;
      })
      .join("");
  }

  function renderSnapshots() {
    const sn = DATA.snapshots;
    $("snapshotCards").innerHTML = `
      <div class="snap-card">
        <h4>Februari 1681 — Laporan Pit de Jonge &amp; Dr. Grim (DR 1681)</h4>
        <div><b>${sn.dr_1681.europeans_and_guards}</b> pegawai/militer menjaga <i>pagger</i> atas <b>${sn.dr_1681.enslaved_total}</b> budak; proyeksi Grim: <b>${sn.dr_1681.projected_target_grim}</b> budak.</div>
      </div>
      <div class="snap-card">
        <h4>Januari–Februari 1682 — Model Arsip VOC 7964</h4>
        <div>Inventaris dasar Januari: <b>${sn.salido_1682.total_base_jan_1682}</b> jiwa terklasifikasi (mandoors, slavinnen, 3 narapidana pribumi); tambahan 9 Feb 1682 via <i>fluijt Sillida</i>: <b>${sn.salido_1682.madagascar_feb_1682}</b> penyintas Madagaskar.</div>
      </div>
      <div class="snap-card">
        <h4>Desember 1687 — Ikhtisar GM V (Pasca-Kedatangan Kapal Djambi)</h4>
        <div><b>${sn.gm5_1687.europeans_non_mil}</b> Eropa tambang · <b>${sn.gm5_1687.working_slaves}</b> budak pekerja · <b>${sn.gm5_1687.impotent_or_sick}</b> sakit/impoten · <b>${sn.gm5_1687.children}</b> anak (dari <i>Djambi</i> <b>${sn.gm5_1687.djambi_madagascar_total}</b> Madagaskar + <b>${sn.gm5_1687.nias_purchased}</b> Nias).</div>
      </div>`;

    $("madaCohorts").innerHTML = `<div class="cohort-grid">${sn.salido_1682.madagascar_cohorts
      .map((g) => `<div class="mini-chip">${esc(g.label)}: <b>${g.count}</b> (${esc(g.sex_category)})</div>`)
      .join("")}</div>`;

    const ordRows = DATA.evidence.filter(
      (e) => e.source_layer === "PB_CETAK" || (e.source_layer === "CD_CETAK" && e.origin_group === "WESTKUST_ENCLOSURE_REGIME")
    );
    $("ordinanceList").innerHTML = ordRows
      .map((e) => `<li><strong>${esc(e.year)} (${esc(e.source_citation)}):</strong> ${esc(e.analytical_summary)} <span class="loc">[${esc(e.headcount_note)}]</span></li>`)
      .join("");

    $("locationChips").innerHTML = sn.salido_1682.locations
      .filter((l) => l.location_id)
      .slice(0, 14)
      .map((l) => `<span class="mini-chip" title="${esc(l.location_type)}">${esc(l.label)}</span>`)
      .join("");
  }

  function renderEvidence() {
    const q = state.search.trim().toLowerCase();
    const rows = DATA.evidence.filter((e) => {
      if (!state.showHtr && e.source_layer === "HTR_UNCHECKED") return false;
      if (state.layer !== "ALL" && e.source_layer !== state.layer) return false;
      if (state.origin !== "ALL" && e.origin_group !== state.origin) return false;
      if (q) {
        const hay = `${e.evidence_id} ${e.verbatim_quote} ${e.analytical_summary} ${e.source_citation} ${e.place_context}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("evidenceBody").innerHTML = rows
      .map((e) => {
        const isHtr = e.source_layer === "HTR_UNCHECKED";
        const warn = isHtr ? ` <span class="badge layer-HTR_UNCHECKED">BELUM DIPERIKSA SCAN</span>` : "";
        return `<tr data-eid="${esc(e.evidence_id)}" style="cursor:pointer">
          <td><strong>${esc(e.year)}</strong><div class="loc">${esc(e.date_label)}</div><div class="loc"><code>${esc(e.date_type)}</code></div></td>
          <td><span class="badge layer-${esc(e.source_layer)}">${esc(e.source_layer)}</span>${warn}<div class="loc">${esc(e.verification_status)}</div></td>
          <td><code>${esc(e.origin_group)}</code><div class="loc">${esc(e.place_context)}</div></td>
          <td>${esc(e.analytical_summary)}<div class="loc"><b>${esc(e.headcount_note)}</b></div></td>
          <td><p class="quote">"${esc(e.verbatim_quote)}"</p><div class="loc">${esc(e.source_citation)} · ${esc(e.file_path)}:${e.line_start}-${e.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function showDetail(eid) {
    const ev = DATA.evidence.find((x) => x.evidence_id === eid);
    if (!ev) return;
    $("detailDrawer").innerHTML = `
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px">
        <code>${esc(ev.evidence_id)}</code>
        <span class="badge layer-${esc(ev.source_layer)}">${esc(ev.source_layer)}</span>
        <span class="badge">${esc(ev.verification_status)}</span>
        <span class="loc">${esc(ev.date_label)} (${esc(ev.date_type)})</span>
      </div>
      <p><strong>Ringkasan:</strong> ${esc(ev.analytical_summary)}</p>
      <blockquote class="quote">"${esc(ev.verbatim_quote)}"</blockquote>
      <div class="loc">Sumber: ${esc(ev.source_citation)} | Berkas: <code>${esc(ev.file_path)}:${ev.line_start}-${ev.line_end}</code> | Tempat: ${esc(ev.place_context)}</div>`;
    $("kutipan").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function bindEvents() {
    $("verdictFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-verdict]");
      if (!btn) return;
      state.verdict = btn.dataset.verdict;
      document.querySelectorAll("#verdictFilters .pill").forEach((b) => b.classList.toggle("active", b === btn));
      renderClaims();
    });

    $("claimsBody").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-eid]");
      if (btn) showDetail(btn.dataset.eid);
    });

    $("evidenceBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-eid]");
      if (tr) showDetail(tr.dataset.eid);
    });

    $("circuitSvg").addEventListener("click", (ev) => {
      const g = ev.target.closest(".svg-node[data-origin]");
      if (!g) return;
      state.origin = g.dataset.origin;
      $("originFilter").value = state.origin;
      renderEvidence();
      $("linimasa").scrollIntoView({ behavior: "smooth" });
    });

    $("layerFilter").addEventListener("change", (ev) => {
      state.layer = ev.target.value;
      renderEvidence();
    });
    $("originFilter").addEventListener("change", (ev) => {
      state.origin = ev.target.value;
      renderEvidence();
    });
    $("toggleHtr").addEventListener("change", (ev) => {
      state.showHtr = ev.target.checked;
      renderEvidence();
    });
    $("searchBox").addEventListener("input", (ev) => {
      state.search = ev.target.value;
      renderEvidence();
    });
  }

  init().catch((err) => {
    $("epistemicText").textContent = "Gagal memuat data Enclosure Salido: " + err;
  });
})();
