// Uji sifat tata letak label klaster (property-based, ber-seed tetap; dijalankan manual).
// Pemakaian: node tools/adat_viz/layout_property_check.mjs [url]
// Variabel lingkungan opsional: PW_REQUIRE_FROM, CHROME_PATH.
import { createRequire } from 'module';

const require = createRequire(process.env.PW_REQUIRE_FROM || '/Users/ladangid/Documents/wsl-recovery/naro/tanah/frontend/package.json');
const { chromium } = require('playwright');

const URL0 = process.argv[2] || 'http://127.0.0.1:8091/';
const SEED = 20261209;
const N_CASES = 60;

// PRNG deterministik mulberry32
function mulberry32(a) {
  let s = a >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const rng = mulberry32(SEED);
const randInt = (lo, hi) => lo + Math.floor(rng() * (hi - lo + 1));

const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});

const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663');
await page.waitForFunction(() => document.body.dataset.ready === '1', null, { timeout: 30000 });
const places = await page.evaluate(() =>
  window.adatViz.state.data.places
    .filter((p) => p.n_attestations + p.n_holders > 0)
    .map((p) => p.id)
);

const cases = [];
for (let i = 0; i < N_CASES; i++) {
  const width = randInt(320, 1920);
  const height = randInt(480, 1080);
  const year = randInt(1648, 1690);
  const focus = rng() < 0.5 ? places[randInt(0, places.length - 1)] : null;
  cases.push({ idx: i + 1, width, height, year, focus });
}

const bucketOf = (w) => (w <= 520 ? '320-520' : w <= 900 ? '521-900' : w <= 1280 ? '901-1280' : '1281-1920');
const distByBucket = { '320-520': [], '521-900': [], '901-1280': [], '1281-1920': [] };
const failures = [];
let passed = 0;

