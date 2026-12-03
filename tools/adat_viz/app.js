// Prototipe pohon adat 3D (three.js). Data: data/viz_data.json (dibangun oleh export_viz.py).
// Prinsip tampilan: waktu = sumbu vertikal; garis gelar = kolom; pemegang = atestasi pada satu waktu (selalu belum
// terselesaikan); tautan "mungkin sama" dan alias bukan identitas.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const REL_COLOR = { PARENT_CHILD: '--pc', SIBLING: '--sib', MARRIAGE_ALLIANCE: '--mar', SUCCESSION_WITHIN_KIN: '--suc', OTHER: '--oth', UNCLE_NEPHEW: '--oth' };
const REL_LABEL = { PARENT_CHILD: 'orang tua–anak', SIBLING: 'saudara', MARRIAGE_ALLIANCE: 'aliansi pernikahan', SUCCESSION_WITHIN_KIN: 'suksesi dalam kerabat', OTHER: 'lain', UNCLE_NEPHEW: 'paman–kemenakan' };
const KIND_LABEL = { TITLED_AT_TIME: 'pemegang gelar pada satu waktu', NAMED_UNBOUND: 'nama tanpa garis gelar', UNNAMED_RELATIVE: 'kerabat tak bernama', COLLECTIVE_SPEAKER: 'pembicara kolektif', UNNAMED_SPEAKER: 'penulis tak bernama' };
const EDGE_LABEL = { KIN: 'Sisi kerabat', ALIAS: 'Alias (satu pemegang pada satu waktu)', CANDIDATE_SAME_HOLDER: 'Mungkin pemegang yang sama (kandidat)', EXONYM_OF: 'Eksonim dari', EXONYM_CANDIDATE: 'Kandidat padanan eksonim' };

const state = { data: null, year: null, focus: null, view: '3d', webgl: false, layers: new Set(['LOCAL_GELAR', 'L1_VOC_EXONYM']),
  edgeTypes: new Set(['KIN', 'ALIAS', 'CANDIDATE_SAME_HOLDER', 'EXONYM']) };
let renderer, labelRenderer, scene, camera, controls, raycaster, pointer;
const nodeObj = new Map(); const edgeObj = []; const colObj = new Map(); let yearPlane;
const pickables = [];

const locText = (l) => l ? `${l.corpus || ''} ${l.volume}${l.letter_id ? ' · ' + l.letter_id : ''} · baris ${l.line_start}${l.line_end && l.line_end !== l.line_start ? '–' + l.line_end : ''}` : '';
const periodText = (p) => (p[0] === p[1] ? `${p[0]}` : `${p[0]}–${p[1]}`);

async function main() {
  const res = await fetch('data/viz_data.json');
  const data = await res.json();
  state.data = data;
  data.hById = new Map(data.holders.map((h) => [h.id, h]));
  data.tById = new Map(data.title_lines.map((t) => [t.id, t]));
  $('notice').textContent = data.notice;
  const kin = data.edges.filter((e) => e.type === 'KIN').length;
  $('stats').textContent = `${data.title_lines.length} garis gelar · ${data.holders.length} pemegang · ${kin} sisi kerabat · atestasi ${data.years.attested_min}–${data.years.attested_max}`;
  const yr = $('year'); yr.min = data.years.min; yr.max = data.years.max;
  const params = new URLSearchParams(location.search);
  state.webgl = hasWebGL();
  if (state.webgl) buildScene(); else { setView('table'); $('btn-view').disabled = true; $('btn-view').textContent = 'WebGL tidak tersedia: tampilan tabel'; }
  buildTable(); buildRibbon(); wireUi();
  setYear(params.has('tahun') ? +params.get('tahun') : data.years.attested_min, false);
  if (params.get('fokus')) focus(params.get('fokus'), false);
  if (params.get('tampilan') === 'tabel') setView('table');
  window.adatViz = { state, focus, setYear, setView, ready: true };
  document.body.dataset.ready = '1';
}

function hasWebGL() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; }
}

// ---------------- adegan 3D ----------------
function holderLayer(h) {
  if (h.title_line_id) return state.data.tById.get(h.title_line_id).layer;
  return 'LOCAL_GELAR';
}

