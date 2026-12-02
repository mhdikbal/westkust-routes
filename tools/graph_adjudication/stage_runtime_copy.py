"""Build a STAGING COPY of the region-explorer runtime with the adjudication-aware graph view.
Never touches runtime 8089: reads the source runtime, writes only to <dest>. Each JS patch must
apply exactly once or the build aborts (no silent partial patches)."""
import hashlib, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from graph_adjudication import build_graph_view as B  # noqa: E402

SRC = Path(sys.argv[1]).resolve(); DEST = Path(sys.argv[2]).resolve()
DECISIONS = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None  # opsional: CSV keputusan peneliti
assert not str(DEST).startswith(str(SRC)) and not str(DEST).startswith(str(ROOT / "tools")), "dest harus terpisah"
if DEST.exists():
    raise SystemExit("dest sudah ada: " + str(DEST))
shutil.copytree(SRC, DEST, ignore=shutil.ignore_patterns("__pycache__"))
JS = DEST / "site/static/multiview-region.js"; txt = JS.read_text(encoding="utf-8"); log = []

def patch(name, old, new):
    global txt
    n = txt.count(old)
    if n != 1:
        raise SystemExit(f"PATCH {name}: ditemukan {n}x (harus 1x)")
    txt = txt.replace(old, new); log.append(name)

# P1 default layer is the confirmed layer; never fall back to candidates
patch("P1-default-layer",
"""    var c = orangLayerCounts();
    return (c.reviewed === 0 && c.candEdges > 0) ? 'candidates' : 'reviewed';""",
"""    return 'reviewed'; // G5/G6 contract: default CONFIRMED_AND_REVIEWED, candidates are opt-in""")
# P2 empty state message from the data contract
patch("P2-empty-message",
"""          ? 'Belum ada hubungan historis orang–tempat yang ditinjau peneliti. Namun tersedia kandidat berbasis bukti. Buka kandidat berbasis bukti.'""",
"""          ? ((PP && PP.empty_state_message) || 'Belum ada hubungan historis orang–tempat yang ditinjau peneliti.')""")
# P3 url state for candidate sub-layer
patch("P3-url-write", """    url.searchParams.set('orangLayer', resolvedOrangLayer());
""", """    url.searchParams.set('orangLayer', resolvedOrangLayer());
    if (state.orangLayer === 'candidates' && state.ppLayer) url.searchParams.set('ppLayer', state.ppLayer); else url.searchParams.delete('ppLayer');
""")
patch("P3-url-read", """    state.orangLayer = (ol === 'reviewed' || ol === 'candidates') ? ol : defaultOrangLayer();
""", """    state.orangLayer = (ol === 'reviewed' || ol === 'candidates') ? ol : defaultOrangLayer();
    state.ppLayer = params.get('ppLayer') || '';
""")
# P4 index audit nodes so the audit layer can draw them (not part of the historical edge index)
patch("P4-index-audit-nodes", """    (proj.layer_b_nodes || []).forEach(function (n) { ppNode.set(n.key, n); });
""", """    (proj.layer_b_nodes || []).forEach(function (n) { ppNode.set(n.key, n); });
    (proj.audit_nodes || []).forEach(function (n) { ppNode.set(n.key, n); });
""")
# P5 warning + layer tabs replace the status dropdown
a = txt.index("    var fAt = actorFilterState ? null : null;")
b = txt.index("    var edges = (PP.layer_b_edges || []).filter(function (e) { return !statusFilter || e.projection_status === statusFilter; });")
b_end = txt.index("\n", b)
new_block = r"""    var LAYERS = (PP.layers || []).filter(function (l) { return l.candidate_mode; });
    var layerId = state.ppLayer && LAYERS.some(function (l) { return l.id === state.ppLayer; }) ? state.ppLayer : 'STRONG_CANDIDATES';
    var layerDef = LAYERS.filter(function (l) { return l.id === layerId; })[0];
    var MAXE = PP.max_unfocused_visible_edges || 40;
    var warnId = 'pp-candidate-warning';
    canvas.insertAdjacentHTML('beforebegin',
      '<div class="flow-summary" id="' + warnId + '" role="alert" style="border-left:4px solid #b07d1c;background:#fff8e6;padding:8px 12px;margin:8px 0"><strong>Mode kandidat.</strong> ' + esc(PP.candidate_warning) + '</div>' +
      '<div class="actor-filterbar" id="pp-filterbar" role="tablist" aria-label="Lapisan kandidat">' +
      LAYERS.map(function (l) {
        return '<button type="button" class="quiet-button" role="tab" data-pp-layer="' + esc(l.id) + '" aria-pressed="' + (l.id === layerId ? 'true' : 'false') + '" title="' + esc(l.definition) + '">' +
          esc(l.label) + ' · ' + l.node_count + '/' + l.denominator + (l.id === 'REJECTED_AUDIT_ONLY' ? '' : ' · ' + l.edge_count + ' sisi') + '</button>';
      }).join(' ') + '</div>' +
      '<p class="quiet-note" id="pp-layer-definition" role="status">' + esc(layerDef.definition) + ' Penyebut: ' + layerDef.denominator + ' kandidat terkunci. Status identitas (penanda simpul) dan status relasi (gaya garis) berdiri sendiri.</p>');
    parent.querySelectorAll('[data-pp-layer]').forEach(function (b) {
      b.addEventListener('click', function () { state.ppLayer = b.dataset.ppLayer; state.ppFocus = ''; state.ppShowAll = false; syncUrl(true); renderNetwork(parent, r); syncNetworkDetailPanel(r); });
    });
    var layerEdgeIds = new Set(layerDef.edge_ids || []);
    var allEdges = layerId === 'REJECTED_AUDIT_ONLY' ? (PP.audit_edges || []) : (PP.layer_b_edges || []).filter(function (e) { return layerEdgeIds.has(e.edge_id); });
    var needFocus = allEdges.length > MAXE && !state.ppFocus && !state.ppShowAll;
    var edges = needFocus ? [] : allEdges.filter(function (e) { return !state.ppFocus || e.source === state.ppFocus || e.target === state.ppFocus; });"""