for (const c of cases) {
  await page.setViewportSize({ width: c.width, height: c.height });
  const q = c.focus
    ? `?tanpabantuan=1&mode=klaster&fokus=${encodeURIComponent(c.focus)}`
    : `?tanpabantuan=1&mode=klaster&tahun=${c.year}`;
  await page.goto(URL0 + q);
  await page.waitForFunction(() => document.body.dataset.ready === '1', null, { timeout: 30000 });
  await page.waitForTimeout(450);

  const res = await page.evaluate(() => {
    const snap = () => {
      const stage = document.getElementById('stage').getBoundingClientRect();
      const els = [...document.querySelectorAll('.label.card')];
      const items = els.map((e) => {
        const st = getComputedStyle(e);
        const r = e.getBoundingClientRect();
        const vis = st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
        const cx = (r.left + r.right) / 2 - stage.left;
        const cy = (r.top + r.bottom) / 2 - stage.top;
        const ax = e.dataset.ax !== undefined ? Number(e.dataset.ax) : null;
        const ay = e.dataset.ay !== undefined ? Number(e.dataset.ay) : null;
        return { text: e.textContent.trim(), vis, left: r.left, right: r.right, top: r.top, bottom: r.bottom, cx, cy, ax, ay };
      });
      return { stage, items };
    };
    const first = snap();
    // Uji idempoten: paksa hitung ulang pada kamera yang persis sama
    window.adatViz.relayout();
    const second = snap();

    const stage = first.stage;
    const visible = first.items.filter((x) => x.vis);
    const inv1 = visible.length === first.items.length && first.items.length > 0;

    let overlap = 0;
    for (let i = 0; i < visible.length; i++) {
      for (let j = i + 1; j < visible.length; j++) {
        const a = visible[i], b = visible[j];
        if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlap++;
      }
    }
    const inv2 = overlap === 0;

    let outOfStage = 0;
    for (const x of visible) {
      if (x.left < stage.left - 1 || x.right > stage.right + 1 || x.top < stage.top - 1 || x.bottom > stage.bottom + 1) outOfStage++;
    }
    const inv3 = outOfStage === 0;

    const rulerRects = [...document.querySelectorAll('.ruler-item')]
      .filter((e) => e.style.display !== 'none')
      .map((e) => e.getBoundingClientRect());
    let rulerHit = 0;
    for (const x of visible) {
      if (rulerRects.some((rr) => x.left < rr.right - 1 && rr.left < x.right - 1 && x.top < rr.bottom - 1 && rr.top < x.bottom - 1)) rulerHit++;
    }
    const inv4 = rulerHit === 0;

    let maxIdemp = 0;
    for (let i = 0; i < Math.min(first.items.length, second.items.length); i++) {
      const a = first.items[i], b = second.items[i];
      maxIdemp = Math.max(maxIdemp, Math.abs(a.cx - b.cx), Math.abs(a.cy - b.cy));
    }
    const inv5 = first.items.length === second.items.length && maxIdemp <= 0.5;

    const W = stage.width, H = stage.height;
    const lines = [...document.querySelectorAll('.label-leaders line')];
    let leaderOut = 0;
    for (const ln of lines) {
      const x1 = Number(ln.getAttribute('x1')), y1 = Number(ln.getAttribute('y1'));
      const x2 = Number(ln.getAttribute('x2')), y2 = Number(ln.getAttribute('y2'));
      if (x1 < -0.5 || x1 > W + 0.5 || y1 < -0.5 || y1 > H + 0.5 || x2 < -0.5 || x2 > W + 0.5 || y2 < -0.5 || y2 > H + 0.5) leaderOut++;
    }
    const inv6 = leaderOut === 0;

    const dists = visible
      .filter((x) => x.ax !== null && x.ay !== null)
      .map((x) => Math.hypot(x.cx - x.ax, x.cy - x.ay));

    return {
      total: first.items.length, visible: visible.length, overlap, outOfStage, rulerHit, maxIdemp, leaderOut,
      inv: { i: inv1, ii: inv2, iii: inv3, iv: inv4, v: inv5, vi: inv6 },
      dists,
    };
  });

  const bk = bucketOf(c.width);
  for (const d of res.dists) distByBucket[bk].push(d);

  const failedInvs = Object.entries(res.inv).filter(([, ok]) => !ok).map(([k]) => k);
  if (failedInvs.length === 0) {
    passed++;
  } else {
    failures.push({
      case: c.idx, seed: SEED, width: c.width, height: c.height, year: c.year, focus: c.focus || '-',
      failedInvs, visible: `${res.visible}/${res.total}`, overlap: res.overlap, outOfStage: res.outOfStage,
      rulerHit: res.rulerHit, maxIdemp: Number(res.maxIdemp.toFixed(2)), leaderOut: res.leaderOut,
    });
  }
}

const statsOf = (arr) => {
  if (!arr.length) return { n: 0, mean: 0, p95: 0, max: 0 };
  const s = [...arr].sort((a, b) => a - b);
  const mean = s.reduce((a, b) => a + b, 0) / s.length;
  const p95 = s[Math.min(s.length - 1, Math.floor(0.95 * (s.length - 1)))];
  return { n: s.length, mean: Number(mean.toFixed(1)), p95: Number(p95.toFixed(1)), max: Number(s[s.length - 1].toFixed(1)) };
};

console.log(`SEED=${SEED} CASES=${N_CASES} PASS=${passed} FAIL=${failures.length}`);
console.log('DIST_STATS_BY_WIDTH:');
for (const [bk, arr] of Object.entries(distByBucket)) {
  const st = statsOf(arr);
  console.log(`  ${bk.padEnd(9)} | labels=${String(st.n).padStart(4)} | mean=${st.mean}px | p95=${st.p95}px | max=${st.max}px`);
}
if (failures.length) {
  console.log('FAILURES:');
  for (const f of failures) console.log(' ', JSON.stringify(f));
}
await browser.close();
process.exit(failures.length ? 1 : 0);
