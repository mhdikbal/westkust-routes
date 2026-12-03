// Prototipe pohon adat 3D (three.js). Data: data/viz_data.json (dibangun oleh export_viz.py).
// Prinsip tampilan: waktu = sumbu tegak; garis gelar = kolom; pemegang = atestasi pada satu waktu (selalu belum
// terselesaikan); tautan "mungkin sama" dan alias bukan identitas; literatur sekunder ditandai terpisah.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const norm = (s) => String(s ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '');
const REL_COLOR = { PARENT_CHILD: '--pc', SIBLING: '--sib', MARRIAGE_ALLIANCE: '--mar', SUCCESSION_WITHIN_KIN: '--suc', OTHER: '--oth', UNCLE_NEPHEW: '--oth' };
const REL_LABEL = { PARENT_CHILD: 'orang tua–anak', SIBLING: 'saudara', MARRIAGE_ALLIANCE: 'aliansi pernikahan', SUCCESSION_WITHIN_KIN: 'suksesi dalam kerabat', OTHER: 'lain', UNCLE_NEPHEW: 'paman–kemenakan' };
const KIND_LABEL = { TITLED_AT_TIME: 'pemegang gelar pada satu waktu', NAMED_UNBOUND: 'nama tanpa garis gelar', UNNAMED_RELATIVE: 'kerabat tak bernama', COLLECTIVE_SPEAKER: 'pembicara kolektif', UNNAMED_SPEAKER: 'penulis tak bernama' };
const EDGE_LABEL = { KIN: 'Sisi kerabat', ALIAS: 'Alias (satu pemegang pada satu waktu)', CANDIDATE_SAME_HOLDER: 'Mungkin pemegang yang sama (kandidat)', EXONYM_OF: 'Eksonim dari', EXONYM_CANDIDATE: 'Kandidat padanan eksonim' };
const REL2P = { SEJALAN: 'sejalan dengan sumber primer', MEMPERLUAS: 'memperluas sumber primer', BERBEDA: 'berbeda dari sumber primer', KONTEKS: 'konteks' };

const state = { data: null, year: null, focus: null, place: null, view: '3d', webgl: false, allNames: false, layers: new Set(['LOCAL_GELAR', 'L1_VOC_EXONYM', 'ATTEST']),
  edgeTypes: new Set(['KIN', 'ALIAS', 'CANDIDATE_SAME_HOLDER', 'EXONYM']) };
let renderer, labelRenderer, scene, camera, controls, raycaster, pointer;
const nodeObj = new Map(); const edgeObj = []; const colObj = new Map(); let yearPlane; let attMesh = null; const attLabels = [];
const pickables = [];

const locText = (l) => l ? `${l.corpus || ''} ${l.volume}${l.letter_id ? ' · ' + l.letter_id : ''} · baris ${l.line_start}${l.line_end && l.line_end !== l.line_start ? '–' + l.line_end : ''}` : '';
const periodText = (p) => (p[0] === p[1] ? `${p[0]}` : `${p[0]}–${p[1]}`);
const nameOf = (id) => { const d = state.data; return (d.hById.get(id) || d.tById.get(id) || d.pById.get(id) || d.plById?.get(id) || {}).label || (d.pById.get(id) || {}).source_form || d.aById?.get(id)?.actor || id; };
const placeLink = (pid) => { const p = state.data.plById.get(pid); return p ? `<a href="#" data-focus="${esc(pid)}">${esc(p.label)}</a>` : '—'; };
const LAYER_LABEL = { L1_VOC_TERM: 'istilah VOC (L1)', LOCAL_FORMULA: 'rumus lokal', UNCLEAR: 'tidak jelas' };