txt = txt[:a] + new_block + txt[b_end:]
log.append("P5-layer-tabs-warning")
# P6 clutter gate prompt (before the empty branch)
patch("P6-focus-gate", """    if (!edges.length) {
      canvas.classList.add('is-empty');
      canvas.innerHTML = '<div class="graph-empty-compact"><p><strong>Kandidat berbasis bukti</strong> — Tidak ada kandidat yang cocok dengan saringan status ini.</p>' +""",
"""    if (needFocus) {
      var focusNodes = {};
      allEdges.forEach(function (e) { [e.source, e.target].forEach(function (k) { if (ppNode.get(k)) focusNodes[k] = ppNode.get(k); }); });
      var opts = Object.values(focusNodes).sort(function (a, b) { return a.label.localeCompare(b.label); }).map(function (n) { return '<option value="' + esc(n.key) + '">' + esc(short(n.label, 60)) + '</option>'; }).join('');
      canvas.classList.add('is-empty');
      canvas.innerHTML = '<div class="graph-empty-compact" id="pp-focus-gate"><p><strong>' + esc(layerDef.label) + '</strong> memiliki ' + allEdges.length + ' sisi, melebihi ambang ' + MAXE + ' sisi tanpa fokus. ' +
        'Pilih satu orang atau tempat untuk fokus, atau tampilkan semua secara eksplisit.</p><div class="view-actions">' +
        '<label class="inline-field" for="pp-focus-pick">Fokus</label><select id="pp-focus-pick"><option value="">Pilih…</option>' + opts + '</select>' +
        '<button type="button" class="quiet-button" id="pp-show-all">Tampilkan semua (' + allEdges.length + ' sisi)</button></div></div>';
      canvas.querySelector('#pp-focus-pick').addEventListener('change', function (ev) { state.ppFocus = ev.target.value; state.selectedNode = ev.target.value; renderNetwork(parent, r); syncNetworkDetailPanel(r); });
      canvas.querySelector('#pp-show-all').addEventListener('click', function () { state.ppShowAll = true; renderNetwork(parent, r); syncNetworkDetailPanel(r); });
      state.selectedEdgeId = ''; state.isDetailPanelOpen = false;
      parent.querySelector('#network-neighbor-list').innerHTML = '';
      lastRenderedNetworkEdges = [];
      return;
    }
    if (!edges.length) {
      canvas.classList.add('is-empty');
      canvas.innerHTML = '<div class="graph-empty-compact"><p><strong>Kandidat berbasis bukti</strong> — Tidak ada sisi pada lapisan ini' + (layerId === 'REJECTED_AUDIT_ONLY' ? '' : ' dengan fokus yang dipilih') + '.</p>' +""")
