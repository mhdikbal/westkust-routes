// Prototipe pohon adat 3D (three.js). Data: data/viz_data.json (dibangun oleh export_viz.py).
// Prinsip tampilan: waktu = sumbu tegak; garis gelar = kolom; pemegang = atestasi pada satu waktu (selalu belum
// terselesaikan); tautan "mungkin sama" dan alias bukan identitas; literatur sekunder ditandai terpisah.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import { classifyGeniRole, GENI_ROLES, geniAvatarSvg, makeGeniSpriteTexture, createGeniTreeView } from './geni_tree.js';
import { createMathCluster3D } from './cluster_3d_math.js';
import { createSumatraMapLibre3D } from './sumatra_maplibre.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const norm = (s) => String(s ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '');
const REL_COLOR = { PARENT_CHILD: '--pc', SIBLING: '--sib', MARRIAGE_ALLIANCE: '--mar', SUCCESSION_WITHIN_KIN: '--suc', OTHER: '--oth', UNCLE_NEPHEW: '--oth' };
const REL_LABEL = { PARENT_CHILD: 'orang tua–anak', SIBLING: 'saudara', MARRIAGE_ALLIANCE: 'aliansi pernikahan', SUCCESSION_WITHIN_KIN: 'suksesi dalam kerabat', OTHER: 'lain', UNCLE_NEPHEW: 'paman–kemenakan' };
const KIND_LABEL = { TITLED_AT_TIME: 'pemegang gelar pada satu waktu', NAMED_UNBOUND: 'nama tanpa garis gelar', UNNAMED_RELATIVE: 'kerabat tak bernama', COLLECTIVE_SPEAKER: 'pembicara kolektif', UNNAMED_SPEAKER: 'penulis tak bernama' };
const EDGE_LABEL = { KIN: 'Sisi kerabat', ALIAS: 'Alias (satu pemegang pada satu waktu)', CANDIDATE_SAME_HOLDER: 'Mungkin pemegang yang sama (kandidat)', TITLE_CHAIN: 'Urutan tahun pada garis gelar yang sama', PLACE_LINK: 'Tempat yang sama (bukan kerabat)', SAME_PASSAGE: 'Kutipan sumber yang sama (bukan kerabat)', EXONYM_OF: 'Eksonim dari', EXONYM_CANDIDATE: 'Kandidat padanan eksonim' };
const REL2P = { SEJALAN: 'sejalan dengan sumber primer', MEMPERLUAS: 'memperluas sumber primer', BERBEDA: 'berbeda dari sumber primer', KONTEKS: 'konteks' };
const GRAPH_BASE = '../graf/';
const GRAPH_STATUS_LABEL = { UNRESOLVED: 'Belum terselesaikan', WEAK_CANDIDATE: 'Kandidat lemah' };
const GRAF_STATUS_TEXT = 'Belum disetujui peneliti. Pemetaan ini kandidat, bukan identitas.';
const TIMELINE_BASIS_TEXT = 'Kecocokan periode (dokumen sama, tahun berdekatan), bukan peristiwa yang sama';
const READING_BASIS_TEXT = 'Pembacaan, bukan peristiwa yang sama dengan linimasa';
const NO_LOCAL_SOURCE_TEXT = 'Tidak ada sumber lokal pada tahun ini di korpus yang dibaca; bukan bukti ketiadaan peristiwa.';

const TIER_COLORS = {
  KORPUS_CETAK: '#1b4d3e',
  HTR_DIVERIFIKASI_PENELITI: '#2b6cb0',
  GT_PAGEXML_NA: '#1c7ed6',
  TRANSKRIPSI_PENELITI_DOCX: '#0b7285',
  HTR_UNCHECKED: '#8c6d46',
  REVIEWED_G6: '#1d6f5f',
  KANDIDAT_G6: '#b07d1c',
};
const state = { data: null, mathPack: null, year: null, focus: null, place: null, zone: 'ALL', mode: 'cluster', audience: 'peneliti', lens: 'archive', awamChapter: 0, view: '3d', preset: 'depan', webgl: false, allNames: false, showAllianceLabels: false, layers: new Set(['LOCAL_GELAR', 'L1_VOC_EXONYM', 'ATTEST']),
  edgeTypes: new Set(['KIN', 'ALIAS', 'CANDIDATE_SAME_HOLDER', 'TITLE_CHAIN', 'PLACE_LINK', 'SAME_PASSAGE', 'EXONYM', 'POLITICAL']) };
let renderer, labelRenderer, scene, camera, controls, raycaster, pointer;
const nodeObj = new Map(); const edgeObj = []; const colObj = new Map(); let yearPlane; let attMesh = null; const attLabels = []; let clusterGroup = null; let mathCluster = null; let mapView = null; let popGeniView = null; let eraBandsGroup = null; let cAtt = null; let cHold = null; let cHoldSprites = null; const spriteObj = new Map(); let cGv2 = null; const cardObjs = []; const allianceObjs = []; const clusterEdges = []; const treeObjs = []; const polLines = []; const polAnchorObjs = []; let leaderSvg = null; let geniView = null; let baseZoomDist = 110; let flyAnim = null; let hoverRaf = 0; let pendingMoveEv = null;
const pickables = [];
let needsRender = true;
function requestRender() { needsRender = true; }
function syncCss2dVisibility(root, active) {
  if (!root) return;
  root.traverse((o) => {
    if (o.isCSS2DObject) {
      if (o.userData.baseVisible === undefined) o.userData.baseVisible = o.visible;
      o.visible = active && o.userData.baseVisible;
      if (o.element) o.element.style.display = o.visible ? '' : 'none';
    }
  });
}
function disposeScene() {
  if (!scene) return;
  scene.traverse((o) => {
    if (o.geometry) o.geometry.dispose();
    if (o.material) {
      if (Array.isArray(o.material)) o.material.forEach((m) => m.dispose());
      else o.material.dispose();
    }
  });
}

const locText = (l) => l ? `${l.corpus || ''} ${l.volume}${l.letter_id ? ' · ' + l.letter_id : ''} · baris ${l.line_start}${l.line_end && l.line_end !== l.line_start ? '–' + l.line_end : ''}` : '';
const periodText = (p) => (p[0] === p[1] ? `${p[0]}` : `${p[0]}–${p[1]}`);
const nameOf = (id) => { const d = state.data; return (d.hById.get(id) || d.tById.get(id) || d.pById.get(id) || d.plById?.get(id) || {}).label || (d.pById.get(id) || {}).source_form || d.aById?.get(id)?.actor || id; };
const placeLink = (pid) => { const p = state.data.plById.get(pid); return p ? `<a href="#" data-focus="${esc(pid)}">${esc(p.label)}</a>` : '—'; };
const POL_CLASS = { SUBORDINATION: 'tunduk kepada', OVERLORDSHIP_TRIBUTE: 'dikuasai/dikenai upeti oleh', APPOINTMENT_REPRESENTATION: 'wakil/pejabat dari', ALLIANCE_AGREEMENT: 'bersekutu/berkontrak dengan', HOSTILITY_CONFLICT: 'bermusuhan/memberontak terhadap', KINSHIP: 'kerabat (lihat lapisan kerabat)', TRADE_COMMERCE: 'dagang/utang', ROLE_DESCRIPTION: 'keterangan peran saja', UNCLEAR: 'tidak jelas' };
const AL_KIND = { DESCENT_CLAIM: 'klaim asal-usul', FOLLOWER: 'abdi/pengikut', ALLIANCE: 'persekutuan', HOSTILE: 'permusuhan', OVERLORDSHIP: 'penguasaan atasan', REFUGE: 'pengungsian', PLAN: 'rencana (tidak terwujud)' };
const AL_COLOR = { DESCENT_CLAIM: '--suc', FOLLOWER: '--suc', ALLIANCE: '--local', HOSTILE: '--mar', OVERLORDSHIP: '--l1', REFUGE: '--muted', PLAN: '--muted' };
const POL_COLOR = { HOSTILE: '--mar', SUBORDINATE: '--l1', ALLY: '--local', NEUTRAL: '--muted', NA: '--muted' };
const LAYER_LABEL = { L1_VOC_TERM: 'istilah VOC (L1)', LOCAL_FORMULA: 'rumus lokal', UNCLEAR: 'tidak jelas' };

function configureProdNav() {
  if (!window.location.pathname.includes('/riset/')) return;
  for (const id of ['link-dashboard', 'link-graf', 'link-enclosure', 'link-etnografi', 'link-signout']) {
    const el = $(id);
    if (el) el.hidden = false;
  }
}

async function main() {
  configureProdNav();
  const [data, mathPack] = await Promise.all([
    fetch('data/viz_data.json?v=20261229g').then((r) => r.json()),
    fetch('data/math_pack.json?v=20261229g').then((r) => (r.ok ? r.json() : null)).catch(() => null),
  ]);
  state.data = data;
  state.mathPack = mathPack;
  data.hById = new Map(data.holders.map((h) => [h.id, h]));
  data.tById = new Map(data.title_lines.map((t) => [t.id, t]));
  data.pById = new Map((data.place_notes || []).map((p) => [p.id, p]));
  data.plById = new Map((data.places || []).map((p) => [p.id, p]));
  data.gv2ById = new Map((data.graph_v2_cluster_nodes || []).map((g) => [g.id, g]));
  data.cById = new Map((data.secondary?.claims || []).map((c) => [c.claim_id, c]));
  data.attestations = data.attestations || []; data.aById = new Map(data.attestations.map((a) => [a.id, a]));
  data.oById = new Map(Object.values(data.offices || {}).flat().map((o) => [o.id, o]));
  data.tlById = new Map(Object.values(data.timeline || {}).flat().map((ev) => [ev.id, ev]));
  data.reading_markers = data.reading_markers || [];
  data.rmByYear = new Map();
  for (const rm of data.reading_markers) {
    if (!data.rmByYear.has(rm.year)) data.rmByYear.set(rm.year, []);
    data.rmByYear.get(rm.year).push(rm);
  }
  const patRows = [...new Set(data.reading_markers.filter((m) => m.pattern_group === 'POLA_LINTAS_DUA_TEMPAT').map((m) => m.pattern_row).filter(Boolean))];
  const patBtn = $('btn-rm-pattern');
  if (patBtn && patRows.length) {
    patBtn.hidden = false;
    patBtn.textContent = `Gejala lintas dua tempat (${patRows.length})`;
    patBtn.title = 'Sorot 5 baris kelompok gejala lintas dua tempat (gejala, belum uji) pada pita waktu';
  }
  data.centralityByHolder = new Map();
  data.centralityByPlace = new Map();
  const cen = data.network_metrics?.centrality || {};
  (cen.top_bridging_holders || []).forEach((x) => data.centralityByHolder.set(x.id, x.betweenness || 0));
  (cen.top_bridging_places || []).forEach((x) => data.centralityByPlace.set(x.place_id, x.betweenness || 0));
  const deg = new Map();
  data.edges.forEach((e) => {
    deg.set(e.from, (deg.get(e.from) || 0) + 1);
    deg.set(e.to, (deg.get(e.to) || 0) + 1);
  });
  data.degreeByHolder = deg;
  const ay = data.attestations.map((a) => a.year); data.span = { min: Math.min(data.years.attested_min, ...ay), max: Math.max(data.years.attested_max, ...ay) };
  const kin = data.edges.filter((e) => e.type === 'KIN').length;
  $('stats').textContent = `${data.title_lines.length} garis gelar · ${data.holders.length} pemegang · ${kin} sisi kerabat · ${data.attestations.length} atestasi nama · ${data.secondary?.claims?.length || 0} klaim sekunder · ${data.span.min}–${data.span.max}`;
  const tlLinked = data.holders.filter((h) => (data.timeline_links?.[h.id]?.event_ids?.length || 0) > 0).length;
  const tlCov = $('tl-coverage');
  if (tlCov) tlCov.textContent = `Linimasa: ${tlLinked} dari ${data.holders.length} pemegang bertaut`;
  const yr = $('year'); yr.min = data.years.min; yr.max = data.years.max;
  const params = new URLSearchParams(location.search);
  state.webgl = hasWebGL();
  if (state.webgl) buildScene(); else { setView('table'); $('btn-view').disabled = true; $('btn-view').textContent = 'Tabel (WebGL tidak tersedia)'; }
  buildTable(); buildOffices(); buildRibbon(); buildTitleNav(); buildPlaceNav(); wireUi();
  setYear(params.has('tahun') ? +params.get('tahun') : 1663, false, true);
  if (params.get('fokus')) focus(params.get('fokus'), false);
  if (params.get('tampilan') === 'tabel') setView('table');
  else if (params.get('tampilan') === 'jabatan') setView('offices');
  const mParam = params.get('mode');
  if (mParam === 'geni') setMode('geni', false);
  else if (mParam === 'gelar' && state.webgl) setMode('title', false);
  else if (state.webgl) setMode('cluster', false);
  if (params.get('audiens') === 'awam') setAudience('awam', false);
  else document.body.dataset.audience = 'peneliti';
  if (!params.get('fokus') && params.get('audiens') !== 'awam') {
    $('panel-body').innerHTML = renderYearList(state.year);
    wirePanelLinks();
  }
  window.adatViz = { state, focus, setYear, setView, preset, setMode, setAudience, disposeScene, requestRender, layoutStats, relayout: () => { lastClusterLayoutKey = ''; layoutClusterLabels(); }, ready: true, targetX: () => controls.target.x, rulerNames: () => [...document.querySelectorAll('.ruler-item')].filter((e) => e.style.display !== 'none').map((e) => e.textContent) };
  document.body.dataset.ready = '1';
}

function hasWebGL() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; }
}
function holderLayer(h) { return h.title_line_id ? state.data.tById.get(h.title_line_id).layer : 'LOCAL_GELAR'; }
const ROLE_COLOR = {
  PANGLIMA: '#e07a16',
  REGENT: '#2563eb',
  PENGHULU: '#16a34a',
  DAREK: '#7c3aed',
  RANTAU_TIMUR: '#0d9488',
  LAIN: '#64748b',
};
const ERA_BANDS = [
  { year: 1665, label: '1665 · Usir Aceh → Panglima', color: '#e07a16' },
  { year: 1705, label: '1705 · Radja Alam → Regen VOC', color: '#2563eb' },
  { year: 1759, label: '1759 · 8 Penghulu & Pengasingan', color: '#16a34a' },
  { year: 1781, label: '1781 · Senja VOC Padang', color: '#7c3aed' },
];
function roleOfHolder(h) {
  const tid = h.title_line_id || '';
  const pid = h.place_id || '';
  const lbl = (h.label || '').toLowerCase();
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
function holderCentralityScore(h) {
  const d = state.data;
  const hb = d.centralityByHolder?.get(h.id) || 0;
  const pb = d.centralityByPlace?.get(h.place_id) || 0;
  const deg = d.degreeByHolder?.get(h.id) || 0;
  if (hb > 0) return Math.min(1, 0.55 + hb * 100);
  if (pb > 0) return Math.min(0.85, 0.25 + pb * 4.0 + Math.min(0.25, deg * 0.04));
  return Math.min(0.45, 0.08 + deg * 0.05);
}
function holderLensColor(h, active) {
  if (state.lens === 'centrality') {
    const s = holderCentralityScore(h);
    const c = s >= 0.7 ? new THREE.Color('#dc2626') : s >= 0.45 ? new THREE.Color('#f59e0b') : new THREE.Color('#64748b');
    return active ? c : c.lerp(new THREE.Color(css('--bg')), 0.45);
  }
  if (state.lens === 'role') {
    const c = new THREE.Color(ROLE_COLOR[roleOfHolder(h)] || ROLE_COLOR.LAIN);
    return active ? c : c.lerp(new THREE.Color(css('--bg')), 0.55);
  }
  const c = new THREE.Color(holderLayer(h) === 'LOCAL_GELAR' ? css('--local') : css('--l1'));
  return active ? c : c.lerp(new THREE.Color(css('--bg')), 0.4);
}
function setLens(lens) {
  state.lens = ['role', 'centrality', 'archive'].includes(lens) ? lens : 'archive';
  document.querySelectorAll('[data-lens]').forEach((b) => {
    const on = b.dataset.lens === state.lens;
    b.classList.toggle('active', on);
    b.setAttribute('aria-pressed', String(on));
  });
  const leg = $('awam-lens-legend');
  if (leg) {
    if (state.lens === 'role') {
      leg.innerHTML = '<span class="lens-dot" style="--c:#e07a16">Panglima</span><span class="lens-dot" style="--c:#2563eb">Regen VOC</span><span class="lens-dot" style="--c:#16a34a">Penghulu/Mantri</span><span class="lens-dot" style="--c:#7c3aed">Darek</span><span class="lens-dot" style="--c:#0d9488">Rantau Timur</span>';
    } else if (state.lens === 'centrality') {
      leg.innerHTML = '<span class="lens-dot" style="--c:#dc2626">Hub Perantara Tinggi (networkx)</span><span class="lens-dot" style="--c:#f59e0b">Jembatan Menengah</span><span class="lens-dot" style="--c:#64748b">Pinggiran</span>';
    } else {
      leg.innerHTML = '<span class="lens-dot" style="--c:var(--local)">Gelar Lokal</span><span class="lens-dot" style="--c:var(--l1)">Eksonim VOC</span>';
    }
  }
  highlight();
}
function yearHasLocalSource(y) {
  const d = state.data;
  if (!d) return true;
  return d.holders.some((h) => h.period[0] <= y && y <= h.period[1]) || d.attestations.some((a) => a.year === y);
}

// ---------------- adegan 3D ----------------
function buildScene() {
  const host = $('canvas-host'); const d = state.data;
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(host.clientWidth, host.clientHeight);
  if ('toneMapping' in renderer && THREE.ACESFilmicToneMapping) {
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.06;
  }
  if ('outputColorSpace' in renderer && THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace;
  host.appendChild(renderer.domElement);
  leaderSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  leaderSvg.setAttribute('class', 'label-leaders'); leaderSvg.setAttribute('aria-hidden', 'true');
  host.appendChild(leaderSvg);
  labelRenderer = new CSS2DRenderer(); labelRenderer.setSize(host.clientWidth, host.clientHeight);
  Object.assign(labelRenderer.domElement.style, { position: 'absolute', inset: '0', pointerEvents: 'none', zIndex: '2' });
  labelRenderer.domElement.addEventListener('click', (ev) => {
    const rb = ev.target.closest?.('[data-region-click]');
    if (rb) { ev.stopPropagation(); focusRegion(rb.dataset.regionClick); return; }
    const bb = ev.target.closest?.('[data-bridge-click]');
    if (bb) { ev.stopPropagation(); focusBridge(bb.dataset.bridgeClick); }
  });
  host.appendChild(labelRenderer.domElement);
  scene = new THREE.Scene(); scene.background = new THREE.Color(css('--bg'));
  scene.fog = new THREE.FogExp2(new THREE.Color(css('--bg')), 0.0014);
  camera = new THREE.PerspectiveCamera(44, host.clientWidth / host.clientHeight, 1.0, 1400);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  controls.dampingFactor = 0.06;
  controls.maxPolarAngle = Math.PI * 0.47;
  controls.minDistance = 20;
  controls.maxDistance = 260;
  controls.addEventListener('change', requestRender);
  scene.add(new THREE.HemisphereLight(0xfffaf0, 0x9fb5c9, 0.96));
  const dl = new THREE.DirectionalLight(0xfff6e5, 0.72); dl.position.set(45, 95, 60); scene.add(dl);
  const rim = new THREE.DirectionalLight(0xdbeafe, 0.34); rim.position.set(-60, 50, -55); scene.add(rim);
  raycaster = new THREE.Raycaster(); raycaster.params.Line.threshold = 0.25; pointer = new THREE.Vector2();
  const xs = d.holders.map((h) => h.x); const xmin = Math.min(...xs) - 3; const xmax = Math.max(...xs) + 3;
  state.bounds = { xmin, xmax };
  const titledGroups = d.groups.filter((g) => g.id !== 'TANPA_GARIS');
  state.titledBounds = titledGroups.length
    ? { xmin: Math.min(...titledGroups.map((g) => g.x_start)) - 4, xmax: Math.max(...titledGroups.map((g) => g.x_end)) + 4 }
    : { xmin, xmax };
  syncPanBounds();
  for (let y = d.years.min; y <= d.years.max; y += 5) {
    const yy = y - d.years.min;
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(xmin, yy, 2), new THREE.Vector3(xmax, yy, 2)]),
      new THREE.LineBasicMaterial({ color: css('--line'), transparent: true, opacity: 0.6 })));
    scene.add(label(String(y), 'year', new THREE.Vector3(xmin - 1.5, yy, 2)));
  }
  for (const g of d.groups) scene.add(label(g.label, 'group', new THREE.Vector3((g.x_start + g.x_end) / 2, -2.5, 3)));
  const ytop = d.years.attested_max - d.years.min + 4;
  scene.add(label('Bidang eksonim VOC (L1)', 'l1', new THREE.Vector3(xmin + 2, ytop, d.layout.z_exonym)));
  scene.add(label('Bidang gelar lokal', '', new THREE.Vector3(xmin + 2, ytop, d.layout.z_local)));
  yearPlane = new THREE.Mesh(new THREE.PlaneGeometry(xmax - xmin, 14), new THREE.MeshBasicMaterial({ color: css('--focus'), transparent: true, opacity: 0.12, side: THREE.DoubleSide, depthWrite: false }));
  yearPlane.rotation.x = -Math.PI / 2; yearPlane.position.set((xmin + xmax) / 2, 0, (d.layout.z_local + d.layout.z_exonym) / 2); scene.add(yearPlane);
  for (const t of d.title_lines) {
    const hs = d.holders.filter((h) => h.title_line_id === t.id); if (!hs.length) continue;
    const y0 = Math.min(...hs.map((h) => h.period[0] - d.years.min)) - 0.5; const y1 = Math.max(...hs.map((h) => h.period[1] - d.years.min)) + 0.5;
    const color = t.layer === 'LOCAL_GELAR' ? css('--local') : css('--l1');
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, y1 - y0, 8), new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.55 }));
    col.position.set(t.x, (y0 + y1) / 2, t.z); col.userData = { kind: 'title', id: t.id }; scene.add(col); pickables.push(col);
    const lab = label(t.label, 'col' + (t.layer === 'LOCAL_GELAR' ? '' : ' l1'), new THREE.Vector3(t.x, y0 - 0.8, t.z)); scene.add(lab);
    colObj.set(t.id, { mesh: col, label: lab, layer: t.layer, top: y1, bottom: y0 });
  }
  const sharedGeos = {
    TITLED_AT_TIME: new THREE.SphereGeometry(0.42, 20, 14),
    NAMED_UNBOUND: new THREE.OctahedronGeometry(0.42),
    OTHER: new THREE.BoxGeometry(0.5, 0.5, 0.5),
  };
  const sharedEdgeGeos = {
    TITLED_AT_TIME: new THREE.EdgesGeometry(sharedGeos.TITLED_AT_TIME),
    NAMED_UNBOUND: new THREE.EdgesGeometry(sharedGeos.NAMED_UNBOUND),
    OTHER: new THREE.EdgesGeometry(sharedGeos.OTHER),
  };
  const sharedBarGeo = new THREE.CylinderGeometry(0.12, 0.12, 1, 6);
  for (const h of d.holders) {
    const layer = holderLayer(h); const color = layer === 'LOCAL_GELAR' ? css('--local') : css('--l1');
    const gKey = h.kind === 'TITLED_AT_TIME' ? 'TITLED_AT_TIME' : h.kind === 'NAMED_UNBOUND' ? 'NAMED_UNBOUND' : 'OTHER';
    const mesh = new THREE.Mesh(sharedGeos[gKey], new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.35 }));
    mesh.add(new THREE.LineSegments(sharedEdgeGeos[gKey], new THREE.LineBasicMaterial({ color })));
    mesh.position.set(h.x, h.y, h.z); mesh.userData = { kind: 'holder', id: h.id }; scene.add(mesh); pickables.push(mesh);
    if (h.period[1] > h.period[0]) {
      const bar = new THREE.Mesh(sharedBarGeo, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.4 }));
      bar.scale.y = h.period[1] - h.period[0];
      bar.position.set(h.x, h.y, h.z); scene.add(bar); mesh.userData.bar = bar;
    }
    const nl = label(h.label.length > 38 ? h.label.slice(0, 37) + '…' : h.label, 'holder', new THREE.Vector3(h.x + 0.6, h.y + 0.5, h.z)); nl.visible = false; scene.add(nl);
    nodeObj.set(h.id, { mesh, layer, label: nl });
  }
  if (d.attestations.length) {
    const geo = new THREE.TetrahedronGeometry(0.22); attMesh = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: 0xffffff }), d.attestations.length);
    const m = new THREE.Matrix4();
    d.attestations.forEach((a, i) => { m.makeTranslation(a.x, a.y, a.z); attMesh.setMatrixAt(i, m); attMesh.setColorAt(i, new THREE.Color(attColor(a, false))); });
    attMesh.userData = { kind: 'attest' }; scene.add(attMesh); pickables.push(attMesh);
    scene.add(label('Bidang atestasi nama (roster)', '', new THREE.Vector3(xmin + 2, ytop + 1.5, d.layout.z_attest)));
  }
  const posOf = (id) => {
    const h = d.hById.get(id); if (h) return new THREE.Vector3(h.x, h.y, h.z);
    const c = colObj.get(id); const t = d.tById.get(id); return new THREE.Vector3(t.x, c ? (c.top + c.bottom) / 2 : 0, t.z);
  };
  for (const e of d.edges) {
    const a = posOf(e.from); let b = posOf(e.to);
    if (e.type === 'ALIAS') { const t = d.tById.get(e.to); b = new THREE.Vector3(t.x, a.y, t.z); }
    const mid = a.clone().add(b).multiplyScalar(0.5); mid.z += e.type === 'KIN' ? 2.2 : (e.type === 'TITLE_CHAIN' || e.type === 'PLACE_LINK' || e.type === 'SAME_PASSAGE') ? 0.2 : 1.0;
    const geo = new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(a, mid, b).getPoints(24));
    let mat;
    if (e.type === 'KIN') {
      const color = css(REL_COLOR[e.relation_type] || '--oth'); const op = { HIGH: 1, MEDIUM: 0.75, LOW: 0.45 }[e.confidence] ?? 0.6;
      mat = e.confidence === 'LOW' ? new THREE.LineDashedMaterial({ color, dashSize: 0.4, gapSize: 0.25, transparent: true, opacity: op }) : new THREE.LineBasicMaterial({ color, transparent: true, opacity: op });
    } else if (e.type === 'PLACE_LINK' || e.type === 'SAME_PASSAGE') mat = new THREE.LineDashedMaterial({ color: css('--muted'), dashSize: 0.05, gapSize: 0.25, transparent: true, opacity: 0.3 });
    else if (e.type === 'TITLE_CHAIN') mat = new THREE.LineBasicMaterial({ color: css('--muted'), transparent: true, opacity: 0.35 });
    else if (e.type === 'CANDIDATE_SAME_HOLDER') mat = new THREE.LineDashedMaterial({ color: css('--muted'), dashSize: 0.08, gapSize: 0.2, transparent: true, opacity: 0.9 });
    else mat = new THREE.LineDashedMaterial({ color: css('--l1'), dashSize: 0.35, gapSize: 0.25, transparent: true, opacity: 0.8 });
    const line = new THREE.Line(geo, mat); line.computeLineDistances(); line.userData = { kind: 'edge', id: e.id };
    scene.add(line); pickables.push(line); edgeObj.push({ line, e });
  }
  scene.children.forEach((o) => { if (!o.isLight && o !== yearPlane) treeObjs.push(o); });
  buildCluster();
  if (state.mathPack?.available) {
    mathCluster = createMathCluster3D(THREE, CSS2DObject, d, state.mathPack, css);
    scene.add(mathCluster.root);
  }
  preset('depan');
  addEventListener('resize', onResize);
  renderer.domElement.addEventListener('pointermove', onMoveThrottled);
  renderer.domElement.addEventListener('click', onClick);
  renderer.setAnimationLoop(() => {
    let animating = false;
    if (flyAnim) {
      const now = performance.now();
      const t = Math.min(1, (now - flyAnim.t0) / flyAnim.dur);
      const ease = 1 - Math.pow(1 - t, 3);
      camera.position.lerpVectors(flyAnim.fromPos, flyAnim.toPos, ease);
      controls.target.lerpVectors(flyAnim.fromTgt, flyAnim.toTgt, ease);
      if (t >= 1) flyAnim = null;
      else animating = true;
      needsRender = true;
    }
    const moved = controls.update();
    if (!needsRender && !moved && !animating) return;
    needsRender = false;
    if (state.mode === 'cluster' && mathCluster) {
      const blooming = mathCluster.orientBillboardsAndLod(camera, controls.target);
      if (blooming) needsRender = true;
    }
    renderer.render(scene, camera);
    labelRenderer.render(scene, camera);
    updateRuler();
    if (!(state.mode === 'cluster' && mathCluster)) layoutClusterLabels();
    declutterColumnLabels();
    updateZoomReadout();
  });
}
function flyTo(targetVec, camPosVec, dur = 420) {
  if (!camera || !controls) return;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || dur <= 0) {
    flyAnim = null;
    controls.target.copy(targetVec);
    camera.position.copy(camPosVec);
    controls.update();
    requestRender();
    return;
  }
  flyAnim = {
    t0: performance.now(),
    dur,
    fromPos: camera.position.clone(),
    toPos: camPosVec.clone(),
    fromTgt: controls.target.clone(),
    toTgt: targetVec.clone(),
  };
  requestRender();
}
// Penggaris nama wilayah 1 baris (5 Zona di Klaster tempat; atau garis gelar di mode pohon).
let rulerItems = []; let rulerKey = '';
function rulerSpec() {
  const d = state.data;
  if (state.mode === 'cluster') {
    return d.places
      .filter((p) => (p.n_attestations + p.n_holders + (p.n_graf_v2 || 0)) > 0 && (state.zone === 'ALL' || p.zone === state.zone))
      .sort((a, b) => (a.slot_x - b.slot_x) || (b.lane_z - a.lane_z))
      .map((p) => ({ id: p.id, label: p.label, x: p.slot_x, z: p.lane_z, zone: p.zone }));
  }
  return d.groups.filter((g) => g.id !== 'TANPA_GARIS').map((g) => ({ id: g.id, label: g.label, x: (g.x_start + g.x_end) / 2, z: 0 }));
}
function focusZone(zoneId) {
  state.zone = zoneId;
  rulerKey = '';
  updateRuler();
  if (camera && state.mode === 'cluster') {
    const d = state.data;
    const ps = d.places.filter((p) => (p.n_attestations + p.n_holders + (p.n_graf_v2 || 0)) > 0 && (zoneId === 'ALL' || p.zone === zoneId));
    if (ps.length) {
      const xs = ps.map((p) => p.slot_x);
      const zs = ps.map((p) => p.lane_z);
      const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
      const cz = (Math.min(...zs) + Math.max(...zs)) / 2;
      const span = Math.max(48, Math.max(...xs) - Math.min(...xs) + 18);
      const cy = mathCluster ? mathCluster.yearToY(state.year ?? 1705) : ((d.span.min + d.span.max) / 2 - d.years.min);
      flyTo(new THREE.Vector3(cx, cy, cz), new THREE.Vector3(cx, cy + 8, span * 0.92 + 22));
      syncPanSlider();
    }
  }
  highlight();
}
/*
 * Label di kanvas 3D (kolom garis gelar `col`, pemegang `holder`, atestasi nama `att`): penempatan serakah di ruang layar. Urutan prioritas:
 * label terpilih (kolom atau pemegang atau atestasi), kolom dengan rentang waktu terpanjang, pemegang, atestasi. Label yang menabrak label yang
 * sudah ditempatkan (celah 3 px) diredupkan (kelas `dim`, tetap ada di DOM); label itu muncul lagi saat kamera diperbesar sampai tidak menabrak,
 * atau saat dipilih. Hanya mode pohon 3D; mode klaster memakai `layoutClusterLabels`.
 */
