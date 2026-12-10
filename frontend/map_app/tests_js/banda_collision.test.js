"use strict";
// Uji unit geometri tabrakan Banda Sapuluah (TDD). Jalankan: node --test map_app/tests_js/
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const BC = require("../static/map_app/js/banda_collision.js");
const { JSDOM } = require("jsdom");

const fort = (cx, cy) => BC.rectFromCenter(cx, cy, 24, 24);
const ent = (id, x, y, w = 10, h = 10) => ({ id, x, y, w, h });

test("padding 6 px: batas tabrakan titik 10x10 terhadap ikon benteng 24x24", () => {
  const f = [fort(0, 0)];
  // setengah ikon 12 + padding 6 + setengah marker 5 = 23
  assert.equal(BC.detectCollisions([ent("A", 22, 0)], f, 6)[0].collides, true);
  assert.equal(BC.detectCollisions([ent("A", 23, 0)], f, 6)[0].collides, true);
  assert.equal(BC.detectCollisions([ent("A", 24, 0)], f, 6)[0].collides, false);
  assert.equal(BC.detectCollisions([ent("A", 0, 24)], f, 6)[0].collides, false);
  assert.equal(BC.detectCollisions([ent("A", 0, 0)], f, 0)[0].collides, true);
});

test("detectCollisions mengembalikan indeks benteng yang bertabrakan", () => {
  const f = [fort(0, 0), fort(100, 0)];
  const r = BC.detectCollisions([ent("A", 10, 0), ent("B", 90, 5), ent("C", 50, 0)], f, 6);
  assert.deepEqual(r.map((e) => e.collides), [true, true, false]);
  assert.deepEqual(r[0].forts, [0]);
  assert.deepEqual(r[1].forts, [1]);
});

test("marker gabungan 28x28 bertabrakan lebih awal daripada titik 10x10", () => {
  const f = [fort(0, 0)];
  assert.equal(BC.detectCollisions([ent("P", 29, 0, 28, 28)], f, 6)[0].collides, true);
  assert.equal(BC.detectCollisions([ent("A", 29, 0, 10, 10)], f, 6)[0].collides, false);
});

test("urutan cluster: natural sort place_id", () => {
  assert.deepEqual(BC.orderCluster([ent("BSP-10", 0, 0), ent("BSP-2", 0, 0), ent("BSP-01", 0, 0)]).map((e) => e.id), ["BSP-01", "BSP-2", "BSP-10"]);
  assert.ok(BC.naturalCompare("BSP-02", "BSP-10") < 0);
});

test("clusterCollisions: satu cluster per benteng bersama dan gabung bila menyentuh dua benteng", () => {
  const f = [fort(0, 0), fort(200, 0)];
  const items = BC.detectCollisions([ent("A", 5, 0), ent("B", -5, 3), ent("C", 205, 0)], f, 6).filter((e) => e.collides);
  const cl = BC.clusterCollisions(items).map((c) => c.map((e) => e.id).join(","));
  assert.deepEqual(cl, ["A,B", "C"]);
  // titik di antara dua benteng berdekatan menyatukan keduanya
  const f2 = [fort(0, 0), fort(30, 0)];
  const items2 = BC.detectCollisions([ent("X", 15, 0), ent("Y", -8, 0), ent("Z", 38, 0)], f2, 6).filter((e) => e.collides);
  const cl2 = BC.clusterCollisions(items2);
  assert.equal(cl2.length, 1);
  assert.deepEqual(cl2[0].map((e) => e.id), ["X", "Y", "Z"]);
});

test("slot radial merata, sudut dasar -90 derajat", () => {
  const s = BC.radialSlots(6, 32);
  assert.equal(s.length, 6);
  assert.ok(Math.abs(s[0].angle - -Math.PI / 2) < 1e-12);
  for (let i = 1; i < 6; i++) assert.ok(Math.abs(s[i].angle - s[i - 1].angle - Math.PI / 3) < 1e-12);
  assert.ok(Math.abs(s[0].dx) < 1e-9 && Math.abs(s[0].dy - -32) < 1e-9);
  assert.equal(BC.radialSlots(0, 32).length, 0);
  assert.equal(BC.radialSlots(1, 32)[0].angle, -Math.PI / 2);
});