patch("P6b-clear-button", """'<div class="view-actions"><button type="button" class="quiet-button" data-pp-clear="1">Hapus saringan status</button></div></div>';
      canvas.querySelectorAll('[data-pp-clear]').forEach(function (b) { b.addEventListener('click', function () { state.ppStatusFilter = ''; renderNetwork(parent, r); }); });""",
"""'<div class="view-actions"><button type="button" class="quiet-button" data-pp-clear="1">Hapus fokus</button></div></div>';
      canvas.querySelectorAll('[data-pp-clear]').forEach(function (b) { b.addEventListener('click', function () { state.ppFocus = ''; state.ppShowAll = false; renderNetwork(parent, r); }); });""")
# P7 independent styles: edge by relation status, node by identity status; dimming for focus
patch("P7-edge-style", """      .attr('class', function (e) { return 'graph-edge ' + (PP_STATUS_CLASS[e.projection_status] || 'etype-mention') + (e.edge_id === state.selectedEdgeId ? ' is-selected' : ''); })
      .attr('stroke-dasharray', function (e) { return e.style === 'dotted' ? '1.5 3' : '7 4'; })
      .attr('stroke-width', 1.6).attr('d', pathD);""",
"""      .attr('class', function (e) { return 'graph-edge etype-mention rel-' + ((PP.relation_styles || {})[e.relation_status] || 'line-dashed-light') + (e.edge_id === state.selectedEdgeId ? ' is-selected' : ''); })
      .attr('stroke-dasharray', function (e) { return ({ 'line-solid': null, 'line-dashdot': '9 3 2 3', 'line-dotted-gray': '1.5 3', 'line-red-audit': '7 4', 'line-dashed-light': '3 5' })[(PP.relation_styles || {})[e.relation_status] || 'line-dashed-light']; })
      .attr('stroke', function (e) { return e.edge_active === false ? '#b3261e' : '#7a7a7a'; })
      .attr('stroke-opacity', function (e) { return e.relation_status === 'RELATION_NOT_REVIEWED' ? 0.55 : 0.9; })
      .attr('stroke-width', 1.6).attr('d', pathD);""")
patch("P7-node-style", """      .attr('fill', function (n) { return n.kind === 'PLACE' ? '#32785e' : (n.projection_status === 'STRONG_CANDIDATE' ? '#b07d1c' : '#695477'); });""",
"""      .attr('fill', function (n) { return n.kind === 'PLACE' ? (n.identity_status === 'CANONICAL_PLACE' ? '#32785e' : '#ffffff') : ({ STRONG_CANDIDATE: '#b07d1c', WEAK_CANDIDATE: '#9d8bb0', DEFERRED_UNRESOLVED: '#8c8c8c', SPLIT_RESULT: '#695477', SPLIT_PARENT_DEPRECATED: '#cccccc', REJECTED_NO_EDGE: '#b3261e' })[n.identity_status] || '#8c8c8c'; })
      .attr('stroke', function (n) { return n.kind === 'PLACE' ? '#32785e' : (n.identity_status === 'SPLIT_RESULT' ? '#b07d1c' : '#444'); })
      .attr('stroke-width', function (n) { return n.identity_status === 'SPLIT_RESULT' || (n.kind === 'PLACE' && n.identity_status !== 'CANONICAL_PLACE') ? 2.4 : 1; })
      .attr('stroke-dasharray', function (n) { return n.identity_status === 'SPLIT_RESULT' || (n.kind === 'PLACE' && n.identity_status !== 'CANONICAL_PLACE') ? '3 2' : null; });""")
patch("P7-node-sub", """.text(function (n) { return n.kind === 'PLACE' ? 'Tempat' + (n.unresolved ? ' · belum pasti' : '') : (PP.status_labels_id[n.projection_status] || n.projection_status); });
    addNodeHitAreas(nsel);""",
""".text(function (n) { return n.kind === 'PLACE' ? (n.identity_status === 'CANONICAL_PLACE' ? 'Tempat kanonik · varian: ' + (n.source_variants || []).join(', ') : 'Tempat belum terdaftar' + (n.unresolved ? ' · belum pasti' : '')) : (n.identity_status === 'DEFERRED_UNRESOLVED' && n.blocking_reason ? 'Ditangguhkan: ' + n.blocking_reason : (PP.status_labels_id[n.projection_status] || n.projection_status)); });
    addNodeHitAreas(nsel);""")