let declutterKey = ''; const labelSize = new WeakMap();
function declutterColumnLabels() {
  if (!camera || !state.data || state.mode === 'cluster' || state.view !== '3d') return;
  const host = $('canvas-host'); if (!host) return;
  const W = host.clientWidth, H = host.clientHeight; if (!W || !H) return;
  const key = camera.matrixWorldInverse.elements.map((x) => x.toFixed(2)).join(',') + '|' + state.focus + '|' + state.year + '|' + [...state.layers].sort().join(',') + '|' + state.allNames + '|' + attLabels.length + '|' + W + 'x' + H;
  if (key === declutterKey) return; declutterKey = key;
  const d = state.data; const focusTitle = d.hById?.get(state.focus)?.title_line_id || state.focus;
  const yNow = state.year ?? 1663; const yy = yNow - d.years.min;
  const cols = [...colObj.entries()].filter(([, c]) => c.label.visible)
    .sort(([ia, a], [ib, b]) => (ib === focusTitle) - (ia === focusTitle)
      || ((b.bottom <= yy + 2.5 && yy - 2.5 <= b.top) - (a.bottom <= yy + 2.5 && yy - 2.5 <= a.top))
      || (b.top - b.bottom) - (a.top - a.bottom)
      || (ia < ib ? -1 : 1))
    .map(([, c]) => ({ lab: c.label, kind: 'col' }));
  const holders = [...nodeObj.entries()].filter(([, o]) => o.label?.visible)
    .sort(([ia], [ib]) => {
      if (ib === state.focus || ia === state.focus) return (ib === state.focus) - (ia === state.focus);
      const ha = d.hById?.get(ia); const hb = d.hById?.get(ib);
      const actA = ha && ha.period[0] <= yNow && yNow <= ha.period[1] ? 1 : 0;
      const actB = hb && hb.period[0] <= yNow && yNow <= hb.period[1] ? 1 : 0;
      return (actB - actA) || ((ha?.x ?? 0) - (hb?.x ?? 0));
    })
    .map(([, o]) => ({ lab: o.label, kind: 'holder' }));
  const atts = attLabels.slice().sort((a, b) => b.element.classList.contains('focus') - a.element.classList.contains('focus'))
    .map((a) => ({ lab: a, kind: 'att' }));
  const stageRect = $('stage').getBoundingClientRect();
  let topSafe = 8;
  for (const it of rulerItems) {
    if (it.el.style.display === 'none') continue;
    topSafe = Math.max(topSafe, Math.ceil(it.el.getBoundingClientRect().bottom - stageRect.top) + 4);
  }
  const bottomSafe = H - 36;
  const v = new THREE.Vector3(); const placed = []; const PAD = 4;
  const offsets = [0, -22, 22, -44, 44, -66, 66, -88, 88];
  for (const { lab, kind } of [...cols, ...holders, ...atts]) {
    const el = lab.element; let sz = labelSize.get(el);
    if (!sz || !sz.w) { sz = { w: el.offsetWidth, h: el.offsetHeight }; if (sz.w) labelSize.set(el, sz); }
    v.copy(lab.position).project(camera);
    const cx = (v.x * 0.5 + 0.5) * W, cy = (-v.y * 0.5 + 0.5) * H; const w = sz.w || 90, h = sz.h || 18;
    const offBase = v.z > 1 || cx + w / 2 < 0 || cx - w / 2 > W || cy + h / 2 < 0 || cy - h / 2 > H;
    if (offBase) { el.style.marginTop = ''; el.classList.toggle('dim', true); continue; }
    const tryOffsets = (!state.allNames && kind === 'holder') ? offsets : [0];
    let chosen = null; let chosenRect = null;
    for (const dy of tryOffsets) {
      const yCenter = cy + dy;
      const r = { l: cx - w / 2 - PAD, r: cx + w / 2 + PAD, t: yCenter - h / 2 - PAD, b: yCenter + h / 2 + PAD };
      if (dy !== 0 && (yCenter - h / 2 < topSafe || yCenter + h / 2 > bottomSafe)) continue;
      const hit = placed.some((p) => r.l < p.r && p.l < r.r && r.t < p.b && p.t < r.b);
      if (!hit) { chosen = dy; chosenRect = r; break; }
    }
    if (chosen !== null) {
      el.style.marginTop = chosen ? `${chosen}px` : '';
      el.classList.toggle('dim', false);
      placed.push(chosenRect);
    } else {
      el.style.marginTop = '';
      el.classList.toggle('dim', true);
    }
  }
}
function updateRuler() {
  const host = $('place-ruler'); if (!host || !camera) return;
  const d = state.data;
  const spec = rulerSpec();
  const key = state.mode + '|' + state.zone + '|' + spec.length + '|' + (state.place || '');
  if (key !== rulerKey) {
    rulerKey = key;
    host.textContent = '';
    if (state.mode === 'cluster' && d.zones?.length) {
      const zWrap = document.createElement('div');
      zWrap.className = 'zone-tabs';
      const allBtn = document.createElement('button');
      allBtn.type = 'button';
      allBtn.className = 'zone-tab' + (state.zone === 'ALL' ? ' active' : '');
      allBtn.textContent = 'Semua';
      allBtn.addEventListener('click', () => focusZone('ALL'));
      zWrap.appendChild(allBtn);
      for (const z of d.zones) {
        const zb = document.createElement('button');
        zb.type = 'button';
        zb.className = 'zone-tab' + (state.zone === z.id ? ' active' : '');
        zb.textContent = z.label.split('/')[0].trim();
        zb.title = z.label;
        zb.addEventListener('click', () => focusZone(z.id));
        zWrap.appendChild(zb);
      }
      host.appendChild(zWrap);
    }
    const sc = document.createElement('div');
    sc.className = 'ruler-scroll';
    rulerItems = spec.map((sp) => {
      const el = document.createElement('button');
      el.type = 'button';
      el.className = 'ruler-item' + (state.place === sp.id ? ' active' : '');
      el.textContent = sp.label.split(/\s*[(]/)[0].trim();
      el.title = sp.label;
      el.addEventListener('click', () => { if (state.mode === 'cluster') focus(sp.id); else focusRulerGroup(sp); });
      sc.appendChild(el);
      return { sp, el, w: 0 };
    });
    host.appendChild(sc);
  }
}
/*
 * Formula penempatan label klaster (`layoutClusterLabels`) — dibaca langsung dari implementasi:
 *
 * 1. Batas aman bidang (dalam koordinat piksel relatif terhadap `#stage` berukuran W × H):
 *    - narrow = (window.innerWidth <= 900)
 *    - leftSafe   = narrow ? 4 : 6
 *    - rightSafe  = W - (narrow ? 4 : 6)
 *    - topSafe    = max(8, ceil(bottom_penggaris - stageRect.top) + 6)
 *    - bottomSafe = H - (narrow ? 44 : 40)
 *    Untuk tiap item berukuran (w, h):
 *      minX = leftSafe + w/2,  maxX = rightSafe - w/2
 *      minY = topSafe  + h/2,  maxY = bottomSafe - h/2
 *    Target awal hasil proyeksi 3D -> 2D (ax, ay) dijepit ke [minX, maxX] × [minY, maxY]:
 *      tx = clamp(ax, minX, maxX)
 *      ty = clamp(kind === 'al' ? ay - 6 : (pf ? ay : ay + 12), minY, maxY)
 *
 * 2. Urutan penempatan (greedy, satu item per langkah, tanpa revisi mundur):
 *    - Semua item yang tampak dihitung median vertikalnya medY = median(ay).
 *    - Diurutkan menaik menurut:
 *      (a) jauh dari median lebih dulu: |ay - medY| > 45 -> 0, selainnya -> 1
 *      (b) kartu tempat-tahun sebelum label aliansi: kind === 'card' -> -1, 'al' -> 1
 *      (c) koordinat jangkar: ax menaik, lalu ay menaik.
 *
 * 3. Himpunan kandidat posisi X (`candXs`) untuk satu item (w, h):
 *    - { round(tx), ceil(minX), floor(maxX) }
 *    - Pita simetris dari tx: round(clamp(tx ± d, minX, maxX)) untuk d = d0, d0 + stepX, ..., <= W
 *      dengan (d0, stepX) = (10, 12) saat narrow dan (18, 22) saat desktop.
 *    - Tepi tepat di kanan/kiri setiap kotak `p` yang sudah ditempatkan:
 *      ceil(p.right + GAP_X + w/2) dan floor(p.left - GAP_X - w/2) bila berada di [minX, maxX].
 *
 * 4. Syarat tak-tumpang-tindih dengan celah (GAP_X, GAP_Y) = (4, 3) saat narrow atau (6, 5) saat desktop:
 *    Pada suatu kandidat cx, suatu kotak p yang sudah ditempatkan memblokir sumbu Y bila
 *      cx - w/2 - GAP_X < p.right  dan  p.left < cx + w/2 + GAP_X.
 *    Bila memblokir, interval terlarang untuk pusat cy adalah
 *      [p.top - GAP_Y - h/2, p.bottom + GAP_Y + h/2].
 *    Seluruh interval terlarang digabung (merge), lalu `bestYAtX` memilih cy ∈ [minY, maxY] di luar
 *    gabungan interval terlarang yang meminimalkan |cy - ty| (atau null jika seluruh [minY, maxY] tertutup).
 *
 * 5. Fungsi biaya (L1 berbobot):
 *      cost(cx, cy) = |cx - tx| * k_x + |cy - ty|,  dengan k_x = 1.85
 *    Dipilih (cx, cy) dengan cost terkecil di atas semua cx ∈ candXs yang memiliki cy != null;
 *    posisi akhir dibulatkan ke (rx, ry) = (round(cx), round(cy)).
 *
 * Batas pendekatan greedy: penempatan dilakukan berurutan tanpa pencarian mundur (backtracking) dan
 * hanya pada himpunan kandidat X diskrit, sehingga keputusan item awal dapat menutup ruang optimal
 * bagi item berikutnya dan tidak menjamin jumlah biaya global minimum. Penempatan dapat gagal
 * (best === null, lalu jatuh kembali ke posisi target (round(tx), round(ty)) sehingga bertumpuk)
 * ketika luas total kotak berikut celah GAP_X/GAP_Y melebihi ruang bebas [leftSafe, rightSafe] ×
 * [topSafe, bottomSafe] atau ketika celah yang tersisa lebih sempit dari ukuran kartu pada semua
 * kandidat X yang diperiksa.
 */
let lastClusterLayoutKey = ''; let cachedClusterTransforms = [];
const layoutStats = { runs: 0, totalMs: 0, maxMs: 0, lastMs: 0, items: 0 };
function clearClusterLeaders() { if (leaderSvg) leaderSvg.textContent = ''; lastClusterLayoutKey = ''; cachedClusterTransforms = []; }
function layoutClusterLabels() {
  const host = $('canvas-host'); if (!camera || !host) return;
  if (state.mode !== 'cluster' || state.view !== '3d') { if (lastClusterLayoutKey) clearClusterLeaders(); return; }
  const W = host.clientWidth, H = host.clientHeight; if (!W || !H) return;
  const stageRect = $('stage').getBoundingClientRect();
  let topSafe = 8;
  const rulerEl = $('place-ruler');
  if (window.innerWidth <= 900 && rulerEl && !rulerEl.hidden) {
    topSafe = Math.max(topSafe, Math.ceil(rulerEl.getBoundingClientRect().bottom - stageRect.top) + 6);
  } else {
    for (const it of rulerItems) {
      if (it.el.style.display === 'none') continue;
      const rr = it.el.getBoundingClientRect();
      topSafe = Math.max(topSafe, Math.ceil(rr.bottom - stageRect.top) + 6);
    }
  }
  const me = camera.matrixWorldInverse.elements, pe = camera.projectionMatrix.elements;
  const key = [
    W, H, topSafe, state.year, state.focus || '', cardObjs.length, allianceObjs.length,
    me[0].toFixed(3), me[4].toFixed(3), me[8].toFixed(3), me[12].toFixed(2),
    me[1].toFixed(3), me[5].toFixed(3), me[9].toFixed(3), me[13].toFixed(2),
    me[2].toFixed(3), me[6].toFixed(3), me[10].toFixed(3), me[14].toFixed(2),
    pe[0].toFixed(3), pe[5].toFixed(3)
  ].join('|');
  if (key === lastClusterLayoutKey) { for (const t of cachedClusterTransforms) t.el.style.transform = t.tf; return; }
  const t0 = performance.now();
  const narrow = window.innerWidth <= 900;
  const leftSafe = narrow ? 4 : 6, rightSafe = W - (narrow ? 4 : 6), bottomSafe = H - (narrow ? 44 : 40);
  const GAP_X0 = narrow ? 4 : 6, GAP_Y0 = narrow ? 3 : 5;
  let GAP_X = GAP_X0, GAP_Y = GAP_Y0;
  const v = new THREE.Vector3(); const items = [];
  const collect = (list, kind) => {
    for (const o of list) {
      const el = o.element; if (!el || el.style.display === 'none') continue;
      const w = el.offsetWidth, h = el.offsetHeight; if (!w || !h) continue;
      const anchor3 = o.userData?.anchor || o.position;
      v.copy(anchor3).project(camera); if (v.z < -1 || v.z > 1) continue;
      const ax = (v.x * 0.5 + 0.5) * W, ay = (-v.y * 0.5 + 0.5) * H;
      const ty = kind === 'al' ? ay - 6 : (o.userData?.pf ? ay : ay + 12);
      items.push({ el, kind, sec: !!o.userData?.sec, ax, ay, tx: ax, ty, w, h });
    }
  };
  collect(allianceObjs, 'al'); collect(cardObjs, 'card');
  const medY = items.length ? items.map((i) => i.ay).sort((a, b) => a - b)[Math.floor(items.length / 2)] : H / 2;
  items.sort((a, b) => {
    const aFar = Math.abs(a.ay - medY) > 45 ? 0 : 1, bFar = Math.abs(b.ay - medY) > 45 ? 0 : 1;
    if (aFar !== bFar) return aFar - bFar;
    if (a.kind !== b.kind) return a.kind === 'card' ? -1 : 1;
    return a.ax - b.ax || a.ay - b.ay;
  });
  let placed = [];
  const clamp = (val, lo, hi) => (lo <= hi ? Math.max(lo, Math.min(hi, val)) : (lo + hi) / 2);
  const bestYAtX = (cx, targetY, w, h, minY, maxY) => {
    const xL = cx - w / 2 - GAP_X, xR = cx + w / 2 + GAP_X;
    const blocked = [];
    for (const p of placed) if (xL < p.right && p.left < xR) blocked.push([p.top - GAP_Y - h / 2, p.bottom + GAP_Y + h / 2]);
    if (!blocked.length) return clamp(targetY, minY, maxY);
    blocked.sort((a, b) => a[0] - b[0]);
    const merged = [blocked[0]];
    for (let i = 1; i < blocked.length; i++) {
      const last = merged[merged.length - 1];
      if (blocked[i][0] <= last[1]) last[1] = Math.max(last[1], blocked[i][1]); else merged.push(blocked[i]);
    }
    let cur = minY, bestY = null, bestDist = Infinity;
    const consider = (lo, hi) => {
      if (lo > hi) return;
      const cy = clamp(targetY, lo, hi); const dist = Math.abs(cy - targetY);
      if (dist < bestDist) { bestDist = dist; bestY = cy; }
    };
    for (const [b0, b1] of merged) {
      if (b1 < minY) continue;
      if (b0 > maxY) break;
      consider(cur, Math.min(maxY, b0)); cur = Math.max(cur, b1);
    }
    consider(cur, maxY);
    return bestY;
  };
  cachedClusterTransforms = []; const lines = [];
  // Putaran penempatan: bila ada kartu yang tidak mendapat celah (best === null), ulangi dengan kisi kandidat lebih rapat, kartu terbesar lebih dulu, dan jarak lebih kecil;
  // hasil dengan kegagalan paling sedikit dipakai. Pada tata letak yang sudah lolos, hasil putaran pertama tidak berubah.
  const placeAll = (order, stepXv, gx, gy) => {
    GAP_X = gx; GAP_Y = gy; placed = []; const out = []; let failed = 0;
    for (const it of order) {
      const minX = leftSafe + it.w / 2, maxX = rightSafe - it.w / 2;
      const minY = topSafe + it.h / 2, maxY = bottomSafe - it.h / 2;
      const tx = clamp(it.tx, minX, maxX), ty = clamp(it.ty, minY, maxY);
      const candXs = new Set([Math.round(tx), Math.ceil(minX), Math.floor(maxX)]);
      for (let d = narrow ? Math.min(10, stepXv) : Math.min(18, stepXv); d <= W; d += stepXv) {
        candXs.add(Math.round(clamp(tx - d, minX, maxX)));
        candXs.add(Math.round(clamp(tx + d, minX, maxX)));
      }
      for (const p of placed) {
        const rEdge = p.right + GAP_X + it.w / 2, lEdge = p.left - GAP_X - it.w / 2;
        if (rEdge >= minX && rEdge <= maxX) candXs.add(Math.ceil(rEdge));
        if (lEdge >= minX && lEdge <= maxX) candXs.add(Math.floor(lEdge));
      }
      let best = null;
    for (const cx of candXs) {
      const cy = bestYAtX(cx, ty, it.w, it.h, minY, maxY);
      if (cy === null) continue;
      const cost = Math.abs(cx - tx) * 1.85 + Math.abs(cy - ty);
      if (!best || cost < best.cost) best = { cx, cy, cost };
    }
      if (!best) failed++;
      const rx = Math.round(best ? best.cx : tx), ry = Math.round(best ? best.cy : ty);
      placed.push({ left: rx - it.w / 2, right: rx + it.w / 2, top: ry - it.h / 2, bottom: ry + it.h / 2 });
      out.push({ it, rx, ry });
    }
    return { out, failed };
  };
  const bigFirst = [...items].sort((a, b) => b.w * b.h - a.w * a.h);
  const passes = [
    () => placeAll(items, narrow ? 12 : 22, GAP_X0, GAP_Y0),
    () => placeAll(items, 8, GAP_X0, GAP_Y0),
    () => placeAll(bigFirst, 6, GAP_X0, GAP_Y0),
    () => placeAll(bigFirst, 5, Math.max(2, GAP_X0 - 3), Math.max(1, GAP_Y0 - 2)),
  ];
  let result = null;
  for (const run of passes) { const r = run(); if (!result || r.failed < result.failed) result = r; if (result.failed === 0) break; }
  for (const { it, rx, ry } of result.out) {
    const tf = `translate(-50%, -50%) translate(${rx}px, ${ry}px)`;
    it.el.style.transform = tf; it.el.dataset.ax = it.ax.toFixed(1); it.el.dataset.ay = it.ay.toFixed(1); cachedClusterTransforms.push({ el: it.el, tf });
    if (Math.hypot(rx - it.ax, ry - it.ay) > 10 && it.ax >= 0 && it.ax <= W && it.ay >= 0 && it.ay <= H) {
      const ex = Math.max(rx - it.w / 2, Math.min(rx + it.w / 2, it.ax));
      const ey = Math.max(ry - it.h / 2, Math.min(ry + it.h / 2, it.ay));
      const cls = it.kind === 'al' ? (it.sec ? 'leader al sec' : 'leader al') : 'leader';
      lines.push(`<line class="${cls}" x1="${it.ax.toFixed(1)}" y1="${it.ay.toFixed(1)}" x2="${ex.toFixed(1)}" y2="${ey.toFixed(1)}"/><circle class="${cls}" cx="${it.ax.toFixed(1)}" cy="${it.ay.toFixed(1)}" r="2"/>`);
    }
  }
  if (leaderSvg) leaderSvg.innerHTML = lines.join('');
  lastClusterLayoutKey = key;
  const dt = performance.now() - t0;
  const st = window.adatViz?.layoutStats || layoutStats;
  st.runs += 1; st.totalMs += dt; if (dt > st.maxMs) st.maxMs = dt; st.lastMs = dt; st.items = items.length;
}
function focusRulerGroup(sp) { const t = controls.target; const dx = sp.x - t.x; camera.position.x += dx; t.x += dx; controls.update(); syncPanSlider(); declutterKey = ''; }
// Geser ke kiri/kanan (bidang layar) dan penggeser posisi; tidak mengubah tahun atau pilihan.
function panY(dy) { if (!camera) return; camera.position.y += dy; controls.target.y += dy; controls.update(); }
function panX(dx) { if (!camera) return; const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0).setY(0).normalize(); camera.position.addScaledVector(right, dx); controls.target.addScaledVector(right, dx); controls.update(); syncPanSlider(); }
function syncPanBounds() {
  const s0 = $('pan-slider');
  if (!s0) return;
  if (state.mode === 'cluster') { s0.min = '-20'; s0.max = '115'; }
  else if (state.bounds) { s0.min = String(Math.floor(state.bounds.xmin)); s0.max = String(Math.ceil(state.bounds.xmax)); }
  syncPanSlider();
}
function syncPanSlider() { const s0 = $('pan-slider'); if (s0 && controls) s0.value = String(Math.round(controls.target.x)); }