test("kapasitas ring: R=32 -> 8, R=50 -> 12", () => {
  assert.equal(BC.ringCapacity(32), 8);
  assert.equal(BC.ringCapacity(50), 12);
  assert.equal(BC.ringRadius(0), 32);
  assert.equal(BC.ringRadius(1), 50);
  assert.equal(BC.ringRadius(2), 68);
});

const VP = { x0: -1000, y0: -1000, x1: 1000, y1: 1000 };
function cluster6() {
  return ["BSP-06", "BSP-01", "BSP-04", "BSP-05", "BSP-09", "BSP-10"].map((id, i) => Object.assign(ent(id, 100 + (i % 3) * 4, 100 + (i % 2) * 5), { forts: [0] }));
}

test("layout n=6: satu ring R=32, tanpa benturan benteng atau proxy lain", () => {
  const f = [fort(100, 100)];
  const res = BC.layoutCluster(cluster6(), { fortRects: f, viewport: VP, obstacles: [], placed: [] });
  assert.equal(res.unplaced.length, 0);
  assert.equal(res.placements.length, 6);
  assert.ok(res.placements.every((p) => p.ring === 0));
  assert.deepEqual(res.placements.map((p) => p.id), ["BSP-01", "BSP-04", "BSP-05", "BSP-06", "BSP-09", "BSP-10"]);
  // pusat cincin = pusat benteng (100,100)
  res.placements.forEach((p) => assert.ok(Math.abs(Math.hypot(p.x - 100, p.y - 100) - 32) < 1e-9));
  for (const p of res.placements) assert.equal(BC.circleIntersectsRect(p, BC.CFG.PROXY_RADIUS, BC.inflate(f[0], 0)), false);
  for (let i = 0; i < 6; i++) for (let j = i + 1; j < 6; j++) assert.ok(Math.hypot(res.placements[i].x - res.placements[j].x, res.placements[i].y - res.placements[j].y) >= 2 * BC.CFG.PROXY_RADIUS + BC.CFG.PROXY_GAP - 1e-9);
});

test("layout n=10: 8 pada ring 0; sisanya pada ring berikutnya yang bebas benturan (ring +18 px dilewati bila bentrok)", () => {
  const items = Array.from({ length: 10 }, (_, i) => Object.assign(ent("BSP-" + String(i + 1).padStart(2, "0"), 100 + i, 100), { forts: [0] }));
  const f = [fort(100, 100)];
  const res = BC.layoutCluster(items, { fortRects: f, viewport: VP, obstacles: [], placed: [] });
  assert.equal(res.unplaced.length, 0);
  assert.equal(res.placements.length, 10);
  assert.equal(res.placements.filter((p) => p.ring === 0).length, 8);
  const later = res.placements.filter((p) => p.ring >= 1);
  assert.equal(later.length, 2);
  assert.deepEqual(later.map((p) => p.id), ["BSP-09", "BSP-10"]);
  // radius mengikuti 32 + 18*ring dari pusat benteng
  res.placements.forEach((p) => assert.ok(Math.abs(Math.hypot(p.x - 100, p.y - 100) - BC.ringRadius(p.ring)) < 1e-9));
  // ring +18 px (R=50) bentrok dengan proxy ring 0 (jarak < 24), sehingga tidak ada proxy yang tumpang tindih
  for (let i = 0; i < 10; i++) for (let j = i + 1; j < 10; j++) assert.ok(Math.hypot(res.placements[i].x - res.placements[j].x, res.placements[i].y - res.placements[j].y) >= 2 * BC.CFG.PROXY_RADIUS + BC.CFG.PROXY_GAP - 1e-9);
  assert.ok(later.every((p) => p.ring === 2), "ring +18 px bentrok -> proxy jatuh ke ring 2 (R=68)");
});

test("cincin kedua dipakai ketika slot ring 0 diblokir (ring +18 px)", () => {
  // ring 0 diblokir oleh penghalang besar; item tunggal harus pindah ke ring yang bebas dan tidak menyentuh penghalang
  const items = [Object.assign(ent("BSP-01", 100, 100), { forts: [0] })];
  const ob = BC.rectFromCenter(100, 68, 40, 20);
  const r = BC.layoutCluster(items, { fortRects: [fort(100, 100)], viewport: VP, obstacles: [ob], placed: [] }).placements[0];
  assert.ok(r.ring >= 1);
  assert.equal(BC.circleIntersectsRect(r, BC.CFG.PROXY_RADIUS, ob), false);
});

