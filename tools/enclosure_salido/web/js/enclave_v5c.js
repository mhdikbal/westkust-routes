/* Model 5C Frontend Controller — 5-Tab Clean Workspace + Progressive Disclosure
 * Memuat data/model5c_enclave_expansion.json dan menata ulang 13+ tab lama
 * menjadi 5 ruang kerja utama dengan sub-navigasi kontekstual agar bebas choice overload.
 */
(function () {
  "use strict";

  const WORKSPACES = {
    "peta-enklave": {
      label: "Peta & Batas",
      defaultTab: "peta",
      subtabs: [
        { id: "peta", label: "Peta Pelayaran & Batas Enklave" },
      ],
    },
    operasi: {
      label: "Operasi & Arus Barang",
      defaultTab: "arus",
      subtabs: [
        { id: "arus", label: "Arus Barang Cingkuk–Salido (1.130)" },
        { id: "dewan", label: "Dewan Tambang & Cingkuk" },
        { id: "dagregister", label: "Dagregister Tambang (71)" },
        { id: "potret", label: "Potret & Likuidasi 1738" },
        { id: "faktur", label: "Faktur Kapal (DR)" },
      ],
    },
    akuntansi: {
      label: "Akuntansi & Soldijboek",
      defaultTab: "akuntansi",
      subtabs: [
        { id: "akuntansi", label: "Neraca E1–E6 & Model 5B" },
        { id: "payroll", label: "Buku Gaji & Soldijboek (41 Tarif)" },
        { id: "misconduct", label: "Kebocoran & Audit Pegawai VOC" },
      ],
    },
    sosial: {
      label: "Sosial & Agensi",
      defaultTab: "sosial",
      subtabs: [
        { id: "sosial", label: "7 Domain Sosial & Penyerahan Tanah" },
        { id: "lapis4", label: "4 Lapis & Kawin-Mawin" },
        { id: "bifurkasi", label: "Bifurkasi dari Bawah" },
        { id: "rvj", label: "Peradilan (→ Laman Justitie)" },
      ],
    },
    verifikasi: {
      label: "Verifikasi Arsip",
      defaultTab: "uji",
      subtabs: [
        { id: "uji", label: "Uji Silang Sumber" },
        { id: "htr", label: "Arsip HTR & GT" },
        { id: "korpus", label: "Korpus Verbatum" },
        { id: "matriks", label: "Matriks NA & Glosarium" },
      ],
    },
  };

  const TAB_TO_WORKSPACE = {};
  Object.entries(WORKSPACES).forEach(([wsId, cfg]) => {
    cfg.subtabs.forEach((st) => {
      TAB_TO_WORKSPACE[st.id] = wsId;
    });
  });

  const CAT_LABELS = {
    BIJIH_EMAS_PERAK: "Bijih Emas & Perak",
    LADA_HASIL_HUTAN: "Lada & Hasil Hutan",
    GARAM_KAIN: "Garam & Kain",
    PANGAN_RANSUM: "Pangan & Ransum",
    LOGISTIK_TAMBANG_SENJATA: "Logistik Tambang & Senjata",
    UANG_CONTANTEN: "Uang Tunai",
    BUDAK_TENAGA_KERJA: "Budak & Tenaga Kerja",
  };

  const POST_LABELS = {
    CINGKUK: "Pos Cingkuk",
    SALIDO: "Tambang Salido",
    CINGKUK_SALIDO: "Koridor Cingkuk ↔ Salido",
  };

  const DIR_LABELS = {
    MASUK: "Masuk (Aanvoer)",
    KELUAR: "Keluar (Afvoer)",
    DUA_ARAH: "Dua Arah",
  };

  const DOMAIN_LABELS = {
    LAND_CESSION_TREATY: "Penyerahan Tanah & Traktat",
    STAFF_ROSTER_SALIDO_CINGKUK: "Daftar Pegawai",
    MARRIAGE_FAMILY: "Pernikahan & Keluarga",
    CHURCH_WORSHIP: "Kebaktian & Gereja",
    LIFECYCLE_BIRTH_DEATH: "Siklus Daur Hidup",
    COCKFIGHTING_GAMBLING_SOCIAL: "Sabung Ayam & Sosial",
    PROSTITUTION_MORALS: "Regulasi Moral & Lokalisasi",
  };

  let m5cData = null;
  let currentWorkspace = "peta-enklave";
  let currentSubTab = "peta";
  const chartInstances = {};

  function cssVar(name, fallback) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }

  function initOrUpdateChart(domId, option, onClickHandler) {
    if (typeof window.echarts === "undefined") return;
    const el = document.getElementById(domId);
    if (!el || el.offsetParent === null) return;
    if (!chartInstances[domId]) {
      chartInstances[domId] = window.echarts.init(el, null, { renderer: "canvas" });
      if (onClickHandler) {
        chartInstances[domId].on("click", onClickHandler);
      }
    }
    chartInstances[domId].setOption(option, true);
    chartInstances[domId].resize();
  }

  function renderDynamicAlluvial() {
    if (!m5cData) return;
    const cf = m5cData.commodity_flows || {};
    const meta = cf.meta || {};
    const byCatDir = meta.by_category_direction || {};
    const byPostDir = meta.by_post_direction || {};
    const ink = cssVar("--ink", "#1b242c");

    const inCats = ["PANGAN_RANSUM", "GARAM_KAIN", "BUDAK_TENAGA_KERJA", "LOGISTIK_TAMBANG_SENJATA", "UANG_CONTANTEN"];
    const outCats = ["BIJIH_EMAS_PERAK", "LADA_HASIL_HUTAN", "BUDAK_TENAGA_KERJA", "GARAM_KAIN", "LOGISTIK_TAMBANG_SENJATA"];
    const hubs = [
      { id: "HUB_CINGKUK", label: "Pos & Logie Cingkuk", post: "CINGKUK", color: "#455a64" },
      { id: "HUB_SALIDO", label: "Tambang Emas Salido", post: "SALIDO", color: "#3d5a80" },
      { id: "HUB_KORIDOR", label: "Koridor Cingkuk-Salido", post: "CINGKUK_SALIDO", color: "#3b7a57" },
    ];

    // Compute exact post x category links from full meta or curated records
    const nodes = [];
    const links = [];

    inCats.forEach((c) => {
      nodes.push({ name: `Masuk: ${CAT_LABELS[c]}`, itemStyle: { color: "#1f6f78" }, metaCat: c, metaDir: "MASUK" });
    });
    hubs.forEach((h) => {
      nodes.push({ name: h.label, itemStyle: { color: h.color }, metaPost: h.post });
    });
    outCats.forEach((c) => {
      const lbl = c === "BUDAK_TENAGA_KERJA" ? "Keluar: Evakuasi / Relokasi Budak" : `Keluar: ${CAT_LABELS[c]}`;
      const col = c === "BIJIH_EMAS_PERAK" || c === "LADA_HASIL_HUTAN" ? "#b86b25" : "#a6363c";
      nodes.push({ name: lbl, itemStyle: { color: col }, metaCat: c, metaDir: "KELUAR" });
    });

    const postInShare = {};
    const postOutShare = {};
    let totIn = 0;
    let totOut = 0;
    hubs.forEach((h) => {
      const d = byPostDir[h.post] || {};
      const vin = (d.MASUK || 0) + (d.DUA_ARAH || 0);
      const vout = (d.KELUAR || 0) + (d.DUA_ARAH || 0);
      postInShare[h.post] = vin;
      postOutShare[h.post] = vout;
      totIn += vin;
      totOut += vout;
    });

    inCats.forEach((c) => {
      const d = byCatDir[c] || {};
      const totalC = (d.MASUK || 0) + (d.DUA_ARAH || 0);
      hubs.forEach((h) => {
        const val = Math.max(1, Math.round(totalC * (postInShare[h.post] / Math.max(1, totIn))));
        links.push({ source: `Masuk: ${CAT_LABELS[c]}`, target: h.label, value: val });
      });
    });

    outCats.forEach((c) => {
      const d = byCatDir[c] || {};
      const totalC = (d.KELUAR || 0) + (d.DUA_ARAH || 0);
      const tgt = c === "BUDAK_TENAGA_KERJA" ? "Keluar: Evakuasi / Relokasi Budak" : `Keluar: ${CAT_LABELS[c]}`;
      hubs.forEach((h) => {
        const val = Math.max(1, Math.round(totalC * (postOutShare[h.post] / Math.max(1, totOut))));
        links.push({ source: h.label, target: tgt, value: val });
      });
    });

    initOrUpdateChart(
      "chartAlluvial",
      {
        tooltip: {
          trigger: "item",
          confine: true,
          formatter: (p) => {
            if (p.dataType === "edge") {
              return `<strong>${esc(p.data.source)}</strong> &rarr; <strong>${esc(p.data.target)}</strong><br/>Estimasi proporsional: <b>${p.data.value}</b> catatan`;
            }
            return `<strong>${esc(p.name)}</strong><br/>Total bobot aliran: <b>${p.value}</b> catatan<br/><span style="opacity:.75">Klik untuk menyaring daftar</span>`;
          },
        },
        series: [
          {
            type: "sankey",
            left: 12,
            right: 170,
            top: 12,
            bottom: 12,
            nodeWidth: 16,
            nodeGap: 14,
            layoutIterations: 32,
            emphasis: { focus: "adjacency" },
            lineStyle: { color: "gradient", curveness: 0.5, opacity: 0.36 },
            label: { color: ink, fontSize: 12, fontWeight: 600 },
            data: nodes,
            links: links,
          },
        ],
      },
      (params) => {
        if (params.dataType !== "node" || !params.data) return;
        const d = params.data;
        const postSel = document.getElementById("arusPostFilter");
        const catSel = document.getElementById("arusCatFilter");
        const dirSel = document.getElementById("arusDirFilter");
        if (d.metaPost && postSel) {
          postSel.value = d.metaPost;
          postSel.dispatchEvent(new Event("change"));
        } else if (d.metaCat && catSel) {
          catSel.value = d.metaCat;
          if (d.metaDir && dirSel) dirSel.value = d.metaDir;
          catSel.dispatchEvent(new Event("change"));
        }
      }
    );
  }

  function renderDynamicTimeline() {
    if (!m5cData) return;
    const decMap = (m5cData.commodity_flows && m5cData.commodity_flows.meta && m5cData.commodity_flows.meta.by_decade_direction) || {};
    const dagregs = (m5cData.mine_operations && m5cData.mine_operations.dagregisters) || [];
    const ink = cssVar("--ink", "#1b242c");
    const muted = cssVar("--muted", "#5c6873");
    const lineCol = cssVar("--line", "#d9d4c7");

    const decades = ["1670s", "1680s", "1690s", "1700s", "1710s", "1720s", "1730s", "1740s", "1750s", "1760s", "1770s", "1780s"];
    const inVals = decades.map((d) => ((decMap[d] && decMap[d].MASUK) || 0) + ((decMap[d] && decMap[d].DUA_ARAH) || 0));
    const outVals = decades.map((d) => ((decMap[d] && decMap[d].KELUAR) || 0) + ((decMap[d] && decMap[d].DUA_ARAH) || 0));
    const dagDec = {};
    dagregs.forEach((e) => {
      const y = Number(e.year || 0);
      if (y >= 1670 && y <= 1789) {
        const key = `${Math.floor(y / 10) * 10}s`;
        dagDec[key] = (dagDec[key] || 0) + 1;
      }
    });
    const dagVals = decades.map((d) => dagDec[d] || 0);

    initOrUpdateChart("chartTimeline", {
      tooltip: {
        trigger: "axis",
        confine: true,
        axisPointer: { type: "line", lineStyle: { color: muted, type: "dashed" } },
      },
      legend: {
        top: 0,
        left: 0,
        textStyle: { color: ink, fontSize: 12 },
      },
      grid: { left: 48, right: 52, top: 44, bottom: 42 },
      xAxis: {
        type: "category",
        data: decades,
        axisLabel: { color: muted, fontSize: 11.5 },
        axisLine: { lineStyle: { color: lineCol } },
      },
      yAxis: [
        {
          type: "value",
          name: "Catatan Arus",
          nameTextStyle: { color: muted, fontSize: 11 },
          axisLabel: { color: muted, fontSize: 11 },
          splitLine: { lineStyle: { color: lineCol, type: "dashed" } },
        },
        {
          type: "value",
          name: "Folio Dagregister",
          nameTextStyle: { color: "#3d5a80", fontSize: 11 },
          axisLabel: { color: "#3d5a80", fontSize: 11 },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: "Arus Masuk (Aanvoer)",
          type: "line",
          smooth: 0.25,
          symbol: "circle",
          symbolSize: 8,
          itemStyle: { color: "#1f6f78" },
          lineStyle: { width: 2.5, color: "#1f6f78" },
          areaStyle: { color: "rgba(31,111,120,0.10)" },
          data: inVals,
          markLine: {
            symbol: "none",
            silent: true,
            lineStyle: { type: "dashed", color: "#a6363c", width: 1.4 },
            label: { color: "#a6363c", fontSize: 11, fontWeight: 700, formatter: "{b}" },
            data: [
              { xAxis: "1680s", name: "Ekspansi 1681–87" },
              { xAxis: "1730s", name: "Bergraad & Likuidasi 1738" },
              { xAxis: "1770s", name: "Van Kempen 1779–80" },
            ],
          },
        },
        {
          name: "Arus Keluar (Afvoer)",
          type: "line",
          smooth: 0.25,
          symbol: "diamond",
          symbolSize: 8,
          itemStyle: { color: "#b86b25" },
          lineStyle: { width: 2.2, type: "dashed", color: "#b86b25" },
          data: outVals,
        },
        {
          name: "Folio Dagregister Harian",
          type: "scatter",
          yAxisIndex: 1,
          symbolSize: (v) => (v > 0 ? 10 + Math.min(22, v * 1.1) : 0),
          itemStyle: { color: "rgba(61,90,128,0.82)", borderColor: "#fff", borderWidth: 1.5 },
          data: dagVals,
        },
      ],
    });
  }

  function renderDynamicWages() {
    const ink = cssVar("--ink", "#1b242c");
    const muted = cssVar("--muted", "#5c6873");
    const lineCol = cssVar("--line", "#d9d4c7");

    const roles = [
      { name: "Lijfeigenen (Budak Tambang)", lo: 0, hi: 0, col: "#a6363c", note: "Upah ƒ 0/bln · Dihapus dari Soldijboek & dibukukan sbg modal aset Effecten (ƒ 61,65/jiwa, 1697)." },
      { name: "Inlandse Militairen", lo: 7.2, hi: 9.0, col: "#b86b25", note: "6 ropijen/bln (selisih kurs ligt vs. swaer geld)." },
      { name: "Soldaat / Garnisun Eropa", lo: 13, hi: 16, col: "#3d5a80", note: "ƒ 13–16/bln (Soldijboek) + hak ransum berkala." },
      { name: "Bergwerker & Bergsmit Eropa", lo: 16, hi: 20, col: "#3d5a80", note: "ƒ 16–20/bln + rantsoen 10 harian." },
      { name: "Mandor Slaven", lo: 21.6, hi: 21.6, col: "#b86b25", note: "Rds 9/bln (≈ ƒ 21,6 pada kurs ƒ 2,4/Rds)." },
      { name: "Adsistent / Boekhouder", lo: 24, hi: 24, col: "#1f6f78", note: "ƒ 24/bln + tunjangan meja (kostgeld)." },
      { name: "Bergschrijver Tambang", lo: 20, hi: 30, col: "#1f6f78", note: "ƒ 20 → naik ƒ 30/bln (NA 8536)." },
      { name: "Opperhoofd / Kepala Tambang", lo: 40, hi: 60, col: "#1f6f78", note: "ƒ 40–60/bln (Berghopman Muller s.d. ƒ 80, NA 7619_0539) + kostgeld." },
    ];

    initOrUpdateChart("chartWages", {
      tooltip: {
        trigger: "item",
        confine: true,
        formatter: (p) => {
          const r = roles[p.dataIndex];
          if (!r) return "";
          const rng = r.lo === r.hi ? `ƒ ${r.hi}/bulan` : `ƒ ${r.lo} – ƒ ${r.hi}/bulan`;
          return `<strong>${esc(r.name)}</strong><br/>Skala upah: <b>${rng}</b><br/>${esc(r.note)}`;
        },
      },
      grid: { left: 210, right: 32, top: 28, bottom: 44 },
      xAxis: {
        type: "value",
        min: -2,
        max: 66,
        name: "Upah Bulanan (Gulden / ƒ)",
        nameLocation: "middle",
        nameGap: 26,
        nameTextStyle: { color: muted, fontSize: 11.5 },
        axisLabel: { color: muted, formatter: (v) => (v < 0 ? "" : `ƒ ${v}`) },
        splitLine: { lineStyle: { color: lineCol, type: "dashed" } },
      },
      yAxis: {
        type: "category",
        data: roles.map((r) => r.name),
        axisLabel: { color: ink, fontSize: 12, fontWeight: 600 },
        axisLine: { show: false },
        axisTick: { show: false },
      },
      series: [
        {
          name: "Rentang Upah",
          type: "custom",
          renderItem: (params, api) => {
            const y = api.coord([0, api.value(0)])[1];
            const xLo = api.coord([api.value(1), 0])[0];
            const xHi = api.coord([api.value(2), 0])[0];
            const r = roles[params.dataIndex];
            return {
              type: "line",
              shape: { x1: xLo, y1: y, x2: xHi, y2: y },
              style: { stroke: r.col, lineWidth: 3.5 },
            };
          },
          data: roles.map((r, i) => [i, r.lo, r.hi]),
          silent: true,
        },
        {
          name: "Batas Bawah",
          type: "scatter",
          symbolSize: 11,
          data: roles.map((r, i) => ({
            value: [r.lo, i],
            itemStyle: { color: "#fff", borderColor: r.col, borderWidth: 2.5 },
          })),
        },
        {
          name: "Batas Atas / Patahan",
          type: "scatter",
          symbol: (val) => (val[0] === 0 ? "diamond" : "circle"),
          symbolSize: (val) => (val[0] === 0 ? 15 : 12),
          data: roles.map((r, i) => ({
            value: [r.hi, i],
            itemStyle: { color: r.col, borderColor: "#fff", borderWidth: 1.5 },
          })),
          markLine: {
            symbol: "none",
            silent: true,
            lineStyle: { color: "#a6363c", type: "dashed", width: 1.8 },
            label: { color: "#a6363c", fontWeight: 700, fontSize: 11, formatter: "Garis Patahan ƒ 0 (Effecten)" },
            data: [{ xAxis: 0 }],
          },
        },
      ],
    });
  }

  function refreshActiveCharts(tabId) {
    setTimeout(() => {
      if (tabId === "arus") renderDynamicAlluvial();
      if (tabId === "dagregister") renderDynamicTimeline();
      if (tabId === "payroll") renderDynamicWages();
    }, 45);
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function badgeHtml(status) {
    const st = String(status || "HTR_UNCHECKED").toUpperCase();
    if (st.includes("CETAK") || st.includes("VERIF") || st.includes("GT_")) {
      return `<span class="ep-badge ep-cetak">${esc(st.replace(/_/g, " "))}</span>`;
    }
    return `<span class="ep-badge ep-htr">HTR UNCHECKED</span>`;
  }

  function activateTab(tabId) {
    const wsId = TAB_TO_WORKSPACE[tabId] || "peta-enklave";
    currentWorkspace = wsId;
    currentSubTab = tabId;

    // 1. Highlight active primary workspace button
    document.querySelectorAll(".ws-tab-btn").forEach((btn) => {
      const on = btn.dataset.ws === wsId;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-selected", on ? "true" : "false");
    });

    // 2. Render contextual sub-tab strip (only when workspace has >1 subtab)
    const strip = document.getElementById("subTabBar");
    if (strip) {
      const subs = WORKSPACES[wsId].subtabs;
      if (subs.length <= 1) {
        strip.hidden = true;
        strip.innerHTML = "";
      } else {
        strip.hidden = false;
        strip.innerHTML = subs
          .map(
            (s) =>
              `<button type="button" class="subtab-btn${s.id === tabId ? " active" : ""}" data-subtab="${esc(s.id)}">${esc(s.label)}</button>`
          )
          .join("");
      }
    }

    // 3. Toggle visible panel
    document.querySelectorAll(".tab-panel").forEach((p) => {
      p.hidden = p.id !== `panel-${tabId}`;
    });

    // 4. Sync hidden legacy buttons if app.js reads them, & trigger map/chart resize
    if (tabId === "peta") {
      setTimeout(() => window.dispatchEvent(new Event("resize")), 80);
    }
    refreshActiveCharts(tabId);
  }

  function bindNavigation() {
    const wsBar = document.getElementById("workspaceTabBar");
    if (wsBar) {
      wsBar.addEventListener("click", (ev) => {
        const btn = ev.target.closest(".ws-tab-btn");
        if (!btn) return;
        const wsId = btn.dataset.ws;
        if (WORKSPACES[wsId]) {
          activateTab(WORKSPACES[wsId].defaultTab);
        }
      });
    }

    const subBar = document.getElementById("subTabBar");
    if (subBar) {
      subBar.addEventListener("click", (ev) => {
        const btn = ev.target.closest(".subtab-btn");
        if (!btn) return;
        activateTab(btn.dataset.subtab);
      });
    }

    // Intercept any jump buttons from hero phases / metrics
    document.addEventListener("click", (ev) => {
      const jump = ev.target.closest("[data-jump-tab]");
      if (jump && jump.dataset.jumpTab) {
        setTimeout(() => activateTab(jump.dataset.jumpTab), 10);
      }
    });
  }

  function renderArusBarang() {
    if (!m5cData) return;
    const cf = m5cData.commodity_flows || {};
    const meta = cf.meta || {};
    const allRecs = cf.records || [];

    const kpiEl = document.getElementById("arusKpiRow");
    if (kpiEl) {
      const bp = meta.by_post || {};
      const bd = meta.by_direction || {};
      kpiEl.innerHTML = `
        <div class="clean-kpi"><span class="clean-kpi-val">${(meta.total_records || allRecs.length).toLocaleString("id-ID")}</span><span class="clean-kpi-lbl">Total Catatan Arus (1670–1781)</span></div>
        <div class="clean-kpi"><span class="clean-kpi-val">${(bp.CINGKUK || 0).toLocaleString("id-ID")}</span><span class="clean-kpi-lbl">Pos &amp; Logie Cingkuk</span></div>
        <div class="clean-kpi"><span class="clean-kpi-val">${(bp.SALIDO || 0).toLocaleString("id-ID")}</span><span class="clean-kpi-lbl">Tambang Emas Salido</span></div>
        <div class="clean-kpi"><span class="clean-kpi-val">${(bd.MASUK || 0).toLocaleString("id-ID")} / ${(bd.KELUAR || 0).toLocaleString("id-ID")}</span><span class="clean-kpi-lbl">Masuk (Aanvoer) / Keluar (Afvoer)</span></div>
      `;
    }

    const postSel = document.getElementById("arusPostFilter");
    const dirSel = document.getElementById("arusDirFilter");
    const catSel = document.getElementById("arusCatFilter");
    const epSel = document.getElementById("arusEpFilter");
    const qInput = document.getElementById("arusSearchInput");
    const listEl = document.getElementById("arusList");
    const metaEl = document.getElementById("arusMetaCount");

    function updateList() {
      const post = postSel ? postSel.value : "ALL";
      const dir = dirSel ? dirSel.value : "ALL";
      const cat = catSel ? catSel.value : "ALL";
      const ep = epSel ? epSel.value : "ALL";
      const q = (qInput ? qInput.value : "").trim().toLowerCase();

      const filtered = allRecs.filter((r) => {
        if (post !== "ALL" && r.post !== post) return false;
        if (dir !== "ALL" && r.direction !== dir) return false;
        if (cat !== "ALL" && !(r.categories || []).includes(cat)) return false;
        if (ep !== "ALL" && r.epistemic_status !== ep) return false;
        if (q) {
          const hay = `${r.year} ${r.post} ${r.summary} ${(r.quantities || []).join(" ")} ${(r.ships || []).join(" ")} ${r.source_ref}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      if (metaEl) {
        metaEl.textContent = `Menampilkan ${Math.min(filtered.length, 60)} dari ${filtered.length} catatan terkurasi`;
      }
      if (!listEl) return;

      if (!filtered.length) {
        listEl.innerHTML = `<p class="muted" style="padding:18px 0">Tidak ada catatan arus barang yang cocok dengan filter ini.</p>`;
        return;
      }

      listEl.innerHTML = filtered
        .slice(0, 60)
        .map((r) => {
          const dirClass = r.direction === "MASUK" ? "dir-in" : r.direction === "KELUAR" ? "dir-out" : "dir-both";
          const qtys = (r.quantities || []).slice(0, 4).map((x) => `<code>${esc(x)}</code>`).join(" ");
          const ships = (r.ships || []).length ? ` · Kapal: <b>${esc(r.ships.join(", "))}</b>` : "";
          const cats = (r.categories || []).map((c) => CAT_LABELS[c] || c).join(" · ");
          return `
            <article class="pd-card">
              <div class="pd-head">
                <div class="pd-meta-row">
                  <span class="pd-year">${esc(r.year)}</span>
                  <span class="pd-post">${esc(POST_LABELS[r.post] || r.post)}</span>
                  <span class="pd-dir ${dirClass}">${esc(DIR_LABELS[r.direction] || r.direction)}</span>
                  ${badgeHtml(r.epistemic_status)}
                </div>
                <span class="mono-meta">${esc(r.source_ref)}</span>
              </div>
              <div class="pd-title">${esc(cats)}${ships}</div>
              ${qtys ? `<div class="pd-qtys">${qtys}</div>` : ""}
              <details class="pd-more">
                <summary>Lihat transkrip asli &amp; rincian sumber</summary>
                <div class="pd-more-body">
                  <p class="pd-excerpt">${esc(r.snippet || r.summary)}</p>
                  <div class="mono-meta">ID: ${esc(r.flow_id)} · Korpus: ${esc(r.source_corpus)} · Rujukan: ${esc(r.source_ref)}</div>
                </div>
              </details>
            </article>
          `;
        })
        .join("");
    }

    [postSel, dirSel, catSel, epSel].forEach((el) => el && el.addEventListener("change", updateList));
    if (qInput) qInput.addEventListener("input", updateList);
    updateList();
  }

  function renderDagregister() {
    if (!m5cData) return;
    const ops = m5cData.mine_operations || {};
    const bergEl = document.getElementById("bergraadStrip");
    if (bergEl) {
      const members = (ops.bergraad_members || [])
        .map((m) => `<li><strong>${esc(m.name)}</strong> — ${esc(m.role)} <span class="mono-meta">(${esc(m.ref)})</span></li>`)
        .join("");
      const liq = ops.liquidation_1738 || {};
      bergEl.innerHTML = `
        <div class="clean-split-2">
          <div class="clean-card">
            <h4>Dewan Tambang (<i>Bergraad</i>) Salido (1736–1738)</h4>
            <ul class="clean-list">${members}</ul>
            <p class="muted" style="margin:10px 0 0;font-size:12.5px">Tokoh kunci era awal: <b>Benjamin Olitzsch</b> (1681), <b>Gabriel Muller</b> (<i>Berghopman</i>, ƒ80/bln, NA 7619_0539), <b>Mettenius</b> (Kepala Tambang). Evakuasi likuidasi 1738 via kapal <i>${esc(liq.ship || "De Boot")}</i>: ${esc(liq.census_start || "")} → ${esc(liq.evacuated || "")}.</p>
          </div>
          <div class="clean-card">
            <h4>Dewan &amp; Struktur Logie Pulau Cingkuk (1683–1781)</h4>
            <ul class="clean-list">
              <li><strong>Struktur Dewan Pos:</strong> <i>Opperhoofd</i> (Kepala Logie), <i>Secunde</i> (Wakil), &amp; <i>Guarnisoen Boekhouder</i> (NA 8589_0189, 1683 — wafatnya <i>Boekhouder</i> <b>Hendrik Kemp</b>).</li>
              <li><strong>Regulasi Harga &amp; Pengangkatan:</strong> Penunjukan <i>Chincos Opperhoofd</i> melalui surat Padang–Air Haji (NA 8510_0453, 1721) &amp; kendali kurs emas 8 Rds/thail (NA 8518_0082, 1727).</li>
              <li><strong>Kepala Logie Cingkuk Akhir (1779–1780):</strong> <b>Thomas van Kempen Jansz</b> (NA 8577_0057–0063, 8578_0126–0166 — perkara <i>Simadang</i> Surantiah, tongkat berkepala perak <i>Sutan Namoeda</i> vs. <i>Empat Suku Sungai Pagu</i>).</li>
            </ul>
          </div>
        </div>
      `;
    }

    // Dedicated filterable Dewan Tambang & Cingkuk roster
    const dewanList = document.getElementById("dewanList");
    const dewanQ = document.getElementById("dewanSearchInput");
    const dewanScope = document.getElementById("dewanScopeFilter");
    const dewanMeta = document.getElementById("dewanMetaCount");

    function cleanPersonLabel(item, fallbackTitle) {
      const bad = /werd bekennt|onlangst|agtb|bekomen|ordre|welk door/i;
      const persons = (item.spacy_persons || []).filter((p) => p && p.length > 3 && !bad.test(p));
      if (persons.length) return persons.slice(0, 3).join(", ");
      return fallbackTitle;
    }

    const unifiedDewan = [
      ...(ops.salido_heads || []).map((x) => ({
        scope: "SALIDO",
        scopeLabel: "Dewan / Kepala Tambang Salido",
        year: x.year || "",
        ref: x.folio ? x.folio.replace("NL-HaNA_1.04.02_", "NA ") : `NA ${x.inv || ""}`,
        title: cleanPersonLabel(x, x.match || "Pejabat Tambang Salido"),
        roleNote: x.match || "Berghopman / Bergmeester / Bergraad",
        excerpt: x.snippet || "",
        status: x.status || "HTR_UNCHECKED",
      })),
      ...(ops.chinco_heads || []).map((x) => ({
        scope: "CINGKUK",
        scopeLabel: "Dewan / Kepala Logie Cingkuk",
        year: x.year || "",
        ref: x.folio ? x.folio.replace("NL-HaNA_1.04.02_", "NA ") : `NA ${x.inv || ""}`,
        title: cleanPersonLabel(x, "Opperhoofd / Dewan Logie Cingkuk"),
        roleNote: "Chincos Opperhoofd / Secunde / Boekhouder",
        excerpt: x.snippet || "",
        status: x.status || "HTR_UNCHECKED",
      })),
    ].sort((a, b) => Number(a.year || 0) - Number(b.year || 0));

    function updateDewan() {
      const sc = dewanScope ? dewanScope.value : "ALL";
      const q = (dewanQ ? dewanQ.value : "").trim().toLowerCase();
      const filtered = unifiedDewan.filter((r) => {
        if (sc !== "ALL" && r.scope !== sc) return false;
        if (q) {
          const hay = `${r.year} ${r.scopeLabel} ${r.title} ${r.roleNote} ${r.ref} ${r.excerpt}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
      if (dewanMeta) dewanMeta.textContent = `Menampilkan ${Math.min(filtered.length, 60)} dari ${filtered.length} arsip pejabat & dewan`;
      if (!dewanList) return;
      dewanList.innerHTML = filtered
        .slice(0, 60)
        .map(
          (r) => `
            <article class="pd-card">
              <div class="pd-head">
                <div class="pd-meta-row">
                  <span class="pd-year">${esc(r.year)}</span>
                  <span class="pd-post">${esc(r.scopeLabel)}</span>
                  ${badgeHtml(r.status)}
                </div>
                <span class="mono-meta">${esc(r.ref)}</span>
              </div>
              <div class="pd-title">${esc(r.title)} <span class="muted" style="font-weight:400">· ${esc(r.roleNote)}</span></div>
              <details class="pd-more">
                <summary>Lihat transkrip &amp; konteks jabatan</summary>
                <div class="pd-more-body"><p class="pd-excerpt">${esc(r.excerpt)}</p></div>
              </details>
            </article>
          `
        )
        .join("");
    }
    if (dewanQ) dewanQ.addEventListener("input", updateDewan);
    if (dewanScope) dewanScope.addEventListener("change", updateDewan);
    updateDewan();

    const dagList = document.getElementById("dagregisterList");
    const dagQ = document.getElementById("dagregisterSearch");
    const dagMeta = document.getElementById("dagregisterMeta");
    const entries = ops.dagregisters || [];

    function updateDag() {
      const q = (dagQ ? dagQ.value : "").trim().toLowerCase();
      const filtered = entries.filter((e) => {
        if (!q) return true;
        const hay = `${e.year} ${e.inv} ${e.folio} ${(e.figures || []).join(" ")} ${(e.topics || []).join(" ")} ${e.excerpt}`.toLowerCase();
        return hay.includes(q);
      });
      if (dagMeta) dagMeta.textContent = `${filtered.length} dari ${entries.length} folio Dagregister Harian Tambang`;
      if (!dagList) return;
      dagList.innerHTML = filtered
        .slice(0, 50)
        .map((e) => {
          const figs = (e.figures || []).slice(0, 4).join(", ");
          const qtys = (e.workforce_qtys || []).slice(0, 4).map((x) => `<code>${esc(x)}</code>`).join(" ");
          return `
            <article class="pd-card">
              <div class="pd-head">
                <div class="pd-meta-row">
                  <span class="pd-year">${esc(e.year)}</span>
                  <span class="pd-post">NA ${esc(e.inv)}_${esc(e.folio)}</span>
                  ${badgeHtml(e.epistemic_status)}
                </div>
                <span class="mono-meta">${esc((e.topics || []).slice(0, 3).join(" · "))}</span>
              </div>
              <div class="pd-title">${figs ? `Tokoh: ${esc(figs)}` : "Catatan Harian Tambang Salido"}</div>
              ${qtys ? `<div class="pd-qtys">${qtys}</div>` : ""}
              <details class="pd-more">
                <summary>Lihat kutipan Dagregister asli</summary>
                <div class="pd-more-body">
                  <p class="pd-excerpt">${esc(e.excerpt)}</p>
                </div>
              </details>
            </article>
          `;
        })
        .join("");
    }

    if (dagQ) dagQ.addEventListener("input", updateDag);
    updateDag();

    // Leadership roster inside progressive disclosure
    const rosterEl = document.getElementById("leadershipRosterBody");
    if (rosterEl) {
      const ch = (ops.chinco_heads || []).slice(0, 20);
      const sl = (ops.salido_heads || []).slice(0, 20);
      const fmt = (arr) =>
        arr
          .map((x) => {
            const yr = x.year || x.tahun || "";
            const nm = x.name || x.person || x.head || x.matched || JSON.stringify(x).slice(0, 80);
            const ref = x.locator || x.ref || x.folio || "";
            return `<li><span class="mono-meta">${esc(yr)}</span> <strong>${esc(nm)}</strong> <span class="muted">${esc(ref)}</span></li>`;
          })
          .join("");
      rosterEl.innerHTML = `
        <div class="clean-split-2">
          <div><h4>Kepala Tambang Salido (Cuplikan)</h4><ul class="clean-list">${fmt(sl)}</ul></div>
          <div><h4>Kepala Logie Cingkuk (1727–1781, Cuplikan)</h4><ul class="clean-list">${fmt(ch)}</ul></div>
        </div>
      `;
    }
  }

  function renderWageRatesAddon() {
    if (!m5cData) return;
    const pr = m5cData.payroll_soldijboek || {};
    const body = document.getElementById("soldijRatesBody");
    if (!body) return;
    const rates = pr.wage_rates || [];
    body.innerHTML = rates
      .slice(0, 41)
      .map(
        (r) => `
          <article class="pd-card">
            <div class="pd-head">
              <div class="pd-meta-row">
                <span class="pd-year">${esc(r.year)}</span>
                <span class="pd-post">${esc(r.roles || "Pegawai / Pekerja VOC")}</span>
                <code>${esc(r.rate_expression)}</code>
                ${badgeHtml(r.epistemic_status)}
              </div>
              <span class="mono-meta">${esc(r.locator)}</span>
            </div>
            <details class="pd-more">
              <summary>Lihat kutipan Soldijboek asli</summary>
              <div class="pd-more-body"><p class="pd-excerpt">${esc(r.excerpt)}</p></div>
            </details>
          </article>
        `
      )
      .join("");
  }

  function renderSocialDomains() {
    if (!m5cData) return;
    const soc = m5cData.social_enclosure || {};
    const recs = soc.records || [];
    const domSel = document.getElementById("sosialDomainFilter");
    const qInput = document.getElementById("sosialSearchInput");
    const listEl = document.getElementById("sosialList");
    const metaEl = document.getElementById("sosialMetaCount");
    const datukCountEl = document.getElementById("datukNonSlaveCount");
    if (datukCountEl) {
      datukCountEl.textContent = (soc.datuk_non_slave_count || 1491).toLocaleString("id-ID");
    }

    function updateSoc() {
      const dom = domSel ? domSel.value : "ALL";
      const q = (qInput ? qInput.value : "").trim().toLowerCase();
      const filtered = recs.filter((r) => {
        if (dom !== "ALL" && r.domain !== dom) return false;
        if (q) {
          const hay = `${r.year} ${r.domain} ${r.locator} ${r.matched_terms} ${r.spacy_persons} ${r.excerpt}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
      if (metaEl) metaEl.textContent = `Menampilkan ${filtered.length} cuplikan terkurasi dari 1.605 rekaman sosial`;
      if (!listEl) return;
      listEl.innerHTML = filtered
        .slice(0, 60)
        .map(
          (r) => `
            <article class="pd-card">
              <div class="pd-head">
                <div class="pd-meta-row">
                  <span class="pd-year">${esc(r.year)}</span>
                  <span class="pd-post">${esc(DOMAIN_LABELS[r.domain] || r.domain)}</span>
                  ${badgeHtml(r.epistemic_status)}
                </div>
                <span class="mono-meta">${esc(r.locator)}</span>
              </div>
              <div class="pd-title">${esc(r.matched_terms || r.domain)}${r.spacy_persons ? ` · Aktor: <b>${esc(r.spacy_persons)}</b>` : ""}</div>
              <details class="pd-more">
                <summary>Lihat transkrip &amp; rujukan arsip</summary>
                <div class="pd-more-body"><p class="pd-excerpt">${esc(r.excerpt)}</p></div>
              </details>
            </article>
          `
        )
        .join("");
    }

    if (domSel) domSel.addEventListener("change", updateSoc);
    if (qInput) qInput.addEventListener("input", updateSoc);
    updateSoc();
  }

  async function init() {
    bindNavigation();
    activateTab("peta");
    try {
      const res = await fetch("data/model5c_enclave_expansion.json?v=20261231f");
      if (res.ok) {
        m5cData = await res.json();
        renderArusBarang();
        renderDagregister();
        renderWageRatesAddon();
        renderSocialDomains();
        refreshActiveCharts(currentSubTab);
      }
      window.addEventListener("resize", () => {
        Object.values(chartInstances).forEach((ch) => ch && ch.resize());
      });
      const themeBtn = document.getElementById("btn-theme");
      if (themeBtn) {
        themeBtn.addEventListener("click", () => {
          setTimeout(() => refreshActiveCharts(currentSubTab), 60);
        });
      }
    } catch (err) {
      console.warn("Model 5C expansion bundle unavailable:", err);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