function buildCluster() {
  const d = state.data; clusterGroup = new THREE.Group(); clusterGroup.visible = false; scene.add(clusterGroup);
  const coast = new THREE.Color(css('--local')); const inland = new THREE.Color(css('--sec'));
  for (const pl of d.places) {
    if ((pl.n_attestations + pl.n_holders + (pl.n_graf_v2 || 0)) === 0) continue;
    const col = pl.lane_z <= -16 ? new THREE.Color(css('--oth')) : pl.lane_z < 0 ? inland : coast;
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.2, 0.12, 32), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.18 }));
    disc.position.set(pl.slot_x, -0.7, pl.lane_z); clusterGroup.add(disc);
    const top = (pl.last_year ?? d.years.max) - d.years.min;
    clusterGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(pl.slot_x, -0.7, pl.lane_z), new THREE.Vector3(pl.slot_x, top + 1, pl.lane_z)]),
      new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.25 })));
    clusterGroup.add(label(pl.label, 'group', new THREE.Vector3(pl.slot_x, -2.2, pl.lane_z)));
  }
  for (const an of d.polity_anchors.filter((x) => ['ACEH', 'VOC', 'OTHER', 'JAMBI', 'BANTEN'].includes(x.polity))) {
    const m0 = new THREE.Mesh(new THREE.OctahedronGeometry(1.1), new THREE.MeshStandardMaterial({ color: an.polity === 'ACEH' ? css('--mar') : an.polity === 'VOC' ? css('--sib') : css('--oth'), transparent: true, opacity: 0.85 }));
    m0.position.set(an.x, -0.7, an.z); clusterGroup.add(m0); clusterGroup.add(label(an.label, 'group', new THREE.Vector3(an.x, -2.6, an.z)));
  }
  const ancMap = new Map(d.polity_anchors.map((x) => [x.polity, x]));
  const byYear = new Map(); for (const e of d.alliance_edges) { if (!byYear.has(e.year)) byYear.set(e.year, []); byYear.get(e.year).push(e); }
  for (const e of d.alliance_edges) {
    const a0 = ancMap.get(e.from), b0 = ancMap.get(e.to); if (!a0 || !b0) continue;
    const grp = byYear.get(e.year), k = grp.indexOf(e), n = grp.length;
    const dy = (k - (n - 1) / 2) * 3.2;                               // tepi sewaktu dijenjangkan ke atas-bawah agar label tidak bertumpuk
    const A = new THREE.Vector3(a0.x, e.y + dy, a0.z), B = new THREE.Vector3(b0.x, e.y + dy, b0.z);
    const mid = A.clone().add(B).multiplyScalar(0.5); mid.z += 6 + k * 3 + A.distanceTo(B) * 0.08;
    const color = css(AL_COLOR[e.kind] || '--muted'); const sec = e.layer === 'SEKUNDER';
    const mat = sec ? new THREE.LineDashedMaterial({ color, dashSize: 0.8, gapSize: 0.5 }) : new THREE.LineBasicMaterial({ color });
    const ln = new THREE.Line(new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(A, mid, B).getPoints(24)), mat); ln.computeLineDistances(); clusterGroup.add(ln);
    const el = document.createElement('div'); el.className = 'label card mini al' + (sec ? ' sec' : ''); el.textContent = `${e.year} ${AL_KIND[e.kind] || e.kind}`; el.title = e.label; el.tabIndex = 0;
    const show = () => openRightPanel(null, renderAlliance(e), true);
    el.addEventListener('click', show); el.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') show(); });
    const o = new CSS2DObject(el); o.position.copy(mid); o.position.y += 0.9; o.userData = { anchor: mid.clone(), sec }; clusterGroup.add(o); allianceObjs.push(o);
  }
  const m = new THREE.Matrix4();
  cAtt = new THREE.InstancedMesh(new THREE.TetrahedronGeometry(0.28), new THREE.MeshStandardMaterial({ color: 0xffffff }), Math.max(1, d.attestations.length));
  d.attestations.forEach((a, i) => { m.makeTranslation(a.cluster.x, a.cluster.y, a.cluster.z); cAtt.setMatrixAt(i, m); cAtt.setColorAt(i, new THREE.Color(attColor(a, false))); });
  cAtt.userData = { kind: 'c-att' }; clusterGroup.add(cAtt); pickables.push(cAtt);
  cHold = new THREE.InstancedMesh(new THREE.SphereGeometry(0.42, 16, 12), new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.9 }), Math.max(1, d.holders.length));
  d.holders.forEach((h, i) => { m.makeTranslation(h.cluster.x, h.cluster.y, h.cluster.z); cHold.setMatrixAt(i, m); cHold.setColorAt(i, new THREE.Color(holderLayer(h) === 'LOCAL_GELAR' ? css('--local') : css('--l1'))); });
  cHold.userData = { kind: 'c-hold' }; cHold.visible = false; clusterGroup.add(cHold);
  cHoldSprites = new THREE.Group();
  const cellIdx = new Map();
  d.holders.forEach((h) => {
    const ckey = `${h.place_id}|${h.period[0]}`;
    const k = cellIdx.get(ckey) || 0;
    cellIdx.set(ckey, k + 1);
    const pl = d.plById.get(h.place_id);
    const bx = pl ? pl.slot_x : h.cluster.x;
    const bz = pl ? pl.lane_z : h.cluster.z;
    const rad = k === 0 ? 0 : Math.min(4.2, 1.15 * Math.sqrt(k));
    const ang = k * 2.39996;
    const sx = bx + rad * Math.cos(ang);
    const sz = bz + rad * Math.sin(ang);
    const role = classifyGeniRole(h);
    const mat = new THREE.SpriteMaterial({ map: makeGeniSpriteTexture(THREE, role), transparent: true, opacity: 0.92, depthTest: true });
    const sp = new THREE.Sprite(mat);
    sp.position.set(sx, h.cluster.y, sz);
    sp.scale.setScalar(2.0);
    sp.userData = { kind: 'holder', id: h.id, role, sx, sz };
    cHoldSprites.add(sp);
    pickables.push(sp);
    spriteObj.set(h.id, sp);
  });
  clusterGroup.add(cHoldSprites);
  eraBandsGroup = new THREE.Group();
  for (const eb of ERA_BANDS) {
    const ey = eb.year - d.years.min;
    const pts = [new THREE.Vector3(-24, ey, 4), new THREE.Vector3(154, ey, 4)];
    const ln = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineDashedMaterial({ color: eb.color, dashSize: 2.2, gapSize: 1.4, transparent: true, opacity: 0.55 }));
    ln.computeLineDistances();
    eraBandsGroup.add(ln);
    const lb = label(eb.label, 'era-band', new THREE.Vector3(-25, ey + 0.6, 4));
    lb.element.style.borderLeft = `3px solid ${eb.color}`;
    eraBandsGroup.add(lb);
  }
  clusterGroup.add(eraBandsGroup);
  const gv2List = d.graph_v2_cluster_nodes || [];
  if (gv2List.length) {
    cGv2 = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(0.38), new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.88 }), gv2List.length);
    gv2List.forEach((g, i) => { m.makeTranslation(g.cluster.x, g.cluster.y, g.cluster.z); cGv2.setMatrixAt(i, m); cGv2.setColorAt(i, new THREE.Color(TIER_COLORS[g.epistemic_tier] || '#4a5568')); });
    cGv2.userData = { kind: 'c-gv2' }; clusterGroup.add(cGv2); pickables.push(cGv2);
  }
  // garis antar anggota klaster: kerabat (dan nanti relasi politik); alias/eksonim tidak digambar pada mode ini
  const cpos = (id) => { const h = d.hById.get(id); if (h) return h.cluster; const a = d.aById.get(id); return a ? a.cluster : null; };
  for (const e of d.edges) {
    if (e.type !== 'KIN' && e.type !== 'CANDIDATE_SAME_HOLDER') continue;
    const a = cpos(e.from); const b = cpos(e.to); if (!a || !b) continue;
    const A = new THREE.Vector3(a.x, a.y, a.z); const B = new THREE.Vector3(b.x, b.y, b.z); const mid = A.clone().add(B).multiplyScalar(0.5); mid.z += 3 + A.distanceTo(B) * 0.08;
    const geo = new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(A, mid, B).getPoints(28));
    let mat;
    if (e.type === 'KIN') { const color = css(REL_COLOR[e.relation_type] || '--oth'); const op = { HIGH: 1, MEDIUM: 0.8, LOW: 0.5 }[e.confidence] ?? 0.6;
      mat = e.confidence === 'LOW' ? new THREE.LineDashedMaterial({ color, dashSize: 0.5, gapSize: 0.3, transparent: true, opacity: op }) : new THREE.LineBasicMaterial({ color, transparent: true, opacity: op }); }
    else mat = new THREE.LineDashedMaterial({ color: css('--muted'), dashSize: 0.12, gapSize: 0.25, transparent: true, opacity: 0.9 });
    const line = new THREE.Line(geo, mat); line.computeLineDistances(); line.userData = { kind: 'edge', id: e.id }; clusterGroup.add(line); pickables.push(line); clusterEdges.push({ line, e });
  }
}
function closeMapRanjiPopover() {
  const pop = $('map-ranji-popover');
  if (pop) pop.hidden = true;
}
function openMapRanjiPopover(regionId, highlightHid = null) {
  const pop = $('map-ranji-popover');
  if (!pop || !state.data) return;
  if (!popGeniView) {
    popGeniView = createGeniTreeView(pop, state.data, {
      onSelectHolder: (hid) => focus(hid, true),
      onClose: () => closeMapRanjiPopover(),
      onExpandFull: (rid) => {
        closeMapRanjiPopover();
        setMode('geni', true);
        if (rid) geniView?.selectRegion(rid);
      },
      onCrossRegionJump: (fromReg, toReg, targetHid, bridgeId) => {
        // Sorot busur penghubung di Peta Sumatera 3D di latar, lalu buka wilayah tujuan di popover!
        const b = mapView?.highlightRegionPair(fromReg, toReg) || (bridgeId ? mapView?.bridgeById.get(bridgeId) : null);
        if (b) {
          openRightPanel(null, renderBridgePanel(b), true);
          wirePanelLinks();
          $('panel-body').querySelectorAll('[data-open-region]').forEach((btn) => btn.addEventListener('click', () => openMapRanjiPopover(btn.dataset.openRegion)));
        }
        openMapRanjiPopover(toReg, targetHid || null);
        if (targetHid) focus(targetHid, true);
      },
      onSelectTamboInst: (inst) => { openRightPanel(null, renderTamboInstPanel(inst), true); wirePanelLinks(); },
      onSelectTamboLink: (lk) => { openRightPanel(null, renderTamboLinkPanel(lk), true); wirePanelLinks(); },
    }, state.mathPack, { embedded: true });
  }
  pop.hidden = false;
  requestAnimationFrame(() => {
    popGeniView.selectRegion(regionId, highlightHid);
    if (state.year != null) popGeniView.setYear(state.year);
  });
}
function ensureMapView() {
  if (mapView || !state.data || !state.mathPack?.sumatra_map) return;
  const mh = $('map-libre-mount') || $('map-host');
  if (!mh) return;
  mapView = createSumatraMapLibre3D(mh, state.data, state.mathPack, {
    onSelectRegion: (reg) => {
      // Tetap di atas Peta Sumatera 3D -> buka Floating Ranji Popover besar + ringkasan wilayah di panel kanan
      openMapRanjiPopover(reg.id);
      openRightPanel(null, renderRegionPanel(reg), true);
      wirePanelLinks();
      $('btn-open-region-tree')?.addEventListener('click', () => { closeMapRanjiPopover(); setMode('geni', true); geniView?.selectRegion(reg.id); });
      $('btn-reset-region')?.addEventListener('click', () => { closeMapRanjiPopover(); mapView?.fitAll(); });
      $('panel-body').querySelectorAll('[data-open-bridge]').forEach((b) => b.addEventListener('click', () => focusBridge(b.dataset.openBridge)));
    },
    onSelectBridge: (b) => {
      if (!b) return;
      openRightPanel(null, renderBridgePanel(b), true);
      wirePanelLinks();
      $('panel-body').querySelectorAll('[data-open-region]').forEach((btn) => btn.addEventListener('click', () => {
        mapView?.focusRegion(btn.dataset.openRegion);
        openMapRanjiPopover(btn.dataset.openRegion);
      }));
    },
    onSelectTamboInst: (inst) => { openRightPanel(null, renderTamboInstPanel(inst), true); wirePanelLinks(); },
    onSelectTamboLink: (lk) => { openRightPanel(null, renderTamboLinkPanel(lk), true); wirePanelLinks(); },
    onBackgroundClick: () => closeMapRanjiPopover(),
    onZoomChange: (pct) => { const zp = $('zoom-pct'); if (zp && state.mode === 'cluster') zp.textContent = `${pct}%`; },
  });
}
function ensureGeniView() {
  if (geniView || !state.data) return;
  const gh = $('geni-host');
  if (!gh) return;
  geniView = createGeniTreeView(gh, state.data, {
    onSelectHolder: (hid) => focus(hid, true),
    onSelectTamboInst: (inst) => { openRightPanel(null, renderTamboInstPanel(inst), true); wirePanelLinks(); },
    onSelectTamboLink: (lk) => { openRightPanel(null, renderTamboLinkPanel(lk), true); wirePanelLinks(); },
    onZoomChange: (pct) => { const zp = $('zoom-pct'); if (zp && state.mode === 'geni') zp.textContent = `${pct}%`; },
    onBackToMap: () => setMode('cluster', true),
    onCrossRegionJump: (_fromReg, toReg, targetHid) => {
      geniView?.selectRegion(toReg, targetHid || null);
      if (targetHid) focus(targetHid, true);
    },
  }, state.mathPack);
  if (state.year != null) geniView.setYear(state.year);
}
function updateZoomReadout() {
  const zp = $('zoom-pct');
  if (!zp) return;
  if (state.mode === 'geni' && geniView) {
    zp.textContent = `${geniView.getZoomPct()}%`;
  } else if (state.mode === 'cluster' && mapView) {
    zp.textContent = `${mapView.getZoomPct()}%`;
  } else if (camera && controls) {
    const dist = Math.max(1, camera.position.distanceTo(controls.target));
    zp.textContent = `${Math.round((baseZoomDist / dist) * 100)}%`;
  }
}
function setMode(mode, push = true) {
  const isGeni = mode === 'geni';
  const isMap = mode === 'cluster';
  state.mode = isGeni ? 'geni' : isMap ? 'cluster' : 'title';
  document.querySelectorAll('[data-mode]').forEach((b) => b.classList.toggle('active', b.dataset.mode === state.mode));
  document.querySelector('.sidebar')?.classList.toggle('cluster-first', state.mode === 'cluster');
  if (!isGeni && state.view !== '3d' && state.webgl) setView('3d', false);
  if (isGeni && state.view !== '3d') {
    $('table-host').hidden = true;
    $('offices-host').hidden = true;
    state.view = '3d';
  }
  const useMapLibre = isMap && !!window.maplibregl && !!state.mathPack?.sumatra_map;
  if (useMapLibre) ensureMapView();
  const gh = $('geni-host');
  const mh = $('map-host');
  const ch = $('canvas-host');
  const ruler = $('place-ruler');
  const pan = document.querySelector('.pan-bar');
  const presets = $('seg-cam-presets');
  const hint = $('hint');
  if (gh) gh.hidden = !isGeni;
  if (mh) mh.hidden = !useMapLibre;
  if (ch) ch.hidden = isGeni || useMapLibre;
  if (ruler) ruler.hidden = isGeni || useMapLibre;
  if (pan) pan.hidden = isGeni || useMapLibre;
  if (presets) presets.hidden = isGeni;
  if (hint) hint.hidden = isGeni || useMapLibre;
  const qf = $('quick-focus-bar');
  if (qf) qf.hidden = isGeni;
  const mc = $('math-ctrl-bar');
  if (mc) mc.hidden = !isMap;
  const ab = $('awam-bar');
  if (ab) ab.hidden = isGeni || state.audience !== 'awam';
  const cam = document.querySelector('.cam-bar');
  if (cam) cam.hidden = false;
  if (isGeni) {
    ensureGeniView();
    requestAnimationFrame(() => { geniView?.fit(); updateZoomReadout(); });
  } else if (useMapLibre) {
    requestAnimationFrame(() => { mapView?.resize(); updateZoomReadout(); });
    highlight();
  } else {
    rulerKey = '';
    syncPanBounds();
    if (camera) {
      preset(state.preset || 'depan');
      baseZoomDist = Math.max(20, camera.position.distanceTo(controls.target));
    }
    highlight();
    updateZoomReadout();
  }
  if (push) syncUrl();
}
function attColor(a, active) {
  const base = a.layer === 'L1_VOC_TERM' ? css('--l1') : a.layer === 'LOCAL_FORMULA' ? css('--local') : css('--oth');
  return active ? base : new THREE.Color(base).lerp(new THREE.Color(css('--bg')), 0.55).getStyle();
}
function label(text, cls, pos) { const el = document.createElement('div'); el.className = 'label ' + cls; el.textContent = text; const o = new CSS2DObject(el); o.position.copy(pos); return o; }
function titleFrameForYear(y) {
  const d = state.data;
  if (state.allNames) {
    return { xmin: state.bounds.xmin, xmax: state.bounds.xmax, cy: (d.span.min + d.span.max) / 2 - d.years.min };
  }
  const tb = state.titledBounds || state.bounds;
  const titledMax = tb.xmax;
  const actH = d.holders.filter((h) => h.period[0] <= y && y <= h.period[1]);
  const nearH = d.holders.filter((h) => h.period[0] - 2 <= y && y <= h.period[1] + 2);
  const attY = state.layers.has('ATTEST') ? d.attestations.filter((a) => a.year === y) : [];
  const z1Act = actH.filter((h) => h.x <= titledMax);
  const z2Act = actH.filter((h) => h.x > titledMax);
  const z1Near = nearH.filter((h) => h.x <= titledMax);
  const z2Near = nearH.filter((h) => h.x > titledMax);
  const z1AttCount = attY.filter((a) => a.x <= titledMax).length;
  const z1Count = z1Near.length + z1AttCount;
  let xmin, xmax;
  if (z1Count === 0 && z2Near.length === 0) {
    xmin = tb.xmin; xmax = tb.xmax;
  } else if ((z2Act.length === 0 && (z1Count > 0 || z2Near.length === 0)) || (z1Count >= 4 && z1Count > z2Near.length * 2)) {
    const z1Xs = [...z1Near.map((h) => h.x), ...attY.filter((a) => a.x <= titledMax).map((a) => a.x)];
    xmin = Math.min(tb.xmin, ...(z1Xs.length ? z1Xs : [tb.xmin]));
    xmax = Math.max(tb.xmax, ...(z1Xs.length ? z1Xs : [tb.xmax]));
  } else if (z1Act.length === 0 && z1Near.length === 0) {
    const xs = (z2Act.length ? z2Act : z2Near).map((h) => h.x);
    xmin = Math.min(...xs) - 8; xmax = Math.max(...xs) + 8;
  } else {
    const xs = (actH.length ? actH : nearH).map((h) => h.x);
    xmin = Math.min(...xs) - 8; xmax = Math.max(...xs) + 8;
  }
  if (xmax - xmin < 70) {
    const mid = (xmin + xmax) / 2;
    xmin = mid - 35; xmax = mid + 35;
  }
  return { xmin, xmax, cy: (y ?? 1663) - d.years.min };
}
function preset(name) {
  state.preset = name;
  if (state.mode === 'cluster' && mapView) {
    mapView.setPreset(name);
    document.querySelectorAll('[data-preset]').forEach((b) => b.classList.toggle('active', b.dataset.preset === name));
    return;
  }
  if (!camera) return; const d = state.data;
  if (state.mode === 'cluster') {
    if (mathCluster && state.mathPack?.sumatra_map) {
      const anyOpen = mathCluster.expandedRegions?.size > 0;
      const cy = anyOpen ? 22 : 4;
      const presets = {
        depan: { tgt: [0, cy, -6], pos: [0, anyOpen ? 76 : 92, anyOpen ? 124 : 118] },
        samping: { tgt: [0, cy + 10, -4], pos: [128, 44, 26] },
        miring: { tgt: [0, 4, -6], pos: [-10, 148, 48] },
      };
      const pr = presets[name] || presets.depan;
      flyTo(new THREE.Vector3(...pr.tgt), new THREE.Vector3(...pr.pos), 420);
      syncPanSlider(); declutterKey = '';
    } else {
      const { xmin, xmax } = { xmin: -18, xmax: 156 };
      const cx = (xmin + xmax) / 2;
      const cy = mathCluster ? mathCluster.yearToY(1705) : ((d.span.min + d.span.max) / 2 - d.years.min);
      const cz = -4; const span = xmax - xmin;
      const pos = { depan: [cx, cy + 6, span * 0.88 + 14], samping: [xmax + span * 0.65, cy + 8, cz + 6], miring: [cx + span * 0.45, cy + span * 0.35, span * 0.68] }[name] || [cx, cy, 60];
      flyTo(new THREE.Vector3(cx, cy, cz), new THREE.Vector3(...pos), 340);
      syncPanSlider(); declutterKey = '';
    }
  } else {
    const { xmin, xmax, cy } = titleFrameForYear(state.year ?? 1663);
    const cx = (xmin + xmax) / 2; const cz = (d.layout.z_local + d.layout.z_exonym) / 2;
    const span = xmax - xmin;
    const halfFov = (camera.fov * Math.PI) / 360;
    const aspect = Math.max(0.65, camera.aspect || 1.33);
    const dist = Math.max(48, (span * 0.56) / (Math.tan(halfFov) * aspect) + 8);
    const pos = span > 160
      ? ({ depan: [cx, cy + 4, span * 0.95 + 12], samping: [xmax + span * 0.75, cy + 6, cz + 6], miring: [cx + span * 0.55, cy + span * 0.45, span * 0.75] }[name] || [cx, cy, dist])
      : ({ depan: [cx, cy + 4, dist], samping: [xmax + dist * 0.65, cy + 6, cz + 6], miring: [cx + dist * 0.45, cy + dist * 0.35, dist * 0.72] }[name] || [cx, cy, dist]);
    camera.position.set(...pos); controls.target.set(cx, cy, cz); controls.update();
    syncPanSlider(); declutterKey = '';
  }
  document.querySelectorAll('[data-preset]').forEach((b) => b.classList.toggle('active', b.dataset.preset === name));
}
function zoom(f) {
  if (state.mode === 'geni' && geniView) {
    if (f < 1) geniView.zoomIn();
    else geniView.zoomOut();
    updateZoomReadout();
    return;
  }
  if (state.mode === 'cluster' && mapView) {
    if (f < 1) mapView.zoomIn();
    else mapView.zoomOut();
    updateZoomReadout();
    return;
  }
  if (!camera) return;
  const v = camera.position.clone().sub(controls.target).multiplyScalar(f);
  const len = Math.max(10, Math.min(280, v.length()));
  v.setLength(len);
  camera.position.copy(controls.target.clone().add(v));
  controls.update();
  updateZoomReadout();
  requestRender();
}
function onResize() {
  if (mapView && state.mode === 'cluster') mapView.resize();
  const host = $('canvas-host'); if (!camera || !host.clientWidth) return;
  camera.aspect = host.clientWidth / host.clientHeight; camera.updateProjectionMatrix();
  renderer.setSize(host.clientWidth, host.clientHeight); labelRenderer.setSize(host.clientWidth, host.clientHeight);
  lastClusterLayoutKey = '';
  declutterKey = '';
}
function pick(ev) {
  const r = renderer.domElement.getBoundingClientRect();
  pointer.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  if (state.mode === 'cluster' && mathCluster) {
    return mathCluster.pick(raycaster);
  }
  const hit = raycaster.intersectObjects(pickables.filter((o) => o.visible && (o.userData.kind !== 'c-att' && o.userData.kind !== 'c-gv2' || state.mode === 'cluster') && (state.mode === 'cluster' ? (o.userData.kind === 'c-att' || o.userData.kind === 'c-gv2' || o.userData.kind === 'edge' || o.userData.kind === 'holder') : o.userData.kind !== 'c-att' && o.userData.kind !== 'c-gv2')), false).find((i) => i.object.userData.id || i.object.userData.kind === 'attest' || i.object.userData.kind === 'c-att' || i.object.userData.kind === 'c-gv2');
  if (!hit) return null;
  if (hit.object.userData.kind === 'attest') return { kind: 'attest', id: state.data.attestations[hit.instanceId].id };
  if (hit.object.userData.kind === 'c-att') return { kind: 'attest', id: state.data.attestations[hit.instanceId].id };
  if (hit.object.userData.kind === 'c-gv2') return { kind: 'gv2', id: state.data.graph_v2_cluster_nodes[hit.instanceId].id };
  return hit.object.userData;
}
function onMoveThrottled(ev) {
  pendingMoveEv = ev;
  if (hoverRaf) return;
  hoverRaf = requestAnimationFrame(() => {
    hoverRaf = 0;
    if (pendingMoveEv) onMove(pendingMoveEv);
  });
}
function onMove(ev) {
  const u = pick(ev); const tip = $('hover');
  if (state.mode === 'cluster' && mathCluster) {
    mathCluster.setHoverEgo(u?.kind === 'holder' ? u.id : null);
    requestRender();
  }
  if (!u) { tip.hidden = true; renderer.domElement.style.cursor = ''; return; }
  renderer.domElement.style.cursor = 'pointer'; const d = state.data; const r = $('canvas-host').getBoundingClientRect();
  if (u.kind === 'region') {
    const reg = u.region;
    tip.innerHTML = `<div class="geni-hover"><div><strong>${esc(reg.label)}</strong><br><small style="color:${reg.color}">${reg.n_holders} pemegang · ${reg.year_min}–${reg.year_max} · klik untuk fokus wilayah</small></div></div>`;
  } else if (u.kind === 'bridge') {
    const b = u.bridge;
    const ra = mathCluster?.regionById?.get(b.from_region)?.short || b.from_region;
    const rb = mathCluster?.regionById?.get(b.to_region)?.short || b.to_region;
    tip.innerHTML = `<div class="geni-hover"><div><strong>Jembatan ${esc(ra)} ↔ ${esc(rb)}</strong><br><small style="color:#db2777">${b.kin_count} kerabat · ${b.mobility_count} kandidat · klik untuk kutipan</small></div></div>`;
  } else if (u.kind === 'supernode') {
    const cl = u.cluster;
    const pl = d.plById.get(cl.place_id)?.label || cl.place_id;
    tip.innerHTML = `<div class="geni-hover"><div><strong>Klaster Isolat · ${esc(pl)}</strong><br><small style="color:#0d9488">${cl.n} pemegang · ${cl.year_min}–${cl.year_max} · klik untuk membuka daftar</small></div></div>`;
  } else if (u.kind === 'holder') {
    const h = d.hById.get(u.id);
    const roleId = classifyGeniRole(h);
    const role = GENI_ROLES[roleId];
    const m = state.mathPack?.holders_math3d?.[h.id];
    const trkTxt = m?.track_id ? ` · ${m.track_id}` : '';
    tip.innerHTML = `<div class="geni-hover">${geniAvatarSvg(roleId, 28)}<div><strong>${esc(h.label)}</strong><br><small style="color:${role.color}">${esc(role.label)} · ${esc(periodText(h.period))}${esc(trkTxt)}</small></div></div>`;
  } else {
    tip.textContent = u.kind === 'attest' ? `${d.aById.get(u.id).actor} · ${d.aById.get(u.id).year} · ${d.aById.get(u.id).place}` : u.kind === 'gv2' ? `${d.gv2ById.get(u.id).label} (${d.gv2ById.get(u.id).year} · ${d.gv2ById.get(u.id).epistemic_tier})` : u.kind === 'title' ? d.tById.get(u.id).label + ' (garis gelar)' : (EDGE_LABEL[d.edges.find((e) => e.id === u.id).type] || u.id);
  }
  tip.style.left = Math.min($('stage').clientWidth - 260, ev.clientX - r.left + 12) + 'px';
  tip.style.top = ev.clientY - r.top + 12 + 'px';
  tip.hidden = false;
}
function renderSupernodePanel(cl) {
  const d = state.data;
  const pl = d.plById.get(cl.place_id)?.label || cl.place_id;
  const items = (cl.holder_ids || []).map((hid) => {
    const h = d.hById.get(hid);
    return h ? `<li><a href="#" data-focus="${esc(h.id)}">${periodText(h.period)} · ${esc(h.label)}</a></li>` : '';
  }).join('');
  return `<h2>Super-Node Isolat · ${esc(pl)}</h2>
    <p class="muted">Pengelompokan <i>Complete-Linkage</i> (rentang ≤ 10 thn) untuk mengurangi kepadatan visual 3D secara non-destruktif; setiap atestasi tetap terpisah.</p>
    <dl class="kv"><dt>ID Klaster</dt><dd>${esc(cl.id)}</dd><dt>Anggota</dt><dd>${cl.n} pemegang</dd><dt>Rentang</dt><dd>${cl.year_min}–${cl.year_max}</dd><dt>Jabatan/Kelompok</dt><dd>${esc(cl.role_key)}</dd></dl>
    <h3>Daftar Atestasi (${cl.n})</h3><ul>${items}</ul>`;
}
function renderRegionPanel(reg) {
  const d = state.data;
  const relBridges = (mathCluster?.bridges || []).filter(
    (b) => (b.from_region === reg.id || b.to_region === reg.id) && (b.kin_count + b.mobility_count > 0),
  );
  const bridgeHtml = relBridges.length
    ? relBridges.map((b) => {
        const oid = b.from_region === reg.id ? b.to_region : b.from_region;
        const other = mathCluster.regionById.get(oid);
        return `<button type="button" class="bridge-card-btn" data-open-bridge="${esc(b.id)}">
          <span><b>↔ ${esc(other?.short || oid)}</b></span>
          <span class="muted">${b.kin_count} kerabat · ${b.mobility_count} kandidat</span>
        </button>`;
      }).join('')
    : '<p class="muted">Belum ada sisi kerabat atau kandidat mobilitas lintas-wilayah dari gugus ini.</p>';
  const hItems = (reg.holder_ids || []).slice(0, 60).map((hid) => {
    const h = d.hById.get(hid);
    return h ? `<li><a href="#" data-focus="${esc(h.id)}">${periodText(h.period)} · ${esc(h.label)}</a></li>` : '';
  }).join('');
  return `<h2>Wilayah · ${esc(reg.label)}</h2>
    <dl class="kv"><dt>Koordinat Geografis</dt><dd>${reg.lat.toFixed(2)}°, ${reg.lon.toFixed(2)}°</dd>
    <dt>Pemegang Terpetakan</dt><dd>${reg.n_holders} pemegang (${reg.year_min}–${reg.year_max})</dd></dl>
    <p><button type="button" class="rp-jump" id="btn-open-region-tree">Buka Pohon Ranji ${esc(reg.short)} (Bebas Tumpukan)</button>
    <button type="button" class="rp-jump" id="btn-reset-region">← Seluruh Peta Sumatera</button></p>
    <h3>Jembatan Keterhubungan Lintas Wilayah (${relBridges.length})</h3>
    <div>${bridgeHtml}</div>
    <h3>Tokoh di Wilayah Ini (${reg.n_holders}${reg.n_holders > 60 ? ', menampilkan 60 pertama' : ''})</h3>
    <ul>${hItems}</ul>`;
}
function renderBridgePanel(b) {
  const d = state.data;
  const ra = mathCluster?.regionById?.get(b.from_region);
  const rb = mathCluster?.regionById?.get(b.to_region);
  const kinHtml = (b.kin_edges || []).map((k) => {
    const ha = d.hById.get(k.from);
    const hb = d.hById.get(k.to);
    const edgeObjFull = d.edges.find((x) => x.id === k.id);
    return `<div class="bridge-card">
      <div><b>${esc(REL_LABEL[k.rel] || k.rel)}</b>${k.term ? ` <span class="muted">(${esc(k.term)})</span>` : ''}</div>
      <div><a href="#" data-focus="${esc(k.from)}">${ha ? `${periodText(ha.period)} · ${esc(ha.label)}` : esc(k.from)}</a> ↔ <a href="#" data-focus="${esc(k.to)}">${hb ? `${periodText(hb.period)} · ${esc(hb.label)}` : esc(k.to)}</a></div>
      ${edgeObjFull?.quote ? `<blockquote lang="nl" style="margin:5px 0 0">“${esc(edgeObjFull.quote.slice(0, 220))}${edgeObjFull.quote.length > 220 ? '…' : ''}”<span class="loc">${esc(locText(edgeObjFull.locator))}</span></blockquote>` : ''}
    </div>`;
  }).join('');
  const mobHtml = (b.mobility_pairs || []).map((m) => {
    const ha = d.hById.get(m.holder_a);
    const hb = d.hById.get(m.holder_b);
    return `<li><a href="#" data-focus="${esc(m.holder_a)}">${ha ? `${periodText(ha.period)} · ${esc(ha.label)}` : esc(m.holder_a)}</a> ↔ <a href="#" data-focus="${esc(m.holder_b)}">${hb ? `${periodText(hb.period)} · ${esc(hb.label)}` : esc(m.holder_b)}</a> <span class="muted">(kandidat P=${Number(m.prob || 0).toFixed(2)})</span></li>`;
  }).join('');
  return `<h2>Jembatan ${esc(ra?.short || b.from_region)} ↔ ${esc(rb?.short || b.to_region)}</h2>
    <p class="muted">Menampilkan keterhubungan yang benar-benar tercatat antar kedua wilayah pada Peta Sumatera 3D.</p>
    <p><button type="button" class="rp-jump" data-open-region="${esc(b.from_region)}">Fokus ${esc(ra?.short || b.from_region)}</button>
    <button type="button" class="rp-jump" data-open-region="${esc(b.to_region)}">Fokus ${esc(rb?.short || b.to_region)}</button></p>
    <h3>Keterhubungan Kerabat (${b.kin_count})</h3>${kinHtml || '<p class="muted">Tidak ada sisi kerabat langsung antar kedua wilayah.</p>'}
    <h3>Kandidat Mobilitas / Pemegang Sama (${b.mobility_count})</h3>${mobHtml ? `<ul>${mobHtml}</ul>` : '<p class="muted">Tidak ada kandidat mobilitas tercatat.</p>'}`;
}
function renderTamboInstPanel(inst) {
  if (!inst) return '';
  const ep = inst.epistemic_layer === 'TAMBO_DAN_ARSIP' ? 'Tambo + Atestasi VOC' : 'Hanya Tambo / Tradisi Adat';
  return `<h2>◆ ${esc(inst.label)}</h2>
    <p class="warn">Lapis Pembanding Tambo / Adat (${esc(ep)}) — dipisahkan ketat dari simpul arsip sezaman VOC.</p>
    <dl>
      <dt>Kelompok</dt><dd>${esc(inst.group.replace(/_/g, ' '))}</dd>
      <dt>Peran adat</dt><dd>${esc(inst.role)}</dd>
      <dt>Uraian Tambo / Historiografi</dt><dd>${esc(inst.tambo_note)}</dd>
      <dt>Uji Silang Arsip VOC (Abad XVII–XVIII)</dt><dd>${esc(inst.voc_contrast)}</dd>
      <dt>Rujukan</dt><dd>${(inst.sources || []).map((s) => `<span class="badge">${esc(s)}</span>`).join(' ')}</dd>
    </dl>`;
}
function renderTamboLinkPanel(lk) {
  if (!lk) return '';
  return `<h2>⇢ ${esc(lk.label)}</h2>
    <p class="warn">Lapis Pembanding Tambo / Adat (${esc(lk.status_badge.replace(/_/g, ' '))}) — bukan sisi kekerabatan biologis arsip VOC.</p>
    <dl>
      <dt>Klaim Tambo / Historiografi</dt><dd>${esc(lk.tambo_claim)}</dd>
      <dt>Uji Silang Arsip VOC</dt><dd>${esc(lk.voc_evidence)}</dd>
      <dt>Rujukan</dt><dd>${(lk.sources || []).map((s) => `<span class="badge">${esc(s)}</span>`).join(' ')}</dd>
    </dl>`;
}
function renderTamboOverviewPanel() {
  const tl = state.mathPack?.tambo_adat_layer;
  if (!tl) return '<h2>Lapis Tambo / Adat</h2><p class="muted">Belum tersedia.</p>';
  const iRows = (tl.institutions || []).map((x) => `<li><b>◆ ${esc(x.label)}</b> <small class="muted">(${esc(x.epistemic_layer.replace(/_/g, ' '))})</small><br><small>${esc(x.voc_contrast)}</small></li>`).join('');
  const lRows = (tl.doctrine_links || []).map((x) => `<li><b>⇢ ${esc(x.label)}</b> <span class="badge">${esc(x.status_badge.replace(/_/g, ' '))}</span><br><small>${esc(x.tambo_claim)}</small></li>`).join('');
  return `<h2>Lapis Pembanding Tambo / Adat</h2>
    <p class="warn">${esc(tl.epistemic_notice)}</p>
    <h3>1. Rajo Tigo Selo &amp; Basa Ampek Balai (${tl.institutions.length})</h3><ul>${iRows}</ul>
    <h3>2. Sapiah Balahan, Kuduang Karatan &amp; Rantau (${tl.doctrine_links.length})</h3><ul>${lRows}</ul>`;
}
function renderCleaningAuditPanel() {
  const cc = state.mathPack?.category_cleaning;
  const er = state.mathPack?.entity_resolution;
  const cl = er?.candidate_cleaning;
  if (!cc) return '<h2>Audit Pembersihan Kategori</h2><p class="muted">Data pemodelan matematis belum termuat.</p>';
  const cnt = cc.counts || {};
  const qRows = (cc.quarantined_holders || []).map((q) => {
    const tag = q.status === 'QUARANTINE_EXTERNAL' ? 'Luar Sumbar' : 'Tak Tentu';
    return `<li><a href="#" data-focus="${esc(q.holder_id)}">${periodText(q.period)} · ${esc(q.label)}</a> <span class="badge">${tag}</span><br><small class="muted">${esc(q.orig_place_id)} · P=${q.posterior} · H=${q.entropy_bits} bit — ${esc(q.reason)}</small></li>`;
  }).join('');
  const rRows = (cc.recovered_holders || []).slice(0, 18).map((r) =>
    `<li><a href="#" data-focus="${esc(r.holder_id)}">${periodText(r.period)} · ${esc(r.label)}</a> → <b>${esc(r.region_id)}</b> <small class="muted">(P=${r.posterior}, H=${r.entropy_bits}b)</small></li>`,
  ).join('');
  const pCounts = cl?.pruned_counts || {};
  const pSummary = Object.entries(pCounts).map(([k, v]) => `<li><code>${esc(k)}</code>: <b>${v}</b> pasangan</li>`).join('');
  const pRows = (cl?.pruned_candidates || []).slice(0, 14).map((p) =>
    `<li><a href="#" data-focus="${esc(p.holder_a)}">${esc(p.label_a)} (${esc(p.period_a)})</a> ↔ <a href="#" data-focus="${esc(p.holder_b)}">${esc(p.label_b)} (${esc(p.period_b)})</a><br><small class="muted">${esc(p.prune_reason)} — ${esc(p.reason)}</small></li>`,
  ).join('');
  return `<h2>Audit Pembersihan Matematis</h2>
    <p class="muted">Non-destruktif: korpus arsip tetap utuh (${cnt.total_holders} pemegang), namun simpul di luar kategori &amp; kandidat homonim gelar dibersihkan dari Peta Sumatera 3D.</p>
    <dl>
      <dt>Wilayah aktif</dt><dd><b>${cnt.active_regions}</b> wilayah geografis murni (pin samudera <em>Pesisir Umum</em> dihapus)</dd>
      <dt>Tokoh terpetakan</dt><dd><b>${cnt.active_total}</b> (${cnt.active_canon} kanonik + ${cnt.active_recovered} dipulihkan oleh Model 1 Bayesian, P ≥ 0,85 &amp; H ≤ 0,80 bit)</dd>
      <dt>Karantina non-peta</dt><dd><b>${cnt.quarantined_total}</b> (${cnt.quarantine_external} entitas luar Aceh/Perak/Johor/Jambi/Palembang + ${cnt.quarantine_unlocalized} tak tentu)</dd>
      <dt>Kandidat lintas-wilayah disaring</dt><dd><b>${cl?.pruned_total ?? 0}</b> pasangan semu dibersihkan (Model 2: Entropi Spasial H<sub>adj</sub> &amp; Kernel Spasio-Temporal K); tersisa <b>${(er?.tier3_cross_place_mobility || []).length}</b> kandidat mobilitas terukur</dd>
    </dl>
    <h3>1. Entri Karantina Luar Kategori (${cnt.quarantined_total})</h3>
    <ul>${qRows || '<li class="muted">Tidak ada</li>'}</ul>
    <h3>2. Kandidat Lintas-Wilayah yang Dibersihkan (${cl?.pruned_total ?? 0})</h3>
    <ul>${pSummary}</ul>
    <details><summary>Daftar pasangan kandidat yang dibersihkan (${Math.min(14, (cl?.pruned_candidates || []).length)} dari ${cl?.pruned_total ?? 0})</summary><ul>${pRows}</ul></details>
    <details><summary>Sampel tokoh yang dipulihkan dari PLACE:UMUM / PLACE:LUAR (${Math.min(18, (cc.recovered_holders || []).length)} dari ${cnt.active_recovered})</summary><ul>${rRows}</ul></details>`;
}
function focusRegion(regionId, forceOpen = null) {
  if (!mathCluster) return;
  if (!regionId || regionId === 'ALL') {
    mathCluster.collapseAllRegions();
    state.place = null;
    state.focus = null;
    preset('depan');
    highlight();
    return;
  }
  const reg = mathCluster.regionById.get(regionId);
  if (!reg) return;
  const nowOpen = mathCluster.toggleRegion(regionId, forceOpen);
  state.focus = null;
  state.place = null;
  if (nowOpen) {
    flyTo(new THREE.Vector3(reg.x, 18, reg.z), new THREE.Vector3(reg.x, 44, reg.z + 52), 460);
    openRightPanel(null, renderRegionPanel(reg), true);
    wirePanelLinks();
    $('btn-reset-region')?.addEventListener('click', () => focusRegion('ALL'));
    $('panel-body').querySelectorAll('[data-open-bridge]').forEach((b) => b.addEventListener('click', () => focusBridge(b.dataset.openBridge)));
  } else if (mathCluster.expandedRegions.size === 0) {
    preset('depan');
  }
  highlight();
}
function focusBridge(bridgeId) {
  const src = mapView || mathCluster;
  if (!src) return;
  const b = src.bridgeById.get(bridgeId);
  if (!b) return;
  if (!mapView && mathCluster) {
    mathCluster.toggleRegion(b.from_region, true);
    mathCluster.toggleRegion(b.to_region, true);
    const ra = mathCluster.regionById.get(b.from_region);
    const rb = mathCluster.regionById.get(b.to_region);
    if (ra && rb) {
      const mx = (ra.x + rb.x) / 2;
      const mz = (ra.z + rb.z) / 2;
      const span = Math.max(52, Math.hypot(ra.x - rb.x, ra.z - rb.z) + 32);
      flyTo(new THREE.Vector3(mx, 18, mz), new THREE.Vector3(mx, 48, mz + span * 0.88), 460);
    }
  }
  openRightPanel(null, renderBridgePanel(b), true);
  wirePanelLinks();
  $('panel-body').querySelectorAll('[data-open-region]').forEach((btn) => btn.addEventListener('click', () => {
    if (mapView) { setMode('geni', false); geniView?.selectRegion(btn.dataset.openRegion); }
    else focusRegion(btn.dataset.openRegion, true);
  }));
  highlight();
}
function onClick(ev) {
  const u = pick(ev);
  if (!u) return;
  if (u.kind === 'region') { focusRegion(u.id); return; }
  if (u.kind === 'bridge') { focusBridge(u.id); return; }
  if (u.kind === 'supernode') {
    openRightPanel(null, renderSupernodePanel(u.cluster), true);
    wirePanelLinks();
    return;
  }
  focus(u.id);
}

