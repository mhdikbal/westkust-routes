// Peta Sumatera 3D Asli berbasis MapLibre GL JS (Putar 360°, Gunung 3D DEM Bukit Barisan, & Jembatan Wilayah).
// Mendukung API key dari /api/config (`carto_basemap_key` & opsional `maptiler_api_key`), plus AWS Terrarium DEM gratis
// untuk elevasi 3D Bukit Barisan tanpa API key. Klik wilayah -> memunculkan Floating Ranji Popover di atas peta!

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

async function resolveMapConfig() {
  const out = { cartoKey: '', maptilerKey: '' };
  for (const cfgUrl of ['./api/config', '/api/config', '/atlas/riset/graf/api/config', '/atlas/riset/etnografi/api/config']) {
    try {
      const resp = await fetch(cfgUrl, { cache: 'no-store' });
      if (!resp.ok) continue;
      const cfg = await resp.json();
      if (cfg?.carto_basemap_key && !out.cartoKey) out.cartoKey = String(cfg.carto_basemap_key).trim();
      if (cfg?.maptiler_api_key && !out.maptilerKey) out.maptilerKey = String(cfg.maptiler_api_key).trim();
      if (out.cartoKey || out.maptilerKey) break;
    } catch (_) { /* lanjut */ }
  }
  return out;
}

function makeGeoArc(lonA, latA, lonB, latB, bendSign = 1, steps = 34) {
  const mx = (lonA + lonB) / 2;
  const my = (latA + latB) / 2;
  const dx = lonB - lonA;
  const dy = latB - latA;
  const dist = Math.hypot(dx, dy) || 0.1;
  const offset = Math.min(0.85, dist * 0.24) * bendSign;
  const cx = mx - (dy / dist) * offset;
  const cy = my + (dx / dist) * offset;
  const coords = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const mt = 1 - t;
    coords.push([
      mt * mt * lonA + 2 * mt * t * cx + t * t * lonB,
      mt * mt * latA + 2 * mt * t * cy + t * t * latB,
    ]);
  }
  return { coords, mid: [coords[Math.floor(steps / 2)][0], coords[Math.floor(steps / 2)][1]] };
}

function makeRasterStyle(basemapId, isDark, keys, terrainOn) {
  const qCarto = keys.cartoKey ? `?key=${encodeURIComponent(keys.cartoKey)}` : '';
  const sources = {
    voyager: {
      tiles: isDark
        ? [`https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png${qCarto}`, `https://b.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png${qCarto}`]
        : [`https://a.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}@2x.png${qCarto}`, `https://b.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}@2x.png${qCarto}`],
      attribution: '© OpenStreetMap · © CARTO',
    },
    relief: {
      tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Shaded_Relief/MapServer/tile/{z}/{y}/{x}'],
      attribution: '© Esri World Shaded Relief',
    },
    osm: {
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
      attribution: '© OpenStreetMap contributors',
    },
  };
  const cfg = sources[basemapId] || sources.osm;
  const style = {
    version: 8,
    sources: {
      basemap: {
        type: 'raster',
        tiles: cfg.tiles,
        tileSize: 256,
        attribution: cfg.attribution,
      },
    },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': isDark ? '#0b1929' : '#d6e7f2' } },
      { id: 'basemap-layer', type: 'raster', source: 'basemap', minzoom: 0, maxzoom: 19 },
    ],
  };

  if (terrainOn) {
    if (keys.maptilerKey) {
      style.sources['terrain-dem'] = {
        type: 'raster-dem',
        url: `https://api.maptiler.com/tiles/terrain-rgb-v2/tiles.json?key=${encodeURIComponent(keys.maptilerKey)}`,
        tileSize: 256,
      };
      style.terrain = { source: 'terrain-dem', exaggeration: 2.5 };
    } else {
      // AWS Terrarium DEM publik (bebas API key!) untuk elevasi Bukit Barisan 3D nyata
      style.sources['terrain-dem'] = {
        type: 'raster-dem',
        tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
        encoding: 'terrarium',
        tileSize: 256,
        maxzoom: 14,
      };
      style.terrain = { source: 'terrain-dem', exaggeration: 3.2 };
    }
  }
  return style;
}