patch("P7-dim", """    nsel.on('click', function (event, n) { event.stopPropagation(); state.selectedNode = n.key; state.selectedEdgeId = ''; renderNetwork(parent, r); syncNetworkDetailPanel(r); })""",
"""    if (state.selectedNode) {
      var nbr = new Set([state.selectedNode]);
      edges.forEach(function (e) { if (e.source === state.selectedNode || e.target === state.selectedNode) { nbr.add(e.source); nbr.add(e.target); } });
      nsel.attr('data-dimmed', function (n) { return nbr.has(n.key) ? null : 'true'; }).style('opacity', function (n) { return nbr.has(n.key) ? 1 : 0.28; });
      svg.selectAll('path.graph-edge').attr('data-dimmed', function (e) { return (e.source === state.selectedNode || e.target === state.selectedNode) ? null : 'true'; })
        .style('opacity', function (e) { return (e.source === state.selectedNode || e.target === state.selectedNode) ? 1 : 0.12; });
    }
    nsel.on('click', function (event, n) { event.stopPropagation(); state.selectedNode = n.key; state.selectedEdgeId = ''; renderNetwork(parent, r); syncNetworkDetailPanel(r); })""")
# P8 detail panels: identity vs relation, corrected locator, variants, blocking reason
patch("P8-edge-detail", """      '<p class="limitation-box">' + esc(e.display_reason) + '</p>' +
      '<p class="limitation-box"><strong>Mengapa belum disahkan:</strong>""",
"""      detailSection('Status (dipisah)', '<p><strong>Status relasi:</strong> ' + esc(e.relation_status || '') + (e.edge_active === false ? ' · <strong>Sisi ditolak (' + esc(e.edge_status) + ')</strong>: ' + esc(e.rejection_reason || '') : '') + '</p>' +
        '<p><strong>Usulan model (bukan keputusan peneliti):</strong> ' + esc(e.model_proposed_relation_status || '') + (e.relation_basis ? ' — ' + esc(e.relation_basis) : '') + '</p>' +
        '<p><strong>Status identitas ujung:</strong> ' + esc(srcN.identity_status || '') + ' / ' + esc(tgtN.identity_status || '') + '</p>' +
        '<p><strong>Kelas bukti:</strong> ' + esc(e.evidence_class || '') + ' · ' + esc(e.evidence_status || '') + (e.co_occurrence_only ? ' · <em>hanya ko-kemunculan</em>' : '') + '</p>' +
        '<p><strong>Peninjau:</strong> ' + esc(e.reviewed_by || 'belum ada') + '</p>') +
      (e.corrected_locator ? detailSection('Koreksi lokator', '<p><strong>Tercatat:</strong> ' + esc((e.locator || {}).volume || '') + ':' + esc((e.locator || {}).fragment || '') + '</p><p><strong>Terverifikasi:</strong> ' + esc(e.corrected_locator) + ' (' + esc(e.locator_correction_id) + ')</p>') : '') +
      '<p class="limitation-box">' + esc(e.display_reason) + '</p>' +
      '<p class="limitation-box"><strong>Mengapa belum disahkan:</strong>""")