// ---------------- panel bukti ----------------
function evidenceHtml(list) { return (list || []).map((e) => `<blockquote lang="nl">“${esc(e.quote)}”<span class="loc">${esc(locText(e.locator))}</span></blockquote>`).join(''); }
function secondaryHtml(id) {
  const d = state.data; const ids = d.secondary?.by_id?.[id] || []; if (!ids.length) return '';
  return `<h3>Literatur sekunder (${ids.length})</h3>` + ids.map((cid) => {
    const c = d.cById.get(cid); const s = d.secondary.sources[c.source];
    return `<blockquote class="sec" lang="en"><span class="badge">Sekunder</span><span class="badge">${esc(REL2P[c.relation_to_primary] || c.relation_to_primary)}</span><br>“${esc(c.quote)}”
      <span class="loc">${esc(s.author)} ${s.year}, ${esc(s.journal)} ${esc(s.issue || '')}, hlm. ${c.page}</span></blockquote>
      <p class="muted">${esc(c.summary_id)}${c.note ? ' — ' + esc(c.note) : ''}</p>`;
  }).join('');
}
function linkList(rel, selfId) {
  return rel.length ? `<h3>Tautan</h3><ul>${rel.map((e) => `<li><a href="#" data-focus="${esc(e.id)}">${esc(EDGE_LABEL[e.type])}${e.relation_type ? ': ' + esc(REL_LABEL[e.relation_type]) : ''}</a> ↔ <a href="#" data-focus="${esc(e.from === selfId ? e.to : e.from)}">${esc(nameOf(e.from === selfId ? e.to : e.from))}</a></li>`).join('')}</ul>` : '';
}
function graphPlaceLinkHtml(graphPlace, graphPlaceLabel) {
  const tpId = typeof graphPlace === 'string' ? graphPlace.replace(/^TOPONYM:/, '') : '';
  const base = location.pathname.includes('/riset/') ? GRAPH_BASE : '../graph_v2/web/';
  if (/^PL-[A-Z0-9_]+$/.test(tpId) || /^TP-C\d{3}$/.test(tpId)) {
    const url = `${base}?place=${encodeURIComponent(tpId)}&view=network`;
    const timeUrl = `${base}?place=${encodeURIComponent(tpId)}&view=time`;
    return `<a class="graf-link" href="${esc(url)}" target="_blank" rel="noopener noreferrer">Buka di Graf v2 (${esc(graphPlaceLabel || tpId)}) ↗</a> · <a class="graf-link" href="${esc(timeUrl)}" target="_blank" rel="noopener noreferrer">Waktu &amp; Entropi ↗</a>`;
  }
  return `<span class="muted">${esc(graphPlaceLabel ? `${graphPlaceLabel} (tanpa tautan graf)` : 'tanpa ID wilayah Graf v2')}</span>`;
}
function tierBadgeHtml(tier) {
  if (!tier) return '';
  const col = TIER_COLORS[tier] || '#4a5568';
  return `<span class="badge badge-tier" style="background:${esc(col)}">${esc(tier)}</span>`;
}
function renderGv2Node(g) {
  const pl = state.data.plById.get(g.place_id);
  const gv2Pid = pl?.graf_v2_place_id || '';
  return `<h2>${esc(g.label)}</h2>
    <p><span class="badge">${esc(g.kind)}</span> ${tierBadgeHtml(g.epistemic_tier)} <span class="badge">${esc(g.domain)}</span></p>
    <dl class="kv"><dt>Wilayah</dt><dd>${placeLink(g.place_id)}</dd><dt>Tahun</dt><dd>${g.year}${g.year_end && g.year_end !== g.year ? '–' + g.year_end : ''}</dd><dt>Lokator</dt><dd>${esc(g.source_locator || '—')}</dd></dl>
    ${g.note ? `<p>${esc(g.note)}</p>` : ''}
    ${gv2Pid ? `<p>${graphPlaceLinkHtml(gv2Pid, pl?.label)}</p>` : ''}`;
}
function grafCoverageText() {
  const cov = state.data.graph_links?.coverage;
  if (!cov) return '';
  return `${cov.passage_pairs} pasangan dari ${cov.edges_with_lines} sisi graf yang punya nomor baris; ${cov.edges_without_locator} dari ${cov.total_edges} sisi graf tidak punya lokator sumber.`;
}
function grafKandidatHtml(kind, item) {
  const gl = state.data.graph_links;
  if (!gl) return '';
  const tid = kind === 'title' ? item.id : item.title_line_id;
  const tfItems = tid ? (gl.title_form || []).filter((x) => x.title_line === tid) : [];
  let psItems = [];
  if (kind === 'holder') {
    psItems = (gl.passage || []).filter((x) => x.ranji_id === item.id);
  } else if (kind === 'title') {
    const hids = new Set(state.data.holders.filter((h) => h.title_line_id === item.id).map((h) => h.id));
    psItems = (gl.passage || []).filter((x) => hids.has(x.ranji_id));
  }
  const fmtNote = (note) => {
    const s = String(note || '');
    return s.includes('Datuak Sutan Sinaro') && !s.includes('hipotesis peneliti: Datuak Sutan Sinaro')
      ? `${s} (hipotesis peneliti: Datuak Sutan Sinaro)`
      : s;
  };
  const tfList = tfItems.length
    ? `<ul>${tfItems.map((e) => `<li><b>${esc(e.graph_actor)}</b> <span class="badge">${esc(GRAPH_STATUS_LABEL[e.graph_status] || e.graph_status)}</span><br>${esc(e.graph_actor_label)}<br><small class="muted">${esc(fmtNote(e.note))}</small><br>${graphPlaceLinkHtml(e.graph_place, e.graph_place_label)}</li>`).join('')}</ul>`
    : '<p class="muted">Tidak ada kandidat bentuk gelar sama pada garis gelar ini.</p>';
  const psList = psItems.length
    ? `<ul>${psItems.map((p) => `<li><b>${esc(p.graph_actor)}</b> <small>(${esc(p.graph_edge)})</small> <span class="badge">${esc(GRAPH_STATUS_LABEL[p.graph_status] || p.graph_status)}</span><br>${esc(p.graph_actor_label)}<br><small class="muted">Lokator ranji: ${esc(p.ranji_locator?.volume || '—')} baris ${esc(p.ranji_locator?.lines || '—')} · graf baris ${esc(p.graph_lines || '—')}</small><br>${graphPlaceLinkHtml(p.graph_place, p.graph_place_label)}</li>`).join('')}</ul>`
    : '<p class="muted">Tidak ada pasangan sebutan pada bagian yang sama.</p>';
  return `<section class="graf-kandidat" id="graf-kandidat" aria-label="Graf kandidat">
    <h3>Graf kandidat</h3>
    <p class="warn graf-status-note">${esc(GRAF_STATUS_TEXT)}</p>
    <p class="muted graf-coverage">${esc(grafCoverageText())}</p>
    <div class="graf-group" data-link-semantics="BENTUK_GELAR_SAMA">
      <h4>Bentuk gelar sama <span class="muted">(kandidat tingkat garis gelar)</span></h4>
      ${tfList}
    </div>
    <div class="graf-group" data-link-semantics="DISEBUT_DALAM_BAGIAN_YANG_SAMA">
      <h4>Disebut dalam bagian yang sama <span class="muted">(bukan kandidat identitas)</span></h4>
      ${psList}
    </div>
  </section>`;
}
function holderTimelineHtml(h) {
  const d = state.data;
  const link = d.timeline_links?.[h.id];
  const vols = [...new Set((h.evidence || []).map((e) => e.locator?.volume).filter(Boolean))];
  const unmapped = new Set(d.timeline_unmapped_volumes || []);
  const hasUnmappedVol = vols.some((v) => unmapped.has(v));
  const gapNote = hasUnmappedVol
    ? '<p class="tl-gap-note"><span class="evbadge">Tanpa padanan linimasa</span> Volume ini tidak punya dokumen padanan di linimasa (linimasa_events.csv); pemegang ini berasal dari pembacaan di lapisan ranji. Ketiadaan tautan bukan bukti ketiadaan peristiwa.</p>'
    : '';
  let body = '';
  if (link && link.event_ids?.length) {
    const evs = link.event_ids.map((id) => d.tlById?.get(id)).filter(Boolean);
    body = `<ul>${evs.map((ev) => `<li><b>${ev.year}</b> · ${esc(ev.title)}<br><small>${esc(ev.source_document)} · hlm. ${esc(ev.source_page)} · ${esc(ev.event_type)}</small></li>`).join('')}</ul>`;
  } else if (!vols.length || vols.every((v) => unmapped.has(v))) {
    body = `<p class="muted tl-unmapped-note">Tidak ada padanan sumber di linimasa (volume ${esc(vols.join(', ') || '—')} tidak memiliki padanan di linimasa).</p>${gapNote}`;
  } else {
    body = `<p class="muted">Tidak ada peristiwa linimasa pada dokumen berpadanan dalam rentang tahun berdekatan.</p>${gapNote}`;
  }
  return `<section class="timeline-section" id="holder-timeline" aria-label="Penanda linimasa">
    <h3>Penanda linimasa</h3>
    <p class="muted tl-basis-label">${esc(TIMELINE_BASIS_TEXT)}.</p>
    ${body}
  </section>`;
}
function renderTimelineYear(y) {
  const evs = state.data.timeline?.[String(y)] || [];
  return `<h2>Linimasa tahun ${y}</h2>
    <p class="warn tl-basis-label">${esc(TIMELINE_BASIS_TEXT)}.</p>
    ${evs.length ? `<ul>${evs.map((ev) => `<li><b>${ev.year}</b> · ${esc(ev.title)}<br><small>${esc(ev.source_document)} · hlm. ${esc(ev.source_page)} · ${esc(ev.event_type)}</small></li>`).join('')}</ul>`
      : '<p class="muted">Tidak ada peristiwa linimasa pada tahun ini.</p>'}`;
}
function rmLocText(loc) {
  if (!loc) return '—';
  const file = String(loc.file || '').split('/').pop();
  return `${file} · baris ${loc.line_start}${loc.line_end && loc.line_end !== loc.line_start ? '–' + loc.line_end : ''}`;
}
function renderReadingCard(m) {
  const isEd = m.status === 'CATATAN_EDITOR';
  const statusBadge = isEd
    ? '<span class="evbadge ev-CATATAN_EDITOR">Catatan editor (bukan pernyataan sumber)</span>'
    : '<span class="evbadge ev-SUMBER_VOC">Pernyataan sumber VOC</span>';
  const patBadge = m.pattern_group === 'POLA_LINTAS_DUA_TEMPAT' && m.pattern_status
    ? ` <span class="evbadge ev-POLA_GEJALA">${esc(m.pattern_status)}</span>${m.pattern_row ? ` <span class="muted small">(${esc(m.pattern_row)})</span>` : ''}`
    : '';
  const linksHtml = m.holder_links?.length
    ? `<p class="rm-holder-links">Tautan pemegang (<b>tumpang lokator</b>, bukan kecocokan periode dan bukan identitas): ${m.holder_links.map((hl) => `<a href="#" data-focus="${esc(hl.holder_id)}">${esc(nameOf(hl.holder_id))}</a>`).join(' · ')}</p>`
    : '';
  return `<article class="rm-card" data-rm-id="${esc(m.id)}" data-status="${esc(m.status)}"${m.pattern_group ? ` data-pattern-group="${esc(m.pattern_group)}"` : ''}>
    <div class="rm-card-head"><span class="rm-id">${esc(m.id)}</span> <b>${esc(m.label)}</b>${m.place ? ` <span class="rm-place">· ${esc(m.place)}</span>` : ''} ${statusBadge}${patBadge}</div>
    <blockquote lang="nl" class="${isEd ? 'sec' : ''}">“${esc(m.quote)}”<span class="loc">${esc(rmLocText(m.locator))} · ${esc(m.source_csv)}</span></blockquote>
    ${m.reading ? `<p class="small"><b>Catatan bacaan:</b> ${esc(m.reading)}</p>` : ''}
    <p class="muted small">${esc(m.caveat)}</p>
    ${linksHtml}
  </article>`;
}
function renderReadingYear(y) {
  const items = state.data.rmByYear?.get(y) || [];
  const nEd = items.filter((m) => m.status === 'CATATAN_EDITOR').length;
  const nVoc = items.length - nEd;
  return `<h2>Pembacaan ranji tahun ${y} (${items.length})</h2>
    <p class="muted rm-basis-label">${esc(READING_BASIS_TEXT)}.</p>
    <p class="small muted">${nVoc} pernyataan sumber VOC · ${nEd} catatan editor (bukan pernyataan sumber)</p>
    ${items.length ? items.map(renderReadingCard).join('') : '<p class="muted">Tidak ada penanda pembacaan ranji pada tahun ini.</p>'}`;
}
function renderReadingPatternGroup() {
  const items = (state.data.reading_markers || []).filter((m) => m.pattern_group === 'POLA_LINTAS_DUA_TEMPAT');
  const byRow = new Map();
  for (const m of items) {
    const key = m.pattern_row || String(m.year);
    if (!byRow.has(key)) byRow.set(key, []);
    byRow.get(key).push(m);
  }
  const rows = [...byRow.entries()].sort((a, b) => (a[1][0]?.year || 0) - (b[1][0]?.year || 0));
  return `<h2>Kelompok gejala lintas dua tempat (${rows.length} baris · ${items.length} penanda)</h2>
    <p class="muted rm-basis-label">${esc(READING_BASIS_TEXT)}.</p>
    <p class="rm-pattern-note">Kelompok gejala (sampel kecil, satu sumber VOC per baris); belum diuji terhadap aturan terkunci. Bukan aturan, bukan kesimpulan, dan bukan hubungan identitas.</p>
    ${rows.map(([row, list]) => `<section class="rm-group" data-pattern-row="${esc(row)}"><h3>${esc(row)}</h3>${list.map(renderReadingCard).join('')}</section>`).join('')}`;
}
const VOC_LABEL = { DINOBATKAN_PERSETUJUAN_VOC: 'Dinobatkan dengan persetujuan VOC', DILANTIK_VOC: 'Dilantik/ditetapkan VOC', DIPAKAI_VOC_SEBAGAI_UTUSAN: 'Dipakai VOC sebagai utusan', BERSEKUTU_VOC: 'Berhubungan/bersekutu dengan VOC', LABEL_VOC: 'Label buatan VOC (L1)', TANPA_PEMEGANG: 'Garis tanpa pemegang', GELAR_LOKAL_UNTUK_PEJABAT_VOC: 'Gelar lokal yang dipakai untuk pejabat VOC' };
const vocHtml = (v) => (v ? `<p class="warn"><b>Hubungan dengan VOC:</b> ${esc(VOC_LABEL[v.relation] || v.relation)}<br><span class="muted">${esc(v.explain)}</span></p>` : '');
function renderHolder(h) {
  const d = state.data; const t = h.title_line_id ? d.tById.get(h.title_line_id) : null;
  return `<h2>${esc(h.label)}</h2>
    <dl class="kv"><dt>Jenis</dt><dd>${esc(KIND_LABEL[h.kind] || h.kind)}</dd>
    <dt>Garis gelar</dt><dd>${t ? `<a href="#" data-focus="${esc(t.id)}">${esc(t.label)}</a> (${t.layer === 'LOCAL_GELAR' ? 'gelar lokal' : 'eksonim VOC'})` : '—'}</dd>
    <dt>Periode</dt><dd>${periodText(h.period)}</dd><dt>Tempat</dt><dd>${placeLink(h.place_id)}${h.place_hint ? ' <span class="muted">(' + esc(h.place_hint) + ')</span>' : ''}</dd><dt>Identitas</dt><dd>belum terselesaikan</dd></dl>
    ${t?.researcher_gloss ? `<p class="gloss"><b>Glosa peneliti:</b> ${esc(t.researcher_gloss.gloss)}</p>` : ''}
    ${vocHtml(h.voc)}
    ${h.place_context ? `<p class="gloss"><b>Tempat dari konteks (hipotesis):</b> <span class="muted">${esc(h.place_context.basis)}</span></p>` : ''}
    ${h.note ? `<p class="muted">${esc(h.note)}</p>` : ''}
    <h3>Kutipan sumber primer</h3>${evidenceHtml(h.evidence) || '<p class="muted">Tidak ada kutipan pada pemegang ini; lihat sisinya.</p>'}
    ${holderPlaceAttrHtml(h)}
    ${holderMulticlaimHtml(h.id)}
    ${grafKandidatHtml('holder', h)}
    ${holderTimelineHtml(h)}
    ${holderMathProfileHtml(h)}
    ${crossreadSectionHtml(h.id)}
    ${secondaryHtml(h.id)}${linkList(d.edges.filter((e) => e.from === h.id || e.to === h.id), h.id)}`;
}
function holderMathProfileHtml(h) {
  const mp = state.mathPack;
  const m = mp?.holders_math3d?.[h.id];
  if (!m) return '';
  const er = mp.entity_resolution || {};
  const trk = m.track_id ? (er.tier2_candidate_tracks || []).find((x) => x.track_id === m.track_id) : null;
  const mob = (er.tier3_cross_place_mobility || []).filter((x) => x.holder_a === h.id || x.holder_b === h.id);
  const trkHtml = trk
    ? `<p><b>Jalur Tokoh Kandidat (${esc(trk.track_id)} · ${trk.year_min}–${trk.year_max}):</b> <span class="muted">kandidat Fellegi–Sunter, bukan penyatuan identitas</span></p><ul>${trk.holder_ids.filter((id) => id !== h.id).map((id) => { const x = state.data.hById.get(id); return x ? `<li><a href="#" data-focus="${esc(x.id)}">${periodText(x.period)} · ${esc(x.label)}</a></li>` : ''; }).join('')}</ul>`
    : '';
  const mobHtml = mob.length
    ? `<p><b>Kandidat Lintas Tempat (Tier 3):</b></p><ul>${mob.slice(0, 6).map((r) => { const oid = r.holder_a === h.id ? r.holder_b : r.holder_a; const x = state.data.hById.get(oid); return x ? `<li><a href="#" data-focus="${esc(x.id)}">${periodText(x.period)} · ${esc(x.label)}</a> <span class="muted">(P=${r.fs_prob.toFixed(2)}, Δt=${r.dt} thn)</span></li>` : ''; }).join('')}</ul>`
    : '';
  return `<div class="math-profile-box"><h3>Profil Jejaring &amp; Deduplikasi</h3>
    <div class="math-kv"><span>LOD L${m.lod_tier} (${m.lod_score})</span><span>k-core ${m.k_core}</span><span>PageRank ${m.pagerank}</span>${m.leiden_comm >= 0 ? `<span>Leiden #${m.leiden_comm}</span>` : ''}${m.participation > 0 ? `<span>Broker P=${m.participation}</span>` : ''}</div>
    ${trkHtml}${mobHtml}</div>`;
}
function renderTitle(t) {
  const d = state.data; const hs = d.holders.filter((h) => h.title_line_id === t.id).sort((a, b) => a.period[0] - b.period[0]);
  return `<h2>${esc(t.label)}</h2>
    <dl class="kv"><dt>Lapisan</dt><dd>${t.layer === 'LOCAL_GELAR' ? 'gelar lokal' : 'eksonim VOC (L1)'}</dd>
    <dt>Model pemegang</dt><dd>${t.holder_model === 'UNKNOWN_SUCCESSIVE_HOLDERS' ? 'pemegang berurutan tidak diketahui' : esc(t.holder_model)}</dd>
    <dt>Bentuk sumber</dt><dd lang="nl">${t.source_forms.map(esc).join(', ')}</dd>
    ${t.exonym_of ? `<dt>Eksonim dari</dt><dd><a href="#" data-focus="${esc(t.exonym_of)}">${esc(d.tById.get(t.exonym_of)?.label)}</a></dd>` : ''}
    ${t.exonym_candidate_of?.length ? `<dt>Kandidat padanan</dt><dd>${t.exonym_candidate_of.map((c) => `<a href="#" data-focus="${esc(c)}">${esc(d.tById.get(c)?.label || c)}</a>`).join(', ')} (dugaan)</dd>` : ''}</dl>
    <p class="warn">Garis gelar bukan orang.</p>
    ${vocHtml(t.voc)}
    ${t.researcher_gloss ? `<p class="gloss"><b>Glosa peneliti:</b> ${esc(t.researcher_gloss.gloss)}${t.researcher_gloss.secondary_support ? `<br><span class="muted">${esc(t.researcher_gloss.secondary_support)}</span>` : ''}</p>` : ''}
    ${t.note ? `<p class="muted">${esc(t.note)}</p>` : ''}
    <h3>Pemegang (${hs.length})</h3><ul>${hs.map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${periodText(h.period)} · ${esc(h.label)}</a></li>`).join('')}</ul>
    ${MULTICLAIM_TITLES.has(t.id) ? `<p class="warn">Pemegang 1674–1679 pada garis eksonim VOC dipisahkan dari pemegang 1680–1692 lintas 6 arena multi-klaim agar tidak menyatukan individu biologis tanpa bukti tertulis.</p>${multiclaimKeyserHtml({ showAuditTable: false })}` : ''}
    ${grafKandidatHtml('title', t)}
    ${crossreadSectionHtml(t.id)}
    ${secondaryHtml(t.id)}`;
}
function renderEdge(e) {
  let body = `<h2>${esc(EDGE_LABEL[e.type])}</h2><dl class="kv">
    <dt>Dari</dt><dd><a href="#" data-focus="${esc(e.from)}">${esc(nameOf(e.from))}</a></dd><dt>Ke</dt><dd><a href="#" data-focus="${esc(e.to)}">${esc(nameOf(e.to))}</a></dd>`;
  if (e.type === 'KIN') body += `<dt>Hubungan</dt><dd>${esc(REL_LABEL[e.relation_type])}</dd><dt>Istilah sumber</dt><dd lang="nl">${esc(e.kin_term)}</dd><dt>Kepercayaan</dt><dd>${esc(e.confidence)}</dd></dl>
    ${e.caveat ? `<p class="warn">${esc(e.caveat)}</p>` : ''}<h3>Kutipan sumber primer</h3>${evidenceHtml([{ quote: e.quote, locator: e.locator }])}`;
  else if (e.type === 'ALIAS') body += `<dt>Bentuk</dt><dd lang="nl">${e.alias_forms.map(esc).join(' = ')}</dd></dl><p class="warn">Alias menautkan satu pemegang pada satu waktu, bukan seluruh garis gelar.</p>${e.note ? `<p class="muted">${esc(e.note)}</p>` : ''}${evidenceHtml(e.evidence)}`;
  else if (e.type === 'CANDIDATE_SAME_HOLDER') body += `<dt>Status</dt><dd>kandidat</dd></dl><p class="warn">Bukan pernyataan identitas.</p><p class="muted">${esc(e.basis)}</p>`;
  else if (e.type === 'TITLE_CHAIN' || e.type === 'PLACE_LINK' || e.type === 'SAME_PASSAGE') body += `</dl><p class="warn">${esc(e.note)}</p>`;
  else body += `</dl><p class="muted">${e.type === 'EXONYM_CANDIDATE' ? 'Padanan eksonim yang diduga; belum ditetapkan peneliti.' : 'Eksonim VOC untuk garis lokal.'}</p>`;
  return body + secondaryHtml(e.id);
}
function renderAttest(a) {
  return `<h2>${esc(a.actor)}</h2><p class="warn">Atestasi nama dari roster tahunan: satu sebutan dalam satu passage, belum ditinjau peneliti; bukan pemegang garis gelar dan bukan identitas.</p>
    <dl class="kv"><dt>Tahun</dt><dd>${a.year}</dd><dt>Tempat</dt><dd>${placeLink(a.place_id)} <span class="muted">(${esc(a.place)})</span></dd><dt>Wilayah</dt><dd>${a.region === 'INLAND' ? 'pedalaman' : 'pesisir barat'}</dd>
    <dt>Gelar dalam sumber</dt><dd lang="nl">${esc(a.title || '—')}</dd><dt>Lapisan</dt><dd>${esc(LAYER_LABEL[a.layer] || a.layer)}</dd>
    <dt>Peran</dt><dd>${esc(a.role || '—')}</dd><dt>Suara</dt><dd>${esc(a.voice || '—')}</dd>${a.relation_phrase ? `<dt>Frasa kedudukan</dt><dd lang="nl">${esc(a.relation_phrase)}</dd>` : ''}</dl>
    ${a.place_status ? `<p class="warn">Tempat ditetapkan peneliti (hipotesis): ${esc(a.place_note)}</p>` : ''}
    ${a.pol ? polHtml(a.pol) : ''}
    <h3>Kutipan sumber primer</h3>${evidenceHtml([{ quote: a.quote, locator: a.locator }])}${a.notes ? `<p class="muted">${esc(a.notes)}</p>` : ''}`;
}
function polHtml(p) {
  const head = p.political ? `<h3>Relasi politik</h3><p><b>${esc(POL_CLASS[p.relation_class])}</b> ${esc(p.other_party || p.polity)} <span class="muted">(${esc(p.polity)}; ${esc(p.valence)}; keyakinan ${esc(p.confidence)})</span></p>`
    : `<h3>Keterangan, bukan relasi politik</h3><p class="muted">${esc(POL_CLASS[p.relation_class])}</p>`;
  const sig = [p.common_enemy !== 'NONE' ? `sinyal musuh bersama: ${p.common_enemy}` : '', p.voc_signal !== 'NONE' ? `sinyal VOC: ${p.voc_signal}` : ''].filter(Boolean);
  return head + (sig.length ? `<p class="warn">${esc(sig.join(' · '))} (tertulis dalam sumber)</p>` : '') + (p.basis ? `<p class="muted" lang="nl">dasar: “${esc(p.basis)}”</p>` : '') + `<p class="muted">${esc(p.rationale)}</p>`;
}
function renderStructure(structureId) {
  const st = state.data.structure; const lbl = (id) => state.data.hById.get(id)?.label || st.seats.find((x) => x.id === id)?.label || st.structures.find((x) => x.id === id)?.label || id;
  const lblLink = (id) => state.data.hById.has(id) ? `<a href="#" data-focus="${esc(id)}"><b>${esc(lbl(id))}</b></a>` : `<b>${esc(lbl(id))}</b>`;
  const seats = st.seats.filter((x) => x.structure_id === structureId); const ids = new Set([structureId, ...seats.map((x) => x.id)]);
  const directHolders = new Set(st.edges.filter((e) => e.kind === 'MEMBAWAHI' && ids.has(e.to)).map((e) => e.from));
  const edges = st.edges.filter((e) => ids.has(e.from) || ids.has(e.to) || (e.kind === 'MEMBAWAHI' && directHolders.has(e.to)));
  const sdef = st.structures.find((x) => x.id === structureId);
  const KIND = { MEMBAWAHI: 'berada di bawah', ASAL_USUL_WILAYAH: 'asal-usul wilayah', RANTAU_PENGARUH: 'rantau (ruang pengaruh)' };
  return `<h3>Struktur: ${esc(sdef?.label || structureId)}</h3>
    ${sdef?.gloss ? `<p class="gloss"><b>Glosa/ringkasan struktur:</b> ${esc(sdef.gloss)}</p>` : ''}
    ${sdef?.note ? `<p class="muted">${esc(sdef.note)}</p>` : '<p class="muted">Kursi disebut menurut nama tempatnya, bukan gelar atau nama orang.</p>'}
    <ul>${seats.map((x) => `<li><span lang="nl">${esc(x.label)}</span>${x.gloss ? ` = <b>${esc(x.gloss)}</b> <small>(hipotesis peneliti)</small>` : ''} <small>${esc(locText(x.locator))}</small></li>`).join('')}</ul>
    <h4>Hubungan antar-bagian</h4><ul>${edges.map((e) => `<li>${KIND[e.kind] || e.kind}: ${lblLink(e.from)} → ${lblLink(e.to)} <small>${esc(locText(e.locator))}</small>${e.note ? ` <small class="muted">${esc(e.note)}</small>` : ''}</li>`).join('')}</ul>`;
}
function renderAlliance(e) {
  const ln = state.data.polity_anchors.find((x) => x.polity === e.from)?.label, tn = state.data.polity_anchors.find((x) => x.polity === e.to)?.label;
  return `<h2>${e.year}: ${esc(AL_KIND[e.kind] || e.kind)}</h2><p><b>${esc(ln)}</b> → <b>${esc(tn)}</b></p><p>${esc(e.label)}</p>
    ${e.identity_hypothesis ? '<p class="warn">Identitas pihak ini (13 forten = Tigablas Kota) adalah hipotesis peneliti; baris sumber hanya menulis angka.</p>' : ''}
    <p class="${e.layer === 'SEKUNDER' ? 'warn' : 'muted'}">${e.layer === 'PRIMER' ? 'Lapisan primer (sumber abad ke-17).' : 'Lapisan sekunder (literatur); bukan atestasi primer.'} Arah panah hanya menunjukkan pihak yang tertulis lebih dulu, bukan kepatuhan.</p>
    ${e.evidence.map((x) => `<blockquote lang="${x.layer && x.layer.startsWith('SEKUNDER_WELLS') ? 'en' : 'nl'}" class="${e.layer === 'SEKUNDER' ? 'sec' : ''}">“${esc(x.quote)}”<span class="loc">${esc(locText(x.locator))}</span></blockquote><p class="muted">${esc(x.claim)}</p>`).join('')}`;
}
const MULTICLAIM_TITLES = new Set(['TITLE:KEYSER_MINANCABO', 'TITLE:KEYSER_INDRAPOERA', 'TITLE:JANG_DE_PERTUAN', 'TITLE:CONINCK_MINANCABO']);
function multiclaimKeyserHtml({ showAuditTable = false } = {}) {
  const mc = state.data.multiclaim_keyser; if (!mc) return '';
  const hl = (id) => state.data.hById.get(id)?.label || id;
  const corob = mc.na8492_audit.filter((a) => a.cross_corpus_status === 'TERKOROBORASI_KORPUS_CETAK').length;
  const part = mc.na8492_audit.filter((a) => a.cross_corpus_status === 'KOROBORASI_PARSIAL_POLARITAS_GM7').length;
  const htrOnly = mc.na8492_audit.filter((a) => a.cross_corpus_status === 'HTR_ONLY_BELUM_CEK_CITRA_NA').length;
  const tableHtml = showAuditTable ? `<h3>Audit silang NA 8492 (${mc.na8492_audit.length} butir)</h3>
    <p class="muted">${corob} selaras korpus cetak (GM V / CD III), ${part} koroborasi parsial polaritas (GM VII), ${htrOnly} butir HTR_ONLY menunggu cek citra scan folio NA.</p>
    <table class="an"><thead><tr><th>ID &amp; Folio</th><th>Kelompok frasa</th><th>Status uji silang</th><th>Kutipan HTR &amp; korpus pembanding</th></tr></thead><tbody>
    ${mc.na8492_audit.map((a) => `<tr>
      <td><b>${esc(a.id)}</b><br><small>${esc(a.scan_id)}</small></td>
      <td>${esc(a.key_phrase_group)}<br><span class="badge">${esc(a.epistemic_status)}</span></td>
      <td><small>${esc(a.cross_corpus_status)}</small></td>
      <td><blockquote lang="nl">“${esc(a.htr_quote_verbatim)}”</blockquote><small><b>Pembanding:</b> ${esc(a.corroborating_source)}${a.corroborating_quote ? ` — “${esc(a.corroborating_quote)}”` : ''}</small><br><small class="muted">${esc(a.paleographic_caveat)}</small></td>
    </tr>`).join('')}</tbody></table>` : `<p class="muted"><b>Audit silang NA 8492 (${mc.na8492_audit.length} butir):</b> ${corob} selaras korpus cetak (GM V / CD III), ${part} koroborasi parsial polaritas (GM VII), ${htrOnly} butir HTR_ONLY menunggu cek citra scan folio NA. <button type="button" class="util-btn" data-open-multiclaim="1">Buka tabel audit NA 8492</button></p>`;
  return `<h3>Multi-klaim Keyser / Jang de Pertuan (1680–1692): ${mc.arenas.length} arena</h3>
    <p class="muted">${esc(mc.note)}</p>
    <div class="gloss"><b>Tiga titik temu klaim utama (Painan · Rajo Duo Selo · Indrapura):</b><ol>
      <li><b>Painan (Akta CDXCVII, 23 Jan 1687 · MC03):</b> <i>Jang de pertuang nang satie</i> &amp; <i>Jang de pertuang nang moeda</i> bersama <i>Radja Carbou</i>.</li>
      <li><b>Rajo Duo Selo — Limo Kaum &amp; Suruaso (1686–1721 · MC01–MC02):</b> <i>Radjas Duachelas</i> (Limo Kaum → Batang Kapas/Painan/Salido) vs <i>Jang depertuan Indermasyah</i> (Suruaso, Padang Ganting, Sungai Tarab, Batipuah).</li>
      <li><b>Indrapura–Menjuta (1680–1692 · MC04 &amp; MC06):</b> <i>Keyser van Indrapoura / Sultan Mametchia</i> (suaka Majutte) &amp; lintasan <i>Jang de Pertuan / Ahmad Shah</i>.</li>
    </ol></div>
    <ul>${mc.arenas.map((a) => `<li><b>${esc(a.id)} · ${esc(a.label)}</b> (${esc(a.period)}) — <span class="badge">${esc(a.epistemic_layer)}</span><br>${esc(a.relation_to_pagaruyung_claim)}<br><small>Pemegang: ${a.holder_ids.map((id) => `<a href="#" data-focus="${esc(id)}">${esc(hl(id))}</a>`).join(' · ')}</small><br><small class="warn">${esc(a.caution)}</small></li>`).join('')}</ul>
    ${tableHtml}`;
}
function holderMulticlaimHtml(holderId) {
  const mc = state.data.multiclaim_keyser; if (!mc) return '';
  const hits = mc.arenas.filter((a) => a.holder_ids.includes(holderId));
  if (!hits.length) return '';
  return `<div class="gloss"><b>Konteks Multi-klaim Keyser / Jang de Pertuan:</b><ul>${hits.map((a) => `<li><b>${esc(a.id)} · ${esc(a.label)}</b> (${esc(a.period)}) — <span class="badge">${esc(a.epistemic_layer)}</span><br>${esc(a.relation_to_pagaruyung_claim)}<br><small class="warn">${esc(a.caution)}</small></li>`).join('')}</ul><button type="button" class="util-btn" data-open-multiclaim="1">Lihat seluruh 6 arena Multi-klaim Keyser</button></div>`;
}
function renderMulticlaimPanel() {
  const mc = state.data.multiclaim_keyser;
  if (!mc) return '<h2>Multi-klaim Keyser</h2><p class="muted">Data multi-klaim belum tersedia pada paket viz_data.json ini.</p>';
  return `<h2>Peta Multi-klaim Keyser / Jang de Pertuan (1680–1692)</h2>
    <p class="warn">Pemetaan ini memisahkan arena klaim gelar (Painan 1687, Rajo Duo Selo Limo Kaum–Suruaso, dan Indrapura–Menjuta) dari eksonim VOC 1674–1679 tanpa menyatukan individu biologis tanpa bukti tertulis.</p>
    ${multiclaimKeyserHtml({ showAuditTable: true })}`;
}
const AWAM_TOUR = [
  {
    num: 1, era: '1663–1665', title: 'Kontrak Painan & Patahnya Kuasa Aceh',
    year: 1663, focus: 'PLACE:PAINAN', lens: 'role',
    summary: 'Sebelum kedatangan VOC, para panglima pesisir barat berada di bawah pengaruh Aceh. Melalui Perjanjian Painan (1663) dan pengusiran garnisun Aceh (1665), VOC mewarisi struktur Panglima di pesisir sambil berhadapan dengan dewan penghulu lokal.',
    highlights: [
      { id: 'PLACE:PAINAN', text: 'Painan & Banda Sapuluah: poros awal perjanjian pesisir selatan (1663).' },
      { id: 'PLACE:SILLIDA', text: 'Salido: panglima Dato Siri Nara berdampingan dengan dewan 8 penghulu.' },
    ],
  },
  {
    num: 2, era: '1683–1687', title: 'Tiga Klaim Keyser, Limo Kaum, & Rantau Timur',
    year: 1685, focus: 'PLACE:SIAK_KUANTAN', lens: 'role',
    summary: 'Pada dekade 1680-an, Klaim gelar raja (Keyser / Jang de Pertuan) muncul serentak di beberapa arena (Painan, Indrapura, Suruaso, Limo Kaum). Sementara di Rantau Timur, Dato Bendahara Patapahan menjaga gerbang niaga Kampar–Siak dan melapor ke Pagaruyung.',
    highlights: [
      { id: 'H:DATO_BENDAHARA_PATAPAHAN_1683', text: 'Dato Bendahara Patapahan (1683): menolak surat Johor dan melapor ke Pagaruyung.' },
      { id: 'PLACE:LIMO_KAUM', text: 'Limo Kaum (1687): Rajo Duo Selo menjaga perimbangan kuasa (het tegen wigt) di Darek.' },
      { id: 'H:NACHODA_INTCHE_ALAM_AIR_HAJI_1685', text: 'Air Haji (1685): Nachoda Intche Alam ditetapkan sebagai Radja Air Haji bersama 4 mantri.' },
    ],
  },
  {
    num: 3, era: '1705–1759', title: 'Dari Panglima ke Regen Bergaji & Dewan Penghulu',
    year: 1705, focus: 'PLACE:PADANG', lens: 'role',
    summary: 'Setelah kejatuhan dan pembuangan Radja Alam (1705), VOC menggeser puncak kepemimpinan pribumi dari Panglima menjadi Regen yang menerima tunjangan recognitie dengan kriteria "paling cakap dan paling dekat" (bequaamste & naaste). Para penghulu terjepit di antara legitimasi nagari dan restu Kompeni.',
    highlights: [
      { id: 'H:RADJA_DARAT_BENDAHARA_PADANG_1705', text: 'Padang (1705): Radja Darat beralih dari Datu Bandhara menjadi Panglima/Regent pasca-Radja Alam.' },
      { id: 'H:SOUTAN_TJAJA_LADING_PAINAN_1712', text: 'Painan (1712): Soutan Tjaja Lading diangkat sebagai Hooft Regent (naaste).' },
      { id: 'H:PANGLIMA_SIRI_NARA_SALIDO_1759', text: 'Salido–Sungai Pagu (1759): Panglima Siri Nara & 8 penghulu memohon kepulangan Datoe Moeda & Bandahara Hitam.' },
    ],
  },
  {
    num: 4, era: '1712–1759', title: 'Simpul Perantara Salido–Painan & Koridor Utara',
    year: 1712, focus: 'PLACE:SILLIDA', lens: 'centrality',
    summary: 'Model graf networkx memperlihatkan Salido, Painan, dan Padang sebagai simpul perantara (betweenness) tertinggi yang menghubungkan pesisir selatan, tambang emas, dan koridor utara (Pariaman–Tiku–Barus) hingga jalur penyelundupan ke timur dan Inggris.',
    highlights: [
      { id: 'PLACE:SILLIDA', text: 'Salido (betweenness tertinggi): penghubung tambang, Banda Sapuluah, dan Padang.' },
      { id: 'PLACE:PRIAMAN', text: 'Pariaman (1712): pemakzulan & pengampunan pada koridor penyangga ke Agam.' },
      { id: 'PLACE:BAROS', text: 'Barus (1731): dilema pengangkatan antara Orang Kaya Balee dan dinasti lama.' },
    ],
  },
  {
    num: 5, era: '1781–1793', title: 'Senja VOC Padang & Akhir Abad ke-18',
    year: 1781, focus: 'PLACE:PADANG', lens: 'role',
    summary: 'Pada akhir abad ke-18, perebutan kursi Panglima/Regent Padang terus berlangsung di tengah peralihan kuasa ke Inggris (1781) dan Prancis (1793), melibatkan Panglima Radja Djalil, Radja Djohan (Pauh), serta Panglima Radja di Ilir bersama para penghulu XIII Kota.',
    highlights: [
      { id: 'H:PANGLIMA_RADJA_DJALIL_PADANG_1781_1782', text: 'Panglima Radja Djalil (1781–1782): Panglima Padang saat penyerahan ke Inggris.' },
      { id: 'H:TENGKU_BENDAHARA_RADJA_DJOHAN_PADANG_1781', text: 'Radja Djohan (1781–1785): hoofd-panghoeloe Pauh yang menjadi hoofdregent Padang lalu ditahan ke Batavia.' },
      { id: 'H:PANGLIMA_RADJA_DI_ILIR_PADANG_1793', text: 'Panglima Radja di Ilir (1793): perseteruan dengan penghulu XIII Kota pada masa pendudukan Prancis.' },
    ],
  },
];
const AWAM_TECHNICAL_EDGES = ['TITLE_CHAIN', 'PLACE_LINK', 'SAME_PASSAGE', 'EXONYM'];
function renderAwamBar() {
  const bar = $('awam-bar'); if (!bar) return;
  const paksi = state.data?.paksi_corridor || [];
  bar.innerHTML = `<div class="awam-slim">
    <span class="awam-kicker">Lensa 3D:</span>
    <div class="seg seg-lens" role="group" aria-label="Lensa visual 3D">
      <button type="button" data-lens="role" class="${state.lens === 'role' ? 'active' : ''}" aria-pressed="${state.lens === 'role'}">Peran Regen × Penghulu</button>
      <button type="button" data-lens="centrality" class="${state.lens === 'centrality' ? 'active' : ''}" aria-pressed="${state.lens === 'centrality'}">Sentralitas (networkx)</button>
      <button type="button" data-lens="archive" class="${state.lens === 'archive' ? 'active' : ''}" aria-pressed="${state.lens === 'archive'}">Lapisan Arsip</button>
    </div>
    <div id="awam-lens-legend" class="awam-lens-legend"></div>
    <details class="awam-paksi-fold">
      <summary class="awam-chip">7 Paksi ▾</summary>
      <div class="awam-paksi-pop">${paksi.map((p) => `<button type="button" class="awam-pill" data-paksi-id="${esc(p.id)}" data-paksi-focus="${esc(p.focus_id)}" data-paksi-year="${Math.max(1663, Math.min(p.last_year, Math.round((p.first_year + p.last_year) / 2)))}" title="${esc(p.summary)}"><b>${p.order}.</b> ${esc(p.label.split('(')[0].trim())} <small>(${p.n_holders}p)</small></button>`).join('')}</div>
    </details>
  </div>`;
  bar.querySelectorAll('[data-lens]').forEach((b) => b.addEventListener('click', () => setLens(b.dataset.lens)));
  bar.querySelectorAll('[data-paksi-focus]').forEach((b) => b.addEventListener('click', () => {
    const fold = bar.querySelector('.awam-paksi-fold'); if (fold) fold.open = false;
    const y = +b.dataset.paksiYear;
    if (!Number.isNaN(y)) setYear(y, false, true);
    focus(b.dataset.paksiFocus, true);
  }));
  setLens(state.lens);
}
function renderAwamTourPanel(idx) {
  const ch = AWAM_TOUR[Math.max(0, Math.min(AWAM_TOUR.length - 1, idx))];
  const pills = AWAM_TOUR.map((c, i) => `<button type="button" class="tour-pill ${i === idx ? 'active' : ''}" data-tour-idx="${i}" title="${esc(c.title)}">${c.num}</button>`).join('');
  return `<div class="tour-card">
    <div class="tour-kicker">Tur Cerita · Babak ${ch.num}/${AWAM_TOUR.length} (${esc(ch.era)})</div>
    <h2>${esc(ch.title)}</h2>
    <div class="tour-pills" role="group" aria-label="Pilih babak cerita">${pills}</div>
    <p class="tour-summary">${esc(ch.summary)}</p>
    <ul class="tour-highlights">${ch.highlights.map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${esc(h.text)}</a></li>`).join('')}</ul>
    <div class="tour-nav">
      <button type="button" class="qf-btn" data-tour-idx="${idx - 1}" ${idx <= 0 ? 'disabled' : ''}>← Sebelumnya</button>
      <button type="button" class="qf-btn active" data-tour-idx="${idx + 1}" ${idx >= AWAM_TOUR.length - 1 ? 'disabled' : ''}>Berikutnya →</button>
    </div>
    <div class="tour-actions">
      <button type="button" class="rp-jump" id="tour-open-regen">Buka Model Regen × Penghulu</button>
      <button type="button" class="rp-jump" id="tour-open-yearlist">Daftar Sumber ${ch.year}</button>
    </div>
  </div>`;
}
function goAwamChapter(idx) {
  const safe = Math.max(0, Math.min(AWAM_TOUR.length - 1, idx));
  state.awamChapter = safe;
  const ch = AWAM_TOUR[safe];
  if (ch.lens && state.lens !== ch.lens) setLens(ch.lens);
  setYear(ch.year, true, false);
  if (ch.focus) {
    if (state.mode === 'geni' && geniView) geniView.selectPlace(ch.focus);
    else focus(ch.focus, false);
  }
  openRightPanel(null, renderAwamTourPanel(safe), true);
  $('panel-body').querySelectorAll('[data-tour-idx]').forEach((b) => b.addEventListener('click', () => {
    if (!b.disabled) goAwamChapter(parseInt(b.dataset.tourIdx || '0', 10));
  }));
  $('tour-open-regen')?.addEventListener('click', () => openRightPanel('btn-regen-model', renderRegenModelPanel(), true));
  $('tour-open-yearlist')?.addEventListener('click', () => openRightPanel(null, renderYearList(state.year), true));
}
function setAudience(aud, push = true) {
  const next = aud === 'awam' ? 'awam' : 'peneliti';
  state.audience = next;
  document.body.dataset.audience = next;
  document.body.classList.toggle('hide-left', next === 'awam');
  $('btn-toggle-left')?.setAttribute('aria-pressed', String(next === 'awam'));
  document.querySelectorAll('[data-audience]').forEach((b) => {
    const on = b.dataset.audience === next;
    b.classList.toggle('active', on);
    b.setAttribute('aria-pressed', String(on));
  });
  for (const edgeKey of AWAM_TECHNICAL_EDGES) {
    const cb = document.querySelector(`[data-edge="${edgeKey}"]`);
    if (next === 'awam') { state.edgeTypes.delete(edgeKey); if (cb) cb.checked = false; }
    else { state.edgeTypes.add(edgeKey); if (cb) cb.checked = true; }
  }
  const bar = $('awam-bar');
  if (next === 'awam') {
    state.lens = 'role';
    if (state.mode === 'title') setMode('geni', false);
    if (bar) { renderAwamBar(); bar.hidden = false; }
    if (!state.focus) goAwamChapter(state.awamChapter || 0);
  } else {
    state.lens = 'archive';
    if (bar) bar.hidden = true;
    highlight();
  }
  requestAnimationFrame(onResize);
  if (push) syncUrl();
}
function renderShannonSvg(rows) {
  if (!rows?.length) return '<p class="muted">Belum ada data dekade.</p>';
  const W = 420; const H = 164; const padL = 30; const padR = 10; const padT = 14; const padB = 34;
  const maxH = Math.max(4.0, ...rows.map((r) => r.shannon_entropy_bits || 0));
  const bw = (W - padL - padR) / rows.length;
  const yOf = (val) => padT + (1 - val / maxH) * (H - padT - padB);
  const grid = [1, 2, 3, 4].map((v) => `<line x1="${padL}" y1="${yOf(v).toFixed(1)}" x2="${W - padR}" y2="${yOf(v).toFixed(1)}" stroke="currentColor" stroke-opacity="0.14" stroke-dasharray="2 2"/><text x="${padL - 4}" y="${(yOf(v) + 3).toFixed(1)}" text-anchor="end" font-size="9" fill="currentColor" opacity="0.65">${v}</text>`).join('');
  const bars = rows.map((r, i) => {
    const val = Math.max(0, r.shannon_entropy_bits || 0);
    const x = padL + i * bw + 2;
    const w = Math.max(6, bw - 4);
    const y = yOf(val);
    const bh = Math.max(1, H - padB - y);
    const jumpYear = r.start_year + 5;
    const lbl = String(r.start_year).slice(2);
    return `<g class="svg-bar-grp" data-jump-year="${jumpYear}" style="cursor:pointer"><title>${esc(r.decade)}: H(t) = ${val.toFixed(3)} bit · J = ${r.evenness_j.toFixed(3)} (${r.active_places} tempat, ${r.n_records} catatan). Klik untuk lompat ke tahun ${jumpYear}.</title><rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${bh.toFixed(1)}" rx="2" fill="var(--accent)" fill-opacity="${val >= 3 ? '0.88' : '0.52'}"/><text x="${(x + w / 2).toFixed(1)}" y="${H - 16}" text-anchor="middle" font-size="8.5" fill="currentColor" opacity="0.75">'${lbl}</text><text x="${(x + w / 2).toFixed(1)}" y="${Math.max(10, y - 3).toFixed(1)}" text-anchor="middle" font-size="8" fill="currentColor" opacity="0.7">${val > 0 ? val.toFixed(1) : ''}</text></g>`;
  }).join('');
  return `<svg class="metrics-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Grafik Entropi Shannon H(t) per dekade (bit)">${grid}<line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="currentColor" stroke-opacity="0.35"/>${bars}<text x="${padL}" y="${H - 3}" font-size="9" fill="currentColor" opacity="0.65">Klik batang dekade untuk memindahkan sumbu waktu 3D (bit)</text></svg>`;
}
function renderEiSvg(rows) {
  if (!rows?.length) return '<p class="muted">Belum ada data E-I per periode.</p>';
  const W = 420; const H = 132; const padL = 86; const padR = 46; const rowH = 26; const topY = 12;
  const midX = padL + (W - padL - padR) / 2;
  const halfW = (W - padL - padR) / 2;
  const bars = rows.map((r, i) => {
    const y = topY + i * rowH;
    const ei = r.ei_index || 0;
    const barW = Math.abs(ei) * halfW;
    const x = ei >= 0 ? midX : midX - barW;
    const col = ei >= 0.5 ? 'var(--accent)' : 'var(--l1)';
    return `<g><title>${esc(r.period)}: EI = ${ei.toFixed(3)} (E=${r.external_ties} lintas blok, I=${r.internal_ties} dalam blok)</title><text x="${padL - 6}" y="${y + 14}" text-anchor="end" font-size="10.5" fill="currentColor">${esc(r.period)}</text><rect x="${x.toFixed(1)}" y="${y + 3}" width="${Math.max(2, barW).toFixed(1)}" height="14" rx="2" fill="${col}" fill-opacity="0.82"/><text x="${W - 4}" y="${y + 14}" text-anchor="end" font-size="10" fill="currentColor" opacity="0.85">${ei >= 0 ? '+' : ''}${ei.toFixed(2)}</text></g>`;
  }).join('');
  return `<svg class="metrics-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Grafik Indeks E-I Krackhardt per periode"><line x1="${midX}" y1="6" x2="${midX}" y2="${topY + rows.length * rowH}" stroke="currentColor" stroke-opacity="0.45" stroke-dasharray="3 2"/><text x="${padL}" y="${H - 4}" font-size="8.5" fill="currentColor" opacity="0.65">−1 (dalam blok)</text><text x="${midX}" y="${H - 4}" text-anchor="middle" font-size="8.5" fill="currentColor" opacity="0.65">0</text><text x="${W - padR}" y="${H - 4}" text-anchor="end" font-size="8.5" fill="currentColor" opacity="0.65">+1 (lintas blok)</text>${bars}</svg>`;
}
function renderMetricsPanel() {
  const nm = state.data.network_metrics;
  const pc = state.data.paksi_corridor || [];
  if (!nm) return '<h2>Metrik jaringan</h2><p class="muted">Data network_metrics belum tersedia pada viz_data.json ini.</p>';
  const eiPol = nm.ei_index.political_overall;
  const eiKin = nm.ei_index.kin_by_place;
  const decs = nm.shannon_entropy.geo_by_decade || [];
  const peakDec = decs.reduce((a, b) => (b.shannon_entropy_bits > a.shannon_entropy_bits ? b : a), decs[0] || { decade: '—', shannon_entropy_bits: 0, evenness_j: 0, active_places: 0 });
  const mc = nm.shannon_entropy.multiclaim_keyser_1680_1692;
  const hawkesLink = location.pathname.startsWith('/atlas/riset/') ? '<a class="util-btn" href="../pemodelan/">Buka Model 3 Hawkes (/riset/pemodelan/)</a>' : '<span class="muted small">Tersambung di server riset: <code>/riset/pemodelan/</code> &amp; <code>/linimasa/</code></span>';
  return `<h2>Metrik Jaringan &amp; Koridor 7 Paksi</h2>
    <p class="warn">${esc(nm.caution)}</p>
    <div class="metrics-kpis">
      <div class="mkpi"><div class="mkpi-lbl">Indeks E–I Politik (Total)</div><div class="mkpi-val">+${eiPol.ei_index.toFixed(3)}</div><div class="mkpi-sub">E=${eiPol.external_ties} lintas blok · I=${eiPol.internal_ties} dalam blok</div></div>
      <div class="mkpi"><div class="mkpi-lbl">Puncak Entropi H(t) (${esc(peakDec.decade)})</div><div class="mkpi-val">${peakDec.shannon_entropy_bits.toFixed(3)} bit</div><div class="mkpi-sub">Kemerataan J=${peakDec.evenness_j.toFixed(3)} · ${peakDec.active_places} tempat</div></div>
      <div class="mkpi"><div class="mkpi-lbl">Dispersi Multi-Klaim Keyser</div><div class="mkpi-val">${mc.shannon_entropy_bits.toFixed(3)} bit</div><div class="mkpi-sub">J=${mc.evenness_j.toFixed(3)} · ${mc.n_arenas} arena · ${mc.unique_holders} pemegang</div></div>
    </div>
    <div class="gloss"><b>Cara membaca rumus (mode awam &amp; peneliti):</b><ul>
      <li><b>Indeks E–I Krackhardt:</b> <code>${esc(nm.formulas.ei_index)}</code> Relasi kerabat antar tempat seimbang sempurna (<b>EI = ${eiKin.ei_index.toFixed(3)}</b>; ${eiKin.external_ties} lintas tempat vs ${eiKin.internal_ties} lokal), sedangkan relasi politik cenderung terbuka lintas blok (+${eiPol.ei_index.toFixed(3)}).</li>
      <li><b>Entropi Shannon H(t) &amp; Kemerataan J(t):</b> <code>${esc(nm.formulas.shannon_entropy)}</code> Lonjakan H(t) pada 1660-an (3,738 bit) &amp; 1680-an (3,890 bit) menggambarkan kuasa pesisir yang terfragmentasi lintas puluhan paksi, bukan terpusat pada satu takhta tunggal.</li>
    </ul></div>
    <h3>Entropi Geografis Shannon H(t) per Dekade</h3>
    ${renderShannonSvg(decs)}
    <h3>Indeks E–I Relasi Politik per Periode (VOC / Aceh / Pesisir)</h3>
    ${renderEiSvg(nm.ei_index.political_by_period)}
    <h3>Sinergi Lintas Model (Markov × Hawkes × Ranji 3D)</h3>
    <p class="muted">${esc(nm.cross_model_note)}</p>
    <p>${hawkesLink}</p>
    ${nm.centrality && nm.centrality.available ? `
    <h3>Sentralitas Perantara (<code>networkx</code>) &amp; Komunitas Tempat</h3>
    <p class="muted">${esc(nm.centrality.caution)} Komunitas tempat: <b>${nm.centrality.communities.n_communities}</b> kelompok · modularitas <b>Q = ${nm.centrality.communities.modularity_q.toFixed(3)}</b>${nm.scipy_checks && nm.scipy_checks.available ? ` · Fisher exact 1664+ vs ≤1663: OR=${nm.scipy_checks.odds_ratio} (p=${nm.scipy_checks.p_value})` : ''}.</p>
    <div class="nx-grid">
      <div class="nx-card">
        <b>Top Aktor Perantara (Betweenness)</b>
        <ul>${(nm.centrality.top_bridging_holders || []).slice(0, 6).map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${esc(h.label)}</a> <small>(B=${h.betweenness.toFixed(4)}, deg=${h.degree})</small></li>`).join('')}</ul>
      </div>
      <div class="nx-card">
        <b>Top Tempat Perantara</b>
        <ul>${(nm.centrality.top_bridging_places || []).slice(0, 6).map((p) => `<li><a href="#" data-focus="${esc(p.place_id)}">${esc(p.label)}</a> <small>(B=${p.betweenness.toFixed(4)}, deg=${p.degree})</small></li>`).join('')}</ul>
      </div>
    </div>` : ''}
    <h3>Koridor 7 Paksi Pesisir Selatan (${pc.length} paksi, Utara → Selatan)</h3>
    <p class="muted">Klik salah satu paksi untuk memfokuskan sumbu tempat pada pohon 3D dan memeriksa pemegang gelarnya:</p>
    <div class="paksi-list">${pc.map((p) => `<article class="paksi-card"><div class="paksi-head"><a href="#" data-focus="${esc(p.focus_id)}"><b>${p.order}. ${esc(p.label)}</b></a> <span class="badge">${p.first_year || '—'}–${p.last_year || '—'}</span></div><div class="paksi-meta">${p.n_holders} pemegang · ${p.n_attestations} atestasi nama</div><p class="small">${esc(p.summary)}</p></article>`).join('')}</div>`;
}
function renderAnalysis() {
  const ps = state.data.political_summary; const pct = (x) => Math.round(x * 100) + '%';
  return `<h2>Analisis politik: musuh bersama dan pragmatisme</h2><p class="muted">${esc(ps.note)}</p>
    <table class="an"><thead><tr><th>Periode</th><th>Relasi politik</th><th>dengan Aceh</th><th>tunduk ke Aceh</th><th>Aceh sbg atasan/wakil</th><th>bermusuhan</th><th>sinyal anti-Aceh</th><th>dengan VOC</th><th>kontrak/perlindungan VOC</th></tr></thead><tbody>
    ${ps.periods.map((p) => `<tr><td>${esc(p.period)}</td><td>${p.n_political}</td><td>${p.aceh_political} (${pct(p.aceh_share)})</td><td>${p.aceh_subordination}</td><td>${p.aceh_overlordship}</td><td>${p.aceh_hostility}</td><td>${p.anti_aceh}</td><td>${p.voc_political}</td><td>${p.voc_contract_protection}</td></tr>`).join('')}</tbody></table>
    <h3>Struktur aliansi antarpolity</h3><ul>${state.data.alliance_edges.slice().sort((a, b) => a.year - b.year).map((e) => `<li>${e.year} · ${esc(AL_KIND[e.kind])}: ${esc(e.label)} <span class="muted">(${e.layer === 'PRIMER' ? 'primer' : 'sekunder'})</span></li>`).join('')}</ul>
    <h3>Gelar yang tercatat di lebih dari satu tempat</h3><p class="muted">Sebaran tempat belum membuktikan satu garis atau satu orang; hubungan harus tertulis.</p><ul>${state.data.cross_place_titles.map((c) => `<li><b>${esc(c.label)}</b> · ${c.n_places} tempat/polity: ${c.holders.map((h) => `<a href="#" data-focus="${esc(h.id)}">${esc(h.period[0] === h.period[1] ? h.period[0] : h.period[0] + '–' + h.period[1])} ${esc(nameOf(h.place_id))}${h.polity ? ' [' + esc(h.polity) + ']' : ''}</a>`).join('; ')}</li>`).join('')}</ul>
    <h3>Bentuk jabatan/gelar umum di banyak tempat</h3><p class="muted">Jangan ditautkan sebagai satu garis atau satu orang tanpa pernyataan tertulis.</p><ul>${state.data.generic_forms.map((g) => `<li><b>${esc(g.label)}</b> · ${g.n} sebutan di ${g.n_places} tempat (${g.years[0]}–${g.years[1]})${g.status === 'JABATAN_TANPA_NAMA_KECIL' ? ' <span class="badge">jabatan tanpa nama kecil</span>' : ''}${g.note ? ` <small>${esc(g.note)}</small>` : ''}</li>`).join('')}</ul>
    <h3>Nama Ahmad Syah / Agmetchia: ${state.data.ahmad_syah.groups.length} konteks tempat</h3><p class="muted">${esc(state.data.ahmad_syah.note)}</p><ul>${state.data.ahmad_syah.groups.map((g) => `<li><b>${esc(g.place)}</b> · ${g.years.join(', ')} · ${g.n} sebutan: <span lang="nl">${esc(state.data.ahmad_syah.contexts.filter((c) => c.context === g.id).map((c) => c.form).filter((v, i, a) => a.indexOf(v) === i).join(' / '))}</span></li>`).join('')}</ul>
    ${multiclaimKeyserHtml({ showAuditTable: false })}
    <h3>Belum ada bukti</h3><ul>${state.data.evidence_gaps.map((g) => `<li><b>${esc(g.label)}</b>: ${esc(g.note)}</li>`).join('')}</ul>
    <h3>Cara membaca</h3><ul>${ps.caveats.map((c) => `<li>${esc(c)}</li>`).join('')}</ul>
    <p class="muted">Pola yang tampak: sebelum 1660 relasi politik hampir seluruhnya ke Aceh sebagai atasan; pada 1660–1663 pangsa Aceh turun dan permusuhan serta sinyal anti-Aceh muncul, bersama kontrak VOC pertama; sesudahnya VOC menjadi pihak utama. Ini sejalan dengan hipotesis, tetapi sinyal anti-Aceh yang tertulis hanya ${ps.periods.reduce((s0, p) => s0 + p.anti_aceh, 0)} baris dan satu di antaranya (1659) menyebut pesisir terbelah, bukan satu suara.</p>`;
}
const EVBADGE = { SUMBER_VOC: 'Sumber VOC', CATATAN_EDITOR: 'Catatan editor', GEJALA_NASKAH_LOKAL: 'Gejala naskah lokal', HIPOTESIS_PENELITI: 'Hipotesis peneliti', ARSIP_BELUM_TERBACA: 'Arsip belum terbaca' };
const fileLoc = (l) => l ? `${String(l.file || '').split('/').pop()} · baris ${l.line_start}${l.line_end && l.line_end !== l.line_start ? '–' + l.line_end : ''}` : '';
function renderFindings() {
  const d = state.data; const F = d.findings || [];
  const hl = (id) => d.hById.get(id)?.label || id;
  return `<h2>Temuan penting</h2><p class="muted">Kartu ringkas dari register yang sudah diperiksa terhadap berkas sumber. Lencana menunjukkan jenis bukti; tautan membuka pemegang pada pohon. Nama dan hubungan seperti ditulis sumber; tidak ada penyatuan tokoh.</p>
    ${F.map((f) => `<article class="finding-card" data-id="${esc(f.id)}"><h3>${esc(f.title)} <span class="evbadge ev-${esc(f.badge)}">${esc(EVBADGE[f.badge] || f.badge)}</span></h3>
      <p>${esc(f.summary)}</p><p class="warn small">${esc(f.caution)}</p>
      ${f.holder_ids.length ? `<p class="small">Pemegang: ${f.holder_ids.map((id) => `<a href="#" data-focus="${esc(id)}">${esc(hl(id))}</a>`).join(' · ')}</p>` : ''}
      <details><summary>Kutipan sumber (${f.evidence.length})</summary>${f.evidence.map((e) => `<blockquote lang="nl">“${esc(e.quote)}”<span class="loc">${esc(fileLoc(e.locator))}</span></blockquote>`).join('')}</details></article>`).join('')}`;
}
function patternTable(b, cls) {
  const cols = b.rows[0] && 'layer' in b.rows[0];
  return `<h3>${esc(b.label)}</h3><p class="muted">${esc(b.lead || '')}</p><p class="warn">${esc(b.reading || '')}</p>
    <table class="an ${cls}"><thead><tr><th>Id</th>${cols ? '<th>Lapisan</th>' : ''}<th>Tahun</th><th>Pemegang baru</th><th>Pendahulu</th><th>Jalur</th><th>Kutipan</th></tr></thead><tbody>
    ${b.rows.map((r) => `<tr><td>${esc(r.id)}</td>${cols ? `<td>${esc(r.layer.startsWith('PRA') ? 'pra-terdaftar' : 'eksploratif')}</td>` : ''}<td>${esc(r.year)}</td><td>${esc(r.new_holder || r.polity || '')}${r.negeri ? ` <small>(${esc(r.negeri.toLowerCase())})</small>` : ''}</td><td>${esc(r.predecessor || '')}</td><td>${esc(r.route_class)}</td><td><span lang="nl">“${esc(r.quote)}”</span> <small>${esc(r.locator.replace(/^.*\//, ''))}</small></td></tr>`).join('')}</tbody></table>`;
}
const XT_RESULT = { SEJALAN: 'sejalan', PERLU_UJI: 'perlu diuji', BERBEDA: 'berbeda', TIDAK_ADA_PADANAN: 'tidak ada padanan' };
function renderCrosstest() {
  const xt = state.data.crosstest; const s = xt.summary;
  const side = (x, lang) => x && x.quote ? `<blockquote lang="${lang}">“${esc(x.quote)}”<span class="loc">${esc(x.ref)} · ${esc(x.locator_text)}</span></blockquote>` : '<p class="muted">Tidak ada kutipan naskah (belum dicari atau hasil negatif).</p>';
  return `<h2>${esc(xt.label)}</h2><p class="muted">${esc(xt.caveat)}</p>
    <p class="xt-summary"><b>${s.SEJALAN} sejalan, ${s.PERLU_UJI} perlu diuji, ${s.BERBEDA} berbeda, ${s.TIDAK_ADA_PADANAN} tidak ada padanan</b> dari 16 sel. Kosakata hasil tetap; sel tidak diberi angka penilaian.</p>
    ${xt.groups.map((g) => `<section class="xt-gejala"><h3>${esc(g.id)} · ${esc(g.label)}</h3>
      ${g.cells.map((c) => `<article class="xt-cell"><h4>${esc(c.naskah === 'TAMBO' ? 'Tambo Inderapura' : 'UU Adat Lembaga')} <span class="evbadge xt-${esc(c.result)}">${esc(XT_RESULT[c.result] || c.result)}</span>
        ${c.searched === 'BELUM' ? '<span class="evbadge ev-ARSIP_BELUM_TERBACA">belum dicari</span>' : ''}${c.punct_flag ? '<span class="evbadge ev-HIPOTESIS_PENELITI">bergantung tanda baca</span>' : ''}</h4>
        <p class="small">${esc(c.note)}</p><details><summary>Kutipan kedua sisi</summary><h5>Sisi VOC</h5>${side(c.voc, 'nl')}<h5>Sisi naskah</h5>${side(c.naskah_side, 'id')}</details></article>`).join('')}</section>`).join('')}`;
}
// ---------------- jabatan kolektif dan atribusi lokasi (Tugas 41; algoritma tools/adat_tree/office_place.py) ----------------
// Pernyataan sumber yang tidak menyebut nama adalah JABATAN (sering kolektif, dengan jumlah), bukan orang. Atribusi lokasi dihitung algoritma dan diukur terhadap
// anotasi independen; keyakinan selalu ditampilkan. Satu pernyataan boleh punya beberapa tempat dengan peran berbeda (lokasi berpori).
const OFFICE_LABEL = { PANGLIMA: 'panglima', BENDAHARA: 'datu bendahara', PENGHULU: 'penghulu (ponglou)', MANTRI: 'mantri', REGENT: 'regent', HOOFD: 'hoofd (kepala)', RAADSLID: 'raadslid', RADJA: 'radja (sebutan menurut tempat)', SULTAN: 'sultan (istilah Melayu-Arab)', KEYSER_KONING: 'keyser, koning, vorst, prins (label Belanda)', UTUSAN: 'utusan', LAIN: 'jabatan lain' };
const OFFICE_L1 = new Set(['REGENT', 'KEYSER_KONING']);
const PEMBERIAN_LABEL = { DIPILIH: 'dipilih', DIANGKAT: 'diangkat', DIKUKUHKAN: 'dikukuhkan', DISETUJUI_VOC: 'disetujui VOC (approbatie)', DISUMPAH: 'disumpah', DIPECAT_DIBUANG: 'dipecat atau dibuang', TIDAK_DINYATAKAN: 'tidak dinyatakan pada kutipan' };
const OFFICE_EVENT = { DIANGKAT: 'diangkat', DISINGKIRKAN: 'disingkirkan', WAFAT: 'wafat', KOSONG: 'kosong' };
const PLACE_SCOPE_LABEL = { SEAT: 'kedudukan', REGION: 'wilayah gabungan', EXTERNAL: 'luar pesisir', MENTIONED: 'hanya disebut' };
const CONF_LABEL = { HIGH: 'keyakinan tinggi', MEDIUM: 'keyakinan sedang', LOW: 'keyakinan rendah' };
const NO_PLACE_TEXT = 'Lokasi tidak tersurat pada kutipan';
const OFFICE_CAUTION = 'Pernyataan tanpa nama adalah jabatan, bukan orang; satu pernyataan boleh memuat beberapa jabatan dan beberapa tempat (lokasi berpori). Kelas jabatan dan lokasi dihitung oleh algoritma dan diukur terhadap anotasi independen (kelas jabatan sekitar 90%, kedudukan sekitar 76 sampai 79%): keyakinan ditampilkan, dan atribusi belum tentu benar. "Ringkasan peneliti" bukan teks sumber. "Regent", "keyser", dan "koning" adalah label Belanda (L1), bukan nama jabatan adat. Pemberian jabatan (dipilih, diangkat, disetujui VOC, disumpah, dipecat) hanya dari kata kerja pada kutipan; pelaku pemilihan atau pengangkatan tidak disimpulkan.';
const officeUi = { all: false, cls: '', scope: '', pem: '' };
const placeAttrsFor = (s) => (state.data.place_attributions || []).filter((a) => a.row_id === s.row_id && a.source_csv === s.source_csv);
function placeBadgeHtml(a) {
  const pl = a.place_id.startsWith('PLACE:') ? state.data.plById.get(a.place_id) : null;
  const nm = pl ? `<a href="#" data-focus="${esc(a.place_id)}" lang="nl">${esc(a.place)}</a>` : `<span lang="nl">${esc(a.place)}</span> <span class="muted">(tanpa simpul)</span>`;
  return `<li class="ofc-place"><span class="ofc-badge scope-${esc(a.scope)}">${esc(PLACE_SCOPE_LABEL[a.scope] || a.scope)}</span> ${nm} <span class="ofc-conf conf-${esc(a.confidence)}">${esc(CONF_LABEL[a.confidence] || a.confidence)}</span></li>`;
}
function officeCardHtml(s) {
  const cl = s.classes ? s.classes.split('|') : []; const cn = s.counts ? s.counts.split('|') : []; const pl = s.plural ? s.plural.split('|') : [];
  const offs = cl.map((c, i) => `${cn[i] ? cn[i] + ' ' : (pl[i] === 'YA' ? 'beberapa ' : '')}${OFFICE_LABEL[c] || c}`);
  const l1 = cl.some((c) => OFFICE_L1.has(c));
  const evs = (s.events || '').split('|').filter(Boolean).map((e) => `<span class="ofc-badge ev">${esc(OFFICE_EVENT[e] || e)}</span>`).join(' ');
  const pems = (s.pemberian || 'TIDAK_DINYATAKAN').split('|').filter(Boolean); const pemSet = pems.filter((x) => x !== 'TIDAK_DINYATAKAN');
  const pemBadges = pemSet.map((x) => `<span class="ofc-badge pem" title="kata kerja pada kutipan; pelaku tidak disimpulkan">${esc(PEMBERIAN_LABEL[x] || x)}</span>`).join(' ');
  const pas = placeAttrsFor(s);
  return `<article class="ofc-card" data-id="${esc(s.id)}"><h3>${esc(offs.join(' · ') || 'jabatan belum terklasifikasi')} <span class="muted">${esc(s.year)}</span></h3>
    <p class="ofc-badges"><span class="ofc-badge layer">${l1 ? 'eksonim VOC (L1)' : 'istilah sumber'}</span> ${s.relative === 'YA' ? '<span class="ofc-badge rel">tentang kerabat pemegang</span> ' : ''}${evs}
    ${pemBadges}${pemBadges ? ' ' : ''}<span class="evbadge ev-${s.status === 'CATATAN_EDITOR' ? 'CATATAN_EDITOR' : 'SUMBER_VOC'}">${esc(s.status === 'CATATAN_EDITOR' ? EVBADGE.CATATAN_EDITOR : EVBADGE.SUMBER_VOC)}</span></p>
    ${pemSet.length ? '' : `<p class="ofc-pem muted small">Pemberian jabatan: ${esc(PEMBERIAN_LABEL.TIDAK_DINYATAKAN)}.</p>`}
    ${pas.length ? `<ul class="ofc-places">${pas.map(placeBadgeHtml).join('')}</ul>` : `<p class="ofc-noplace muted">${esc(NO_PLACE_TEXT)}</p>`}
    <details><summary>Kutipan sumber</summary><blockquote lang="nl">“${esc(s.quote)}”<span class="loc">${esc(fileLoc({ file: s.file, line_start: s.line_start, line_end: s.line_end }))}</span></blockquote>
    <p class="small muted">Ringkasan peneliti (bukan teks sumber): ${esc(s.role_as_written)}</p></details></article>`;
}
function renderOfficePanel() {
  const d = state.data; const all = d.office_statements || []; const y = state.year;
  let list = all.filter((s) => officeUi.all || Number(s.year) === y);
  if (officeUi.cls) list = list.filter((s) => (s.classes || '').split('|').includes(officeUi.cls));
  if (officeUi.scope) list = list.filter((s) => placeAttrsFor(s).some((a) => a.scope === officeUi.scope));
  if (officeUi.pem) list = list.filter((s) => (s.pemberian || 'TIDAK_DINYATAKAN').split('|').includes(officeUi.pem));
  const opt = (v, t, cur) => `<option value="${esc(v)}"${v === cur ? ' selected' : ''}>${esc(t)}</option>`;
  return `<h2>Jabatan kolektif dan lokasi</h2><p class="muted">${esc(OFFICE_CAUTION)}</p>
    <div class="ofc-filters"><label>Tahun <select id="ofc-mode">${opt('tahun', `tahun terpilih (${y})`, officeUi.all ? 'semua' : 'tahun')}${opt('semua', 'semua tahun', officeUi.all ? 'semua' : 'tahun')}</select></label>
    <label>Jabatan <select id="ofc-class">${opt('', 'semua jabatan', officeUi.cls)}${Object.keys(OFFICE_LABEL).map((c) => opt(c, OFFICE_LABEL[c], officeUi.cls)).join('')}</select></label>
    <label>Pemberian <select id="ofc-pem">${opt('', 'semua', officeUi.pem)}${Object.keys(PEMBERIAN_LABEL).map((c) => opt(c, PEMBERIAN_LABEL[c], officeUi.pem)).join('')}</select></label>
    <label>Peran tempat <select id="ofc-scope">${opt('', 'semua peran', officeUi.scope)}${Object.keys(PLACE_SCOPE_LABEL).map((c) => opt(c, PLACE_SCOPE_LABEL[c], officeUi.scope)).join('')}</select></label></div>
    <p class="small" id="ofc-count">${list.length} pernyataan jabatan${officeUi.all ? '' : ` pada ${y}`} dari ${all.length} yang tercatat (1700 dan sesudahnya).</p>
    ${list.length ? list.map(officeCardHtml).join('') : `<p class="muted">Tidak ada pernyataan jabatan tak bernama yang tercatat pada penyaring ini.</p>`}`;
}
function bindOfficePanel() {
  const bind = (id, key, conv = (v) => v) => $(id)?.addEventListener('change', (ev) => { officeUi[key] = conv(ev.target.value); paintOfficePanel(); $(id)?.focus(); });
  bind('ofc-mode', 'all', (v) => v === 'semua'); bind('ofc-class', 'cls'); bind('ofc-scope', 'scope'); bind('ofc-pem', 'pem');
}
function paintOfficePanel() { $('panel-body').innerHTML = renderOfficePanel(); wirePanelLinks(); bindOfficePanel(); }
function openOfficePanel() { openRightPanel('btn-jabatan', renderOfficePanel(), true); bindOfficePanel(); }
function holderPlaceAttrHtml(h) {
  const as = state.data.place_attributions || []; if (!as.length || !h.evidence?.length) return '';
  // peran terkuat per ejaan tempat: kedudukan > wilayah > luar pesisir > hanya disebut (tempat yang sama tidak diulang dengan peran lebih lemah)
  const RANK = { SEAT: 4, REGION: 3, EXTERNAL: 2, MENTIONED: 1 }; const best = new Map();
  for (const a of as) {
    if (!h.evidence.some((e) => e.locator?.file === a.file && +a.line_start <= e.locator.line_end && e.locator.line_start <= +a.line_end)) continue;
    const k = String(a.place).toLowerCase(); const cur = best.get(k);
    if (!cur || RANK[a.scope] > RANK[cur.scope] || (RANK[a.scope] === RANK[cur.scope] && a.confidence === 'HIGH' && cur.confidence !== 'HIGH')) best.set(k, a);
  }
  const hit = [...best.values()];
  return hit.length ? `<h3>Lokasi dari bacaan</h3><p class="muted small">Atribusi algoritma pada baris bacaan yang beririsan dengan kutipan pemegang ini; keyakinan ditampilkan dan belum tentu benar. Tempat lain pada pernyataan yang sama bukan pernyataan tentang pemegang ini.</p><ul class="ofc-places">${hit.map(placeBadgeHtml).join('')}</ul>` : '';
}
function renderPatterns() {
  const sp = state.data.succession_patterns; const b11 = sp.bagian_11;
  return `<h2>Pola peralihan jabatan</h2><p class="muted">Penghitungan deskriptif menurut aturan yang dikunci sebelum data dihitung (dokumen metode, Bagian 11, 13, 14). Bukan uji sebab dan bukan kesimpulan tentang adat; hanya apa yang dinyatakan sumber VOC.</p>
    <h3>${esc(b11.label)}</h3><p class="muted">${esc(b11.lead)}</p><p class="warn">n = ${b11.n}: anak ${b11.anak}, saudara ${b11.saudara}, kemenakan ${b11.kemenakan}; interval Wilson 95% untuk garis anak ${b11.wilson95[0]}–${b11.wilson95[1]}; hasil menurut aturan: <b>${esc(b11.interpretation)}</b>.</p>
    ${patternTable(sp.bagian_13, 'pattern-b13')}
    ${sp.bagian_14 ? patternTable(sp.bagian_14, 'pattern-b14') : '<h3>Bagian 14: kepala negeri Indrapura, Priaman, Baros, Tiku</h3><p class="muted">Menunggu pengumpulan Tugas 28; aturan hitung sudah terkunci.</p>'}`;
}
function renderYearList(y) {
  const d = state.data; const hs = d.holders.filter((h) => h.period[0] <= y && y <= h.period[1]); const as = d.attestations.filter((a) => a.year === y);
  const grp = new Map(); for (const a of as) { if (!grp.has(a.group)) grp.set(a.group, []); grp.get(a.group).push(a); }
  const gl = new Map(d.groups.map((g) => [g.id, g.label]));
  const placeOf = (h) => d.plById.get(h.place_id)?.label || h.place_hint || '';
  return `<h2>Tahun ${y}</h2><p class="muted">${hs.length} pemegang garis gelar · ${as.length} atestasi nama</p>
    ${!hs.length && !as.length ? `<p class="year-nosource-panel">${esc(NO_LOCAL_SOURCE_TEXT)}</p>` : ''}
    ${hs.length ? `<h3>Pemegang garis gelar</h3><ul>${hs.map((h) => { const pl = placeOf(h); return `<li><a href="#" data-focus="${esc(h.id)}">${esc(h.label)}</a>${pl ? ` <span class="muted">(${esc(pl)})</span>` : ''}</li>`; }).join('')}</ul>` : ''}
    ${[...grp].map(([g, list]) => `<h3>${esc(gl.get(g) || g)} (${list.length})</h3><ul>${list.map((a) => `<li><a href="#" data-focus="${esc(a.id)}">${esc(a.actor)}</a> <span class="muted">${esc(a.title || '')}</span></li>`).join('')}</ul>`).join('')}`;
}
function renderPlacePanel(pl) {
  const d = state.data; const ats = d.attestations.filter((a) => a.place_id === pl.id); const hs = d.holders.filter((h) => h.place_id === pl.id);
  const gv2s = (d.graph_v2_cluster_nodes || []).filter((g) => g.place_id === pl.id);
  const byYear = new Map(); for (const a of ats) { if (!byYear.has(a.year)) byYear.set(a.year, []); byYear.get(a.year).push(a); }
  const years = [...byYear.keys()].sort((a, b) => a - b);
  return `<h2>${esc(pl.label)} <span class="badge">tempat</span> ${tierBadgeHtml(pl.status)}</h2>
    <dl class="kv"><dt>Glosa</dt><dd>${esc(pl.gloss)}${pl.status === 'HYPOTHESIS_RESEARCHER' ? ' <span class="muted">(hipotesis peneliti)</span>' : ''}</dd>
    <dt>Rentang</dt><dd>${pl.first_year ?? '—'}–${pl.last_year ?? '—'}</dd><dt>Atestasi nama</dt><dd>${pl.n_attestations}</dd><dt>Pemegang garis gelar</dt><dd>${pl.n_holders}</dd>
    ${gv2s.length ? `<dt>Simpul Graf v2</dt><dd>${gv2s.length} entri berpagar bukti</dd>` : ''}
    ${pl.variants?.length ? `<dt>Ejaan sumber</dt><dd lang="nl">${pl.variants.map(esc).join(', ')}</dd>` : ''}</dl>
    ${pl.graf_v2_place_id ? `<p>${graphPlaceLinkHtml(pl.graf_v2_place_id, pl.label)}</p>` : ''}
    ${pl.id === 'PLACE:PAINAN' ? renderStructure('STRUCT:PAINAN_AKTA_1687') : ''}
    ${pl.id === 'PLACE:INDRAPURA' || pl.id === 'PLACE:MENJUTA' ? renderStructure('STRUCT:INDRAPURA_MENJUTA_1680_1692') : ''}
    ${pl.id === 'PLACE:BANDAR_X' ? renderStructure('STRUCT:BANDAR_X') : ''}
    ${pl.id === 'PLACE:BATANGCAPAS' ? renderStructure('STRUCT:BATANG_KAPAS') : ''}
    ${pl.id === 'PLACE:SUNGAI_PAGU' ? renderStructure('STRUCT:SUNGAI_PAGU') : ''}
    ${pl.id === 'PLACE:SILLIDA' ? renderStructure('STRUCT:SALIDO_HOOGE_RAAD') : ''}
    ${pl.id === 'PLACE:LIMO_KAUM' ? renderStructure('STRUCT:LIMO_KAUM') : ''}
    ${pl.id === 'PLACE:SURUASO' ? renderStructure('STRUCT:PAGARUYUNG_SURUASO') : ''}
    ${pl.id === 'PLACE:MINANGKABAU' ? renderStructure('STRUCT:BASA_AMPEK_BALAI') : ''}
    ${pl.researcher_glosses?.length ? `<h3>Glosa peneliti <span class="muted">(hipotesis, bukan temuan sumber)</span></h3><ul>${pl.researcher_glosses.map((g) => `<li><span lang="nl">${esc(g.form)}</span> = <b>${esc(g.modern)}</b>${g.kind === 'DESIGNASI_TOPONIMIK' ? ' <span class="badge">penyebutan menurut tempat</span>' : ''}${g.note ? ` <small>${esc(g.note)}</small>` : ''}</li>`).join('')}</ul>` : ''}
    <p class="muted">Penguasa lokal yang disebut di tempat ini menurut sumber, per tahun. Sebutan bukan identitas; kedudukan menurut frasa sumber ada di bawah tiap nama.</p>
    ${secondaryHtml(pl.id)}
    ${hs.length ? `<h3>Pemegang garis gelar (${hs.length})</h3><ul>${hs.sort((a, b) => a.period[0] - b.period[0]).map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${periodText(h.period)} · ${esc(h.label)}</a></li>`).join('')}</ul>` : ''}
    ${gv2s.length ? `<h3>Aktor &amp; Peristiwa Graf v2 (${gv2s.length})</h3><ul>${gv2s.sort((a, b) => a.year - b.year).map((g) => `<li><a href="#" data-focus="${esc(g.id)}">${g.year} · ${esc(g.label)}</a> ${tierBadgeHtml(g.epistemic_tier)}</li>`).join('')}</ul>` : ''}
    ${years.length ? `<h3>Nama per tahun (${ats.length})</h3>` : ''}
    ${years.map((y) => `<h4>${y}</h4><ul>${byYear.get(y).map((a) => `<li><a href="#" data-focus="${esc(a.id)}">${esc(a.actor)}</a> <span class="muted">${esc(a.title || '')}</span>${a.relation_phrase.trim() ? `<br><small lang="nl">↳ ${esc(a.relation_phrase.slice(0, 140))}</small>` : ''}</li>`).join('')}</ul>`).join('')}`;
}
const PLACE_STATUS_LABEL = { HYPOTHESIS_RESEARCHER: 'hipotesis peneliti', CANDIDATE_READING: 'usulan pembacaan (bukan pernyataan peneliti, belum diputuskan peneliti)', SOURCE_STATED: 'dinyatakan sumber' };
function renderPlace(p) {
  return `<h2>${esc(p.source_form)}</h2><dl class="kv"><dt>Glosa</dt><dd>${esc(p.gloss)}</dd><dt>Status</dt><dd>${esc(PLACE_STATUS_LABEL[p.status] || p.status)}</dd></dl>${p.decision_note ? `<p class="muted">${esc(p.decision_note)}</p>` : ''}${p.evidence && p.evidence.length ? `<h3>Kutipan asli</h3>${evidenceHtml(p.evidence)}` : ''}${crossreadSectionHtml(p.id)}${secondaryHtml(p.id)}`;
}
const CROSSREAD_INTRO = 'Pembacaan silang surat raja-raja Indrapura (DR1673) dengan sumber lain. Kesesuaian dengan De Leeuw dan Wells belum tentu independen karena bersumber VOC yang sama.';
const CROSSREAD_REL_ORDER = [
  { id: 'SESUAI', label: 'sejalan (belum tentu independen)' },
  { id: 'BERBEDA', label: 'berbeda' },
  { id: 'KONTEKS_TAMBAHAN', label: 'konteks tambahan' },
  { id: 'TIDAK_ADA_PADANAN', label: 'tidak ditemukan padanan (hasil pencarian, bukan bukti ketiadaan)' },
];
const CROSSREAD_REL_LABEL = Object.fromEntries(CROSSREAD_REL_ORDER.map((x) => [x.id, x.label]));
function crossreadRowHtml(r, showLinks = true) {
  const ll = r.letter_locator || {};
  const letterLoc = `${ll.volume || 'DR1673'} (${ll.file || 'docs/DR/DR1673.md'}) · baris ${ll.line_start}${ll.line_end && ll.line_end !== ll.line_start ? '–' + ll.line_end : ''}`;
  let otherLoc = '—';
  if (r.other_locator) {
    const ol = r.other_locator;
    otherLoc = `${ol.file} · baris ${ol.line_start}${ol.line_end !== ol.line_start ? '–' + ol.line_end : ''}`;
  } else if (r.claim_id) {
    otherLoc = `klaim ${r.claim_id} (secondary_claims.json)`;
  } else if (r.other_search_scope) {
    otherLoc = r.other_search_scope;
  }
  const relLabel = CROSSREAD_REL_LABEL[r.relation] || r.relation;
  const linksHtml = showLinks && r.links?.length
    ? `<p class="cr-links"><small>Terkait ranji: ${r.links.map((lid) => `<a href="#" data-focus="${esc(lid)}">${esc(nameOf(lid))}</a>`).join(' · ')}</small></p>`
    : '';
  return `<article class="crossread-row" data-cr-id="${esc(r.id)}" data-relation="${esc(r.relation)}">
    <div class="cr-head"><b>${esc(r.id)}</b> · ${esc(r.topic)} <span class="badge crossread-rel-badge" data-relation="${esc(r.relation)}">${esc(relLabel)}</span></div>
    <blockquote class="cr-quote" lang="nl">“${esc(r.letter_quote)}”<span class="loc">${esc(letterLoc)}</span></blockquote>
    <div class="cr-other"><b>Sumber lain:</b> ${esc(r.other_source)} <span class="muted">(${esc(r.other_kind)})</span>
      <blockquote class="cr-quote sec">${r.other_quote ? `“${esc(r.other_quote)}”` : '<em>(hasil pencarian)</em>'}<span class="loc">${esc(otherLoc)}</span></blockquote>
    </div>
    <p class="cr-indep"><b>Independensi:</b> ${esc(r.independence)}</p>
    ${linksHtml}
  </article>`;
}
function renderCrossreadPanel() {
  const rows = state.data.crossread || [];
  const groupsHtml = CROSSREAD_REL_ORDER.map((rel) => {
    const items = rows.filter((r) => r.relation === rel.id);
    return `<div class="crossread-group" data-relation="${esc(rel.id)}">
      <h3>${esc(rel.label)} (${items.length})</h3>
      ${items.map((r) => crossreadRowHtml(r, true)).join('')}
    </div>`;
  }).join('');
  return `<section id="crossread-panel" class="crossread-panel" aria-label="Pembacaan silang">
    <h2>Pembacaan silang (${rows.length})</h2>
    <p class="warn crossread-intro">${esc(CROSSREAD_INTRO)}</p>
    ${groupsHtml}
  </section>`;
}
function crossreadSectionHtml(entityId) {
  const items = (state.data.crossread || []).filter((r) => (r.links || []).includes(entityId));
  if (!items.length) return '';
  return `<section id="entity-crossread" class="entity-crossread" aria-label="Pembacaan silang">
    <h3>Pembacaan silang (${items.length})</h3>
    <p class="muted crossread-intro">${esc(CROSSREAD_INTRO)}</p>
    ${items.map((r) => crossreadRowHtml(r, false)).join('')}
  </section>`;
}
const OFFICE_CLASSES = [
  { id: 'SEZAMAN', label: 'Sezaman (VOC/CD)' },
  { id: 'TRADISI', label: 'Tradisi (Sejarah Melayu)' },
  { id: 'SEKUNDER', label: 'Literatur sekunder (Winstedt 1953; Lombard; catatan editor)' },
];
const OFFICE_WARNING = 'Hipotesis kerja: Melaka sebagai acuan bersama belum terbukti oleh sumber yang dibaca. Sejarah Melayu adalah teks tradisi yang disusun belakangan, bukan bukti sezaman. Gelar dan nama sering tertukar pada tanda tangan kontrak (catatan editor CD2).';
const OFFICE_BASIS_LABEL = {
  HEADER: 'kerajaan dibaca dari header',
  ISI_KONTRAK: 'dari isi kontrak',
  HEADER_TIDAK_COCOK: 'header berkas tidak cocok dengan isi; kerajaan dibaca dari isi',
  PENGANTAR_EDITOR: 'pengantar editor edisi modern (bukan dokumen sezaman)',
};
function officeExtraBadgesHtml(ent) {
  const extras = (ent.badges || []).filter((b) => b !== 'catatan/pembanding');
  return extras.map((b) => ` <span class="badge office-badge-extra">${esc(b)}</span>`).join('');
}
function renderOfficeEntry(o) {
  const clsLabel = OFFICE_CLASSES.find((c) => c.id === o.evidence_class)?.label || o.evidence_class;
  const locStr = `${o.file} · baris ${o.line_start}${o.line_end !== o.line_start ? '–' + o.line_end : ''}`;
  const basisLabel = o.reading_basis ? (OFFICE_BASIS_LABEL[o.reading_basis] || o.reading_basis) : '';
  return `<h2>${esc(o.polity)} — ${esc(o.id)}</h2>
    <p class="office-panel-badges"><span class="badge">${esc(clsLabel)}</span>${o.note_or_comparison ? ' <span class="badge office-badge-note">catatan/pembanding</span>' : ''}${officeExtraBadgesHtml(o)}</p>
    ${o.note_or_comparison ? '<p class="warn">Catatan editor atau pembanding; bukan pemegang jabatan.</p>' : ''}
    <dl class="kv">
      ${o.doc_id ? `<dt>Dokumen</dt><dd>${esc(o.doc_id)}</dd>` : ''}
      <dt>Header / sumber</dt><dd>${esc(o.header_or_source || '—')}</dd>
      <dt>Kerajaan</dt><dd>${esc(o.polity_reading || o.polity)}${basisLabel ? ` <span class="muted">(${esc(basisLabel)})</span>` : ''}</dd>
      ${o.title ? `<dt>Gelar</dt><dd>${esc(o.title)}</dd>` : ''}
      <dt>Kelas bukti</dt><dd>${esc(clsLabel)}</dd>
      <dt>Berkas &amp; baris</dt><dd>${esc(locStr)}</dd>
    </dl>
    <h3>Kutipan asli</h3><blockquote class="${o.evidence_class === 'SEKUNDER' ? 'sec' : ''}">“${esc(o.quote)}”<span class="loc">${esc(locStr)}</span></blockquote>
    <h3>${o.role_note ? 'Catatan peran' : 'Catatan'}</h3><p class="muted">${esc(o.role_note || o.claim)}</p>
    ${o.holder_id ? `<p><a href="#" data-focus="${esc(o.holder_id)}">Buka pemegang di ranji (${esc(nameOf(o.holder_id))})</a></p>` : ''}`;
}
function focus(id, push = true) {
  const d = state.data; const h = d.hById.get(id); const t = d.tById.get(id); const e = d.edges.find((x) => x.id === id); const p = d.pById.get(id); const a = d.aById.get(id); const pl = d.plById.get(id); const o = d.oById?.get(id); const gv2 = d.gv2ById?.get(id);
  if (!h && !t && !e && !p && !a && !pl && !o && !gv2) return;
  if (document.body.classList.contains('hide-right')) { document.body.classList.remove('hide-right'); $('btn-toggle-right')?.setAttribute('aria-pressed', 'false'); requestAnimationFrame(onResize); }
  setActivePanelTab(null);
  state.focus = id; state.place = pl ? pl.id : gv2 ? gv2.place_id : (h || a ? (h || a).place_id : null);
  $('panel-body').innerHTML = o ? renderOfficeEntry(o) : gv2 ? renderGv2Node(gv2) : pl ? renderPlacePanel(pl) : h ? renderHolder(h) : t ? renderTitle(t) : e ? renderEdge(e) : a ? renderAttest(a) : renderPlace(p);
  wirePanelLinks();
  document.querySelectorAll('#title-nav button').forEach((b) => b.classList.toggle('active', b.dataset.id === id || b.dataset.id === h?.title_line_id));
  document.querySelectorAll('#place-nav button').forEach((b) => b.classList.toggle('active', b.dataset.id === state.place));
  document.querySelectorAll('#offices-host .office-entry').forEach((b) => b.classList.toggle('active', b.dataset.officeId === id));
  if (camera && (h || t)) {
    if (h && state.mode === 'cluster' && mathCluster) mathCluster.ensureHolderRegionExpanded(h.id);
    const target = (h && state.mode === 'cluster' && mathCluster && mathCluster.getHolderPos(h.id))
      ? mathCluster.getHolderPos(h.id).clone()
      : (h ? new THREE.Vector3(h.x, h.y, h.z) : new THREE.Vector3(t.x, (colObj.get(t.id)?.top + colObj.get(t.id)?.bottom) / 2 || 0, t.z));
    const off = camera.position.clone().sub(controls.target);
    const desiredDist = Math.max(18, Math.min(off.length(), 36));
    flyTo(target, target.clone().add(off.setLength(desiredDist)), 420);
    syncPanSlider(); declutterKey = '';
  }
  if (camera && a) { const tg = new THREE.Vector3(a.x, a.y, a.z); const off = camera.position.clone().sub(controls.target); controls.target.copy(tg); camera.position.copy(tg.clone().add(off.setLength(Math.min(off.length(), 30)))); controls.update(); syncPanSlider(); declutterKey = ''; }
  if (gv2) setYear(gv2.year, false, false);
  else if (h) setYear(h.period[0], false, false); else if (a) setYear(a.year, false, false); else highlight();
  if (pl && state.mode === 'geni' && geniView) geniView.selectPlace(pl.id);
  else if (h && state.mode === 'geni' && geniView) geniView.highlightHolder(h.id);
  if (pl && camera) {
    if (state.mode === 'cluster') {
      const cy = mathCluster
        ? mathCluster.yearToY(pl.first_year && pl.last_year ? Math.round((pl.first_year + pl.last_year) / 2) : (state.year ?? 1705))
        : (pl.first_year && pl.last_year ? ((pl.first_year + pl.last_year) / 2 - d.years.min) : (state.year - d.years.min));
      flyTo(new THREE.Vector3(pl.slot_x, cy, pl.lane_z), new THREE.Vector3(pl.slot_x, cy + 5, pl.lane_z + 32), 380);
      syncPanSlider(); declutterKey = '';
    } else {
      const g = d.attestations.filter((x) => x.place_id === pl.id); if (g.length) { const cx = g.reduce((s0, x) => s0 + x.x, 0) / g.length; const cy = g.reduce((s0, x) => s0 + x.y, 0) / g.length; controls.target.set(cx, cy, d.layout.z_attest); controls.update(); syncPanSlider(); declutterKey = ''; }
    }
  }
  rulerKey = '';
  requestRender();
  if (push) syncUrl();
}

