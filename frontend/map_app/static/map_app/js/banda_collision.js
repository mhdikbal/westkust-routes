"use strict";
/* ─────────────────────────────────────────────────────────────────────────────
   Banda Sapuluah: geometri tabrakan dan proxy interaksi (UX-MAP-BSP-001).

   Fungsi MURNI (tanpa Leaflet/DOM kecuali buildLocationList/announce) agar dapat diuji unit.
   Semua koordinat dalam piksel layer (atau sistem piksel mana pun yang sama untuk semua masukan).

   Keputusan: DC-UX1 proxy interaksi ber-offset radial; DC-UX2 ambang tabrakan dinamis
   (bukan batas zoom tetap); DC-UX3 daftar persisten yang dapat diakses; DC-UX4 tata letak
   cluster radial berurutan (sudut merata, radius awal 32 px, ring +18 px, tanpa sudut hash).
   Proxy hanya target interaksi: bukan data historis, tidak pernah ditampilkan.
   ───────────────────────────────────────────────────────────────────────────── */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.BandaCollision = factory();
}(typeof self !== "undefined" ? self : this, function () {
  const CFG = Object.freeze({
    FORT_BOX: 24,            // ikon benteng 24x24 px
    PADDING: 6,              // collision padding
    MARKER_BOX: 10,          // circleMarker radius 5
    PAIR_BOX: 28,            // marker gabungan (dua titik berdekatan)
    PROXY_RADIUS: 11,        // diameter target 22 px
    PROXY_GAP: 2,            // jarak minimum antar-proxy / ke benteng
    R0: 32,                  // radius ring awal
    RING_STEP: 18,           // penambahan tiap ring
    MAX_RINGS: 8,
    BASE_ANGLE: -Math.PI / 2 // sudut dasar tetap (atas)
  });

  function rectFromCenter(cx, cy, w, h) { return { x0: cx - w / 2, y0: cy - h / 2, x1: cx + w / 2, y1: cy + h / 2 }; }
  function inflate(r, pad) { return { x0: r.x0 - pad, y0: r.y0 - pad, x1: r.x1 + pad, y1: r.y1 + pad }; }
  function rectsIntersect(a, b) { return a.x0 <= b.x1 && a.x1 >= b.x0 && a.y0 <= b.y1 && a.y1 >= b.y0; }
  function circleIntersectsRect(c, r, rect) {
    const nx = Math.max(rect.x0, Math.min(c.x, rect.x1)), ny = Math.max(rect.y0, Math.min(c.y, rect.y1));
    const dx = c.x - nx, dy = c.y - ny;
    return dx * dx + dy * dy < r * r;
  }

  function naturalCompare(a, b) {
    const pa = String(a).split(/(\d+)/), pb = String(b).split(/(\d+)/);
    for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
      const x = pa[i] === undefined ? "" : pa[i], y = pb[i] === undefined ? "" : pb[i];
      if (/^\d+$/.test(x) && /^\d+$/.test(y)) { const d = parseInt(x, 10) - parseInt(y, 10); if (d) return d; }
      else if (x !== y) return x < y ? -1 : 1;
    }
    return 0;
  }
  function orderCluster(items) { return items.slice().sort((p, q) => naturalCompare(p.id, q.id)); }

  /* Entitas: {id, x, y, w, h} (kotak visual berpusat di x,y). Mengembalikan salinan dengan collides dan forts. */
  function detectCollisions(entities, fortRects, pad) {
    const padding = pad === undefined ? CFG.PADDING : pad;
    const inflated = fortRects.map((r) => inflate(r, padding));
    return entities.map((e) => {
      const box = rectFromCenter(e.x, e.y, e.w, e.h);
      const forts = [];
      inflated.forEach((fr, i) => { if (rectsIntersect(box, fr)) forts.push(i); });
      return Object.assign({}, e, { collides: forts.length > 0, forts });
    });
  }

  /* Gabungkan entitas bertabrakan yang berbagi benteng (union-find). */
  function clusterCollisions(collidingEntities) {
    const items = orderCluster(collidingEntities);
    const parent = items.map((_, i) => i);
    const find = (i) => (parent[i] === i ? i : (parent[i] = find(parent[i])));
    const byFort = new Map();
    items.forEach((e, i) => (e.forts || []).forEach((f) => {
      if (byFort.has(f)) parent[find(i)] = find(byFort.get(f)); else byFort.set(f, i);
    }));
    const groups = new Map();
    items.forEach((e, i) => { const r = find(i); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(e); });
    return [...groups.values()].sort((a, b) => naturalCompare(a[0].id, b[0].id));
  }

  function ringRadius(k) { return CFG.R0 + k * CFG.RING_STEP; }
  function ringCapacity(R) {
    const s = (2 * CFG.PROXY_RADIUS + CFG.PROXY_GAP) / (2 * R);
    return Math.max(1, Math.floor(Math.PI / Math.asin(Math.min(1, s))));
  }
  function radialSlots(n, R, base) {
    const b = base === undefined ? CFG.BASE_ANGLE : base, out = [];
    for (let i = 0; i < n; i++) {
      const a = b + (2 * Math.PI * i) / n;
      out.push({ angle: a, dx: Math.cos(a) * R, dy: Math.sin(a) * R });
    }
    return out;
  }

  /* Tata letak satu cluster. ctx: {fortRects, viewport, obstacles, placed:[{x,y}]} */
  function layoutCluster(cluster, ctx) {
    const items = orderCluster(cluster);
    // Pusat cincin = rata-rata pusat benteng yang terlibat (simetris terhadap ikon, sehingga jarak slot ke
    // sudut ikon 24x24 sama pada semua sudut: R - 17 px). Tanpa benteng, jatuh ke centroid titik.
    const fortIdx = [...new Set(items.reduce((acc, e) => acc.concat(e.forts || []), []))].sort((x, y) => x - y);
    const frs = fortIdx.map((i) => (ctx.fortRects || [])[i]).filter(Boolean);
    const cx = frs.length ? frs.reduce((s, r) => s + (r.x0 + r.x1) / 2, 0) / frs.length : items.reduce((s, e) => s + e.x, 0) / items.length;
    const cy = frs.length ? frs.reduce((s, r) => s + (r.y0 + r.y1) / 2, 0) / frs.length : items.reduce((s, e) => s + e.y, 0) / items.length;
    const vp = ctx.viewport, rp = CFG.PROXY_RADIUS;
    const placedPts = (ctx.placed || []).slice();
    const placements = [];
    let remaining = items.slice();
    const free = (p) => {
      if (vp && (p.x - rp < vp.x0 || p.x + rp > vp.x1 || p.y - rp < vp.y0 || p.y + rp > vp.y1)) return false;
      for (const fr of ctx.fortRects || []) if (circleIntersectsRect(p, rp + CFG.PROXY_GAP, fr)) return false;
      for (const ob of ctx.obstacles || []) if (circleIntersectsRect(p, rp, ob)) return false;
      for (const q of placedPts) if (Math.hypot(p.x - q.x, p.y - q.y) < 2 * rp + CFG.PROXY_GAP) return false;
      return true;
    };
    for (let k = 0; k < CFG.MAX_RINGS && remaining.length; k++) {
      const R = ringRadius(k), cap = ringCapacity(R);
      const batch = remaining.slice(0, cap), rest = remaining.slice(cap);
      const slots = radialSlots(batch.length, R);
      const deferred = [];
      batch.forEach((e, i) => {
        const p = { x: cx + slots[i].dx, y: cy + slots[i].dy };
        if (free(p)) { placedPts.push(p); placements.push({ id: e.id, x: p.x, y: p.y, ring: k, angle: slots[i].angle, originX: e.x, originY: e.y }); }
        else deferred.push(e);
      });
      remaining = deferred.concat(rest);
    }
    placements.sort((a, b) => naturalCompare(a.id, b.id));
    return { placements, unplaced: remaining.map((e) => e.id).sort(naturalCompare) };
  }

  /* Seluruh cluster berurutan; proxy yang sudah ditempatkan menjadi penghalang bagi cluster berikutnya. */
  function layoutAll(clusters, ctx) {
    const placed = (ctx.placed || []).slice(), placements = [], unplaced = [];
    clusters.forEach((cl) => {
      const r = layoutCluster(cl, Object.assign({}, ctx, { placed }));
      r.placements.forEach((p) => { placed.push({ x: p.x, y: p.y }); placements.push(p); });
      r.unplaced.forEach((id) => unplaced.push(id));
    });
    placements.sort((a, b) => naturalCompare(a.id, b.id));
    return { placements, unplaced: unplaced.sort(naturalCompare) };
  }

  /* Entitas di luar viewport tidak diproses: titik yang tidak terlihat tidak membutuhkan proxy (margin 0 dipakai atlas.js). */
  function filterInViewport(entities, vp, margin) {
    const m = margin === undefined ? 40 : margin;
    return entities.filter((e) => e.x >= vp.x0 - m && e.x <= vp.x1 + m && e.y >= vp.y0 - m && e.y <= vp.y1 + m);
  }
  function sortPointsNatural(points) { return points.slice().sort((p, q) => naturalCompare(p.id, q.id)); }

  function diffProxies(prevIds, nextPlacements) {
    const prev = new Set(prevIds), next = new Set(nextPlacements.map((p) => p.id));
    return {
      add: [...next].filter((i) => !prev.has(i)).sort(naturalCompare),
      keep: [...next].filter((i) => prev.has(i)).sort(naturalCompare),
      remove: [...prev].filter((i) => !next.has(i)).sort(naturalCompare)
    };
  }
  function leaderLinePoints(from, to) { return [[from.x, from.y], [to.x, to.y]]; }

  /* Daftar persisten: tombol asli (<button>) agar Enter/Space bekerja secara native. */
  function buildLocationList(opts) {
    const doc = opts.document, ul = opts.listEl;
    ul.textContent = "";
    opts.points.forEach((p) => {
      const li = doc.createElement("li");
      const b = doc.createElement("button");
      b.type = "button";
      b.className = "banda-point-button";
      b.setAttribute("data-banda-place-id", p.id);
      b.setAttribute("aria-controls", opts.mapId || "map");
      b.textContent = p.label;
      b.addEventListener("click", () => opts.onActivate(p.id, "list"));
      li.appendChild(b);
      ul.appendChild(li);
    });
    return ul;
  }
  function announce(liveEl, text) {
    if (!liveEl) return;
    liveEl.setAttribute("aria-live", "polite");
    liveEl.textContent = "";
    liveEl.textContent = text;
  }

  return { CFG, rectFromCenter, inflate, rectsIntersect, circleIntersectsRect, naturalCompare, orderCluster,
    detectCollisions, clusterCollisions, ringRadius, ringCapacity, radialSlots, layoutCluster, layoutAll,
    diffProxies, filterInViewport, sortPointsNatural, leaderLinePoints, buildLocationList, announce };
}));