test("penempatan deterministik dan tidak bergantung pada urutan masukan", () => {
  const ctx = () => ({ fortRects: [fort(100, 100)], viewport: VP, obstacles: [], placed: [] });
  const a = BC.layoutCluster(cluster6(), ctx());
  const b = BC.layoutCluster(cluster6().reverse(), ctx());
  const c = BC.layoutCluster(cluster6(), ctx());
  assert.deepEqual(a, b);
  assert.deepEqual(a, c);
});

test("batas viewport: slot di luar viewport ditunda ke ring berikutnya atau tidak ditempatkan", () => {
  const items = ["BSP-01", "BSP-04", "BSP-05"].map((id, i) => Object.assign(ent(id, 600 + i, 100), { forts: [0] }));
  const vp = { x0: 0, y0: 0, x1: 640, y1: 480 };   // tepi kanan 640: slot sudut 30 derajat (x=628,y=116) keluar
  const res = BC.layoutCluster(items, { fortRects: [fort(601, 100)], viewport: vp, obstacles: [], placed: [] });
  for (const p of res.placements) {
    assert.ok(p.x - 11 >= vp.x0 && p.x + 11 <= vp.x1 && p.y - 11 >= vp.y0 && p.y + 11 <= vp.y1, p.id + " di dalam viewport");
  }
  assert.equal(res.placements.length + res.unplaced.length, 3);
  // viewport sempit: tidak ada tempat -> unplaced, bukan keluar viewport
  const tiny = BC.layoutCluster(items, { fortRects: [fort(601, 100)], viewport: { x0: 590, y0: 90, x1: 612, y1: 112 }, obstacles: [], placed: [] });
  assert.equal(tiny.placements.length, 0);
  assert.deepEqual(tiny.unplaced.sort(), ["BSP-01", "BSP-04", "BSP-05"]);
});

test("kontrol peta dan proxy lain menjadi penghalang", () => {
  const items = [Object.assign(ent("BSP-01", 100, 100), { forts: [0] })];
  const ideal = BC.layoutCluster(items, { fortRects: [fort(100, 100)], viewport: VP, obstacles: [], placed: [] }).placements[0];
  const blockedByControl = BC.layoutCluster(items, { fortRects: [fort(100, 100)], viewport: VP, obstacles: [BC.rectFromCenter(ideal.x, ideal.y, 40, 40)], placed: [] }).placements[0];
  assert.ok(blockedByControl.ring >= 1);
  assert.equal(BC.circleIntersectsRect(blockedByControl, BC.CFG.PROXY_RADIUS, BC.rectFromCenter(ideal.x, ideal.y, 40, 40)), false);
  const blockedByProxy = BC.layoutCluster(items, { fortRects: [fort(100, 100)], viewport: VP, obstacles: [], placed: [{ x: ideal.x + 5, y: ideal.y }] }).placements[0];
  assert.ok(blockedByProxy.ring >= 1);
  assert.ok(Math.hypot(blockedByProxy.x - (ideal.x + 5), blockedByProxy.y - ideal.y) >= 2 * BC.CFG.PROXY_RADIUS + BC.CFG.PROXY_GAP);
});

test("siklus hidup proxy: tambah, pertahankan, hapus per marker", () => {
  const d = BC.diffProxies(["BSP-01", "BSP-04", "BSP-10"], [{ id: "BSP-01" }, { id: "BSP-10" }, { id: "BSP-05" }]);
  assert.deepEqual(d.keep, ["BSP-01", "BSP-10"]);
  assert.deepEqual(d.add, ["BSP-05"]);
  assert.deepEqual(d.remove, ["BSP-04"]);
  assert.deepEqual(BC.diffProxies([], []).remove, []);
});

test("garis pemandu: dua titik, bukan relasi historis", () => {
  const l = BC.leaderLinePoints({ x: 1, y: 2 }, { x: 3, y: 4 });
  assert.deepEqual(l, [[1, 2], [3, 4]]);
});