function wirePanelLinks() {
  $('panel-body').querySelectorAll('[data-focus]').forEach((x) => x.addEventListener('click', (ev) => { ev.preventDefault(); focus(x.dataset.focus); }));
  $('panel-body').querySelectorAll('[data-open-multiclaim]').forEach((x) => x.addEventListener('click', () => openRightPanel('btn-multiclaim', renderMulticlaimPanel(), true)));
  $('panel-body').querySelectorAll('[data-jump-year]').forEach((x) => x.addEventListener('click', () => setYear(+x.dataset.jumpYear, true, true)));
}
// ---------------- waktu, penyaring, tampilan ----------------
function setYear(y, push = true, reframe = false) {
  const d = state.data; const prevY = state.year;
  y = Math.max(d.years.min, Math.min(d.years.max, Math.round(y)));
  state.year = y; $('year').value = y; $('year-out').textContent = y;
  if (!officeUi.all && $('btn-jabatan')?.classList.contains('active') && state.data?.office_statements) paintOfficePanel();
  const act = d.holders.filter((h) => h.period[0] <= y && y <= h.period[1]); const na = d.attestations.filter((a) => a.year === y).length;
  const hasLocal = act.length > 0 || na > 0;
  $('year-count').textContent = hasLocal
    ? `${act.length} pemegang diatestasikan pada ${y}${act.length ? ': ' + act.slice(0, 3).map((h) => h.label.split(/[,(]/)[0].trim()).join('; ') + (act.length > 3 ? '…' : '') : ''} · ${na} atestasi nama`
    : `0 pemegang · 0 atestasi nama pada ${y}`;
  const nsEl = $('year-nosource');
  if (nsEl) { nsEl.hidden = hasLocal; nsEl.textContent = hasLocal ? '' : NO_LOCAL_SOURCE_TEXT; }
  if (yearPlane) yearPlane.position.y = (state.mode === 'cluster' && mathCluster) ? mathCluster.yearToY(y) : (y - d.years.min);
  if (geniView) geniView.setYear(y);
  if (popGeniView) popGeniView.setYear(y);
  document.querySelectorAll('#ribbon .yearline').forEach((l) => { const x = ribbonX(y); l.setAttribute('x1', x); l.setAttribute('x2', x); });
  if (reframe && camera) {
    if (state.mode === 'title') preset(state.preset || 'depan');
    else if (state.mode === 'cluster' && mathCluster) {
      const targetY = mathCluster.yearToY(y);
      const dy = targetY - controls.target.y;
      if (Math.abs(dy) > 12) {
        flyTo(new THREE.Vector3(controls.target.x, targetY, controls.target.z), new THREE.Vector3(camera.position.x, camera.position.y + dy, camera.position.z), 300);
      }
    } else if (state.mode === 'cluster' && ((y > 1720) || (prevY != null && prevY > 1720))) {
      const targetY = y > 1720 ? (y - d.years.min) : ((d.span.min + d.span.max) / 2 - d.years.min);
      const dy = targetY - controls.target.y;
      camera.position.y += dy; controls.target.y = targetY; controls.update();
    }
  }
  highlight(); if (push) syncUrl();
}
function highlight() {
  const d = state.data; const y = state.year; const T = state.mode === 'title'; const Cm = state.mode === 'cluster';
  const pf = state.focus && d.plById.has(state.focus) ? state.focus : null;
  declutterKey = '';
  const useMathCluster = Cm && !!mathCluster;
  if (clusterGroup) clusterGroup.visible = Cm && !useMathCluster;
  if (mathCluster) {
    mathCluster.root.visible = useMathCluster;
    syncCss2dVisibility(mathCluster.root, useMathCluster);
    if (useMathCluster) {
      mathCluster.opts.activeYear = y;
      mathCluster.opts.focusId = state.focus && d.hById.has(state.focus) ? state.focus : null;
      mathCluster.opts.focusPlace = pf;
      mathCluster.opts.focusZone = state.zone || 'ALL';
      mathCluster.opts.lens = state.lens;
      mathCluster.updateVisuals(camera?.quaternion);
      const st = mathCluster.getStats();
      const elSt = $('math-ctrl-stats');
      if (elSt) {
        elSt.textContent = st.expandedCount === 0
          ? 'Peta bersih · klik salah satu dari 9 wilayah untuk membuka menara Ranji 3D'
          : `Terbuka: ${st.expandedCount}/${st.nRegions} wilayah · ${st.visibleHolders} tokoh${st.visibleSupernodes ? ` + ${st.visibleSupernodes} klaster` : ''} · 0 tabrakan`;
      }
      if (yearPlane) yearPlane.visible = st.expandedCount > 0;
    }
  }
  if (yearPlane && !useMathCluster) yearPlane.visible = true;
  const showAlLabels = Cm && !useMathCluster && (state.showAllianceLabels || !!pf);
  for (const o of allianceObjs) { o.visible = showAlLabels; if (o.element) o.element.style.display = showAlLabels ? '' : 'none'; }
  for (const o of treeObjs) { o.visible = T; syncCss2dVisibility(o, T); }
  for (const [id, o] of nodeObj) {
    const h = d.hById.get(id); const active = h.period[0] <= y && y <= h.period[1]; const near = h.period[0] - 2 <= y && y <= h.period[1] + 2;
    const vis = state.layers.has(o.layer) && T;
    o.mesh.visible = vis; if (o.mesh.userData.bar) o.mesh.userData.bar.visible = vis;
    const pfh = state.focus && d.plById.has(state.focus) ? state.focus : null;
    o.mesh.material.color.copy(holderLensColor(h, active || id === state.focus || (pfh && h.place_id === pfh)));
    o.mesh.material.opacity = id === state.focus ? 0.95 : pfh ? (h.place_id === pfh ? 0.88 : 0.15) : active ? 0.85 : 0.35;
    const cenBoost = state.lens === 'centrality' ? (0.75 + holderCentralityScore(h) * 1.4) : 1;
    o.mesh.scale.setScalar((id === state.focus ? 1.6 : active ? 1.25 : 0.95) * cenBoost);
    o.label.visible = vis && (state.allNames || id === state.focus || near);
    o.label.element.classList.toggle('focus', id === state.focus);
  }
  for (const [, c] of colObj) { const vis = state.layers.has(c.layer) && T; c.mesh.visible = vis; c.label.visible = vis; }
  for (const { line, e } of edgeObj) {
    const group = e.type.startsWith('EXONYM') ? 'EXONYM' : e.type;
    const endVis = [e.from, e.to].every((id) => (nodeObj.get(id)?.mesh.visible ?? colObj.get(id)?.mesh.visible ?? true));
    line.visible = state.edgeTypes.has(group) && endVis && T;
  }
  if (cAtt && !useMathCluster) updateCluster();
  if (attMesh) {
    attMesh.visible = state.layers.has('ATTEST') && T;
    const pf = state.focus && d.plById.has(state.focus) ? state.focus : null;
    d.attestations.forEach((a, i) => attMesh.setColorAt(i, new THREE.Color(attColor(a, pf ? a.place_id === pf : (a.year === y || a.id === state.focus)))));
    attMesh.instanceColor.needsUpdate = true;
    for (const l of attLabels) scene.remove(l); attLabels.length = 0;
    const cur = d.attestations.filter((a) => (pf ? a.place_id === pf : a.year === y) || a.id === state.focus);
    if (attMesh.visible && (state.allNames || cur.length <= 25 || state.focus?.startsWith?.('R'))) {
      for (const a of cur) { if (!state.allNames && cur.length > 25 && a.id !== state.focus) continue;
        const l = label(a.actor.length > 30 ? a.actor.slice(0, 29) + '…' : a.actor, 'att' + (a.id === state.focus ? ' focus' : ''), new THREE.Vector3(a.x + 0.3, a.y + 0.35, a.z)); scene.add(l); attLabels.push(l); }
    }
  }
  document.querySelectorAll('#ribbon .dot').forEach((c) => c.setAttribute('r', c.dataset.id === state.focus ? 6 : 4));
  document.querySelectorAll('#table-host tr[data-id]').forEach((r) => r.setAttribute('aria-selected', String(r.dataset.id === state.focus)));
  syncCss2dVisibility(clusterGroup, Cm && !useMathCluster);
  if (mathCluster) syncCss2dVisibility(mathCluster.root, useMathCluster);
  if (!showAlLabels) for (const o of allianceObjs) { o.visible = false; if (o.element) o.element.style.display = 'none'; }
  requestRender();
}
function updateCluster() {
  const d = state.data; const y = state.year; const pf = state.focus && d.plById.has(state.focus) ? state.focus : null;
  if (eraBandsGroup) {
    const showEra = state.mode === 'cluster' && (state.lens === 'role' || state.audience === 'awam');
    eraBandsGroup.visible = showEra;
    syncCss2dVisibility(eraBandsGroup, showEra);
  }
  if (cHold) {
    cHold.visible = false;
  }
  if (cHoldSprites) {
    cHoldSprites.visible = state.mode === 'cluster';
    for (const h of d.holders) {
      const sp = spriteObj.get(h.id);
      if (!sp) continue;
      const inWin = pf ? h.place_id === pf : (h.period[0] - 12 <= y && y <= h.period[1] + 12);
      const isFoc = h.id === state.focus;
      let k = isFoc ? 3.5 : inWin ? 2.4 : 1.15;
      if (state.lens === 'centrality') k = (0.95 + holderCentralityScore(h) * 2.5) * (isFoc ? 1.4 : 1.0);
      sp.scale.setScalar(k);
      sp.material.opacity = (isFoc || inWin) ? 0.96 : 0.24;
      sp.renderOrder = isFoc ? 10 : inWin ? 5 : 1;
    }
  }
  d.attestations.forEach((a, i) => cAtt.setColorAt(i, new THREE.Color(attColor(a, pf ? a.place_id === pf : (a.year === y || a.id === state.focus)))));
  if (cAtt.instanceColor) cAtt.instanceColor.needsUpdate = true;
  cAtt.visible = state.layers.has('ATTEST');
  for (const { line, e } of clusterEdges) line.visible = state.edgeTypes.has(e.type);
  for (const l of polLines) {
    clusterGroup.remove(l);
    if (l.geometry) l.geometry.dispose();
    if (l.material) l.material.dispose();
  }
  polLines.length = 0;
  if (state.mode === 'cluster' && state.edgeTypes.has('POLITICAL')) {
    const anc = new Map(d.polity_anchors.map((x) => [x.polity, x]));
    const ps = d.attestations.filter((a) => a.pol?.political && a.pol.polity !== 'NONE' && (pf ? a.place_id === pf : a.year === y));
    for (const a of ps) {
      const an = anc.get(a.pol.polity); if (!an || (an.x === a.cluster.x && an.z === a.cluster.z)) continue;
      const A = new THREE.Vector3(a.cluster.x, a.cluster.y, a.cluster.z); const B = new THREE.Vector3(an.x, a.cluster.y, an.z);
      const mid = A.clone().add(B).multiplyScalar(0.5); mid.z += 4 + A.distanceTo(B) * 0.06;
      const color = css(POL_COLOR[a.pol.valence] || '--muted'); const dashed = a.pol.confidence === 'LOW';
      const mat = dashed ? new THREE.LineDashedMaterial({ color, dashSize: 0.4, gapSize: 0.3, transparent: true, opacity: 0.55 }) : new THREE.LineBasicMaterial({ color, transparent: true, opacity: a.pol.confidence === 'HIGH' ? 0.95 : 0.7 });
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(A, mid, B).getPoints(20)), mat); line.computeLineDistances(); line.userData = { kind: 'pol', id: a.id };
      clusterGroup.add(line); polLines.push(line);
    }
  }
  for (const c of cardObjs) clusterGroup.remove(c); cardObjs.length = 0;
  clearClusterLeaders();
  const stageEl = $('stage');
  if (stageEl) {
    const wantDense = state.mode === 'cluster' && state.view === '3d' && !!pf;
    if (stageEl.classList.contains('mobile-place-focus') !== wantDense) {
      stageEl.classList.toggle('mobile-place-focus', wantDense);
      onResize();
    }
  }
  if (state.mode !== 'cluster') return;
  if (cGv2) {
    const gv2List = d.graph_v2_cluster_nodes || [];
    gv2List.forEach((g, i) => {
      const base = new THREE.Color(TIER_COLORS[g.epistemic_tier] || '#4a5568');
      const active = pf ? g.place_id === pf : (g.year <= y && y <= g.year_end);
      cGv2.setColorAt(i, active ? base : base.clone().lerp(new THREE.Color(css('--bg')), 0.65));
    });
    if (cGv2.instanceColor) cGv2.instanceColor.needsUpdate = true;
    cGv2.visible = state.mode === 'cluster';
  }
  // Hapus tembok kartu CSS2D bertumpuk; hanya tampilkan 1 label jika satu pemegang dipilih
  const selH = state.focus ? d.hById.get(state.focus) : null;
  if (selH) {
    const sp = spriteObj.get(selH.id);
    const sx = sp ? sp.userData.sx : selH.cluster.x;
    const sz = sp ? sp.userData.sz : selH.cluster.z;
    const el = document.createElement('div'); el.className = 'label card mini';
    el.innerHTML = `<b>${esc(selH.period[0])}</b> · ${esc(selH.label.slice(0, 42))}`;
    const o = new CSS2DObject(el);
    o.position.set(sx, selH.cluster.y + 1.4, sz);
    o.userData = { anchor: o.position.clone(), pf: true };
    clusterGroup.add(o); cardObjs.push(o);
  }
}
function syncUrl() {
  const p = new URLSearchParams(); p.set('tahun', state.year); if (state.mode === 'cluster') p.set('mode', 'klaster'); if (state.audience === 'awam') p.set('audiens', 'awam'); if (state.focus) p.set('fokus', state.focus);
  if (state.view === 'table') p.set('tampilan', 'tabel'); else if (state.view === 'offices') p.set('tampilan', 'jabatan');
  history.replaceState(null, '', '?' + p.toString());
}
function setView(v, push = true) {
  if (!state.webgl && v === '3d') v = 'table';
  state.view = v; const table = v === 'table'; const offices = v === 'offices'; const is3d = v === '3d';
  const useMl = is3d && state.mode === 'cluster' && !!mapView;
  $('table-host').hidden = !table; $('offices-host').hidden = !offices;
  if ($('map-host')) $('map-host').hidden = !useMl;
  $('canvas-host').hidden = !is3d || useMl || state.mode === 'geni';
  $('hint').hidden = !is3d || useMl || state.mode === 'geni';
  const ruler = $('place-ruler'); if (ruler) ruler.hidden = !is3d;
  const pan = document.querySelector('.pan-bar'); if (pan) pan.hidden = !is3d;
  const cam = document.querySelector('.cam-bar'); if (cam) cam.hidden = !is3d;
  $('btn-view').setAttribute('aria-pressed', String(table)); $('btn-view').textContent = table ? '3D' : (state.webgl ? 'Tabel' : 'Tabel (WebGL tidak tersedia)');
  const bo = $('btn-offices'); if (bo) { bo.setAttribute('aria-pressed', String(offices)); bo.classList.toggle('active', offices); }
  if (!is3d) { $('stage')?.classList.remove('mobile-place-focus'); clearClusterLeaders(); } else requestAnimationFrame(onResize);
  if (push) syncUrl();
}
function showHelp(on) {
  $('help').hidden = !on;
  if (on) $('btn-help-close').focus(); else { try { localStorage.setItem('adatviz-help-seen', '1'); } catch { /* abaikan */ } }
}
const PANEL_TAB_IDS = ['btn-regen-model', 'btn-findings', 'btn-crosstest', 'btn-patterns', 'btn-jabatan', 'btn-crossread', 'btn-multiclaim', 'btn-metrics', 'btn-analysis'];
function renderRegenModelPanel() {
  const m = state.data?.regen_penghulu_model;
  if (!m || !m.councils) return '<p class="muted">Data model Regen × Penghulu belum tersedia.</p>';
  const ss = m.survival_summary || {};
  const era = ss.era_comparison || {};
  const smug = m.smuggling_stats || {};
  const prev = m.prevalence_stats || [];
  const pang = prev.find((x) => x.anchor_key === 'PANGLIMA');
  const reg = prev.find((x) => x.anchor_key === 'REGENT');
  const pong = prev.find((x) => x.anchor_key === 'PONGLOU');
  const jumpYearMap = {
    'POL-PADANG': 1705, 'POL-SALIDO': 1687, 'POL-PAINAN': 1712, 'POL-INDRAPURA': 1731,
    'POL-PARIAMAN': 1712, 'POL-TIKU': 1686, 'POL-BARUS': 1712, 'POL-PATAPAHAN': 1683,
    'POL-TARUSAN-BAYANG': 1686, 'POL-BANDA-AIRHAJI': 1685, 'POL-SUNGAI-PAGU': 1712,
    'POL-LIMO-KAUM': 1687, 'POL-PAGARUYUNG': 1726,
  };
  const polityPlaceMap = {
    'POL-PADANG': 'PLACE:PADANG', 'POL-SALIDO': 'PLACE:SILLIDA', 'POL-PAINAN': 'PLACE:PAINAN',
    'POL-INDRAPURA': 'PLACE:INDRAPURA', 'POL-PARIAMAN': 'PLACE:PRIAMAN', 'POL-TIKU': 'PLACE:TIKU',
    'POL-BARUS': 'PLACE:BAROS', 'POL-PATAPAHAN': 'PLACE:SIAK_KUANTAN', 'POL-TARUSAN-BAYANG': 'PLACE:TARUSAN',
    'POL-BANDA-AIRHAJI': 'PLACE:AIR_HAJI', 'POL-SUNGAI-PAGU': 'PLACE:SUNGAI_PAGU',
    'POL-LIMO-KAUM': 'PLACE:LIMO_KAUM', 'POL-PAGARUYUNG': 'PLACE:PAGARUYUNG',
  };
  const councilRows = (m.councils || []).map((c) => {
    const jy = jumpYearMap[c.polity_id] || 1705;
    const jp = polityPlaceMap[c.polity_id] || 'PLACE:PADANG';
    return `<div class="rp-card">
      <div class="rp-card-head">
        <strong>${esc(c.polity_name)}</strong>
        <button type="button" class="rp-jump" data-jump-year="${jy}" data-jump-place="${esc(jp)}" title="Lompat kamera 3D ke ${esc(c.polity_name)} (${jy})">Lompat ${jy} ↗</button>
      </div>
      <div class="rp-meta">${esc(c.leader_title_pre_voc)} → <strong>${esc(c.leader_title_voc)}</strong> · <em>${esc(c.council_size)}</em></div>
      <div class="rp-note">${esc(c.voc_oversight_mechanism)}</div>
    </div>`;
  }).join('');
  const corridorOf = (pol) => {
    const p = String(pol || '').toUpperCase();
    if (p === 'PADANG') return 'padang';
    if (['SALIDO', 'PAINAN', 'INDRAPURA', 'TARUSAN_BAYANG', 'BANDA_AIR_HAJI'].includes(p)) return 'selatan';
    if (['PARIAMAN', 'TIKU', 'BARUS'].includes(p)) return 'utara';
    return 'darek';
  };
  const nodePlaceFallback = {
    PADANG: 'PLACE:PADANG', SALIDO: 'PLACE:SILLIDA', PAINAN: 'PLACE:PAINAN', INDRAPURA: 'PLACE:INDRAPURA',
    PARIAMAN: 'PLACE:PRIAMAN', TIKU: 'PLACE:TIKU', BARUS: 'PLACE:BAROS', PATAPAHAN_KAMPAR: 'PLACE:SIAK_KUANTAN',
    SIAK_MALAKA: 'PLACE:SIAK_KUANTAN', TARUSAN_BAYANG: 'PLACE:TARUSAN', BANDA_AIR_HAJI: 'PLACE:AIR_HAJI',
    SUNGAI_PAGU: 'PLACE:SUNGAI_PAGU', LIMO_KAUM: 'PLACE:LIMO_KAUM', PAGARUYUNG: 'PLACE:PAGARUYUNG', BATAVIA: 'PLACE:BATAVIA',
  };
  const lifelineRows = (m.lifelines || []).map((r) => {
    const cor = corridorOf(r.polity);
    const jh = r.matched_holder_id ? ` data-jump-holder="${esc(r.matched_holder_id)}"` : '';
    const jp = r.matched_place_id || nodePlaceFallback[r.polity] || 'PLACE:PADANG';
    return `<button type="button" class="rp-lf-row rp-lf-btn" data-corridor="${cor}" data-jump-year="${r.start_year}" data-jump-place="${esc(jp)}"${jh} title="Klik untuk lompat ke tahun ${r.start_year} di adegan 3D">
      <span class="rp-lf-yr">${r.start_year}–${r.end_year}</span>
      <span><strong>${esc(r.name)}</strong> · ${esc(r.role)} <em>(${esc(r.outcome_label)})</em></span>
    </button>`;
  }).join('');
  const sr = m.spelling_reconciliation || {};
  const srHtml = sr.available ? `
    <details class="rp-recon">
      <summary>Rekonsiliasi Ejaan <code>rapidfuzz</code>: <b>${sr.matched_count}/${sr.total_elites}</b> tokoh terpetakan ke simpul 3D</summary>
      <p class="muted small">${esc(sr.caution)}</p>
      <ul>${(sr.variant_pairs || []).slice(0, 12).map((v) => `<li><a href="#" data-focus="${esc(v.holder_id)}">${esc(v.regen_name)}</a> ↔ <em>${esc(v.holder_label)}</em> <small>(skor ${v.similarity})</small></li>`).join('')}</ul>
    </details>` : '';
  return `
    <h2>Model Gabungan: Panglima → Regen × Penghulu (1661–1799)</h2>
    <p class="muted">Integrasi langsung dari korpus <a href="../graf/regen/">Panglima → Regen</a> (${m.summary?.elites_count || 44} tokoh, ${m.summary?.transitions_count || 73} transisi, ${m.summary?.councils_count || 13} dewan wilayah).</p>
    <div class="rp-kpis">
      <div class="rp-kpi"><span>Ketahanan Jabatan (KM)</span><strong>Median ${ss.median_duration_years || 11} thn</strong><small>≤1695: ${era.early_median} thn vs >1695: ${era.late_median} thn (U=${era.mann_whitney_u}, p=${era.p_duration})</small></div>
      <div class="rp-kpi"><span>Pergeseran Leksikal HTR</span><strong>Regent OR=${reg?.odds_ratio || '-'}</strong><small>Panglima OR=${pang?.odds_ratio || '-'} · Penghulu OR=${pong?.odds_ratio || '-'} (stabil)</small></div>
      <div class="rp-kpi"><span>Penyelundupan / Jalur Timur</span><strong>OR=${smug.odds_ratio || '-'} (p=${smug.p_value_str || '-'})</strong><small>Inggris/Natal: ${smug.routes_total?.english_natal_bengkulu || 0} · Aceh: ${smug.routes_total?.aceh_north || 0} · Timur: ${smug.routes_total?.east_patapahan_siak || 0} scan</small></div>
    </div>
    ${srHtml}
    <h3>13 Dewan Wilayah &amp; Lompat 3D</h3>
    <div class="rp-grid">${councilRows}</div>
    <h3>35 Masa Jabatan Elite (1661–1799)</h3>
    <div class="rp-filters" role="group" aria-label="Filter koridor">
      <button type="button" class="qf-btn active" data-lf-filter="all">Semua</button>
      <button type="button" class="qf-btn" data-lf-filter="padang">Padang</button>
      <button type="button" class="qf-btn" data-lf-filter="selatan">Selatan</button>
      <button type="button" class="qf-btn" data-lf-filter="utara">Utara</button>
      <button type="button" class="qf-btn" data-lf-filter="darek">Darek &amp; Timur</button>
    </div>
    <div class="rp-lf-list">${lifelineRows}</div>
  `;
}
function setActivePanelTab(activeId) {
  for (const tid of PANEL_TAB_IDS) {
    const el = $(tid); if (!el) continue;
    const on = tid === activeId;
    el.classList.toggle('active', on);
    el.setAttribute('aria-pressed', String(on));
  }
}
function openRightPanel(activeId, html, wireLinks = false) {
  if (document.body.classList.contains('hide-right')) {
    document.body.classList.remove('hide-right');
    $('btn-toggle-right')?.setAttribute('aria-pressed', 'false');
    requestAnimationFrame(onResize);
  }
  setActivePanelTab(activeId);
  $('panel-body').innerHTML = html;
  if (wireLinks) wirePanelLinks();
  $('panel-body').querySelectorAll('[data-jump-year]').forEach((b) => b.addEventListener('click', () => {
    const y = parseInt(b.dataset.jumpYear || '1705', 10);
    if (!Number.isNaN(y)) setYear(y, true, true);
    if (b.dataset.jumpHolder) focus(b.dataset.jumpHolder, true);
    else if (b.dataset.jumpPlace) focus(b.dataset.jumpPlace, true);
  }));
  $('panel-body').querySelectorAll('[data-lf-filter]').forEach((btn) => btn.addEventListener('click', () => {
    const f = btn.dataset.lfFilter || 'all';
    $('panel-body').querySelectorAll('[data-lf-filter]').forEach((x) => x.classList.toggle('active', x === btn));
    $('panel-body').querySelectorAll('.rp-lf-row[data-corridor]').forEach((row) => {
      row.hidden = f !== 'all' && row.dataset.corridor !== f;
    });
  }));
  if (window.innerWidth <= 900) document.querySelector('.panel')?.scrollIntoView({ behavior: 'auto', block: 'start' });
}
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const btn = $('btn-theme');
  if (btn) btn.textContent = theme === 'dark' ? 'Terang' : 'Gelap';
  if (mapView) mapView.setTheme();
  if (scene) {
    scene.background = new THREE.Color(css('--bg'));
    if (scene.fog) scene.fog.color.set(css('--bg'));
  }
  if (state.data) {
    buildRibbon();
    if (state.year != null) {
      const x = ribbonX(state.year);
      document.querySelectorAll('#ribbon .yearline').forEach((l) => { l.setAttribute('x1', x); l.setAttribute('x2', x); });
    }
  }
}
function wireUi() {
  $('year').addEventListener('input', (ev) => setYear(+ev.target.value, true, true));
  $('btn-prev').addEventListener('click', () => setYear(state.year - 1, true, true));
  $('btn-regen-model')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-regen-model', renderRegenModelPanel(), true); });
  $('btn-analysis').addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-analysis', renderAnalysis(), true); });
  $('btn-metrics')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-metrics', renderMetricsPanel(), true); });
  $('btn-multiclaim')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-multiclaim', renderMulticlaimPanel(), true); });
  $('btn-findings')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-findings', renderFindings(), true); });
  $('btn-patterns')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-patterns', renderPatterns(), true); });
  $('btn-jabatan')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openOfficePanel(); });
  $('btn-crosstest')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-crosstest', renderCrosstest(), true); });
  $('btn-crossread')?.addEventListener('click', () => { const m = $('analysis-menu'); if (m) m.open = false; openRightPanel('btn-crossread', renderCrossreadPanel(), true); });
  $('btn-alliance-labels')?.addEventListener('click', () => {
    state.showAllianceLabels = !state.showAllianceLabels;
    $('btn-alliance-labels').setAttribute('aria-pressed', String(state.showAllianceLabels));
    $('btn-alliance-labels').classList.toggle('active', state.showAllianceLabels);
    highlight();
  });
  $('btn-yearlist').addEventListener('click', () => openRightPanel(null, renderYearList(state.year), true));
  $('btn-rm-pattern')?.addEventListener('click', () => {
    const on = $('ribbon').classList.toggle('rm-pattern-highlight');
    $('btn-rm-pattern').setAttribute('aria-pressed', String(on));
    if (on) openRightPanel(null, renderReadingPatternGroup(), true);
  });
  $('btn-toggle-left')?.addEventListener('click', () => {
    const on = document.body.classList.toggle('hide-left');
    $('btn-toggle-left').setAttribute('aria-pressed', String(on));
    requestAnimationFrame(onResize);
  });
  $('btn-toggle-right')?.addEventListener('click', () => {
    const on = document.body.classList.toggle('hide-right');
    $('btn-toggle-right').setAttribute('aria-pressed', String(on));
    requestAnimationFrame(onResize);
  });
  const initDark = document.documentElement.dataset.theme === 'dark' || (!document.documentElement.dataset.theme && matchMedia('(prefers-color-scheme: dark)').matches);
  if ($('btn-theme')) $('btn-theme').textContent = initDark ? 'Terang' : 'Gelap';
  $('btn-theme')?.addEventListener('click', () => {
    const isDark = document.documentElement.dataset.theme === 'dark' || (!document.documentElement.dataset.theme && matchMedia('(prefers-color-scheme: dark)').matches);
    applyTheme(isDark ? 'light' : 'dark');
  });
  $('btn-next').addEventListener('click', () => setYear(state.year + 1, true, true));
  $('btn-view').addEventListener('click', () => setView(state.view === 'table' ? '3d' : 'table'));
  $('btn-offices').addEventListener('click', () => setView(state.view === 'offices' ? '3d' : 'offices'));
  $('btn-names').addEventListener('click', () => { state.allNames = !state.allNames; $('btn-names').setAttribute('aria-pressed', String(state.allNames)); if (state.mode === 'title' && camera) preset(state.preset || 'depan'); highlight(); });
  $('btn-pan-up').addEventListener('click', () => panY(8)); $('btn-pan-down').addEventListener('click', () => panY(-8));
  $('btn-pan-left').addEventListener('click', () => panX(-12)); $('btn-pan-right').addEventListener('click', () => panX(12));
  $('pan-slider').addEventListener('input', (ev) => { const dx = Number(ev.target.value) - controls.target.x; camera.position.x += dx; controls.target.x += dx; controls.update(); });
  $('stage').addEventListener('wheel', (ev) => { if (ev.shiftKey) { ev.preventDefault(); panX(Math.sign(ev.deltaY || ev.deltaX) * 6); } }, { passive: false });
  $('btn-zoom-in').addEventListener('click', () => zoom(0.8)); $('btn-zoom-out').addEventListener('click', () => zoom(1.25));
  $('btn-zoom-fit')?.addEventListener('click', () => {
    if (state.mode === 'geni' && geniView) { geniView.fit(); updateZoomReadout(); }
    else if (state.mode === 'cluster' && mapView) { mapView.fitAll(); updateZoomReadout(); }
    else { preset(state.preset || 'depan'); baseZoomDist = Math.max(20, camera.position.distanceTo(controls.target)); updateZoomReadout(); }
  });
  document.querySelectorAll('[data-preset]').forEach((b) => b.addEventListener('click', () => preset(b.dataset.preset)));
  document.querySelectorAll('[data-mode]').forEach((b) => b.addEventListener('click', () => setMode(b.dataset.mode)));
  document.querySelectorAll('[data-audience]').forEach((b) => b.addEventListener('click', () => setAudience(b.dataset.audience)));
  const bindMathToggle = (id, key) => {
    const btn = $(id);
    if (!btn) return;
    btn.addEventListener('click', () => {
      if (!mathCluster) return;
      mathCluster.opts[key] = !mathCluster.opts[key];
      const on = !!mathCluster.opts[key];
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-pressed', String(on));
      highlight();
    });
  };
  $('btn-math-collapse-all')?.addEventListener('click', () => {
    closeMapRanjiPopover();
    if (mapView && state.mode === 'cluster') mapView.fitAll();
    else focusRegion('ALL');
  });
  $('btn-math-bridges')?.addEventListener('click', () => {
    const btn = $('btn-math-bridges');
    const on = btn.getAttribute('aria-pressed') !== 'true';
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-pressed', String(on));
    if (mapView) mapView.setShowBridges(on);
    if (mathCluster) { mathCluster.opts.showBridges = on; highlight(); }
  });
  $('btn-math-chains')?.addEventListener('click', () => {
    const btn = $('btn-math-chains');
    const on = btn.getAttribute('aria-pressed') !== 'true';
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-pressed', String(on));
    if (mapView) mapView.setShowChainBridges(on);
    if (mathCluster) { mathCluster.opts.showChainBridges = on; highlight(); }
  });
  $('btn-math-tambo')?.addEventListener('click', () => {
    const btn = $('btn-math-tambo');
    const on = btn.getAttribute('aria-pressed') !== 'true';
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-pressed', String(on));
    if (mapView) mapView.setShowTamboLayer(on);
    if (on) { openRightPanel(null, renderTamboOverviewPanel(), true); wirePanelLinks(); }
  });
  $('btn-math-audit')?.addEventListener('click', () => {
    openRightPanel(null, renderCleaningAuditPanel(), true);
    wirePanelLinks();
  });
  const _cc = state.mathPack?.category_cleaning?.counts;
  const _pr = state.mathPack?.entity_resolution?.candidate_cleaning?.pruned_total;
  const _stEl = $('math-ctrl-stats');
  if (_stEl && _cc) {
    _stEl.textContent = `${_cc.active_regions} wilayah bersih · ${_cc.active_total} tokoh · ${_cc.quarantined_total} luar/tak tentu & ${_pr ?? 0} kandidat semu disaring`;
  }
  $('btn-help').addEventListener('click', () => showHelp(true)); $('btn-help-close').addEventListener('click', () => showHelp(false));
  $('help').addEventListener('click', (ev) => { if (ev.target.id === 'help') showHelp(false); });
  document.querySelectorAll('[data-layer]').forEach((c) => c.addEventListener('change', () => { c.checked ? state.layers.add(c.dataset.layer) : state.layers.delete(c.dataset.layer); highlight(); }));
  document.querySelectorAll('[data-edge]').forEach((c) => c.addEventListener('change', () => { c.checked ? state.edgeTypes.add(c.dataset.edge) : state.edgeTypes.delete(c.dataset.edge); highlight(); }));
  wireSearch();
  addEventListener('keydown', (ev) => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName) && document.activeElement.type !== 'checkbox' && document.activeElement.type !== 'range';
    if (ev.key === 'Escape') { if (!$('help').hidden) showHelp(false); else if ($('map-ranji-popover') && !$('map-ranji-popover').hidden) closeMapRanjiPopover(); else { $('search-results').hidden = true; document.activeElement?.blur(); } return; }
    if (typing) return;
    const k = ev.key;
    if (k === '/') { ev.preventDefault(); $('search').focus(); }
    else if (k === '?') showHelp(true);
    else if ((k === 'ArrowLeft' || k === 'ArrowRight') && ev.shiftKey) panX(k === 'ArrowLeft' ? -12 : 12);
    else if ((k === 'ArrowUp' || k === 'ArrowDown') && ev.shiftKey) { ev.preventDefault(); panY(k === 'ArrowUp' ? 8 : -8); }
    else if (k.toLowerCase() === 'w') panY(8); else if (k.toLowerCase() === 's') panY(-8);
    else if (k.toLowerCase() === 'a') panX(-12); else if (k.toLowerCase() === 'd') panX(12);
    else if (k === 'ArrowLeft') setYear(state.year - 1, true, true);
    else if (k === 'ArrowRight') setYear(state.year + 1, true, true);
    else if (k.toLowerCase() === 'g') setMode('geni');
    else if (k.toLowerCase() === 'k') setMode(state.mode === 'cluster' ? 'title' : 'cluster');
    else if (k === '0') $('btn-zoom-fit')?.click();
    else if (k === '1') preset('depan'); else if (k === '2') preset('samping'); else if (k === '3') preset('miring');
    else if (k === '+' || k === '=') zoom(0.8); else if (k === '-') zoom(1.25);
    else if (k.toLowerCase() === 'n') $('btn-names').click();
    else if (k.toLowerCase() === 'j') $('btn-offices').click();
    else if (k.toLowerCase() === 't' && state.webgl) $('btn-view').click();
  });
}

