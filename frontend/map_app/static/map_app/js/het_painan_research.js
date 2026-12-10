(() => {
  "use strict";
  const root = document.documentElement;
  root.classList.remove("no-js");
  root.classList.add("js");

  const readJson = (id) => {
    const node = document.getElementById(id);
    if (!node) return null;
    try { return JSON.parse(node.textContent); } catch (_) { return null; }
  };
  const graph = readJson("hpt-data") || { nodes: [], edges: [] };
  const evidenceRows = readJson("hpt-evidence-data") || [];
  const evidenceById = new Map(evidenceRows.map((row) => [row.passage_id, row]));
  const nodeById = new Map(graph.nodes.map((node) => [node.node_id, node]));
  const svg = document.getElementById("hpt-network");
  const networkCount = document.getElementById("hpt-network-count");
  const layout = document.querySelector(".hpt-graph-layout");
  const inspector = document.getElementById("hpt-inspector");
  const inspectorTitle = document.getElementById("inspector-title");
  const inspectorContent = document.getElementById("hpt-inspector-content");
  const closeInspector = document.getElementById("hpt-inspector-close");
  let lastTrigger = null;
  let scrollBeforeOpen = 0;
  let selectedNode = "";

  const safeText = (value) => String(value || "Tidak tersedia pada paket ini");
  const addText = (parent, tag, text, className) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    el.textContent = text;
    parent.appendChild(el);
    return el;
  };

  function renderEvidence(passageId) {
    const row = evidenceById.get(passageId);
    inspectorContent.replaceChildren();
    if (!row) {
      addText(inspectorContent, "p", "Passage tidak tersedia di paket terverifikasi.");
      return;
    }
    addText(inspectorContent, "p", `${row.source_id} · ${row.source_family}`, "hpt-source-locator");
    addText(inspectorContent, "p", `Locator: ${row.locator}`, "hpt-source-locator");
    addText(inspectorContent, "p", `Judul sumber: ${row.document_title}`);
    addText(inspectorContent, "p", `Tanggal tertulis: ${row.document_date_written || "tidak tercatat"}; tanggal diterima: ${row.document_date_received || "tidak tercatat"}; tanggal registrasi: ${row.document_date_registered || "tidak tercatat"}; tanggal terbit: ${row.document_date_published || "tidak tercatat"}.`);
    addText(inspectorContent, "h4", "Teks asli / reproduksi");
    addText(inspectorContent, "blockquote", row.original_text || "Teks tidak direproduksi pada baris paket ini.");
    if (row.normalized_text) {
      addText(inspectorContent, "h4", "Normalisasi");
      addText(inspectorContent, "blockquote", row.normalized_text);
    }
    if (row.translation) {
      addText(inspectorContent, "h4", "Terjemahan");
      addText(inspectorContent, "blockquote", row.translation);
    }
    addText(inspectorContent, "h4", "Ringkasan klaim pada paket");
    addText(inspectorContent, "p", row.claim_summary);
    addText(inspectorContent, "p", `Directness: ${row.evidence_directness}; kepastian terjemahan: ${row.translation_certainty}; kepastian identitas: ${row.identity_certainty}; folio perlu diperiksa: ${row.requires_folio_check}.`, "hpt-note");
  }

  function openEvidence(passageId, trigger) {
    if (!passageId) return;
    // Keep an in-page source path if the inspector shell is unavailable.
    if (!inspector || !inspectorContent || !layout) {
      const archive = document.querySelector(".hpt-evidence-archive");
      const row = document.getElementById(`evidence-${passageId}`);
      if (archive && row) {
        archive.open = true;
        row.scrollIntoView({ block: "start", behavior: "auto" });
        row.focus?.({ preventScroll: true });
      }
      return;
    }
    if (trigger) lastTrigger = trigger;
    scrollBeforeOpen = window.scrollY;
    inspector.hidden = false;
    layout.classList.add("has-inspector");
    inspectorTitle.textContent = `Bukti ${passageId}`;
    renderEvidence(passageId);
    requestAnimationFrame(() => {
      inspector.scrollIntoView({ block: "start", behavior: "auto" });
      closeInspector?.focus({ preventScroll: true });
    });
  }

  function closeEvidence() {
    if (!inspector || inspector.hidden) return;
    inspector.hidden = true;
    layout.classList.remove("has-inspector");
    window.scrollTo({ top: scrollBeforeOpen, behavior: "auto" });
    if (lastTrigger && document.contains(lastTrigger)) lastTrigger.focus({ preventScroll: true });
  }
  closeInspector?.addEventListener("click", closeEvidence);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && inspector && !inspector.hidden) {
      event.preventDefault();
      closeEvidence();
    }
  });
  // Delegate so every evidence control remains live, including controls
  // inside expanded tables and any rows added by later page enhancements.
  document.addEventListener("click", (event) => {
    const control = event.target.closest?.("[data-evidence]");
    if (!control) return;
    if (control.tagName === "A") event.preventDefault();
    openEvidence(control.dataset.evidence, control);
  });

  document.querySelectorAll(".hpt-filter").forEach((button) => {
    button.addEventListener("click", () => {
      const selected = button.dataset.filter;
      document.querySelectorAll(".hpt-filter").forEach((item) => {
        const active = item === button;
        item.classList.toggle("is-active", active);
        item.setAttribute("aria-pressed", String(active));
      });
      let visible = 0;
      document.querySelectorAll(".hpt-table tbody tr[data-category]").forEach((row) => {
        const show = selected === "all" || row.dataset.category === selected;
        row.hidden = !show;
        if (show) visible += 1;
      });
      const count = document.getElementById("hpt-filter-count");
      if (count) count.textContent = visible ? `Menampilkan ${visible} baris` : "Tidak ada lokus pada filter ini.";
    });
  });

  const columnFor = (type) => {
    if (type === "DOCUMENT") return 0;
    if (["INSTITUTION", "PERSON", "COLLECTIVE_ACTOR", "POLITY"].includes(type)) return 1;
    if (["EVIDENCE_PASSAGE"].includes(type)) return 3;
    return 2;
  };
  const short = (value, max = 29) => value.length > max ? `${value.slice(0, max - 1)}…` : value;

  function drawNetwork() {
    if (!svg) return;
    const chosen = new Set(Array.from(document.querySelectorAll(".hpt-layer-controls input:checked"), (el) => el.value));
    const nodes = graph.nodes.filter((node) => chosen.has(node.node_type)).slice().sort((a, b) => a.node_id.localeCompare(b.node_id));
    const ids = new Set(nodes.map((node) => node.node_id));
    const edges = graph.edges.filter((edge) => ids.has(edge.source_node_id) && ids.has(edge.target_node_id));
    const columns = [0, 1, 2, 3].map((column) => nodes.filter((node) => columnFor(node.node_type) === column));
    const maxRows = Math.max(1, ...columns.map((col) => col.length));
    const height = Math.max(300, 110 + maxRows * 66);
    const width = 1010;
    const xByColumn = [24, 270, 516, 762];
    const positions = new Map();
    svg.replaceChildren();
    const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
    title.id = "network-title"; title.textContent = "Jaringan bukti Painansch";
    const desc = document.createElementNS("http://www.w3.org/2000/svg", "desc");
    desc.id = "network-desc"; desc.textContent = "Diagram berlapis proposal-only; pilih simpul atau garis untuk membuka passage sumber.";
    svg.append(title, desc);
    columns.forEach((column, colIndex) => {
      const header = document.createElementNS("http://www.w3.org/2000/svg", "text");
      header.setAttribute("class", "hpt-network-label");
      header.setAttribute("x", String(xByColumn[colIndex]));
      header.setAttribute("y", "27");
      header.textContent = ["Dokumen", "Aktor", "Lokus / tahap / klausul", "Passage bukti"][colIndex];
      svg.appendChild(header);
      column.forEach((node, rowIndex) => positions.set(node.node_id, { x: xByColumn[colIndex], y: 52 + rowIndex * 66 }));
    });
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("height", String(height));

    const edgeGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
    edgeGroup.setAttribute("aria-label", "Hubungan proposal-only");
    edges.forEach((edge, index) => {
      const from = positions.get(edge.source_node_id); const to = positions.get(edge.target_node_id);
      if (!from || !to) return;
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      const sx = from.x + 210; const sy = from.y + 22; const tx = to.x; const ty = to.y + 22;
      const cx = (sx + tx) / 2;
      path.setAttribute("d", `M${sx},${sy} C${cx},${sy} ${cx},${ty} ${tx},${ty}`);
      const related = selectedNode && (edge.source_node_id === selectedNode || edge.target_node_id === selectedNode);
      path.setAttribute("class", `hpt-network-edge${related ? " is-related" : ""}`);
      const hit = document.createElementNS("http://www.w3.org/2000/svg", "path");
      hit.setAttribute("d", path.getAttribute("d")); hit.setAttribute("class", "hpt-network-edge-hit");
      hit.setAttribute("tabindex", "0"); hit.setAttribute("role", "button");
      hit.setAttribute("aria-label", `${edge.source_node_id} ${edge.relation} ${edge.target_node_id}; bukti ${edge.passage_id}`);
      hit.dataset.passage = edge.passage_id;
      const tip = document.createElementNS("http://www.w3.org/2000/svg", "title");
      tip.textContent = `${edge.relation} · ${edge.passage_id} · proposal-only`;
      hit.appendChild(tip);
      const activate = () => openEvidence(edge.passage_id, hit);
      hit.addEventListener("click", activate);
      hit.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); activate(); } });
      edgeGroup.append(path, hit);
    });
    svg.appendChild(edgeGroup);

    const nodeGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
    nodes.forEach((node) => {
      const pos = positions.get(node.node_id);
      const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
      g.setAttribute("class", `hpt-network-node${node.node_id === selectedNode ? " is-selected" : ""}`);
      g.setAttribute("data-type", node.node_type); g.setAttribute("tabindex", "0"); g.setAttribute("role", "button");
      g.dataset.nodeId = node.node_id;
      g.setAttribute("aria-label", `${node.label}, ${node.node_type}; proposal-only`);
      const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      rect.setAttribute("x", String(pos.x)); rect.setAttribute("y", String(pos.y)); rect.setAttribute("width", "210"); rect.setAttribute("height", "46"); rect.setAttribute("rx", "6");
      const typeText = document.createElementNS("http://www.w3.org/2000/svg", "text");
      typeText.setAttribute("x", String(pos.x + 8)); typeText.setAttribute("y", String(pos.y + 14)); typeText.setAttribute("class", "node-type"); typeText.textContent = node.node_type.replaceAll("_", " ");
      const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
      label.setAttribute("x", String(pos.x + 8)); label.setAttribute("y", String(pos.y + 34)); label.textContent = short(node.label);
      const titleEl = document.createElementNS("http://www.w3.org/2000/svg", "title"); titleEl.textContent = `${node.node_id}: ${node.label} (${node.proposal_status})`;
      g.append(rect, typeText, label, titleEl);
      const linked = graph.edges.find((edge) => edge.source_node_id === node.node_id || edge.target_node_id === node.node_id);
      const passage = (node.evidence_passage_ids || "").split(";")[0] || (linked && linked.passage_id);
      const activate = () => {
        selectedNode = node.node_id;
        drawNetwork();
        if (passage) openEvidence(passage, svg.querySelector(`[data-node-id="${CSS.escape(node.node_id)}"]`));
      };
      g.addEventListener("click", activate);
      g.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); activate(); } });
      nodeGroup.appendChild(g);
    });
    svg.appendChild(nodeGroup);
    networkCount.textContent = `Tampilan saat ini: ${nodes.length} dari ${graph.nodes.length} simpul dan ${edges.length} dari ${graph.edges.length} hubungan proposal-only. Lapisan tambahan dimuat sesuai pilihan.`;
  }
  document.querySelectorAll(".hpt-layer-controls input").forEach((input) => input.addEventListener("change", drawNetwork));
  drawNetwork();
})();
