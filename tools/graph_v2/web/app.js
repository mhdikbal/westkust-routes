(() => {
  const DATA_URL = './data/graph_v2_data.json';
  const CLUTTER_LIMIT = 60;

  const ZONE_LABELS = {
    PASISIA_UTARA: 'Pasisia Utara (Aceh–Baros–Tiku–Pariaman)',
    PASISIA_TENGAH: 'Pasisia Tengah (Padang–Koto Tangah–Pauh–Westkust)',
    PASISIA_SELATAN_7PAKSI: '7 Paksi Pesisir Selatan (Tarusan–Indrapura–Tapan)',
    DAREK: 'Darek & Pedalaman Minangkabau',
    RANTAU_TIMUR: 'Rantau Timur (Inderagiri–Jambi–Siak–Kuantan)',
    KOLONIAL_LUAR: 'Simpul Eksternal & Diaspora (Batavia–Silebar–Nias–Madagaskar–Ambon)',
  };

  const state = {
    data: null,
    domain: 'ALL',
    place: '',
    comparePlace: '',
    view: 'network',
    search: '',
    actorQuery: '',
    yearMin: 1600,
    yearMax: 1784,
    activeTiers: new Set(),
    selectedKey: '',
    selectedEdgeId: '',
    selectedMapPair: null,
    showAll: false,
    zoomBehavior: null,
    svgEl: null,
  };

  const esc = (v) => String(v ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');

  const tierColor = (tid) => {
    const t = (state.data?.metadata?.epistemic_tiers || []).find((x) => x.id === tid);
    return t ? t.color : '#5a6470';
  };

  const resolvePlaceParam = (raw) => {
    if (!raw || !state.data) return '';
    const map = state.data.metadata.legacy_key_to_place_id || {};
    return map[raw] || map[raw.toUpperCase()] || '';
  };

  const hasDomain = (item) => {
    if (state.domain === 'ALL') return true;
    return (item.domains || [item.domain]).includes(state.domain);
  };

  const nodeMatchesActorQuery = (n) => {
    const q = state.actorQuery.trim().toLowerCase();
    if (!q) return true;
    const hay = [n.label, n.key, n.source_locator, n.quote, n.anti_conflation_note].join(' ').toLowerCase();
    return hay.includes(q);
  };

  const configureNav = () => {
    const signout = document.getElementById('link-signout');
    if (signout && window.location.pathname.includes('/riset/')) {
      signout.hidden = false;
    }
  };

  const readUrlParams = () => {
    const p = new URLSearchParams(window.location.search);
    state.place = resolvePlaceParam(p.get('place') || '');
    state.comparePlace = resolvePlaceParam(p.get('compare') || '');
    const dom = p.get('domain');
    if (dom && (state.data.metadata.domains || []).some((d) => d.id === dom)) state.domain = dom;
    const vw = p.get('view');
    if (['network', 'flow', 'time', 'matrix', 'map', 'adjudication'].includes(vw)) state.view = vw;
    if (p.get('q')) {
      state.actorQuery = p.get('q');
      const aq = document.getElementById('actor-search');
      if (aq) aq.value = state.actorQuery;
    }
    if (p.get('y0')) state.yearMin = Math.max(1600, Number(p.get('y0')) || 1600);
    if (p.get('y1')) state.yearMax = Math.min(1784, Number(p.get('y1')) || 1784);
    if (state.place) state.selectedKey = state.place;
  };

  const syncUrl = () => {
    const p = new URLSearchParams();
    if (state.place) p.set('place', state.place);
    if (state.comparePlace) p.set('compare', state.comparePlace);
    if (state.domain !== 'ALL') p.set('domain', state.domain);
    if (state.view !== 'network') p.set('view', state.view);
    if (state.actorQuery.trim()) p.set('q', state.actorQuery.trim());
    if (state.yearMin > 1600) p.set('y0', String(state.yearMin));
    if (state.yearMax < 1784) p.set('y1', String(state.yearMax));
    const q = p.toString();
    history.replaceState(null, '', q ? `?${q}` : window.location.pathname);
  };

  const edgeMatchesFilter = (e, nodeByKey) => {
    if (!hasDomain(e)) return false;
    if (!state.activeTiers.has(e.epistemic_tier)) return false;
    if (e.year_end < state.yearMin || e.year_start > state.yearMax) return false;
    if (state.place || state.comparePlace) {
      const targets = new Set([state.place, state.comparePlace].filter(Boolean));
      const ep = e.place_ids || [];
      if (!ep.some((id) => targets.has(id)) && !targets.has(e.source) && !targets.has(e.target)) return false;
    }
    if (state.actorQuery.trim()) {
      const sn = nodeByKey.get(e.source);
      const tn = nodeByKey.get(e.target);
      const hay = `${e.edge_id} ${e.label} ${e.source_locator || ''} ${e.quote || ''}`.toLowerCase();
      const q = state.actorQuery.trim().toLowerCase();
      if (!hay.includes(q) && !(sn && nodeMatchesActorQuery(sn)) && !(tn && nodeMatchesActorQuery(tn))) return false;
    }
    return true;
  };

  const computeBridges = (sub) => {
    if (!state.place || !state.comparePlace || state.place === state.comparePlace) {
      return { directEdges: [], sharedNodes: [], sharedNodeKeys: new Set(), directEdgeIds: new Set(), nodesA: new Set(), nodesB: new Set() };
    }
    const pA = state.place;
    const pB = state.comparePlace;
    const incA = new Set();
    const incB = new Set();
    const nodesA = new Set();
    const nodesB = new Set();

    sub.activeEdges.forEach((e) => {
      if (e.source === pA && e.target !== pA) incA.add(e.target);
      if (e.target === pA && e.source !== pA) incA.add(e.source);
      if (e.source === pB && e.target !== pB) incB.add(e.target);
      if (e.target === pB && e.source !== pB) incB.add(e.source);
    });
    sub.visibleNodes.forEach((n) => {
      if (n.kind === 'PLACE') return;
      const ps = n.place_ids || [];
      if (ps.includes(pA) || incA.has(n.key)) nodesA.add(n.key);
      if (ps.includes(pB) || incB.has(n.key)) nodesB.add(n.key);
    });

    const directEdges = sub.activeEdges.filter((e) =>
      (nodesA.has(e.source) && nodesB.has(e.target)) ||
      (nodesB.has(e.source) && nodesA.has(e.target)) ||
      (e.source === pA && e.target === pB) ||
      (e.source === pB && e.target === pA)
    );
    const sharedNodeKeys = new Set([...nodesA].filter((k) => nodesB.has(k)));
    const sharedNodes = [...sharedNodeKeys].map((k) => sub.nodeByKey.get(k)).filter(Boolean);
    const directEdgeIds = new Set(directEdges.map((e) => e.edge_id));

    // Also mark edges attaching sharedNodes to pA or pB as bridge edges for highlighting
    sub.activeEdges.forEach((e) => {
      if (sharedNodeKeys.has(e.source) && (e.target === pA || e.target === pB)) directEdgeIds.add(e.edge_id);
      if (sharedNodeKeys.has(e.target) && (e.source === pA || e.source === pB)) directEdgeIds.add(e.edge_id);
    });

    return { directEdges, sharedNodes, sharedNodeKeys, directEdgeIds, nodesA, nodesB };
  };

  const getFilteredSubgraph = () => {
    const nodeByKey = new Map(state.data.nodes.map((n) => [n.key, n]));
    const activeEdges = state.data.edges.filter((e) => edgeMatchesFilter(e, nodeByKey));
    const auditEdges = state.activeTiers.has('AUDIT_DITOLAK')
      ? (state.data.audit_edges || []).filter((e) => hasDomain(e))
      : [];

    const connectedKeys = new Set();
    activeEdges.forEach((e) => { connectedKeys.add(e.source); connectedKeys.add(e.target); });
    auditEdges.forEach((e) => { connectedKeys.add(e.source); connectedKeys.add(e.target); });
    if (state.place) connectedKeys.add(state.place);
    if (state.comparePlace) connectedKeys.add(state.comparePlace);

    const visibleNodes = state.data.nodes.filter((n) => {
      if (connectedKeys.has(n.key)) return true;
      if (n.kind !== 'PLACE' && state.place) {
        return (n.place_ids || []).includes(state.place) && state.activeTiers.has(n.epistemic_tier)
          && hasDomain(n) && nodeMatchesActorQuery(n)
          && n.year_end >= state.yearMin && n.year_start <= state.yearMax;
      }
      return false;
    });

    const sub = { nodeByKey, activeEdges, auditEdges, visibleNodes };
    sub.bridges = computeBridges(sub);
    return sub;
  };

  const renderKpis = (sub) => {
    const adj = state.data.adjudication_summary;
    const revCount = sub.activeEdges.filter((e) => e.relation_status === 'RELATION_SUPPORTED' || e.relation_status === 'RELATION_PARTIALLY_SUPPORTED').length;
    const cards = [
      { val: state.data.summary.total_places, lbl: 'Wilayah Kanonik (0 Kosong)' },
      { val: `${sub.visibleNodes.length} / ${state.data.summary.total_nodes}`, lbl: 'Simpul Aktif / Total Korpus' },
      { val: `${sub.activeEdges.length} / ${state.data.summary.total_active_edges}`, lbl: 'Sisi Aktif / Total Korpus' },
      { val: `${revCount} / ${adj.g6_relation_decisions_applied}`, lbl: 'Relasi G6 Ditinjau Peneliti' },
      { val: `${adj.tier1_na_verified_count}/20 + ${adj.gt_pagexml_count} GT`, lbl: 'Tier 1 NA & Ground Truth' },
      { val: `${adj.voc_misconduct_count} MC · ${adj.raad_justitie_count} RvJ · ${adj.care_individuals_count} CARE`, lbl: 'Arsip Enklave Salido' },
    ];
    document.getElementById('kpi-strip').innerHTML = cards.map((c) =>
      `<div class="kpi-card"><span class="kpi-val">${esc(c.val)}</span><span class="kpi-lbl">${esc(c.lbl)}</span></div>`
    ).join('');
  };

  const renderControls = () => {
    const domSel = document.getElementById('select-domain');
    domSel.innerHTML = state.data.metadata.domains.map((d) =>
      `<option value="${esc(d.id)}" ${d.id === state.domain ? 'selected' : ''}>${esc(d.label)}</option>`
    ).join('');
    const activeDom = state.data.metadata.domains.find((d) => d.id === state.domain);
    document.getElementById('domain-desc').textContent = activeDom ? activeDom.description : '';

    document.getElementById('era-presets').innerHTML = state.data.metadata.era_presets.map((pr) => {
      const act = state.yearMin === pr.start && state.yearMax === pr.end;
      return `<button type="button" class="era-btn ${act ? 'is-active' : ''}" data-start="${pr.start}" data-end="${pr.end}">${esc(pr.label)}</button>`;
    }).join('');

    document.querySelectorAll('.era-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.yearMin = Number(btn.dataset.start);
        state.yearMax = Number(btn.dataset.end);
        document.getElementById('year-min').value = state.yearMin;
        document.getElementById('year-max').value = state.yearMax;
        state.showAll = false;
        syncUrl();
        renderAll();
      });
    });

    const tierHtml = state.data.metadata.epistemic_tiers.map((t) => {
      const checked = state.activeTiers.has(t.id) ? 'checked' : '';
      return `<label class="tier-item"><input type="checkbox" data-tier="${esc(t.id)}" ${checked}><span class="tier-dot" style="background:${esc(t.color)}"></span><span>${esc(t.label)}</span></label>`;
    }).join('');
    document.getElementById('tier-filters').innerHTML = tierHtml;
    document.querySelectorAll('[data-tier]').forEach((cb) => {
      cb.addEventListener('change', () => {
        if (cb.checked) state.activeTiers.add(cb.dataset.tier);
        else state.activeTiers.delete(cb.dataset.tier);
        renderAll();
      });
    });

    const cmpSel = document.getElementById('compare-place');
    cmpSel.innerHTML = '<option value="">— Tanpa pembanding —</option>' + state.data.places.map((p) =>
      `<option value="${esc(p.place_id)}" ${p.place_id === state.comparePlace ? 'selected' : ''}>${esc(p.canonical_label)}</option>`
    ).join('');
  };

  const renderPlaceList = () => {
    const q = state.search.trim().toLowerCase();
    const filtered = state.data.places.filter((p) => {
      if (!q) return true;
      const hay = [p.canonical_label, p.place_id, ...(p.source_variants || []), ...(p.legacy_toponym_keys || [])].join(' ').toLowerCase();
      return hay.includes(q);
    });
    document.getElementById('place-count-badge').textContent = String(filtered.length);

    const grouped = {};
    filtered.forEach((p) => {
      (grouped[p.zone] = grouped[p.zone] || []).push(p);
    });

    const html = Object.entries(grouped).map(([zone, items]) => {
      const rows = items.map((p) => {
        const cls = p.place_id === state.place ? 'is-selected' : (p.place_id === state.comparePlace ? 'is-compare' : '');
        return `<button type="button" class="place-item ${cls}" data-place-id="${esc(p.place_id)}">
          <span>${esc(p.canonical_label)}</span>
          <span class="place-meta">${esc(p.connected_node_count)} simpul</span>
        </button>`;
      }).join('');
      return `<div class="zone-heading">${esc(ZONE_LABELS[zone] || zone)}</div>${rows}`;
    }).join('');
    document.getElementById('place-list').innerHTML = html || '<p class="muted-note" style="padding:8px">Tidak ada wilayah cocok.</p>';

    document.querySelectorAll('[data-place-id]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.place = btn.dataset.placeId;
        state.selectedKey = state.place;
        state.selectedEdgeId = '';
        state.selectedMapPair = null;
        state.showAll = false;
        syncUrl();
        renderAll();
      });
    });
  };

  const renderHeaderAndCompareBanner = (sub) => {
    const pObj = state.data.places.find((p) => p.place_id === state.place);
    const cObj = state.data.places.find((p) => p.place_id === state.comparePlace);
    const title = pObj
      ? (cObj ? `${pObj.canonical_label} ↔ ${cObj.canonical_label}` : pObj.canonical_label)
      : 'Semua Wilayah Westkust & Pedalaman';
    document.getElementById('focus-title').textContent = title;
    document.getElementById('focus-subtitle').textContent =
      `Rentang ${state.yearMin}–${state.yearMax} · ${sub.visibleNodes.length} simpul · ${sub.activeEdges.length} sisi aktif` +
      (pObj && pObj.legacy_toponym_keys.length ? ` · Kode warisan: ${pObj.legacy_toponym_keys.slice(0, 3).join(', ')}` : '');

    document.querySelectorAll('#view-tabs [data-view]').forEach((tab) => {
      tab.setAttribute('aria-selected', tab.dataset.view === state.view ? 'true' : 'false');
    });

    const banner = document.getElementById('compare-banner');
    if (pObj && cObj && pObj.place_id !== cObj.place_id) {
      const b = sub.bridges;
      const directBetweenPlaces = b.directEdges.filter((e) => !b.sharedNodeKeys.has(e.source) && !b.sharedNodeKeys.has(e.target));
      const chips = [
        ...b.sharedNodes.map((n) => `<button type="button" class="bridge-chip" data-bridge-node="${esc(n.key)}">Tokoh/Simpul Bersama: ${esc(n.label.slice(0, 48))}</button>`),
        ...directBetweenPlaces.slice(0, 8).map((e) => `<button type="button" class="bridge-chip" data-bridge-edge="${esc(e.edge_id)}">Jembatan 1-Langkah: ${esc(e.label.slice(0, 48))}</button>`),
      ].join('');
      banner.hidden = false;
      banner.innerHTML = `
        <div class="compare-banner-head">
          <strong>Mode Banding: ${esc(pObj.canonical_label)} (${b.nodesA.size} simpul) ↔ ${esc(cObj.canonical_label)} (${b.nodesB.size} simpul)</strong>
          <div>
            <button type="button" id="btn-swap-compare" class="btn-mini">Tukar A↔B</button>
            <button type="button" id="btn-close-compare" class="btn-mini">Tutup Banding</button>
          </div>
        </div>
        <div>
          <strong>Jembatan langsung:</strong> ${directBetweenPlaces.length} sisi ·
          <strong>Tokoh/simpul terhubung ke kedua wilayah sekaligus:</strong> ${b.sharedNodes.length} simpul.
          ${!b.sharedNodes.length && !directBetweenPlaces.length
            ? '<span class="muted-note">Belum ditemukan individu biologis tunggal yang mengaitkan kedua wilayah ini pada filter aktif (pagar anti-konflasi tetap menolak penyatuan gelar tanpa bukti).</span>'
            : '<span class="muted-note">Klik chip di bawah untuk menyorot tokoh/sisi penghubung; garis jembatan disorot jingga di kanvas.</span>'}
        </div>
        ${chips ? `<div class="bridge-chips">${chips}</div>` : ''}`;

      document.getElementById('btn-swap-compare').addEventListener('click', () => {
        const tmp = state.place;
        state.place = state.comparePlace;
        state.comparePlace = tmp;
        state.selectedKey = state.place;
        syncUrl();
        renderAll();
      });
      document.getElementById('btn-close-compare').addEventListener('click', () => {
        state.comparePlace = '';
        syncUrl();
        renderAll();
      });
      banner.querySelectorAll('[data-bridge-node]').forEach((btn) => {
        btn.addEventListener('click', () => {
          state.selectedKey = btn.dataset.bridgeNode;
          state.selectedEdgeId = '';
          renderAll();
        });
      });
      banner.querySelectorAll('[data-bridge-edge]').forEach((btn) => {
        btn.addEventListener('click', () => {
          state.selectedEdgeId = btn.dataset.bridgeEdge;
          state.selectedKey = '';
          renderDetail(sub);
        });
      });
    } else {
      banner.hidden = true;
      banner.innerHTML = '';
    }
  };

  const renderNetworkView = (stage, sub) => {
    const edges = [...sub.activeEdges, ...sub.auditEdges];
    const hasFocus = Boolean(state.place || state.comparePlace || state.actorQuery.trim() || state.showAll);
    if (!hasFocus && edges.length > CLUTTER_LIMIT) {
      const topPlaces = [...state.data.places].sort((a, b) => (b.connected_edge_count || 0) - (a.connected_edge_count || 0));
      const opts = topPlaces.map((p) => `<option value="${esc(p.place_id)}">${esc(p.canonical_label)} (${p.connected_edge_count} sisi)</option>`).join('');
      stage.innerHTML = `<div class="clutter-gate">
        <h3>Gerbang Kepadatan Graf (${edges.length} sisi melampaui ambang ${CLUTTER_LIMIT})</h3>
        <p>Untuk menjaga keterbacaan historiografis dan mencegah tumpang tindih silang korpus, pilih satu wilayah fokus atau tampilkan graf lengkap secara eksplisit.</p>
        <div class="clutter-controls">
          <select id="gate-place-pick"><option value="">Pilih wilayah fokus…</option>${opts}</select>
          <button type="button" id="gate-show-all" class="btn-primary">Tampilkan semua (${edges.length} sisi)</button>
        </div>
      </div>`;
      document.getElementById('gate-place-pick').addEventListener('change', (ev) => {
        if (!ev.target.value) return;
        state.place = ev.target.value;
        state.selectedKey = state.place;
        syncUrl();
        renderAll();
      });
      document.getElementById('gate-show-all').addEventListener('click', () => {
        state.showAll = true;
        renderAll();
      });
      return;
    }

    if (!sub.visibleNodes.length) {
      stage.innerHTML = '<div class="clutter-gate"><p>Tidak ada simpul pada kombinasi domain, rentang tahun, dan lapisan bukti ini.</p></div>';
      return;
    }

    stage.innerHTML = `<div class="network-wrap">
      <div class="network-legend">
        <span class="legend-chip"><span class="legend-swatch" style="background:#1d6f5f"></span> Tempat Kanonik</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#2b6cb0"></span> Terverifikasi / Tier 1 / GT</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#b07d1c"></span> Kandidat / Cross-Corpus</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#d9480f"></span> Tokoh/Sisi Jembatan Banding</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#6d4c8a"></span> Jabatan Dewan / Split</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#b3261e"></span> Audit Ditolak</span>
      </div>
      <svg id="graph-svg" width="100%" height="560" viewBox="0 0 900 560"></svg>
    </div>`;

    const svgEl = document.getElementById('graph-svg');
    state.svgEl = svgEl;
    const svg = d3.select(svgEl);
    const width = 900;
    const height = 560;
    const container = svg.append('g');

    state.zoomBehavior = d3.zoom().scaleExtent([0.2, 4]).on('zoom', (event) => {
      container.attr('transform', event.transform);
    });
    svg.call(state.zoomBehavior);

    const simNodes = sub.visibleNodes.map((n) => ({ ...n }));
    const nodeMap = new Map(simNodes.map((n) => [n.key, n]));
    const simEdges = edges.filter((e) => nodeMap.has(e.source) && nodeMap.has(e.target)).map((e) => ({ ...e }));

    const isBridgeNode = (n) => sub.bridges.sharedNodeKeys.has(n.key);
    const isBridgeEdge = (e) => sub.bridges.directEdgeIds.has(e.edge_id);

    const nodeFill = (n) => {
      if (isBridgeNode(n)) return '#d9480f';
      if (n.kind === 'PLACE') return n.registry_status === 'REQUIRES_SEPARATE_ADJUDICATION' ? '#ffffff' : '#1d6f5f';
      if (n.kind === 'COUNCIL_OFFICE') return '#6d4c8a';
      if (n.epistemic_tier === 'HTR_DIVERIFIKASI_PENELITI' || n.epistemic_tier === 'TRANSKRIPSI_PENELITI_DOCX' || n.epistemic_tier === 'GT_PAGEXML_NA') return '#2b6cb0';
      if (n.epistemic_tier === 'TAMBO_ADAT_SEBAGAI_GEJALA') return '#7b4f9d';
      if (n.identity_status === 'REJECTED_NO_EDGE') return '#b3261e';
      if (n.identity_status === 'STRONG_CANDIDATE' || n.source_corpus === 'G6') return '#b07d1c';
      return '#4a5568';
    };

    const edgeDash = (e) => {
      if (e.edge_active === false) return '6 3';
      if (e.relation_status === 'RELATION_SUPPORTED' || e.relation_status === 'ARCHIVAL_ATTESTATION') return null;
      if (e.relation_status === 'RELATION_PARTIALLY_SUPPORTED') return '8 3 2 3';
      return '3 4';
    };

    const link = container.append('g').selectAll('line').data(simEdges).join('line')
      .attr('stroke', (e) => e.edge_active === false ? '#b3261e' : (isBridgeEdge(e) ? '#d9480f' : (e.relation_status === 'RELATION_SUPPORTED' ? '#1d6f5f' : '#7b8591')))
      .attr('stroke-width', (e) => (e.edge_id === state.selectedEdgeId || isBridgeEdge(e)) ? 2.8 : 1.5)
      .attr('stroke-dasharray', edgeDash)
      .attr('stroke-opacity', (e) => isBridgeEdge(e) ? 0.95 : 0.78)
      .style('cursor', 'pointer')
      .on('click', (event, e) => {
        event.stopPropagation();
        state.selectedEdgeId = e.edge_id;
        state.selectedKey = '';
        renderDetail(sub);
      });

    link.append('title').text((e) => `${e.edge_id}: ${e.label} (${e.year_start}–${e.year_end}) [${e.epistemic_tier}]`);

    const node = container.append('g').selectAll('g').data(simNodes).join('g')
      .style('cursor', 'pointer')
      .call(d3.drag()
        .on('start', (event, d) => { if (!event.active) sim.alphaTarget(0.25).restart(); d.fx = d.x; d.fy = d.y; })
        .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y; })
        .on('end', (event, d) => { if (!event.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }))
      .on('click', (event, n) => {
        event.stopPropagation();
        state.selectedKey = n.key;
        state.selectedEdgeId = '';
        renderDetail(sub);
        applyHighlight();
      });

    node.append('circle')
      .attr('r', (n) => n.kind === 'PLACE' ? 12 : (isBridgeNode(n) ? 10 : (n.kind === 'COUNCIL_OFFICE' ? 9 : 7)))
      .attr('fill', nodeFill)
      .attr('stroke', (n) => n.key === state.selectedKey ? '#17232c' : (isBridgeNode(n) ? '#ffd43b' : (n.kind === 'PLACE' ? '#134e43' : '#fff')))
      .attr('stroke-width', (n) => (n.key === state.selectedKey || isBridgeNode(n)) ? 3 : 1.5);

    node.append('text')
      .attr('dx', 12)
      .attr('dy', 4)
      .attr('font-size', (n) => (n.kind === 'PLACE' || isBridgeNode(n)) ? '11px' : '9.5px')
      .attr('font-weight', (n) => (n.kind === 'PLACE' || isBridgeNode(n)) ? '700' : '400')
      .attr('fill', '#1e242b')
      .text((n) => n.label.length > 36 ? `${n.label.slice(0, 35)}…` : n.label);

    node.append('title').text((n) => `${n.label} [${n.epistemic_tier} · ${n.identity_status || n.kind}]`);

    const applyHighlight = () => {
      if (!state.selectedKey) {
        node.style('opacity', 1);
        link.style('opacity', (e) => isBridgeEdge(e) ? 0.95 : 0.78);
        return;
      }
      const nbr = new Set([state.selectedKey]);
      simEdges.forEach((e) => {
        const s = typeof e.source === 'object' ? e.source.key : e.source;
        const t = typeof e.target === 'object' ? e.target.key : e.target;
        if (s === state.selectedKey || t === state.selectedKey) { nbr.add(s); nbr.add(t); }
      });
      node.style('opacity', (n) => nbr.has(n.key) ? 1 : 0.2);
      link.style('opacity', (e) => {
        const s = typeof e.source === 'object' ? e.source.key : e.source;
        const t = typeof e.target === 'object' ? e.target.key : e.target;
        return (s === state.selectedKey || t === state.selectedKey) ? 1 : 0.1;
      });
    };

    svg.on('click', () => {
      state.selectedKey = state.place || '';
      state.selectedEdgeId = '';
      renderDetail(sub);
      applyHighlight();
    });

    const sim = d3.forceSimulation(simNodes)
      .force('link', d3.forceLink(simEdges).id((d) => d.key).distance(88))
      .force('charge', d3.forceManyBody().strength(-195))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide().radius(22))
      .on('tick', () => {
        link
          .attr('x1', (d) => d.source.x).attr('y1', (d) => d.source.y)
          .attr('x2', (d) => d.target.x).attr('y2', (d) => d.target.y);
        node.attr('transform', (d) => `translate(${d.x},${d.y})`);
      });

    applyHighlight();
  };

  const renderFlowView = (stage, sub) => {
    const groups = {};
    sub.activeEdges.forEach((e) => {
      const k = `${e.epistemic_tier}::${e.source_corpus}`;
      (groups[k] = groups[k] || []).push(e);
    });
    const html = Object.entries(groups).map(([k, list]) => {
      const [tier, corpus] = k.split('::');
      const sample = list.slice(0, 14).map((e) => {
        const sn = sub.nodeByKey.get(e.source)?.label || e.source;
        const tn = sub.nodeByKey.get(e.target)?.label || e.target;
        return `<li><strong>${esc(sn)}</strong> → <em>${esc(e.label)}</em> → <strong>${esc(tn)}</strong><br><span class="muted-note">${esc(e.source_locator || '—')} (${e.year_start}–${e.year_end}) · Relasi: ${esc(e.relation_status)}</span></li>`;
      }).join('');
      return `<div class="data-card">
        <h3><span class="badge badge-tier" style="background:${esc(tierColor(tier))}">${esc(tier)}</span> ${esc(corpus)} (${list.length} sisi)</h3>
        <ul class="detail-list">${sample}</ul>
      </div>`;
    }).join('');
    stage.innerHTML = `<div class="card-grid">${html || '<p class="muted-note">Tidak ada alur bukti pada filter saat ini.</p>'}</div>`;
  };

  const renderTimeView = (stage) => {
    const metrics = state.data.network_metrics || {};
    const decs = metrics.geo_by_decade || [];
    const maxH = Math.max(1, ...decs.map((d) => d.shannon_entropy_bits || 0));
    const bars = decs.map((d, idx) => {
      const x = 40 + idx * 54;
      const h = ((d.shannon_entropy_bits || 0) / maxH) * 120;
      const y = 140 - h;
      const fill = d.decade === '1680s' ? '#b07d1c' : '#1d6f5f';
      return `<g>
        <rect x="${x}" y="${y}" width="34" height="${h}" fill="${fill}" rx="3"></rect>
        <text x="${x + 17}" y="${y - 4}" text-anchor="middle" font-size="9">${esc(d.shannon_entropy_bits)}</text>
        <text x="${x + 17}" y="156" text-anchor="middle" font-size="9">${esc(d.decade)}</text>
      </g>`;
    }).join('');

    const evs = state.data.timeline.filter((t) => {
      if (state.domain !== 'ALL' && t.domain !== state.domain) return false;
      if (t.year < state.yearMin || t.year > state.yearMax) return false;
      if (state.place && !(t.place_ids || []).includes(state.place)) return false;
      return true;
    });

    const eiPol = metrics.political_overall?.ei_index ?? '+0.634';
    const eiKin = metrics.kin_by_place?.ei_index ?? '0.000';

    stage.innerHTML = `
      <div class="data-card" style="margin-bottom:12px">
        <h3>Metrik Deskriptif Ranji 3D: Entropi Spasial Shannon H(t) &amp; Indeks Krackhardt E–I</h3>
        <p class="muted-note">Krackhardt E–I Politik: <strong>+${esc(eiPol)}</strong> vs Kekerabatan: <strong>${esc(eiKin)}</strong> · Puncak Entropi 1680-an: <strong>3,890 bit</strong> · Multi-Klaim Keyser: <strong>2,380 bit</strong> (6 arena).</p>
        <svg width="100%" height="170" viewBox="0 0 880 170">${bars}</svg>
      </div>
      <div>
        ${evs.map((t) => `<div class="timeline-item">
          <span class="badge">${esc(t.date_label)}</span>
          <span class="badge badge-tier" style="background:${esc(tierColor(t.epistemic_tier))}">${esc(t.epistemic_tier)}</span>
          <span class="badge">${esc(t.domain)}</span>
          <strong>${esc(t.title)}</strong>
          <div class="muted-note">Sumber: ${esc(t.locator)}</div>
        </div>`).join('') || '<p class="muted-note">Tidak ada peristiwa linimasa dalam saringan ini.</p>'}
      </div>`;
  };

  const renderMatrixView = (stage, sub) => {
    const decades = ['1620s', '1640s', '1660s', '1670s', '1680s', '1690s', '1700s', '1720s', '1730s', '1760s+'];
    const decOf = (y) => {
      if (y < 1640) return '1620s';
      if (y < 1660) return '1640s';
      if (y < 1670) return '1660s';
      if (y < 1680) return '1670s';
      if (y < 1690) return '1680s';
      if (y < 1700) return '1690s';
      if (y < 1720) return '1700s';
      if (y < 1730) return '1720s';
      if (y < 1760) return '1730s';
      return '1760s+';
    };
    const counts = {};
    sub.activeEdges.forEach((e) => {
      const d = decOf(e.year_start || 1660);
      (e.place_ids || []).forEach((pid) => {
        counts[pid] = counts[pid] || {};
        counts[pid][d] = (counts[pid][d] || 0) + 1;
      });
    });
    const rows = state.data.places.filter((p) => counts[p.place_id]).map((p) => {
      const tds = decades.map((d) => {
        const c = counts[p.place_id][d] || 0;
        const bg = c ? `rgba(29,111,95,${Math.min(0.85, 0.14 + c * 0.08)})` : 'transparent';
        const clr = c > 5 ? '#fff' : '#1e242b';
        return `<td style="background:${bg};color:${clr}">${c || '·'}</td>`;
      }).join('');
      return `<tr><td><strong>${esc(p.canonical_label)}</strong></td>${tds}</tr>`;
    }).join('');
    stage.innerHTML = `<table class="matrix-table"><thead><tr><th>Wilayah</th>${decades.map((d) => `<th>${d}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table>`;
  };

  const renderMapView = (stage, sub) => {
    const W = 880, H = 520;
    const project = (lat, lon) => {
      if (lon < 80) return { x: 75, y: 445, inset: true };
      if (lon > 112) return { x: 805, y: 445, inset: true };
      const x = 90 + ((lon - 94.5) / (108.0 - 94.5)) * 720;
      const y = 40 + ((6.0 - lat) / (6.0 - (-6.8))) * 430;
      return { x, y, inset: false };
    };
    const pos = {};
    state.data.places.forEach((p) => { pos[p.place_id] = project(p.lat, p.lon); });

    // Compute inter-place bridges via BOTH direct multi-place edges AND shared actors (Place A <- Actor X -> Place B)
    const pairMap = new Map();
    const recordPair = (p1, p2, actorNode, edgeObj, strong) => {
      if (!p1 || !p2 || p1 === p2 || !pos[p1] || !pos[p2]) return;
      const [a, b] = p1 < p2 ? [p1, p2] : [p2, p1];
      const key = `${a}__${b}`;
      if (!pairMap.has(key)) pairMap.set(key, { a, b, actors: new Map(), edges: [], hasStrong: false });
      const rec = pairMap.get(key);
      if (actorNode) rec.actors.set(actorNode.key, actorNode);
      if (edgeObj) rec.edges.push(edgeObj);
      if (strong) rec.hasStrong = true;
    };

    const actorPlaces = new Map();
    const STRONG_TIERS = new Set(['REVIEWED_G6', 'KORPUS_CETAK', 'HTR_DIVERIFIKASI_PENELITI', 'TRANSKRIPSI_PENELITI_DOCX', 'GT_PAGEXML_NA']);

    sub.activeEdges.forEach((e) => {
      const strong = STRONG_TIERS.has(e.epistemic_tier);
      const pids = e.place_ids || [];
      for (let i = 0; i < pids.length; i++) {
        for (let j = i + 1; j < pids.length; j++) {
          recordPair(pids[i], pids[j], null, e, strong);
        }
      }
      const sn = sub.nodeByKey.get(e.source);
      const tn = sub.nodeByKey.get(e.target);
      if (sn && tn) {
        if (sn.kind !== 'PLACE' && tn.kind === 'PLACE') {
          if (!actorPlaces.has(sn.key)) actorPlaces.set(sn.key, []);
          actorPlaces.get(sn.key).push({ pid: tn.key, edge: e, strong });
        } else if (tn.kind !== 'PLACE' && sn.kind === 'PLACE') {
          if (!actorPlaces.has(tn.key)) actorPlaces.set(tn.key, []);
          actorPlaces.get(tn.key).push({ pid: sn.key, edge: e, strong });
        }
      }
    });

    actorPlaces.forEach((links, actorKey) => {
      const actor = sub.nodeByKey.get(actorKey);
      for (let i = 0; i < links.length; i++) {
        for (let j = i + 1; j < links.length; j++) {
          recordPair(links[i].pid, links[j].pid, actor, links[i].edge, links[i].strong && links[j].strong);
        }
      }
    });

    const pairs = [...pairMap.entries()];
    const arcsHtml = pairs.map(([pairKey, rec]) => {
      const a = pos[rec.a], b = pos[rec.b];
      const mx = (a.x + b.x) / 2;
      const my = (a.y + b.y) / 2 - Math.min(45, Math.hypot(b.x - a.x, b.y - a.y) * 0.16);
      const count = rec.actors.size + rec.edges.length;
      const selected = state.selectedMapPair && state.selectedMapPair.key === pairKey;
      const stroke = selected ? '#d9480f' : (rec.hasStrong ? '#1d6f5f' : '#b07d1c');
      const dash = rec.hasStrong ? '' : 'stroke-dasharray="4 3"';
      const sw = selected ? 3.2 : Math.min(2.6, 1.1 + count * 0.2);
      const pNameA = state.data.places.find((x) => x.place_id === rec.a)?.canonical_label || rec.a;
      const pNameB = state.data.places.find((x) => x.place_id === rec.b)?.canonical_label || rec.b;
      return `<path class="map-arc" data-map-pair="${esc(pairKey)}" d="M${a.x},${a.y} Q${mx},${my} ${b.x},${b.y}" fill="none" stroke="${stroke}" stroke-width="${sw}" stroke-opacity="0.65" ${dash} style="cursor:pointer">
        <title>${esc(pNameA)} ↔ ${esc(pNameB)}: ${rec.actors.size} tokoh bersama, ${rec.edges.length} tautan (klik untuk detail)</title>
      </path>`;
    }).join('');

    const dots = state.data.places.map((p) => {
      const { x, y } = pos[p.place_id];
      const active = p.place_id === state.place || p.place_id === state.comparePlace;
      const r = active ? 9 : Math.min(8, 3.5 + (p.connected_node_count || 0) * 0.11);
      const fill = active ? '#b3261e' : (p.zone === 'DAREK' ? '#6d4c8a' : (p.zone === 'RANTAU_TIMUR' ? '#b07d1c' : '#1d6f5f'));
      return `<g class="map-node" data-map-place="${esc(p.place_id)}" style="cursor:pointer">
        <circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="#fff" stroke-width="1.3"></circle>
        <text x="${x + 9}" y="${y + 3}" font-size="9.5" font-weight="${active ? '700' : '400'}">${esc(p.canonical_label.split(' (')[0])}</text>
        <title>${esc(p.canonical_label)} (${p.connected_node_count} simpul)</title>
      </g>`;
    }).join('');

    stage.innerHTML = `<div class="network-wrap">
      <div class="network-legend">
        <span class="legend-chip"><span class="legend-swatch" style="background:#1d6f5f"></span> Pesisir Barat</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#6d4c8a"></span> Darek</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#b07d1c"></span> Rantau Timur</span>
        <span class="muted-note">Garis solid = Jembatan terverifikasi/arsip primer · Putus-putus = Kandidat · Klik garis lengkung untuk lihat tokoh penghubung (${pairs.length} pasangan wilayah).</span>
      </div>
      <svg width="100%" height="520" viewBox="0 0 ${W} ${H}">
        <rect width="${W}" height="${H}" fill="#f7f5ef"></rect>
        ${arcsHtml}
        ${dots}
      </svg>
    </div>`;

    document.querySelectorAll('[data-map-place]').forEach((g) => {
      g.addEventListener('click', () => {
        state.place = g.dataset.mapPlace;
        state.selectedKey = state.place;
        state.selectedMapPair = null;
        syncUrl();
        renderAll();
      });
    });
    document.querySelectorAll('[data-map-pair]').forEach((el) => {
      el.addEventListener('click', () => {
        const rec = pairMap.get(el.dataset.mapPair);
        if (!rec) return;
        state.selectedMapPair = { key: el.dataset.mapPair, a: rec.a, b: rec.b, actors: [...rec.actors.values()], edges: rec.edges };
        state.selectedKey = '';
        state.selectedEdgeId = '';
        renderDetail(sub);
      });
    });
  };

  const renderAdjudicationView = (stage) => {
    const adj = state.data.adjudication_summary;
    const guards = adj.anti_conflation_guards.map((g) =>
      `<div class="data-card"><h3><span class="badge badge-guard">${esc(g.id)}</span> ${esc(g.title)}</h3><p>${esc(g.summary)}</p></div>`
    ).join('');
    const tier1 = Object.entries(adj.tier1_na_packets || {}).map(([k, v]) =>
      `<span class="badge badge-tier" style="background:#2b6cb0">${esc(k)} · ${esc(v)}</span>`
    ).join(' ');
    const audits = (state.data.audit_edges || []).map((e) =>
      `<li><strong>${esc(e.edge_id)}</strong> (${esc(e.source)} → ${esc(e.target)}) · <span class="badge badge-guard">${esc(e.edge_status)}</span><br><span class="muted-note">${esc(e.rejection_reason)}</span></li>`
    ).join('');
    const rejActors = (state.data.audit_rejected_actors || []).map((a) =>
      `<li><strong>${esc(a.candidate_id)}</strong> — ${esc(a.display_label)} <span class="badge badge-guard">${esc(a.identity_status)}</span><br><span class="muted-note">${esc(a.blocking_reason || 'Audit only, 0 sisi historis')}</span></li>`
    ).join('');

    stage.innerHTML = `
      <div class="card-grid" style="margin-bottom:12px">
        <div class="data-card">
          <h3>Status Adjudikasi G6 (${esc(adj.g6_total_decisions_in_csv)} Baris)</h3>
          <p><strong>Identitas/Split diterapkan:</strong> ${esc(adj.g6_identity_split_applied)} · <strong>Relasi diterapkan:</strong> ${esc(adj.g6_relation_decisions_applied)}</p>
          <p class="muted-note">${esc(JSON.stringify(adj.g6_relation_breakdown))}</p>
          <p class="muted-note">Integritas: ${esc(adj.orphaned_nodes_count)} simpul yatim · ${esc(adj.dangling_active_edges_count + adj.dangling_audit_edges_count)} sisi menggantung · ${esc(adj.empty_places_count)} wilayah kosong</p>
        </div>
        <div class="data-card">
          <h3>Verifikasi Citra Asli Nationaal Archief (20/20 Tier 1 + ${esc(adj.gt_pagexml_count)} GT)</h3>
          <div>${tier1}</div>
        </div>
      </div>
      <h3>5 Pagar Anti-Konflasi Aktif</h3>
      <div class="card-grid" style="margin-bottom:12px">${guards}</div>
      <div class="card-grid">
        <div class="data-card">
          <h3>Sisi Ditolak (Audit Only — ${esc((state.data.audit_edges || []).length)} Sisi)</h3>
          <ul class="detail-list">${audits}</ul>
        </div>
        <div class="data-card">
          <h3>Aktor Ditolak (Audit Only — ${esc((state.data.audit_rejected_actors || []).length)} Aktor)</h3>
          <ul class="detail-list">${rejActors}</ul>
        </div>
      </div>`;
  };

  const renderDetail = (sub) => {
    const pane = document.getElementById('detail-pane');
    if (state.selectedMapPair) {
      const mp = state.selectedMapPair;
      const pA = state.data.places.find((x) => x.place_id === mp.a)?.canonical_label || mp.a;
      const pB = state.data.places.find((x) => x.place_id === mp.b)?.canonical_label || mp.b;
      const actorItems = mp.actors.map((a) => `<li data-node-pick="${esc(a.key)}"><strong>${esc(a.label)}</strong><br><span class="muted-note">${esc(a.epistemic_tier)} · ${esc(a.source_locator || '')}</span></li>`).join('');
      const edgeItems = mp.edges.slice(0, 12).map((e) => `<li data-edge-click="${esc(e.edge_id)}"><strong>${esc(e.label)}</strong> (${e.year_start})<br><span class="muted-note">${esc(e.source_locator || '')}</span></li>`).join('');
      pane.innerHTML = `
        <div class="detail-section">
          <h3>Jembatan Peta: ${esc(pA)} ↔ ${esc(pB)}</h3>
          <p><strong>Tokoh/Simpul Penghubung Bersama:</strong> ${mp.actors.length} · <strong>Tautan Langsung:</strong> ${mp.edges.length}</p>
          <button type="button" id="btn-open-map-compare" class="btn-primary">Buka di Mode Banding Jaringan</button>
        </div>
        <div class="detail-section">
          <h3>Daftar Tokoh Penghubung</h3>
          <ul class="detail-list">${actorItems || '<li class="muted-note">Hanya sisi langsung antar-wilayah.</li>'}</ul>
        </div>
        <div class="detail-section">
          <h3>Bukti Sisi Terkait</h3>
          <ul class="detail-list">${edgeItems}</ul>
        </div>`;
      document.getElementById('btn-open-map-compare').addEventListener('click', () => {
        state.place = mp.a;
        state.comparePlace = mp.b;
        state.view = 'network';
        state.selectedMapPair = null;
        syncUrl();
        renderAll();
      });
      pane.querySelectorAll('[data-node-pick]').forEach((li) => {
        li.addEventListener('click', () => { state.selectedKey = li.dataset.nodePick; state.selectedMapPair = null; renderDetail(sub); });
      });
      pane.querySelectorAll('[data-edge-click]').forEach((li) => {
        li.addEventListener('click', () => { state.selectedEdgeId = li.dataset.edgeClick; state.selectedMapPair = null; renderDetail(sub); });
      });
      return;
    }

    if (state.selectedEdgeId) {
      const e = [...sub.activeEdges, ...sub.auditEdges].find((x) => x.edge_id === state.selectedEdgeId);
      if (!e) return;
      pane.innerHTML = `
        <div class="detail-section">
          <h3>Sisi ${esc(e.edge_id)} (${esc(e.edge_kind)})</h3>
          <span class="badge badge-tier" style="background:${esc(tierColor(e.epistemic_tier))}">${esc(e.epistemic_tier)}</span>
          <span class="badge">${esc(e.domain)}</span>
          <p><strong>Dari:</strong> ${esc(sub.nodeByKey.get(e.source)?.label || e.source)}</p>
          <p><strong>Ke:</strong> ${esc(sub.nodeByKey.get(e.target)?.label || e.target)}</p>
        </div>
        <div class="detail-section">
          <h3>Status Relasi (Dipisah dari Identitas)</h3>
          <p><strong>Status Relasi:</strong> ${esc(e.relation_status)}</p>
          ${e.reviewed_by ? `<p><strong>Peninjau:</strong> ${esc(e.reviewed_by)} (${esc(e.reviewed_at || '')})</p>` : '<p class="muted-note">Belum melalui tinjauan G6 terpisah.</p>'}
          <p><strong>Penyatuan identitas otomatis:</strong> ${e.is_identity_merge ? 'Ya' : 'Tidak (pagar aktif)'}</p>
        </div>
        <div class="detail-section">
          <h3>Lokator, Kutipan, &amp; Catatan Kritis</h3>
          <p><strong>Lokator:</strong> ${esc(e.source_locator || '—')}</p>
          ${e.corrected_locator ? `<p><strong>Koreksi Lokator (${esc(e.locator_correction_id)}):</strong> ${esc(e.corrected_locator)}</p>` : ''}
          ${e.quote ? `<p><strong>Kutipan/Isi:</strong> “${esc(e.quote)}”</p>` : ''}
          ${e.anti_conflation_note ? `<p class="muted-note">${esc(e.anti_conflation_note)}</p>` : ''}
        </div>`;
      return;
    }

    const key = state.selectedKey || state.place;
    const n = key ? sub.nodeByKey.get(key) : null;
    if (!n) {
      pane.innerHTML = `<div class="detail-section">
        <h3>Panduan Pembacaan Graf v2</h3>
        <p>Gunakan panel kiri untuk memilih wilayah (mis. <strong>Tiku / TP-C002</strong>, <strong>Salido / TP-C005</strong>, <strong>Painan ↔ Indrapura</strong>, atau <strong>Limo Kaum ↔ Painan</strong>), lensa domain, dan lapis bukti.</p>
        <p class="muted-note">Setiap simpul menjaga pemisahan <em>status identitas</em> vs <em>status relasi</em> serta mempertahankan ejaan sumber asli.</p>
      </div>`;
      return;
    }

    const relEdges = [...sub.activeEdges, ...sub.auditEdges].filter((e) => e.source === n.key || e.target === n.key);
    const listHtml = relEdges.slice(0, 50).map((e) => {
      const otherKey = e.source === n.key ? e.target : e.source;
      const otherLbl = sub.nodeByKey.get(otherKey)?.label || otherKey;
      return `<li data-edge-click="${esc(e.edge_id)}"><strong>${esc(e.label)}</strong> ↔ ${esc(otherLbl)} <span class="muted-note">(${e.year_start})</span></li>`;
    }).join('');

    pane.innerHTML = `
      <div class="detail-section">
        <h3>${esc(n.label)}</h3>
        <span class="badge">${esc(n.kind)}</span>
        <span class="badge badge-tier" style="background:${esc(tierColor(n.epistemic_tier))}">${esc(n.epistemic_tier)}</span>
        <span class="badge">${esc(n.domain)}</span>
      </div>
      <div class="detail-section">
        <h3>Status Identitas (Terpisah dari Relasi)</h3>
        <p><strong>Status Identitas:</strong> ${esc(n.identity_status || '—')}</p>
        <p><strong>Rentang Tahun:</strong> ${esc(n.year_start)}–${esc(n.year_end)} · <strong>Korpus:</strong> ${esc(n.source_corpus)}</p>
        ${n.reviewed_by ? `<p><strong>Peninjau:</strong> ${esc(n.reviewed_by)} (${esc(n.reviewed_at || '')})</p>` : ''}
        ${(n.source_variants || []).length ? `<p><strong>Varian Ejaan Sumber:</strong> ${esc(n.source_variants.join(', '))}</p>` : ''}
      </div>
      ${n.researcher_gloss ? `<div class="detail-section">
        <h3>Glosa Peneliti</h3>
        <p><strong>${esc(n.researcher_gloss.gloss)}</strong></p>
        <p class="muted-note">${esc(n.researcher_gloss.authority || '')}</p>
      </div>` : ''}
      ${n.anti_conflation_note ? `<div class="detail-section">
        <h3>Pagar Anti-Konflasi &amp; Bukti</h3>
        <p>${esc(n.anti_conflation_note)}</p>
        <p class="muted-note">Lokator: ${esc(n.source_locator || '—')}</p>
      </div>` : ''}
      <div class="detail-section">
        <h3>Relasi Terhubung (${relEdges.length})</h3>
        <ul class="detail-list">${listHtml || '<li class="muted-note">Tidak ada sisi aktif pada saringan ini.</li>'}</ul>
      </div>
      <div class="detail-section">
        <h3>Tautan Lintas Aplikasi</h3>
        <a class="btn-link" href="../ranji-3d/">Buka di Ranji 3D ↗</a>
        <a class="btn-link" href="../enclosure/">Buka Enclosure Salido ↗</a>
      </div>`;

    pane.querySelectorAll('[data-edge-click]').forEach((li) => {
      li.addEventListener('click', () => {
        state.selectedEdgeId = li.dataset.edgeClick;
        renderDetail(sub);
      });
    });
  };

  const downloadBlob = (content, filename, mime) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  const renderAll = () => {
    const sub = getFilteredSubgraph();
    renderKpis(sub);
    renderControls();
    renderPlaceList();
    renderHeaderAndCompareBanner(sub);

    const stage = document.getElementById('view-stage');
    if (state.view === 'network') renderNetworkView(stage, sub);
    else if (state.view === 'flow') renderFlowView(stage, sub);
    else if (state.view === 'time') renderTimeView(stage);
    else if (state.view === 'matrix') renderMatrixView(stage, sub);
    else if (state.view === 'map') renderMapView(stage, sub);
    else if (state.view === 'adjudication') renderAdjudicationView(stage);

    renderDetail(sub);
  };

  const bindStaticEvents = () => {
    document.getElementById('select-domain').addEventListener('change', (ev) => {
      state.domain = ev.target.value;
      state.showAll = false;
      syncUrl();
      renderAll();
    });
    document.getElementById('place-search').addEventListener('input', (ev) => {
      state.search = ev.target.value;
      renderPlaceList();
    });
    document.getElementById('actor-search').addEventListener('input', (ev) => {
      state.actorQuery = ev.target.value;
      syncUrl();
      renderAll();
    });
    document.getElementById('year-min').addEventListener('change', (ev) => {
      state.yearMin = Math.max(1600, Number(ev.target.value) || 1600);
      syncUrl();
      renderAll();
    });
    document.getElementById('year-max').addEventListener('change', (ev) => {
      state.yearMax = Math.min(1784, Number(ev.target.value) || 1784);
      syncUrl();
      renderAll();
    });
    document.getElementById('compare-place').addEventListener('change', (ev) => {
      state.comparePlace = ev.target.value;
      syncUrl();
      renderAll();
    });
    document.getElementById('btn-all-places').addEventListener('click', () => {
      state.place = '';
      state.comparePlace = '';
      state.selectedKey = '';
      state.selectedEdgeId = '';
      state.selectedMapPair = null;
      syncUrl();
      renderAll();
    });
    document.getElementById('btn-reset-all').addEventListener('click', () => {
      state.domain = 'ALL';
      state.place = '';
      state.comparePlace = '';
      state.view = 'network';
      state.search = '';
      state.actorQuery = '';
      state.yearMin = 1600;
      state.yearMax = 1784;
      state.selectedKey = '';
      state.selectedEdgeId = '';
      state.selectedMapPair = null;
      state.showAll = false;
      state.data.metadata.epistemic_tiers.forEach((t) => state.activeTiers.add(t.id));
      document.getElementById('place-search').value = '';
      document.getElementById('actor-search').value = '';
      document.getElementById('year-min').value = '1600';
      document.getElementById('year-max').value = '1784';
      syncUrl();
      renderAll();
    });
    document.getElementById('btn-reset-zoom').addEventListener('click', () => {
      if (state.svgEl && state.zoomBehavior) {
        d3.select(state.svgEl).transition().duration(250).call(state.zoomBehavior.transform, d3.zoomIdentity);
      }
    });
    document.getElementById('btn-export-json').addEventListener('click', () => {
      const sub = getFilteredSubgraph();
      const payload = { domain: state.domain, place: state.place, compare: state.comparePlace, years: [state.yearMin, state.yearMax], nodes: sub.visibleNodes, edges: sub.activeEdges };
      downloadBlob(JSON.stringify(payload, null, 2), 'graf_v2_subgraf.json', 'application/json;charset=utf-8');
    });
    document.getElementById('btn-export-csv').addEventListener('click', () => {
      const sub = getFilteredSubgraph();
      const head = ['edge_id', 'source', 'target', 'edge_kind', 'domain', 'epistemic_tier', 'relation_status', 'year_start', 'year_end', 'source_locator'];
      const escCsv = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
      const lines = [head.join(',')].concat(sub.activeEdges.map((e) => head.map((k) => escCsv(e[k])).join(',')));
      downloadBlob(lines.join('\n'), 'graf_v2_sisi.csv', 'text/csv;charset=utf-8');
    });
    document.querySelectorAll('#view-tabs [data-view]').forEach((tab) => {
      tab.addEventListener('click', () => {
        state.view = tab.dataset.view;
        syncUrl();
        renderAll();
      });
    });
  };

  fetch(DATA_URL, { credentials: 'same-origin' })
    .then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then((data) => {
      state.data = data;
      data.metadata.epistemic_tiers.forEach((t) => state.activeTiers.add(t.id));
      configureNav();
      readUrlParams();
      bindStaticEvents();
      renderAll();
    })
    .catch((err) => {
      document.getElementById('view-stage').innerHTML = `<div class="clutter-gate"><p>Gagal memuat data graf v2: ${esc(err.message)}</p></div>`;
    });
})();