// ---------------- pencarian dan navigasi garis gelar ----------------
function searchIndex() {
  const d = state.data; const items = [];
  for (const h of d.holders) items.push({ id: h.id, title: h.label, sub: `${periodText(h.period)} · ${h.title_line_id ? d.tById.get(h.title_line_id).label : KIND_LABEL[h.kind]}`, keys: norm(h.label + ' ' + (h.place_hint || '')) });
  for (const t of d.title_lines) items.push({ id: t.id, title: t.label + ' (garis gelar)', sub: t.source_forms.join(', '), keys: norm(t.label + ' ' + t.source_forms.join(' ') + ' ' + (t.researcher_gloss?.gloss || '')) });
  for (const e of d.edges.filter((x) => x.type === 'ALIAS')) items.push({ id: e.id, title: e.alias_forms.join(' = '), sub: 'alias', keys: norm(e.alias_forms.join(' ')) });
  for (const pl of d.places || []) items.push({ id: pl.id, title: pl.label + ' (tempat)', sub: pl.gloss, keys: norm(pl.label + ' ' + (pl.variants || []).join(' ') + ' ' + pl.gloss) });
  for (const p of d.place_notes || []) items.push({ id: p.id, title: p.source_form + ' (tempat)', sub: p.gloss, keys: norm(p.source_form + ' ' + p.gloss) });
  for (const a of d.attestations) items.push({ id: a.id, title: a.actor, sub: `${a.year} · ${a.place} · atestasi`, keys: norm(a.actor + ' ' + a.place + ' ' + a.title) });
  return items;
}
function wireSearch() {
  const idx = searchIndex(); const input = $('search'); const list = $('search-results'); let sel = -1; let cur = [];
  const render = () => {
    const q = norm(input.value);
    cur = q.length < 2 ? [] : idx.filter((i) => i.keys.includes(q)).slice(0, 20);
    list.innerHTML = cur.map((i, k) => `<li role="option" data-id="${esc(i.id)}" aria-selected="${k === sel}">${esc(i.title)}<small>${esc(i.sub)}</small></li>`).join('') || (q.length >= 2 ? '<li aria-disabled="true">Tidak ditemukan</li>' : '');
    list.hidden = q.length < 2;
    list.querySelectorAll('li[data-id]').forEach((li) => li.addEventListener('mousedown', (ev) => { ev.preventDefault(); choose(li.dataset.id); }));
  };
  const choose = (id) => { focus(id); list.hidden = true; input.blur(); };
  input.addEventListener('input', () => { sel = -1; render(); });
  input.addEventListener('keydown', (ev) => {
    if (ev.key === 'ArrowDown') { sel = Math.min(sel + 1, cur.length - 1); render(); ev.preventDefault(); }
    else if (ev.key === 'ArrowUp') { sel = Math.max(sel - 1, 0); render(); ev.preventDefault(); }
    else if (ev.key === 'Enter' && cur.length) { choose(cur[Math.max(sel, 0)].id); ev.preventDefault(); }
  });
  input.addEventListener('blur', () => setTimeout(() => { list.hidden = true; }, 150));
}
function buildPlaceNav() {
  const d = state.data;
  const zones = d.zones || [{ id: 'ALL', label: 'Semua' }];
  let html = '';
  for (const z of zones) {
    const ps = d.places.filter((p) => (p.n_attestations + p.n_holders + (p.n_graf_v2 || 0)) > 0 && p.id !== 'PLACE:UMUM' && (p.zone || 'RANTAU_LUAR') === z.id);
    if (!ps.length) continue;
    html += `<div class="grp">${esc(z.label)}</div>`;
    for (const p of ps) {
      const cnt = p.n_attestations + p.n_holders + (p.n_graf_v2 || 0);
      html += `<button type="button" data-id="${esc(p.id)}">${esc(p.label)} <span class="count">(${cnt})</span></button>`;
    }
  }
  const umum = d.plById.get('PLACE:UMUM');
  if (umum) html += `<button type="button" data-id="PLACE:UMUM" class="muted">${esc(umum.label)} <span class="count">(${umum.n_attestations + umum.n_holders})</span></button>`;
  $('place-nav').innerHTML = html;
  $('place-nav').querySelectorAll('button').forEach((b) => b.addEventListener('click', () => focus(b.dataset.id)));
}
function buildTitleNav() {
  const d = state.data; let s = ''; const emptyBtns = [];
  for (const g of d.groups) {
    const ts = d.title_lines.filter((t) => t.group === g.id);
    const loose = g.id === 'TANPA_GARIS' ? d.holders.filter((h) => !h.title_line_id && h.anchor === null) : [];
    if (!ts.length && !loose.length) continue;
    const activeTs = ts.filter((t) => d.holders.some((h) => h.title_line_id === t.id));
    if (activeTs.length || loose.length) s += `<div class="grp">${esc(g.label)}</div>`;
    for (const t of ts) {
      const cnt = d.holders.filter((h) => h.title_line_id === t.id).length;
      const btn = `<button type="button" data-id="${esc(t.id)}" class="${t.layer === 'LOCAL_GELAR' ? '' : 'l1'}">${esc(t.label)} <span class="count">(${cnt})</span></button>`;
      if (cnt === 0) emptyBtns.push(btn); else s += btn;
    }
    for (const h of loose) s += `<button type="button" data-id="${esc(h.id)}">${esc(h.label)} <span class="count">${periodText(h.period)}</span></button>`;
  }
  if (emptyBtns.length) s += `<details class="empty-titles-fold"><summary>Garis gelar tanpa pemegang (${emptyBtns.length})</summary>${emptyBtns.join('')}</details>`;
  $('title-nav').innerHTML = s;
  $('title-nav').querySelectorAll('button').forEach((b) => b.addEventListener('click', () => focus(b.dataset.id)));
}

