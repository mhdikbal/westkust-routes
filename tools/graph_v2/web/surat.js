(() => {
  'use strict';

  const ZONE_META = {
    DAREK: { label: 'Darek (Pedalaman)', short: 'Darek', color: '#0c5d75' },
    RANTAU: { label: 'Rantau & Perbatasan', short: 'Rantau', color: '#7b2d8b' },
    PASISIA: { label: 'Pasisia (Pesisir)', short: 'Pasisia', color: '#1d6f5f' },
  };

  const DOC_TYPE_LABEL = {
    SURAT_MELAYU_TERJEMAHAN: 'Terjemahan Surat Melayu',
    KONTRAK_DAGANG_CD: 'Kontrak Dagang (Corpus Diplomaticum)',
  };

  const DISCOURSE_LABEL_ID = {
    KOOPERATIF_ALIANSI: 'Aliansi & Perjanjian',
    PERMOHONAN_BANTUAN: 'Permohonan Bantuan',
    NEGOSIASI_SYARAT: 'Negosiasi & Syarat Dagang',
    PROTES_KELUHAN_AUDIT: 'Keberatan Adat & Audit Materai',
    KONFLIK_ANCAMAN_PERINGATAN: 'Konflik & Peringatan Keras',
    NETRAL_ADMINISTRATIF: 'Administratif / Netral',
  };

  const TOPIC_LABEL_ID = {
    NIAGA_MONOPOLI_CUKAI: 'Niaga, Cukai & Monopoli',
    ALIANSI_KONTRAK: 'Aliansi & Pembaruan Kontrak',
    PERANG_KEAMANAN: 'Perang, Keamanan & Eskalasi',
    ADAT_SUMPAH_SUKU: 'Adat Penghulu, Suku & Sumpah',
    LEGITIMASI_SUKSESI: 'Legitimasi Takhta & Silsilah',
    AUDIT_MATERAI_PALSU: 'Audit Materai & Surat Palsu',
    PERBUDAKAN_TENAGA_KERJA: 'Tenaga Kerja & Perbudakan',
    KORESPONDENSI_UMUM: 'Korespondensi Umum',
  };

  const LAYER_LABEL_ID = {
    KORPUS_CETAK: 'Korpus Cetak (DR / CD / GM)',
    HTR_DIVERIFIKASI_PENELITI: 'HTR Terverifikasi Peneliti',
    HTR_UNCHECKED: 'HTR Belum Diperiksa',
  };

  const STANCE_DIMS = [
    { key: 'KOOPERATIF_ALIANSI', label: 'Aliansi', color: '#1d6f5f' },
    { key: 'PERMOHONAN_BANTUAN', label: 'Permohonan', color: '#0c5d75' },
    { key: 'NEGOSIASI_SYARAT', label: 'Negosiasi', color: '#9c6b19' },
    { key: 'PROTES_KELUHAN_AUDIT', label: 'Keberatan / Audit', color: '#b3261e' },
    { key: 'KONFLIK_ANCAMAN_PERINGATAN', label: 'Konflik', color: '#7b2d8b' },
  ];

  const REGIME_BANDS = [
    { start: 1615, end: 1660, label: 'Prakontrak', fill: 'rgba(156,107,25,0.06)' },
    { start: 1660, end: 1666, label: 'Traktat Painan', fill: 'rgba(29,111,95,0.09)' },
    { start: 1666, end: 1700, label: 'Konsolidasi & Sengketa', fill: 'rgba(179,38,30,0.06)' },
    { start: 1700, end: 1730, label: 'Darek–Rantau', fill: 'rgba(12,93,117,0.07)' },
    { start: 1730, end: 1791, label: 'Kontrak Lanjutan', fill: 'rgba(123,45,139,0.06)' },
  ];

  const fmtDiscourse = (k) => DISCOURSE_LABEL_ID[k] || k || 'Korespondensi';
  const fmtTopic = (k) => TOPIC_LABEL_ID[k] || k || 'Umum';
  const fmtLayer = (k) => LAYER_LABEL_ID[k] || k || '';
  const fmtDocType = (k) => DOC_TYPE_LABEL[k] || 'Terjemahan Surat Melayu';

  const esc = (s) =>
    String(s ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

  const state = {
    data: null,
    subtab: 'all',
    docType: 'ALL',
    zone: 'ALL',
    era: 'ALL',
    layer: 'ALL',
    topic: 'ALL',
    discourseFilter: 'ALL',
    paradoxOnly: false,
    query: '',
    glossaryQuery: '',
    viewMode: 'cards',
    selectedLetterId: null,
    selectedAxis: null,
    triggerWordFilter: null,
    crossPairFilter: null,
    inlineGlossByLetter: {},
    cartoKey: '',
    mapTheme: 'light',
    basemapSource: 'pending',
    basemapNote: '',
    leafletMap: null,
    leafletTileLayer: null,
    leafletLayer: null,
  };

  const configureNav = () => {
    const p = window.location.pathname;
    const isRiset = p.includes('/riset/');
    const isSuratDir = p.includes('/riset/surat');
    const signout = document.getElementById('link-signout');
    if (signout && isRiset) signout.hidden = false;
    const grafLink = document.getElementById('link-graf');
    if (grafLink && isRiset) grafLink.href = isSuratDir ? '../graf/' : './';
    const etnLink = document.getElementById('link-etnografi');
    if (etnLink && isRiset) etnLink.href = isSuratDir ? '../etnografi/' : './etnografi.html';
    const surLink = document.getElementById('link-surat');
    if (surLink && isRiset) surLink.href = isSuratDir ? './' : './surat.html';
  };

  const classifyEra = (yr) => {
    const y = Number(yr) || 0;
    if (y <= 1665) return '1615–1665';
    if (y <= 1700) return '1666–1700';
    if (y <= 1730) return '1701–1730';
    return '1731–1791';
  };

  const describeValenceProse = (v) => {
    if (v >= 0.3) return 'cenderung kooperatif dan menekankan bahasa persekutuan';
    if (v >= 0.05) return 'seimbang antara sapaan diplomatik dan perundingan syarat';
    if (v > -0.25) return 'berhati-hati serta menuntut kejelasan hak atau batas dagang';
    return 'bernada tegas, menyampaikan keberatan, atau memuat peringatan sengketa';
  };

  const filterLetters = () => {
    const list = (state.data && state.data.letters) || [];
    const q = state.query.trim().toLowerCase();
    return list.filter((l) => {
      if (state.docType !== 'ALL' && (l.document_type || 'SURAT_MELAYU_TERJEMAHAN') !== state.docType) return false;
      if (state.zone !== 'ALL' && l.zone !== state.zone) return false;
      if (state.era !== 'ALL' && classifyEra(l.year) !== state.era) return false;
      if (state.layer === 'BATCH_6_FROZEN' && l.batch_origin !== 'BATCH_6_FROZEN') return false;
      if (state.layer !== 'ALL' && state.layer !== 'BATCH_6_FROZEN' && l.source_layer !== state.layer) return false;
      if (state.topic !== 'ALL' && !(l.epistolary_stance.topics || []).includes(state.topic)) return false;
      if (state.discourseFilter !== 'ALL' && l.epistolary_stance.lexical_top_discourse !== state.discourseFilter) return false;
      if (state.paradoxOnly && !l.epistolary_stance.polite_protest_paradox) return false;
      if (state.triggerWordFilter) {
        const trigObj = l.epistolary_stance.dimension_triggers || {};
        const allTrigs = Object.values(trigObj).flat();
        if (!allTrigs.includes(state.triggerWordFilter)) return false;
      }
      if (state.crossPairFilter) {
        const [da, db] = state.crossPairFilter;
        const dc = l.epistolary_stance.dimension_counts || {};
        if (!(dc[da] > 0 && dc[db] > 0)) return false;
      }
      if (q) {
        const hay = [
          l.letter_id,
          l.sender_label,
          l.recipient_label,
          l.sender_place_label,
          l.recipient_place_label,
          l.summary_id,
          l.verbatim_text_orig,
          l.source_citation,
          (l.epistolary_stance.topics || []).map(fmtTopic).join(' '),
          (l.epistolary_stance.commodities || []).join(' '),
        ]
          .join(' ')
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  };

  const buildNarrativeSynthesis = (filtered) => {
    if (!filtered.length) {
      return 'Tidak ada dokumen yang cocok dengan kombinasi penyaring saat ini. Longgarkan filter jenis dokumen, zona, atau era untuk menampilkan kembali arsip.';
    }
    const years = filtered.map((l) => Number(l.year)).filter(Boolean);
    const minY = Math.min(...years);
    const maxY = Math.max(...years);
    const corrCounts = new Map();
    const discCounts = new Map();
    const topicCounts = new Map();
    const commCounts = new Map();
    let suratCnt = 0;
    let cdCnt = 0;
    let paradoxCount = 0;
    let auditCount = 0;

    filtered.forEach((l) => {
      if (l.document_type === 'KONTRAK_DAGANG_CD') cdCnt += 1;
      else suratCnt += 1;
      const corr = `${l.sender_place_label || l.sender_place_id} → ${l.recipient_place_label || l.recipient_place_id}`;
      corrCounts.set(corr, (corrCounts.get(corr) || 0) + 1);
      const disc = l.epistolary_stance.lexical_top_discourse;
      discCounts.set(disc, (discCounts.get(disc) || 0) + 1);
      (l.epistolary_stance.topics || []).forEach((t) => topicCounts.set(t, (topicCounts.get(t) || 0) + 1));
      (l.epistolary_stance.commodities || []).forEach((c) => commCounts.set(c, (commCounts.get(c) || 0) + 1));
      if (l.epistolary_stance.polite_protest_paradox) paradoxCount += 1;
      if ((l.epistolary_stance.topics || []).includes('AUDIT_MATERAI_PALSU')) auditCount += 1;
    });

    const topCorr = Array.from(corrCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 2);
    const topDisc = Array.from(discCounts.entries()).sort((a, b) => b[1] - a[1])[0];
    const topTopic = Array.from(topicCounts.entries()).sort((a, b) => b[1] - a[1])[0];
    const topComms = Array.from(commCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([c]) => c);
    const meanVal = filtered.reduce((acc, l) => acc + (l.epistolary_stance.valence_index || 0), 0) / filtered.length;

    const corrText = topCorr.map(([c, n]) => `<strong>${esc(c)}</strong> (${n})`).join(' dan ');
    const commText = topComms.length ? ` Komoditas yang muncul meliputi ${topComms.map((c) => `<em>${esc(c)}</em>`).join(', ')}.` : '';
    const alertText =
      paradoxCount || auditCount
        ? ` Tercatat <strong>${paradoxCount} dokumen</strong> dengan salam hormat pembuka yang disertai keberatan serta <strong>${auditCount} catatan</strong> pemeriksaan materai atau surat palsu.`
        : '';

    return (
      `Sebanyak <strong>${filtered.length} dokumen</strong> (${suratCnt} terjemahan surat Melayu, ${cdCnt} kontrak dagang) pada rentang <strong>${minY}–${maxY}</strong> banyak bergerak pada koridor ${corrText}. ` +
      `Muatan yang paling sering muncul adalah <strong>${esc(fmtDiscourse(topDisc && topDisc[0]))}</strong> (${topDisc ? topDisc[1] : 0} dokumen) ` +
      `dengan tema <strong>${esc(fmtTopic(topTopic && topTopic[0]))}</strong>; rata-rata indeks nada (${meanVal.toFixed(2)}) menunjukkan dokumen-dokumen ini ${describeValenceProse(meanVal)}.` +
      commText +
      alertText
    );
  };

  const renderZoneEssayBlock = () => {
    const zs = (state.data && state.data.zone_summary) || {};
    const dts = (state.data && state.data.document_type_summary) || {};
    const sm = dts.SURAT_MELAYU_TERJEMAHAN || {};
    const cd = dts.KONTRAK_DAGANG_CD || {};
    const zoneNarratives = {
      DAREK: 'Surat dari penguasa pedalaman (Pagaruyung, Batipuh, Agam, XIII Koto) lazim memakai salam pembuka Melayu–Minangkabau yang sangat hormat sebelum menyampaikan keberatan adat, pembelaan suku, atau syarat pembukaan jalur dagang.',
      RANTAU: 'Korespondensi kawasan perbatasan timur–selatan (Inderagiri, Jambi, Siak, Kerinci) berada pada persimpangan pengaruh Malaka, Batavia, dan Pagaruyung; isinya banyak membahas izin pelayaran sungai, lada, timah, dan sengketa wewenang.',
      PASISIA: 'Arsip pesisir (Indrapura, Painan, Padang, Salido, Pariaman, Tiku, Baros, Natal) memadukan surat keluhan penguasa pelabuhan di Dagh-Register dengan kontrak monopoli lada, emas, dan kapur barus di Corpus Diplomaticum.',
    };
    return `
      <section class="sur-essay-block">
        <div class="sur-essay-lead">
          <h2>Gambaran Korpus Surat Melayu &amp; Kontrak Dagang (1615–1775)</h2>
          <p>
            Halaman ini menghimpun <strong>${(state.data.counts && state.data.counts.total_letters) || 101} dokumen arsip</strong>
            yang terdiri atas terjemahan surat-surat penguasa lokal Melayu ke dalam bahasa Belanda VOC (<em>Dagh-Register</em> 1636–1679,
            <em>Generale Missiven</em>, bundel HTR arsip primer, serta 13 surat kanonik Batch 6) dan naskah kontrak dagang resmi
            dalam <em>Corpus Diplomaticum Neerlando-Indicum</em> jilid II–VI (1660–1775).
          </p>
        </div>
        <div class="sur-doctype-compare">
          <div class="sur-doctype-card">
            <strong>Terjemahan Surat Melayu (Dagh-Register, HTR &amp; GM)</strong>
            <span class="etn-badge">${sm.count || 0} surat · indeks nada ${sm.mean_valence_index ?? 0}</span>
            <p>Umumnya ditulis oleh raja, sultan, panglima, atau penghulu kepada Batavia/Padang. Banyak memuat keluhan terhadap pejabat loji, permohonan bantuan armada, serta pembelaan hak adat.</p>
          </div>
          <div class="sur-doctype-card">
            <strong>Kontrak Dagang (Corpus Diplomaticum II–VI)</strong>
            <span class="etn-badge">${cd.count || 0} kontrak · indeks nada ${cd.mean_valence_index ?? 0}</span>
            <p>Naskah perjanjian bilateral yang disusun juru tulis Kompeni bersama penguasa pesisir, Darek, dan Rantau mengenai monopoli lada, konsesi tambang emas Salido, kapur barus Baros, dan batas wilayah.</p>
          </div>
        </div>
        <div class="sur-zone-cards">
          ${['DAREK', 'RANTAU', 'PASISIA']
            .map((z) => {
              const info = ZONE_META[z];
              const s = zs[z] || {};
              const terms = (s.distinctive_terms || []).slice(0, 6).map((t) => t.term);
              return `
                <article class="sur-zone-card" style="--z-accent:${info.color}">
                  <div class="sur-zone-card-head">
                    <strong>${esc(info.label)}</strong>
                    <span class="etn-badge">${s.count || 0} dokumen · nada ${s.mean_valence_index ?? 0}</span>
                  </div>
                  <p>${esc(zoneNarratives[z])}</p>
                  <div class="sur-zone-meta-line">
                    <span>Kecenderungan: <em>${esc(describeValenceProse(s.mean_valence_index || 0))}</em></span>
                  </div>
                  <div class="sur-tag-wrap" style="margin-top:6px">
                    ${terms.map((t) => `<span class="etn-tag">${esc(t)}</span>`).join('')}
                  </div>
                </article>`;
            })
            .join('')}
        </div>
      </section>`;
  };

  const updateBasemapChip = () => {
    const chip = document.getElementById('sur-basemap-chip');
    if (!chip) return;
    chip.textContent = state.basemapNote || 'Basemap: memuat...';
    chip.dataset.source = state.basemapSource;
  };

  const applySurBasemap = (forceOsmFallback = false) => {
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
      updateBasemapChip();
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
        if (errCount >= 3 && state.basemapSource === 'carto') applySurBasemap(true);
      });
    }
    state.leafletTileLayer = layer.addTo(state.leafletMap);
    updateBasemapChip();
  };

  const curvePoints = (lat1, lon1, lat2, lon2, offsetSign = 1) => {
    const pts = [];
    const midLat = (lat1 + lat2) / 2;
    const midLon = (lon1 + lon2) / 2;
    const dx = lon2 - lon1;
    const dy = lat2 - lat1;
    const dist = Math.hypot(dx, dy) || 0.01;
    const bend = Math.min(0.95, dist * 0.18) * offsetSign;
    const ctrlLat = midLat + (-dx / dist) * bend;
    const ctrlLon = midLon + (dy / dist) * bend;
    for (let i = 0; i <= 18; i += 1) {
      const t = i / 18;
      const mt = 1 - t;
      pts.push([
        mt * mt * lat1 + 2 * mt * t * ctrlLat + t * t * lat2,
        mt * mt * lon1 + 2 * mt * t * ctrlLon + t * t * lon2,
      ]);
    }
    return pts;
  };

  const renderFlowMap = (filteredLetters) => {
    const mapBox = document.getElementById('sur-flow-map');
    const sideBox = document.getElementById('sur-map-narrative');
    if (!mapBox || !state.data) return;
    const places = state.data.network_places || [];
    const byId = new Map(places.map((p) => [p.place_id, p]));
    const flowAgg = new Map();
    filteredLetters.forEach((l) => {
      if (!l.sender_place_id || !l.recipient_place_id) return;
      const key = `${l.sender_place_id}__${l.recipient_place_id}__${l.zone}`;
      if (!flowAgg.has(key)) {
        flowAgg.set(key, {
          from: l.sender_place_id,
          to: l.recipient_place_id,
          zone: l.zone,
          count: 0,
          paradox: 0,
          ids: [],
        });
      }
      const f = flowAgg.get(key);
      f.count += 1;
      if (l.epistolary_stance.polite_protest_paradox) f.paradox += 1;
      f.ids.push(l.letter_id);
    });
    const flows = Array.from(flowAgg.values()).sort((a, b) => b.count - a.count);

    if (sideBox) {
      const topRoutes = flows.slice(0, 6);
      const topHubs = [...places]
        .filter((p) => (p.in_degree || 0) + (p.out_degree || 0) > 0)
        .sort((a, b) => (b.betweenness || 0) - (a.betweenness || 0) || (b.in_degree + b.out_degree) - (a.in_degree + a.out_degree))
        .slice(0, 5);
      sideBox.innerHTML = `
        <h4>Jalur Utama Arsip</h4>
        <p class="sur-muted">Garis lengkung memisahkan arus dua arah agar jalur surat dan kontrak antar-pelabuhan tidak saling menumpuk.</p>
        <ul class="sur-corridor-list">
          ${topRoutes
            .map((f) => {
              const src = byId.get(f.from);
              const dst = byId.get(f.to);
              return `<li><strong>${esc((src && src.label) || f.from)} → ${esc((dst && dst.label) || f.to)}</strong>: ${f.count} dokumen${f.paradox ? ` · <span style="color:#b3261e">${f.paradox} salam hormat &amp; keberatan</span>` : ''}</li>`;
            })
            .join('')}
        </ul>
        <h4 style="margin-top:12px">Simpul Perantara Jaringan</h4>
        <ul class="sur-corridor-list">
          ${topHubs
            .map((p) => `<li><strong>${esc(p.label)}</strong> (${esc(p.zone)}) — keluar ${p.out_degree}, masuk ${p.in_degree}, sentralitas ${p.betweenness}</li>`)
            .join('')}
        </ul>`;
    }

    if (window.L) {
      if (!state.leafletMap) {
        mapBox.innerHTML = '';
        state.leafletMap = window.L.map(mapBox, {
          center: [-0.85, 100.55],
          zoom: 7,
          minZoom: 5,
          maxZoom: 13,
          zoomControl: true,
        });
        applySurBasemap();
        state.leafletLayer = window.L.layerGroup().addTo(state.leafletMap);
      } else {
        state.leafletLayer.clearLayers();
        setTimeout(() => state.leafletMap && state.leafletMap.invalidateSize(), 60);
      }

      const bounds = [];
      flows.forEach((f, idx) => {
        const src = byId.get(f.from);
        const dst = byId.get(f.to);
        if (!src || !dst || src.lat == null || dst.lat == null) return;
        const zColor = (ZONE_META[f.zone] || {}).color || '#1d6f5f';
        const arc = curvePoints(src.lat, src.lon, dst.lat, dst.lon, idx % 2 === 0 ? 1 : -1);
        const line = window.L.polyline(arc, {
          color: f.paradox > 0 ? '#b3261e' : zColor,
          weight: Math.min(6, 1.8 + f.count * 0.65),
          opacity: 0.78,
          dashArray: f.paradox > 0 ? '6,4' : null,
        });
        line.bindPopup(
          `<strong>${esc(src.label)} → ${esc(dst.label)}</strong><br>` +
            `Kawasan: ${esc((ZONE_META[f.zone] || {}).label || f.zone)}<br>` +
            `Dokumen: ${f.count} (${esc(f.ids.slice(0, 8).join(', '))}${f.ids.length > 8 ? '…' : ''})` +
            (f.paradox > 0 ? `<br><span style="color:#b3261e">Salam hormat &amp; keberatan: ${f.paradox}</span>` : '')
        );
        line.addTo(state.leafletLayer);
      });

      places.forEach((p) => {
        if (p.lat == null || p.lon == null) return;
        const deg = (p.in_degree || 0) + (p.out_degree || 0);
        if (deg === 0) return;
        const zColor = (ZONE_META[p.zone] || {}).color || '#2c4c63';
        const marker = window.L.circleMarker([p.lat, p.lon], {
          radius: Math.min(13, 5 + Math.sqrt(deg) * 1.4),
          color: '#ffffff',
          weight: 1.5,
          fillColor: zColor,
          fillOpacity: 0.92,
        });
        marker.bindTooltip(`${esc(p.label)} (${esc(p.zone)}) · keluar ${p.out_degree}, masuk ${p.in_degree}`, { direction: 'top' });
        marker.bindPopup(
          `<strong>${esc(p.label)}</strong> (${esc(p.zone)})<br>` +
            `Keluar: ${p.out_degree} · Masuk: ${p.in_degree}<br>` +
            `Sentralitas betweenness: ${p.betweenness}`
        );
        marker.addTo(state.leafletLayer);
        bounds.push([p.lat, p.lon]);
      });

      if (bounds.length > 1) {
        state.leafletMap.fitBounds(bounds, { padding: [26, 26], maxZoom: 8 });
      }
      return;
    }

    const pts = places.filter((p) => p.lat != null && p.lon != null);
    const lons = pts.map((p) => p.lon);
    const lats = pts.map((p) => p.lat);
    const minX = Math.min(...lons, 97.5);
    const maxX = Math.max(...lons, 107.5);
    const minY = Math.min(...lats, -6.5);
    const maxY = Math.max(...lats, 5.8);
    const px = (lon) => 28 + ((lon - minX) / Math.max(0.1, maxX - minX)) * 540;
    const py = (lat) => 268 - ((lat - minY) / Math.max(0.1, maxY - minY)) * 236;
    mapBox.innerHTML = `
      <svg viewBox="0 0 600 296" width="100%" height="100%" style="background:#f5f0e4;border-radius:10px">
        ${flows
          .map((f, idx) => {
            const s = byId.get(f.from);
            const d = byId.get(f.to);
            if (!s || !d || s.lat == null || d.lat == null) return '';
            const c = f.paradox > 0 ? '#b3261e' : (ZONE_META[f.zone] || {}).color || '#1d6f5f';
            const x1 = px(s.lon);
            const y1 = py(s.lat);
            const x2 = px(d.lon);
            const y2 = py(d.lat);
            const cx = (x1 + x2) / 2 + (idx % 2 === 0 ? 18 : -18);
            const cy = (y1 + y2) / 2 - 18;
            return `<path d="M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="${c}" stroke-width="${Math.min(5, 1.5 + f.count * 0.6)}" stroke-opacity="0.75" />`;
          })
          .join('')}
        ${pts
          .map((p) => {
            const deg = (p.in_degree || 0) + (p.out_degree || 0);
            const c = (ZONE_META[p.zone] || {}).color || '#2c4c63';
            return `<g><circle cx="${px(p.lon).toFixed(1)}" cy="${py(p.lat).toFixed(1)}" r="${Math.min(11, 4 + Math.sqrt(deg) * 1.4)}" fill="${c}" stroke="#fff" stroke-width="1.3"/><text x="${px(p.lon) + 7}" y="${py(p.lat) + 3}" font-size="9.5" fill="#17232c">${esc(p.label)}</text></g>`;
          })
          .join('')}
      </svg>`;
  };

  const renderTimelineChart = (filteredLetters) => {
    const box = document.getElementById('sur-timeline-chart');
    const noteBox = document.getElementById('sur-timeline-note');
    if (!box || !state.data) return;
    const all = state.data.letters || [];
    const filteredIds = new Set(filteredLetters.map((l) => l.letter_id));
    const w = 960;
    const h = 300;
    const padL = 56;
    const padR = 24;
    const padT = 32;
    const padB = 34;
    const minY = 1615;
    const maxY = 1792;
    const sx = (yr) => padL + ((yr - minY) / (maxY - minY)) * (w - padL - padR);
    const sy = (val) => padT + ((1 - val) / 2) * (h - padT - padB);
    const yZero = sy(0);

    const yearTotals = new Map();
    all.forEach((l) => yearTotals.set(l.year, (yearTotals.get(l.year) || 0) + 1));
    const yearSeen = new Map();
    const placed = all.map((l) => {
      const idx = yearSeen.get(l.year) || 0;
      yearSeen.set(l.year, idx + 1);
      const xOff = (idx - (yearTotals.get(l.year) - 1) / 2) * 5.2;
      return { l, cx: sx(l.year) + xOff, cy: sy(l.epistolary_stance.valence_index || 0) };
    });

    box.innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" class="sur-chart-svg" aria-label="Linimasa Nada Surat dan Kontrak Dagang 1615–1775">
        ${REGIME_BANDS.map((b) => {
          const x1 = sx(b.start);
          const bw = sx(b.end) - x1;
          return `
            <rect x="${x1.toFixed(1)}" y="${padT}" width="${bw.toFixed(1)}" height="${h - padT - padB}" fill="${b.fill}"/>
            <text x="${(x1 + bw / 2).toFixed(1)}" y="${padT + 13}" text-anchor="middle" font-size="9.5" font-weight="600" fill="#475569">${esc(b.label)}</text>`;
        }).join('')}
        <line x1="${padL}" y1="${yZero}" x2="${w - padR}" y2="${yZero}" stroke="#64748b" stroke-width="1.3" stroke-dasharray="4,3"/>
        <text x="6" y="${sy(0.85)}" font-size="9.5" fill="#1d6f5f">+1.0 Kooperatif</text>
        <text x="6" y="${yZero + 3}" font-size="9.5" fill="#475569">0.0 Netral</text>
        <text x="6" y="${sy(-0.85)}" font-size="9.5" fill="#b3261e">-1.0 Konflik</text>
        ${[1620, 1640, 1660, 1680, 1700, 1720, 1740, 1760, 1780, 1791]
          .map((yr) => `<text x="${sx(yr).toFixed(1)}" y="${h - 10}" text-anchor="middle" font-size="10" fill="#475569">${yr}</text>`)
          .join('')}
        ${placed
          .map(({ l, cx, cy }) => {
            const inF = filteredIds.has(l.letter_id);
            const isSel = state.selectedLetterId === l.letter_id;
            const c = (ZONE_META[l.zone] || {}).color || '#1d6f5f';
            const op = inF ? 0.94 : 0.16;
            const isParadox = l.epistolary_stance.polite_protest_paradox;
            const isCD = l.document_type === 'KONTRAK_DAGANG_CD';
            const shape = isCD
              ? `<rect x="${(cx - 4.6).toFixed(1)}" y="${(cy - 4.6).toFixed(1)}" width="${isSel ? 12 : 9.2}" height="${isSel ? 12 : 9.2}" rx="1.5" fill="${c}" fill-opacity="${op}" stroke="${isSel ? '#111' : '#fff'}" stroke-width="${isSel ? 2 : 1.2}"><title>${esc(l.letter_id)} (${l.year}, Kontrak CD) · ${esc(l.sender_label)} | Nada ${l.epistolary_stance.valence_index}</title></rect>`
              : `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${isSel ? 7.2 : 5.0}" fill="${c}" fill-opacity="${op}" stroke="${isSel ? '#111' : '#fff'}" stroke-width="${isSel ? 2 : 1.2}"><title>${esc(l.letter_id)} (${l.year}, Surat Melayu) · ${esc(l.sender_label)} | Nada ${l.epistolary_stance.valence_index}</title></circle>`;
            return `
              <g class="sur-dot-g" data-lid="${esc(l.letter_id)}" style="cursor:pointer">
                <line x1="${cx.toFixed(1)}" y1="${yZero}" x2="${cx.toFixed(1)}" y2="${cy.toFixed(1)}" stroke="${c}" stroke-width="${isSel ? 2.2 : 1.2}" stroke-opacity="${op * 0.58}"/>
                ${isParadox ? `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="9.2" fill="none" stroke="#b3261e" stroke-width="1.7" opacity="${op}"/>` : ''}
                ${shape}
              </g>`;
          })
          .join('')}
      </svg>`;

    if (noteBox) {
      const highs = [...filteredLetters].sort((a, b) => b.epistolary_stance.valence_index - a.epistolary_stance.valence_index);
      const lows = [...filteredLetters].sort((a, b) => a.epistolary_stance.valence_index - b.epistolary_stance.valence_index);
      const topPos = highs[0];
      const topNeg = lows[0];
      noteBox.innerHTML = filteredLetters.length
        ? `<strong>Catatan Korpus:</strong> Traktat awal 1661–1664 serta kontrak pembaruan cenderung berada di atas garis nol` +
          (topPos ? ` (misalnya <strong>${esc(topPos.letter_id)}</strong>, ${topPos.year}, ${esc(topPos.sender_place_label || '')})` : '') +
          `, sedangkan keluhan dagang, penolakan bevelbrief, dan konflik bersenjata turun ke bawah garis nol` +
          (topNeg ? ` (paling tegas pada <strong>${esc(topNeg.letter_id)}</strong>, ${topNeg.year}, indeks ${topNeg.epistolary_stance.valence_index}).` : '.')
        : '';
    }

    box.querySelectorAll('.sur-dot-g').forEach((g) => {
      g.addEventListener('click', () => {
        state.selectedLetterId = g.dataset.lid;
        renderDynamic();
        const sheet = document.getElementById('sur-reading-sheet');
        if (sheet) sheet.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      });
    });
  };

  const renderSankeyChart = (filteredLetters) => {
    const box = document.getElementById('sur-sankey-chart');
    if (!box || !state.data) return;
    if (!filteredLetters.length) {
      box.innerHTML = '<p class="sur-muted">Tidak ada arus dokumen untuk digambar pada filter saat ini.</p>';
      return;
    }

    const mapHub = (l) => {
      const lbl = (l.recipient_place_label || l.recipient_place_id || '').toLowerCase();
      if (lbl.includes('batavia')) return 'Batavia (VOC)';
      if (lbl.includes('padang')) return 'Padang (Pesisir VOC)';
      if (lbl.includes('malaka')) return 'Malaka';
      if (lbl.includes('pagaruyung')) return 'Pagaruyung (Darek)';
      return 'Pos Lokal / Lainnya';
    };

    const zOrder = ['DAREK', 'RANTAU', 'PASISIA'].filter((z) => filteredLetters.some((l) => l.zone === z));
    const hubCounts = new Map();
    const discCounts = new Map();
    const zToHub = new Map();
    const hubToDisc = new Map();

    filteredLetters.forEach((l) => {
      const z = l.zone;
      const h = mapHub(l);
      const d = l.epistolary_stance.lexical_top_discourse;
      hubCounts.set(h, (hubCounts.get(h) || 0) + 1);
      discCounts.set(d, (discCounts.get(d) || 0) + 1);
      zToHub.set(`${z}__${h}`, (zToHub.get(`${z}__${h}`) || 0) + 1);
      hubToDisc.set(`${h}__${d}`, (hubToDisc.get(`${h}__${d}`) || 0) + 1);
    });

    const hubs = Array.from(hubCounts.entries()).sort((a, b) => b[1] - a[1]).map(([k]) => k);
    const discs = Array.from(discCounts.entries()).sort((a, b) => b[1] - a[1]).map(([k]) => k);

    const w = 920;
    const hSvg = 300;
    const topPad = 28;
    const botPad = 16;
    const usableH = hSvg - topPad - botPad;
    const gap = 8;

    const layoutCol = (keys, getCount, x) => {
      const total = keys.reduce((acc, k) => acc + getCount(k), 0);
      const avail = Math.max(40, usableH - gap * Math.max(0, keys.length - 1));
      let curY = topPad;
      const map = new Map();
      keys.forEach((k) => {
        const cnt = getCount(k);
        const bh = Math.max(14, (cnt / Math.max(1, total)) * avail);
        map.set(k, { key: k, count: cnt, x, y: curY, h: bh, outOff: 0, inOff: 0 });
        curY += bh + gap;
      });
      return map;
    };

    const col1 = layoutCol(zOrder, (z) => filteredLetters.filter((l) => l.zone === z).length, 32);
    const col2 = layoutCol(hubs, (hub) => hubCounts.get(hub) || 0, 405);
    const col3 = layoutCol(discs, (d) => discCounts.get(d) || 0, 760);
    const nodeW = 18;

    const ribbonPath = (src, dst, val, color) => {
      const sh = (val / Math.max(1, src.count)) * src.h;
      const dh = (val / Math.max(1, dst.count)) * dst.h;
      const y1 = src.y + src.outOff + sh / 2;
      const y2 = dst.y + dst.inOff + dh / 2;
      src.outOff += sh;
      dst.inOff += dh;
      const x1 = src.x + nodeW;
      const x2 = dst.x;
      const mx = (x1 + x2) / 2;
      const sw = Math.max(2, (sh + dh) / 2);
      return `<path class="sur-sankey-link" d="M ${x1} ${y1.toFixed(1)} C ${mx} ${y1.toFixed(1)}, ${mx} ${y2.toFixed(1)}, ${x2} ${y2.toFixed(1)}" fill="none" stroke="${color}" stroke-width="${sw.toFixed(1)}" stroke-opacity="0.34"><title>${esc(src.key)} → ${esc(dst.key)}: ${val} dokumen</title></path>`;
    };

    const links1 = [];
    zOrder.forEach((z) => {
      hubs.forEach((hub) => {
        const val = zToHub.get(`${z}__${hub}`) || 0;
        if (val > 0) links1.push(ribbonPath(col1.get(z), col2.get(hub), val, (ZONE_META[z] || {}).color || '#1d6f5f'));
      });
    });

    const links2 = [];
    hubs.forEach((hub) => {
      discs.forEach((d) => {
        const val = hubToDisc.get(`${hub}__${d}`) || 0;
        if (val > 0) links2.push(ribbonPath(col2.get(hub), col3.get(d), val, '#475569'));
      });
    });

    box.innerHTML = `
      <svg viewBox="0 0 ${w} ${hSvg}" width="100%" height="${hSvg}" class="sur-chart-svg" aria-label="Diagram Aliran Dokumen per Kawasan dan Tujuan">
        <text x="32" y="16" font-size="11" font-weight="700" fill="#334155">1. Kawasan Asal</text>
        <text x="414" y="16" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">2. Tujuan Surat / Pos Kontrak</text>
        <text x="778" y="16" text-anchor="end" font-size="11" font-weight="700" fill="#334155">3. Muatan Pokok</text>
        ${links1.join('')}
        ${links2.join('')}
        ${Array.from(col1.values())
          .map((n) => {
            const c = (ZONE_META[n.key] || {}).color || '#1d6f5f';
            return `<g class="sur-sankey-node" data-kind="zone" data-val="${esc(n.key)}" style="cursor:pointer"><rect x="${n.x}" y="${n.y.toFixed(1)}" width="${nodeW}" height="${n.h.toFixed(1)}" rx="3" fill="${c}"/><text x="${n.x + nodeW + 6}" y="${(n.y + n.h / 2 + 4).toFixed(1)}" font-size="10.5" font-weight="600" fill="#1e293b">${esc((ZONE_META[n.key] || {}).short || n.key)} (${n.count})</text></g>`;
          })
          .join('')}
        ${Array.from(col2.values())
          .map(
            (n) =>
              `<g><rect x="${n.x}" y="${n.y.toFixed(1)}" width="${nodeW}" height="${n.h.toFixed(1)}" rx="3" fill="#334155"/><text x="${n.x + nodeW + 6}" y="${(n.y + n.h / 2 + 4).toFixed(1)}" font-size="10" font-weight="600" fill="#1e293b">${esc(n.key)} (${n.count})</text></g>`
          )
          .join('')}
        ${Array.from(col3.values())
          .map(
            (n) =>
              `<g class="sur-sankey-node" data-kind="disc" data-val="${esc(n.key)}" style="cursor:pointer"><rect x="${n.x}" y="${n.y.toFixed(1)}" width="${nodeW}" height="${n.h.toFixed(1)}" rx="3" fill="#9c6b19"/><text x="${n.x - 6}" y="${(n.y + n.h / 2 + 4).toFixed(1)}" text-anchor="end" font-size="10" font-weight="600" fill="#1e293b">${esc(fmtDiscourse(n.key))} (${n.count})</text></g>`
          )
          .join('')}
      </svg>`;

    box.querySelectorAll('.sur-sankey-node').forEach((nd) => {
      nd.addEventListener('click', () => {
        if (nd.dataset.kind === 'zone') {
          state.zone = state.zone === nd.dataset.val ? 'ALL' : nd.dataset.val;
          document.querySelectorAll('#sur-zone-pills .etn-pill').forEach((x) => x.classList.toggle('active', x.dataset.zone === state.zone));
        } else if (nd.dataset.kind === 'disc') {
          state.discourseFilter = state.discourseFilter === nd.dataset.val ? 'ALL' : nd.dataset.val;
        }
        renderDynamic();
      });
    });
  };

  const renderRadarChart = (filteredLetters) => {
    const box = document.getElementById('sur-radar-chart');
    const crossBox = document.getElementById('sur-cross-matrix');
    if (!box || !state.data) return;
    const zones = ['DAREK', 'RANTAU', 'PASISIA'];
    const zCounts = {};
    const rates = {};
    let maxRate = 0.4;
    zones.forEach((z) => {
      const sub = filteredLetters.filter((l) => l.zone === z);
      zCounts[z] = sub.length;
      const denom = Math.max(1, sub.length);
      rates[z] = STANCE_DIMS.map((d) => {
        const tot = sub.reduce((acc, l) => acc + ((l.epistolary_stance.dimension_counts || {})[d.key] || 0), 0);
        const r = sub.length ? tot / denom : 0;
        if (r > maxRate) maxRate = r;
        return r;
      });
    });

    // Compute 5x5 cross-silang matrix directly from filteredLetters
    const n = STANCE_DIMS.length;
    const pairCounts = new Map();
    const singleCounts = new Map();
    STANCE_DIMS.forEach((d) => {
      singleCounts.set(
        d.key,
        filteredLetters.filter((l) => ((l.epistolary_stance.dimension_counts || {})[d.key] || 0) > 0).length
      );
    });
    const crossPairs = [];
    for (let i = 0; i < n; i += 1) {
      for (let j = i + 1; j < n; j += 1) {
        const da = STANCE_DIMS[i].key;
        const db = STANCE_DIMS[j].key;
        const cnt = filteredLetters.filter((l) => {
          const dc = l.epistolary_stance.dimension_counts || {};
          return (dc[da] || 0) > 0 && (dc[db] || 0) > 0;
        }).length;
        pairCounts.set(`${da}__${db}`, cnt);
        pairCounts.set(`${db}__${da}`, cnt);
        if (cnt > 0) crossPairs.push({ i, j, da, db, cnt });
      }
    }

    const w = 440;
    const h = 300;
    const cx = 220;
    const cy = 152;
    const maxR = 102;
    const pt = (idx, ratio) => {
      const ang = -Math.PI / 2 + (idx * 2 * Math.PI) / n;
      return [cx + Math.cos(ang) * maxR * ratio, cy + Math.sin(ang) * maxR * ratio];
    };
    const maxCross = Math.max(1, ...crossPairs.map((p) => p.cnt));

    box.innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" aria-label="Perbandingan Muatan Surat per Kawasan">
        ${[0.25, 0.5, 0.75, 1.0]
          .map((lv) => {
            const ringPts = STANCE_DIMS.map((_, i) => pt(i, lv).map((v) => v.toFixed(1)).join(',')).join(' ');
            return `<polygon points="${ringPts}" fill="none" stroke="#e2d9c6" stroke-width="1"/>`;
          })
          .join('')}
        ${crossPairs
          .map((p) => {
            const [x1, y1] = pt(p.i, 0.42);
            const [x2, y2] = pt(p.j, 0.42);
            const isSel =
              state.crossPairFilter &&
              ((state.crossPairFilter[0] === p.da && state.crossPairFilter[1] === p.db) ||
                (state.crossPairFilter[0] === p.db && state.crossPairFilter[1] === p.da));
            const sw = (1.1 + (p.cnt / maxCross) * 2.6).toFixed(1);
            return `<path class="sur-radar-chord${isSel ? ' active' : ''}" data-da="${esc(p.da)}" data-db="${esc(p.db)}" d="M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx} ${cy} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="${isSel ? '#b3261e' : '#9c6b19'}" stroke-width="${sw}" stroke-dasharray="3,2" stroke-opacity="${isSel ? 0.95 : 0.48}" style="cursor:pointer"><title>Persilangan ${esc(STANCE_DIMS[p.i].label)} × ${esc(STANCE_DIMS[p.j].label)}: ${p.cnt} dokumen (klik untuk saring)</title></path>`;
          })
          .join('')}
        ${zones
          .filter((z) => zCounts[z] > 0)
          .map((z) => {
            const c = ZONE_META[z].color;
            const poly = rates[z].map((r, i) => pt(i, r / maxRate).map((v) => v.toFixed(1)).join(',')).join(' ');
            return `<polygon points="${poly}" fill="${c}" fill-opacity="0.17" stroke="${c}" stroke-width="2.2" style="pointer-events:none"><title>${esc(ZONE_META[z].label)}</title></polygon>`;
          })
          .join('')}
        ${STANCE_DIMS.map((d, i) => {
          const [x2, y2] = pt(i, 1.0);
          const [lx, ly] = pt(i, 1.21);
          const isAxisSel = state.selectedAxis === d.key;
          return `
            <line x1="${cx}" y1="${cy}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="#d8cfc0" stroke-width="1"/>
            <g class="sur-radar-axis" data-axis="${esc(d.key)}" style="cursor:pointer">
              <circle cx="${x2.toFixed(1)}" cy="${y2.toFixed(1)}" r="${isAxisSel ? 6 : 4}" fill="${isAxisSel ? '#b3261e' : d.color}" stroke="#fff" stroke-width="1.2"/>
              <text x="${lx.toFixed(1)}" y="${(ly + 3).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="${isAxisSel ? '700' : '600'}" fill="${isAxisSel ? '#b3261e' : '#1e293b'}">${esc(d.label)} (${singleCounts.get(d.key) || 0})</text>
            </g>`;
        }).join('')}
      </svg>
      <div class="sur-legend-row">
        ${zones
          .map((z) => `<span><i style="background:${ZONE_META[z].color}"></i> ${esc(ZONE_META[z].short)} (${zCounts[z] || 0} dok)</span>`)
          .join('')}
        <span><i style="background:#9c6b19"></i> Garis putus: persilangan dua muatan dalam satu dokumen</span>
      </div>`;

    box.querySelectorAll('.sur-radar-chord').forEach((ch) => {
      ch.addEventListener('click', () => {
        const da = ch.dataset.da;
        const db = ch.dataset.db;
        const same =
          state.crossPairFilter &&
          ((state.crossPairFilter[0] === da && state.crossPairFilter[1] === db) ||
            (state.crossPairFilter[0] === db && state.crossPairFilter[1] === da));
        state.crossPairFilter = same ? null : [da, db];
        renderDynamic();
      });
    });

    box.querySelectorAll('.sur-radar-axis').forEach((ax) => {
      ax.addEventListener('click', () => {
        state.selectedAxis = state.selectedAxis === ax.dataset.axis ? null : ax.dataset.axis;
        renderDynamic();
      });
    });

    if (crossBox) {
      const trigCounts = new Map();
      const targetAxes = state.selectedAxis ? [state.selectedAxis] : STANCE_DIMS.map((d) => d.key);
      filteredLetters.forEach((l) => {
        const trigs = l.epistolary_stance.dimension_triggers || {};
        targetAxes.forEach((ax) => {
          (trigs[ax] || []).forEach((w) => trigCounts.set(w, (trigCounts.get(w) || 0) + 1));
        });
      });
      const topTrigs = Array.from(trigCounts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 12);

      crossBox.innerHTML = `
        <div class="sur-cross-panel">
          <div class="sur-cross-head">
            <strong>Kata Pemicu${state.selectedAxis ? ` · ${esc(fmtDiscourse(state.selectedAxis))}` : ' (Semua Sumbu)'}</strong>
            <span class="sur-muted">Klik kata pemicu untuk menyaring katalog dokumen</span>
          </div>
          <div class="sur-tag-wrap" style="margin-top:6px">
            ${
              topTrigs.length
                ? topTrigs
                    .map(([w, cnt]) => {
                      const active = state.triggerWordFilter === w ? ' active' : '';
                      return `<button type="button" class="sur-trigger-chip${active}" data-word="${esc(w)}">${esc(w)} (${cnt})</button>`;
                    })
                    .join('')
                : '<span class="sur-muted" style="font-size:0.78rem">Tidak ada kata pemicu pada filter saat ini.</span>'
            }
          </div>
          <div class="sur-cross-head" style="margin-top:12px">
            <strong>Matriks Persilangan 5×5 (Cross-Silang dalam Satu Dokumen)</strong>
            <span class="sur-muted">Klik sel di luar diagonal untuk menyaring dokumen bersilangan</span>
          </div>
          <div class="etn-table-wrap" style="margin-top:6px">
            <table class="sur-cross-table">
              <thead>
                <tr>
                  <th>Sumbu</th>
                  ${STANCE_DIMS.map((d) => `<th>${esc(d.label)}</th>`).join('')}
                </tr>
              </thead>
              <tbody>
                ${STANCE_DIMS.map((rowD, rIdx) => `
                  <tr>
                    <td><strong>${esc(rowD.label)}</strong></td>
                    ${STANCE_DIMS.map((colD, cIdx) => {
                      if (rIdx === cIdx) {
                        return `<td class="sur-cross-diag">${singleCounts.get(rowD.key) || 0}</td>`;
                      }
                      const cnt = pairCounts.get(`${rowD.key}__${colD.key}`) || 0;
                      const isSel =
                        state.crossPairFilter &&
                        ((state.crossPairFilter[0] === rowD.key && state.crossPairFilter[1] === colD.key) ||
                          (state.crossPairFilter[0] === colD.key && state.crossPairFilter[1] === rowD.key));
                      if (cnt === 0) return `<td class="sur-cross-zero">0</td>`;
                      return `<td><button type="button" class="sur-cross-cell${isSel ? ' active' : ''}" data-da="${esc(rowD.key)}" data-db="${esc(colD.key)}">${cnt}</button></td>`;
                    }).join('')}
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>`;

      crossBox.querySelectorAll('.sur-trigger-chip').forEach((btn) => {
        btn.addEventListener('click', () => {
          const w = btn.dataset.word;
          state.triggerWordFilter = state.triggerWordFilter === w ? null : w;
          renderDynamic();
        });
      });

      crossBox.querySelectorAll('.sur-cross-cell').forEach((btn) => {
        btn.addEventListener('click', () => {
          const da = btn.dataset.da;
          const db = btn.dataset.db;
          const same =
            state.crossPairFilter &&
            ((state.crossPairFilter[0] === da && state.crossPairFilter[1] === db) ||
              (state.crossPairFilter[0] === db && state.crossPairFilter[1] === da));
          state.crossPairFilter = same ? null : [da, db];
          renderDynamic();
        });
      });
    }
  };

  const renderTopicHeatmap = (filteredLetters) => {
    const box = document.getElementById('sur-topics-chart');
    if (!box || !state.data) return;
    const topics = Object.keys(TOPIC_LABEL_ID);
    const zones = ['DAREK', 'RANTAU', 'PASISIA'];
    const matrix = new Map();
    const cCounts = new Map();

    filteredLetters.forEach((l) => {
      (l.epistolary_stance.topics || []).forEach((t) => {
        const k = `${t}__${l.zone}`;
        matrix.set(k, (matrix.get(k) || 0) + 1);
      });
      (l.epistolary_stance.commodities || []).forEach((c) => cCounts.set(c, (cCounts.get(c) || 0) + 1));
    });

    const activeTopics = topics.filter((t) => zones.some((z) => (matrix.get(`${t}__${z}`) || 0) > 0));
    const maxCell = Math.max(1, ...Array.from(matrix.values()));
    const topCom = Array.from(cCounts.entries()).sort((a, b) => b[1] - a[1]);

    box.innerHTML = `
      <div class="etn-table-wrap">
        <table class="sur-heatmap-table">
          <thead>
            <tr><th>Topik Dokumen</th><th>Darek</th><th>Rantau</th><th>Pasisia</th></tr>
          </thead>
          <tbody>
            ${activeTopics
              .map((t) => {
                const isSel = state.topic === t;
                return `
                  <tr class="${isSel ? 'active' : ''}">
                    <td><button type="button" class="sur-topic-link" data-topic="${esc(t)}">${esc(fmtTopic(t))}</button></td>
                    ${zones
                      .map((z) => {
                        const val = matrix.get(`${t}__${z}`) || 0;
                        const alpha = val > 0 ? (0.12 + (val / maxCell) * 0.58).toFixed(2) : '0';
                        const bg = val > 0 ? `rgba(12,93,117,${alpha})` : '#faf7f0';
                        const fg = val / maxCell > 0.55 ? '#fff' : '#1e293b';
                        return `<td style="background:${bg};color:${fg};text-align:center;font-weight:700">${val || '—'}</td>`;
                      })
                      .join('')}
                  </tr>`;
              })
              .join('')}
          </tbody>
        </table>
      </div>
      <div class="sur-com-strip">
        <strong>Komoditas dalam Korpus:</strong>
        ${
          topCom.length
            ? topCom.map(([c, n]) => `<span class="etn-tag">${esc(c)} (${n})</span>`).join('')
            : '<span class="sur-muted">Tidak ada komoditas tersaring</span>'
        }
      </div>`;

    box.querySelectorAll('.sur-topic-link').forEach((btn) => {
      btn.addEventListener('click', () => {
        const tp = btn.dataset.topic;
        state.topic = state.topic === tp ? 'ALL' : tp;
        renderDynamic();
      });
    });
  };

  const renderSemanticNetwork = (filteredLetters) => {
    const box = document.getElementById('sur-scatter-chart');
    if (!box || !state.data) return;
    const all = state.data.letters || [];
    const byId = new Map(all.map((l) => [l.letter_id, l]));
    const filteredIds = new Set(filteredLetters.map((l) => l.letter_id));
    const xs = all.map((l) => l.sem_x);
    const ys = all.map((l) => l.sem_y);
    const minX = Math.min(...xs, -0.5);
    const maxX = Math.max(...xs, 0.5);
    const minY = Math.min(...ys, -0.5);
    const maxY = Math.max(...ys, 0.5);
    const w = 680;
    const h = 320;
    const pad = 38;
    const sx = (x) => pad + ((x - minX) / Math.max(0.001, maxX - minX)) * (w - pad * 2);
    const sy = (y) => h - pad - ((y - minY) / Math.max(0.001, maxY - minY)) * (h - pad * 2);

    const nnEdges = [];
    filteredLetters.forEach((l) => {
      (l.nearest_neighbors || []).slice(0, 1).forEach((n) => {
        const peer = byId.get(n.letter_id);
        if (peer && n.cosine_similarity >= 0.78) {
          nnEdges.push({ a: l, b: peer, cos: n.cosine_similarity });
        }
      });
    });

    box.innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" class="sur-scatter-svg" aria-label="Pengelompokan Kemiripan Teks GysBERT-v2">
        <line x1="${pad}" y1="${h / 2}" x2="${w - pad}" y2="${h / 2}" stroke="#d8cfc0" stroke-dasharray="4,4"/>
        <line x1="${w / 2}" y1="${pad}" x2="${w / 2}" y2="${h - pad}" stroke="#d8cfc0" stroke-dasharray="4,4"/>
        <text x="${pad}" y="18" font-size="10" fill="#64748b">Proyeksi PCA 2D GysBERT-v2 (bulat = Terjemahan Surat Melayu · kotak = Kontrak Dagang CD)</text>
        ${nnEdges
          .map(
            (e) =>
              `<line x1="${sx(e.a.sem_x).toFixed(1)}" y1="${sy(e.a.sem_y).toFixed(1)}" x2="${sx(e.b.sem_x).toFixed(1)}" y2="${sy(e.b.sem_y).toFixed(1)}" stroke="#94a3b8" stroke-width="1" stroke-opacity="0.38"><title>Kemiripan kosinus ${e.cos}</title></line>`
          )
          .join('')}
        ${all
          .map((l) => {
            const x = sx(l.sem_x);
            const y = sy(l.sem_y);
            const inF = filteredIds.has(l.letter_id);
            const isSel = state.selectedLetterId === l.letter_id;
            const c = (ZONE_META[l.zone] || {}).color || '#1d6f5f';
            const op = inF ? 0.92 : 0.15;
            const isCD = l.document_type === 'KONTRAK_DAGANG_CD';
            const ring = l.epistolary_stance.polite_protest_paradox
              ? `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="9" fill="none" stroke="#b3261e" stroke-width="1.5" opacity="${op}"/>`
              : '';
            const marker = isCD
              ? `<rect x="${(x - 4.5).toFixed(1)}" y="${(y - 4.5).toFixed(1)}" width="${isSel ? 12 : 9}" height="${isSel ? 12 : 9}" rx="1.5" fill="${c}" fill-opacity="${op}" stroke="${isSel ? '#111' : '#fff'}" stroke-width="${isSel ? 2 : 1.1}"><title>${esc(l.letter_id)} (${l.year}, Kontrak CD) · ${esc(l.sender_label)}</title></rect>`
              : `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${isSel ? 7.5 : 5.2}" fill="${c}" fill-opacity="${op}" stroke="${isSel ? '#111' : '#fff'}" stroke-width="${isSel ? 2 : 1.1}"><title>${esc(l.letter_id)} (${l.year}, Surat Melayu) · ${esc(l.sender_label)}</title></circle>`;
            return `
              <g class="sur-dot-g" data-lid="${esc(l.letter_id)}" style="cursor:pointer">
                ${ring}
                ${marker}
                ${inF && isSel ? `<text x="${(x + 8).toFixed(1)}" y="${(y + 3).toFixed(1)}" font-size="9.5" font-weight="700" fill="#111">${esc(l.letter_id)}</text>` : ''}
              </g>`;
          })
          .join('')}
      </svg>`;

    box.querySelectorAll('.sur-dot-g').forEach((g) => {
      g.addEventListener('click', () => {
        state.selectedLetterId = g.dataset.lid;
        renderDynamic();
        const sheet = document.getElementById('sur-reading-sheet');
        if (sheet) sheet.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      });
    });
  };

  const renderReadingSheet = () => {
    const sheet = document.getElementById('sur-reading-sheet');
    if (!sheet || !state.data) return;
    if (!state.selectedLetterId) {
      sheet.innerHTML = `<p class="sur-muted" style="margin:0">Klik titik pada <strong>Linimasa</strong>, <strong>Pengelompokan Kemiripan Teks</strong>, atau tombol <strong>Buka Lembar Telaah</strong> pada kartu dokumen untuk membaca kutipan sumber, glosarium WNT terkait, dan dokumen lain yang paling mirip secara bahasa.</p>`;
      return;
    }
    const l = (state.data.letters || []).find((x) => x.letter_id === state.selectedLetterId);
    if (!l) return;
    const st = l.epistolary_stance || {};
    const psim = l.gysbert_prototype_similarity || {};
    const fHits = st.formulaik_hits || [];
    const wnt = l.matched_glossary_terms || [];

    const stanceNote = st.polite_protest_paradox
      ? `Dokumen ini memuat <strong>sapaan hormat pembuka yang disertai keberatan</strong> (${esc(fHits.join(', ') || 'salam pembuka')}), lalu menyampaikan keluhan atau penolakan substantif.`
      : `Klasifikasi nada dokumen ini ${esc(describeValenceProse(st.valence_index || 0))} (indeks ${st.valence_index}), dengan kategori leksikal <strong>${esc(fmtDiscourse(st.lexical_top_discourse))}</strong> dan keselarasan GysBERT-v2 pada <strong>${esc(fmtDiscourse(l.gysbert_top_discourse))}</strong>.`;

    sheet.innerHTML = `
      <div class="sur-drawer-head">
        <div>
          <span class="etn-badge">${esc(l.letter_id)} · ${l.year}</span>
          <span class="etn-badge">${esc(fmtDocType(l.document_type))}</span>
          <span class="etn-badge" style="color:${(ZONE_META[l.zone] || {}).color || '#1d6f5f'}">${esc((ZONE_META[l.zone] || {}).label || l.zone)}</span>
          <span class="etn-badge">${esc(fmtLayer(l.source_layer))}</span>
          <h4>${esc(l.sender_label)} → ${esc(l.recipient_label)}</h4>
          <p class="sur-muted" style="margin:3px 0 0">${esc(l.sender_place_label || l.sender_place_id)} → ${esc(l.recipient_place_label || l.recipient_place_id)} · ${esc(l.source_citation)}${l.na_scan_url ? ` · <a href="${esc(l.na_scan_url)}" target="_blank" rel="noopener">Lihat Scan NA ↗</a>` : ''}</p>
        </div>
        <button type="button" id="sur-close-drawer" class="etn-pill-clear">Tutup Telaah</button>
      </div>
      <div class="sur-reading-body">
        <p class="sur-reading-summary">${esc(l.summary_id)}</p>
        ${l.verbatim_text_orig ? `<blockquote class="etn-quote-block">“${esc(l.verbatim_text_orig)}”</blockquote>` : ''}
        <p class="sur-reading-interp">${stanceNote}</p>
        ${l.seal_authenticity_note ? `<p class="sur-muted" style="font-size:0.8rem"><strong>Catatan Sumber &amp; Materai:</strong> ${esc(l.seal_authenticity_note)} · ${esc(l.epistemic_note || '')}</p>` : ''}
      </div>
      <div class="sur-drawer-grid" style="margin-top:10px">
        <div>
          <h5>Istilah WNT–Melayu dalam Dokumen Ini (${wnt.length})</h5>
          ${
            wnt.length
              ? `<ul class="sur-nn-list">${wnt.slice(0, 6).map((g) => `<li><strong>${esc(g.lemma_modern)}</strong> (<em>${esc(g.matched_form)}</em>): ${esc(g.definition_id)}</li>`).join('')}</ul>`
              : '<p class="sur-muted" style="font-size:0.78rem">Tidak ada lema WNT yang cocok langsung pada kutipan singkat ini.</p>'
          }
        </div>
        <div>
          <h5>3 Dokumen Terdekat Secara Bahasa (GysBERT-v2)</h5>
          <ul class="sur-nn-list">
            ${(l.nearest_neighbors || [])
              .map(
                (n) =>
                  `<li><button type="button" class="sur-nn-btn" data-lid="${esc(n.letter_id)}">${esc(n.letter_id)}</button> (${n.year}, ${esc((ZONE_META[n.zone] || {}).short || n.zone)}) · kemiripan kosinus ${Number(n.cosine_similarity).toFixed(3)} — ${esc(n.sender_label)}</li>`
              )
              .join('')}
          </ul>
        </div>
      </div>
      <details class="sur-raw-audit">
        <summary>Rincian Teknis NLP (Kosinus GysBERT-v2 &amp; Stem Belanda/Melayu)</summary>
        <div class="sur-drawer-grid" style="margin-top:8px">
          <div>
            <div class="sur-mini-bars">
              ${Object.entries(psim)
                .sort((a, b) => b[1] - a[1])
                .map(([k, v]) => `<div class="sur-mini-row"><span>${esc(fmtDiscourse(k))}</span><span>kosinus ${Number(v).toFixed(3)}</span></div>`)
                .join('')}
            </div>
          </div>
          <div>
            <p class="sur-stem-line"><strong>Stem Belanda (VOC):</strong> ${(l.nl_stem_sample || []).map((s) => `<code>${esc(s)}</code>`).join(' ')}</p>
            <p class="sur-stem-line"><strong>Stem Melayu (PySastrawi):</strong> ${(l.id_stem_sample || []).map((s) => `<code>${esc(s)}</code>`).join(' ')}</p>
          </div>
        </div>
      </details>`;

    const closeBtn = document.getElementById('sur-close-drawer');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => {
        state.selectedLetterId = null;
        renderDynamic();
      });
    }
    sheet.querySelectorAll('.sur-nn-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.selectedLetterId = btn.dataset.lid;
        renderDynamic();
      });
    });
  };

  const renderGlossarySection = () => {
    const entries = (state.data && state.data.glossary) || [];
    const gq = state.glossaryQuery.trim().toLowerCase();
    const filtered = gq
      ? entries.filter((e) =>
          [e.lemma_modern, e.definition_id, e.category, e.language, (e.archival_variants || []).join(' ')]
            .join(' ')
            .toLowerCase()
            .includes(gq)
        )
      : entries;

    return `
      <section class="etn-panel">
        <div class="etn-panel-head">
          <div>
            <h3>Glosarium Diplomatik &amp; Dagang WNT–Melayu (${filtered.length} / ${entries.length} lema)</h3>
            <p>Padanan lema <em>Woordenboek der Nederlandsche Taal</em> (WNT/IVDNT), istilah niaga VOC, dan kosakata surat Melayu–Minangkabau.</p>
          </div>
          <input id="sur-glossary-search" class="etn-search" type="search" placeholder="Cari lema Belanda/Melayu atau arti..." value="${esc(state.glossaryQuery)}">
        </div>
        <div class="etn-table-wrap">
          <table class="etn-table">
            <thead>
              <tr><th>Lema Modern / Varian Arsip</th><th>Bahasa</th><th>Kategori</th><th>Glosa Indonesia</th><th>Sumber</th></tr>
            </thead>
            <tbody>
              ${filtered
                .slice(0, 120)
                .map(
                  (e) => `
                    <tr>
                      <td><strong>${esc(e.lemma_modern)}</strong>${e.archival_variants && e.archival_variants.length ? `<div class="sur-muted" style="font-size:0.74rem">${esc(e.archival_variants.slice(0, 5).join(', '))}</div>` : ''}</td>
                      <td><code>${esc(e.language || '—')}</code></td>
                      <td><span class="etn-badge">${esc(e.category)}</span></td>
                      <td>${esc(e.definition_id)}</td>
                      <td>${e.source_ref && String(e.source_ref).startsWith('http') ? `<a href="${esc(e.source_ref)}" target="_blank" rel="noopener">WNT / Referensi ↗</a>` : esc(e.source_ref || '—')}</td>
                    </tr>`
                )
                .join('')}
            </tbody>
          </table>
        </div>
      </section>`;
  };

  const renderLettersCatalog = (filtered) => {
    if (!filtered.length) {
      return `<section class="etn-panel"><p class="sur-muted">Tidak ada dokumen yang cocok dengan filter saat ini.</p></section>`;
    }
    if (state.viewMode === 'table') {
      return `
        <section class="etn-panel">
          <div class="etn-panel-head"><div><h3>Katalog Tabel Surat &amp; Kontrak (${filtered.length} dokumen)</h3></div></div>
          <div class="etn-table-wrap">
            <table class="etn-table">
              <thead><tr><th>ID &amp; Jenis</th><th>Tahun</th><th>Kawasan</th><th>Pihak / Pengirim → Penerima</th><th>Klasifikasi Nada</th><th>Ringkasan &amp; Sumber</th></tr></thead>
              <tbody>
                ${filtered
                  .map((l) => {
                    const st = l.epistolary_stance;
                    return `
                      <tr>
                        <td><strong>${esc(l.letter_id)}</strong><div><span class="etn-badge">${esc(fmtDocType(l.document_type))}</span></div></td>
                        <td>${l.year}</td>
                        <td><span class="etn-badge" style="border-color:${(ZONE_META[l.zone] || {}).color || '#ccc'}">${esc((ZONE_META[l.zone] || {}).short || l.zone)}</span></td>
                        <td><strong>${esc(l.sender_label)}</strong><br><span class="sur-muted">→ ${esc(l.recipient_label)}</span></td>
                        <td>
                          <strong>${esc(fmtDiscourse(st.lexical_top_discourse))}</strong> (indeks ${st.valence_index})
                          ${st.polite_protest_paradox ? '<div><span class="sur-paradox-pill">Salam Hormat &amp; Keberatan</span></div>' : ''}
                        </td>
                        <td>
                          ${esc(l.summary_id)}
                          <div class="sur-muted" style="font-size:0.74rem">${esc(l.source_citation)}${l.na_scan_url ? ` · <a href="${esc(l.na_scan_url)}" target="_blank" rel="noopener">Scan NA ↗</a>` : ''}</div>
                          <button type="button" class="sur-audit-btn" data-lid="${esc(l.letter_id)}">Buka Lembar Telaah</button>
                        </td>
                      </tr>`;
                  })
                  .join('')}
              </tbody>
            </table>
          </div>
        </section>`;
    }

    return `
      <section class="etn-panel">
        <div class="etn-panel-head">
          <div>
            <h3>Katalog Kartu Surat &amp; Kontrak Dagang (${filtered.length} dokumen)</h3>
            <p>Klik istilah WNT–Melayu pada kartu untuk membaca glosanya di tempat, atau buka <strong>Lembar Telaah</strong> untuk memeriksa kutipan sumber.</p>
          </div>
        </div>
        <div class="etn-ed-grid">
          ${filtered
            .map((l) => {
              const zInfo = ZONE_META[l.zone] || { short: l.zone, color: '#1d6f5f' };
              const st = l.epistolary_stance;
              const wntTerms = (l.matched_glossary_terms || []).slice(0, 5);
              const activeGloss = state.inlineGlossByLetter[l.letter_id];
              return `
                <article class="etn-ed-card" style="--theme-accent:${zInfo.color}">
                  <div class="etn-ed-meta">
                    <span class="etn-badge">${esc(l.letter_id)} · ${l.year}</span>
                    <span class="etn-badge">${esc(l.document_type === 'KONTRAK_DAGANG_CD' ? 'Kontrak CD' : 'Surat Melayu')}</span>
                    <span class="etn-badge" style="color:${zInfo.color}">${esc(zInfo.short)}</span>
                    ${st.polite_protest_paradox ? '<span class="sur-paradox-pill">Salam Hormat &amp; Keberatan</span>' : ''}
                  </div>
                  <h4 class="etn-ed-title">${esc(l.sender_label)} → ${esc(l.recipient_label)}</h4>
                  <div class="etn-ed-place">${esc(l.sender_place_label || l.sender_place_id)} → ${esc(l.recipient_place_label || l.recipient_place_id)} · ${esc(fmtDiscourse(st.lexical_top_discourse))}</div>
                  <p class="etn-ed-desc">${esc(l.summary_id)}</p>
                  <p class="sur-card-stance"><strong>Klasifikasi nada:</strong> ${esc(describeValenceProse(st.valence_index || 0))} (indeks ${st.valence_index}); keselarasan GysBERT-v2: <em>${esc(fmtDiscourse(l.gysbert_top_discourse))}</em>.</p>
                  ${l.verbatim_text_orig ? `<blockquote class="etn-quote-block">“${esc(l.verbatim_text_orig)}”</blockquote>` : ''}
                  <div class="sur-tag-wrap">
                    ${(st.topics || []).map((t) => `<span class="etn-tag">${esc(fmtTopic(t))}</span>`).join('')}
                    ${wntTerms
                      .map(
                        (g) =>
                          `<button type="button" class="sur-wnt-hit" data-lid="${esc(l.letter_id)}" data-term="${esc(g.lemma_modern)}" data-def="${esc(g.definition_id)}" data-form="${esc(g.matched_form)}">${esc(g.lemma_modern)} ⓘ</button>`
                      )
                      .join('')}
                  </div>
                  ${
                    activeGloss
                      ? `<div class="sur-inline-gloss"><strong>${esc(activeGloss.term)}</strong> (<em>${esc(activeGloss.form)}</em>): ${esc(activeGloss.def)}</div>`
                      : ''
                  }
                  <div class="etn-ed-foot">
                    <span>${esc(l.source_citation)} · ${esc(fmtLayer(l.source_layer))}${l.na_scan_url ? ` · <a href="${esc(l.na_scan_url)}" target="_blank" rel="noopener">Scan NA ↗</a>` : ''}</span>
                    <div class="sur-card-actions">
                      <span class="sur-muted">Indeks ${st.valence_index}</span>
                      <button type="button" class="sur-audit-btn" data-lid="${esc(l.letter_id)}">Buka Lembar Telaah</button>
                    </div>
                  </div>
                </article>`;
            })
            .join('')}
        </div>
      </section>`;
  };

  const buildShellOnce = () => {
    const root = document.getElementById('sur-root');
    const counts = state.data.counts || {};
    const byZone = counts.by_zone || {};
    const byDocType = counts.by_document_type || {};
    const byLayer = counts.by_source_layer || {};
    const meta = state.data.metadata || {};
    const nlp = meta.nlp_pipeline || {};
    const gys = nlp.gysbert_v2_meta || {};

    root.innerHTML = `
      <section class="etn-hero">
        <div class="etn-hero-top">
          <div>
            <span class="etn-kicker">Arsip Surat Melayu &amp; Kontrak Dagang VOC · Darek × Rantau × Pasisia</span>
            <h1>Korpus Surat Penguasa Lokal &amp; Kontrak Dagang SWK (1615–1791)</h1>
            <p class="etn-lead">
              Menghimpun terjemahan surat penguasa lokal Melayu dari <em>Dagh-Register</em>, <em>Generale Missiven</em>, dan HTR arsip primer
              bersama kontrak dagang <em>Corpus Diplomaticum II–VI</em>. Diolah lokal dengan
              <strong>${esc(gys.model || 'GysBERT-v2')}</strong> (<code>${esc(gys.device_used || 'mps')}</code>),
              <strong>PySastrawi</strong>, normalisator ejaan VOC <strong>Snowball Dutch</strong>, dan glosarium <strong>WNT–Melayu</strong>.
            </p>
          </div>
          <div class="etn-kpi-grid">
            <div class="etn-kpi"><strong>${counts.total_letters || 0}</strong><span>Total Dokumen</span></div>
            <div class="etn-kpi"><strong>${byDocType.SURAT_MELAYU_TERJEMAHAN || 0} / ${byDocType.KONTRAK_DAGANG_CD || 0}</strong><span>Surat Melayu / Kontrak CD</span></div>
            <div class="etn-kpi"><strong>${byZone.DAREK || 0} / ${byZone.RANTAU || 0} / ${byZone.PASISIA || 0}</strong><span>Darek / Rantau / Pasisia</span></div>
            <div class="etn-kpi"><strong>${counts.polite_protest_paradox_count || 0}</strong><span>Salam Hormat &amp; Keberatan</span></div>
            <div class="etn-kpi"><strong>${counts.glossary_entries || 0}</strong><span>Entri Glosarium WNT</span></div>
          </div>
        </div>
        <div class="etn-subtabs" role="tablist" aria-label="Tampilan korpus surat">
          <button type="button" class="etn-tab active" data-subtab="all">Semua Bagian</button>
          <button type="button" class="etn-tab" data-subtab="timeline">Linimasa &amp; Aliran Surat</button>
          <button type="button" class="etn-tab" data-subtab="stance">Perbandingan Kawasan &amp; Topik</button>
          <button type="button" class="etn-tab" data-subtab="map">Peta Jalur &amp; Kemiripan Teks</button>
          <button type="button" class="etn-tab" data-subtab="glossary">Katalog &amp; Glosarium WNT</button>
        </div>
      </section>

      ${renderZoneEssayBlock()}

      <section class="etn-filter-bar">
        <div class="etn-filter-row">
          <div class="etn-filter-group" id="sur-doctype-pills">
            <span class="etn-filter-lbl">Jenis</span>
            <button type="button" class="etn-pill active" data-doctype="ALL">Semua</button>
            <button type="button" class="etn-pill" data-doctype="SURAT_MELAYU_TERJEMAHAN">Terjemahan Surat Melayu (${byDocType.SURAT_MELAYU_TERJEMAHAN || 0})</button>
            <button type="button" class="etn-pill" data-doctype="KONTRAK_DAGANG_CD">Kontrak Dagang CD (${byDocType.KONTRAK_DAGANG_CD || 0})</button>
          </div>
          <div class="etn-filter-group" id="sur-zone-pills">
            <span class="etn-filter-lbl">Kawasan</span>
            <button type="button" class="etn-pill active" data-zone="ALL">Semua</button>
            <button type="button" class="etn-pill" data-zone="DAREK">Darek</button>
            <button type="button" class="etn-pill" data-zone="RANTAU">Rantau</button>
            <button type="button" class="etn-pill" data-zone="PASISIA">Pasisia</button>
          </div>
          <div class="etn-filter-group" id="sur-era-pills">
            <span class="etn-filter-lbl">Era</span>
            <button type="button" class="etn-pill active" data-era="ALL">Semua</button>
            <button type="button" class="etn-pill" data-era="1615–1665">1615–1665</button>
            <button type="button" class="etn-pill" data-era="1666–1700">1666–1700</button>
            <button type="button" class="etn-pill" data-era="1701–1730">1701–1730</button>
            <button type="button" class="etn-pill" data-era="1731–1791">1731–1791</button>
          </div>
          <div class="etn-filter-group" id="sur-layer-pills">
            <span class="etn-filter-lbl">Lapisan</span>
            <button type="button" class="etn-pill active" data-layer="ALL">Semua</button>
            <button type="button" class="etn-pill" data-layer="BATCH_6_FROZEN">Batch 6</button>
            ${Object.keys(byLayer)
              .map((ly) => `<button type="button" class="etn-pill" data-layer="${esc(ly)}">${esc(fmtLayer(ly))} (${byLayer[ly]})</button>`)
              .join('')}
          </div>
        </div>
        <div class="etn-filter-row">
          <input id="sur-search" class="etn-search" type="search" placeholder="Cari pengirim, penerima, kutipan Belanda/Melayu, atau nomor kontrak CD..." value="">
          <button type="button" id="sur-paradox-toggle" class="etn-pill">Salam Hormat &amp; Keberatan Saja</button>
          <div class="etn-view-toggle">
            <button type="button" id="sur-view-cards" class="etn-pill active">Kartu</button>
            <button type="button" id="sur-view-table" class="etn-pill">Tabel</button>
          </div>
          <span id="sur-active-summary" class="etn-muted-count"></span>
        </div>
      </section>

      <section id="sur-narrative-synthesis" class="sur-synth-strip"></section>
      <div id="sur-dynamic-body"></div>
    `;

    root.querySelectorAll('.etn-tab').forEach((b) =>
      b.addEventListener('click', () => {
        state.subtab = b.dataset.subtab;
        root.querySelectorAll('.etn-tab').forEach((x) => x.classList.toggle('active', x === b));
        renderDynamic();
      })
    );
    document.querySelectorAll('#sur-doctype-pills .etn-pill').forEach((b) =>
      b.addEventListener('click', () => {
        state.docType = b.dataset.doctype;
        document.querySelectorAll('#sur-doctype-pills .etn-pill').forEach((x) => x.classList.toggle('active', x === b));
        renderDynamic();
      })
    );
    document.querySelectorAll('#sur-zone-pills .etn-pill').forEach((b) =>
      b.addEventListener('click', () => {
        state.zone = b.dataset.zone;
        document.querySelectorAll('#sur-zone-pills .etn-pill').forEach((x) => x.classList.toggle('active', x === b));
        renderDynamic();
      })
    );
    document.querySelectorAll('#sur-era-pills .etn-pill').forEach((b) =>
      b.addEventListener('click', () => {
        state.era = b.dataset.era;
        document.querySelectorAll('#sur-era-pills .etn-pill').forEach((x) => x.classList.toggle('active', x === b));
        renderDynamic();
      })
    );
    document.querySelectorAll('#sur-layer-pills .etn-pill').forEach((b) =>
      b.addEventListener('click', () => {
        state.layer = b.dataset.layer;
        document.querySelectorAll('#sur-layer-pills .etn-pill').forEach((x) => x.classList.toggle('active', x === b));
        renderDynamic();
      })
    );

    const searchInp = document.getElementById('sur-search');
    searchInp.addEventListener('input', () => {
      state.query = searchInp.value;
      renderDynamic();
    });
    const paradoxBtn = document.getElementById('sur-paradox-toggle');
    paradoxBtn.addEventListener('click', () => {
      state.paradoxOnly = !state.paradoxOnly;
      paradoxBtn.classList.toggle('active', state.paradoxOnly);
      renderDynamic();
    });
    document.getElementById('sur-view-cards').addEventListener('click', () => {
      state.viewMode = 'cards';
      document.getElementById('sur-view-cards').classList.add('active');
      document.getElementById('sur-view-table').classList.remove('active');
      renderDynamic();
    });
    document.getElementById('sur-view-table').addEventListener('click', () => {
      state.viewMode = 'table';
      document.getElementById('sur-view-table').classList.add('active');
      document.getElementById('sur-view-cards').classList.remove('active');
      renderDynamic();
    });
  };

  const renderDynamic = () => {
    const body = document.getElementById('sur-dynamic-body');
    const synthBox = document.getElementById('sur-narrative-synthesis');
    if (!body || !state.data) return;
    const filtered = filterLetters();

    if (synthBox) {
      synthBox.innerHTML = `<span class="sur-synth-kicker">Ringkasan Korpus Tersaring</span><p>${buildNarrativeSynthesis(filtered)}</p>`;
    }

    const sumEl = document.getElementById('sur-active-summary');
    if (sumEl) {
      const extras = [];
      if (state.topic !== 'ALL') extras.push(`Topik: ${fmtTopic(state.topic)}`);
      if (state.discourseFilter !== 'ALL') extras.push(`Muatan: ${fmtDiscourse(state.discourseFilter)}`);
      if (state.triggerWordFilter) extras.push(`Pemicu: ${state.triggerWordFilter}`);
      if (state.crossPairFilter) extras.push(`Silang: ${fmtDiscourse(state.crossPairFilter[0])} × ${fmtDiscourse(state.crossPairFilter[1])}`);
      sumEl.textContent = `Menampilkan ${filtered.length} dari ${(state.data.letters || []).length} dokumen` + (extras.length ? ` · ${extras.join(' · ')}` : '');
    }

    const showTimeline = state.subtab === 'all' || state.subtab === 'timeline';
    const showStance = state.subtab === 'all' || state.subtab === 'stance';
    const showMap = state.subtab === 'all' || state.subtab === 'map';
    const showCatalog = state.subtab === 'all' || state.subtab === 'glossary';

    if (!showMap && state.leafletMap) {
      state.leafletMap.remove();
      state.leafletMap = null;
      state.leafletTileLayer = null;
      state.leafletLayer = null;
    }

    let html = `
      <section id="sur-reading-sheet" class="sur-reading-sheet"></section>`;

    if (showTimeline) {
      html += `
        <section class="etn-panel">
          <div class="etn-panel-head">
            <div>
              <h3>1. Linimasa Nada Surat &amp; Kontrak Dagang (1615–1791)</h3>
              <p>Titik bulat menandai terjemahan surat Melayu; kotak menandai kontrak dagang Corpus Diplomaticum. Posisi di atas garis nol cenderung kooperatif, di bawah garis nol memuat keberatan atau konflik.</p>
            </div>
          </div>
          <div class="sur-guide-box"><strong>Cara Membaca Grafik:</strong> Lingkaran merah menandai surat dengan salam hormat pembuka yang disertai keberatan. Klik titik atau kotak untuk membuka Lembar Telaah di atas.</div>
          <div id="sur-timeline-chart"></div>
          <div id="sur-timeline-note" class="sur-reading-note"></div>
        </section>

        <section class="etn-panel">
          <div class="etn-panel-head">
            <div>
              <h3>2. Diagram Aliran Arsip: Kawasan → Tujuan → Muatan Pokok</h3>
              <p>Menelusuri arah pengiriman surat dan pengikatan kontrak dari Darek, Rantau, dan Pasisia ke Batavia, Padang, Malaka, dan Pagaruyung.</p>
            </div>
            ${state.discourseFilter !== 'ALL' ? '<button type="button" id="sur-clear-disc" class="etn-pill-clear">Reset Muatan</button>' : ''}
          </div>
          <div class="sur-guide-box"><strong>Cara Membaca Grafik:</strong> Lebar pita sebanding dengan jumlah dokumen. Klik blok Kawasan atau Muatan untuk menyaring tampilan.</div>
          <div id="sur-sankey-chart"></div>
        </section>`;
    }

    if (showStance) {
      html += `
        <section class="etn-analytics-grid">
          <div class="etn-panel">
            <div class="etn-panel-head">
              <div>
                <h3>3. Perbandingan Muatan Surat per Kawasan (Rata-rata per Dokumen)</h3>
                <p>Dihitung langsung dari dokumen tersaring; garis putus-putus di dalam poligon menampilkan persilangan dua muatan dalam dokumen yang sama.</p>
              </div>
              ${state.triggerWordFilter || state.crossPairFilter ? '<button type="button" id="sur-clear-cross" class="etn-pill-clear">Reset Pemicu/Silang</button>' : ''}
            </div>
            <div class="sur-guide-box"><strong>Cara Membaca Grafik:</strong> Klik label sumbu untuk melihat kata pemicu, atau klik garis putus / angka pada matriks di bawah untuk menyaring dokumen yang bersilangan.</div>
            <div id="sur-radar-chart"></div>
            <div id="sur-cross-matrix"></div>
          </div>
          <div class="etn-panel">
            <div class="etn-panel-head">
              <div>
                <h3>4. Matriks Topik × Kawasan &amp; Komoditas Dagang</h3>
                <p>Sebaran topik tematik di Darek, Rantau, dan Pasisia beserta komoditas yang tercatat dalam sumber.</p>
              </div>
              ${state.topic !== 'ALL' ? '<button type="button" id="sur-clear-topic" class="etn-pill-clear">Reset Topik</button>' : ''}
            </div>
            <div class="sur-guide-box"><strong>Cara Membaca Grafik:</strong> Sel berwarna lebih pekat menunjukkan jumlah dokumen lebih banyak. Klik nama topik untuk menyaring katalog.</div>
            <div id="sur-topics-chart"></div>
          </div>
        </section>`;
    }

    if (showMap) {
      html += `
        <section class="etn-panel">
          <div class="etn-panel-head">
            <div>
              <h3>5. Peta Jalur Surat–Kontrak &amp; Pengelompokan Kemiripan Teks (GysBERT-v2)</h3>
              <p>Sebaran geografis rute surat dan kontrak berdampingan dengan proyeksi kemiripan bahasa Belanda historis (<code>GysBERT-v2</code>).</p>
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              <span id="sur-basemap-chip" class="etn-badge">Basemap: memuat...</span>
              <button type="button" id="btn-sur-map-theme" class="etn-pill">Tema: ${state.mapTheme === 'dark' ? 'Gelap' : 'Terang'}</button>
            </div>
          </div>
          <div class="sur-map-split">
            <div id="sur-flow-map" class="etn-map-box"></div>
            <aside id="sur-map-narrative" class="sur-map-narrative"></aside>
          </div>
          <div class="sur-guide-box" style="margin-top:14px"><strong>Pengelompokan Kemiripan Teks (GysBERT-v2):</strong> Garis tipis menghubungkan dokumen dengan pasangan paling dekat secara bahasa (kosinus ≥ 0,78). Klik titik atau kotak untuk membuka Lembar Telaah.</div>
          <div id="sur-scatter-chart"></div>
        </section>`;
    }

    if (showCatalog) {
      html += renderLettersCatalog(filtered);
      if (state.subtab === 'glossary') {
        html += renderGlossarySection();
      }
    }

    body.innerHTML = html;
    renderReadingSheet();

    if (showTimeline) {
      renderTimelineChart(filtered);
      renderSankeyChart(filtered);
      const clearDisc = document.getElementById('sur-clear-disc');
      if (clearDisc) {
        clearDisc.addEventListener('click', () => {
          state.discourseFilter = 'ALL';
          renderDynamic();
        });
      }
    }
    if (showStance) {
      renderRadarChart(filtered);
      renderTopicHeatmap(filtered);
      const clearCross = document.getElementById('sur-clear-cross');
      if (clearCross) {
        clearCross.addEventListener('click', () => {
          state.triggerWordFilter = null;
          state.crossPairFilter = null;
          renderDynamic();
        });
      }
      const clearTp = document.getElementById('sur-clear-topic');
      if (clearTp) {
        clearTp.addEventListener('click', () => {
          state.topic = 'ALL';
          renderDynamic();
        });
      }
    }
    if (showMap) {
      renderFlowMap(filtered);
      renderSemanticNetwork(filtered);
      const themeBtn = document.getElementById('btn-sur-map-theme');
      if (themeBtn) {
        themeBtn.addEventListener('click', () => {
          state.mapTheme = state.mapTheme === 'dark' ? 'light' : 'dark';
          themeBtn.textContent = `Tema: ${state.mapTheme === 'dark' ? 'Gelap' : 'Terang'}`;
          applySurBasemap();
        });
      }
    }

    body.querySelectorAll('.sur-audit-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.selectedLetterId = btn.dataset.lid;
        renderDynamic();
        const sheet = document.getElementById('sur-reading-sheet');
        if (sheet) sheet.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      });
    });

    body.querySelectorAll('.sur-wnt-hit').forEach((btn) => {
      btn.addEventListener('click', () => {
        const lid = btn.dataset.lid;
        const cur = state.inlineGlossByLetter[lid];
        if (cur && cur.term === btn.dataset.term) {
          delete state.inlineGlossByLetter[lid];
        } else {
          state.inlineGlossByLetter[lid] = {
            term: btn.dataset.term,
            form: btn.dataset.form,
            def: btn.dataset.def,
          };
        }
        renderDynamic();
      });
    });

    const gInp = document.getElementById('sur-glossary-search');
    if (gInp) {
      gInp.addEventListener('input', () => {
        state.glossaryQuery = gInp.value;
        renderDynamic();
      });
    }
  };

  configureNav();
  Promise.all([
    fetch('./data/surat_data.json?v=20261226j', { cache: 'no-store', credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)),
    fetch('./api/config', { credentials: 'same-origin' })
      .then((r) => (r.ok ? r.json() : fetch('../enclosure/api/config', { credentials: 'same-origin' }).then((x) => (x.ok ? x.json() : {}))))
      .catch(() => ({})),
  ])
    .then(([surData, cfg]) => {
      state.data = surData;
      state.cartoKey = (cfg && cfg.carto_basemap_key) || '';
      if (!surData) {
        document.getElementById('sur-root').innerHTML = `<div class="etn-banner"><p>Gagal memuat <code>surat_data.json</code>.</p></div>`;
        return;
      }
      buildShellOnce();
      renderDynamic();
    })
    .catch((err) => {
      document.getElementById('sur-root').innerHTML = `<div class="etn-banner"><p>Gagal memuat korpus surat: ${esc(err.message)}</p></div>`;
    });
})();