async function main() {
  const data = await (await fetch('data/viz_data.json')).json();
  state.data = data;
  data.hById = new Map(data.holders.map((h) => [h.id, h]));
  data.tById = new Map(data.title_lines.map((t) => [t.id, t]));
  data.pById = new Map((data.place_notes || []).map((p) => [p.id, p]));
  data.plById = new Map((data.places || []).map((p) => [p.id, p]));
  data.cById = new Map((data.secondary?.claims || []).map((c) => [c.claim_id, c]));
  data.attestations = data.attestations || []; data.aById = new Map(data.attestations.map((a) => [a.id, a]));
  const ay = data.attestations.map((a) => a.year); data.span = { min: Math.min(data.years.attested_min, ...ay), max: Math.max(data.years.attested_max, ...ay) };
  const kin = data.edges.filter((e) => e.type === 'KIN').length;
  $('stats').textContent = `${data.title_lines.length} garis gelar · ${data.holders.length} pemegang · ${kin} sisi kerabat · ${data.attestations.length} atestasi nama · ${data.secondary?.claims?.length || 0} klaim sekunder · ${data.span.min}–${data.span.max}`;
  const yr = $('year'); yr.min = data.years.min; yr.max = data.years.max;
  const params = new URLSearchParams(location.search);
  state.webgl = hasWebGL();
  if (state.webgl) buildScene(); else { setView('table'); $('btn-view').disabled = true; $('btn-view').textContent = 'Tabel (WebGL tidak tersedia)'; }
  buildTable(); buildRibbon(); buildTitleNav(); buildPlaceNav(); wireUi();
  setYear(params.has('tahun') ? +params.get('tahun') : 1663, false);
  if (params.get('fokus')) focus(params.get('fokus'), false);
  if (params.get('tampilan') === 'tabel') setView('table');
  let seen = false; try { seen = localStorage.getItem('adatviz-help-seen') === '1'; } catch { /* penyimpanan tidak tersedia */ }
  if (!seen && !params.has('fokus') && !params.has('tanpabantuan')) showHelp(true);
  window.adatViz = { state, focus, setYear, setView, preset, ready: true };
  document.body.dataset.ready = '1';
}

function hasWebGL() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; }
}
function holderLayer(h) { return h.title_line_id ? state.data.tById.get(h.title_line_id).layer : 'LOCAL_GELAR'; }

