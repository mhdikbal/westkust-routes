// Ranji 3D v1.1.1 — Peta Relief Pulau Sumatera 3D Organik + Progressive Disclosure (Buka per Wilayah).
// Prinsip UX:
// 1. Default saat dibuka: Peta Relief Sumatera 3D yang lembut & bersih + 10 monumen wilayah + jembatan keterhubungan.
//    Seluruh 519 ikon tokoh DISEMBUNYIKAN dulu agar tidak berserakan!
// 2. Klik salah satu wilayah (mis. Padang–Pauh) -> menara Ranji 3D wilayah itu mekar halus ke atas (bloom 460 ms),
//    klik wilayah kedua (mis. Indrapura) -> ikut mekar & busur tokoh antar-keduanya langsung menyala.
// 3. Garis pantai Sumatera, Bukit Barisan, Nias & Mentawai dihaluskan via Chaikin corner-cutting (3x subdivisi)
//    dengan teksturing laut batimetri lembut & ACES Filmic lighting.
import { classifyGeniRole, GENI_ROLE_KEYS, makeGeniSpriteTexture, cleanHolderName } from './geni_tree.js';

const REL_HEX = {
  PARENT_CHILD: 0x0f766e,
  SIBLING: 0x2563eb,
  MARRIAGE_ALLIANCE: 0xdb2777,
  SUCCESSION_WITHIN_KIN: 0xd97706,
  OTHER: 0x7c3aed,
  UNCLE_NEPHEW: 0x7c3aed,
};

const BURST_COLORS = [0xe07a16, 0xd97706, 0x2563eb, 0x0f766e, 0x7c3aed, 0xdb2777];

function disposeObjectTree(group) {
  if (!group) return;
  while (group.children.length > 0) {
    const ch = group.children[0];
    group.remove(ch);
    ch.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      if (o.material) {
        if (Array.isArray(o.material)) o.material.forEach((m) => m.dispose());
        else o.material.dispose();
      }
    });
  }
}

// Chaikin corner-cutting tertutup agar kontur pulau & pegunungan mulus organik (bukan poligon patah/kaku)
function smoothClosedPoly(pts, iterations = 3) {
  if (!pts || pts.length < 3) return pts || [];
  let cur = pts;
  for (let it = 0; it < iterations; it++) {
    const next = [];
    const n = cur.length;
    for (let i = 0; i < n; i++) {
      const a = cur[i];
      const b = cur[(i + 1) % n];
      next.push([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]]);
      next.push([0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]]);
    }
    cur = next;
  }
  return cur;
}

function makeSmoothExtrudedPoly(THREE, rawPtsXZ, depth, bevelSize, bevelThick, yOffset, mat, smoothIters = 3) {
  const ptsXZ = smoothClosedPoly(rawPtsXZ, smoothIters);
  if (!ptsXZ || ptsXZ.length < 3) return null;
  const shape = new THREE.Shape();
  shape.moveTo(ptsXZ[0][0], ptsXZ[0][1]);
  for (let i = 1; i < ptsXZ.length; i++) shape.lineTo(ptsXZ[i][0], ptsXZ[i][1]);
  shape.closePath();
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: true,
    bevelThickness: bevelThick,
    bevelSize,
    bevelSegments: 4,
    curveSegments: 12,
  });
  geo.rotateX(Math.PI / 2);
  geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.y = yOffset;
  return { mesh, smoothPts: ptsXZ };
}