export function createSumatraMapLibre3D(hostEl, data, mathPack, callbacks) {
  const ml = window.maplibregl;
  if (!ml || !hostEl) return null;

  const smap = mathPack?.sumatra_map;
  if (!smap) return null;

  const regions = smap.regions || [];
  const bridges = smap.bridges || [];
  const tamboLayer = mathPack?.tambo_adat_layer || null;
  const tamboInsts = tamboLayer?.institutions || [];
  const tamboLinks = tamboLayer?.doctrine_links || [];
  const tamboLinkById = new Map(tamboLinks.map((x) => [x.id, x]));
  const regionById = new Map(regions.map((r) => [r.id, r]));
  const bridgeById = new Map(bridges.map((b) => [b.id, b]));

  const keys = { cartoKey: '', maptilerKey: '' };
  const isLocalHost = ['127.0.0.1', 'localhost'].includes(window.location.hostname);
  let activeBasemap = isLocalHost ? 'osm' : 'voyager';
  let terrainOn = true;
  let showBridges = true;
  let showChainBridges = false;
  let showTamboLayer = false;
  let selectedRegionId = null;
  let highlightedBridgeId = null;
  let fallbackTriggered = false;
  let orbiting = false;
  let orbitRaf = 0;
  let lastOrbitTs = 0;
  const tamboMarkers = [];

  hostEl.innerHTML = `
    <div class="ml-canvas" id="ml-map-canvas"></div>
    <div class="ml-hud">
      <div class="ml-hud-title">
        <strong>Peta Asli Sumatera 3D</strong>
        <span id="ml-basemap-status">Memuat peta… · klik pin wilayah untuk membuka Ranji melayang</span>
      </div>
      <div class="ml-hud-actions">
        <div class="ml-rot-group" role="group" aria-label="Putar 360 derajat">
          <button type="button" class="mc-btn" id="btn-ml-rot-left" title="Putar kiri 45°">⟲</button>
          <button type="button" class="mc-btn ml-compass-btn" id="btn-ml-compass" title="Kompas Utara · klik untuk reset arah 0°"><span id="ml-compass-arrow">▲</span> U</button>
          <button type="button" class="mc-btn" id="btn-ml-rot-right" title="Putar kanan 45°">⟳</button>
          <button type="button" class="mc-btn" id="btn-ml-orbit" aria-pressed="false" title="Putar 360° otomatis mengelilingi Sumatera Barat">▶ 360°</button>
        </div>
        <button type="button" class="mc-btn active" id="btn-ml-terrain" aria-pressed="true" title="Aktifkan/matikan elevasi Gunung 3D Bukit Barisan (DEM)">Gunung 3D</button>
        <button type="button" class="mc-btn" id="btn-ml-tilt" title="Ubah kemiringan 3D / 2D">3D (54°)</button>
        <span class="mc-sep" aria-hidden="true"></span>
        <button type="button" class="mc-btn" data-ml-base="voyager">CARTO</button>
        <button type="button" class="mc-btn" data-ml-base="relief">Relief</button>
        <button type="button" class="mc-btn" data-ml-base="osm">OSM</button>
      </div>
    </div>
    <div class="ml-gesture-hint">Seret kiri: geser · Klik kanan / Ctrl+seret: <b>putar 360° &amp; miringkan</b> · Gulir: zoom · Klik pin wilayah: buka Ranji</div>
  `;

  const canvasEl = hostEl.querySelector('#ml-map-canvas');
  const statusEl = hostEl.querySelector('#ml-basemap-status');
  const compassArrow = hostEl.querySelector('#ml-compass-arrow');
  const orbitBtn = hostEl.querySelector('#btn-ml-orbit');
  const terrainBtn = hostEl.querySelector('#btn-ml-terrain');
  const tiltBtn = hostEl.querySelector('#btn-ml-tilt');
  const isDark = () => document.documentElement.dataset.theme === 'dark';

  const updateHudButtons = () => {
    hostEl.querySelectorAll('[data-ml-base]').forEach((x) => x.classList.toggle('active', x.dataset.mlBase === activeBasemap));
    if (terrainBtn) {
      terrainBtn.classList.toggle('active', terrainOn);
      terrainBtn.setAttribute('aria-pressed', String(terrainOn));
    }
    if (!statusEl) return;
    const baseTxt = activeBasemap === 'voyager'
      ? (keys.cartoKey ? 'CARTO (API Key)' : 'CARTO Publik')
      : activeBasemap === 'relief'
        ? 'Esri Relief'
        : 'OpenStreetMap';
    const demTxt = terrainOn ? ' · Gunung 3D aktif' : '';
    statusEl.textContent = `${baseTxt}${demTxt} · klik pin wilayah untuk membuka Ranji melayang`;
  };

  const map = new ml.Map({
    container: canvasEl,
    style: makeRasterStyle(activeBasemap, isDark(), keys, terrainOn),
    center: [100.38, -0.82],
    zoom: 6.55,
    pitch: 54,
    bearing: -16,
    minZoom: 4.5,
    maxZoom: 13.5,
    maxPitch: 70,
    dragRotate: true,
    touchPitch: true,
    antialias: true,
  });

  if (ml.NavigationControl) {
    map.addControl(new ml.NavigationControl({ visualizePitch: true, showCompass: true, showZoom: false }), 'bottom-right');
  }

  const stopOrbit = () => {
    if (!orbiting) return;
    orbiting = false;
    if (orbitRaf) { cancelAnimationFrame(orbitRaf); orbitRaf = 0; }
    if (orbitBtn) {
      orbitBtn.classList.remove('active');
      orbitBtn.setAttribute('aria-pressed', 'false');
      orbitBtn.textContent = '▶ 360°';
    }
  };

  const startOrbit = () => {
    if (orbiting) { stopOrbit(); return; }
    orbiting = true;
    lastOrbitTs = performance.now();
    if (map.getPitch() < 35) map.easeTo({ pitch: 54, duration: 400 });
    if (orbitBtn) {
      orbitBtn.classList.add('active');
      orbitBtn.setAttribute('aria-pressed', 'true');
      orbitBtn.textContent = '■ Henti';
    }
    const step = (ts) => {
      if (!orbiting) return;
      const dt = Math.min(0.1, (ts - lastOrbitTs) / 1000);
      lastOrbitTs = ts;
      map.setBearing((map.getBearing() + dt * 11) % 360);
      orbitRaf = requestAnimationFrame(step);
    };
    orbitRaf = requestAnimationFrame(step);
  };

  // Hentikan orbit otomatis begitu pengguna menyentuh peta
  map.on('mousedown', stopOrbit);
  map.on('touchstart', stopOrbit);
  map.on('wheel', stopOrbit);

  const syncCompass = () => {
    if (compassArrow) compassArrow.style.transform = `rotate(${(-map.getBearing()).toFixed(1)}deg)`;
    if (tiltBtn) {
      const p = Math.round(map.getPitch());
      tiltBtn.textContent = p > 12 ? `3D (${p}°)` : '2D (0°)';
    }
  };
  map.on('rotate', syncCompass);
  map.on('pitch', syncCompass);

  const markers = [];
  const bridgeMarkers = [];

  function buildGeoSources() {
    const kinFeatures = [];
    const mobFeatures = [];
    const chainFeatures = [];
    const focusFeatures = [];
    const midpoints = [];

    bridges.forEach((b, idx) => {
      const ra = regionById.get(b.from_region);
      const rb = regionById.get(b.to_region);
      if (!ra || !rb) return;
      const isFocusedBridge = highlightedBridgeId === b.id;
      const matchesSel = !selectedRegionId || b.from_region === selectedRegionId || b.to_region === selectedRegionId || isFocusedBridge;
      if (!matchesSel) return;

      const bend = (idx % 2 === 0 ? 1 : -1) * (b.kin_count > 0 ? 1.0 : 0.72);
      const { coords, mid } = makeGeoArc(ra.lon, ra.lat, rb.lon, rb.lat, bend);
      const feat = {
        type: 'Feature',
        properties: {
          id: b.id,
          from: ra.short,
          to: rb.short,
          kin_count: b.kin_count,
          mobility_count: b.mobility_count,
          chain_count: b.chain_count,
          width: Math.min(6, 2.2 + b.kin_count * 0.7),
        },
        geometry: { type: 'LineString', coordinates: coords },
      };

      if (isFocusedBridge) {
        focusFeatures.push(feat);
        midpoints.push({ b, ra, rb, mid, isKin: b.kin_count > 0, isHighlighted: true });
      } else if (b.kin_count > 0 && showBridges) {
        kinFeatures.push(feat);
        midpoints.push({ b, ra, rb, mid, isKin: true, isHighlighted: false });
      } else if (b.mobility_count > 0 && showBridges) {
        mobFeatures.push(feat);
        if (selectedRegionId) midpoints.push({ b, ra, rb, mid, isKin: false, isHighlighted: false });
      } else if (b.chain_count > 0 && showChainBridges) {
        chainFeatures.push(feat);
      }
    });

    return {
      kin: { type: 'FeatureCollection', features: kinFeatures },
      mob: { type: 'FeatureCollection', features: mobFeatures },
      chain: { type: 'FeatureCollection', features: chainFeatures },
      focus: { type: 'FeatureCollection', features: focusFeatures },
      midpoints,
    };
  }

  function clearBridgeBadges() {
    while (bridgeMarkers.length) bridgeMarkers.pop().remove();
  }
  function clearTamboMarkers() {
    while (tamboMarkers.length) tamboMarkers.pop().remove();
  }

  function buildTamboArcsGeoJson() {
    if (!showTamboLayer) return { type: 'FeatureCollection', features: [] };
    const feats = [];
    tamboLinks.forEach((lk, idx) => {
      const ra = regionById.get(lk.from_region);
      const rb = regionById.get(lk.to_region);
      if (!ra || !rb) return;
      const { coords } = makeGeoArc(ra.lon, ra.lat, rb.lon, rb.lat, idx % 2 === 0 ? 1.35 : -1.35);
      feats.push({
        type: 'Feature',
        properties: { id: lk.id, label: lk.label, disputed: lk.status_badge === 'DISENGKETAKAN' ? 1 : 0 },
        geometry: { type: 'LineString', coordinates: coords },
      });
    });
    return { type: 'FeatureCollection', features: feats };
  }

  function syncLayersAndMarkers() {
    if (!map.isStyleLoaded()) return;
    const gs = buildGeoSources();

    const ensureSourceAndLayer = (srcId, layerId, geojson, paint) => {
      if (map.getSource(srcId)) {
        map.getSource(srcId).setData(geojson);
      } else {
        map.addSource(srcId, { type: 'geojson', data: geojson });
        map.addLayer({
          id: layerId,
          type: 'line',
          source: srcId,
          layout: { 'line-cap': 'round', 'line-join': 'round' },
          paint,
        });
        map.on('click', layerId, (ev) => {
          const id = ev.features?.[0]?.properties?.id;
          if (id) {
            highlightedBridgeId = id;
            syncLayersAndMarkers();
            callbacks.onSelectBridge?.(bridgeById.get(id));
          }
        });
        map.on('mouseenter', layerId, () => { map.getCanvas().style.cursor = 'pointer'; });
        map.on('mouseleave', layerId, () => { map.getCanvas().style.cursor = ''; });
      }
    };

    ensureSourceAndLayer('src-chain', 'lyr-chain', gs.chain, {
      'line-color': '#0284c7',
      'line-width': 1.8,
      'line-opacity': 0.42,
    });
    ensureSourceAndLayer('src-mob', 'lyr-mob', gs.mob, {
      'line-color': '#d97706',
      'line-width': 2.5,
      'line-dasharray': [2.2, 1.8],
      'line-opacity': 0.84,
    });
    ensureSourceAndLayer('src-kin', 'lyr-kin', gs.kin, {
      'line-color': '#db2777',
      'line-width': ['get', 'width'],
      'line-opacity': 0.9,
    });
    ensureSourceAndLayer('src-focus-bridge', 'lyr-focus-bridge', gs.focus, {
      'line-color': '#e11d48',
      'line-width': 6.5,
      'line-opacity': 1.0,
    });

    // Lapisan Pembanding Tambo / Adat (ungu putus-putus, hanya tampil jika diaktifkan pengguna)
    const tamboGeo = buildTamboArcsGeoJson();
    if (map.getSource('src-tambo-arcs')) {
      map.getSource('src-tambo-arcs').setData(tamboGeo);
    } else {
      map.addSource('src-tambo-arcs', { type: 'geojson', data: tamboGeo });
      map.addLayer({
        id: 'lyr-tambo-arcs',
        type: 'line',
        source: 'src-tambo-arcs',
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: {
          'line-color': '#7e22ce',
          'line-width': 3.0,
          'line-dasharray': [1.5, 2.0],
          'line-opacity': 0.88,
        },
      });
      map.on('click', 'lyr-tambo-arcs', (ev) => {
        const id = ev.features?.[0]?.properties?.id;
        if (id && tamboLinkById.has(id)) callbacks.onSelectTamboLink?.(tamboLinkById.get(id));
      });
      map.on('mouseenter', 'lyr-tambo-arcs', () => { map.getCanvas().style.cursor = 'pointer'; });
      map.on('mouseleave', 'lyr-tambo-arcs', () => { map.getCanvas().style.cursor = ''; });
    }

    clearTamboMarkers();
    if (showTamboLayer) {
      for (const inst of tamboInsts) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'ml-tambo-pin ' + (inst.group === 'RAJO_TIGO_SELO' ? 'is-rajo' : 'is-bab');
        btn.innerHTML = `<span class="ml-tambo-dia">◆</span><span>${esc(inst.label)}</span>`;
        btn.title = `[Lapis Tambo / Adat] ${inst.role} · klik untuk perbandingan terhadap arsip VOC`;
        btn.addEventListener('click', (ev) => {
          ev.stopPropagation();
          callbacks.onSelectTamboInst?.(inst);
        });
        const mk = new ml.Marker({ element: btn, anchor: 'center' }).setLngLat([inst.lon, inst.lat]).addTo(map);
        tamboMarkers.push(mk);
      }
    }

    clearBridgeBadges();
    for (const mp of gs.midpoints) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ml-bridge-pill ' + (mp.isKin ? 'is-kin' : 'is-mob') + (mp.isHighlighted ? ' is-active' : '');
      const parts = [];
      if (mp.b.kin_count) parts.push(`${mp.b.kin_count} kerabat`);
      if (mp.b.mobility_count) parts.push(`${mp.b.mobility_count} kandidat`);
      if (!parts.length && mp.b.chain_count) parts.push(`${mp.b.chain_count} gelar sama`);
      btn.textContent = parts.join(' · ');
      btn.title = `${mp.ra.short} ↔ ${mp.rb.short}: klik untuk rincian & kutipan arsip`;
      btn.addEventListener('click', (ev) => {
        ev.stopPropagation();
        highlightedBridgeId = mp.b.id;
        syncLayersAndMarkers();
        callbacks.onSelectBridge?.(mp.b);
      });
      const mk = new ml.Marker({ element: btn, anchor: 'center' }).setLngLat(mp.mid).addTo(map);
      bridgeMarkers.push(mk);
    }

    for (const item of markers) {
      item.el.classList.toggle('active', item.reg.id === selectedRegionId);
    }
  }

  function mountRegionMarkers() {
    while (markers.length) markers.pop().mk.remove();
    for (const reg of regions) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ml-region-pin';
      btn.style.setProperty('--rc', reg.color);
      btn.innerHTML = `<span class="ml-pin-dot"></span><span class="ml-pin-name">${esc(reg.short)}</span><span class="ml-pin-cnt">${reg.n_holders}</span>`;
      btn.title = `${reg.label} (${reg.year_min}–${reg.year_max}) · klik untuk membuka Popover Ranji di atas peta`;
      btn.addEventListener('click', (ev) => {
        ev.stopPropagation();
        stopOrbit();
        selectedRegionId = reg.id;
        highlightedBridgeId = null;
        syncLayersAndMarkers();
        map.flyTo({ center: [reg.lon, reg.lat], zoom: 8.1, pitch: Math.max(46, map.getPitch()), duration: 600 });
        callbacks.onSelectRegion?.(reg);
      });
      const mk = new ml.Marker({ element: btn, anchor: 'center' }).setLngLat([reg.lon, reg.lat]).addTo(map);
      markers.push({ reg, el: btn, mk });
    }
  }

  map.on('click', () => {
    callbacks.onBackgroundClick?.();
  });

  resolveMapConfig().then((resolved) => {
    keys.cartoKey = resolved.cartoKey;
    keys.maptilerKey = resolved.maptilerKey;
    if (keys.cartoKey) activeBasemap = 'voyager';
    else if (isLocalHost) activeBasemap = 'osm';
    updateHudButtons();
    if (keys.cartoKey || keys.maptilerKey) {
      map.setStyle(makeRasterStyle(activeBasemap, isDark(), keys, terrainOn));
      map.once('styledata', () => syncLayersAndMarkers());
    }
  });

  map.on('error', (e) => {
    // Jika tile DEM gagal (mis. offline), matikan terrain secara halus tanpa merusak peta dasar
    const msg = String(e?.error?.message || '');
    if (terrainOn && /terrarium|terrain|elevation/i.test(msg)) {
      terrainOn = false;
      updateHudButtons();
      map.setStyle(makeRasterStyle(activeBasemap, isDark(), keys, false));
      map.once('styledata', () => syncLayersAndMarkers());
      return;
    }
    if (!fallbackTriggered && activeBasemap !== 'osm') {
      fallbackTriggered = true;
      activeBasemap = 'osm';
      updateHudButtons();
      map.setStyle(makeRasterStyle('osm', isDark(), { cartoKey: '', maptilerKey: '' }, terrainOn));
      map.once('styledata', () => syncLayersAndMarkers());
    }
  });

  map.on('load', () => {
    mountRegionMarkers();
    syncLayersAndMarkers();
    updateHudButtons();
    syncCompass();
    callbacks.onZoomChange?.(getZoomPct());
  });
  map.on('zoom', () => callbacks.onZoomChange?.(getZoomPct()));

  // Kontrol Putar 360°, Kompas, Gunung 3D, Kemiringan, & Basemap
  hostEl.querySelector('#btn-ml-rot-left')?.addEventListener('click', () => {
    stopOrbit();
    map.easeTo({ bearing: map.getBearing() - 45, duration: 420 });
  });
  hostEl.querySelector('#btn-ml-rot-right')?.addEventListener('click', () => {
    stopOrbit();
    map.easeTo({ bearing: map.getBearing() + 45, duration: 420 });
  });
  hostEl.querySelector('#btn-ml-compass')?.addEventListener('click', () => {
    stopOrbit();
    map.easeTo({ bearing: 0, duration: 420 });
  });
  orbitBtn?.addEventListener('click', startOrbit);
  terrainBtn?.addEventListener('click', () => {
    terrainOn = !terrainOn;
    updateHudButtons();
    map.setStyle(makeRasterStyle(activeBasemap, isDark(), keys, terrainOn));
    map.once('styledata', () => syncLayersAndMarkers());
  });
  tiltBtn?.addEventListener('click', () => {
    stopOrbit();
    const flat = map.getPitch() > 15;
    map.easeTo({ pitch: flat ? 0 : 54, bearing: flat ? 0 : -16, duration: 460 });
  });
  hostEl.querySelectorAll('[data-ml-base]').forEach((b) => {
    b.addEventListener('click', () => {
      activeBasemap = b.dataset.mlBase;
      fallbackTriggered = false;
      updateHudButtons();
      map.setStyle(makeRasterStyle(activeBasemap, isDark(), keys, terrainOn));
      map.once('styledata', () => syncLayersAndMarkers());
    });
  });

  function getZoomPct() {
    return Math.round((map.getZoom() / 6.55) * 100);
  }

  return {
    map,
    regions,
    bridges,
    regionById,
    bridgeById,
    resize: () => map.resize(),
    zoomIn: () => map.zoomIn({ duration: 240 }),
    zoomOut: () => map.zoomOut({ duration: 240 }),
    stopOrbit,
    fitAll: () => {
      stopOrbit();
      selectedRegionId = null;
      highlightedBridgeId = null;
      syncLayersAndMarkers();
      map.flyTo({ center: [100.38, -0.82], zoom: 6.55, pitch: 54, bearing: -16, duration: 550 });
    },
    setPreset: (name) => {
      stopOrbit();
      if (name === 'depan') map.flyTo({ center: [100.38, -0.82], zoom: 6.55, pitch: 54, bearing: -16, duration: 450 });
      else if (name === 'samping') map.flyTo({ center: [100.45, -1.05], zoom: 7.4, pitch: 64, bearing: -52, duration: 450 });
      else if (name === 'miring') map.flyTo({ center: [100.38, -0.82], zoom: 6.2, pitch: 0, bearing: 0, duration: 450 });
    },
    focusRegion: (rid) => {
      stopOrbit();
      if (!rid || rid === 'ALL') {
        selectedRegionId = null;
        highlightedBridgeId = null;
        syncLayersAndMarkers();
        map.flyTo({ center: [100.38, -0.82], zoom: 6.55, pitch: 54, bearing: -16, duration: 500 });
        return;
      }
      const reg = regionById.get(rid);
      if (!reg) return;
      selectedRegionId = rid;
      highlightedBridgeId = null;
      syncLayersAndMarkers();
      map.flyTo({ center: [reg.lon, reg.lat], zoom: 8.1, pitch: Math.max(46, map.getPitch()), duration: 600 });
    },
    highlightRegionPair: (regA, regB) => {
      stopOrbit();
      const b = bridges.find(
        (x) => (x.from_region === regA && x.to_region === regB) || (x.from_region === regB && x.to_region === regA),
      );
      selectedRegionId = regB;
      highlightedBridgeId = b ? b.id : null;
      syncLayersAndMarkers();
      const ra = regionById.get(regA);
      const rb = regionById.get(regB);
      if (ra && rb) {
        map.flyTo({ center: [(ra.lon + rb.lon) / 2, (ra.lat + rb.lat) / 2], zoom: 7.6, pitch: 54, duration: 650 });
      }
      return b || null;
    },
    setShowBridges: (on) => { showBridges = !!on; syncLayersAndMarkers(); },
    setShowChainBridges: (on) => { showChainBridges = !!on; syncLayersAndMarkers(); },
    setShowTamboLayer: (on) => { showTamboLayer = !!on; syncLayersAndMarkers(); },
    setTheme: () => {
      map.setStyle(makeRasterStyle(activeBasemap, isDark(), keys, terrainOn));
      map.once('styledata', () => syncLayersAndMarkers());
    },
    getZoomPct,
    destroy: () => {
      stopOrbit();
      clearBridgeBadges();
      clearTamboMarkers();
      while (markers.length) markers.pop().mk.remove();
      map.remove();
    },
  };
}