function buildScene() {
  const host = $('canvas-host'); const d = state.data;
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(host.clientWidth, host.clientHeight);
  host.appendChild(renderer.domElement);
  labelRenderer = new CSS2DRenderer(); labelRenderer.setSize(host.clientWidth, host.clientHeight);
  Object.assign(labelRenderer.domElement.style, { position: 'absolute', inset: '0', pointerEvents: 'none' });
  host.appendChild(labelRenderer.domElement);
  scene = new THREE.Scene(); scene.background = new THREE.Color(css('--bg'));
  camera = new THREE.PerspectiveCamera(45, host.clientWidth / host.clientHeight, 0.1, 2000);
  controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  scene.add(new THREE.AmbientLight(0xffffff, 0.8)); const dl = new THREE.DirectionalLight(0xffffff, 0.8); dl.position.set(20, 60, 40); scene.add(dl);
  raycaster = new THREE.Raycaster(); raycaster.params.Line.threshold = 0.25; pointer = new THREE.Vector2();
  const xs = d.holders.map((h) => h.x); const xmin = Math.min(...xs) - 3; const xmax = Math.max(...xs) + 3;
  const ymax = d.years.max - d.years.min;

  // sumbu tahun dan garis bantu
  const grid = new THREE.Group();
  for (let y = d.years.min; y <= d.years.max; y += 5) {
    const yy = y - d.years.min;
    const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(xmin, yy, 2), new THREE.Vector3(xmax, yy, 2)]);
    grid.add(new THREE.Line(g, new THREE.LineBasicMaterial({ color: css('--line'), transparent: true, opacity: 0.6 })));
    grid.add(label(String(y), 'year', new THREE.Vector3(xmin - 1.5, yy, 2)));
  }
  scene.add(grid);
  // kelompok dan bidang lapisan
  for (const g of d.groups) scene.add(label(g.label, 'group', new THREE.Vector3((g.x_start + g.x_end) / 2, -2.5, 3)));
  const ytop = d.years.attested_max - d.years.min + 4;
  scene.add(label('Bidang eksonim VOC (L1)', 'l1', new THREE.Vector3(xmin + 2, ytop, d.layout.z_exonym)));
  scene.add(label('Bidang gelar lokal', '', new THREE.Vector3(xmin + 2, ytop, d.layout.z_local)));
  // bidang tahun aktif
  yearPlane = new THREE.Mesh(new THREE.PlaneGeometry(xmax - xmin, 14), new THREE.MeshBasicMaterial({ color: css('--focus'), transparent: true, opacity: 0.12, side: THREE.DoubleSide, depthWrite: false }));
  yearPlane.rotation.x = -Math.PI / 2; yearPlane.position.set((xmin + xmax) / 2, 0, (d.layout.z_local + d.layout.z_exonym) / 2); scene.add(yearPlane);

  // kolom garis gelar: rentang atestasi
  for (const t of d.title_lines) {
    const hs = d.holders.filter((h) => h.title_line_id === t.id);
    if (!hs.length) continue;
    const y0 = Math.min(...hs.map((h) => h.period[0] - d.years.min)) - 0.5; const y1 = Math.max(...hs.map((h) => h.period[1] - d.years.min)) + 0.5;
    const color = t.layer === 'LOCAL_GELAR' ? css('--local') : css('--l1');
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, y1 - y0, 8), new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.55 }));
    col.position.set(t.x, (y0 + y1) / 2, t.z); col.userData = { kind: 'title', id: t.id }; scene.add(col); pickables.push(col);
    const lab = label(t.label, t.layer === 'LOCAL_GELAR' ? '' : 'l1', new THREE.Vector3(t.x, y0 - 0.8, t.z));
    scene.add(lab); colObj.set(t.id, { mesh: col, label: lab, layer: t.layer, top: y1, bottom: y0 });
  }
  // pemegang
  for (const h of d.holders) {
    const layer = holderLayer(h); const color = layer === 'LOCAL_GELAR' ? css('--local') : css('--l1');
    let geo = h.kind === 'TITLED_AT_TIME' ? new THREE.SphereGeometry(0.42, 20, 14) : h.kind === 'NAMED_UNBOUND' ? new THREE.OctahedronGeometry(0.42) : new THREE.BoxGeometry(0.5, 0.5, 0.5);
    // berongga: isi tembus pandang + garis tepi = identitas belum terselesaikan
    const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.35 }));
    mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({ color })));
    mesh.position.set(h.x, h.y, h.z); mesh.userData = { kind: 'holder', id: h.id }; scene.add(mesh); pickables.push(mesh);
    if (h.period[1] > h.period[0]) {
      const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, h.period[1] - h.period[0], 6), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.4 }));
      bar.position.set(h.x, h.y, h.z); scene.add(bar); mesh.userData.bar = bar;
    }
    nodeObj.set(h.id, { mesh, layer });
  }
  // sisi
  const posOf = (id) => {
    const h = d.hById.get(id); if (h) return new THREE.Vector3(h.x, h.y, h.z);
    const c = colObj.get(id); const t = d.tById.get(id); return new THREE.Vector3(t.x, c ? (c.top + c.bottom) / 2 : 0, t.z);
  };
  for (const e of d.edges) {
    const a = posOf(e.from); let b = posOf(e.to);
    if (e.type === 'ALIAS') { const t = d.tById.get(e.to); b = new THREE.Vector3(t.x, a.y, t.z); }
    const mid = a.clone().add(b).multiplyScalar(0.5); mid.z += e.type === 'KIN' ? 2.2 : 1.0;
    const pts = new THREE.QuadraticBezierCurve3(a, mid, b).getPoints(24);
    const geo = new THREE.BufferGeometry().setFromPoints(pts);
    let mat;
    if (e.type === 'KIN') {
      const color = css(REL_COLOR[e.relation_type] || '--oth'); const op = { HIGH: 1, MEDIUM: 0.75, LOW: 0.45 }[e.confidence] ?? 0.6;
      mat = e.confidence === 'LOW' ? new THREE.LineDashedMaterial({ color, dashSize: 0.4, gapSize: 0.25, transparent: true, opacity: op })
        : new THREE.LineBasicMaterial({ color, transparent: true, opacity: op });
    } else if (e.type === 'CANDIDATE_SAME_HOLDER') {
      mat = new THREE.LineDashedMaterial({ color: css('--muted'), dashSize: 0.08, gapSize: 0.2, transparent: true, opacity: 0.9 });
    } else {
      mat = new THREE.LineDashedMaterial({ color: css('--l1'), dashSize: 0.35, gapSize: 0.25, transparent: true, opacity: 0.8 });
    }
    const line = new THREE.Line(geo, mat); line.computeLineDistances(); line.userData = { kind: 'edge', id: e.id };
    scene.add(line); pickables.push(line); edgeObj.push({ line, e });
  }
  // kamera awal
  state.home = { target: new THREE.Vector3((xmin + xmax) / 2, (d.years.attested_min + d.years.attested_max) / 2 - d.years.min, -3),
    pos: new THREE.Vector3((xmin + xmax) / 2 + 10, ymax * 0.55, 58) };
  resetCamera();
  addEventListener('resize', onResize);
  renderer.domElement.addEventListener('pointermove', onMove);
  renderer.domElement.addEventListener('click', onClick);
  renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); labelRenderer.render(scene, camera); });
}

