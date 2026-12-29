// Modul Pohon Ranji 2D bergaya Geni.com (bertenaga Sugiyama + Dummy Bends + Shelf 16:9 dari math_pack.json)
// serta pembangun tekstur sprite avatar 3D (di-cache 7 peran agar hemat VRAM).
const escHtml = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export const GENI_ROLES = {
  FEMALE: { id: 'FEMALE', label: 'Bundo / Perempuan', color: '#db2777', tint: 'rgba(219,39,119,0.14)' },
  DAREK: { id: 'DAREK', label: 'Raja Darek / Keyser', color: '#7c3aed', tint: 'rgba(124,58,237,0.14)' },
  PANGLIMA: { id: 'PANGLIMA', label: 'Panglima', color: '#d97706', tint: 'rgba(217,119,6,0.15)' },
  REGENT: { id: 'REGENT', label: 'Regen VOC', color: '#2563eb', tint: 'rgba(37,99,235,0.14)' },
  PENGHULU: { id: 'PENGHULU', label: 'Penghulu / Mantri', color: '#15803d', tint: 'rgba(21,128,61,0.14)' },
  RANTAU_TIMUR: { id: 'RANTAU_TIMUR', label: 'Rantau Timur / Buangan', color: '#0d9488', tint: 'rgba(13,148,136,0.14)' },
  LAIN: { id: 'LAIN', label: 'Tokoh Pesisir', color: '#475569', tint: 'rgba(71,85,105,0.13)' },
};

export const GENI_ROLE_KEYS = Object.keys(GENI_ROLES);

export function classifyGeniRole(h) {
  const lbl = (h?.label || h?.source_form || '').toLowerCase();
  const pid = h?.place_id || '';
  const tid = h?.title_line_id || '';
  if (/parampoan|perempuan|djamilan|jamilan|dochter|moeder|vrouw|huijstrouw|huysvrouw|ratu|putri/.test(lbl)) return 'FEMALE';
  if (['PLACE:SIAK_KUANTAN', 'PLACE:MALAKA', 'PLACE:INDERAGIRI', 'PLACE:JAMBI', 'PLACE:BATAVIA', 'PLACE:LUAR'].includes(pid) || /patapahan/.test(lbl)) return 'RANTAU_TIMUR';
  if (['PLACE:PAGARUYUNG', 'PLACE:SURUASO', 'PLACE:LIMO_KAUM', 'PLACE:SUNGAI_TARAP', 'PLACE:MINANGKABAU', 'PLACE:BATIPUAH', 'PLACE:AGAM'].includes(pid)
    || ['TITLE:JANG_DE_PERTUAN', 'TITLE:KEYSER_MINANCABO', 'TITLE:CONINCK_MINANCABO'].includes(tid)) return 'DAREK';
  if (['TITLE:PANGLIMA_RADJA_PADANG', 'TITLE:PANGLIMA_TSIAYA_RADJA', 'TITLE:PANGLIMA_ACEH_PESISIR', 'TITLE:SIRY_NARA', 'TITLE:SIRI_NARA_PESISIR_UTARA'].includes(tid)
    || /panglima|siri\s*nara|sirij\s*narra|sri\s*nara/.test(lbl)) return 'PANGLIMA';
  if (tid === 'TITLE:REGENT' || /regent|hooft\s*regent|hoofd\s*regent/.test(lbl)) return 'REGENT';
  if (['TITLE:PENGHULU_PONGLOU', 'TITLE:MANTRI', 'TITLE:BENDAHARA'].includes(tid)
    || /ponglou|ponghoul|penghulu|panghoeloe|mantri|bandhara|bendahara/.test(lbl)) return 'PENGHULU';
  return 'LAIN';
}

export function cleanHolderName(s) {
  return String(s || '').replace(/\s*\[OCR:[^\]]+\]/g, '').trim();
}

// Ikon profil siluet SVG bergaya Geni.com per peran historis
export function geniAvatarSvg(roleId, size = 36) {
  const r = GENI_ROLES[roleId] || GENI_ROLES.LAIN;
  let badge = '';
  if (roleId === 'DAREK') {
    badge = '<path d="M12 10l3-4 3 3 3-3 3 4z" fill="currentColor"/>';
  } else if (roleId === 'PANGLIMA') {
    badge = '<path d="M11 10l7-3 7 3-2 2h-10z" fill="currentColor"/>';
  } else if (roleId === 'REGENT') {
    badge = '<rect x="13" y="6" width="10" height="4" rx="1.5" fill="currentColor"/>';
  } else if (roleId === 'PENGHULU') {
    badge = '<path d="M11 11c3-2 4-5 7-5s4 3 7 5l-2 1H13z" fill="currentColor"/>';
  } else if (roleId === 'RANTAU_TIMUR') {
    badge = '<path d="M12 9h12l-2 3H14z" fill="currentColor"/>';
  }
  const head = roleId === 'FEMALE'
    ? '<circle cx="18" cy="14.5" r="4.8" fill="currentColor"/><path d="M10.5 29c1-5.2 4-7.8 7.5-7.8s6.5 2.6 7.5 7.8z" fill="currentColor"/><path d="M13 13c0-3.5 10-3.5 10 0v3.5c-1.5-2-8.5-2-10 0z" fill="currentColor" opacity="0.55"/>'
    : '<circle cx="18" cy="15" r="4.6" fill="currentColor"/><path d="M9.5 29c1.1-5.2 4.2-7.5 8.5-7.5s7.4 2.3 8.5 7.5z" fill="currentColor"/>';
  return `<svg width="${size}" height="${size}" viewBox="0 0 36 36" aria-hidden="true" style="color:${r.color};background:${r.tint};border:1.5px solid ${r.color};border-radius:50%;flex-shrink:0">${badge}${head}</svg>`;
}