const POINTS = Array.from({ length: 10 }, (_, i) => ({ id: "BSP-" + String(i + 1).padStart(2, "0"), label: "Titik " + (i + 1) }));
function dom() {
  const d = new JSDOM('<ul id="list"></ul><p id="live" aria-live="polite"></p><div id="map"></div>');
  return d.window;
}

test("daftar persisten: 10 tombol berlabel, data-banda-place-id, aria-controls peta", () => {
  const w = dom(); const calls = [];
  BC.buildLocationList({ document: w.document, listEl: w.document.getElementById("list"), points: POINTS, mapId: "map", onActivate: (id, src) => calls.push([id, src]) });
  const btns = [...w.document.querySelectorAll("#list button")];
  assert.equal(btns.length, 10);
  btns.forEach((b, i) => {
    assert.equal(b.type, "button");
    assert.equal(b.getAttribute("data-banda-place-id"), POINTS[i].id);
    assert.equal(b.getAttribute("aria-controls"), "map");
    assert.ok(b.textContent.trim().includes(POINTS[i].label), "label terlihat");
    assert.notEqual(b.getAttribute("tabindex"), "-1");
    assert.equal(b.closest("li") !== null, true);
  });
  btns[3].click();
  assert.deepEqual(calls, [["BSP-04", "list"]]);
});

test("daftar: perilaku keyboard asli tombol (Enter/Space) tidak dicegat; satu aktivasi per klik", () => {
  const w = dom(); let n = 0;
  BC.buildLocationList({ document: w.document, listEl: w.document.getElementById("list"), points: POINTS, mapId: "map", onActivate: () => { n++; } });
  const b = w.document.querySelector("#list button");
  const kd = new w.KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true });
  b.dispatchEvent(kd);
  assert.equal(kd.defaultPrevented, false);
  const ks = new w.KeyboardEvent("keydown", { key: " ", bubbles: true, cancelable: true });
  b.dispatchEvent(ks);
  assert.equal(ks.defaultPrevented, false);
  assert.equal(n, 0, "tidak ada aktivasi ganda dari handler keydown kustom");
  b.click(); assert.equal(n, 1);
});

test("aria-live diperbarui lewat announce()", () => {
  const w = dom(); const live = w.document.getElementById("live");
  BC.announce(live, "Popup dibuka: Air Haji");
  assert.equal(live.textContent, "Popup dibuka: Air Haji");
  assert.equal(live.getAttribute("aria-live"), "polite");
});

test("tanpa bindTooltip, tanpa Math.random, tanpa mouseover pembuka popup", () => {
  const dir = path.join(__dirname, "..", "static", "map_app", "js");
  for (const f of ["atlas.js", "banda_collision.js"]) {
    const t = fs.readFileSync(path.join(dir, f), "utf8");
    assert.equal(/\.bindTooltip\(/.test(t), false, f + " memuat bindTooltip(");
  }
  const bc = fs.readFileSync(path.join(dir, "banda_collision.js"), "utf8");
  assert.equal(/Math\.random/.test(bc), false);
  assert.equal(/mouseover|mouseenter/.test(bc), false);
});

test("filterInViewport: entitas di luar viewport (margin 40 px) tidak diproses", () => {
  const vp = { x0: 0, y0: 0, x1: 100, y1: 100 };
  const es = [ent("IN", 50, 50), ent("EDGE", 130, 50), ent("OUT", 141, 50), ent("OUTY", 50, -41)];
  assert.deepEqual(BC.filterInViewport(es, vp, 40).map((e) => e.id), ["IN", "EDGE"]);
  assert.deepEqual(BC.filterInViewport(es, vp, 0).map((e) => e.id), ["IN"]);
});

test("sortPointsNatural: urutan daftar BSP-01..BSP-10 terlepas dari urutan masukan", () => {
  const pts = ["BSP-10", "BSP-02", "BSP-01", "BSP-09"].map((id) => ({ id, label: id }));
  assert.deepEqual(BC.sortPointsNatural(pts).map((p) => p.id), ["BSP-01", "BSP-02", "BSP-09", "BSP-10"]);
});