function label(text, cls, pos) {
  const el = document.createElement('div'); el.className = 'label ' + cls; el.textContent = text;
  const o = new CSS2DObject(el); o.position.copy(pos); return o;
}
function resetCamera() { if (!camera) return; camera.position.copy(state.home.pos); controls.target.copy(state.home.target); controls.update(); }
function onResize() {
  const host = $('canvas-host'); camera.aspect = host.clientWidth / host.clientHeight; camera.updateProjectionMatrix();
  renderer.setSize(host.clientWidth, host.clientHeight); labelRenderer.setSize(host.clientWidth, host.clientHeight);
}
function pick(ev) {
  const r = renderer.domElement.getBoundingClientRect();
  pointer.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObjects(pickables.filter((o) => o.visible), false).find((i) => i.object.userData.id);
  return hit ? hit.object.userData : null;
}
function onMove(ev) {
  const u = pick(ev); const tip = $('hover');
  if (!u) { tip.hidden = true; renderer.domElement.style.cursor = ''; return; }
  renderer.domElement.style.cursor = 'pointer';
  const d = state.data; const r = $('canvas-host').getBoundingClientRect();
  tip.textContent = u.kind === 'holder' ? `${d.hById.get(u.id).label} (${periodText(d.hById.get(u.id).period)})`
    : u.kind === 'title' ? d.tById.get(u.id).label : (EDGE_LABEL[d.edges.find((e) => e.id === u.id).type] || u.id);
  tip.style.left = ev.clientX - r.left + 12 + 'px'; tip.style.top = ev.clientY - r.top + 12 + 'px'; tip.hidden = false;
}
function onClick(ev) { const u = pick(ev); if (u) focus(u.id); }