patch("P8-node-detail", """      detailSection('Hubungan kandidat', rows ?""",
"""      detailSection('Status identitas', '<p><strong>' + esc(n.identity_status || '') + '</strong> · bukti: ' + esc(n.evidence_status || '') + '</p>' +
        (n.blocking_reason ? '<p><strong>' + (n.identity_status === 'DEFERRED_UNRESOLVED' ? 'Penghambat' : 'Catatan') + ':</strong> ' + esc(n.blocking_reason) + (n.next_evidence_action ? ' → ' + esc(n.next_evidence_action) : '') + '</p>' : '') +
        ((n.source_variants || []).length ? '<p><strong>Varian dalam sumber:</strong> ' + n.source_variants.map(esc).join(', ') + ' (ejaan sumber dipertahankan; bukan sisi historis)</p>' : '') +
        '<p><strong>Peninjau:</strong> ' + esc(n.reviewed_by || 'belum ada') + '</p>') +
      (n.researcher_gloss ? detailSection('Glosa peneliti' + ({TITLE_LINE: ' · garis gelar', OFFICE: ' · jabatan/lembaga', ETHNONYM: ' · kelompok', TITLE_FORM: ' · bentuk gelar'}[n.researcher_gloss.gloss_kind] || ''), '<p><strong>' + esc(n.researcher_gloss.gloss) + '</strong></p><p class="detail-meta">Bentuk dalam sumber (ejaan Belanda): ' + n.researcher_gloss.source_forms.map(esc).join(', ') + '. Hanya keterangan: identitas kandidat tidak dikonfirmasi dan ejaan sumber tidak diubah.</p>') : '') +
      (n.researcher_decision ? detailSection('Keputusan peneliti', '<p><strong>' + esc(n.researcher_decision.decision) + '</strong> · ' + esc(n.researcher_decision.decision_id) + ' · ' + esc(n.researcher_decision.decided_at) + ' · ' + esc(n.researcher_decision.identifier) + '</p>' +
        (n.split_decision ? '<p><strong>Pemisahan:</strong> diterima peneliti, belum diterapkan ke struktur graf.</p>' : '') +
        (n.same_person_candidate_of ? '<p><strong>Kandidat orang yang sama dengan:</strong> ' + esc(n.same_person_candidate_of) + ' (tautan; simpul belum digabung).</p>' : '') +
        (n.researcher_decision.basis ? '<p class="detail-meta">' + esc(n.researcher_decision.basis) + '</p>' : '') + '<p class="detail-meta">Identitas tetap kandidat; keputusan ini bukan konfirmasi identitas.</p>') : '') +
      (n.title_line_summary ? detailSection('Garis gelar: ' + esc(n.title_line_summary.label), '<p><strong>Bukan satu orang.</strong> ' + n.title_line_summary.attestation_count + ' kemunculan, ' + n.title_line_summary.first_year + '–' + n.title_line_summary.last_year + '; pemegang berurutan tidak diketahui.</p>' +
        (n.title_line_summary.exonym_origin ? '<p><strong>Asal nama (' + esc(n.title_line_summary.exonym_origin.volume) + '):</strong> ' + esc(n.title_line_summary.exonym_origin.statement) + ' — nama pemberian Belanda.</p>' : '') +
        '<ul>' + n.title_line_summary.roles_by_period.map(function (r) { return '<li><strong>' + esc(r.period) + '</strong> ' + esc(r.role) + ' · ' + esc(r.place) + ' <span class="detail-meta">(' + esc(r.note) + ')</span></li>'; }).join('') + '</ul>' +
        (n.title_line_summary.alias_statements.length ? '<p><strong>Pernyataan alias (satu pemegang pada satu waktu):</strong></p><ul>' + n.title_line_summary.alias_statements.map(function (a) { return '<li>' + esc(String(a.year)) + ' · ' + esc(a.volume) + ': “' + esc(a.quote) + '”</li>'; }).join('') + '</ul>' : '') +
        (n.title_line_summary.succession_hints.length ? '<p><strong>Petunjuk suksesi:</strong> ' + n.title_line_summary.succession_hints.map(function (h) { return esc(h.statement); }).join('; ') + '</p>' : '') +
        '<p class="detail-meta">Posisi (Salido atau wilayah lain): ' + esc(n.title_line_summary.location_status) + ' — pelacakan masih terbuka.</p>') : '') +
      detailSection('Hubungan kandidat', rows ?""")
JS.write_text(txt, encoding="utf-8")
# data + cache-busting
(DEST / "site/data/person_place_graph_projection.json").write_text(json.dumps(B.build_view(decisions_csv=DECISIONS), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
idx = DEST / "site/graph/index.html"; h = idx.read_text(encoding="utf-8"); assert h.count("multiview-region.js?v=exp1") == 1
idx.write_text(h.replace("multiview-region.js?v=exp1", "multiview-region.js?v=g6stage1"), encoding="utf-8")
(DEST / "STAGING_NOTICE.txt").write_text("Salinan staging; BUKAN runtime 8089. Dibangun oleh tools/graph_adjudication/stage_runtime_copy.py.\nSumber: " + str(SRC) + "\nPatch: " + ", ".join(log) + "\n", encoding="utf-8")
print("patches:", ", ".join(log)); print("js sha256", hashlib.sha256(JS.read_bytes()).hexdigest()[:16])
