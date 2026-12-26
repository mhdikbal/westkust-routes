(() => {
  const esc = (s) =>
    String(s ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

  const LAYER_LABELS = {
    HTR_DIVERIFIKASI_PENELITI: 'HTR Terverifikasi',
    KORPUS_CETAK: 'Korpus Cetak VOC',
    ETNOGRAFI_PRINTED: 'Etnografi Tercetak',
    TAMBO_GEJALA: 'Tambo & Adat',
    TAMBO_ADAT_SEBAGAI_GEJALA: 'Tambo & Adat',
  };

  const LAYER_COLORS = {
    HTR_DIVERIFIKASI_PENELITI: '#2b6cb0',
    KORPUS_CETAK: '#4a5568',
    ETNOGRAFI_PRINTED: '#1d6f5f',
    TAMBO_GEJALA: '#7b4f9d',
  };

  const THEME_META = {
    ALL: { label: 'Semua Tema', color: '#17232c' },
    RITUAL_MEMBANTAI_KERBAU: { label: 'Membantai Kerbau & Sumpah', color: '#9b2c2c' },
    MAKANAN_PANGAN_JAMUAN: { label: 'Makanan, Sirih-Pinang & Jamuan', color: '#b7791f' },
    ADAT_SUMPAH_HUKUM: { label: 'Hukum Adat, Sumpah & Pusako', color: '#2b6cb0' },
    ARSITEKTUR_RUANG_NAGARI: { label: 'Arsitektur Rumah Gadang & Balai', color: '#1d6f5f' },
    DAUR_HIDUP_PERHELATAN: { label: 'Daur Hidup, Perkawinan & Penghulu', color: '#805ad5' },
    BUSANA_TEKSTIL_SENJATA: { label: 'Busana, Kain, Emas & Keris', color: '#b83280' },
    MARITIM_PERTANIAN_NAFKAH: { label: 'Sawah, Tambang & Perahu', color: '#2f855a' },
    KESENIAN_PERMAINAN_BUDAYA: { label: 'Sabung Ayam, Parade & Sastra Adat', color: '#c05621' },
  };

  const SUBTABS = [
    { id: 'all', label: 'Semua Bagian' },
    { id: 'overview', label: 'Ringkasan & Peta' },
    { id: 'culture', label: 'Budaya & Kehidupan' },
    { id: 'soekoe', label: 'Suku & Uji Silang' },
    { id: 'population', label: 'Populasi & Demografi' },
    { id: 'paleo', label: 'Paleografi & Celah Riset' },
  ];

  const state = {
    ethnography: null,
    crosswalk: null,
    paleography: null,
    search: '',
    theme: 'ALL',
    layer: 'ALL',
    zone: 'ALL',
    era: 'ALL',
    placeFilter: '',
    subtab: 'all',
    viewMode: 'cards',
    cartoKey: '',
    mapTheme: 'light',
    basemapSource: 'carto',
    basemapNote: '',
    leafletMap: null,
    leafletTileLayer: null,
    leafletLayer: null,
  };

  const configureNav = () => {
    const p = window.location.pathname;
    const isRiset = p.includes('/riset/');
    const isStandaloneDir = p.includes('/riset/etnografi');
    const signout = document.getElementById('link-signout');
    if (signout && isRiset) signout.hidden = false;
    const grafLink = document.getElementById('link-graf');
    if (grafLink && isRiset) grafLink.href = isStandaloneDir ? '../graf/' : './';
    const etnLink = document.getElementById('link-etnografi');
    if (etnLink && isRiset) etnLink.href = isStandaloneDir ? './' : './etnografi.html';
    const surLink = document.getElementById('link-surat');
    if (surLink && isRiset) surLink.href = isStandaloneDir ? '../surat/' : './surat.html';
  };

  const fmtLayer = (ly) => LAYER_LABELS[ly] || ly || '';
  const themeInfo = (t) => THEME_META[t] || { label: t, color: '#1d6f5f' };

  const classifyZone = (placeText = '') => {
    const low = placeText.toLowerCase();
    if (/agam|fort de kock|batipuah|limo kaum|suruaso|sungai tarab|padang ganting|pariangan|sumpur|pagaruyung|soeliki|danau|maninjau|tilatang|kamang|kayu tanam|singkarak|darek|pedalaman|padang panjang/.test(low)) {
      return 'DAREK';
    }
    if (/padang|pariaman|pakandangan|tiku|masang|salido|painan|banda sapuluah|cingkuk|bungo pasang|air haji|pelangai|indrapura|baros|singkil|sorkam|pasaman|pesisir/.test(low)) {
      return 'PASISIA';
    }
    if (/sungai pagu|kerinci|manjuta|rantau/.test(low)) {
      return 'RANTAU';
    }
    return 'UMUM';
  };

  const classifyEra = (yrText = '') => {
    const m = String(yrText).match(/1[6789]\d{2}/);
    if (!m) return 'ADAT';
    const yr = Number(m[0]);
    if (yr < 1700) return '1600-1699';
    if (yr < 1800) return '1700-1799';
    return '1800+';
  };

  const matchPlaceCoords = (placeText, placesList) => {
    const low = (placeText || '').toLowerCase();
    const hits = [];
    for (const p of placesList) {
      if (typeof p.lat !== 'number' || typeof p.lon !== 'number') continue;
      if (p.place_id === 'PL-UMUM' || p.lat < -4.5 || p.lat > 3.5 || p.lon < 96 || p.lon > 103.5) continue;
      const names = [p.canonical_label, ...(p.source_variants || [])]
        .map((n) => String(n).toLowerCase())
        .filter((n) => n.length >= 4);
      if (names.some((n) => low.includes(n))) {
        hits.push(p);
      }
    }
    if (!hits.length && /fort de kock/.test(low)) {
      const agam = placesList.find((p) => p.place_id === 'PL-AGAM');
      if (agam) hits.push(agam);
    }
    if (!hits.length && /bungo pasang|pongo passangh/.test(low)) {
      const bp = placesList.find((p) => p.place_id === 'PL-BUNGO_PASANG');
      if (bp) hits.push(bp);
    }
    return hits;
  };

  const buildShellOnce = () => {
    const root = document.getElementById('etn-root');
    const etn = state.ethnography;
    const meta = etn.metadata || {};
    const fair = meta.fair_care_metadata || {};
    const culAll = etn.cultural_practices_rows || [];
    const soekoeAll = etn.soekoe_rows || [];
    const popAll = etn.population_rows || [];
    const cwItems = (state.crosswalk && state.crosswalk.items) || [];
    const pItems = (state.paleography && state.paleography.items) || [];
    const layers = Array.from(new Set([...culAll, ...soekoeAll, ...popAll].map((r) => r.source_layer).filter(Boolean)));

    root.innerHTML = `
      <section class="etn-hero">
        <div class="etn-hero-top">
          <div>
            <div class="etn-hero-eyebrow">Atlas Etnografi Terkurasi · Versi ${esc(fair.dataset_version || '2.0.0')} · ${esc(fair.license || 'CC-BY-4.0')}</div>
            <h1>Budaya Material, Ritual Adat, Sebaran Suku &amp; Demografi SWK</h1>
            <p class="etn-hero-lead">${esc(meta.epistemic_boundary || '')}</p>
          </div>
          <div class="etn-kpi-grid">
            <div class="etn-kpi-card"><span class="etn-kpi-val">${culAll.length}</span><span class="etn-kpi-lbl">Praktik Budaya (8 Tema)</span></div>
            <div class="etn-kpi-card"><span class="etn-kpi-val">${soekoeAll.length}</span><span class="etn-kpi-lbl">Catatan Suku &amp; Klan</span></div>
            <div class="etn-kpi-card"><span class="etn-kpi-val">${cwItems.length}</span><span class="etn-kpi-lbl">Nagari Uji Silang</span></div>
            <div class="etn-kpi-card"><span class="etn-kpi-val">${popAll.length}</span><span class="etn-kpi-lbl">Demografi Terpisah</span></div>
            <div class="etn-kpi-card"><span class="etn-kpi-val">${pItems.length}</span><span class="etn-kpi-lbl">Folio Paleografi HTR</span></div>
          </div>
        </div>
      </section>

      <div class="etn-subtabs" role="navigation" aria-label="Sub-bagian etnografi">
        <div class="etn-subtab-group" id="etn-subtab-group">
          ${SUBTABS.map((t) => `<button type="button" class="etn-subtab-btn${state.subtab === t.id ? ' active' : ''}" data-subtab="${esc(t.id)}">${esc(t.label)}</button>`).join('')}
        </div>
        <div class="etn-view-toggle" role="group" aria-label="Mode tampilan budaya">
          <button type="button" id="btn-view-cards" class="${state.viewMode === 'cards' ? 'active' : ''}">Kartu Editorial</button>
          <button type="button" id="btn-view-table" class="${state.viewMode === 'table' ? 'active' : ''}">Tabel Audit</button>
        </div>
      </div>

      <div class="etn-filter-panel">
        <div class="etn-theme-chips" id="etn-theme-chips"></div>
        <div class="etn-toolbar">
          <input id="etn-search-input" type="search" value="${esc(state.search)}" placeholder="Cari kerbau, sirih-pinang, rumah gadang, keris, sabung ayam, suku, atau folio NA…">
          <select id="etn-theme-select" aria-label="Pilih tema budaya">
            ${Object.entries(THEME_META).map(([k, info]) => `<option value="${esc(k)}"${state.theme === k ? ' selected' : ''}>${esc(info.label)}</option>`).join('')}
          </select>
          <select id="etn-layer-select" aria-label="Pilih lapisan sumber">
            <option value="ALL">Semua Lapisan Sumber</option>
            ${layers.map((ly) => `<option value="${esc(ly)}"${state.layer === ly ? ' selected' : ''}>${esc(fmtLayer(ly))}</option>`).join('')}
          </select>
          <select id="etn-zone-select" aria-label="Pilih zona wilayah">
            <option value="ALL">Semua Zona</option>
            <option value="DAREK">Darek (Pedalaman)</option>
            <option value="PASISIA">Pasisia (Pesisir)</option>
            <option value="RANTAU">Rantau Selatan</option>
            <option value="UMUM">Umum / Lintas Wilayah</option>
          </select>
          <select id="etn-era-select" aria-label="Pilih abad atau era">
            <option value="ALL">Semua Periode</option>
            <option value="1600-1699">Abad XVII (1600–1699)</option>
            <option value="1700-1799">Abad XVIII (1700–1799)</option>
            <option value="1800+">Abad XIX–XX (1800+)</option>
            <option value="ADAT">Tambo / Naskah Adat</option>
          </select>
        </div>
        <div id="etn-active-place-bar" style="display:none;align-items:center;gap:8px;font-size:0.8rem"></div>
      </div>

      <div id="etn-dynamic-body" class="etn-shell"></div>
    `;

    document.getElementById('etn-search-input').addEventListener('input', (ev) => {
      state.search = ev.target.value;
      renderDynamic();
    });
    document.getElementById('etn-theme-select').addEventListener('change', (ev) => {
      state.theme = ev.target.value;
      renderDynamic();
    });
    document.getElementById('etn-layer-select').addEventListener('change', (ev) => {
      state.layer = ev.target.value;
      renderDynamic();
    });
    document.getElementById('etn-zone-select').addEventListener('change', (ev) => {
      state.zone = ev.target.value;
      renderDynamic();
    });
    document.getElementById('etn-era-select').addEventListener('change', (ev) => {
      state.era = ev.target.value;
      renderDynamic();
    });
    document.getElementById('btn-view-cards').addEventListener('click', () => {
      state.viewMode = 'cards';
      syncControlUI();
      renderDynamic();
    });
    document.getElementById('btn-view-table').addEventListener('click', () => {
      state.viewMode = 'table';
      syncControlUI();
      renderDynamic();
    });
    document.querySelectorAll('#etn-subtab-group .etn-subtab-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.subtab = btn.dataset.subtab;
        syncControlUI();
        renderDynamic();
      });
    });
  };

  const syncControlUI = () => {
    document.querySelectorAll('#etn-subtab-group .etn-subtab-btn').forEach((b) => {
      b.classList.toggle('active', b.dataset.subtab === state.subtab);
    });
    const cBtn = document.getElementById('btn-view-cards');
    const tBtn = document.getElementById('btn-view-table');
    if (cBtn) cBtn.classList.toggle('active', state.viewMode === 'cards');
    if (tBtn) tBtn.classList.toggle('active', state.viewMode === 'table');
    const tSel = document.getElementById('etn-theme-select');
    if (tSel) tSel.value = state.theme;
  };

  const renderThemeChips = (culAll) => {
    const wrap = document.getElementById('etn-theme-chips');
    if (!wrap) return;
    const counts = { ALL: culAll.length };
    for (const r of culAll) {
      counts[r.domain_theme] = (counts[r.domain_theme] || 0) + 1;
    }
    wrap.innerHTML = Object.entries(THEME_META)
      .map(([k, info]) => `
        <button type="button" class="etn-theme-chip${state.theme === k ? ' active' : ''}" data-theme="${esc(k)}" style="--chip-color:${info.color}">
          <span class="dot"></span>
          <span>${esc(info.label)}</span>
          <span class="cnt">${counts[k] || 0}</span>
        </button>
      `)
      .join('');
    wrap.querySelectorAll('.etn-theme-chip').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.theme = btn.dataset.theme;
        syncControlUI();
        renderDynamic();
      });
    });
  };

  const updateEtnBasemapStatusChip = () => {
    const chip = document.getElementById('etn-basemap-status-chip');
    if (!chip) return;
    chip.textContent = state.basemapNote || 'Basemap: CARTO';
    chip.classList.toggle('is-osm', state.basemapSource === 'osm_fallback');
    const tilePane = state.leafletMap?.getPane('tilePane');
    if (tilePane) {
      tilePane.classList.toggle('osm-dark-filter', state.basemapSource === 'osm_fallback' && state.mapTheme === 'dark');
    }
  };

  const applyEtnBasemap = (forceOsmFallback = false) => {
    if (!state.leafletMap || !window.L) return;
    if (state.leafletTileLayer) state.leafletMap.removeLayer(state.leafletTileLayer);
    const isLocalHost = ['127.0.0.1', 'localhost'].includes(window.location.hostname);
    const useOsmLocal = forceOsmFallback || (isLocalHost && !state.cartoKey);

    if (useOsmLocal) {
      state.basemapSource = 'osm_fallback';
      state.basemapNote = forceOsmFallback
        ? 'Basemap: OpenStreetMap fallback (tile CARTO gagal/ditolak di lokal)'
        : 'Basemap: OpenStreetMap lokal (CARTO_BASEMAP_KEY kosong di .env lokal; produksi aktif via API config)';
      state.leafletTileLayer = window.L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: "&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a> contributors",
        maxZoom: 19,
      }).addTo(state.leafletMap);
      updateEtnBasemapStatusChip();
      return;
    }

    const styleName = state.mapTheme === 'dark' ? 'dark_all' : 'light_all';
    const keySuffix = state.cartoKey ? `?key=${encodeURIComponent(state.cartoKey)}` : '';
    const tileUrl = `https://{s}.basemaps.cartocdn.com/${styleName}/{z}/{x}/{y}{r}.png${keySuffix}`;
    state.basemapSource = 'carto';
    state.basemapNote = state.cartoKey
      ? 'Basemap: CARTO (API key aktif)'
      : 'Basemap: CARTO (CARTO_BASEMAP_KEY belum terpasang pada server)';
    let errCount = 0;
    const layer = window.L.tileLayer(tileUrl, {
      attribution: "&copy; <a href='https://carto.com/'>CARTO</a> &copy; OpenStreetMap contributors",
      subdomains: 'abcd',
      maxZoom: 19,
    });
    if (isLocalHost) {
      layer.on('tileerror', () => {
        errCount += 1;
        if (errCount >= 3 && state.basemapSource === 'carto') {
          applyEtnBasemap(true);
        }
      });
    }
    state.leafletTileLayer = layer.addTo(state.leafletMap);
    updateEtnBasemapStatusChip();
  };

  const renderAnalytics = (culAll, soekoeAll, popAll, culFiltered) => {
    const placesList = (state.ethnography.places_registry && state.ethnography.places_registry.places) || [];
    const mapBox = document.getElementById('etn-spatial-map');
    if (mapBox) {
      const placeStats = new Map();
      const registerItem = (row, kind) => {
        const matched = matchPlaceCoords(row.place_std || '', placesList);
        for (const p of matched) {
          if (!placeStats.has(p.place_id)) {
            placeStats.set(p.place_id, { place: p, cul: 0, soekoe: 0, pop: 0, themes: new Set() });
          }
          const st = placeStats.get(p.place_id);
          st[kind] += 1;
          if (row.domain_theme) st.themes.add(row.domain_theme);
        }
      };
      culFiltered.forEach((r) => registerItem(r, 'cul'));
      soekoeAll.forEach((r) => registerItem(r, 'soekoe'));
      popAll.forEach((r) => registerItem(r, 'pop'));
      const points = Array.from(placeStats.values()).map((st) => ({
        ...st,
        total: st.cul + st.soekoe + st.pop,
      }));

      if (window.L && typeof window.L.map === 'function') {
        if (state.leafletMap) {
          state.leafletMap.remove();
          state.leafletMap = null;
          state.leafletTileLayer = null;
        }
        const map = window.L.map(mapBox, { scrollWheelZoom: false }).setView([-0.75, 100.45], 7);
        state.leafletMap = map;
        applyEtnBasemap();
        points.forEach((pt) => {
          const zc = pt.place.zone === 'DAREK' ? '#1d6f5f' : pt.place.zone.includes('PASISIA') ? '#b7791f' : '#2b6cb0';
          const isSel = state.placeFilter && state.placeFilter === pt.place.canonical_label;
          const marker = window.L.circleMarker([pt.place.lat, pt.place.lon], {
            radius: Math.min(18, 6 + pt.total * 0.9),
            color: isSel ? '#9b2c2c' : '#17232c',
            weight: isSel ? 2.5 : 1.2,
            fillColor: isSel ? '#e53e3e' : zc,
            fillOpacity: 0.82,
          }).addTo(map);
          marker.bindTooltip(
            `<strong>${esc(pt.place.canonical_label)}</strong> (${esc(pt.place.zone)})<br>Budaya: ${pt.cul} · Suku: ${pt.soekoe} · Populasi: ${pt.pop}`,
            { direction: 'top' }
          );
          marker.on('click', () => {
            state.placeFilter = state.placeFilter === pt.place.canonical_label ? '' : pt.place.canonical_label;
            renderDynamic();
          });
        });
      } else if (window.d3) {
        const d3 = window.d3;
        mapBox.innerHTML = '';
        const w = mapBox.clientWidth || 560;
        const h = 360;
        const svg = d3.select(mapBox).append('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('width', '100%').attr('height', h);
        svg.append('rect').attr('width', w).attr('height', h).attr('fill', '#eef3ef');
        const x = d3.scaleLinear().domain([97.5, 102.2]).range([36, w - 30]);
        const y = d3.scaleLinear().domain([2.5, -3.2]).range([24, h - 26]);
        svg.selectAll('circle')
          .data(points)
          .enter()
          .append('circle')
          .attr('cx', (d) => x(d.place.lon))
          .attr('cy', (d) => y(d.place.lat))
          .attr('r', (d) => Math.min(16, 5 + d.total * 0.8))
          .attr('fill', (d) => (d.place.zone === 'DAREK' ? '#1d6f5f' : '#b7791f'))
          .attr('stroke', '#17232c')
          .attr('stroke-width', 1.2)
          .style('cursor', 'pointer')
          .on('click', (_, d) => {
            state.placeFilter = state.placeFilter === d.place.canonical_label ? '' : d.place.canonical_label;
            renderDynamic();
          })
          .append('title')
          .text((d) => `${d.place.canonical_label}: ${d.total} catatan`);
        svg.selectAll('text.lbl')
          .data(points)
          .enter()
          .append('text')
          .attr('x', (d) => x(d.place.lon) + 8)
          .attr('y', (d) => y(d.place.lat) + 3)
          .attr('font-size', '10px')
          .attr('fill', '#1e242b')
          .text((d) => d.place.canonical_label);
      }
    }

    // Chart 1: 8 Themes x Source Layer (D3 SVG)
    const chartThemes = document.getElementById('etn-chart-themes');
    if (chartThemes && window.d3) {
      const d3 = window.d3;
      chartThemes.innerHTML = '';
      const themesOrder = Object.keys(THEME_META).filter((k) => k !== 'ALL');
      const layersOrder = ['ETNOGRAFI_PRINTED', 'HTR_DIVERIFIKASI_PENELITI', 'KORPUS_CETAK', 'TAMBO_GEJALA'];
      const data = themesOrder.map((t) => {
        const sub = culAll.filter((r) => r.domain_theme === t);
        const obj = { theme: t, label: themeInfo(t).label, total: sub.length };
        layersOrder.forEach((ly) => {
          obj[ly] = sub.filter((r) => r.source_layer === ly).length;
        });
        return obj;
      });
      const w = 520;
      const rowH = 23;
      const padL = 195;
      const padR = 36;
      const h = themesOrder.length * rowH + 24;
      const maxTot = Math.max(1, d3.max(data, (d) => d.total));
      const x = d3.scaleLinear().domain([0, maxTot]).range([0, w - padL - padR]);
      const svg = d3.select(chartThemes).append('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('width', '100%');
      const g = svg.selectAll('g.row').data(data).enter().append('g')
        .attr('transform', (_, i) => `translate(0, ${i * rowH + 4})`)
        .style('cursor', 'pointer')
        .on('click', (_, d) => {
          state.theme = state.theme === d.theme ? 'ALL' : d.theme;
          syncControlUI();
          renderDynamic();
        });
      g.append('text')
        .attr('x', padL - 8)
        .attr('y', 13)
        .attr('text-anchor', 'end')
        .attr('font-size', '10.5px')
        .attr('font-weight', (d) => (state.theme === d.theme ? '700' : '500'))
        .attr('fill', '#1e242b')
        .text((d) => d.label.slice(0, 31));
      g.each(function (d) {
        let cur = padL;
        const rowG = d3.select(this);
        layersOrder.forEach((ly) => {
          const v = d[ly] || 0;
          if (!v) return;
          const bw = x(v);
          rowG.append('rect')
            .attr('x', cur)
            .attr('y', 3)
            .attr('width', Math.max(2, bw))
            .attr('height', 13)
            .attr('rx', 2)
            .attr('fill', LAYER_COLORS[ly] || '#4a5568')
            .append('title')
            .text(`${d.label} — ${fmtLayer(ly)}: ${v}`);
          cur += bw;
        });
        rowG.append('text')
          .attr('x', cur + 5)
          .attr('y', 13)
          .attr('font-size', '10px')
          .attr('font-weight', '700')
          .attr('fill', '#334155')
          .text(d.total);
      });
    }

    // Chart 2: Matrix Zone x 8 Themes
    const chartMat = document.getElementById('etn-chart-matrix');
    if (chartMat && window.d3) {
      const d3 = window.d3;
      chartMat.innerHTML = '';
      const zones = ['DAREK', 'PASISIA', 'RANTAU', 'UMUM'];
      const themesOrder = Object.keys(THEME_META).filter((k) => k !== 'ALL');
      const w = 520;
      const h = 148;
      const padL = 72;
      const cellW = (w - padL - 12) / themesOrder.length;
      const cellH = 24;
      const svg = d3.select(chartMat).append('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('width', '100%');
      themesOrder.forEach((t, ci) => {
        svg.append('text')
          .attr('x', padL + ci * cellW + cellW / 2)
          .attr('y', 16)
          .attr('text-anchor', 'middle')
          .attr('font-size', '9px')
          .attr('fill', '#3a434d')
          .text(themeInfo(t).label.split(' ')[0].replace(',', ''));
      });
      zones.forEach((z, ri) => {
        const y0 = 26 + ri * (cellH + 4);
        svg.append('text').attr('x', padL - 6).attr('y', y0 + 16).attr('text-anchor', 'end').attr('font-size', '10px').attr('font-weight', '600').attr('fill', '#1e242b').text(z);
        themesOrder.forEach((t, ci) => {
          const cnt = culAll.filter((r) => r.domain_theme === t && classifyZone(r.place_std) === z).length;
          const x0 = padL + ci * cellW + 2;
          svg.append('rect')
            .attr('x', x0)
            .attr('y', y0)
            .attr('width', cellW - 4)
            .attr('height', cellH)
            .attr('rx', 4)
            .attr('fill', cnt === 0 ? '#f1ede3' : cnt >= 3 ? '#1d6f5f' : '#85bfb3')
            .attr('stroke', '#d9d2c2');
          svg.append('text')
            .attr('x', x0 + (cellW - 4) / 2)
            .attr('y', y0 + 16)
            .attr('text-anchor', 'middle')
            .attr('font-size', '10px')
            .attr('font-weight', '700')
            .attr('fill', cnt >= 3 ? '#ffffff' : '#1e242b')
            .text(cnt);
        });
      });
    }
  };

  const renderDynamic = () => {
    const etn = state.ethnography;
    const body = document.getElementById('etn-dynamic-body');
    if (!etn || !body) return;

    const culAll = etn.cultural_practices_rows || [];
    const soekoeAll = etn.soekoe_rows || [];
    const popAll = etn.population_rows || [];
    const gaps = (etn.gaps_bundle && etn.gaps_bundle.key_ethnographic_gaps) || [];
    const bgRows = etn.bg_catalog || [];
    const cwItems = (state.crosswalk && state.crosswalk.items) || [];
    const pItems = (state.paleography && state.paleography.items) || [];

    renderThemeChips(culAll);

    const placeBar = document.getElementById('etn-active-place-bar');
    if (placeBar) {
      if (state.placeFilter) {
        placeBar.style.display = 'flex';
        placeBar.innerHTML = `<span>Filter Wilayah Peta: <strong>${esc(state.placeFilter)}</strong></span> <button type="button" class="etn-pill-clear" id="btn-clear-place">Hapus Filter Wilayah</button>`;
        document.getElementById('btn-clear-place').addEventListener('click', () => {
          state.placeFilter = '';
          renderDynamic();
        });
      } else {
        placeBar.style.display = 'none';
      }
    }

    const q = state.search.trim().toLowerCase();
    const pf = state.placeFilter.trim().toLowerCase();
    const matchesQuery = (obj) => !q || Object.values(obj).join(' ').toLowerCase().includes(q);
    const matchesPlace = (obj) => !pf || String(obj.place_std || obj.nagari_or_corridor || obj.place_scope || '').toLowerCase().includes(pf);
    const matchesLayer = (obj) => state.layer === 'ALL' || obj.source_layer === state.layer;
    const matchesZone = (obj) => state.zone === 'ALL' || classifyZone(obj.place_std || obj.nagari_or_corridor || '') === state.zone;
    const matchesEra = (obj) => state.era === 'ALL' || classifyEra(obj.year_or_era || '') === state.era;

    const culFiltered = culAll.filter(
      (r) => (state.theme === 'ALL' || r.domain_theme === state.theme) && matchesLayer(r) && matchesZone(r) && matchesEra(r) && matchesPlace(r) && matchesQuery(r)
    );
    const soekoeFiltered = soekoeAll.filter((r) => matchesLayer(r) && matchesZone(r) && matchesPlace(r) && matchesQuery(r));
    const popFiltered = popAll.filter((r) => matchesLayer(r) && matchesZone(r) && matchesPlace(r) && matchesQuery(r));
    const cwFiltered = cwItems.filter((c) => matchesPlace(c) && matchesQuery(c));
    const paleoFiltered = pItems.filter((p) => matchesPlace(p) && matchesQuery(p));

    const civilPop = popFiltered.filter((r) => r.population_class === 'POPULASI_SIPIL_NAGARI');
    const milPop = popFiltered.filter((r) => r.population_class === 'GARNISUN_MILITER_VOC');

    const showOverview = state.subtab === 'all' || state.subtab === 'overview';
    const showCulture = state.subtab === 'all' || state.subtab === 'culture';
    const showSoekoe = state.subtab === 'all' || state.subtab === 'soekoe';
    const showPop = state.subtab === 'all' || state.subtab === 'population';
    const showPaleo = state.subtab === 'all' || state.subtab === 'paleo';

    let html = '';

    if (showOverview) {
      html += `
        <section class="etn-analytics-grid" aria-label="Peta spasial dan grafik analitik etnografi">
          <div class="etn-panel">
            <div class="etn-panel-head">
              <h3>Peta Spasial Temuan Etnografi Sumatra Barat</h3>
              <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px">
                <span id="etn-basemap-status-chip" class="basemap-status-chip">Basemap: CARTO</span>
                <button type="button" id="btn-etn-map-theme" class="btn-mini">Tema: ${state.mapTheme === 'dark' ? 'Gelap' : 'Terang'}</button>
              </div>
            </div>
            <div class="muted-note" style="font-size:0.76rem">Klik penanda wilayah pada peta untuk menyaring kartu budaya &amp; suku</div>
            <div id="etn-spatial-map" class="etn-map-box"></div>
          </div>
          <div class="etn-charts-col">
            <div class="etn-panel">
              <div class="etn-panel-head">
                <h3>Distribusi 8 Tema Budaya × Lapisan Bukti</h3>
                <span class="muted-note">Klik batang tema untuk menyaring</span>
              </div>
              <div id="etn-chart-themes" class="etn-chart-box"></div>
            </div>
            <div class="etn-panel">
              <div class="etn-panel-head">
                <h3>Matriks Kepadatan Zona × Tema Budaya</h3>
                <span class="muted-note">Angka 0 menandakan celah atau silensi korpus</span>
              </div>
              <div id="etn-chart-matrix" class="etn-chart-box"></div>
            </div>
          </div>
        </section>
      `;
    }

    if (showCulture) {
      html += `
        <section class="etn-section">
          <h3>1. Praktik Budaya, Makanan, Arsitektur, &amp; Kehidupan Sehari-hari (${culFiltered.length} / ${culAll.length})</h3>
          ${state.viewMode === 'cards' ? `
            <div class="etn-editorial-grid">
              ${culFiltered.map((r) => {
                const tm = themeInfo(r.domain_theme);
                return `
                  <article class="etn-editorial-card" style="--theme-accent:${tm.color}">
                    <div class="etn-ed-meta">
                      <span><strong>${esc(r.record_id)}</strong> · ${esc(r.year_or_era)}</span>
                      <span class="etn-badge">${esc(fmtLayer(r.source_layer))}</span>
                    </div>
                    <h4 class="etn-ed-title">${esc(r.sub_theme)}</h4>
                    <div class="etn-ed-place">${esc(r.place_std)} · <span style="color:${tm.color}">${esc(tm.label)}</span></div>
                    <p class="etn-ed-desc">${esc(r.cultural_practice)}</p>
                    ${r.verbatim_excerpt ? `<blockquote class="etn-quote-block">“${esc(r.verbatim_excerpt)}”</blockquote>` : ''}
                    <div class="etn-ed-foot">
                      <span>${esc(r.source_citation)}${r.na_scan_url ? ` · <a href="${esc(r.na_scan_url)}" target="_blank" rel="noopener">Scan NA</a>` : ''}</span>
                      <span>${esc(r.epistemic_note)}</span>
                    </div>
                  </article>
                `;
              }).join('')}
            </div>
          ` : `
            <div class="etn-table-wrap">
              <table class="colonial-data-table etn-table">
                <thead>
                  <tr><th>ID &amp; Tema</th><th>Wilayah &amp; Tahun</th><th>Praktik Budaya</th><th>Lapisan &amp; Rujukan</th><th>Kutipan Verbatim &amp; Catatan</th></tr>
                </thead>
                <tbody>
                  ${culFiltered.map((r) => `
                    <tr>
                      <td><strong>${esc(r.record_id)}</strong><br><span class="etn-badge">${esc(themeInfo(r.domain_theme).label)}</span><br><span class="muted-note">${esc(r.sub_theme)}</span></td>
                      <td>${esc(r.place_std)}<br><span class="muted-note">${esc(r.year_or_era)}</span></td>
                      <td>${esc(r.cultural_practice)}</td>
                      <td><span class="etn-badge">${esc(fmtLayer(r.source_layer))}</span><br><span class="muted-note">${esc(r.source_citation)}</span>${r.na_scan_url ? `<br><a href="${esc(r.na_scan_url)}" target="_blank" rel="noopener">Scan NA</a>` : ''}</td>
                      <td>${r.verbatim_excerpt ? `<details class="colonial-quote-details" open><summary>Kutipan</summary><p>${esc(r.verbatim_excerpt)}</p></details>` : ''}<span class="muted-note">${esc(r.epistemic_note)}</span></td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          `}
        </section>
      `;
    }

    if (showSoekoe) {
      html += `
        <section class="etn-section">
          <h3>2. Sebaran Suku &amp; Lembaga Adat (${soekoeFiltered.length} / ${soekoeAll.length})</h3>
          <div class="etn-table-wrap">
            <table class="colonial-data-table etn-table">
              <thead><tr><th>ID &amp; Tahun</th><th>Wilayah</th><th>Istilah Suku / Klan</th><th>Lapisan &amp; Rujukan</th><th>Kutipan &amp; Catatan</th></tr></thead>
              <tbody>
                ${soekoeFiltered.map((r) => `
                  <tr>
                    <td><strong>${esc(r.record_id)}</strong><br><span class="muted-note">${esc(r.year_or_era)}</span></td>
                    <td>${esc(r.place_std)}</td>
                    <td>${esc(r.soekoe_or_clan_terms)}</td>
                    <td><span class="etn-badge">${esc(fmtLayer(r.source_layer))}</span><br><span class="muted-note">${esc(r.source_citation)}</span>${r.na_scan_url ? `<br><a href="${esc(r.na_scan_url)}" target="_blank" rel="noopener">Scan NA</a>` : ''}</td>
                    <td>${r.verbatim_excerpt ? `<details class="colonial-quote-details"><summary>Kutipan verbatim</summary><p>${esc(r.verbatim_excerpt)}</p></details>` : ''}<span class="muted-note">${esc(r.epistemic_note)}</span></td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </section>

        <section class="etn-section">
          <h3>3. Matriks Uji Silang Suku per Nagari: VOC XVII–XVIII × Westenenk (1918) × Darwis Thaib (1965) (${cwFiltered.length} / ${cwItems.length})</h3>
          <div class="etn-table-wrap">
            <table class="colonial-data-table etn-table">
              <thead><tr><th>ID &amp; Nagari / Koridor</th><th>Status Irisan</th><th>Bukti Arsip VOC XVII–XVIII</th><th>Westenenk (1918) &amp; Darwis Thaib (1965)</th><th>Lokator &amp; Catatan</th></tr></thead>
              <tbody>
                ${cwFiltered.map((c) => `
                  <tr>
                    <td><strong>${esc(c.crosswalk_id)}</strong><br>${esc(c.nagari_or_corridor)}<br><span class="muted-note">${esc(c.luhak_or_zone)} · <code>${esc(c.place_id_graf_v2)}</code></span></td>
                    <td><span class="etn-badge">${esc(c.overlap_status)}</span></td>
                    <td>${esc(c.voc_xvii_xviii_evidence)}</td>
                    <td><strong>1918:</strong> ${esc(c.westenenk_1918_soekoe)}<br><span class="muted-note"><strong>1965:</strong> ${esc(c.darwis_thaib_1965_layer)}</span></td>
                    <td><span class="muted-note">${esc(c.source_locators)}</span><br><span class="muted-note">${esc(c.epistemic_note)}</span></td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </section>
      `;
    }

    if (showPop) {
      html += `
        <section class="etn-section">
          <h3>4. Populasi Sipil Nagari (${civilPop.length}) vs Garnisun Militer VOC (${milPop.length}) — Tidak Dijumlahkan Lintas Abad</h3>
          <div class="etn-table-wrap">
            <table class="colonial-data-table etn-table">
              <thead><tr><th>ID &amp; Tahun</th><th>Kelas</th><th>Wilayah</th><th>Cacah Sumber</th><th>Sumber &amp; Catatan</th></tr></thead>
              <tbody>
                ${popFiltered.map((r) => `
                  <tr>
                    <td><strong>${esc(r.record_id)}</strong><br><span class="muted-note">${esc(r.year_or_era)}</span></td>
                    <td><span class="etn-badge">${esc(r.population_class)}</span></td>
                    <td>${esc(r.place_std)}</td>
                    <td>${esc(r.numeric_excerpt)} <span class="muted-note">(${esc(r.metric_type)})</span></td>
                    <td><span class="etn-badge">${esc(fmtLayer(r.source_layer))}</span> · <span class="muted-note">${esc(r.source_citation)}</span>${r.na_scan_url ? ` · <a href="${esc(r.na_scan_url)}" target="_blank" rel="noopener">Scan NA</a>` : ''}<br><span class="muted-note">${esc(r.epistemic_note)}</span></td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </section>
      `;
    }

    if (showPaleo) {
      html += `
        <section class="etn-section">
          <h3>5. Log Verifikasi Paleografi HTR (${paleoFiltered.length} / ${pItems.length} folio NA)</h3>
          <div class="etn-table-wrap">
            <table class="colonial-data-table etn-table">
              <thead><tr><th>Paket &amp; Folio</th><th>Wilayah</th><th>Token HTR &amp; Bacaan</th><th>Status Verifikasi</th><th>Kutipan &amp; Catatan</th></tr></thead>
              <tbody>
                ${paleoFiltered.map((p) => `
                  <tr>
                    <td><strong>${esc(p.packet_id)}</strong><br><code>${esc(p.inv_scan)}</code> (${esc(p.year_approx)})<br><a href="${esc(p.na_scan_url)}" target="_blank" rel="noopener">Scan NA</a></td>
                    <td>${esc(p.place_scope)}</td>
                    <td><code>${esc(p.target_htr_tokens)}</code><br><span class="muted-note">Bacaan: ${esc(p.verified_reading || p.researcher_candidate_reading)}</span></td>
                    <td><span class="etn-badge">${esc(p.verification_status)}</span>${p.verified_by ? `<br><span class="muted-note">${esc(p.verified_by)} (${esc(p.verified_date)})</span>` : ''}</td>
                    <td><span class="muted-note">${esc(p.raw_htr_excerpt)}</span><br><span class="muted-note">${esc(p.epistemic_note)}</span></td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </section>

        <section class="etn-section">
          <h3>6. Celah Riset Etnografi (${gaps.length}) &amp; Katalog Literatur BG (${bgRows.length})</h3>
          <div class="etn-cards">
            ${gaps.map((g) => `
              <article class="etn-card">
                <strong>${esc(g.gap_id)}: ${esc(g.title)}</strong>
                <p>${esc(g.detail)}</p>
                <p class="muted-note">Target kerja: ${esc(g.fieldwork_target)}</p>
              </article>
            `).join('')}
          </div>
          <div class="etn-table-wrap" style="margin-top:10px">
            <table class="colonial-data-table etn-table">
              <thead><tr><th>ID</th><th>Seri &amp; Penulis</th><th>Judul</th><th>Status Lokal</th></tr></thead>
              <tbody>
                ${bgRows.map((b) => `<tr><td><strong>${esc(b.catalog_id)}</strong></td><td>${esc(b.series)} · ${esc(b.author_year)}</td><td>${esc(b.title)}</td><td><span class="etn-badge">${esc(b.local_status)}</span></td></tr>`).join('')}
              </tbody>
            </table>
          </div>
        </section>
      `;
    }

    body.innerHTML = html;
    if (showOverview) {
      renderAnalytics(culAll, soekoeAll, popAll, culFiltered);
      const themeBtn = document.getElementById('btn-etn-map-theme');
      if (themeBtn) {
        themeBtn.addEventListener('click', () => {
          state.mapTheme = state.mapTheme === 'dark' ? 'light' : 'dark';
          themeBtn.textContent = `Tema: ${state.mapTheme === 'dark' ? 'Gelap' : 'Terang'}`;
          applyEtnBasemap();
        });
      }
    }
  };

  configureNav();
  Promise.all([
    fetch('./data/etnografi_data.json?v=20261226d', { cache: 'no-store', credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)),
    fetch('./data/nagari_soekoe_crosswalk.json?v=20261226d', { cache: 'no-store', credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
    fetch('./data/paleography_queue.json?v=20261226d', { cache: 'no-store', credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
    fetch('./api/config', { credentials: 'same-origin' })
      .then((r) => (r.ok ? r.json() : fetch('../enclosure/api/config', { credentials: 'same-origin' }).then((x) => (x.ok ? x.json() : {}))))
      .catch(() => ({})),
  ])
    .then(([etn, cw, pq, cfg]) => {
      state.ethnography = etn;
      state.crosswalk = cw;
      state.paleography = pq;
      state.cartoKey = (cfg && cfg.carto_basemap_key) || '';
      if (!etn) {
        document.getElementById('etn-root').innerHTML = `<div class="etn-banner"><p>Gagal memuat <code>etnografi_data.json</code>.</p></div>`;
        return;
      }
      buildShellOnce();
      renderDynamic();
    })
    .catch((err) => {
      document.getElementById('etn-root').innerHTML = `<div class="etn-banner"><p>Gagal memuat data: ${esc(err.message)}</p></div>`;
    });
})();