// ---------------- tabel (cadangan 2D) ----------------
function buildTable() {
  const d = state.data; const rows = [...d.holders].sort((a, b) => a.period[0] - b.period[0] || a.label.localeCompare(b.label));
  $('table-host').innerHTML = `<table><caption class="muted">Pemegang menurut tahun atestasi (identitas semua belum terselesaikan)</caption>
    <thead><tr><th>Periode</th><th>Bentuk sumber</th><th>Garis gelar</th><th>Lapisan</th><th>Tempat</th><th>Lokator</th></tr></thead><tbody>
    ${rows.map((h) => { const t = h.title_line_id ? d.tById.get(h.title_line_id) : null; return `<tr tabindex="0" data-id="${esc(h.id)}"><td>${periodText(h.period)}</td><td lang="nl">${esc(h.label)}</td>
      <td>${esc(t?.label || '—')}</td><td>${t ? (t.layer === 'LOCAL_GELAR' ? 'lokal' : 'eksonim VOC') : '—'}</td><td>${esc(h.place_hint || '—')}</td><td>${esc(locText(h.evidence[0]?.locator))}</td></tr>`; }).join('')}</tbody></table>`;
  $('table-host').querySelectorAll('tr[data-id]').forEach((r) => {
    r.addEventListener('click', () => focus(r.dataset.id));
    r.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); focus(r.dataset.id); } });
  });
}