// ---------------- adegan 3D ----------------
function buildScene() {
  const host = $('canvas-host'); const d = state.data;
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(host.clientWidth, host.clientHeight);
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
  state.bounds = { xmin, xmax };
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
    const lab = label(t.label, t.layer === 'LOCAL_GELAR' ? '' : 'l1', new THREE.Vector3(t.x, y0 - 0.8, t.z)); scene.add(lab);
    colObj.set(t.id, { mesh: col, label: lab, layer: t.layer, top: y1, bottom: y0 });
  }
  for (const h of d.holders) {
    const layer = holderLayer(h); const color = layer === 'LOCAL_GELAR' ? css('--local') : css('--l1');
    const geo = h.kind === 'TITLED_AT_TIME' ? new THREE.SphereGeometry(0.42, 20, 14) : h.kind === 'NAMED_UNBOUND' ? new THREE.OctahedronGeometry(0.42) : new THREE.BoxGeometry(0.5, 0.5, 0.5);
    const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.35 }));
    mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({ color })));
    mesh.position.set(h.x, h.y, h.z); mesh.userData = { kind: 'holder', id: h.id }; scene.add(mesh); pickables.push(mesh);
    if (h.period[1] > h.period[0]) {
      const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, h.period[1] - h.period[0], 6), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.4 }));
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
    const mid = a.clone().add(b).multiplyScalar(0.5); mid.z += e.type === 'KIN' ? 2.2 : 1.0;
    const geo = new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(a, mid, b).getPoints(24));
    let mat;
    if (e.type === 'KIN') {
      const color = css(REL_COLOR[e.relation_type] || '--oth'); const op = { HIGH: 1, MEDIUM: 0.75, LOW: 0.45 }[e.confidence] ?? 0.6;
      mat = e.confidence === 'LOW' ? new THREE.LineDashedMaterial({ color, dashSize: 0.4, gapSize: 0.25, transparent: true, opacity: op }) : new THREE.LineBasicMaterial({ color, transparent: true, opacity: op });
    } else if (e.type === 'CANDIDATE_SAME_HOLDER') mat = new THREE.LineDashedMaterial({ color: css('--muted'), dashSize: 0.08, gapSize: 0.2, transparent: true, opacity: 0.9 });
    else mat = new THREE.LineDashedMaterial({ color: css('--l1'), dashSize: 0.35, gapSize: 0.25, transparent: true, opacity: 0.8 });
    const line = new THREE.Line(geo, mat); line.computeLineDistances(); line.userData = { kind: 'edge', id: e.id };
    scene.add(line); pickables.push(line); edgeObj.push({ line, e });
  }
  preset('depan');
  addEventListener('resize', onResize);
  renderer.domElement.addEventListener('pointermove', onMove);
  renderer.domElement.addEventListener('click', onClick);
  renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); labelRenderer.render(scene, camera); });
}
function attColor(a, active) {
  const base = a.layer === 'L1_VOC_TERM' ? css('--l1') : a.layer === 'LOCAL_FORMULA' ? css('--local') : css('--oth');
  return active ? base : new THREE.Color(base).lerp(new THREE.Color(css('--bg')), 0.55).getStyle();
}
function label(text, cls, pos) { const el = document.createElement('div'); el.className = 'label ' + cls; el.textContent = text; const o = new CSS2DObject(el); o.position.copy(pos); return o; }
function preset(name) {
  if (!camera) return; const d = state.data; const { xmin, xmax } = state.bounds;
  const cx = (xmin + xmax) / 2; const cy = (d.span.min + d.span.max) / 2 - d.years.min; const cz = (d.layout.z_local + d.layout.z_exonym) / 2;
  const span = xmax - xmin;
  const pos = { depan: [cx, cy + 4, span * 0.95 + 12], samping: [xmax + span * 0.75, cy + 6, cz + 6], miring: [cx + span * 0.55, cy + span * 0.45, span * 0.75] }[name] || [cx, cy, 60];
  camera.position.set(...pos); controls.target.set(cx, cy, cz); controls.update();
  document.querySelectorAll('[data-preset]').forEach((b) => b.classList.toggle('active', b.dataset.preset === name));
}
function zoom(f) { if (!camera) return; const v = camera.position.clone().sub(controls.target).multiplyScalar(f); camera.position.copy(controls.target.clone().add(v)); controls.update(); }
function onResize() {
  const host = $('canvas-host'); if (!camera || !host.clientWidth) return;
  camera.aspect = host.clientWidth / host.clientHeight; camera.updateProjectionMatrix();
  renderer.setSize(host.clientWidth, host.clientHeight); labelRenderer.setSize(host.clientWidth, host.clientHeight);
}
function pick(ev) {
  const r = renderer.domElement.getBoundingClientRect();
  pointer.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObjects(pickables.filter((o) => o.visible), false).find((i) => i.object.userData.id || i.object.userData.kind === 'attest');
  if (!hit) return null;
  if (hit.object.userData.kind === 'attest') return { kind: 'attest', id: state.data.attestations[hit.instanceId].id };
  return hit.object.userData;
}
function onMove(ev) {
  const u = pick(ev); const tip = $('hover');
  if (!u) { tip.hidden = true; renderer.domElement.style.cursor = ''; return; }
  renderer.domElement.style.cursor = 'pointer'; const d = state.data; const r = $('canvas-host').getBoundingClientRect();
  tip.textContent = u.kind === 'attest' ? `${d.aById.get(u.id).actor} · ${d.aById.get(u.id).year} · ${d.aById.get(u.id).place}` : u.kind === 'holder' ? `${d.hById.get(u.id).label} (${periodText(d.hById.get(u.id).period)})` : u.kind === 'title' ? d.tById.get(u.id).label + ' (garis gelar)' : (EDGE_LABEL[d.edges.find((e) => e.id === u.id).type] || u.id);
  tip.style.left = ev.clientX - r.left + 12 + 'px'; tip.style.top = ev.clientY - r.top + 12 + 'px'; tip.hidden = false;
}
function onClick(ev) { const u = pick(ev); if (u) focus(u.id); }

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
function renderHolder(h) {
  const d = state.data; const t = h.title_line_id ? d.tById.get(h.title_line_id) : null;
  return `<h2>${esc(h.label)}</h2>
    <dl class="kv"><dt>Jenis</dt><dd>${esc(KIND_LABEL[h.kind] || h.kind)}</dd>
    <dt>Garis gelar</dt><dd>${t ? `<a href="#" data-focus="${esc(t.id)}">${esc(t.label)}</a> (${t.layer === 'LOCAL_GELAR' ? 'gelar lokal' : 'eksonim VOC'})` : '—'}</dd>
    <dt>Periode</dt><dd>${periodText(h.period)}</dd><dt>Tempat</dt><dd>${placeLink(h.place_id)}${h.place_hint ? ' <span class="muted">(' + esc(h.place_hint) + ')</span>' : ''}</dd><dt>Identitas</dt><dd>belum terselesaikan</dd></dl>
    ${t?.researcher_gloss ? `<p class="gloss"><b>Glosa peneliti:</b> ${esc(t.researcher_gloss.gloss)}</p>` : ''}
    ${h.note ? `<p class="muted">${esc(h.note)}</p>` : ''}
    <h3>Kutipan sumber primer</h3>${evidenceHtml(h.evidence) || '<p class="muted">Tidak ada kutipan pada pemegang ini; lihat sisinya.</p>'}
    ${secondaryHtml(h.id)}${linkList(d.edges.filter((e) => e.from === h.id || e.to === h.id), h.id)}`;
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
    ${t.researcher_gloss ? `<p class="gloss"><b>Glosa peneliti:</b> ${esc(t.researcher_gloss.gloss)}${t.researcher_gloss.secondary_support ? `<br><span class="muted">${esc(t.researcher_gloss.secondary_support)}</span>` : ''}</p>` : ''}
    ${t.note ? `<p class="muted">${esc(t.note)}</p>` : ''}
    <h3>Pemegang (${hs.length})</h3><ul>${hs.map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${periodText(h.period)} · ${esc(h.label)}</a></li>`).join('')}</ul>
    ${secondaryHtml(t.id)}`;
}
function renderEdge(e) {
  let body = `<h2>${esc(EDGE_LABEL[e.type])}</h2><dl class="kv">
    <dt>Dari</dt><dd><a href="#" data-focus="${esc(e.from)}">${esc(nameOf(e.from))}</a></dd><dt>Ke</dt><dd><a href="#" data-focus="${esc(e.to)}">${esc(nameOf(e.to))}</a></dd>`;
  if (e.type === 'KIN') body += `<dt>Hubungan</dt><dd>${esc(REL_LABEL[e.relation_type])}</dd><dt>Istilah sumber</dt><dd lang="nl">${esc(e.kin_term)}</dd><dt>Kepercayaan</dt><dd>${esc(e.confidence)}</dd></dl>
    ${e.caveat ? `<p class="warn">${esc(e.caveat)}</p>` : ''}<h3>Kutipan sumber primer</h3>${evidenceHtml([{ quote: e.quote, locator: e.locator }])}`;
  else if (e.type === 'ALIAS') body += `<dt>Bentuk</dt><dd lang="nl">${e.alias_forms.map(esc).join(' = ')}</dd></dl><p class="warn">Alias menautkan satu pemegang pada satu waktu, bukan seluruh garis gelar.</p>${e.note ? `<p class="muted">${esc(e.note)}</p>` : ''}${evidenceHtml(e.evidence)}`;
  else if (e.type === 'CANDIDATE_SAME_HOLDER') body += `<dt>Status</dt><dd>kandidat</dd></dl><p class="warn">Bukan pernyataan identitas.</p><p class="muted">${esc(e.basis)}</p>`;
  else body += `</dl><p class="muted">${e.type === 'EXONYM_CANDIDATE' ? 'Padanan eksonim yang diduga; belum ditetapkan peneliti.' : 'Eksonim VOC untuk garis lokal.'}</p>`;
  return body + secondaryHtml(e.id);
}
function renderAttest(a) {
  return `<h2>${esc(a.actor)}</h2><p class="warn">Atestasi nama dari roster tahunan: satu sebutan dalam satu passage, belum ditinjau peneliti; bukan pemegang garis gelar dan bukan identitas.</p>
    <dl class="kv"><dt>Tahun</dt><dd>${a.year}</dd><dt>Tempat</dt><dd>${placeLink(a.place_id)} <span class="muted">(${esc(a.place)})</span></dd><dt>Wilayah</dt><dd>${a.region === 'INLAND' ? 'pedalaman' : 'pesisir barat'}</dd>
    <dt>Gelar dalam sumber</dt><dd lang="nl">${esc(a.title || '—')}</dd><dt>Lapisan</dt><dd>${esc(LAYER_LABEL[a.layer] || a.layer)}</dd>
    <dt>Peran</dt><dd>${esc(a.role || '—')}</dd><dt>Suara</dt><dd>${esc(a.voice || '—')}</dd>${a.relation_phrase ? `<dt>Frasa kedudukan</dt><dd lang="nl">${esc(a.relation_phrase)}</dd>` : ''}</dl>
    <h3>Kutipan sumber primer</h3>${evidenceHtml([{ quote: a.quote, locator: a.locator }])}${a.notes ? `<p class="muted">${esc(a.notes)}</p>` : ''}`;
}
function renderYearList(y) {
  const d = state.data; const hs = d.holders.filter((h) => h.period[0] <= y && y <= h.period[1]); const as = d.attestations.filter((a) => a.year === y);
  const grp = new Map(); for (const a of as) { if (!grp.has(a.group)) grp.set(a.group, []); grp.get(a.group).push(a); }
  const gl = new Map(d.groups.map((g) => [g.id, g.label]));
  return `<h2>Tahun ${y}</h2><p class="muted">${hs.length} pemegang garis gelar · ${as.length} atestasi nama</p>
    ${hs.length ? `<h3>Pemegang garis gelar</h3><ul>${hs.map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${esc(h.label)}</a></li>`).join('')}</ul>` : ''}
    ${[...grp].map(([g, list]) => `<h3>${esc(gl.get(g) || g)} (${list.length})</h3><ul>${list.map((a) => `<li><a href="#" data-focus="${esc(a.id)}">${esc(a.actor)}</a> <span class="muted">${esc(a.title || '')}</span></li>`).join('')}</ul>`).join('')}`;
}
function renderPlacePanel(pl) {
  const d = state.data; const ats = d.attestations.filter((a) => a.place_id === pl.id); const hs = d.holders.filter((h) => h.place_id === pl.id);
  const byYear = new Map(); for (const a of ats) { if (!byYear.has(a.year)) byYear.set(a.year, []); byYear.get(a.year).push(a); }
  const years = [...byYear.keys()].sort((a, b) => a - b);
  const rel = ats.filter((a) => a.relation_phrase.trim());
  return `<h2>${esc(pl.label)} <span class="badge">tempat</span></h2>
    <dl class="kv"><dt>Glosa</dt><dd>${esc(pl.gloss)}${pl.status === 'HYPOTHESIS_RESEARCHER' ? ' <span class="muted">(hipotesis peneliti)</span>' : ''}</dd>
    <dt>Rentang</dt><dd>${pl.first_year ?? '—'}–${pl.last_year ?? '—'}</dd><dt>Atestasi nama</dt><dd>${pl.n_attestations}</dd><dt>Pemegang garis gelar</dt><dd>${pl.n_holders}</dd>
    ${pl.variants?.length ? `<dt>Ejaan sumber</dt><dd lang="nl">${pl.variants.map(esc).join(', ')}</dd>` : ''}</dl>
    <p class="muted">Penguasa lokal yang disebut di tempat ini menurut sumber, per tahun. Sebutan bukan identitas; kedudukan menurut frasa sumber ada di bawah tiap nama.</p>
    ${secondaryHtml(pl.id)}
    ${hs.length ? `<h3>Pemegang garis gelar (${hs.length})</h3><ul>${hs.sort((a, b) => a.period[0] - b.period[0]).map((h) => `<li><a href="#" data-focus="${esc(h.id)}">${periodText(h.period)} · ${esc(h.label)}</a></li>`).join('')}</ul>` : ''}
    <h3>Nama per tahun (${ats.length})</h3>
    ${years.map((y) => `<h4>${y}</h4><ul>${byYear.get(y).map((a) => `<li><a href="#" data-focus="${esc(a.id)}">${esc(a.actor)}</a> <span class="muted">${esc(a.title || '')}</span>${a.relation_phrase.trim() ? `<br><small lang="nl">↳ ${esc(a.relation_phrase.slice(0, 140))}</small>` : ''}</li>`).join('')}</ul>`).join('')}
    ${rel.length ? '' : ''}`;
}
function renderPlace(p) {
  return `<h2>${esc(p.source_form)}</h2><dl class="kv"><dt>Glosa</dt><dd>${esc(p.gloss)}</dd><dt>Status</dt><dd>hipotesis peneliti</dd></dl>${secondaryHtml(p.id)}`;
}
function focus(id, push = true) {
  const d = state.data; const h = d.hById.get(id); const t = d.tById.get(id); const e = d.edges.find((x) => x.id === id); const p = d.pById.get(id); const a = d.aById.get(id); const pl = d.plById.get(id);
  if (!h && !t && !e && !p && !a && !pl) return;
  state.focus = id; state.place = pl ? pl.id : (h || a ? (h || a).place_id : null);
  $('panel-body').innerHTML = pl ? renderPlacePanel(pl) : h ? renderHolder(h) : t ? renderTitle(t) : e ? renderEdge(e) : a ? renderAttest(a) : renderPlace(p);
  wirePanelLinks();
  document.querySelectorAll('#title-nav button').forEach((b) => b.classList.toggle('active', b.dataset.id === id || b.dataset.id === h?.title_line_id));
  document.querySelectorAll('#place-nav button').forEach((b) => b.classList.toggle('active', b.dataset.id === state.place));
  if (camera && (h || t)) {
    const target = h ? new THREE.Vector3(h.x, h.y, h.z) : new THREE.Vector3(t.x, (colObj.get(t.id)?.top + colObj.get(t.id)?.bottom) / 2 || 0, t.z);
    const off = camera.position.clone().sub(controls.target); controls.target.copy(target); camera.position.copy(target.clone().add(off.setLength(Math.min(off.length(), 40)))); controls.update();
  }
  if (camera && a) { const tg = new THREE.Vector3(a.x, a.y, a.z); const off = camera.position.clone().sub(controls.target); controls.target.copy(tg); camera.position.copy(tg.clone().add(off.setLength(Math.min(off.length(), 30)))); controls.update(); }
  if (h) setYear(h.period[0], false); else if (a) setYear(a.year, false); else highlight();
  if (pl && camera) { const g = d.attestations.filter((x) => x.place_id === pl.id); if (g.length) { const cx = g.reduce((s0, x) => s0 + x.x, 0) / g.length; const cy = g.reduce((s0, x) => s0 + x.y, 0) / g.length; controls.target.set(cx, cy, d.layout.z_attest); controls.update(); } }
  if (push) syncUrl();
}

function wirePanelLinks() { $('panel-body').querySelectorAll('[data-focus]').forEach((x) => x.addEventListener('click', (ev) => { ev.preventDefault(); focus(x.dataset.focus); })); }
// ---------------- waktu, penyaring, tampilan ----------------
function setYear(y, push = true) {
  const d = state.data; y = Math.max(d.years.min, Math.min(d.years.max, Math.round(y)));
  state.year = y; $('year').value = y; $('year-out').textContent = y;
  const act = d.holders.filter((h) => h.period[0] <= y && y <= h.period[1]); const na = d.attestations.filter((a) => a.year === y).length;
  $('year-count').textContent = act.length || na ? `${act.length} pemegang diatestasikan pada ${y}${act.length ? ': ' + act.slice(0, 3).map((h) => h.label.split(/[,(]/)[0].trim()).join('; ') + (act.length > 3 ? '…' : '') : ''} · ${na} atestasi nama` : `tidak ada atestasi pada ${y}`;
  if (yearPlane) yearPlane.position.y = y - d.years.min;
  document.querySelectorAll('#ribbon .yearline').forEach((l) => { const x = ribbonX(y); l.setAttribute('x1', x); l.setAttribute('x2', x); });
  highlight(); if (push) syncUrl();
}
function highlight() {
  const d = state.data; const y = state.year;
  for (const [id, o] of nodeObj) {
    const h = d.hById.get(id); const active = h.period[0] <= y && y <= h.period[1]; const near = h.period[0] - 2 <= y && y <= h.period[1] + 2;
    const vis = state.layers.has(o.layer);
    o.mesh.visible = vis; if (o.mesh.userData.bar) o.mesh.userData.bar.visible = vis;
    const pfh = state.focus && d.plById.has(state.focus) ? state.focus : null;
    o.mesh.material.opacity = id === state.focus ? 0.95 : pfh ? (h.place_id === pfh ? 0.85 : 0.15) : active ? 0.7 : 0.3;
    o.mesh.scale.setScalar(id === state.focus ? 1.6 : active ? 1.2 : 1);
    o.label.visible = vis && (state.allNames || id === state.focus || near);
    o.label.element.classList.toggle('focus', id === state.focus);
  }
  for (const [, c] of colObj) { const vis = state.layers.has(c.layer); c.mesh.visible = vis; c.label.visible = vis; }
  for (const { line, e } of edgeObj) {
    const group = e.type.startsWith('EXONYM') ? 'EXONYM' : e.type;
    const endVis = [e.from, e.to].every((id) => (nodeObj.get(id)?.mesh.visible ?? colObj.get(id)?.mesh.visible ?? true));
    line.visible = state.edgeTypes.has(group) && endVis;
  }
  if (attMesh) {
    attMesh.visible = state.layers.has('ATTEST');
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
}
function syncUrl() {
  const p = new URLSearchParams(); p.set('tahun', state.year); if (state.focus) p.set('fokus', state.focus); if (state.view === 'table') p.set('tampilan', 'tabel');
  history.replaceState(null, '', '?' + p.toString());
}
function setView(v) {
  state.view = v; const table = v === 'table';
  $('table-host').hidden = !table; $('canvas-host').hidden = table; $('hint').hidden = table;
  $('btn-view').setAttribute('aria-pressed', String(table)); $('btn-view').textContent = table ? '3D' : 'Tabel';
  if (!state.webgl) $('btn-view').textContent = 'Tabel (WebGL tidak tersedia)';
  if (!table) requestAnimationFrame(onResize);
  syncUrl();
}
function showHelp(on) {
  $('help').hidden = !on;
  if (on) $('btn-help-close').focus(); else { try { localStorage.setItem('adatviz-help-seen', '1'); } catch { /* abaikan */ } }
}
function wireUi() {
  $('year').addEventListener('input', (ev) => setYear(+ev.target.value));
  $('btn-prev').addEventListener('click', () => setYear(state.year - 1));
  $('btn-yearlist').addEventListener('click', () => { $('panel-body').innerHTML = renderYearList(state.year); wirePanelLinks(); });
  $('btn-next').addEventListener('click', () => setYear(state.year + 1));
  $('btn-view').addEventListener('click', () => setView(state.view === 'table' ? '3d' : 'table'));
  $('btn-names').addEventListener('click', () => { state.allNames = !state.allNames; $('btn-names').setAttribute('aria-pressed', String(state.allNames)); highlight(); });
  $('btn-zoom-in').addEventListener('click', () => zoom(0.8)); $('btn-zoom-out').addEventListener('click', () => zoom(1.25));
  document.querySelectorAll('[data-preset]').forEach((b) => b.addEventListener('click', () => preset(b.dataset.preset)));
  $('btn-help').addEventListener('click', () => showHelp(true)); $('btn-help-close').addEventListener('click', () => showHelp(false));
  $('help').addEventListener('click', (ev) => { if (ev.target.id === 'help') showHelp(false); });
  document.querySelectorAll('[data-layer]').forEach((c) => c.addEventListener('change', () => { c.checked ? state.layers.add(c.dataset.layer) : state.layers.delete(c.dataset.layer); highlight(); }));
  document.querySelectorAll('[data-edge]').forEach((c) => c.addEventListener('change', () => { c.checked ? state.edgeTypes.add(c.dataset.edge) : state.edgeTypes.delete(c.dataset.edge); highlight(); }));
  wireSearch();
  addEventListener('keydown', (ev) => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName) && document.activeElement.type !== 'checkbox' && document.activeElement.type !== 'range';
    if (ev.key === 'Escape') { if (!$('help').hidden) showHelp(false); else { $('search-results').hidden = true; document.activeElement?.blur(); } return; }
    if (typing) return;
    const k = ev.key;
    if (k === '/') { ev.preventDefault(); $('search').focus(); }
    else if (k === '?') showHelp(true);
    else if (k === 'ArrowLeft') setYear(state.year - 1);
    else if (k === 'ArrowRight') setYear(state.year + 1);
    else if (k === '1') preset('depan'); else if (k === '2') preset('samping'); else if (k === '3') preset('miring');
    else if (k === '+' || k === '=') zoom(0.8); else if (k === '-') zoom(1.25);
    else if (k.toLowerCase() === 'n') $('btn-names').click();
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
  const d = state.data; const ps = d.places.filter((p) => p.n_attestations + p.n_holders > 0 && p.id !== 'PLACE:UMUM');
  $('place-nav').innerHTML = ps.map((p) => `<button type="button" data-id="${esc(p.id)}">${esc(p.label)} <span class="count">(${p.n_attestations + p.n_holders})</span></button>`).join('')
    + `<button type="button" data-id="PLACE:UMUM" class="muted">${esc(d.plById.get('PLACE:UMUM').label)} <span class="count">(${d.plById.get('PLACE:UMUM').n_attestations + d.plById.get('PLACE:UMUM').n_holders})</span></button>`;
  $('place-nav').querySelectorAll('button').forEach((b) => b.addEventListener('click', () => focus(b.dataset.id)));
}
function buildTitleNav() {
  const d = state.data; let s = '';
  for (const g of d.groups) {
    const ts = d.title_lines.filter((t) => t.group === g.id);
    const loose = g.id === 'TANPA_GARIS' ? d.holders.filter((h) => !h.title_line_id && h.anchor === null) : [];
    if (!ts.length && !loose.length) continue;
    s += `<div class="grp">${esc(g.label)}</div>`;
    for (const t of ts) s += `<button type="button" data-id="${esc(t.id)}" class="${t.layer === 'LOCAL_GELAR' ? '' : 'l1'}">${esc(t.label)} <span class="count">(${d.holders.filter((h) => h.title_line_id === t.id).length})</span></button>`;
    for (const h of loose) s += `<button type="button" data-id="${esc(h.id)}">${esc(h.label)} <span class="count">${periodText(h.period)}</span></button>`;
  }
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

// ---------------- pita waktu per garis gelar ----------------
let RB = null;
function ribbonX(y) { return RB.left + ((y - RB.y0) / (RB.y1 - RB.y0)) * RB.w; }
function buildRibbon() {
  const d = state.data; const host = $('ribbon'); const order = d.groups.map((g) => g.id);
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