function makeOceanTexture(THREE, isDark) {
  const cv = document.createElement('canvas');
  cv.width = 512;
  cv.height = 512;
  const ctx = cv.getContext('2d');
  const g = ctx.createRadialGradient(256, 260, 24, 256, 256, 290);
  if (isDark) {
    g.addColorStop(0, '#163554');
    g.addColorStop(0.55, '#0f253d');
    g.addColorStop(1, '#0b1929');
  } else {
    g.addColorStop(0, '#dceef7');
    g.addColorStop(0.52, '#cde4f2');
    g.addColorStop(1, '#e8eef2');
  }
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  // Garis lintang-bujur kartografi sangat halus (bukan grid CAD keras)
  ctx.strokeStyle = isDark ? 'rgba(148,163,184,0.08)' : 'rgba(51,65,85,0.06)';
  ctx.lineWidth = 1;
  for (let i = 64; i < 512; i += 64) {
    ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, 512); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(512, i); ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(cv);
  if ('colorSpace' in tex && THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

export function createMathCluster3D(THREE, CSS2DObject, data, mathPack, cssFn) {
  const root = new THREE.Group();
  root.visible = false;

  const m3d = mathPack?.holders_math3d || {};
  const smap = mathPack?.sumatra_map || null;
  const mapCoords = smap?.holders_map3d || {};
  const regions = smap?.regions || [];
  const bridges = smap?.bridges || [];
  const warpLut = mathPack?.time_warp_lut || {};
  const er = mathPack?.entity_resolution || {};
  const isoData = mathPack?.isolate_supernodes || { clusters: [] };
  const lodData = mathPack?.semantic_zoom_lod || {};
  const burstWindows = (mathPack?.era_bursts?.significant_burst_windows_z_ge_2 || []).slice(0, 6);
  const brokersSet = new Set((mathPack?.leiden_communities?.top_brokers || []).map((b) => b.id));
  const l0Set = new Set(lodData.l0_macro_ids || []);

  const yMin = data.years.min;
  const yScale = smap?.projection?.y_tower_scale || 0.56;
  const yearToY = (yr) => {
    const k = String(Math.max(data.years.min, Math.min(data.years.max, Math.round(yr))));
    const base = warpLut[k] !== undefined ? Number(warpLut[k]) : (yr - yMin);
    return smap ? (base * yScale + 2.6) : base;
  };

  // Peta posisi 3D kanonik per pemegang
  const posById = new Map();
  const regionOfHolder = new Map();
  for (const h of data.holders) {
    const mc = mapCoords[h.id];
    if (mc) {
      posById.set(h.id, new THREE.Vector3(mc.x, mc.y + 0.4, mc.z));
      regionOfHolder.set(h.id, mc.region_id);
    } else if (m3d[h.id]) {
      posById.set(h.id, new THREE.Vector3(m3d[h.id].x, m3d[h.id].y, m3d[h.id].z));
    } else {
      posById.set(h.id, new THREE.Vector3(h.cluster.x, yearToY(h.period[0]), h.cluster.z));
    }
  }

  const regionById = new Map(regions.map((r) => [r.id, r]));
  const bridgeById = new Map(bridges.map((b) => [b.id, b]));
  const connectedRegionsOf = new Map();
  for (const b of bridges) {
    if (b.kin_count + b.mobility_count === 0) continue;
    if (!connectedRegionsOf.has(b.from_region)) connectedRegionsOf.set(b.from_region, new Set());
    if (!connectedRegionsOf.has(b.to_region)) connectedRegionsOf.set(b.to_region, new Set());
    connectedRegionsOf.get(b.from_region).add(b.to_region);
    connectedRegionsOf.get(b.to_region).add(b.from_region);
  }

  // Perwakilan non-destruktif
  const trackRepOf = new Map();
  const trackInfoByRep = new Map();
  for (const trk of er.tier2_candidate_tracks || []) {
    const rep = trk.holder_ids[0];
    trackInfoByRep.set(rep, trk);
    for (const hid of trk.holder_ids) trackRepOf.set(hid, rep);
  }
  const colRepOf = new Map();
  const colInfoByRep = new Map();
  for (const ser of er.tier4_collective_series || []) {
    if (ser.holder_ids.length < 2) continue;
    const rep = ser.holder_ids[0];
    colInfoByRep.set(rep, ser);
    for (const hid of ser.holder_ids) colRepOf.set(hid, rep);
  }
  const isoById = new Map();
  const isoIdOfHolder = new Map();
  const isoClusters = (isoData.clusters || []).map((c) => {
    const pts = c.holder_ids.map((hid) => posById.get(hid)).filter(Boolean);
    const cx = pts.length ? pts.reduce((s, p) => s + p.x, 0) / pts.length : c.x;
    const cy = pts.length ? pts.reduce((s, p) => s + p.y, 0) / pts.length : c.y;
    const cz = pts.length ? pts.reduce((s, p) => s + p.z, 0) / pts.length : c.z;
    const rid = pts.length ? regionOfHolder.get(c.holder_ids[0]) : null;
    const enriched = { ...c, x: cx, y: cy, z: cz, region_id: rid };
    isoById.set(c.id, enriched);
    for (const hid of c.holder_ids) isoIdOfHolder.set(hid, c.id);
    return enriched;
  });

  // =========================================================================
  // 1. PETA RELIEF PULAU SUMATERA 3D ORGANIK (3 lapis kontur mulus + laut batimetri)
  // =========================================================================
  const mapGroup = new THREE.Group();
  let lastThemeDark = null;
  const oceanMat = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0.02 });
  const shelfMat = new THREE.MeshStandardMaterial({ color: 0xb7dbe6, roughness: 0.92, transparent: true, opacity: 0.55 });
  const landMat = new THREE.MeshStandardMaterial({ color: 0xebe4d1, roughness: 0.86, metalness: 0.02 });
  const barisanMat = new THREE.MeshStandardMaterial({ color: 0xc8c7a9, roughness: 0.90, metalness: 0.02 });
  const islandMat = new THREE.MeshStandardMaterial({ color: 0xe3dcc7, roughness: 0.88, metalness: 0.02 });
  const coastLineMat = new THREE.LineBasicMaterial({ color: 0x7c8f87, transparent: true, opacity: 0.55 });

  if (smap) {
    // Laut batimetri lembut (tanpa GridHelper kaku!)
    const ocean = new THREE.Mesh(new THREE.CircleGeometry(245, 72), oceanMat);
    ocean.rotation.x = -Math.PI / 2;
    ocean.position.set(0, -1.65, -10);
    mapGroup.add(ocean);

    // Lapisan perairan dangkal (coastal halo) di sekeliling Sumatera
    const shelf = makeSmoothExtrudedPoly(THREE, smap.coast_poly, 0.35, 2.2, 0.25, -1.1, shelfMat, 3);
    if (shelf) mapGroup.add(shelf.mesh);

    // Daratan utama Pulau Sumatera (kurva Chaikin halus + bevel lembut)
    const land = makeSmoothExtrudedPoly(THREE, smap.coast_poly, 1.35, 0.75, 0.45, 0.15, landMat, 3);
    if (land) {
      mapGroup.add(land.mesh);
      const coastPts = land.smoothPts.map(([x, z]) => new THREE.Vector3(x, 0.68, z));
      coastPts.push(coastPts[0].clone());
      mapGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(coastPts), coastLineMat));
    }

    // Punggungan Bukit Barisan halus (+1.2 satuan, memisahkan Pasisia vs Darek secara alami)
    const barisan = makeSmoothExtrudedPoly(THREE, smap.barisan_poly, 0.95, 1.25, 0.6, 1.15, barisanMat, 3);
    if (barisan) mapGroup.add(barisan.mesh);

    // Gugus Pulau Lepas Pantai: Nias, Siberut, Sipora, Pagai Utara & Selatan (dihaluskan)
    for (const isl of smap.islands || []) {
      const mIsl = makeSmoothExtrudedPoly(THREE, isl.poly, 0.85, 0.45, 0.3, -0.05, islandMat, 2);
      if (mIsl) mapGroup.add(mIsl.mesh);
      const cx = isl.poly.reduce((s, p) => s + p[0], 0) / isl.poly.length;
      const cz = isl.poly.reduce((s, p) => s + p[1], 0) / isl.poly.length;
      const el = document.createElement('div');
      el.className = 'label map-island-lbl';
      el.textContent = isl.name;
      const lb = new CSS2DObject(el);
      lb.position.set(cx, 0.9, cz);
      mapGroup.add(lb);
    }

    // Penanda orientasi geografis halus
    for (const lm of smap.landmarks || []) {
      const el = document.createElement('div');
      el.className = 'label map-landmark-lbl';
      el.textContent = lm.label;
      const lb = new CSS2DObject(el);
      lb.position.set(lm.pos[0], 0.95, lm.pos[1]);
      mapGroup.add(lb);
    }
    const compEl = document.createElement('div');
    compEl.className = 'label map-compass-lbl';
    compEl.innerHTML = '↖ <b>U</b> · Peta Relief Sumatera (rotasi +34°)';
    const compLb = new CSS2DObject(compEl);
    compLb.position.set(-76, 1.0, 44);
    mapGroup.add(compLb);
  }
  root.add(mapGroup);

  // =========================================================================
  // 2. 10 MONUMEN / PIN WILAYAH ELEGAN (Klik untuk Membuka Menara Ranji 3D!)
  // =========================================================================
  const regionGroup = new THREE.Group();
  const regionPickables = [];
  const regionRings = new Map();

  for (const reg of regions) {
    const col = new THREE.Color(reg.color);
    // Landasan cakram halus yang bisa diklik
    const pad = new THREE.Mesh(
      new THREE.CylinderGeometry(reg.radius * 0.86, reg.radius * 0.96, 0.42, 48),
      new THREE.MeshStandardMaterial({ color: col, roughness: 0.55, metalness: 0.05, transparent: true, opacity: 0.24 }),
    );
    pad.position.set(reg.x, 0.85, reg.z);
    pad.userData = { kind: 'region', id: reg.id, region: reg };
    regionGroup.add(pad);
    regionPickables.push(pad);

    // Cincin lembut di sekeliling landasan
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(reg.radius * 0.9, 0.14, 12, 56),
      new THREE.MeshStandardMaterial({ color: col, roughness: 0.4, metalness: 0.12, transparent: true, opacity: 0.82 }),
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.set(reg.x, 1.08, reg.z);
    regionGroup.add(ring);

    // Monumen penanda kepadatan (kubah/pilar pendek berkilau saat wilayah masih tertutup -> rapi & tak berserakan!)
    const beaconH = Math.min(9.5, 2.2 + Math.sqrt(reg.n_holders) * 0.58);
    const beacon = new THREE.Mesh(
      new THREE.CylinderGeometry(0.65, 1.35, beaconH, 24),
      new THREE.MeshStandardMaterial({
        color: col,
        emissive: col,
        emissiveIntensity: 0.18,
        roughness: 0.35,
        metalness: 0.1,
        transparent: true,
        opacity: 0.84,
      }),
    );
    beacon.position.set(reg.x, 1.1 + beaconH / 2, reg.z);
    beacon.userData = { kind: 'region', id: reg.id, region: reg };
    regionGroup.add(beacon);
    regionPickables.push(beacon);

    // Bola puncak lembut di atas monumen
    const cap = new THREE.Mesh(
      new THREE.SphereGeometry(0.82, 20, 14),
      new THREE.MeshStandardMaterial({ color: 0xfffdf8, emissive: col, emissiveIntensity: 0.32, roughness: 0.25 }),
    );
    cap.position.set(reg.x, 1.1 + beaconH + 0.55, reg.z);
    cap.userData = { kind: 'region', id: reg.id, region: reg };
    regionGroup.add(cap);
    regionPickables.push(cap);

    // Pilar kronologis tinggi (HANYA tampak saat wilayah dibuka!)
    const yTop = yearToY(reg.year_max) + 2.5;
    const pillar = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(reg.x, 1.08, reg.z),
        new THREE.Vector3(reg.x, yTop, reg.z),
      ]),
      new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.35 }),
    );
    pillar.visible = false;
    regionGroup.add(pillar);

    // Papan nama daerah interaktif
    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'label map-region-lbl';
    el.style.borderLeftColor = reg.color;
    el.innerHTML = `<span class="mr-dot" style="background:${reg.color}"></span><span class="mr-name">${reg.short}</span><span class="mr-cnt">${reg.n_holders}</span>`;
    el.title = `${reg.label} (${reg.year_min}–${reg.year_max}) · klik untuk membuka / menutup menara Ranji 3D`;
    el.dataset.regionClick = reg.id;
    const lb = new CSS2DObject(el);
    lb.position.set(reg.x, 1.6, reg.z + reg.radius + 1.4);
    regionGroup.add(lb);

    regionRings.set(reg.id, { pad, ring, beacon, cap, pillar, el, reg });
  }
  root.add(regionGroup);

  // =========================================================================
  // 3. JEMBATAN CAHAYA HALUS ANTAR-WILAYAH (Melengkung Mulus di Atas Sumatera)
  // =========================================================================
  const bridgesGroup = new THREE.Group();
  const bridgePickables = [];
  const bridgeEntries = [];

  for (const b of bridges) {
    const ra = regionById.get(b.from_region);
    const rb = regionById.get(b.to_region);
    if (!ra || !rb) continue;

    const hasKin = b.kin_count > 0;
    const hasMob = b.mobility_count > 0;
    const isChainOnly = !hasKin && !hasMob;

    const pA = new THREE.Vector3(ra.x, 2.0, ra.z);
    const pB = new THREE.Vector3(rb.x, 2.0, rb.z);
    const dist = pA.distanceTo(pB);
    const archH = (hasKin ? 14 : hasMob ? 9.5 : 6.5) + Math.min(22, dist * 0.20);
    const mid = pA.clone().add(pB).multiplyScalar(0.5);
    mid.y += archH;
    const curve = new THREE.QuadraticBezierCurve3(pA, mid, pB);

    let mesh;
    if (hasKin) {
      // Pita/tabung kaca mulus 40 segmen (tipis & elegan, bukan pipa tebal keras)
      const tubeR = Math.min(0.36, 0.14 + b.kin_count * 0.045);
      const geo = new THREE.TubeGeometry(curve, 40, tubeR, 10, false);
      const mat = new THREE.MeshStandardMaterial({
        color: 0xe11d48,
        emissive: 0xbe123c,
        emissiveIntensity: 0.22,
        roughness: 0.3,
        metalness: 0.08,
        transparent: true,
        opacity: 0.72,
      });
      mesh = new THREE.Mesh(geo, mat);
      bridgePickables.push(mesh);
    } else if (hasMob) {
      const geo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(36));
      const mat = new THREE.LineDashedMaterial({ color: 0xd97706, dashSize: 1.6, gapSize: 1.2, transparent: true, opacity: 0.56 });
      mesh = new THREE.Line(geo, mat);
      mesh.computeLineDistances();
    } else {
      const geo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(28));
      const mat = new THREE.LineBasicMaterial({ color: 0x0284c7, transparent: true, opacity: 0.22 });
      mesh = new THREE.Line(geo, mat);
    }
    mesh.userData = { kind: 'bridge', id: b.id, bridge: b };
    bridgesGroup.add(mesh);

    // Lencana jembatan: pada mode peta bersih, tampilkan lencana hanya untuk jembatan KERABAT (atau saat wilayah terkait terbuka)
    let badgeObj = null;
    if (hasKin || hasMob) {
      const bel = document.createElement('button');
      bel.type = 'button';
      bel.className = 'label map-bridge-lbl' + (hasKin ? ' is-kin' : ' is-mob');
      const parts = [];
      if (hasKin) parts.push(`${b.kin_count} kerabat`);
      if (hasMob) parts.push(`${b.mobility_count} kandidat`);
      bel.textContent = parts.join(' · ');
      bel.title = `${ra.short} ↔ ${rb.short}: ${parts.join(', ')} · klik untuk lihat rincian`;
      bel.dataset.bridgeClick = b.id;
      badgeObj = new CSS2DObject(bel);
      badgeObj.position.copy(curve.getPoint(0.5));
      badgeObj.position.y += 1.0;
      bridgesGroup.add(badgeObj);
    }

    bridgeEntries.push({ b, mesh, badgeObj, hasKin, hasMob, isChainOnly });
  }
  root.add(bridgesGroup);

  // =========================================================================
  // 4. PITA ERA POISSON (Hanya muncul halus saat minimal 1 wilayah dibuka!)
  // =========================================================================
  const burstPlanesGroup = new THREE.Group();
  burstWindows.forEach((b, idx) => {
    const y0 = yearToY(parseInt(b.window.split('-')[0], 10));
    const y1 = yearToY(parseInt(b.window.split('-')[1], 10));
    const cy = (y0 + y1) / 2;
    const colHex = BURST_COLORS[idx % BURST_COLORS.length];
    const pts = [new THREE.Vector3(-84, cy, -40), new THREE.Vector3(84, cy, -40)];
    const ln = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(pts),
      new THREE.LineDashedMaterial({ color: colHex, dashSize: 2.4, gapSize: 2.0, transparent: true, opacity: 0.28 }),
    );
    ln.computeLineDistances();
    burstPlanesGroup.add(ln);
    const bel = document.createElement('div');
    bel.className = 'label era-band math-burst-lbl';
    bel.style.borderLeft = `3px solid #${colHex.toString(16).padStart(6, '0')}`;
    bel.textContent = `${b.window} · n=${b.count}`;
    const blb = new CSS2DObject(bel);
    blb.position.set(88, cy, -40);
    burstPlanesGroup.add(blb);
  });
  burstPlanesGroup.visible = false;
  root.add(burstPlanesGroup);

  // =========================================================================
  // 5. 7 INSTANCEDMESH AVATAR GENI (Tersembunyi awalnya -> Mekar Halus saat Wilayah Diklik!)
  // =========================================================================
  const roleBuckets = new Map(GENI_ROLE_KEYS.map((rk) => [rk, []]));
  for (const h of data.holders) roleBuckets.get(classifyGeniRole(h)).push(h);

  const avatarGeo = new THREE.PlaneGeometry(2.15, 2.15);
  const roleMeshes = [];
  const holderRef = new Map();
  const dummy = new THREE.Object3D();
  const tmpColor = new THREE.Color();

  for (const rk of GENI_ROLE_KEYS) {
    const list = roleBuckets.get(rk);
    if (!list.length) continue;
    const mat = new THREE.MeshBasicMaterial({
      map: makeGeniSpriteTexture(THREE, rk),
      transparent: true,
      alphaTest: 0.14,
      side: THREE.DoubleSide,
    });
    const mesh = new THREE.InstancedMesh(avatarGeo, mat, list.length);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.userData = { kind: 'math-holders', role: rk, list };
    list.forEach((h, i) => {
      const p = posById.get(h.id);
      const rid = regionOfHolder.get(h.id);
      const rInfo = regionById.get(rid);
      const basePos = rInfo ? new THREE.Vector3(rInfo.x, 1.4, rInfo.z) : new THREE.Vector3(p.x, 1.4, p.z);
      dummy.position.copy(basePos);
      dummy.scale.setScalar(0.0001);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, tmpColor.set(0xffffff));
      holderRef.set(h.id, { mesh, idx: i, role: rk, holder: h, pos: p, basePos, regionId: rid, scale: 0.0001, visible: false });
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    root.add(mesh);
    roleMeshes.push(mesh);
  }

  let superMesh = null;
  if (isoClusters.length) {
    const sGeo = new THREE.IcosahedronGeometry(1.1, 2);
    const sMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4, metalness: 0.08, transparent: true, opacity: 0.86 });
    superMesh = new THREE.InstancedMesh(sGeo, sMat, isoClusters.length);
    superMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    superMesh.userData = { kind: 'math-supernodes', list: isoClusters };
    isoClusters.forEach((c, i) => {
      dummy.position.set(c.x, c.y, c.z);
      dummy.scale.setScalar(0.0001);
      dummy.updateMatrix();
      superMesh.setMatrixAt(i, dummy.matrix);
      superMesh.setColorAt(i, tmpColor.set(0x0d9488));
    });
    superMesh.instanceMatrix.needsUpdate = true;
    if (superMesh.instanceColor) superMesh.instanceColor.needsUpdate = true;
    superMesh.visible = false;
    root.add(superMesh);
  }

  // =========================================================================
  // 6. GARIS KERABAT DINAMIS (Hanya untuk Wilayah yang Sedang Terbuka!) + EGO-EDGE
  // =========================================================================
  const adjByHolder = new Map();
  const addAdj = (u, v, e) => {
    if (!adjByHolder.has(u)) adjByHolder.set(u, []);
    adjByHolder.get(u).push({ other: v, e });
  };
  const allKinEdges = [];
  for (const e of data.edges || []) {
    const a = posById.get(e.from);
    const b = posById.get(e.to);
    if (!a || !b) continue;
    addAdj(e.from, e.to, e);
    addAdj(e.to, e.from, e);
    if (e.type === 'KIN') allKinEdges.push(e);
  }

  const mobilityAdj = new Map();
  for (const r of er.tier3_cross_place_mobility || []) {
    if (!mobilityAdj.has(r.holder_a)) mobilityAdj.set(r.holder_a, []);
    if (!mobilityAdj.has(r.holder_b)) mobilityAdj.set(r.holder_b, []);
    mobilityAdj.get(r.holder_a).push({ other: r.holder_b, prob: r.fs_prob, dt: r.dt });
    mobilityAdj.get(r.holder_b).push({ other: r.holder_a, prob: r.fs_prob, dt: r.dt });
  }

  const activeKinGroup = new THREE.Group();
  root.add(activeKinGroup);
  let lastKinKey = '';

  const egoGroup = new THREE.Group();
  root.add(egoGroup);
  let lastEgoId = null;

  // Semantic Zoom LOD Labels (HANYA untuk wilayah yang sedang terbuka!)
  const lodLabelGroup = new THREE.Group();
  const lodLabels = [];
  for (const hid of l0Set) {
    const h = data.hById?.get(hid);
    const p = posById.get(hid);
    if (!h || !p) continue;
    const el = document.createElement('div');
    el.className = 'label math-lod-lbl';
    const short = cleanHolderName(h.label);
    el.textContent = `${h.period[0]} · ${short.length > 24 ? short.slice(0, 23) + '…' : short}`;
    el.style.display = 'none';
    const lb = new CSS2DObject(el);
    lb.position.set(p.x, p.y + 1.55, p.z);
    lb.visible = false;
    lb.userData = { hid, lodScore: m3d[hid]?.lod_score || 0, placeId: h.place_id, regionId: regionOfHolder.get(hid) };
    lodLabelGroup.add(lb);
    lodLabels.push(lb);
  }
  lodLabels.sort((a, b) => b.userData.lodScore - a.userData.lodScore);
  root.add(lodLabelGroup);

  const focusEl = document.createElement('div');
  focusEl.className = 'label card mini math-focus-lbl';
  focusEl.style.display = 'none';
  const focusLabel = new CSS2DObject(focusEl);
  focusLabel.visible = false;
  root.add(focusLabel);

  // =========================================================================
  // 7. STATE PROGRESSIVE DISCLOSURE & ANIMASI BLOOM HALUS PER WILAYAH
  // =========================================================================
  // Awalnya KOSONG: peta Sumatera tampil bersih & elegan; klik wilayah -> mekar halus!
  const expandedRegions = new Set();
  const regionProgress = new Map(regions.map((r) => [r.id, 0.0])); // 0 = terlipat rapi, 1 = mekar penuh

  const opts = {
    collapseTracks: false,
    collapseCollective: false,
    collapseIsolates: false,
    highlightBrokers: false,
    showEraBursts: true,
    showBridges: true,
    showChainBridges: false,
    activeYear: 1663,
    focusId: null,
    focusPlace: null,
    focusRegion: null,
    focusZone: 'ALL',
    lens: 'archive',
  };

  function rebuildActiveKinEdges() {
    const key = [...expandedRegions].sort().join('|');
    if (key === lastKinKey) return;
    lastKinKey = key;
    disposeObjectTree(activeKinGroup);
    if (expandedRegions.size === 0) return;

    const pts = [];
    const cols = [];
    for (const e of allKinEdges) {
      const ra = regionOfHolder.get(e.from);
      const rb = regionOfHolder.get(e.to);
      // Tampilkan garis kerabat bila kedua ujung ada di wilayah yang terbuka (atau salah satu ujung terbuka & pasangannya ikut terbuka)
      if (!expandedRegions.has(ra) || !expandedRegions.has(rb)) continue;
      const a = posById.get(e.from);
      const b = posById.get(e.to);
      if (!a || !b) continue;
      const col = new THREE.Color(REL_HEX[e.relation_type] || 0xdb2777);
      const mid = a.clone().add(b).multiplyScalar(0.5);
      mid.y += 3.0 + Math.min(12, a.distanceTo(b) * 0.16);
      const curvePts = new THREE.QuadraticBezierCurve3(a, mid, b).getPoints(18);
      for (let k = 0; k < curvePts.length - 1; k++) {
        pts.push(curvePts[k].x, curvePts[k].y, curvePts[k].z, curvePts[k + 1].x, curvePts[k + 1].y, curvePts[k + 1].z);
        cols.push(col.r, col.g, col.b, col.r, col.g, col.b);
      }
    }
    if (pts.length) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
      g.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
      activeKinGroup.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.78 })));
    }
  }

  function rebuildEgoEdges(targetId) {
    if (targetId === lastEgoId) return;
    lastEgoId = targetId;
    disposeObjectTree(egoGroup);
    if (!targetId || !posById.has(targetId)) return;
    const p0 = posById.get(targetId);

    for (const { other, e } of adjByHolder.get(targetId) || []) {
      const p1 = posById.get(other);
      if (!p1) continue;
      const mid = p0.clone().add(p1).multiplyScalar(0.5);
      mid.y += 4.5 + Math.min(14, p0.distanceTo(p1) * 0.2);
      const col = e.type === 'KIN' ? (REL_HEX[e.relation_type] || 0xdb2777) : e.type === 'CANDIDATE_SAME_HOLDER' ? 0xd97706 : 0x2563eb;
      egoGroup.add(new THREE.Line(
        new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(p0, mid, p1).getPoints(26)),
        new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.96 }),
      ));
    }
    for (const { other } of mobilityAdj.get(targetId) || []) {
      const p1 = posById.get(other);
      if (!p1) continue;
      const mid = p0.clone().add(p1).multiplyScalar(0.5);
      mid.y += 7.5;
      const ln = new THREE.Line(
        new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(p0, mid, p1).getPoints(26)),
        new THREE.LineDashedMaterial({ color: 0xf59e0b, dashSize: 1.4, gapSize: 0.7, transparent: true, opacity: 0.92 }),
      );
      ln.computeLineDistances();
      egoGroup.add(ln);
    }
  }

  function applyThemeColors(isDark) {
    if (lastThemeDark === isDark) return;
    lastThemeDark = isDark;
    if (oceanMat.map) oceanMat.map.dispose();
    oceanMat.map = makeOceanTexture(THREE, isDark);
    oceanMat.needsUpdate = true;
    shelfMat.color.set(isDark ? 0x1e4e6e : 0xb7dbe6);
    landMat.color.set(isDark ? 0x283229 : 0xebe4d1);
    barisanMat.color.set(isDark ? 0x374534 : 0xc8c7a9);
    islandMat.color.set(isDark ? 0x2d382f : 0xe3dcc7);
    coastLineMat.color.set(isDark ? 0x64748b : 0x7c8f87);
  }

  function toggleRegion(rid, forceState = null) {
    if (!regionById.has(rid)) return false;
    const want = forceState === null ? !expandedRegions.has(rid) : !!forceState;
    if (want) expandedRegions.add(rid);
    else expandedRegions.delete(rid);
    opts.focusRegion = want ? rid : (expandedRegions.size ? [...expandedRegions][expandedRegions.size - 1] : null);
    rebuildActiveKinEdges();
    return want;
  }

  function expandAllRegions() {
    for (const r of regions) expandedRegions.add(r.id);
    opts.focusRegion = null;
    rebuildActiveKinEdges();
  }

  function collapseAllRegions() {
    expandedRegions.clear();
    opts.focusRegion = null;
    opts.focusId = null;
    opts.focusPlace = null;
    rebuildActiveKinEdges();
  }

  function ensureHolderRegionExpanded(hid) {
    const rid = regionOfHolder.get(hid);
    if (rid && !expandedRegions.has(rid)) {
      expandedRegions.add(rid);
      rebuildActiveKinEdges();
    }
  }

  function updateVisuals(cameraQuat = null) {
    const y = opts.activeYear ?? 1663;
    const pf = opts.focusPlace;
    const zf = opts.focusZone;
    const plById = data.plById || new Map();
    const anyExpanded = expandedRegions.size > 0;

    applyThemeColors(document.documentElement.dataset.theme === 'dark');

    // Pita Era Poisson hanya tampil saat minimal 1 wilayah dibuka (saat sumbu waktu sedang dieksplorasi)
    const showBursts = root.visible && anyExpanded && opts.showEraBursts;
    burstPlanesGroup.visible = showBursts;
    burstPlanesGroup.traverse((o) => {
      if (o.isCSS2DObject) {
        o.visible = showBursts;
        if (o.element) o.element.style.display = showBursts ? '' : 'none';
      }
    });

    // Perbarui tampilan 10 monumen wilayah
    for (const [rid, rr] of regionRings) {
      const inZone = zf === 'ALL' || rr.reg.zone === zf;
      const isOpen = expandedRegions.has(rid);
      // Saat wilayah tertutup -> tampilkan monumen elegan; saat terbuka -> ubah jadi landasan + pilar menara
      rr.beacon.visible = !isOpen && inZone;
      rr.cap.visible = !isOpen && inZone;
      rr.pillar.visible = isOpen && inZone;
      rr.pad.material.opacity = !inZone ? 0.05 : isOpen ? 0.36 : 0.20;
      rr.ring.material.opacity = !inZone ? 0.14 : isOpen ? 0.96 : 0.72;
      rr.el.classList.toggle('active', isOpen);
      rr.el.classList.toggle('dimmed', !inZone);
    }

    // Jembatan antar-wilayah: bersih di tampilan peta awal, menyorot wilayah terbuka bila ada
    for (const be of bridgeEntries) {
      const matchType = be.isChainOnly ? opts.showChainBridges : opts.showBridges;
      const touchesOpen = !anyExpanded || expandedRegions.has(be.b.from_region) || expandedRegions.has(be.b.to_region);
      const vis = root.visible && matchType && touchesOpen;
      be.mesh.visible = vis;
      if (be.badgeObj) {
        // Pada peta bersih awal, tampilkan lencana hanya untuk jembatan kerabat utama agar tidak ramai;
        // bila wilayah terbuka, tampilkan semua lencana jembatannya!
        const showBadge = vis && (anyExpanded || be.hasKin);
        be.badgeObj.visible = showBadge;
        if (be.badgeObj.element) be.badgeObj.element.style.display = showBadge ? '' : 'none';
      }
    }

    // Super-node Isolat hanya muncul di wilayah yang sedang terbuka
    if (superMesh) {
      superMesh.visible = opts.collapseIsolates && anyExpanded;
      if (superMesh.visible) {
        isoClusters.forEach((c, i) => {
          const open = expandedRegions.has(c.region_id);
          const sc = open ? Math.min(2.0, 0.85 + Math.sqrt(c.n) * 0.26) : 0.0001;
          dummy.position.set(c.x, c.y, c.z);
          dummy.scale.setScalar(sc);
          dummy.rotation.set(0, 0, 0);
          dummy.updateMatrix();
          superMesh.setMatrixAt(i, dummy.matrix);
        });
        superMesh.instanceMatrix.needsUpdate = true;
      }
    }

    // Perbarui metadata warna & skala target pemegang
    const dirtyMeshes = new Set();
    for (const [hid, ref] of holderRef) {
      const h = ref.holder;
      const plZone = plById.get(h.place_id)?.zone || 'UNKNOWN';
      const inZone = zf === 'ALL' || plZone === zf;
      const regOpen = expandedRegions.has(ref.regionId);
      const inPlace = !pf || h.place_id === pf;

      const collapsedByTrack = opts.collapseTracks && trackRepOf.has(hid) && trackRepOf.get(hid) !== hid && hid !== opts.focusId;
      const collapsedByCol = opts.collapseCollective && colRepOf.has(hid) && colRepOf.get(hid) !== hid && hid !== opts.focusId;
      const collapsedByIso = opts.collapseIsolates && isoIdOfHolder.has(hid) && hid !== opts.focusId;
      const hidden = !regOpen || !inZone || collapsedByTrack || collapsedByCol || collapsedByIso;

      ref.visible = !hidden;
      const isFoc = hid === opts.focusId;
      const isRepTrack = opts.collapseTracks && trackInfoByRep.has(hid);
      const isRepCol = opts.collapseCollective && colInfoByRep.has(hid);
      const isBroker = opts.highlightBrokers && brokersSet.has(hid);
      const inWin = h.period[0] - 10 <= y && y <= h.period[1] + 10;

      let targetSc = 0.0001;
      if (!hidden) {
        if (isFoc) targetSc = 2.1;
        else if (isBroker) targetSc = 1.65;
        else if (pf) targetSc = inPlace ? 1.4 : 0.52;
        else if (isRepTrack || isRepCol) targetSc = 1.42;
        else targetSc = inWin ? 1.28 : 0.88;
        if (opts.lens === 'centrality') targetSc *= 0.78 + (m3d[hid]?.lod_score || 0) * 1.05;
      }
      ref.targetScale = targetSc;

      if (isFoc) tmpColor.set(0xfffbeb);
      else if (isBroker) tmpColor.set(0xfef08a);
      else if (pf && !inPlace) tmpColor.set(0x64748b);
      else if (opts.highlightBrokers) tmpColor.set(0x94a3b8);
      else if (inWin || isRepTrack || isRepCol) tmpColor.set(0xffffff);
      else tmpColor.set(0xc7d2de);

      ref.mesh.setColorAt(ref.idx, tmpColor);
      dirtyMeshes.add(ref.mesh);
    }
    for (const m of dirtyMeshes) {
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    }

    if (opts.focusId && posById.has(opts.focusId) && expandedRegions.has(regionOfHolder.get(opts.focusId))) {
      const h = data.hById.get(opts.focusId);
      const p = posById.get(opts.focusId);
      const trk = trackInfoByRep.get(opts.focusId);
      const extra = trk ? ` · Jalur ${trk.track_id} (${trk.n_attestations})` : '';
      focusEl.textContent = `${h.period[0]} · ${cleanHolderName(h.label).slice(0, 42)}${extra}`;
      focusLabel.position.set(p.x, p.y + 2.1, p.z);
      focusLabel.visible = root.visible;
      focusEl.style.display = root.visible ? '' : 'none';
    } else {
      focusLabel.visible = false;
      focusEl.style.display = 'none';
    }

    rebuildActiveKinEdges();
    rebuildEgoEdges(opts.focusId);
  }

  // Dipanggil tiap frame: animasi bloom mulus (menara naik perlahan dari peta) + billboard + Semantic Zoom LOD
  const tmpPos = new THREE.Vector3();
  function tickAndOrient(camera, controlsTarget) {
    if (!root.visible || !camera) return false;
    let animating = false;

    for (const r of regions) {
      const cur = regionProgress.get(r.id) || 0;
      const tgt = expandedRegions.has(r.id) ? 1.0 : 0.0;
      if (Math.abs(tgt - cur) > 0.004) {
        const nxt = cur + (tgt - cur) * 0.16;
        regionProgress.set(r.id, Math.abs(tgt - nxt) < 0.005 ? tgt : nxt);
        animating = true;
      }
    }

    const q = camera.quaternion;
    for (const [, ref] of holderRef) {
      const prog = regionProgress.get(ref.regionId) || 0;
      const ease = 1 - Math.pow(1 - prog, 3);
      const sc = ref.visible ? Math.max(0.0001, (ref.targetScale || 1.0) * ease) : 0.0001;
      ref.scale = sc;
      tmpPos.lerpVectors(ref.basePos, ref.pos, ease);
      dummy.position.copy(tmpPos);
      dummy.quaternion.copy(q);
      dummy.scale.setScalar(sc);
      dummy.updateMatrix();
      ref.mesh.setMatrixAt(ref.idx, dummy.matrix);
    }
    for (const m of roleMeshes) m.instanceMatrix.needsUpdate = true;

    // Semantic Zoom LOD: label tokoh HANYA tampil di dalam wilayah yang sedang terbuka!
    const dist = camera.position.distanceTo(controlsTarget);
    const maxLabels = expandedRegions.size === 0 ? 0 : (dist > 125 ? 10 : dist > 75 ? 20 : 35);
    let shown = 0;
    for (const lb of lodLabels) {
      const hid = lb.userData.hid;
      const ref = holderRef.get(hid);
      const prog = regionProgress.get(lb.userData.regionId) || 0;
      const matchPlace = !opts.focusPlace || lb.userData.placeId === opts.focusPlace;
      const ok = !!(ref && ref.visible && prog > 0.75 && matchPlace && hid !== opts.focusId && shown < maxLabels);
      lb.visible = ok;
      if (lb.element) lb.element.style.display = ok ? '' : 'none';
      if (ok) shown++;
    }
    return animating;
  }

  function pick(raycaster) {
    if (!root.visible) return null;
    // Prioritas 1: Avatar tokoh & super-node (hanya yang sedang terbuka/tampak)
    if (expandedRegions.size > 0) {
      const nodeTargets = superMesh && superMesh.visible ? [...roleMeshes, superMesh] : roleMeshes;
      const hits = raycaster.intersectObjects(nodeTargets, false);
      for (const hit of hits) {
        const ud = hit.object.userData;
        if (ud.kind === 'math-holders' && hit.instanceId != null) {
          const h = ud.list[hit.instanceId];
          const ref = h ? holderRef.get(h.id) : null;
          if (ref && ref.visible && ref.scale > 0.15) return { kind: 'holder', id: h.id };
        }
        if (ud.kind === 'math-supernodes' && hit.instanceId != null) {
          const cl = ud.list[hit.instanceId];
          if (cl && expandedRegions.has(cl.region_id)) return { kind: 'supernode', id: cl.id, cluster: cl };
        }
      }
    }
    // Prioritas 2: Jembatan busur kerabat antar-wilayah
    const bHits = raycaster.intersectObjects(bridgePickables.filter((o) => o.visible), false);
    if (bHits.length) return bHits[0].object.userData;
    // Prioritas 3: Monumen & landasan 10 wilayah di Peta Sumatera
    const rHits = raycaster.intersectObjects(regionPickables.filter((o) => o.visible), false);
    if (rHits.length) return rHits[0].object.userData;
    return null;
  }

  function getStats() {
    let visHolders = 0;
    for (const [, ref] of holderRef) if (ref.visible) visHolders++;
    const visSuper = (opts.collapseIsolates && expandedRegions.size > 0)
      ? isoClusters.filter((c) => expandedRegions.has(c.region_id)).length
      : 0;
    const visBridges = bridgeEntries.filter((be) => be.mesh.visible).length;
    return {
      expandedRegions: [...expandedRegions],
      expandedCount: expandedRegions.size,
      visibleHolders: visHolders,
      visibleSupernodes: visSuper,
      visibleBridges: visBridges,
      nRegions: regions.length,
    };
  }

  return {
    root,
    opts,
    regions,
    bridges,
    regionById,
    bridgeById,
    expandedRegions,
    yearToY,
    toggleRegion,
    expandAllRegions,
    collapseAllRegions,
    ensureHolderRegionExpanded,
    getHolderPos: (hid) => posById.get(hid) || null,
    getRegionOfHolder: (hid) => regionOfHolder.get(hid) || null,
    getSupernode: (sid) => isoById.get(sid) || null,
    updateVisuals,
    orientBillboardsAndLod: tickAndOrient,
    pick,
    setHoverEgo: (hid) => rebuildEgoEdges(hid || opts.focusId),
    getStats,
    dispose: () => {
      if (oceanMat.map) oceanMat.map.dispose();
      disposeObjectTree(activeKinGroup);
      disposeObjectTree(egoGroup);
      disposeObjectTree(root);
    },
  };
}