const spriteTexCache = new Map();
export function makeGeniSpriteTexture(THREE, roleId) {
  if (spriteTexCache.has(roleId)) return spriteTexCache.get(roleId);
  const r = GENI_ROLES[roleId] || GENI_ROLES.LAIN;
  const cv = document.createElement('canvas');
  cv.width = 256;
  cv.height = 256;
  const ctx = cv.getContext('2d');
  // Bayangan lembut + lingkaran dasar gading hangat
  ctx.save();
  ctx.shadowColor = 'rgba(15, 23, 42, 0.24)';
  ctx.shadowBlur = 14;
  ctx.shadowOffsetY = 4;
  ctx.beginPath();
  ctx.arc(128, 124, 102, 0, Math.PI * 2);
  const bgGrad = ctx.createRadialGradient(110, 96, 18, 128, 128, 106);
  bgGrad.addColorStop(0, '#ffffff');
  bgGrad.addColorStop(1, '#f4efe2');
  ctx.fillStyle = bgGrad;
  ctx.fill();
  ctx.restore();
  // Cincin warna peran halus
  ctx.beginPath();
  ctx.arc(128, 124, 98, 0, Math.PI * 2);
  ctx.lineWidth = 14;
  ctx.strokeStyle = r.color;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(128, 124, 88, 0, Math.PI * 2);
  ctx.lineWidth = 2;
  ctx.strokeStyle = 'rgba(255,255,255,0.75)';
  ctx.stroke();
  // Siluet kepala + bahu bergaya Geni yang lembut
  ctx.fillStyle = r.color;
  ctx.beginPath();
  ctx.arc(128, 100, 31, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(128, 184, 54, 40, 0, Math.PI, Math.PI * 2);
  ctx.fill();
  // Emblem atas halus
  if (roleId === 'DAREK') {
    ctx.beginPath();
    ctx.moveTo(92, 64); ctx.lineTo(108, 38); ctx.lineTo(128, 56); ctx.lineTo(148, 38); ctx.lineTo(164, 64);
    ctx.closePath(); ctx.fill();
  } else if (roleId === 'PANGLIMA') {
    ctx.beginPath();
    ctx.moveTo(88, 64); ctx.lineTo(128, 40); ctx.lineTo(168, 64);
    ctx.closePath(); ctx.fill();
  } else if (roleId === 'REGENT') {
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(92, 44, 72, 16, 8) : ctx.rect(92, 44, 72, 16);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(cv);
  if ('colorSpace' in tex && THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  spriteTexCache.set(roleId, tex);
  return tex;
}

const LANE_DEFS = [
  { key: 'DAREK', title: 'Raja Darek & Pagaruyung', roles: new Set(['DAREK']) },
  { key: 'PANGLIMA', title: 'Panglima Pesisir', roles: new Set(['PANGLIMA']) },
  { key: 'REGENT', title: 'Regen / Hoofdregent VOC', roles: new Set(['REGENT']) },
  { key: 'PENGHULU', title: 'Dewan Penghulu & Bandhara', roles: new Set(['PENGHULU']) },
  { key: 'OTHER', title: 'Kerabat, Perempuan & Rantau', roles: new Set(['FEMALE', 'RANTAU_TIMUR', 'LAIN']) },
];

const GENI_PLACE_TABS = [
  { id: 'PLACE:PADANG', label: 'Padang', mathKey: 'PLACE:PADANG' },
  { id: 'KIN_ONLY', label: 'Hutan Kerabat (KIN)', mathKey: 'KIN' },
  { id: 'PLACE:SILLIDA', label: 'Salido', mathKey: 'PLACE:SILLIDA' },
  { id: 'PLACE:PAINAN', label: 'Painan', mathKey: 'PLACE:PAINAN' },
  { id: 'PLACE:INDRAPURA', label: 'Indrapura', mathKey: 'PLACE:INDRAPURA' },
  { id: 'ZONE:PASISIA_UTARA', label: 'Utara · Pariaman–Barus', mathKey: 'ZONE:PASISIA_UTARA' },
  { id: 'ZONE:DAREK', label: 'Darek · Pagaruyung–Limo Kaum', mathKey: 'ZONE:DAREK' },
  { id: 'PLACE:SUNGAI_PAGU', label: 'Sungai Pagu', mathKey: null },
  { id: 'PLACE:BANDAR_X', label: 'Banda X & Air Haji', mathKey: null },
  { id: 'PLACE:SIAK_KUANTAN', label: 'Rantau Timur · Patapahan', mathKey: 'PLACE:SIAK_KUANTAN' },
  { id: 'ALL_CONNECTED', label: 'Semua Terhubung', mathKey: 'ALL_CONNECTED' },
];

function polylineToSmoothPath(pts, ox, oy) {
  if (!pts || pts.length < 2) return '';
  if (pts.length === 2) {
    const [x1, y1] = pts[0];
    const [x2, y2] = pts[1];
    const my = (y1 + y2) / 2;
    return `M ${(x1 + ox).toFixed(1)} ${(y1 + oy).toFixed(1)} C ${(x1 + ox).toFixed(1)} ${(my + oy).toFixed(1)}, ${(x2 + ox).toFixed(1)} ${(my + oy).toFixed(1)}, ${(x2 + ox).toFixed(1)} ${(y2 + oy).toFixed(1)}`;
  }
  // Kurva mulus melewati titik belok dummy Sugiyama (Quadratic midpoints)
  let d = `M ${(pts[0][0] + ox).toFixed(1)} ${(pts[0][1] + oy).toFixed(1)}`;
  for (let i = 1; i < pts.length - 1; i++) {
    const cx = pts[i][0] + ox;
    const cy = pts[i][1] + oy;
    const nx = (pts[i][0] + pts[i + 1][0]) / 2 + ox;
    const ny = (pts[i][1] + pts[i + 1][1]) / 2 + oy;
    d += ` Q ${cx.toFixed(1)} ${cy.toFixed(1)}, ${nx.toFixed(1)} ${ny.toFixed(1)}`;
  }
  const last = pts[pts.length - 1];
  d += ` L ${(last[0] + ox).toFixed(1)} ${(last[1] + oy).toFixed(1)}`;
  return d;
}

export function createGeniTreeView(hostEl, data, cb, mathPack = null, opts = {}) {
  const embedded = !!opts.embedded;
  let activeTab = 'PLACE:PADANG';
  let activeRegionId = 'PADANG_PAUH';
  let activeEpFilter = 'ALL'; // 'ALL' | 'KORPUS_CETAK' | 'HTR_UNCHECKED' | 'TAMBO'
  const activeEdgeLayers = new Set(['kin', 'cand', 'chain', 'co']);
  let activeYear = null;
  let activeFocus = null;
  let zoom = 1.0;
  let panX = 24;
  let panY = 20;
  let dragging = false;
  let startX = 0;
  let startY = 0;
  let basePanX = 0;
  let basePanY = 0;
  let stageW = 1800;
  let stageH = 900;

  const hById = data.hById || new Map((data.holders || []).map((h) => [h.id, h]));
  const plById = data.plById || new Map((data.places || []).map((p) => [p.id, p]));
  const m3dMap = mathPack?.holders_math3d || {};
  const trees2d = mathPack?.trees_2d || {};
  const smap = mathPack?.sumatra_map || null;
  const tamboLayer = mathPack?.tambo_adat_layer || null;
  const regById = new Map((smap?.regions || []).map((r) => [r.id, r]));
  const holderRegMap = smap?.holders_map3d || {};
  const bridges = smap?.bridges || [];

  // Indeks tautan keluar lintas-wilayah per pemegang (untuk lencana "↗ Padang", "↗ Indrapura", dst.)
  const crossOutByHolder = new Map();
  const addCross = (fromId, toId, kind) => {
    const rFrom = holderRegMap[fromId]?.region_id;
    const rTo = holderRegMap[toId]?.region_id;
    if (!rFrom || !rTo || rFrom === rTo) return;
    if (!crossOutByHolder.has(fromId)) crossOutByHolder.set(fromId, []);
    const arr = crossOutByHolder.get(fromId);
    if (!arr.some((x) => x.toRegion === rTo && x.kind === kind)) {
      arr.push({ fromRegion: rFrom, toRegion: rTo, toHolder: toId, kind });
    }
  };
  for (const e of data.edges || []) {
    if (!['KIN', 'CANDIDATE_SAME_HOLDER', 'TITLE_CHAIN'].includes(e.type)) continue;
    addCross(e.from, e.to, e.type);
    addCross(e.to, e.from, e.type);
  }
  for (const m of mathPack?.entity_resolution?.tier3_cross_place_mobility || []) {
    addCross(m.holder_a, m.holder_b, 'MOBILITY');
    addCross(m.holder_b, m.holder_a, 'MOBILITY');
  }

  hostEl.innerHTML = embedded
    ? `
      <div class="geni-pop-head">
        <div class="geni-pop-title">
          <strong id="geni-pop-heading">Pohon Ranji Wilayah</strong>
          <span class="geni-summary" id="geni-summary"></span>
        </div>
        <div class="geni-pop-ctrls">
          <button type="button" class="mc-btn" id="geni-pop-zout" title="Perkecil">－</button>
          <span class="zoom-pct" id="geni-pop-zpct">100%</span>
          <button type="button" class="mc-btn" id="geni-pop-zin" title="Perbesar">＋</button>
          <button type="button" class="mc-btn" id="geni-pop-fit" title="Pas di jendela">⊡ Pas</button>
          <button type="button" class="mc-btn" id="geni-pop-full" title="Buka di layar penuh">⤢ Penuh</button>
          <button type="button" class="mc-btn geni-pop-close" id="geni-pop-close" title="Tutup popover (Esc)">✕</button>
        </div>
      </div>
      <div class="geni-cross-bar" id="geni-cross-bar" hidden></div>
      <div class="geni-ep-bar" id="geni-ep-bar" role="group" aria-label="Saring lapisan epistemik dan jenis tautan">
        <span class="gc-lbl">Sumber:</span>
        <button type="button" class="ep-fbtn active" data-ep-f="ALL">Semua</button>
        <button type="button" class="ep-fbtn" data-ep-f="KORPUS_CETAK"><span class="ep-dot is-cetak"></span>Arsip Cetak</button>
        <button type="button" class="ep-fbtn" data-ep-f="HTR_UNCHECKED"><span class="ep-dot is-htr"></span>HTR</button>
        <button type="button" class="ep-fbtn" data-ep-f="TAMBO"><span class="ep-dot is-tambo"></span>Tambo / Adat</button>
        <span class="mc-sep" aria-hidden="true"></span>
        <span class="gc-lbl">Tautan:</span>
        <button type="button" class="ep-fbtn active" data-edge-l="kin" title="Relasi kekerabatan / asal-usul dinyatakan sumber"><span class="el-sw is-kin"></span>Kerabat</button>
        <button type="button" class="ep-fbtn active" data-edge-l="cand" title="Jalur kandidat tokoh sama (Fellegi–Sunter / arsip, bukan penyatuan identitas)"><span class="el-sw is-cand"></span>Kandidat</button>
        <button type="button" class="ep-fbtn active" data-edge-l="chain" title="Urutan tahun garis gelar / seri kolektif (bukan silsilah)"><span class="el-sw is-chain"></span>Gelar</button>
        <button type="button" class="ep-fbtn active" data-edge-l="co" title="Hadir / disebut bersama dalam satu pasase naskah arsip (bukan kekerabatan)"><span class="el-sw is-co"></span>Satu Naskah</button>
      </div>
      <div class="geni-viewport" id="geni-viewport">
        <div class="geni-canvas" id="geni-canvas">
          <svg class="geni-svg" id="geni-svg"></svg>
          <div class="geni-lanes" id="geni-lanes"></div>
          <div class="geni-cards" id="geni-cards"></div>
        </div>
      </div>
    `
    : `
      <div class="geni-toolbar" role="region" aria-label="Pilih pohon wilayah Geni">
        <div class="geni-tabs" id="geni-place-tabs"></div>
        <div class="geni-summary" id="geni-summary"></div>
      </div>
      <div class="geni-cross-bar" id="geni-cross-bar" hidden></div>
      <div class="geni-ep-bar" id="geni-ep-bar" role="group" aria-label="Saring lapisan epistemik dan jenis tautan">
        <span class="gc-lbl">Sumber:</span>
        <button type="button" class="ep-fbtn active" data-ep-f="ALL">Semua</button>
        <button type="button" class="ep-fbtn" data-ep-f="KORPUS_CETAK"><span class="ep-dot is-cetak"></span>Arsip Cetak</button>
        <button type="button" class="ep-fbtn" data-ep-f="HTR_UNCHECKED"><span class="ep-dot is-htr"></span>HTR</button>
        <button type="button" class="ep-fbtn" data-ep-f="TAMBO"><span class="ep-dot is-tambo"></span>Tambo / Adat</button>
        <span class="mc-sep" aria-hidden="true"></span>
        <span class="gc-lbl">Tautan:</span>
        <button type="button" class="ep-fbtn active" data-edge-l="kin" title="Relasi kekerabatan / asal-usul dinyatakan sumber"><span class="el-sw is-kin"></span>Kerabat</button>
        <button type="button" class="ep-fbtn active" data-edge-l="cand" title="Jalur kandidat tokoh sama (Fellegi–Sunter / arsip, bukan penyatuan identitas)"><span class="el-sw is-cand"></span>Kandidat</button>
        <button type="button" class="ep-fbtn active" data-edge-l="chain" title="Urutan tahun garis gelar / seri kolektif (bukan silsilah)"><span class="el-sw is-chain"></span>Gelar</button>
        <button type="button" class="ep-fbtn active" data-edge-l="co" title="Hadir / disebut bersama dalam satu pasase naskah arsip (bukan kekerabatan)"><span class="el-sw is-co"></span>Satu Naskah</button>
      </div>
      <div class="geni-viewport" id="geni-viewport">
        <div class="geni-canvas" id="geni-canvas">
          <svg class="geni-svg" id="geni-svg"></svg>
          <div class="geni-lanes" id="geni-lanes"></div>
          <div class="geni-cards" id="geni-cards"></div>
        </div>
      </div>
    `;

  const tabsEl = hostEl.querySelector('#geni-place-tabs');
  const popHeadEl = hostEl.querySelector('#geni-pop-heading');
  const popZpctEl = hostEl.querySelector('#geni-pop-zpct');
  const crossBarEl = hostEl.querySelector('#geni-cross-bar');
  const sumEl = hostEl.querySelector('#geni-summary');
  const vpEl = hostEl.querySelector('#geni-viewport');
  const cvEl = hostEl.querySelector('#geni-canvas');
  const svgEl = hostEl.querySelector('#geni-svg');
  const lanesEl = hostEl.querySelector('#geni-lanes');
  const cardsEl = hostEl.querySelector('#geni-cards');

  hostEl.querySelector('#geni-pop-zin')?.addEventListener('click', () => setZoom(zoom * 1.22));
  hostEl.querySelector('#geni-pop-zout')?.addEventListener('click', () => setZoom(zoom * 0.82));
  hostEl.querySelector('#geni-pop-fit')?.addEventListener('click', () => fit());
  hostEl.querySelector('#geni-pop-full')?.addEventListener('click', () => cb.onExpandFull?.(activeRegionId, activeTab));
  hostEl.querySelector('#geni-pop-close')?.addEventListener('click', () => cb.onClose?.());

  const epBarEl = hostEl.querySelector('#geni-ep-bar');
  epBarEl?.querySelectorAll('[data-ep-f]').forEach((btn) => {
    btn.addEventListener('click', () => {
      activeEpFilter = btn.dataset.epF;
      epBarEl.querySelectorAll('[data-ep-f]').forEach((b) => b.classList.toggle('active', b === btn));
      renderGraph();
      fit();
    });
  });
  epBarEl?.querySelectorAll('[data-edge-l]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const k = btn.dataset.edgeL;
      if (activeEdgeLayers.has(k)) activeEdgeLayers.delete(k);
      else activeEdgeLayers.add(k);
      btn.classList.toggle('active', activeEdgeLayers.has(k));
      svgEl.querySelectorAll(`.geni-edge.${k}`).forEach((p) => { p.style.display = activeEdgeLayers.has(k) ? '' : 'none'; });
    });
  });

  const tabMeta = (tabId) => GENI_PLACE_TABS.find((t) => t.id === tabId) || GENI_PLACE_TABS[0];

  const holdersByTab = (tabId) => {
    const meta = tabMeta(tabId);
    if (meta.mathKey && trees2d[meta.mathKey]?.n_nodes > 0) {
      return Object.keys(trees2d[meta.mathKey].nodes)
        .map((id) => hById.get(id))
        .filter(Boolean);
    }
    const hs = data.holders || [];
    if (tabId === 'KIN_ONLY') {
      const kinIds = new Set();
      for (const e of data.edges || []) if (e.type === 'KIN') { kinIds.add(e.from); kinIds.add(e.to); }
      return hs.filter((h) => kinIds.has(h.id));
    }
    if (tabId === 'ZONE:PASISIA_UTARA') {
      return hs.filter((h) => plById.get(h.place_id)?.zone === 'PASISIA_UTARA');
    }
    if (tabId === 'ZONE:DAREK') {
      return hs.filter((h) => plById.get(h.place_id)?.zone === 'DAREK');
    }
    if (tabId === 'PLACE:BANDAR_X') {
      return hs.filter((h) => ['PLACE:BANDAR_X', 'PLACE:AIR_HAJI', 'PLACE:BATANGCAPAS'].includes(h.place_id));
    }
    if (tabId === 'PLACE:SIAK_KUANTAN') {
      const rt = regById.get('RANTAU_TIMUR');
      if (rt?.holder_ids?.length) return rt.holder_ids.map((id) => hById.get(id)).filter(Boolean);
      return hs.filter((h) => h.place_id === 'PLACE:SIAK_KUANTAN');
    }
    return hs.filter((h) => h.place_id === tabId);
  };

  const renderCrossRegionBar = () => {
    if (!crossBarEl || !activeRegionId || !regById.has(activeRegionId)) {
      if (crossBarEl) crossBarEl.hidden = true;
      return;
    }
    const curReg = regById.get(activeRegionId);
    if (popHeadEl && curReg) popHeadEl.textContent = `Pohon Ranji · ${curReg.label}`;
    const partnerBridges = bridges.filter(
      (b) => (b.from_region === activeRegionId || b.to_region === activeRegionId) && (b.kin_count + b.mobility_count + b.chain_count > 0),
    );
    if (!partnerBridges.length) {
      crossBarEl.hidden = true;
      return;
    }
    crossBarEl.hidden = false;
    crossBarEl.innerHTML = `<span class="gc-lbl">Tersambung ke wilayah lain:</span>` + partnerBridges.slice(0, 6).map((b) => {
      const otherId = b.from_region === activeRegionId ? b.to_region : b.from_region;
      const other = regById.get(otherId);
      const parts = [];
      if (b.kin_count) parts.push(`${b.kin_count} kerabat`);
      if (b.mobility_count) parts.push(`${b.mobility_count} kandidat`);
      if (!parts.length && b.chain_count) parts.push(`${b.chain_count} gelar sama`);
      const cls = b.kin_count > 0 ? 'is-kin' : b.mobility_count > 0 ? 'is-mob' : 'is-chain';
      return `<button type="button" class="gc-chip ${cls}" data-gc-target="${escHtml(otherId)}" data-gc-bridge="${escHtml(b.id)}" title="Sorot busur di peta &amp; buka keterhubungan dengan ${escHtml(other?.label || otherId)}">↔ ${escHtml(other?.short || otherId)} <small>(${parts.join(' · ')})</small></button>`;
    }).join('');
    crossBarEl.querySelectorAll('[data-gc-target]').forEach((btn) => {
      btn.addEventListener('click', () => {
        cb.onCrossRegionJump?.(activeRegionId, btn.dataset.gcTarget, null, btn.dataset.gcBridge);
      });
    });
  };

  const renderTabs = () => {
    renderCrossRegionBar();
    if (!tabsEl) return;
    const backBtn = cb.onBackToMap
      ? '<button type="button" class="geni-back-btn" id="btn-geni-back-map" title="Kembali ke Peta Asli Sumatera 3D">← Peta Sumatera 3D</button>'
      : '';
    tabsEl.innerHTML = backBtn + GENI_PLACE_TABS.map((t) => {
      const cnt = holdersByTab(t.id).length;
      const zeroX = t.mathKey && trees2d[t.mathKey] && trees2d[t.mathKey].edge_crossings === 0;
      return `<button type="button" class="geni-tab ${t.id === activeTab ? 'active' : ''}" data-geni-tab="${escHtml(t.id)}" title="${zeroX ? 'Tata letak Sugiyama 0 persilangan' : ''}">${escHtml(t.label)} <small>(${cnt})</small></button>`;
    }).join('');
    tabsEl.querySelector('#btn-geni-back-map')?.addEventListener('click', () => cb.onBackToMap?.());
    tabsEl.querySelectorAll('[data-geni-tab]').forEach((b) =>
      b.addEventListener('click', () => {
        activeTab = b.dataset.geniTab;
        const tabToReg = {
          'PLACE:PADANG': 'PADANG_PAUH', 'PLACE:SILLIDA': 'SALIDO_PAINAN', 'PLACE:PAINAN': 'SALIDO_PAINAN',
          'PLACE:INDRAPURA': 'INDRAPURA_SELATAN', 'ZONE:PASISIA_UTARA': 'PARIAMAN_TIKU', 'ZONE:DAREK': 'DAREK_INTI',
          'PLACE:SUNGAI_PAGU': 'SUNGAI_PAGU_KERINCI', 'PLACE:SIAK_KUANTAN': 'RANTAU_TIMUR',
        };
        activeRegionId = tabToReg[activeTab] || null;
        activeFocus = null;
        renderTabs();
        renderGraph();
        fit();
      }),
    );
  };

  const applyTransform = () => {
    cvEl.style.transform = `translate(${Math.round(panX)}px, ${Math.round(panY)}px) scale(${zoom.toFixed(3)})`;
    const pct = Math.round(zoom * 100);
    if (popZpctEl) popZpctEl.textContent = `${pct}%`;
    cb.onZoomChange?.(pct);
  };

  const fit = () => {
    const rw = Math.max(360, vpEl.clientWidth - 40);
    const rh = Math.max(260, vpEl.clientHeight - 40);
    const zx = rw / Math.max(480, stageW);
    const zy = rh / Math.max(320, stageH);
    zoom = Math.max(0.24, Math.min(1.05, Math.min(zx, zy)));
    panX = Math.max(16, (vpEl.clientWidth - stageW * zoom) / 2);
    panY = Math.max(14, (vpEl.clientHeight - stageH * zoom) / 2);
    applyTransform();
  };

  const setZoom = (newZ) => {
    const prev = zoom;
    zoom = Math.max(0.18, Math.min(2.2, newZ));
    const cx = vpEl.clientWidth / 2;
    const cy = vpEl.clientHeight / 2;
    panX = cx - ((cx - panX) / prev) * zoom;
    panY = cy - ((cy - panY) / prev) * zoom;
    applyTransform();
  };

  const renderCardHtml = (h, x, y, cardW, cardH, nKin, nOther) => {
    const roleId = classifyGeniRole(h);
    const role = GENI_ROLES[roleId];
    const yrText = h.period[0] === h.period[1] ? String(h.period[0]) : `${h.period[0]}–${h.period[1]}`;
    const isYr = activeYear !== null && h.period[0] <= activeYear && activeYear <= h.period[1];
    const isFoc = h.id === activeFocus;
    const clean = cleanHolderName(h.label);
    const short = clean.length > 44 ? clean.slice(0, 43) + '…' : clean;
    const m = m3dMap[h.id];
    const epSrc = m?.epistemic_source || 'KORPUS_CETAK';
    const epPill = epSrc === 'HTR_UNCHECKED'
      ? '<span class="ep-pill is-htr" title="Transkripsi mesin HTR Zenodo 11209325 (belum diverifikasi citra scan NA)">HTR</span>'
      : epSrc === 'LITERATUR'
        ? '<span class="ep-pill is-lit" title="Literatur historiografi / sekunder (Netscher / Westenenk)">Lit</span>'
        : '<span class="ep-pill is-cetak" title="Korpus arsip cetak terverifikasi (DR / GM / CD)">Cetak</span>';
    const trkTag = m?.track_id ? `<span class="geni-track-pill" title="Jalur tokoh kandidat Fellegi–Sunter (bukan penyatuan identitas)">${escHtml(m.track_id)}</span>` : '';
    const lodStar = m && m.lod_tier === 0 ? '<span class="geni-hub-dot" title="Landmark makro (PageRank / k-core tinggi)">★</span>' : '';
    const kinBadge = nKin ? `<span class="geni-kin-pill" title="Relasi kekerabatan dinyatakan sumber">${nKin} kerabat</span>` : '';
    const linkBadge = (!nKin && nOther) ? `<span class="geni-link-pill" title="Urutan tahun garis gelar atau kandidat pemegang sama (bukan silsilah)">${nOther} tautan</span>` : '';
    // Lencana lintas wilayah langsung (mis. "↗ Padang", "↗ Indrapura")
    const crossList = (crossOutByHolder.get(h.id) || []).slice(0, 2);
    const crossPills = crossList.map((cr) => {
      const targetReg = regById.get(cr.toRegion);
      const cls = cr.kind === 'KIN' ? 'is-kin' : cr.kind === 'MOBILITY' || cr.kind === 'CANDIDATE_SAME_HOLDER' ? 'is-mob' : 'is-chain';
      return `<button type="button" class="geni-cross-pill ${cls}" data-cross-from="${escHtml(cr.fromRegion)}" data-cross-to="${escHtml(cr.toRegion)}" data-cross-holder="${escHtml(cr.toHolder)}" title="Terhubung ke ${escHtml(targetReg?.label || cr.toRegion)} · klik untuk melompat &amp; sorot di peta">↗ ${escHtml(targetReg?.short || cr.toRegion)}</button>`;
    }).join('');
    return `<article class="geni-card ${isFoc ? 'selected' : ''} ${isYr ? 'in-year' : ''}" data-hid="${escHtml(h.id)}" style="left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;width:${cardW}px;min-height:${cardH}px;border-left-color:${role.color}">
      ${geniAvatarSvg(roleId, 34)}
      <div class="geni-card-meta">
        <div class="geni-card-name" title="${escHtml(clean)}">${lodStar}${escHtml(short)}</div>
        <div class="geni-card-sub">
          ${epPill}
          <span class="geni-badge" style="color:${role.color};background:${role.tint}">${escHtml(role.label)}</span>
          <span class="geni-yr">${escHtml(yrText)}</span>
          ${kinBadge}${linkBadge}${trkTag}${crossPills}
        </div>
      </div>
    </article>`;
  };

  const renderGraph = () => {
    const meta = tabMeta(activeTab);
    const curReg = activeRegionId ? regById.get(activeRegionId) : null;

    // Mode Pembanding Tambo / Adat (terpisah secara ketat dari korpus VOC!)
    if (activeEpFilter === 'TAMBO' && tamboLayer) {
      const insts = tamboLayer.institutions || [];
      const links = (tamboLayer.doctrine_links || []).filter(
        (l) => !activeRegionId || l.from_region === activeRegionId || l.to_region === activeRegionId || activeRegionId === 'DAREK_INTI',
      );
      const CARD_W = 320;
      const CARD_H = 148;
      const GAP_X = 18;
      const GAP_Y = 16;
      const COLS = 3;
      const PAD_X = 24;
      let yCur = 54;
      const itemsHtml = [];
      const lanesHtml = [
        `<div class="geni-shelf-head is-tambo" style="left:${PAD_X}px;top:14px;width:${COLS * (CARD_W + GAP_X) - GAP_X}px">◆ Lapis Pembanding Tambo / Adat — Rajo Tigo Selo &amp; Basa Ampek Balai (dipisah ketat dari arsip VOC)</div>`,
      ];
      insts.forEach((inst, idx) => {
        const col = idx % COLS;
        const row = Math.floor(idx / COLS);
        const x = PAD_X + col * (CARD_W + GAP_X);
        const y = yCur + row * (CARD_H + GAP_Y);
        const badge = inst.epistemic_layer === 'TAMBO_DAN_ARSIP'
          ? '<span class="ep-pill is-cetak">Tambo + Arsip VOC</span>'
          : '<span class="ep-pill is-tambo">Hanya Tambo / Adat</span>';
        itemsHtml.push(`<article class="tambo-card" data-tambo-inst="${escHtml(inst.id)}" style="left:${x}px;top:${y}px;width:${CARD_W}px;min-height:${CARD_H}px">
          <div class="tambo-card-head"><strong>◆ ${escHtml(inst.label)}</strong>${badge}</div>
          <div class="tambo-card-role">${escHtml(inst.role)}</div>
          <p class="tambo-card-note"><b>Tambo:</b> ${escHtml(inst.tambo_note)}</p>
          <p class="tambo-card-voc"><b>Uji VOC:</b> ${escHtml(inst.voc_contrast)}</p>
        </article>`);
      });
      yCur += Math.ceil(insts.length / COLS) * (CARD_H + GAP_Y) + 34;
      lanesHtml.push(
        `<div class="geni-shelf-head is-tambo" style="left:${PAD_X}px;top:${yCur - 30}px;width:${COLS * (CARD_W + GAP_X) - GAP_X}px">⇢ Doktrin Sapiah Balahan, Kuduang Karatan &amp; Rantau Pengaruh (${links.length} jalur)</div>`,
      );
      links.forEach((lk, idx) => {
        const col = idx % COLS;
        const row = Math.floor(idx / COLS);
        const x = PAD_X + col * (CARD_W + GAP_X);
        const y = yCur + row * (CARD_H + GAP_Y);
        const badgeCls = lk.status_badge === 'DISENGKETAKAN' ? 'is-htr' : 'is-tambo';
        itemsHtml.push(`<article class="tambo-card" data-tambo-link="${escHtml(lk.id)}" style="left:${x}px;top:${y}px;width:${CARD_W}px;min-height:${CARD_H}px">
          <div class="tambo-card-head"><strong>${escHtml(lk.label)}</strong><span class="ep-pill ${badgeCls}">${escHtml(lk.status_badge.replace(/_/g, ' '))}</span></div>
          <p class="tambo-card-note"><b>Tambo/Historiografi:</b> ${escHtml(lk.tambo_claim)}</p>
          <p class="tambo-card-voc"><b>Bukti VOC:</b> ${escHtml(lk.voc_evidence)}</p>
        </article>`);
      });
      const totH = yCur + Math.ceil(Math.max(1, links.length) / COLS) * (CARD_H + GAP_Y) + 40;
      stageW = PAD_X * 2 + COLS * (CARD_W + GAP_X);
      stageH = Math.max(420, totH);
      cvEl.style.width = `${stageW}px`;
      cvEl.style.height = `${stageH}px`;
      svgEl.setAttribute('width', String(stageW));
      svgEl.setAttribute('height', String(stageH));
      svgEl.innerHTML = '';
      lanesEl.innerHTML = lanesHtml.join('');
      cardsEl.innerHTML = itemsHtml.join('');
      sumEl.innerHTML = `<span class="ep-pill is-tambo">Lapis Pembanding Tambo / Adat</span> ${insts.length} lembaga · ${links.length} jalur doktrin (bukan atestasi VOC)`;
      cardsEl.querySelectorAll('[data-tambo-inst]').forEach((el) => el.addEventListener('click', () => {
        const it = insts.find((x) => x.id === el.dataset.tamboInst);
        if (it) cb.onSelectTamboInst?.(it);
      }));
      cardsEl.querySelectorAll('[data-tambo-link]').forEach((el) => el.addEventListener('click', () => {
        const lk = links.find((x) => x.id === el.dataset.tamboLink);
        if (lk) cb.onSelectTamboLink?.(lk);
      }));
      return;
    }

    const epPass = (h) => {
      if (activeEpFilter === 'ALL') return true;
      const src = m3dMap[h.id]?.epistemic_source || 'KORPUS_CETAK';
      return src === activeEpFilter;
    };

    const regSliceKey = activeRegionId ? `REGION:${activeRegionId}` : null;
    const mathSlice = activeEpFilter === 'ALL'
      ? ((regSliceKey && trees2d[regSliceKey]?.n_nodes > 0) ? trees2d[regSliceKey] : (meta.mathKey ? trees2d[meta.mathKey] : null))
      : null;
    const useSugiyama = !!(mathSlice && mathSlice.n_nodes > 0);

    let list = [];
    let edges = [];
    const kinDeg = new Map();
    const otherDeg = new Map();
    const countEdge = (e) => {
      const m = e.type === 'KIN' ? kinDeg : otherDeg;
      m.set(e.from, (m.get(e.from) || 0) + 1);
      m.set(e.to, (m.get(e.to) || 0) + 1);
    };

    if (useSugiyama) {
      const CARD_W = 224;
      const CARD_H = 74;
      const PAD_X = 34;
      const PAD_Y = 34;
      list = Object.keys(mathSlice.nodes).map((id) => hById.get(id)).filter(Boolean);
      const shownIds = new Set(list.map((h) => h.id));
      edges = mathSlice.edges || [];
      for (const e of edges) countEdge(e);

      // Tambahkan rak kronologis bebas-tumpukan di bawah pohon Sugiyama untuk tokoh wilayah aktif yang belum masuk pohon terhubung
      const extras = (embedded && curReg?.holder_ids?.length)
        ? curReg.holder_ids
          .filter((id) => !shownIds.has(id))
          .map((id) => hById.get(id))
          .filter((h) => h && epPass(h))
          .sort((a, b) => a.period[0] - b.period[0] || a.id.localeCompare(b.id))
        : [];

      const treeW = Math.max(700, Math.ceil(mathSlice.canvas_w + PAD_X * 2));
      const treeH = Math.max(360, Math.ceil(mathSlice.canvas_h + PAD_Y * 2));
      const COLS = Math.max(3, Math.floor((Math.max(treeW, 1180) - PAD_X * 2) / (CARD_W + 18)));
      const shelfTop = treeH + 34;
      const shelfRows = extras.length ? Math.ceil(extras.length / COLS) : 0;

      stageW = Math.max(treeW, extras.length ? PAD_X * 2 + COLS * (CARD_W + 18) : treeW);
      stageH = extras.length ? shelfTop + 34 + shelfRows * (CARD_H + 14) + 28 : treeH;
      cvEl.style.width = `${stageW}px`;
      cvEl.style.height = `${stageH}px`;
      svgEl.setAttribute('width', String(stageW));
      svgEl.setAttribute('height', String(stageH));
      svgEl.setAttribute('viewBox', `0 0 ${stageW} ${stageH}`);

      lanesEl.innerHTML = extras.length
        ? `<div class="geni-shelf-head" style="left:${PAD_X}px;top:${shelfTop - 4}px;width:${stageW - PAD_X * 2}px">Atestasi Wilayah ${escHtml(curReg.short)} Lainnya (${extras.length} tokoh — terurut kronologis, termasuk korpus cetak &amp; HTR berlabel)</div>`
        : '';

      const treeCards = list.map((h) => {
        const [cx, cy] = mathSlice.nodes[h.id];
        return renderCardHtml(h, cx + PAD_X, cy + PAD_Y, CARD_W, CARD_H, kinDeg.get(h.id) || 0, otherDeg.get(h.id) || 0);
      });
      const extraCards = extras.map((h, idx) => {
        const col = idx % COLS;
        const row = Math.floor(idx / COLS);
        const ex = PAD_X + col * (CARD_W + 18);
        const ey = shelfTop + 30 + row * (CARD_H + 14);
        return renderCardHtml(h, ex, ey, CARD_W, CARD_H, 0, 0);
      });
      cardsEl.innerHTML = treeCards.concat(extraCards).join('');

      const edgeLayerOf = (t) => {
        if (t === 'KIN') return 'kin';
        if (t === 'CANDIDATE_SAME_HOLDER' || t === 'FS_TRACK') return 'cand';
        if (t === 'TITLE_CHAIN' || t === 'COL_SERIES') return 'chain';
        return 'co';
      };
      const edgeTipOf = (e) => {
        if (e.type === 'KIN') return `Kerabat / asal-usul dinyatakan sumber (${e.rel || 'VOC'})`;
        if (e.type === 'FS_TRACK') return `Jalur kandidat tokoh sama ${e.rel || ''} (Fellegi–Sunter, bukan penyatuan identitas)`;
        if (e.type === 'CANDIDATE_SAME_HOLDER') return 'Kandidat pemegang sama (bukan penyatuan identitas)';
        if (e.type === 'COL_SERIES') return `Seri kolektif lintas tahun ${e.rel || ''} (bukan satu individu)`;
        if (e.type === 'TITLE_CHAIN') return 'Urutan tahun garis gelar (bukan suksesi)';
        if (e.type === 'ALIAS') return 'Alias pada satu waktu';
        return `Satu pasase/naskah arsip (${e.rel || 'ko-atestasi'}, bukan kekerabatan)`;
      };

      const ox = PAD_X + CARD_W / 2;
      const oy = PAD_Y + CARD_H / 2;
      svgEl.innerHTML = edges.map((e) => {
        const dPath = polylineToSmoothPath(e.pts, ox, oy);
        if (!dPath) return '';
        const cls = edgeLayerOf(e.type);
        const disp = activeEdgeLayers.has(cls) ? '' : ' style="display:none"';
        return `<path class="geni-edge ${cls}" data-from="${escHtml(e.from)}" data-to="${escHtml(e.to)}" d="${dPath}"${disp}><title>${escHtml(edgeTipOf(e))}</title></path>`;
      }).join('');

      const cntKin = edges.filter((e) => edgeLayerOf(e.type) === 'kin').length;
      const cntCand = edges.filter((e) => edgeLayerOf(e.type) === 'cand').length;
      const cntChain = edges.filter((e) => edgeLayerOf(e.type) === 'chain').length;
      const cntCo = edges.filter((e) => edgeLayerOf(e.type) === 'co').length;
      const totShown = list.length + extras.length;
      sumEl.innerHTML = `<span class="math-pill">Sugiyama 4-Lapis</span> <b>${list.length} bertaut</b>${extras.length ? ` (+${extras.length} lain = ${totShown})` : ''} · <span style="color:#be185d">${cntKin} kerabat</span> · <span style="color:#b45309">${cntCand} kandidat</span> · <span style="color:#0369a1">${cntChain} gelar</span> · <span style="color:#0f766e">${cntCo} satu naskah</span> · <b>0 tumpukan</b>`;
    } else {
      const baseList = (embedded && curReg?.holder_ids?.length)
        ? curReg.holder_ids.map((id) => hById.get(id)).filter(Boolean)
        : holdersByTab(activeTab);
      list = baseList.filter(epPass).slice().sort((a, b) => a.period[0] - b.period[0] || a.id.localeCompare(b.id));
      const activeSet = new Set(list.map((h) => h.id));
      edges = (data.edges || []).filter((e) => activeSet.has(e.from) && activeSet.has(e.to) && ['KIN', 'TITLE_CHAIN', 'CANDIDATE_SAME_HOLDER'].includes(e.type));
      for (const e of edges) countEdge(e);

      const populatedLanes = LANE_DEFS.map((ln) => ({
        ...ln,
        items: list.filter((h) => ln.roles.has(classifyGeniRole(h))),
      })).filter((ln) => ln.items.length > 0);

      const CARD_W = 244;
      const CARD_H = 78;
      const COL_GAP = 40;
      const ROW_GAP = 20;
      const PAD_X = 24;
      const LANE_HEAD_H = 44;

      const positions = new Map();
      let maxRows = 1;
      populatedLanes.forEach((ln, colIdx) => {
        const x = PAD_X + colIdx * (CARD_W + COL_GAP);
        ln.items.forEach((h, rowIdx) => {
          const y = LANE_HEAD_H + rowIdx * (CARD_H + ROW_GAP);
          positions.set(h.id, { x, y, cx: x + CARD_W / 2, cy: y + CARD_H / 2 });
        });
        maxRows = Math.max(maxRows, ln.items.length);
      });

      stageW = Math.max(680, PAD_X * 2 + populatedLanes.length * CARD_W + Math.max(0, populatedLanes.length - 1) * COL_GAP);
      stageH = LANE_HEAD_H + maxRows * (CARD_H + ROW_GAP) + 32;
      cvEl.style.width = `${stageW}px`;
      cvEl.style.height = `${stageH}px`;
      svgEl.setAttribute('width', String(stageW));
      svgEl.setAttribute('height', String(stageH));
      svgEl.setAttribute('viewBox', `0 0 ${stageW} ${stageH}`);

      lanesEl.innerHTML = populatedLanes.map((ln, colIdx) => {
        const x = PAD_X + colIdx * (CARD_W + COL_GAP);
        return `<div class="geni-lane-col" style="left:${x}px;width:${CARD_W}px;height:${stageH - 12}px">
          <div class="geni-lane-head">${escHtml(ln.title)} <span>(${ln.items.length})</span></div>
        </div>`;
      }).join('');

      cardsEl.innerHTML = list.map((h) => {
        const pos = positions.get(h.id);
        return renderCardHtml(h, pos.x, pos.y, CARD_W, CARD_H, kinDeg.get(h.id) || 0, otherDeg.get(h.id) || 0);
      }).join('');

      svgEl.innerHTML = edges.map((e) => {
        const a = positions.get(e.from);
        const b = positions.get(e.to);
        if (!a || !b) return '';
        const sameCol = Math.abs(a.x - b.x) < 10;
        const dPath = sameCol
          ? `M ${a.x + CARD_W} ${a.cy} C ${a.x + CARD_W + 26} ${a.cy}, ${b.x + CARD_W + 26} ${b.cy}, ${b.x + CARD_W} ${b.cy}`
          : `M ${a.cx} ${a.cy} C ${(a.cx + b.cx) / 2} ${a.cy}, ${(a.cx + b.cx) / 2} ${b.cy}, ${b.cx} ${b.cy}`;
        const cls = e.type === 'KIN' ? 'kin' : e.type === 'TITLE_CHAIN' ? 'chain' : 'cand';
        return `<path class="geni-edge ${cls}" data-from="${escHtml(e.from)}" data-to="${escHtml(e.to)}" d="${dPath}"></path>`;
      }).join('');

      const nKin = edges.filter((e) => e.type === 'KIN').length;
      sumEl.textContent = `${list.length} tokoh · ${nKin} relasi kerabat · geser & gulir untuk zoom`;
    }

    const setHighlight = (hid) => {
      const neigh = new Set(hid ? [hid] : []);
      if (hid) {
        for (const e of edges) {
          if (e.from === hid) neigh.add(e.to);
          if (e.to === hid) neigh.add(e.from);
        }
      }
      cardsEl.querySelectorAll('.geni-card').forEach((c) => {
        c.classList.toggle('dimmed', !!hid && !neigh.has(c.dataset.hid));
        c.classList.toggle('selected', !!hid && c.dataset.hid === hid);
      });
      svgEl.querySelectorAll('.geni-edge').forEach((p) => {
        const hit = !!hid && (p.dataset.from === hid || p.dataset.to === hid);
        p.classList.toggle('active', hit);
        p.classList.toggle('dimmed', !!hid && !hit);
      });
    };

    cardsEl.querySelectorAll('.geni-cross-pill').forEach((btn) => {
      btn.addEventListener('click', (ev) => {
        ev.stopPropagation();
        cb.onCrossRegionJump?.(btn.dataset.crossFrom, btn.dataset.crossTo, btn.dataset.crossHolder, null);
      });
    });
    cardsEl.querySelectorAll('.geni-card').forEach((c) => {
      c.addEventListener('pointerenter', () => setHighlight(c.dataset.hid));
      c.addEventListener('pointerleave', () => setHighlight(activeFocus));
      c.addEventListener('click', (ev) => {
        if (ev.target.closest('.geni-cross-pill')) return;
        ev.stopPropagation();
        activeFocus = c.dataset.hid;
        setHighlight(activeFocus);
        cb.onSelectHolder?.(activeFocus);
      });
    });
    if (activeFocus) setHighlight(activeFocus);
  };

  vpEl.addEventListener('pointerdown', (ev) => {
    if (ev.target.closest('.geni-card')) return;
    dragging = true;
    startX = ev.clientX;
    startY = ev.clientY;
    basePanX = panX;
    basePanY = panY;
    vpEl.classList.add('grabbing');
  });
  window.addEventListener('pointermove', (ev) => {
    if (!dragging) return;
    panX = basePanX + (ev.clientX - startX);
    panY = basePanY + (ev.clientY - startY);
    applyTransform();
  });
  window.addEventListener('pointerup', () => {
    dragging = false;
    vpEl.classList.remove('grabbing');
  });
  vpEl.addEventListener('wheel', (ev) => {
    ev.preventDefault();
    const factor = ev.deltaY < 0 ? 1.12 : 0.89;
    const prev = zoom;
    zoom = Math.max(0.18, Math.min(2.2, zoom * factor));
    const rect = vpEl.getBoundingClientRect();
    const mx = ev.clientX - rect.left;
    const my = ev.clientY - rect.top;
    panX = mx - ((mx - panX) / prev) * zoom;
    panY = my - ((my - panY) / prev) * zoom;
    applyTransform();
  }, { passive: false });

  renderTabs();
  renderGraph();

  return {
    zoomIn: () => setZoom(zoom * 1.22),
    zoomOut: () => setZoom(zoom * 0.82),
    fit,
    getZoomPct: () => Math.round(zoom * 100),
    selectRegion: (rid, highlightHid = null) => {
      const rmap = {
        PADANG_PAUH: 'PLACE:PADANG',
        SALIDO_PAINAN: 'PLACE:SILLIDA',
        INDRAPURA_SELATAN: 'PLACE:INDRAPURA',
        PARIAMAN_TIKU: 'ZONE:PASISIA_UTARA',
        BARUS_UTARA: 'ZONE:PASISIA_UTARA',
        DAREK_INTI: 'ZONE:DAREK',
        AGAM_BATIPUAH: 'ZONE:DAREK',
        SUNGAI_PAGU_KERINCI: 'PLACE:SUNGAI_PAGU',
        RANTAU_TIMUR: 'PLACE:SIAK_KUANTAN',
      };
      activeRegionId = rid;
      activeTab = rmap[rid] || 'PLACE:PADANG';
      activeFocus = highlightHid;
      renderTabs();
      renderGraph();
      fit();
    },
    selectPlace: (pid) => {
      const map = {
        'PLACE:SURUASO': 'ZONE:DAREK', 'PLACE:MINANGKABAU': 'ZONE:DAREK', 'PLACE:PAGARUYUNG': 'ZONE:DAREK', 'PLACE:LIMO_KAUM': 'ZONE:DAREK',
        'PLACE:PRIAMAN': 'ZONE:PASISIA_UTARA', 'PLACE:TIKU': 'ZONE:PASISIA_UTARA', 'PLACE:BAROS': 'ZONE:PASISIA_UTARA',
        'PLACE:AIR_HAJI': 'PLACE:BANDAR_X', 'PLACE:BATANGCAPAS': 'PLACE:BANDAR_X',
        'PLACE:MALAKA': 'PLACE:SIAK_KUANTAN', 'PLACE:LUAR': 'PLACE:SIAK_KUANTAN', 'PLACE:INDERAGIRI': 'PLACE:SIAK_KUANTAN',
      };
      const target = map[pid] || (GENI_PLACE_TABS.some((t) => t.id === pid) ? pid : 'ALL_CONNECTED');
      activeTab = target;
      activeFocus = null;
      renderTabs();
      renderGraph();
      fit();
    },
    highlightHolder: (hid) => {
      const h = hById.get(hid);
      if (h) {
        activeFocus = hid;
        const zone = plById.get(h.place_id)?.zone;
        let t = GENI_PLACE_TABS.some((x) => x.id === h.place_id) ? h.place_id : null;
        if (!t && zone === 'PASISIA_UTARA') t = 'ZONE:PASISIA_UTARA';
        if (!t && zone === 'DAREK') t = 'ZONE:DAREK';
        if (!t) t = 'ALL_CONNECTED';
        if (activeTab !== t) { activeTab = t; renderTabs(); }
        renderGraph();
        fit();
      }
    },
    setYear: (y) => {
      activeYear = y;
      cardsEl.querySelectorAll('.geni-card').forEach((c) => {
        const h = hById.get(c.dataset.hid);
        const inY = !!h && y !== null && h.period[0] <= y && y <= h.period[1];
        c.classList.toggle('in-year', inY);
      });
    },
  };
}
