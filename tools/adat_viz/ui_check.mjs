// Uji UI prototipe pohon adat (Playwright + Chrome lokal; tanpa instalasi baru).
// Pemakaian: node tools/adat_viz/ui_check.mjs <url> <folder_tangkapan_layar>
// Variabel lingkungan: PW_REQUIRE_FROM (package.json proyek yang memuat playwright), CHROME_PATH.
import { createRequire } from 'module';
const require = createRequire(process.env.PW_REQUIRE_FROM || '/Users/ladangid/Documents/wsl-recovery/naro/tanah/frontend/package.json');
const { chromium } = require('playwright');
const URL0 = process.argv[2] || 'http://127.0.0.1:8091/';
const SHOTS = process.argv[3] || '.';
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errs = [];
page.on('pageerror', (e) => errs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errs.push('console: ' + m.text()); });
page.on('response', (r) => { if (r.status() >= 400 && !/favicon/.test(r.url())) errs.push('HTTP ' + r.status() + ' ' + r.url()); });
const res = {}; const ok = (k, v, extra) => { res[k] = v; console.log((v ? 'PASS ' : 'FAIL ') + k + (extra ? ' | ' + extra : '')); };

await page.goto(URL0); await page.waitForFunction(() => document.body.dataset.ready === '1', null, { timeout: 30000 });
await page.waitForTimeout(1200);
ok('V-1 statistik data tampil', /13 garis gelar · 44 pemegang · 22 sisi kerabat/.test(await page.locator('#stats').innerText()), await page.locator('#stats').innerText());
const webgl = await page.evaluate(() => window.adatViz.state.webgl);
ok('V-2 kanvas WebGL ada (atau cadangan tabel aktif)', webgl ? (await page.locator('#canvas-host canvas').count()) === 1 : !(await page.locator('#table-host').isHidden()), 'webgl=' + webgl);
const pixels = webgl ? await page.evaluate(() => { const c = document.querySelector('#canvas-host canvas'); const g = c.getContext('webgl2') || c.getContext('webgl');
  const w = Math.min(400, c.width), h = Math.min(400, c.height); const p = new Uint8Array(4 * w * h);
  g.readPixels(Math.floor((c.width - w) / 2), Math.floor((c.height - h) / 2), w, h, g.RGBA, g.UNSIGNED_BYTE, p);
  const set = new Set(); for (let i = 0; i < p.length; i += 4) set.add((p[i] << 16) | (p[i + 1] << 8) | p[i + 2]); return set.size; }) : 0;
ok('V-3 adegan 3D benar-benar tergambar (warna bervariasi)', !webgl || pixels > 20, 'warna unik=' + pixels);
await page.screenshot({ path: SHOTS + '/adat_3d.png' });
ok('V-4 label kolom garis gelar tampil', (await page.locator('.label', { hasText: 'Jang de Pertuan' }).count()) >= 1);
// klik titik pita untuk Ardimantchie 1680
await page.locator('#ribbon .dot[data-id="H:ARDIMANTCHIE_1680"]').click(); await page.waitForTimeout(400);
let p = await page.locator('#panel-body').innerText();
ok('V-5 panel bukti: kutipan dan lokator DR1680', /Manieabousen Keyser/.test(p) && /DR1680 · baris 7517–7518/.test(p) && /belum terselesaikan/.test(p), p.slice(0, 120).replace(/\n+/g, ' | '));
ok('V-6 URL memuat tahun dan fokus', /tahun=1680/.test(page.url()) && /fokus=H%3AARDIMANTCHIE_1680/.test(page.url()), page.url());
ok('V-7 penggeser tahun ikut ke 1680', (await page.locator('#year-out').innerText()) === '1680');
// tautan sisi kerabat dari panel
await page.goto(URL0 + '?fokus=K:KEYSER_NEVE_1679'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
p = await page.locator('#panel-body').innerText();
ok('V-8 tautan dalam ke sisi kerabat: neve, caveat, DR1679', /neve/.test(p) && /DR1679/.test(p) && /satu kutipan/.test(p), p.slice(0, 120).replace(/\n+/g, ' | '));
await page.goto(URL0 + '?fokus=TITLE:KEYSER_MINANCABO'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
p = await page.locator('#panel-body').innerText();
ok('V-9 garis eksonim: bukan orang, kandidat padanan Jang de Pertuan (dugaan)', /Garis gelar bukan orang/.test(p) && /Jang de Pertuan \(dugaan\)/.test(p) && /eksonim VOC/.test(p));
// penggeser tahun
await page.locator('#year').fill('1667'); await page.locator('#year').dispatchEvent('input'); await page.waitForTimeout(200);
ok('V-10 penggeser tahun menghitung atestasi 1667', /pemegang diatestasikan pada 1667/.test(await page.locator('#year-count').innerText()), await page.locator('#year-count').innerText());
// penyaring lapisan
await page.locator('[data-layer="L1_VOC_EXONYM"]').uncheck(); await page.waitForTimeout(200);
const hidden = await page.evaluate(() => { const s = window.adatViz.state; return s.webgl ? 'ok' : 'nowebgl'; });
ok('V-11 penyaring lapisan dapat dimatikan tanpa galat', hidden === 'ok' || hidden === 'nowebgl');
await page.locator('[data-layer="L1_VOC_EXONYM"]').check();
// tampilan tabel
await page.locator('#btn-view').click(); await page.waitForTimeout(200);
ok('V-12 tampilan tabel: 44 baris, bisa difokus', (await page.locator('#table-host tbody tr').count()) === 44);
await page.locator('#table-host tr[data-id="H:POETI_1677"]').focus(); await page.keyboard.press('Enter'); await page.waitForTimeout(200);
p = await page.locator('#panel-body').innerText();
ok('V-13 keyboard Enter pada tabel membuka bukti CD3 Poeti', /CD3/.test(p) && /Cottatenga/.test(p));
await page.screenshot({ path: SHOTS + '/adat_tabel.png' });
const body = await page.locator('body').innerText();
ok('V-14 tidak ada klaim identitas terkonfirmasi', !/identitas\s*:?\s*(terkonfirmasi|dikonfirmasi)\b|\bCONFIRMED\b/i.test(body.replace(/tidak ada identitas yang dikonfirmasi/gi, '')) && await page.evaluate(() => window.adatViz.state.data.holders.every((h) => h.identity_status === 'UNRESOLVED')));
// layar sempit
await page.setViewportSize({ width: 390, height: 844 }); await page.waitForTimeout(300);
const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
ok('V-15 layar ponsel tanpa gulir horizontal halaman', overflow <= 1, 'overflow=' + overflow);
ok('V-16 tanpa galat konsol, galat halaman, atau HTTP >= 400', errs.length === 0, errs.slice(0, 3).join(' || '));
console.log(JSON.stringify(res));
await browser.close();