// ---------------- lapisan Jabatan negara (Bendahara per kerajaan) ----------------
function buildOffices() {
  const d = state.data; const host = $('offices-host'); if (!host) return;
  const all = Object.entries(d.offices || {}).flatMap(([polity, list]) => list.map((ent) => ({ ...ent, polity })));
  const sections = OFFICE_CLASSES.map((cls) => {
    const items = all.filter((x) => x.evidence_class === cls.id);
    const byPolity = new Map();
    for (const ent of items) {
      if (!byPolity.has(ent.polity)) byPolity.set(ent.polity, []);
      byPolity.get(ent.polity).push(ent);
    }
    const cards = [...byPolity.entries()].map(([polity, list]) => `
      <article class="office-kingdom-card" data-polity="${esc(polity)}">
        <h4>${esc(polity)}</h4>
        ${list.map((ent) => {
          const locStr = `${ent.file} · baris ${ent.line_start}${ent.line_end !== ent.line_start ? '–' + ent.line_end : ''}`;
          return `<button type="button" class="office-entry" data-office-id="${esc(ent.id)}">
            <div class="office-entry-meta"><span class="office-polity">${esc(ent.polity)}</span><span class="office-id">${esc(ent.id)}</span>${ent.title ? `<span class="office-title">${esc(ent.title)}</span>` : ''}${ent.note_or_comparison ? '<span class="badge office-badge-note">catatan/pembanding</span>' : ''}${officeExtraBadgesHtml(ent)}</div>
            <blockquote class="office-quote">“${esc(ent.quote)}”</blockquote>
            <span class="office-loc">${esc(locStr)}</span>
          </button>`;
        }).join('')}
      </article>`).join('');
    return `<section class="office-group" data-evidence-class="${esc(cls.id)}">
      <div class="office-group-head"><h3>${esc(cls.label)}</h3><span class="office-count">${items.length}</span></div>
      <div class="offices-cards">${cards}</div>
    </section>`;
  }).join('');
  host.innerHTML = `<div id="offices-warning" class="offices-warning" role="note">${esc(OFFICE_WARNING)}</div>
    <div class="offices-scroll"><div class="offices-groups">${sections}</div></div>`;
  host.querySelectorAll('.office-entry').forEach((btn) => btn.addEventListener('click', () => focus(btn.dataset.officeId)));
}

// ---------------- pita waktu per garis gelar ----------------
let RB = null;
function ribbonX(y) { return RB.left + ((y - RB.y0) / (RB.y1 - RB.y0)) * RB.w; }
function buildRibbon() {
  const d = state.data; const host = $('ribbon'); const order = d.groups.map((g) => g.id);
  const lines = [...d.title_lines].sort((a, b) => order.indexOf(a.group) - order.indexOf(b.group) || (a.layer > b.layer ? 1 : -1));
  const looseHolders = d.holders.filter((h) => !h.title_line_id);
  const W = Math.max(host.clientWidth, 700); const rowH = 14; const left = 230;
  RB = { left, w: W - left - 20, y0: d.years.min, y1: d.years.max };
  const topBand = 64;
  const nRows = lines.length + (looseHolders.length ? 1 : 0);
  const H = topBand + nRows * rowH + 8;
  let s = `<svg width="${W}" height="${H}" role="group" aria-label="Pita waktu: penanda linimasa, pembacaan ranji, dan atestasi pemegang per garis gelar">`;
  // Pita latar untuk periode tanpa sumber lokal di korpus yang dibaca (dihitung dari data)
  let gapStart = null;
  for (let y = d.years.min; y <= d.years.max + 1; y++) {
    const empty = y <= d.years.max && !yearHasLocalSource(y);
    if (empty && gapStart === null) gapStart = y;
    else if (!empty && gapStart !== null) {
      const gx0 = ribbonX(gapStart - 0.5); const gx1 = ribbonX(y - 0.5);
      s += `<rect class="rb-nosource" x="${gx0}" y="14" width="${Math.max(1, gx1 - gx0)}" height="${H - 18}" data-from="${gapStart}" data-to="${y - 1}"><title>${gapStart === y - 1 ? gapStart : `${gapStart}–${y - 1}`}: Periode tanpa sumber lokal di korpus yang dibaca (bukan bukti ketiadaan peristiwa)</title></rect>`;
      gapStart = null;
    }
  }
  const tickStep = RB.w / ((RB.y1 - RB.y0) / 5) < 34 ? 10 : 5;
  for (let y = d.years.min; y <= d.years.max; y += 5) {
    const x = ribbonX(y);
    const showLbl = (y - d.years.min) % tickStep === 0 || y === d.years.max;
    s += `<line x1="${x}" x2="${x}" y1="14" y2="${H - 4}" stroke="${css('--line')}"/>`;
    if (showLbl) s += `<text x="${Math.min(x - 10, W - 26)}" y="10">${y}</text>`;
  }
  if ((d.years.max - d.years.min) % 5 !== 0) {
    const x = ribbonX(d.years.max);
    s += `<line x1="${x}" x2="${x}" y1="14" y2="${H - 4}" stroke="${css('--line')}"/><text x="${Math.min(x - 10, W - 26)}" y="10">${d.years.max}</text>`;
  }
  const tlY = 23;
  s += `<text class="rb-row-lbl" x="4" y="${tlY + 3}">Linimasa (event)</text>`;
  for (let y = d.years.min; y <= d.years.max; y++) {
    const evs = d.timeline?.[String(y)];
    if (!evs?.length) continue;
    const tx = ribbonX(y);
    s += `<g class="tl-marker" tabindex="0" role="button" data-year="${y}" aria-label="Linimasa tahun ${y} (${evs.length} peristiwa)"><polygon points="${tx},${tlY - 5} ${tx + 5},${tlY} ${tx},${tlY + 5} ${tx - 5},${tlY}"/><title>Linimasa ${y} (${evs.length} peristiwa) — ${esc(TIMELINE_BASIS_TEXT)}</title></g>`;
  }
  const rmY = 39;
  s += `<text class="rb-row-lbl" x="4" y="${rmY + 3}">Pembacaan ranji</text>`;
  let lastRmLabelX = -999;
  for (let y = d.years.min; y <= d.years.max; y++) {
    const items = d.rmByYear?.get(y);
    if (!items?.length) continue;
    const tx = ribbonX(y);
    const hasPat = items.some((m) => m.pattern_group === 'POLA_LINTAS_DUA_TEMPAT');
    const onlyEd = items.every((m) => m.status === 'CATATAN_EDITOR');
    const cls = `rm-marker${hasPat ? ' has-pattern' : ''}${onlyEd ? ' only-editor' : ''}`;
    const patHint = hasPat ? ' · memuat gejala lintas dua tempat (gejala, belum uji)' : '';
    const showNum = items.length > 1 && (tx - lastRmLabelX >= 18);
    if (showNum) lastRmLabelX = tx;
    s += `<g class="${cls}" tabindex="0" role="button" data-year="${y}" data-count="${items.length}" aria-label="Pembacaan ranji tahun ${y} (${items.length} penanda${patHint})">${hasPat ? `<circle class="rm-pat-ring" cx="${tx}" cy="${rmY}" r="7.5"/>` : ''}<polygon class="rm-tri" points="${tx},${rmY - 5} ${tx + 5},${rmY + 4} ${tx - 5},${rmY + 4}"/>${showNum ? `<text class="rm-count" x="${tx}" y="${rmY + 13}" text-anchor="middle">${items.length}</text>` : ''}<title>Pembacaan ranji ${y} (${items.length} penanda${patHint}) — ${esc(READING_BASIS_TEXT)}</title></g>`;
  }
  s += `<line x1="0" x2="${W}" y1="57" y2="57" stroke="${css('--line')}"/>`;
  lines.forEach((t, i) => {
    const yy = topBand + i * rowH + 6; const color = t.layer === 'LOCAL_GELAR' ? css('--local') : css('--l1');
    s += `<text x="4" y="${yy + 4}">${esc(t.label.length > 34 ? t.label.slice(0, 33) + '…' : t.label)}</text>`;
    for (const h of d.holders.filter((h) => h.title_line_id === t.id)) {
      const x0 = ribbonX(h.period[0]); const x1 = ribbonX(h.period[1]);
      if (x1 > x0) s += `<line x1="${x0}" x2="${x1}" y1="${yy}" y2="${yy}" stroke="${color}" stroke-width="3" opacity=".5"/>`;
      s += `<circle class="dot" tabindex="0" role="button" data-id="${esc(h.id)}" cx="${(x0 + x1) / 2}" cy="${yy}" r="4" fill="${color}" aria-label="${esc(h.label)}, ${periodText(h.period)}"><title>${esc(h.label)} (${periodText(h.period)})</title></circle>`;
    }
  });
  if (looseHolders.length) {
    const yy = topBand + lines.length * rowH + 6; const color = css('--local');
    s += `<text x="4" y="${yy + 4}">Nama tanpa garis gelar (${looseHolders.length})</text>`;
    for (const h of looseHolders) {
      const x0 = ribbonX(h.period[0]); const x1 = ribbonX(h.period[1]);
      if (x1 > x0) s += `<line x1="${x0}" x2="${x1}" y1="${yy}" y2="${yy}" stroke="${color}" stroke-width="3" opacity=".4"/>`;
      s += `<circle class="dot" tabindex="0" role="button" data-id="${esc(h.id)}" cx="${(x0 + x1) / 2}" cy="${yy}" r="3.5" fill="${color}" opacity=".85" aria-label="${esc(h.label)}, ${periodText(h.period)}"><title>${esc(h.label)} (${periodText(h.period)})</title></circle>`;
    }
  }
  const initX = state.year != null ? ribbonX(state.year) : 0;
  s += `<line class="yearline" x1="${initX}" x2="${initX}" y1="14" y2="${H - 4}" stroke="${css('--focus')}" stroke-width="2"/></svg>`;
  host.innerHTML = s;
  host.querySelectorAll('.dot').forEach((c) => {
    c.addEventListener('click', () => focus(c.dataset.id));
    c.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); focus(c.dataset.id); } });
  });
  host.querySelectorAll('.tl-marker').forEach((m) => {
    const open = () => { const yr = Number(m.dataset.year); setYear(yr, false); openRightPanel(null, renderTimelineYear(yr), true); };
    m.addEventListener('click', open);
    m.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); open(); } });
  });
  host.querySelectorAll('.rm-marker').forEach((m) => {
    const open = () => { const yr = Number(m.dataset.year); setYear(yr, false); openRightPanel(null, renderReadingYear(yr), true); };
    m.addEventListener('click', open);
    m.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); open(); } });
  });
}

function initQuickFocusBar() {
  const bar = $('quick-focus-bar');
  if (!bar) return;
  const btns = Array.from(bar.querySelectorAll('[data-qf-place]'));
  btns.forEach((btn) => {
    btn.addEventListener('click', () => {
      btns.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const pid = btn.dataset.qfPlace || 'ALL';
      if (pid === 'ALL') {
        state.place = null;
        state.focus = null;
        if (state.mode === 'geni' && geniView) { geniView.selectPlace('KIN_ONLY'); return; }
        if (state.mode === 'cluster' && mapView) { mapView.fitAll(); return; }
        if (state.mode === 'cluster' && mathCluster) { focusRegion('ALL'); return; }
        if (state.mode === 'cluster') focusZone('ALL');
        else setMode('title', true);
        return;
      }
      if (state.mode === 'geni' && geniView) {
        if (pid === 'ZONE:PASISIA_UTARA') { geniView.selectPlace('PLACE:PRIAMAN'); return; }
        if (pid === 'ZONE:DAREK') { geniView.selectPlace('PLACE:PAGARUYUNG'); return; }
        const pl = state.data?.places?.find((x) => x.id === pid || x.graf_v2_place_id === pid);
        if (pl) { geniView.selectPlace(pl.id); focus(pl.id, true); }
        return;
      }
      if (state.mode !== 'cluster') setMode('cluster', false);
      const regMap = {
        'PLACE:PADANG': 'PADANG_PAUH',
        'PLACE:SILLIDA': 'SALIDO_PAINAN',
        'PLACE:PAINAN': 'SALIDO_PAINAN',
        'PLACE:INDRAPURA': 'INDRAPURA_SELATAN',
        'ZONE:PASISIA_UTARA': 'PARIAMAN_TIKU',
        'ZONE:DAREK': 'DAREK_INTI',
        'PLACE:SIAK_KUANTAN': 'RANTAU_TIMUR',
      };
      if (mapView && regMap[pid]) {
        const reg = mapView.regionById.get(regMap[pid]);
        if (reg) {
          mapView.focusRegion(reg.id);
          openMapRanjiPopover(reg.id);
          openRightPanel(null, renderRegionPanel(reg), true);
          wirePanelLinks();
          $('btn-open-region-tree')?.addEventListener('click', () => { closeMapRanjiPopover(); setMode('geni', true); geniView?.selectRegion(reg.id); });
          $('btn-reset-region')?.addEventListener('click', () => { closeMapRanjiPopover(); mapView?.fitAll(); });
          $('panel-body').querySelectorAll('[data-open-bridge]').forEach((b) => b.addEventListener('click', () => focusBridge(b.dataset.openBridge)));
          return;
        }
      }
      if (mathCluster && regMap[pid]) { focusRegion(regMap[pid], true); return; }
      if (pid.startsWith('ZONE:')) {
        state.focus = null;
        focusZone(pid.slice(5));
        return;
      }
      const pl = state.data?.places?.find((x) => x.id === pid || x.graf_v2_place_id === pid);
      if (pl) focus(pl.id, true);
    });
  });
}

main()
  .then(() => initQuickFocusBar())
  .catch((err) => { console.error(err); $('panel-body').innerHTML = `<p class="warn">Gagal memuat data: ${esc(err.message)}</p>`; });