// ---------------- panel bukti ----------------
function evidenceHtml(list) {
  return (list || []).map((e) => `<blockquote lang="nl">“${esc(e.quote)}”<span class="loc">${esc(locText(e.locator))}</span></blockquote>`).join('');
}
function renderHolder(h) {
  const d = state.data; const t = h.title_line_id ? d.tById.get(h.title_line_id) : null;
  const rel = d.edges.filter((e) => e.from === h.id || e.to === h.id);
  return `<h2 id="panel-title">${esc(h.label)}</h2>
    <dl class="kv"><dt>Jenis</dt><dd>${esc(KIND_LABEL[h.kind] || h.kind)}</dd>
    <dt>Garis gelar</dt><dd>${t ? `<a href="#" data-focus="${esc(t.id)}">${esc(t.label)}</a> (${t.layer === 'LOCAL_GELAR' ? 'gelar lokal' : 'eksonim VOC'})` : '—'}</dd>
    <dt>Periode</dt><dd>${periodText(h.period)}</dd><dt>Tempat</dt><dd>${esc(h.place_hint || '—')}</dd>
    <dt>Identitas</dt><dd>belum terselesaikan</dd></dl>
    ${h.note ? `<p class="muted">${esc(h.note)}</p>` : ''}
    <h3>Kutipan sumber</h3>${evidenceHtml(h.evidence) || '<p class="muted">Tidak ada kutipan pada pemegang ini; lihat sisinya.</p>'}
    ${rel.length ? `<h3>Tautan</h3><ul>${rel.map((e) => `<li><a href="#" data-focus="${esc(e.id)}">${esc(EDGE_LABEL[e.type])}${e.relation_type ? ': ' + esc(REL_LABEL[e.relation_type]) : ''}</a> ↔ ${esc(otherName(e, h.id))}</li>`).join('')}</ul>` : ''}`;
}
function otherName(e, id) { const d = state.data; const o = e.from === id ? e.to : e.from; return (d.hById.get(o) || d.tById.get(o) || {}).label || o; }
function renderTitle(t) {
  const d = state.data; const hs = d.holders.filter((h) => h.title_line_id === t.id).sort((a, b) => a.period[0] - b.period[0]);
  return `<h2 id="panel-title">${esc(t.label)}</h2>
    <dl class="kv"><dt>Lapisan</dt><dd>${t.layer === 'LOCAL_GELAR' ? 'gelar lokal' : 'eksonim VOC (L1)'}</dd>
    <dt>Model pemegang</dt><dd>${t.holder_model === 'UNKNOWN_SUCCESSIVE_HOLDERS' ? 'pemegang berurutan tidak diketahui' : esc(t.holder_model)}</dd>
    <dt>Bentuk sumber</dt><dd lang="nl">${t.source_forms.map(esc).join(', ')}</dd>
    ${t.exonym_of ? `<dt>Eksonim dari</dt><dd>${esc(d.tById.get(t.exonym_of)?.label)}</dd>` : ''}
    ${t.exonym_candidate_of?.length ? `<dt>Kandidat padanan</dt><dd>${t.exonym_candidate_of.map((c) => esc(d.tById.get(c)?.label || c)).join(', ')} (dugaan)</dd>` : ''}</dl>
    <p class="warn">Garis gelar bukan orang.</p>${t.note ? `<p class="muted">${esc(t.note)}</p>` : ''}
    <h3>Pemegang (${hs.length})</h3><ul>${hs.map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${periodText(h.period)} · ${esc(h.label)}</a></li>`).join('')}</ul>`;
}
function renderEdge(e) {
  const d = state.data; const a = d.hById.get(e.from) || d.tById.get(e.from); const b = d.hById.get(e.to) || d.tById.get(e.to);
  let body = `<h2 id="panel-title">${esc(EDGE_LABEL[e.type])}</h2><dl class="kv">
    <dt>Dari</dt><dd><a href="#" data-focus="${esc(e.from)}">${esc(a?.label)}</a></dd><dt>Ke</dt><dd><a href="#" data-focus="${esc(e.to)}">${esc(b?.label)}</a></dd>`;
  if (e.type === 'KIN') body += `<dt>Hubungan</dt><dd>${esc(REL_LABEL[e.relation_type])}</dd><dt>Istilah sumber</dt><dd lang="nl">${esc(e.kin_term)}</dd><dt>Kepercayaan</dt><dd>${esc(e.confidence)}</dd></dl>
    ${e.caveat ? `<p class="warn">${esc(e.caveat)}</p>` : ''}<h3>Kutipan sumber</h3>${evidenceHtml([{ quote: e.quote, locator: e.locator }])}`;
  else if (e.type === 'ALIAS') body += `<dt>Bentuk</dt><dd lang="nl">${e.alias_forms.map(esc).join(' = ')}</dd></dl><p class="warn">Alias menautkan satu pemegang pada satu waktu, bukan seluruh garis gelar.</p>${e.note ? `<p class="muted">${esc(e.note)}</p>` : ''}${evidenceHtml(e.evidence)}`;
  else if (e.type === 'CANDIDATE_SAME_HOLDER') body += `<dt>Status</dt><dd>kandidat</dd></dl><p class="warn">Bukan pernyataan identitas.</p><p class="muted">${esc(e.basis)}</p>`;
  else body += `</dl><p class="muted">${e.type === 'EXONYM_CANDIDATE' ? 'Padanan eksonim yang diduga; belum ditetapkan peneliti.' : 'Eksonim VOC untuk garis lokal.'}</p>`;
  return body;
}
function focus(id, push = true) {
  const d = state.data; const h = d.hById.get(id); const t = d.tById.get(id); const e = d.edges.find((x) => x.id === id);
  if (!h && !t && !e) return;
  state.focus = id;
  $('panel-body').innerHTML = h ? renderHolder(h) : t ? renderTitle(t) : renderEdge(e);
  $('panel-body').querySelectorAll('[data-focus]').forEach((a) => a.addEventListener('click', (ev) => { ev.preventDefault(); focus(a.dataset.focus); }));
  highlight();
  if (h && camera) { controls.target.set(h.x, h.y, h.z); controls.update(); }
  if (h) setYear(h.period[0], false);
  if (push) syncUrl();
}

// ---------------- waktu, penyaring, tampilan ----------------
function setYear(y, push = true) {
  const d = state.data; y = Math.max(d.years.min, Math.min(d.years.max, Math.round(y)));
  state.year = y; $('year').value = y; $('year-out').textContent = y;
  const n = d.holders.filter((h) => h.period[0] <= y && y <= h.period[1]).length;
  $('year-count').textContent = n ? `${n} pemegang diatestasikan pada ${y}` : `tidak ada atestasi pada ${y}`;
  if (yearPlane) yearPlane.position.y = y - d.years.min;
  document.querySelectorAll('#ribbon .yearline').forEach((l) => { const x = ribbonX(y); l.setAttribute('x1', x); l.setAttribute('x2', x); });
  highlight(); if (push) syncUrl();
}
function highlight() {
  const d = state.data; const y = state.year;
  for (const [id, o] of nodeObj) {
    const h = d.hById.get(id); const active = h.period[0] <= y && y <= h.period[1];
    const vis = state.layers.has(o.layer);
    o.mesh.visible = vis; if (o.mesh.userData.bar) o.mesh.userData.bar.visible = vis;
    o.mesh.material.opacity = id === state.focus ? 0.95 : active ? 0.7 : 0.3;
    o.mesh.scale.setScalar(id === state.focus ? 1.6 : active ? 1.2 : 1);
  }
  for (const [, c] of colObj) { const vis = state.layers.has(c.layer); c.mesh.visible = vis; c.label.visible = vis; }
  for (const { line, e } of edgeObj) {
    const group = e.type.startsWith('EXONYM') ? 'EXONYM' : e.type;
    const endVis = [e.from, e.to].every((id) => (nodeObj.get(id)?.mesh.visible ?? colObj.get(id)?.mesh.visible ?? true));
    line.visible = state.edgeTypes.has(group) && endVis;
  }
  document.querySelectorAll('#ribbon .dot').forEach((c) => c.setAttribute('r', c.dataset.id === state.focus ? 6 : 4));
  document.querySelectorAll('#table-host tr[data-id]').forEach((r) => r.setAttribute('aria-selected', String(r.dataset.id === state.focus)));
}
function syncUrl() {
  const p = new URLSearchParams(); p.set('tahun', state.year); if (state.focus) p.set('fokus', state.focus); if (state.view === 'table') p.set('tampilan', 'tabel');
  history.replaceState(null, '', '?' + p.toString());
}
function setView(v) {
  state.view = v; const table = v === 'table';
  $('table-host').hidden = !table; $('canvas-host').hidden = table;
  $('btn-view').setAttribute('aria-pressed', String(table)); $('btn-view').textContent = table ? 'Tampilan 3D' : 'Tampilan tabel';
  if (!state.webgl) $('btn-view').textContent = 'WebGL tidak tersedia: tampilan tabel';
  syncUrl();
}
function wireUi() {
  $('year').addEventListener('input', (ev) => setYear(+ev.target.value));
  $('btn-reset').addEventListener('click', resetCamera);
  $('btn-view').addEventListener('click', () => setView(state.view === 'table' ? '3d' : 'table'));
  document.querySelectorAll('[data-layer]').forEach((c) => c.addEventListener('change', () => { c.checked ? state.layers.add(c.dataset.layer) : state.layers.delete(c.dataset.layer); highlight(); }));
  document.querySelectorAll('[data-edge]').forEach((c) => c.addEventListener('change', () => { c.checked ? state.edgeTypes.add(c.dataset.edge) : state.edgeTypes.delete(c.dataset.edge); highlight(); }));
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

// ---------------- pita waktu per garis gelar ----------------
let RB = null;
function ribbonX(y) { return RB.left + ((y - RB.y0) / (RB.y1 - RB.y0)) * RB.w; }
function buildRibbon() {
  const d = state.data; const host = $('ribbon');
  const order = d.groups.map((g) => g.id);
  const lines = [...d.title_lines].sort((a, b) => order.indexOf(a.group) - order.indexOf(b.group) || (a.layer > b.layer ? 1 : -1));
  const W = Math.max(host.clientWidth, 700); const rowH = 14; const left = 230;
  RB = { left, w: W - left - 20, y0: d.years.min, y1: d.years.max };
  const H = lines.length * rowH + 22;
  let s = `<svg width="${W}" height="${H}" role="group" aria-label="Pita waktu: atestasi pemegang per garis gelar">`;
  for (let y = d.years.min; y <= d.years.max; y += 5) s += `<line x1="${ribbonX(y)}" x2="${ribbonX(y)}" y1="0" y2="${H - 14}" stroke="${css('--line')}"/><text x="${ribbonX(y) - 10}" y="${H - 2}">${y}</text>`;
  lines.forEach((t, i) => {
    const yy = i * rowH + 10; const color = t.layer === 'LOCAL_GELAR' ? css('--local') : css('--l1');
    s += `<text x="4" y="${yy + 4}">${esc(t.label.length > 34 ? t.label.slice(0, 33) + '…' : t.label)}</text>`;
    for (const h of d.holders.filter((h) => h.title_line_id === t.id)) {
      const x0 = ribbonX(h.period[0]); const x1 = ribbonX(h.period[1]);
      if (x1 > x0) s += `<line x1="${x0}" x2="${x1}" y1="${yy}" y2="${yy}" stroke="${color}" stroke-width="3" opacity=".5"/>`;
      s += `<circle class="dot" tabindex="0" role="button" data-id="${esc(h.id)}" cx="${(x0 + x1) / 2}" cy="${yy}" r="4" fill="${color}" aria-label="${esc(h.label)}, ${periodText(h.period)}"><title>${esc(h.label)} (${periodText(h.period)})</title></circle>`;
    }
  });
  s += `<line class="yearline" x1="0" x2="0" y1="0" y2="${H - 14}" stroke="${css('--focus')}" stroke-width="2"/></svg>`;
  host.innerHTML = s;
  host.querySelectorAll('.dot').forEach((c) => {
    c.addEventListener('click', () => focus(c.dataset.id));
    c.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); focus(c.dataset.id); } });
  });
}

main().catch((err) => { console.error(err); $('panel-body').innerHTML = `<p class="warn">Gagal memuat data: ${esc(err.message)}</p>`; });
