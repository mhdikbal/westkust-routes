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
ok('V-0 bantuan "Cara membaca" tampil pada kunjungan pertama dan bisa ditutup', await page.locator('#help').isVisible() && /Waktu adalah sumbu tegak/.test(await page.locator('#help').innerText()));
await page.locator('#btn-help-close').click(); await page.waitForTimeout(200);
ok('V-0b bantuan tertutup', await page.locator('#help').isHidden());
ok('V-1 statistik data tampil', /25 garis gelar · 356 pemegang · 43 sisi kerabat/.test(await page.locator('#stats').innerText()), await page.locator('#stats').innerText());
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
await page.locator('.filters summary').click(); await page.waitForTimeout(100);
await page.locator('[data-layer="L1_VOC_EXONYM"]').uncheck(); await page.waitForTimeout(200);
const hidden = await page.evaluate(() => { const s = window.adatViz.state; return s.webgl ? 'ok' : 'nowebgl'; });
ok('V-11 penyaring lapisan dapat dimatikan tanpa galat', hidden === 'ok' || hidden === 'nowebgl');
await page.locator('[data-layer="L1_VOC_EXONYM"]').check();
// tampilan tabel
await page.locator('#btn-view').click(); await page.waitForTimeout(200);
// 76 -> 78 (Radja Bandara Indrapura) -> 82 -> 85 (3 pemegang Panglima Tsiaya/Taya/Tsjaja Radja, 2026-12-09) pemegang: tambahan pengirim/pembawa surat Indrapura 1673 (Seleman, Mansourcha, Ziridie Wamacha Radje, Radja Macotta)
ok('V-12 tampilan tabel: 356 baris, bisa difokus', (await page.locator('#table-host tbody tr').count()) === 356);
await page.locator('#table-host tr[data-id="H:POETI_1677"]').focus(); await page.keyboard.press('Enter'); await page.waitForTimeout(200);
p = await page.locator('#panel-body').innerText();
ok('V-13 keyboard Enter pada tabel membuka bukti CD3 Poeti', /CD3/.test(p) && /Cottatenga/.test(p));
await page.screenshot({ path: SHOTS + '/adat_tabel.png' });

// navigasi baru: pencarian, sisi kiri, sudut pandang, semua nama, literatur sekunder
await page.goto(URL0 + '?tanpabantuan=1'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(500);
// V-81: place_note revier Pago naik ke HYPOTHESIS_RESEARCHER pada 2026-12-09 atas delegasi peneliti (memo opsi a): kini berlabel "hipotesis peneliti" dan tidak lagi "usulan pembacaan"
{
  await page.locator('#search').fill('revier Pago'); await page.waitForTimeout(200);
  const hasItem = (await page.locator('#search-results li[data-id="PLACE:REVIER_PAGO"]').count()) === 1;
  let panelText = '';
  if (hasItem) { await page.locator('#search-results li[data-id="PLACE:REVIER_PAGO"]').click(); await page.waitForTimeout(300); panelText = await page.locator('#panel-body').innerText(); }
  ok('V-81 revier Pago: berlabel hipotesis peneliti (ditetapkan atas delegasi peneliti), memuat kutipan DR1673',
    hasItem && /hipotesis peneliti/i.test(panelText) && !/usulan pembacaan/i.test(panelText) && /atas delegasi peneliti/i.test(panelText) && /geslaghte/.test(panelText),
    `item=${hasItem} usulan=${/usulan pembacaan/i.test(panelText)} hipotesisPeneliti=${/hipotesis peneliti/i.test(panelText)}`);
  await page.locator('#search').fill('');
}
// V-82: Radja Bandara Indrapura (DR1673) tampil di lapisan Jabatan negara sebagai pernyataan satu pihak, bukan pemegang bersumber ranji
{
  await page.getByRole('button', { name: /Jabatan negara/i }).first().click(); await page.waitForTimeout(400);
  const has = await page.locator('#offices-host .office-entry[data-office-id="BM15"]').count() === 1 && await page.locator('#offices-host .office-entry[data-office-id="BM16"]').count() === 1;
  let panel = '';
  if (has) { await page.locator('#offices-host .office-entry[data-office-id="BM16"]').click(); await page.waitForTimeout(250); panel = await page.locator('#panel-body').innerText(); }
  ok('V-82 Radja Bandara Indrapura (BM15, BM16) tampil di lapisan Jabatan negara; panel memuat kutipan DR1673 dan label pernyataan satu pihak',
    has && /Zeychie Zalam/.test(panel) && /DR1673\.md/.test(panel) && /pernyataan satu pihak/i.test(panel) && !/berasal dari|diturunkan|meniru/i.test(panel),
    `ada=${has} kutipan=${/Zeychie Zalam/.test(panel)} label=${/pernyataan satu pihak/i.test(panel)}`);
  await page.getByRole('button', { name: /Jabatan negara/i }).first().click().catch(() => {});
}
// V-86: pemegang Radja Bandara Indrapura (DR1673) tampil di ranji, berlabel pernyataan satu pihak, tanpa sisi kerabat atau tautan
{
  await page.locator('#search').fill('Sacomback'); await page.waitForTimeout(200);
  const id = 'H:BENDAHARA_INDRAPURA_SACOMBACK_1673';
  const found = (await page.locator(`#search-results li[data-id="${id}"]`).count()) === 1;
  let txt = '';
  if (found) { await page.locator(`#search-results li[data-id="${id}"]`).click(); await page.waitForTimeout(300); txt = await page.locator('#panel-body').innerText(); }
  const kin = await page.evaluate((i) => window.adatViz.state.data.edges.filter((e) => e.from === i || e.to === i).length, id);
  ok('V-86 Sacomback (Radja Bandara Indrapura) tampil sebagai pemegang berlabel pernyataan satu pihak, tanpa sisi kerabat atau tautan',
    found && /Sacomback/.test(txt) && /pernyataan satu pihak/i.test(txt) && /DR1673/.test(txt) && kin === 0, `ada=${found} label=${/pernyataan satu pihak/i.test(txt)} sisi=${kin}`);
  await page.locator('#search').fill('');
}
// V-90: glosa peneliti pada pemegang surat Indrapura berlabel hipotesis; catatan rantai Bandara berlabel usulan asisten riset dan bukan sisi kerabat
{
  const open = async (q, id) => { await page.locator('#search').fill(q); await page.waitForTimeout(200); const ok1 = (await page.locator(`#search-results li[data-id="${id}"]`).count()) === 1; if (!ok1) return null; await page.locator(`#search-results li[data-id="${id}"]`).click(); await page.waitForTimeout(250); return await page.locator('#panel-body').innerText(); };
  const sel = await open('Radja Seleman', 'H:RADJA_SELEMAN_1673');
  const zir = await open('Ziridie', 'H:ZIRIDIE_WAMACHA_RADJE_1673');
  const zey = await open('Zeychie', 'H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673');
  await page.locator('#search').fill('');
  ok('V-90 glosa peneliti (Sulaiman; Ziridie(?) Warmansyah Radja) berlabel hipotesis peneliti; rantai Bandara berlabel usulan asisten riset, bukan sisi kerabat',
    !!sel && !!zir && !!zey && /Raja Sulaiman/.test(sel) && /hipotesis peneliti/i.test(sel) && /KANDIDAT saja/.test(sel) &&
    /Ziridie\(\?\) Warmansyah Radja/.test(zir) && /tanda tanya dari peneliti/.test(zir) &&
    /usulan asisten riset/i.test(zey) && /bukan sisi kerabat/i.test(zey) && /Quitchil/.test(zey),
    `sel=${!!sel} zir=${!!zir} zey=${!!zey}`);
}
await page.locator('#search').fill('Ardimant'); await page.waitForTimeout(150);
ok('V-17 pencarian menemukan Ardimantchie', (await page.locator('#search-results li[data-id="H:ARDIMANTCHIE_1680"]').count()) === 1);
await page.keyboard.press('Enter'); await page.waitForTimeout(300);
ok('V-18 Enter pada pencarian membuka bukti DR1680', /DR1680 · baris 7517–7518/.test(await page.locator('#panel-body').innerText()));
await page.locator('#title-nav button[data-id="TITLE:ACHMET_CHIA_MINANGKABAU"]').click(); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-19 garis Achmet-chia: glosa peneliti Ahmad Syah + Wells sekunder', /Glosa peneliti: Ahmad Syah/.test(p) && /Sekunder/.test(p) && /Kathirithamby-Wells 1976/.test(p) && /hlm\. 73/.test(p), p.slice(0, 160).replace(/\n+/g, ' | '));
await page.goto(URL0 + '?tanpabantuan=1&fokus=H:KEYSER_LAMA_1679'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-20 Keyser lama 1679 disandingkan dengan Wells (Ahmad Syah wafat 1676, Raja Alam diperebutkan)', /Ahmad Syah, ruler at Pagar Ruyung/.test(p) && /sejalan dengan sumber primer/.test(p) && /geadopteerden soon/.test(p));
await page.locator('#search').fill('Bonga'); await page.waitForTimeout(150); await page.keyboard.press('Enter'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-21 tempat Bonga Passan: glosa + Wells Sri Nara kepala Bunga Pasang', /Bungo Pasang/.test(p) && /Sri Nara, the influential chief of Bunga Pasang/.test(p));
if (webgl) {
  const camA = await page.evaluate(() => 1); await page.locator('[data-preset="miring"]').click(); await page.waitForTimeout(200);
  ok('V-22 tombol sudut pandang Miring aktif', await page.locator('[data-preset="miring"]').evaluate((b) => b.classList.contains('active')));
  const before = await page.locator('.label.holder:visible').count();
  await page.locator('#btn-names').click(); await page.waitForTimeout(200);
  const after = await page.locator('.label.holder:visible').count();
  ok('V-23 "Semua nama" menampilkan nama seluruh pemegang', after === 356 && after > before, `sebelum=${before} sesudah=${after}`);
  await page.keyboard.press('ArrowRight'); await page.waitForTimeout(100);
  ok('V-24 tombol panah mengganti tahun', /tahun=/.test(page.url()));
  await page.screenshot({ path: SHOTS + '/adat_nav.png' });
}

// lapisan atestasi nama (roster 1628-1681)
await page.goto(URL0 + '?tanpabantuan=1'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
ok('V-25 statistik memuat 720 atestasi nama', /720 atestasi nama/.test(await page.locator('#stats').innerText()), await page.locator('#stats').innerText());
for (const [q, rx, id] of [['Tanckas', /DR1647-1648/, 'V-26 Raja Tancas (radja Tanckas) ditemukan, bukti DR1647-1648'], ['Ahhmad', /DR1679/, 'V-27 Sulthan Ahhmadschaah ditemukan, bukti DR1679'], ['Siry Nar', /Sill|Selid|Salid/i, 'V-28 Siry Nara ditemukan dengan tempat Sillida/Salida']]) {
  await page.locator('#search').fill(q); await page.waitForTimeout(150);
  const n = await page.locator('#search-results li[data-id]').count();
  await page.keyboard.press('Enter'); await page.waitForTimeout(300);
  const t = await page.locator('#panel-body').innerText();
  ok(id, n > 0 && rx.test(t) && /Atestasi nama|pemegang/i.test(t), `hasil=${n} | ` + t.slice(0, 100).replace(/\n+/g, ' | '));
}
await page.locator('#year').fill('1663'); await page.locator('#year').dispatchEvent('input'); await page.locator('#btn-yearlist').click(); await page.waitForTimeout(200);
const yl = await page.locator('#panel-body').innerText();
ok('V-29 daftar tahun 1663 menampilkan nama per kelompok', /Tahun 1663/.test(yl) && /atestasi nama/.test(yl) && /Padang, Priaman, Tiku, Barus/.test(yl), yl.slice(0, 120).replace(/\n+/g, ' | '));
if (webgl) {
  await page.locator('.filters summary').click(); await page.locator('[data-layer="ATTEST"]').uncheck(); await page.waitForTimeout(150);
  ok('V-30 penyaring atestasi menyembunyikan lapisan', await page.evaluate(() => !window.adatViz.state.layers.has('ATTEST')));
  await page.locator('[data-layer="ATTEST"]').check();
  await page.screenshot({ path: SHOTS + '/adat_atestasi.png' });
}

// tempat: lokasi penguasa lokal pada ranji
await page.goto(URL0 + '?tanpabantuan=1'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
ok('V-31 daftar Tempat di panel kiri memuat Sillida, Cottatenga, Menjuta, Bonga Passan', (await page.locator('#place-nav button').allInnerTexts()).join('|').match(/Sillida.*Menjuta|Menjuta.*Sillida/s) !== null && (await page.locator('#place-nav button[data-id="PLACE:COTTATENGA"]').count()) === 1 && (await page.locator('#place-nav button[data-id="PLACE:BONGA_PASSAN"]').count()) === 1);
await page.locator('#place-nav button[data-id="PLACE:SILLIDA"]').click(); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-32 panel tempat Sillida: nama per tahun memuat Siry Nara dan frasa kedudukan', /Sillida/.test(p) && /Siry Nara|Sire Nar|Sirre Nar/i.test(p) && /↳/.test(p) && /Nama per tahun/.test(p), p.slice(0, 140).replace(/\n+/g, ' | '));
await page.locator('#place-nav button[data-id="PLACE:COTTATENGA"]').click(); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-33 panel tempat Cottatenga: glosa Koto Tangah (hipotesis), Poety, dan Wells 1970 Kota Tenga', /Koto Tangah/.test(p) && /hipotesis peneliti/.test(p) && /Poet/i.test(p) && /collusion with the rebel leaders of Kota Tenga/.test(p) && /JMBRAS/.test(p), p.slice(0, 140).replace(/\n+/g, ' | '));
await page.goto(URL0 + '?tanpabantuan=1&fokus=H:POETI_1677'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-34 panel pemegang Poeti 1677 menampilkan tempat Cottatenga yang bisa diklik', /Tempat\s*Cottatenga/.test(p));
await page.locator('#panel-body a[data-focus="PLACE:COTTATENGA"]').first().click(); await page.waitForTimeout(300);
ok('V-35 klik tempat membuka panel tempat', /tempat/.test(await page.locator('#panel-body h2').innerText()));
await page.goto(URL0 + '?tanpabantuan=1&fokus=W70-IDENTITY'); await page.waitForTimeout(100);
await page.goto(URL0 + '?tanpabantuan=1&fokus=H:JDP_PRETENDER_1686'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-36 pretender 1686: Wells 1970 menyebut Ahmad Shah ibn Iskandar = Yang di-Pertuan Raja Sakti (tafsir Wells)', /Ahmad Shah ibn Iskandar/.test(p) && /JMBRAS/.test(p) && /tafsir Wells/.test(p), p.slice(0, 100).replace(/\n+/g, ' | '));
await page.goto(URL0 + '?tanpabantuan=1&fokus=K:KEYSER_NEVE_1679'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-37 sisi neve 1679: Wells 1970 putra atau kemenakan dari pihak ibu', /maternal nephew/.test(p) && /JMBRAS/.test(p));

// mode klaster tempat
if (webgl) {
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(700);
  ok('V-38 mode klaster aktif lewat URL', await page.evaluate(() => window.adatViz.state.mode === 'cluster') && /mode=klaster/.test(page.url()));
  const cards = await page.locator('.label.card:not(.al)').count();
  ok('V-39 kartu klaster tahun 1663 (satu per tempat, tidak bertumpuk per nama)', cards >= 5 && cards <= 18, 'kartu=' + cards);
  const noHolderLabels = await page.locator('.label.holder:visible').count();
  const multi = await page.locator('.label.card br').count();
  ok('V-39b kartu ringkas (nama tempat dan jumlah, tanpa daftar nama bertumpuk)', multi === 0);
  ok('V-40 mode klaster tidak menampilkan label per nama yang bertumpuk', noHolderLabels === 0, 'label nama=' + noHolderLabels);
  const measureClusterCards = (requiredAl = []) => page.evaluate((reqAl) => {
    const stage = document.getElementById('stage').getBoundingClientRect();
    const els = [...document.querySelectorAll('.label.card')];
    const items = els.map((e) => {
      const st = getComputedStyle(e);
      const r = e.getBoundingClientRect();
      const vis = st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
      const clip = vis && e.scrollWidth > e.clientWidth;
      return {
        text: e.textContent.trim(), al: e.classList.contains('al'), py: e.classList.contains('place-year'),
        vis, clip, sw: e.scrollWidth, cw: e.clientWidth,
        left: r.left, right: r.right, top: r.top, bottom: r.bottom
      };
    });
    const visible = items.filter((x) => x.vis);
    const pairs = [];
    for (let i = 0; i < visible.length; i++) {
      for (let j = i + 1; j < visible.length; j++) {
        const a = visible[i], b = visible[j];
        if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) {
          pairs.push(`${a.text} × ${b.text}`);
        }
      }
    }
    const rulerRects = [...document.querySelectorAll('.ruler-item')]
      .filter((e) => e.style.display !== 'none')
      .map((e) => e.getBoundingClientRect());
    let rulerHit = 0;
    let outOfStage = 0;
    for (const x of visible) {
      if (x.left < stage.left - 1 || x.right > stage.right + 1 || x.top < stage.top - 1 || x.bottom > stage.bottom + 1) outOfStage++;
      if (rulerRects.some((rr) => x.left < rr.right - 1 && rr.left < x.right - 1 && x.top < rr.bottom - 1 && rr.top < x.bottom - 1)) rulerHit++;
    }
    const clippedItems = visible.filter((x) => x.clip);
    const missingAl = reqAl.filter((t) => !visible.some((x) => x.al && x.text === t));
    return {
      total: items.length, visible: visible.length, placeYears: visible.filter((x) => x.py).length,
      overlap: pairs.length, sample: pairs.slice(0, 6), rulerHit, outOfStage, missingAl,
      clipped: clippedItems.length, clippedSample: clippedItems.slice(0, 4).map((x) => `${x.text.slice(0, 28)} (${x.sw}>${x.cw})`)
    };
  }, requiredAl);
  const cardOverlap = await measureClusterCards(['1663 klaim asal-usul', '1663 permusuhan', '1663 persekutuan', '1662 pengungsian']);
  ok('V-62 mode klaster 1663: label kartu dan label aliansi tidak saling menimpa', cardOverlap.visible === cardOverlap.total && cardOverlap.total >= 17 && cardOverlap.overlap === 0 && cardOverlap.missingAl.length === 0,
    `tampak=${cardOverlap.visible}/${cardOverlap.total} tumpang=${cardOverlap.overlap}` + (cardOverlap.sample.length ? ' [' + cardOverlap.sample.join('; ') + ']' : '') + (cardOverlap.missingAl.length ? ' hilang=' + cardOverlap.missingAl.join(',') : ''));
  ok('V-63 mode klaster 1663: label kartu/aliansi tidak menimpa penggaris wilayah dan tetap dalam bidang tampilan', cardOverlap.rulerHit === 0 && cardOverlap.outOfStage === 0,
    `kenaPenggaris=${cardOverlap.rulerHit} luarBidang=${cardOverlap.outOfStage}`);
  await page.screenshot({ path: SHOTS + '/adat_klaster.png' });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1667'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(600);
  const cardOverlap67 = await measureClusterCards(['1667 permusuhan', '1667 rencana (tidak terwujud)', '1663 klaim asal-usul', '1663 persekutuan']);
  ok('V-64 mode klaster 1667: label kartu dan label aliansi tidak saling menimpa', cardOverlap67.visible === cardOverlap67.total && cardOverlap67.total >= 26 && cardOverlap67.overlap === 0 && cardOverlap67.missingAl.length === 0 && cardOverlap67.rulerHit === 0 && cardOverlap67.outOfStage === 0,
    `tampak=${cardOverlap67.visible}/${cardOverlap67.total} tumpang=${cardOverlap67.overlap} kenaPenggaris=${cardOverlap67.rulerHit} luarBidang=${cardOverlap67.outOfStage}`);
  await page.locator('[data-mode="title"]').click(); await page.waitForTimeout(300);
  ok('V-41 kembali ke mode garis gelar', await page.evaluate(() => window.adatViz.state.mode === 'title'));
  await page.keyboard.press('k'); await page.waitForTimeout(300);
  ok('V-42 tombol K berganti mode', await page.evaluate(() => window.adatViz.state.mode === 'cluster'));
  await page.locator('#place-nav button[data-id="PLACE:SILLIDA"]').click(); await page.waitForTimeout(400);
  ok('V-43 pilih tempat pada mode klaster memunculkan kartu per tahun', (await page.locator('.label.card').count()) >= 5, 'kartu=' + (await page.locator('.label.card').count()));
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&fokus=PLACE:SILLIDA'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(600);
  const silCards = await measureClusterCards();
  ok('V-65 fokus PLACE:SILLIDA di mode klaster: kartu tahunan tidak terpotong dan tidak saling menimpa',
    silCards.visible === silCards.total && silCards.placeYears >= 18 && silCards.clipped === 0 && silCards.overlap === 0 && silCards.rulerHit === 0 && silCards.outOfStage === 0,
    `kartu=${silCards.placeYears} terpotong=${silCards.clipped} tumpang=${silCards.overlap} penggaris=${silCards.rulerHit} luar=${silCards.outOfStage}` + (silCards.clippedSample.length ? ' [' + silCards.clippedSample.join('; ') + ']' : ''));
  await page.screenshot({ path: SHOTS + '/adat_klaster_sillida.png' });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&fokus=PLACE:INDRAPURA'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(600);
  const indCards = await measureClusterCards();
  ok('V-66 fokus PLACE:INDRAPURA di mode klaster: kartu tahunan tidak terpotong dan tidak saling menimpa',
    indCards.visible === indCards.total && indCards.placeYears >= 24 && indCards.clipped === 0 && indCards.overlap === 0 && indCards.rulerHit === 0 && indCards.outOfStage === 0,
    `kartu=${indCards.placeYears} terpotong=${indCards.clipped} tumpang=${indCards.overlap} penggaris=${indCards.rulerHit} luar=${indCards.outOfStage}` + (indCards.clippedSample.length ? ' [' + indCards.clippedSample.join('; ') + ']' : ''));
  await page.screenshot({ path: SHOTS + '/adat_klaster_indrapura.png' });
  const measureLayoutRotation = () => page.evaluate(async () => {
    const st = window.adatViz.layoutStats;
    st.runs = 0; st.totalMs = 0; st.maxMs = 0; st.lastMs = 0;
    const presets = ['samping', 'miring', 'depan'];
    const samples = [];
    for (let i = 0; i < 30; i++) {
      const prevRuns = st.runs;
      window.adatViz.preset(presets[i % 3]);
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      if (st.runs > prevRuns) samples.push(st.lastMs);
    }
    const sorted = [...samples].sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    const medianMs = sorted.length ? (sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2) : 0;
    const avgMs = st.runs ? st.totalMs / st.runs : 0;
    return { runs: st.runs, totalMs: st.totalMs, maxMs: st.maxMs, lastMs: st.lastMs, items: st.items, avgMs, medianMs };
  });
  // Hasil ukur pertama (2026-12-09; Apple M2 Pro 10-core, Chrome headless SwiftShader, nice, load avg 3.61 / 5.11 / 4.89):
  // - PLACE:INDRAPURA (36 item, 30 putaran): runs=30, median=1.30 ms, avg=1.48 ms, max=3.00 ms (4x median = 5.20 ms)
  // - tahun=1663      (29 item, 30 putaran): runs=30, median=0.75 ms, avg=0.95 ms, max=2.80 ms (4x median = 3.00 ms)
  // Batas lulus V-67 = max(4 * median_ukur_pertama, 50) = max(5.20, 50) = 50 ms (maxMs <= 16 ms -> cabang tanpa optimasi).
  const LAYOUT_MAX_MS_LIMIT = 50;
  const perfIndrapura = await measureLayoutRotation();
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(500);
  const perf1663 = await measureLayoutRotation();
  ok('V-67 waktu tata letak label klaster (30 putaran kamera Indrapura & 1663) di bawah batas',
    perfIndrapura.runs >= 30 && perf1663.runs >= 30 && perfIndrapura.maxMs <= LAYOUT_MAX_MS_LIMIT && perf1663.maxMs <= LAYOUT_MAX_MS_LIMIT,
    `INDRAPURA(runs=${perfIndrapura.runs}, items=${perfIndrapura.items}, max=${perfIndrapura.maxMs.toFixed(2)}ms, avg=${perfIndrapura.avgMs.toFixed(2)}ms, med=${perfIndrapura.medianMs.toFixed(2)}ms) | ` +
    `1663(runs=${perf1663.runs}, items=${perf1663.items}, max=${perf1663.maxMs.toFixed(2)}ms, avg=${perf1663.avgMs.toFixed(2)}ms, med=${perf1663.medianMs.toFixed(2)}ms) <= ${LAYOUT_MAX_MS_LIMIT}ms`);
}

// relasi politik dan analisis
await page.goto(URL0 + '?tanpabantuan=1&fokus=R7-010'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
p = await page.locator('#panel-body').innerText();
ok('V-44 panel atestasi 1659: relasi politik bermusuhan terhadap Aceh dengan sinyal tertulis dan dasar kutipan', /Relasi politik/.test(p) && /ANTI_ACEH/.test(p) && /affvallen|affgevallen|wilde affvallen/i.test(p), p.slice(0, 160).replace(/\n+/g, ' | '));
await page.locator('#btn-analysis').click(); await page.waitForTimeout(200);
p = await page.locator('#panel-body').innerText();
ok('V-45 analisis politik: tabel empat periode, catatan hipotesis dan caveat surat 1664', /Analisis politik/.test(p) && /<1660/.test(p) && /1660-1663/.test(p) && /1670-1681/.test(p) && /hipotesis/i.test(p) && /surat 1664/i.test(p), p.slice(0, 120).replace(/\n+/g, ' | '));
if (webgl) {
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(700);
  const nl = await page.evaluate(() => window.adatViz.state.mode === 'cluster');
  ok('V-46 mode klaster 1663 aktif dan layar tergambar tanpa galat', nl);
  await page.screenshot({ path: SHOTS + '/adat_klaster_politik.png' });
}

// struktur aliansi
await page.goto(URL0 + '?tanpabantuan=1'); await page.waitForFunction(() => document.body.dataset.ready === '1');
await page.locator('#btn-analysis').click(); await page.waitForTimeout(200);
p = await page.locator('#panel-body').innerText();
ok('V-47 analisis memuat struktur aliansi (Songypagou) dan celah bukti Sungai Pagu-Indrapura', /Struktur aliansi/.test(p) && /Songypagouers/.test(p) && /Belum ada bukti/.test(p) && /Sungai Pagu dengan Indrapura/.test(p), p.slice(0, 80).replace(/\n+/g, ' | '));
if (webgl) {
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(600);
  const n = await page.locator('.label.card.al').count();
  ok('V-48 mode klaster menampilkan label aliansi struktural (12)', n === 12, 'n=' + n);
  await page.locator('.label.card.al').filter({ hasText: '1663 klaim asal-usul' }).first().click(); await page.waitForTimeout(200);
  p = await page.locator('#panel-body').innerText();
  ok('V-49 klik label aliansi menampilkan kutipan primer Songypagouers dan lokator', /Songypagouers/.test(p) && /primer/i.test(p) && /baris 4512|baris 4513/.test(p), p.slice(0, 120).replace(/\n+/g, ' | '));
  await page.screenshot({ path: SHOTS + '/adat_klaster_aliansi.png' });
}

await page.goto(URL0 + '?tanpabantuan=1&fokus=PLACE:BANDAR_X'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-50 panel Bandar X memuat glosa peneliti (Langkitan, Air Haji, Surantiah) berlabel hipotesis', /Langkitan/.test(p) && /Air Haji/.test(p) && /Surantiah/.test(p) && /hipotesis/i.test(p), p.slice(0, 80).replace(/\n+/g, ' | '));
await page.goto(URL0 + '?tanpabantuan=1&fokus=PLACE:BONGA_PASSAN'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-51 Bonga Passan: penyebutan menurut tempat (bukan gelar/nama kecil)', /Raja Bungo Pasang/.test(p) && /penyebutan menurut tempat/.test(p) && /bukan gelar/.test(p), p.slice(0, 80).replace(/\n+/g, ' | '));

await page.goto(URL0 + '?tanpabantuan=1&fokus=R6-054'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-52 Radja Tanckas: penempatan Priaman berlabel hipotesis peneliti', /Tempat ditetapkan peneliti/.test(p) && /Priamon/.test(p), p.slice(0, 100).replace(/\n+/g, ' | '));
await page.locator('#btn-analysis').click(); await page.waitForTimeout(200);
p = await page.locator('#panel-body').innerText();
ok('V-53 analisis memuat celah bukti pergerakan Tigablas Kota ke Bayang dan perang Bayang 1663', /Tigablas Kota/.test(p) && /Belum ada bukti/.test(p) && /Bayang/.test(p), p.slice(0, 60));

// geser kiri-kanan dan penggaris nama wilayah
if (webgl) {
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(700);
  const x0 = await page.evaluate(() => window.adatViz.targetX());
  await page.locator('#btn-pan-right').click(); await page.waitForTimeout(200);
  const x1 = await page.evaluate(() => window.adatViz.targetX());
  await page.locator('#btn-pan-left').click(); await page.locator('#btn-pan-left').click(); await page.waitForTimeout(200);
  const x2 = await page.evaluate(() => window.adatViz.targetX());
  ok('V-54 tombol Geser kanan/kiri menggeser pandangan', x1 > x0 + 5 && x2 < x1 - 15, `x0=${x0.toFixed(1)} x1=${x1.toFixed(1)} x2=${x2.toFixed(1)}`);
  await page.keyboard.press('d'); await page.waitForTimeout(150);
  const x3 = await page.evaluate(() => window.adatViz.targetX());
  ok('V-55 tombol D menggeser ke kanan; tahun tidak berubah', x3 > x2 + 5 && (await page.evaluate(() => window.adatViz.state.year)) === 1663, `x3=${x3.toFixed(1)}`);
  const names = await page.evaluate(() => window.adatViz.rulerNames());
  const box = await page.locator('#place-ruler').boundingBox(); const stage = await page.locator('#stage').boundingBox();
  ok('V-56 penggaris nama wilayah di atas layar memuat banyak nama tempat', names.length >= 8 && box.y <= stage.y + 2 && box.height <= 120, names.length + ' nama: ' + names.slice(0, 6).join(', '));
  const rects = await page.$$eval('.ruler-item', (els) => els.filter((e) => e.style.display !== 'none').map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.right, Math.round(r.top)]; }));
  let overlap = 0; for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) if (rects[i][2] === rects[j][2] && rects[i][0] < rects[j][1] - 1 && rects[j][0] < rects[i][1] - 1) overlap++;
  ok('V-57 nama pada penggaris tidak saling menimpa', overlap === 0, 'tumpang tindih=' + overlap);
  await page.screenshot({ path: SHOTS + '/adat_penggaris.png' });
}

await page.goto(URL0 + '?tanpabantuan=1&fokus=PLACE:BANDAR_X'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-58 panel Bandar X memuat empat kursi bergloss dan rantai membawahi', /Raja Palangai/.test(p) && /Raja Bungo Pasang/.test(p) && /Raja Air Haji/.test(p) && /berada di bawah/.test(p) && /asal-usul wilayah/.test(p), p.slice(0, 80).replace(/\n+/g, ' | '));
await page.locator('#btn-analysis').click(); await page.waitForTimeout(200);
p = await page.locator('#panel-body').innerText();
ok('V-59 analisis memuat gelar lintas tempat dengan peringatan (Jang de Pertuan, Samporna)', /lebih dari satu tempat/.test(p) && /Jang de Pertuan/.test(p) && /Samporna/.test(p) && /belum membuktikan/.test(p), p.slice(0, 60));

await page.locator('#btn-analysis').click(); await page.waitForTimeout(200);
p = await page.locator('#panel-body').innerText();
ok('V-60 analisis memuat bentuk jabatan/gelar umum (Poety, Maradja, Moeda) dengan peringatan', /jabatan\/gelar umum/.test(p) && /Poety/.test(p) && /Maradja/.test(p) && /Moeda \(muda\)/.test(p) && /Jangan ditautkan/.test(p), p.slice(0, 60));

await page.goto(URL0 + '?tanpabantuan=1&fokus=PLACE:MINANGKABAU'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(300);
p = await page.locator('#panel-body').innerText();
ok('V-61 panel Minangkabau memuat Basa Ampek Balai, rantau Titah ke Bayang, gloss Sungai Tarab dan label tradisi', /Basa Ampek Balai/.test(p) && /Bandaharo/.test(p) && /rantau \(ruang pengaruh\)/.test(p) && /Bayang nan Tujuh/.test(p) && /Sungai Tarab/.test(p) && /overlevering/i.test(p), p.slice(0, 80).replace(/\n+/g, ' | '));
const body = await page.locator('body').innerText();
ok('V-14 tidak ada klaim identitas terkonfirmasi', !/identitas\s*:?\s*(terkonfirmasi|dikonfirmasi)\b|\bCONFIRMED\b/i.test(body.replace(/tidak ada identitas yang dikonfirmasi/gi, '')) && await page.evaluate(() => window.adatViz.state.data.holders.every((h) => h.identity_status === 'UNRESOLVED')));
// layar sempit
await page.setViewportSize({ width: 390, height: 844 }); await page.waitForTimeout(300);
const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
ok('V-15 layar ponsel tanpa gulir horizontal halaman', overflow <= 1, 'overflow=' + overflow);

// lapisan Jabatan negara (Bendahara per kerajaan)
await page.setViewportSize({ width: 1440, height: 900 });
await page.goto(URL0 + (webgl ? '?tanpabantuan=1&mode=klaster&tahun=1663' : '?tanpabantuan=1'));
await page.waitForFunction(() => document.body.dataset.ready === '1');
await page.waitForTimeout(webgl ? 600 : 200);
const btnOffices = page.locator('#btn-offices');
const hasBtnOffices = (await btnOffices.count()) === 1 && /Jabatan negara/.test(await btnOffices.innerText());
let officesOpen = false;
if (hasBtnOffices) {
  await btnOffices.click();
  await page.waitForTimeout(300);
  officesOpen = await page.locator('#offices-host').isVisible().catch(() => false);
}
const WANT_WARN = 'Hipotesis kerja: Melaka sebagai acuan bersama belum terbukti oleh sumber yang dibaca. Sejarah Melayu adalah teks tradisi yang disusun belakangan, bukan bukti sezaman. Gelar dan nama sering tertukar pada tanda tangan kontrak (catatan editor CD2).';
if (officesOpen) {
  const offInfo = await page.evaluate(() => {
    const host = document.getElementById('offices-host');
    const warn = document.getElementById('offices-warning');
    const warnRect = warn ? warn.getBoundingClientRect() : null;
    const grp = (cls) => {
      const el = host.querySelector(`[data-evidence-class="${cls}"]`);
      if (!el) return null;
      const cs = getComputedStyle(el);
      return { text: el.innerText, count: el.querySelectorAll('.office-entry').length, color: cs.borderTopColor || cs.borderLeftColor || cs.backgroundColor };
    };
    const badges = host.querySelectorAll('.office-badge-note').length;
    const svgs = host.querySelectorAll('svg, line, path').length;
    const linksToForbidden = [...host.querySelectorAll('a, button')].filter((x) => /SIRY_NARA|BASA_BANDAHARO|Sungai Tarab/i.test((x.dataset.focus || '') + ' ' + x.textContent)).length;
    return {
      text: host.innerText,
      warnText: warn ? warn.innerText.trim() : '',
      warnVisible: !!(warnRect && warnRect.height > 0 && warnRect.top >= 0 && warnRect.bottom <= window.innerHeight),
      sez: grp('SEZAMAN'),
      trad: grp('TRADISI'),
      sek: grp('SEKUNDER'),
      badges,
      svgs,
      linksToForbidden
    };
  });
  await page.locator('#offices-host .office-entry[data-office-id="BM01"]').click();
  await page.waitForTimeout(200);
  const panelAfterClick = await page.locator('#panel-body').innerText();
  const warnStillVisible = await page.locator('#offices-warning').isVisible();
  const distinctColors = new Set([offInfo.sez?.color, offInfo.trad?.color, offInfo.sek?.color].filter(Boolean)).size === 3;
  // 38/5/7 (5 catatan) -> 36/5/9 (6 catatan): BM02 (catatan editor GM IV) dan BM12 (catatan editor CD3) dipindah ke SEKUNDER seperti CM25
  ok('V-68 tombol "Jabatan negara" membuka lapisan dengan tiga kelompok bukti (36/5/9), kotak peringatan persis, dan klik entri membuka panel bukti',
    hasBtnOffices && officesOpen &&
    /Sezaman \(VOC\/CD\)/.test(offInfo.sez?.text || '') && offInfo.sez?.count === 36 && /\b36\b/.test(offInfo.sez?.text || '') &&
    /Tradisi \(Sejarah Melayu\)/.test(offInfo.trad?.text || '') && offInfo.trad?.count === 5 && /\b5\b/.test(offInfo.trad?.text || '') &&
    /Literatur sekunder \(Winstedt 1953; Lombard; catatan editor\)/.test(offInfo.sek?.text || '') && offInfo.sek?.count === 9 && /\b9\b/.test(offInfo.sek?.text || '') &&
    distinctColors && offInfo.badges === 6 &&
    offInfo.warnText === WANT_WARN && offInfo.warnVisible && warnStillVisible &&
    /Dato bandara/i.test(panelAfterClick) && /CD2\.md|baris 4162/.test(panelAfterClick),
    `sez=${offInfo.sez?.count} trad=${offInfo.trad?.count} sek=${offInfo.sek?.count} badges=${offInfo.badges} colors=${distinctColors} warn=${offInfo.warnText === WANT_WARN}`);
  ok('V-69 tidak ada elemen lapisan Jabatan negara yang memuat kata terlarang atau garis/tautan terlarang',
    !/berasal dari|diturunkan|meniru/i.test(offInfo.text) && offInfo.svgs === 0 && offInfo.linksToForbidden === 0,
    `svgs=${offInfo.svgs} forbiddenLinks=${offInfo.linksToForbidden}`);
  await page.screenshot({ path: SHOTS + '/adat_jabatan_negara_1440.png' });
  const deskOverlap = await page.evaluate(() => {
    const host = document.getElementById('offices-host');
    const hr = host.getBoundingClientRect();
    const labels = [...document.querySelectorAll('.label.card, .ruler-item')].filter((e) => {
      const st = getComputedStyle(e); const r = e.getBoundingClientRect();
      return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
    });
    let overlap = 0;
    for (const el of labels) {
      const r = el.getBoundingClientRect();
      if (hr.left < r.right - 1 && r.left < hr.right - 1 && hr.top < r.bottom - 1 && r.top < hr.bottom - 1) overlap++;
    }
    return { overlap, labels: labels.length };
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(300);
  const mob = await page.evaluate(() => {
    const overflow = document.documentElement.scrollWidth - document.documentElement.clientWidth;
    const host = document.getElementById('offices-host');
    const warn = document.getElementById('offices-warning');
    const hr = host.getBoundingClientRect();
    const wr = warn.getBoundingClientRect();
    const cardsOverflow = [...host.querySelectorAll('.office-kingdom-card, .office-entry')].filter((c) => c.scrollWidth > c.clientWidth + 1).length;
    return { overflow, hostVis: hr.width > 0 && hr.height > 0 && hr.right <= 391, warnVis: wr.width > 0 && wr.height > 0 && wr.right <= 391, cardsOverflow };
  });
  await page.screenshot({ path: SHOTS + '/adat_jabatan_negara_390.png' });
  ok('V-70 lapisan Jabatan negara tidak menimpa label klaster (0 tumpang-tindih) dan tampil benar pada lebar 390 px',
    deskOverlap.overlap === 0 && mob.overflow <= 1 && mob.hostVis && mob.warnVis && mob.cardsOverflow === 0,
    `tumpang=${deskOverlap.overlap} (label=${deskOverlap.labels}) overflow390=${mob.overflow} cardsOverflow=${mob.cardsOverflow}`);
} else {
  ok('V-68 tombol "Jabatan negara" membuka lapisan dengan tiga kelompok bukti (36/5/9), kotak peringatan persis, dan klik entri membuka panel bukti', false, 'tombol/lapisan Jabatan negara belum ada');
  ok('V-69 tidak ada elemen lapisan Jabatan negara yang memuat kata terlarang atau garis/tautan terlarang', false, 'lapisan Jabatan negara belum ada');
  ok('V-70 lapisan Jabatan negara tidak menimpa label klaster (0 tumpang-tindih) dan tampil benar pada lebar 390 px', false, 'lapisan Jabatan negara belum ada');
}

// mode klaster di layar ponsel (360-412 px dan miring 844x390)
if (webgl) {
  const measureMobileCluster = async (width, height, query, shotPath = null) => {
    await page.setViewportSize({ width, height });
    await page.goto(URL0 + query);
    await page.waitForFunction(() => document.body.dataset.ready === '1');
    await page.waitForTimeout(600);
    if (shotPath) await page.locator('#stage').screenshot({ path: shotPath });
    return page.evaluate(() => {
      const stage = document.getElementById('stage').getBoundingClientRect();
      const els = [...document.querySelectorAll('.label.card')];
      const items = els.map((e) => {
        const st = getComputedStyle(e);
        const r = e.getBoundingClientRect();
        const vis = st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
        const clip = vis && e.scrollWidth > e.clientWidth;
        return { text: e.textContent.trim(), vis, clip, left: r.left, right: r.right, top: r.top, bottom: r.bottom };
      });
      const visible = items.filter((x) => x.vis);
      let overlap = 0;
      for (let i = 0; i < visible.length; i++) {
        for (let j = i + 1; j < visible.length; j++) {
          const a = visible[i], b = visible[j];
          if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlap++;
        }
      }
      const rulerRects = [...document.querySelectorAll('.ruler-item')]
        .filter((e) => e.style.display !== 'none')
        .map((e) => e.getBoundingClientRect());
      let rulerHit = 0;
      let outOfStage = 0;
      for (const x of visible) {
        if (x.left < stage.left - 1 || x.right > stage.right + 1 || x.top < stage.top - 1 || x.bottom > stage.bottom + 1) outOfStage++;
        if (rulerRects.some((rr) => x.left < rr.right - 1 && rr.left < x.right - 1 && x.top < rr.bottom - 1 && rr.top < x.bottom - 1)) rulerHit++;
      }
      const clipped = visible.filter((x) => x.clip).length;
      const pageOverflow = document.documentElement.scrollWidth - window.innerWidth;
      const maxMs = window.adatViz?.layoutStats?.maxMs || 0;
      return {
        total: items.length, visible: visible.length, overlap, outOfStage, rulerHit, clipped, pageOverflow, maxMs,
        pass: visible.length === items.length && items.length > 0 && overlap === 0 && outOfStage === 0 && rulerHit === 0 && clipped === 0 && pageOverflow <= 1
      };
    });
  };
  const fmtMob = (lbl, m) => `${lbl}(${m.visible}/${m.total} ov=${m.overlap} out=${m.outOfStage} rul=${m.rulerHit} clip=${m.clipped} hs=${m.pageOverflow} maxMs=${m.maxMs.toFixed(1)})`;

  const m390_1663 = await measureMobileCluster(390, 844, '?tanpabantuan=1&mode=klaster&tahun=1663', SHOTS + '/adat_klaster_390_1663.png');
  const m390_1667 = await measureMobileCluster(390, 844, '?tanpabantuan=1&mode=klaster&tahun=1667');
  const m390_ind = await measureMobileCluster(390, 844, '?tanpabantuan=1&mode=klaster&fokus=PLACE:INDRAPURA', SHOTS + '/adat_klaster_390_indrapura.png');
  const m390_sil = await measureMobileCluster(390, 844, '?tanpabantuan=1&mode=klaster&fokus=PLACE:SILLIDA');
  ok('V-71 mode klaster pada 390x844 (1663, 1667, INDRAPURA, SILLIDA): semua label tampak, 0 tumpang-tindih, 0 luar bidang, 0 penggaris, 0 terpotong, 0 gulir horizontal',
    m390_1663.pass && m390_1667.pass && m390_ind.pass && m390_sil.pass,
    [fmtMob('1663', m390_1663), fmtMob('1667', m390_1667), fmtMob('IND', m390_ind), fmtMob('SIL', m390_sil)].join(' | '));

  const m360_1663 = await measureMobileCluster(360, 740, '?tanpabantuan=1&mode=klaster&tahun=1663');
  const m360_ind = await measureMobileCluster(360, 740, '?tanpabantuan=1&mode=klaster&fokus=PLACE:INDRAPURA');
  const m844_1663 = await measureMobileCluster(844, 390, '?tanpabantuan=1&mode=klaster&tahun=1663', SHOTS + '/adat_klaster_844x390_1663.png');
  const m844_ind = await measureMobileCluster(844, 390, '?tanpabantuan=1&mode=klaster&fokus=PLACE:INDRAPURA', SHOTS + '/adat_klaster_844x390_indrapura.png');
  ok('V-72 mode klaster pada 360x740 dan 844x390 (1663, INDRAPURA): semua label tampak, 0 tumpang-tindih, 0 luar bidang, 0 penggaris, 0 terpotong, 0 gulir horizontal',
    m360_1663.pass && m360_ind.pass && m844_1663.pass && m844_ind.pass,
    [fmtMob('360-1663', m360_1663), fmtMob('360-IND', m360_ind), fmtMob('844-1663', m844_1663), fmtMob('844-IND', m844_ind)].join(' | '));

  const checkClickable = async (query) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(URL0 + query);
    await page.waitForFunction(() => document.body.dataset.ready === '1');
    await page.waitForTimeout(500);
    return page.evaluate(() => {
      const sels = ['#btn-pan-left', '#btn-pan-right', '#pan-slider', '[data-mode="title"]', '[data-mode="cluster"]', '#btn-prev', '#btn-next', '#year'];
      const bad = [];
      for (const sel of sels) {
        const el = document.querySelector(sel);
        if (!el) { bad.push(sel + ':missing'); continue; }
        el.scrollIntoView({ block: 'center', inline: 'center' });
        const r = el.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) { bad.push(sel + ':hidden'); continue; }
        const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        if (!hit || (hit !== el && !el.contains(hit))) bad.push(`${sel}->${hit ? (hit.id || hit.className || hit.tagName) : 'null'}`);
      }
      return { ok: bad.length === 0, bad };
    });
  };
  const clk1663 = await checkClickable('?tanpabantuan=1&mode=klaster&tahun=1663');
  const clkInd = await checkClickable('?tanpabantuan=1&mode=klaster&fokus=PLACE:INDRAPURA');
  ok('V-73 tombol geser, tombol mode, dan kontrol tahun dapat diklik pada 390x844 di mode klaster',
    clk1663.ok && clkInd.ok,
    `1663=${clk1663.ok ? 'OK' : clk1663.bad.join(',')} | IND=${clkInd.ok ? 'OK' : clkInd.bad.join(',')}`);

  // Baseline jumlah item penggaris tampil dari commit bffa236 (diukur 2026-12-09 lewat git worktree):
  // - 360x740: 20/22 (1663, 1667, 1673, 1681, INDRAPURA, SILLIDA)
  // - 390x844: 20/22 (semua 6 tampilan)
  // - 412x915: 20/22 (semua 6 tampilan)
  // - 844x390: 13/22 (semua 6 tampilan)
  // - 1100x800: 22/22 (semua 6 tampilan)
  // - 1440x900: 22/22 (semua 6 tampilan)
  const RULER_BASE = [
    { name: '360x740', w: 360, h: 740, min: 20 },
    { name: '390x844', w: 390, h: 844, min: 20 },
    { name: '412x915', w: 412, h: 915, min: 20 },
    { name: '844x390', w: 844, h: 390, min: 13 },
    { name: '1100x800', w: 1100, h: 800, min: 22 },
    { name: '1440x900', w: 1440, h: 900, min: 22 },
  ];
  const rFail74 = [];
  const rFail75 = [];
  const evalRulerState = () => page.evaluate(() => {
    const rEls = [...document.querySelectorAll('.ruler-item')].filter((e) => e.style.display !== 'none');
    const rRects = rEls.map((e) => e.getBoundingClientRect());
    const cards = [...document.querySelectorAll('.label.card')].filter((e) => {
      const st = getComputedStyle(e); const r = e.getBoundingClientRect();
      return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
    }).map((e) => e.getBoundingClientRect());
    let hit = 0;
    for (const c of cards) {
      if (rRects.some((rr) => c.left < rr.right - 1 && rr.left < c.right - 1 && c.top < rr.bottom - 1 && rr.top < c.bottom - 1)) hit++;
    }
    const hScroll = document.documentElement.scrollWidth - window.innerWidth;
    return { vis: rEls.length, hit, hScroll };
  });
  for (const vp of RULER_BASE) {
    await page.setViewportSize({ width: vp.w, height: vp.h });
    await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663');
    await page.waitForFunction(() => document.body.dataset.ready === '1');
    await page.waitForTimeout(450);
    for (const yr of [1663, 1667, 1673, 1681]) {
      if (yr !== 1663) {
        await page.evaluate((y) => window.adatViz.setYear(y, false), yr);
        await page.waitForTimeout(180);
      }
      const st = await evalRulerState();
      if (st.vis < vp.min) rFail74.push(`${vp.name}/${yr}:${st.vis}<${vp.min}`);
      if (st.hit > 0 || st.hScroll > 1) rFail75.push(`${vp.name}/${yr}:hit=${st.hit},hs=${st.hScroll}`);
    }
    for (const [tag, pid] of [['INDRAPURA', 'PLACE:INDRAPURA'], ['SILLIDA', 'PLACE:SILLIDA']]) {
      await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&fokus=' + pid);
      await page.waitForFunction(() => document.body.dataset.ready === '1');
      await page.waitForTimeout(450);
      const st = await evalRulerState();
      if (st.vis < vp.min) rFail74.push(`${vp.name}/${tag}:${st.vis}<${vp.min}`);
      if (st.hit > 0 || st.hScroll > 1) rFail75.push(`${vp.name}/${tag}:hit=${st.hit},hs=${st.hScroll}`);
    }
  }
  ok('V-74 penggaris nama wilayah tampil >= baseline bffa236 pada 360-844 px dan 22/22 pada desktop (1100/1440)',
    rFail74.length === 0, rFail74.length ? rFail74.slice(0, 6).join(', ') + (rFail74.length > 6 ? ` (+${rFail74.length - 6})` : '') : 'semua 36 kombinasi >= baseline');
  ok('V-75 penggaris nama wilayah tidak menimpa label klaster dan tidak menyebabkan gulir horizontal halaman',
    rFail75.length === 0, rFail75.length ? rFail75.slice(0, 6).join(', ') : '0 tumpang-tindih, 0 gulir horizontal pada 36 kombinasi');

  // Kasus regresi dari uji sifat ber-seed (seed 20261209, kasus 1 dan 8): ujung garis penunjuk harus berada dalam bidang #stage
  const checkLeaderBounds = async (w, h, query) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto(URL0 + query);
    await page.waitForFunction(() => document.body.dataset.ready === '1');
    await page.waitForTimeout(450);
    return page.evaluate(() => {
      const stage = document.getElementById('stage').getBoundingClientRect();
      const W = stage.width, H = stage.height;
      const lines = [...document.querySelectorAll('.label-leaders line')];
      let out = 0;
      for (const ln of lines) {
        const x1 = Number(ln.getAttribute('x1')), y1 = Number(ln.getAttribute('y1'));
        const x2 = Number(ln.getAttribute('x2')), y2 = Number(ln.getAttribute('y2'));
        if (x1 < -0.5 || x1 > W + 0.5 || y1 < -0.5 || y1 > H + 0.5 || x2 < -0.5 || x2 > W + 0.5 || y2 < -0.5 || y2 > H + 0.5) out++;
      }
      return { total: lines.length, out };
    });
  };
  const lb1 = await checkLeaderBounds(351, 778, '?tanpabantuan=1&mode=klaster&fokus=PLACE:PAUH');
  const lb8 = await checkLeaderBounds(408, 747, '?tanpabantuan=1&mode=klaster&tahun=1667');
  ok('V-76 titik ujung garis penunjuk berada di dalam bidang #stage (kasus seed 20261209: 351x778 PAUH, 408x747 1667)',
    lb1.out === 0 && lb8.out === 0,
    `PAUH(out=${lb1.out}/${lb1.total}) | 1667(out=${lb8.out}/${lb8.total})`);

  // V-77..V-80: panel Graf kandidat (dua makna tautan terpisah) dan penanda linimasa
  const EXPECTED_STATUS = 'Belum disetujui peneliti. Pemetaan ini kandidat, bukan identitas.';
  const EXPECTED_COV = '13 pasangan dari 70 sisi graf yang punya nomor baris; 31 dari 101 sisi graf tidak punya lokator sumber.';
  const EXPECTED_TL_LABEL = 'Kecocokan periode (dokumen sama, tahun berdekatan), bukan peristiwa yang sama';
  const FORB_V78 = ['orang yang sama', 'dikonfirmasi', 'terbukti', 'identik', 'disetujui'];

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&fokus=H:SIERE_NARA_SILLIDA_1667');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(450);
  await page.screenshot({ path: SHOTS + '/graf_kandidat_siere_1440.png' });
  const gkSiere = await page.evaluate(() => {
    const sec = document.getElementById('graf-kandidat');
    if (!sec) return { exists: false };
    const tf = sec.querySelector('[data-link-semantics="BENTUK_GELAR_SAMA"]');
    const ps = sec.querySelector('[data-link-semantics="DISEBUT_DALAM_BAGIAN_YANG_SAMA"]');
    const links = [...sec.querySelectorAll('a[href]')].map((a) => ({ href: a.getAttribute('href'), target: a.target, rel: a.rel, text: a.textContent }));
    const forms = document.querySelectorAll('#panel-body form, #graf-kandidat form').length;
    return {
      exists: true,
      text: sec.innerText,
      tfText: tf ? tf.innerText : '',
      psText: ps ? ps.innerText : '',
      tfItems: tf ? tf.querySelectorAll('li').length : 0,
      psItems: ps ? ps.querySelectorAll('li').length : 0,
      links,
      forms,
    };
  });

  await page.evaluate(() => window.adatViz.focus('TITLE:SIRY_NARA'));
  await page.waitForTimeout(300);
  await page.screenshot({ path: SHOTS + '/graf_kandidat_siry_1440.png' });
  const gkSiry = await page.evaluate(() => {
    const sec = document.getElementById('graf-kandidat');
    if (!sec) return { exists: false };
    const tf = sec.querySelector('[data-link-semantics="BENTUK_GELAR_SAMA"]');
    const ps = sec.querySelector('[data-link-semantics="DISEBUT_DALAM_BAGIAN_YANG_SAMA"]');
    const links = [...sec.querySelectorAll('a[href]')].map((a) => ({ href: a.getAttribute('href'), target: a.target, rel: a.rel, text: a.textContent }));
    return {
      exists: true,
      text: sec.innerText,
      tfText: tf ? tf.innerText : '',
      psText: ps ? ps.innerText : '',
      tfItems: tf ? tf.querySelectorAll('li').length : 0,
      psItems: ps ? ps.querySelectorAll('li').length : 0,
      links,
    };
  });

  const has4Actors = (t) => ['ACT-CAND-000042', 'ACT-CAND-000043', 'ACT-CAND-000044', 'ACT-CAND-000065'].every((id) => t.includes(id));
  const v77Pass = gkSiere.exists && gkSiry.exists
    && gkSiere.tfItems === 4 && gkSiere.psItems >= 1
    && has4Actors(gkSiere.tfText) && gkSiere.tfText.includes('hipotesis peneliti: Datuak Sutan Sinaro')
    && gkSiere.psText.includes('Disebut dalam bagian yang sama') && gkSiere.psText.includes('PP-000052')
    && gkSiere.text.includes(EXPECTED_STATUS) && gkSiere.text.includes(EXPECTED_COV)
    && gkSiry.tfItems === 4 && has4Actors(gkSiry.tfText)
    && gkSiry.tfText.includes('hipotesis peneliti: Datuak Sutan Sinaro')
    && gkSiry.text.includes(EXPECTED_STATUS) && gkSiry.text.includes(EXPECTED_COV);
  ok('V-77 memilih H:SIERE_NARA_SILLIDA_1667 dan TITLE:SIRY_NARA membuka panel Graf kandidat dengan dua kelompok berlabel, status tetap, dan baris cakupan',
    v77Pass,
    `siere(exists=${gkSiere.exists},tf=${gkSiere.tfItems || 0},ps=${gkSiere.psItems || 0}) | siry(exists=${gkSiry.exists},tf=${gkSiry.tfItems || 0})`);

  await page.evaluate(() => window.adatViz.focus('H:SOUTAN_SAMPORNA_1661'));
  await page.waitForTimeout(300);
  const gkSamporna = await page.evaluate(() => {
    const sec = document.getElementById('graf-kandidat');
    const tl = document.getElementById('holder-timeline');
    const tlLbl = document.querySelector('.tl-axis-label');
    const links = sec ? [...sec.querySelectorAll('a[href]')].map((a) => ({ href: a.getAttribute('href'), target: a.target, rel: a.rel, text: a.textContent })) : [];
    const forms = document.querySelectorAll('#panel-body form').length;
    return {
      secText: sec ? sec.innerText : '',
      tlText: tl ? tl.innerText : '',
      axisText: tlLbl ? tlLbl.innerText : '',
      links,
      forms,
    };
  });
  const allLinks78 = [...(gkSiere.links || []), ...(gkSiry.links || []), ...(gkSamporna.links || [])];
  const badLinks78 = allLinks78.filter((l) => l.target !== '_blank' || !/\bnoopener\b/.test(l.rel) || !/\bnoreferrer\b/.test(l.rel) || !/place=TP-C\d{3}\b/.test(l.href) || /TP-X/i.test(l.href));
  const checkForb = (txt) => {
    const clean = (txt || '').toLowerCase().replaceAll('belum disetujui peneliti', '');
    return FORB_V78.filter((w) => clean.includes(w));
  };
  const forbHits78 = [
    ...checkForb(gkSiere.text),
    ...checkForb(gkSiry.text),
    ...checkForb(gkSamporna.secText),
    ...checkForb(gkSamporna.axisText),
  ];
  const noTpxLink = !allLinks78.some((l) => /TP-X/i.test(l.href));
  const v78Pass = gkSiere.exists && forbHits78.length === 0 && badLinks78.length === 0 && allLinks78.length > 0 && noTpxLink && gkSiere.forms === 0 && gkSamporna.forms === 0;
  ok('V-78 tidak ada kata penyatu identitas terlarang, tautan graf _blank noopener noreferrer hanya untuk TP-C###, tanpa form/POST',
    v78Pass,
    `links=${allLinks78.length} badLinks=${badLinks78.length} forb=${forbHits78.join(',') || '0'} forms=${gkSiere.forms || 0}`);

  // V-79: penanda linimasa di sumbu tahun + klik penanda + pemegang tanpa padanan volume
  const tlMarkersCount = await page.locator('#ribbon .tl-marker').count();
  const axisLabelText = await page.evaluate(() => document.querySelector('.tl-axis-label')?.innerText || '');
  let tlClickInfo = { ok: false, text: '' };
  if (tlMarkersCount > 0) {
    const m1667 = page.locator('#ribbon .tl-marker[data-year="1667"]').first();
    if (await m1667.count()) {
      await m1667.click();
      await page.waitForTimeout(250);
      tlClickInfo = await page.evaluate(() => {
        const pb = document.getElementById('panel-body')?.innerText || '';
        return { ok: pb.includes('Kecocokan periode (dokumen sama, tahun berdekatan), bukan peristiwa yang sama') && /hlm\./i.test(pb) && /CD2|1666-1667/.test(pb), text: pb.slice(0, 160) };
      });
    }
  }
  await page.evaluate(() => window.adatViz.focus('H:POETY_INDRAPURA_1673'));
  await page.waitForTimeout(250);
  const unmappedTlText = await page.evaluate(() => document.getElementById('holder-timeline')?.innerText || '');
  const v79Pass = tlMarkersCount > 0 && axisLabelText.includes(EXPECTED_TL_LABEL) && tlClickInfo.ok && unmappedTlText.includes('Tidak ada padanan sumber di linimasa');
  ok('V-79 penanda linimasa di sumbu tahun dengan label wajib, klik tampilkan source_document + halaman, volume tanpa padanan berpenjelasan',
    v79Pass,
    `markers=${tlMarkersCount} clickOk=${tlClickInfo.ok} unmappedOk=${unmappedTlText.includes('Tidak ada padanan sumber di linimasa')}`);

  // V-80: tidak menimpa label klaster (0 tumpang-tindih) dan tampil benar pada 390x844 tanpa gulir horizontal
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1667&fokus=H:SIERE_NARA_SILLIDA_1667');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(450);
  const v80Desk = await page.evaluate(() => {
    const cards = [...document.querySelectorAll('.label.card')].filter((e) => {
      const st = getComputedStyle(e); const r = e.getBoundingClientRect();
      return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
    }).map((e) => e.getBoundingClientRect());
    const uiEls = [document.getElementById('graf-kandidat'), document.getElementById('holder-timeline'), document.querySelector('.tl-axis-label'), ...document.querySelectorAll('#ribbon .tl-marker')].filter(Boolean);
    let ov = 0;
    for (const el of uiEls) {
      const r = el.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) continue;
      for (const c of cards) {
        if (c.left < r.right - 1 && r.left < c.right - 1 && c.top < r.bottom - 1 && r.top < c.bottom - 1) ov++;
      }
    }
    return { cards: cards.length, ov };
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(URL0 + '?tanpabantuan=1&fokus=H:SIERE_NARA_SILLIDA_1667');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(450);
  await page.locator('#graf-kandidat').scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(150);
  await page.screenshot({ path: SHOTS + '/graf_kandidat_siere_390.png' });
  const v80Mob1 = await page.evaluate(() => ({
    exists: !!document.getElementById('graf-kandidat'),
    hScroll: document.documentElement.scrollWidth - window.innerWidth,
  }));
  await page.goto(URL0 + '?tanpabantuan=1&fokus=TITLE:SIRY_NARA');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(450);
  await page.locator('#graf-kandidat').scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(150);
  await page.screenshot({ path: SHOTS + '/graf_kandidat_siry_390.png' });
  const v80Mob2 = await page.evaluate(() => ({
    exists: !!document.getElementById('graf-kandidat'),
    hScroll: document.documentElement.scrollWidth - window.innerWidth,
  }));
  ok('V-80 panel Graf kandidat dan penanda linimasa tidak menimpa label klaster (0 tumpang-tindih) dan tampil benar pada 390x844 tanpa gulir horizontal',
    v80Desk.ov === 0 && v80Mob1.exists && v80Mob1.hScroll <= 1 && v80Mob2.exists && v80Mob2.hScroll <= 1,
    `desk(cards=${v80Desk.cards},ov=${v80Desk.ov}) | mobSiere(ex=${v80Mob1.exists},hs=${v80Mob1.hScroll}) | mobSiry(ex=${v80Mob2.exists},hs=${v80Mob2.hScroll})`);

  // V-83..V-85: 25 kontrak CD manual (CM01-CM25) pada lapisan Jabatan negara
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(450);
  await page.locator('#btn-offices').click();
  await page.waitForTimeout(300);

  const v83 = await page.evaluate(() => {
    const host = document.getElementById('offices-host');
    const clsCount = (cls) => host.querySelectorAll(`[data-evidence-class="${cls}"] .office-entry`).length;
    const polIds = (pol) => [...host.querySelectorAll(`.office-kingdom-card[data-polity="${pol}"] .office-entry`)].map((b) => b.dataset.officeId);
    const perak = polIds('Perak');
    const tiku = polIds('Tiku');
    const coast = polIds('Pesisir barat (kerajaan tidak ditetapkan)');
    const padang = polIds('Padang');
    const barus = polIds('Barus');
    return {
      sez: clsCount('SEZAMAN'),
      trad: clsCount('TRADISI'),
      sek: clsCount('SEKUNDER'),
      total: host.querySelectorAll('.office-entry').length,
      perak, tiku, coast, padang, barus,
    };
  });
  const v83Pass = v83.sez === 36 && v83.trad === 5 && v83.sek === 9 && v83.total === 50
    && v83.perak.length === 5 && v83.tiku.length === 1 && v83.coast.includes('CM12') && v83.coast.includes('CM23')
    && !v83.padang.includes('CM12') && !v83.padang.includes('CM23')
    && !v83.barus.includes('CM12') && !v83.barus.includes('CM23');
  ok('V-83 lapisan Jabatan negara menampilkan 36/5/9, kelompok Perak, Tiku, dan Pesisir barat (kerajaan tidak ditetapkan), CM12/CM23 tidak di Padang/Barus',
    v83Pass,
    `counts=${v83.sez}/${v83.trad}/${v83.sek} perak=${v83.perak.length} tiku=${v83.tiku.length} coast=${v83.coast.join(',')}`);

  const cm08Btn = page.locator('#offices-host .office-entry[data-office-id="CM08"]');
  await cm08Btn.scrollIntoViewIfNeeded();
  await cm08Btn.click();
  await page.waitForTimeout(200);
  const v84Cm08 = await page.evaluate(() => ({
    cardText: document.querySelector('#offices-host .office-entry[data-office-id="CM08"]')?.innerText || '',
    panelText: document.getElementById('panel-body')?.innerText || '',
  }));

  const cm07Btn = page.locator('#offices-host .office-entry[data-office-id="CM07"]');
  await cm07Btn.scrollIntoViewIfNeeded();
  await cm07Btn.click();
  await page.waitForTimeout(200);
  const v84Cm07 = await page.evaluate(() => {
    const panel = document.getElementById('panel-body');
    const badLinks = [...(panel?.querySelectorAll('a, [data-focus]') || [])].filter((el) => /SILLIDA|SIRY_NARA/i.test((el.dataset.focus || '') + ' ' + (el.getAttribute('href') || '') + ' ' + el.textContent)).length;
    return {
      cardText: document.querySelector('#offices-host .office-entry[data-office-id="CM07"]')?.innerText || '',
      panelText: panel?.innerText || '',
      badLinks,
    };
  });
  const v84Pass = v84Cm08.panelText.includes('Catip Moeda, Maleyts schryver en tommagon')
    && /CD3\.md|CD:CD3:CDXXXIX/.test(v84Cm08.panelText)
    && /dari isi kontrak/i.test(v84Cm08.panelText)
    && v84Cm08.panelText.includes('tommagon = juru tulis VOC')
    && v84Cm08.cardText.includes('tommagon = juru tulis VOC')
    && v84Cm07.panelText.includes('TIDAK ditautkan')
    && v84Cm07.cardText.includes('TIDAK ditautkan')
    && /kerajaan dibaca dari header/i.test(v84Cm07.panelText)
    && v84Cm07.badLinks === 0;
  ok('V-84 klik CM08 tampilkan kutipan Catip Moeda, lokator CD3, dasar pembacaan, dan lencana tommagon; klik CM07 tampilkan TIDAK ditautkan tanpa tautan ke Sillida/TITLE:SIRY_NARA',
    v84Pass,
    `cm08(basis=${/dari isi kontrak/i.test(v84Cm08.panelText)},badge=${v84Cm08.cardText.includes('tommagon = juru tulis VOC')}) | cm07(badge=${v84Cm07.cardText.includes('TIDAK ditautkan')},basis=${/kerajaan dibaca dari header/i.test(v84Cm07.panelText)},badLinks=${v84Cm07.badLinks})`);

  // Tangkapan layar desktop 1440 (Perak & Tiku + lencana tampak jelas)
  await page.locator('#offices-host .office-kingdom-card[data-polity="Perak"]').first().scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(150);
  await page.screenshot({ path: SHOTS + '/adat_jabatan_negara_cd_1440.png' });

  const v85Desk = await page.evaluate((wantWarn) => {
    const host = document.getElementById('offices-host');
    const warn = document.getElementById('offices-warning');
    const hr = host.getBoundingClientRect();
    const svgs = host.querySelectorAll('svg, line, path').length;
    const raw = host.innerText || '';
    const cleaned = raw.toLowerCase().replaceAll('belum terbukti', '');
    const forb = ['berasal dari', 'diturunkan', 'meniru', 'orang yang sama', 'dikonfirmasi', 'terbukti', 'identik'].filter((w) => cleaned.includes(w));
    const labels = [...document.querySelectorAll('.label.card, .ruler-item')].filter((e) => {
      const st = getComputedStyle(e); const r = e.getBoundingClientRect();
      return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
    });
    let overlap = 0;
    for (const el of labels) {
      const r = el.getBoundingClientRect();
      if (hr.left < r.right - 1 && r.left < hr.right - 1 && hr.top < r.bottom - 1 && r.top < hr.bottom - 1) overlap++;
    }
    return {
      warnOk: (warn?.innerText.trim() || '') === wantWarn,
      svgs,
      forb,
      overlap,
      total: host.querySelectorAll('.office-entry').length,
    };
  }, WANT_WARN);

  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(300);
  await page.locator('#offices-host .office-kingdom-card[data-polity="Perak"]').first().scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(150);
  await page.screenshot({ path: SHOTS + '/adat_jabatan_negara_cd_390.png' });
  const v85Mob = await page.evaluate(() => {
    const host = document.getElementById('offices-host');
    const overflow = document.documentElement.scrollWidth - document.documentElement.clientWidth;
    const cardsOverflow = [...host.querySelectorAll('.office-kingdom-card, .office-entry')].filter((c) => c.scrollWidth > c.clientWidth + 1).length;
    const countsVis = [...host.querySelectorAll('.office-count')].map((el) => el.innerText.trim());
    return { overflow, cardsOverflow, total: host.querySelectorAll('.office-entry').length, countsVis };
  });
  const v85Pass = v85Desk.warnOk && v85Desk.svgs === 0 && v85Desk.forb.length === 0 && v85Desk.overlap === 0 && v85Desk.total === 50
    && v85Mob.overflow <= 1 && v85Mob.cardsOverflow === 0 && v85Mob.total === 50 && v85Mob.countsVis.join('/') === '36/5/9';
  ok('V-85 tanpa kata terlarang, kotak peringatan persis, 0 svg/line/path, 50 entri terjangkau, 0 tumpang-tindih klaster, 0 gulir horizontal 390x844',
    v85Pass,
    `warn=${v85Desk.warnOk} svgs=${v85Desk.svgs} forb=${v85Desk.forb.join(',') || '0'} ov=${v85Desk.overlap} mob(hs=${v85Mob.overflow},co=${v85Mob.cardsOverflow},n=${v85Mob.total},cls=${v85Mob.countsVis.join('/')})`);

  // V-87..V-89: panel Pembacaan silang (15 baris) & bagian per-entitas
  const WANT_CR_INTRO = 'Pembacaan silang surat raja-raja Indrapura (DR1673) dengan sumber lain. Kesesuaian dengan De Leeuw dan Wells belum tentu independen karena bersumber VOC yang sama.';
  const WANT_CR_LABELS = {
    SESUAI: 'sejalan (belum tentu independen)',
    BERBEDA: 'berbeda',
    KONTEKS_TAMBAHAN: 'konteks tambahan',
    TIDAK_ADA_PADANAN: 'tidak ditemukan padanan (hasil pencarian, bukan bukti ketiadaan)',
  };
  const FORB_V89 = ['terbukti', 'dikonfirmasi', 'membuktikan', 'orang yang sama', 'identik', 'berasal dari', 'diturunkan', 'meniru'];

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(450);

  const crBtn = page.locator('#btn-crossread');
  const crBtnOk = (await crBtn.count()) === 1 && /Pembacaan silang/i.test(await crBtn.innerText());
  if (crBtnOk) {
    await crBtn.click();
    await page.waitForTimeout(250);
  }
  await page.screenshot({ path: SHOTS + '/adat_pembacaan_silang_1440.png' });

  const v87 = await page.evaluate(({ wantIntro, wantLabels }) => {
    const panel = document.getElementById('crossread-panel');
    if (!panel) return { exists: false };
    const intro = panel.querySelector('.crossread-intro')?.innerText.trim() || '';
    const groups = {};
    for (const rel of Object.keys(wantLabels)) {
      const g = panel.querySelector(`.crossread-group[data-relation="${rel}"]`);
      const h = g?.querySelector('h3')?.innerText || '';
      groups[rel] = { ok: !!g && h.includes(wantLabels[rel]), n: g ? g.querySelectorAll('.crossread-row').length : 0 };
    }
    const rows = [...panel.querySelectorAll('.crossread-row')];
    const dataById = new Map((window.adatViz.state.data.crossread || []).map((r) => [r.id, r]));
    let badRows = [];
    for (const el of rows) {
      const id = el.dataset.crId;
      const r = dataById.get(id);
      const txt = el.innerText || '';
      const hasLetterQ = r && txt.includes(r.letter_quote);
      const hasOtherSrc = r && txt.includes(r.other_source);
      const hasOtherQ = r && (r.other_quote ? txt.includes(r.other_quote) : txt.includes('(hasil pencarian)'));
      const hasIndep = r && txt.includes(r.independence);
      const hasLoc = r && txt.includes('DR1673') && txt.includes(String(r.letter_locator.line_start));
      if (!hasLetterQ || !hasOtherSrc || !hasOtherQ || !hasIndep || !hasLoc) badRows.push(id);
    }
    const pr = panel.getBoundingClientRect();
    const clusterCards = [...document.querySelectorAll('.label.card, .ruler-item')].filter((e) => {
      const st = getComputedStyle(e); const r = e.getBoundingClientRect();
      return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
    });
    let overlap = 0;
    for (const c of clusterCards) {
      const r = c.getBoundingClientRect();
      if (pr.left < r.right - 1 && r.left < pr.right - 1 && pr.top < r.bottom - 1 && r.top < pr.bottom - 1) overlap++;
    }
    return {
      exists: true,
      introOk: intro === wantIntro,
      groupsOk: Object.values(groups).every((g) => g.ok && g.n > 0),
      total: rows.length,
      badRows,
      overlap,
      panelText: panel.innerText || '',
      negRows: rows.filter((el) => el.dataset.relation === 'TIDAK_ADA_PADANAN').map((el) => ({ id: el.dataset.crId, txt: el.innerText || '' })),
    };
  }, { wantIntro: WANT_CR_INTRO, wantLabels: WANT_CR_LABELS });

  ok('V-87 tombol "Pembacaan silang" membuka panel 15 baris dikelompokkan 4 label relation, memuat kutipan, sumber, independence, lokator, dan pengantar persis',
    crBtnOk && v87.exists && v87.introOk && v87.groupsOk && v87.total === 15 && v87.badRows.length === 0,
    `btn=${crBtnOk} ex=${v87.exists} intro=${v87.introOk} grp=${v87.groupsOk} n=${v87.total} bad=${v87.badRows?.join(',') || '0'}`);

  // V-88: per-entitas TITLE:SIRY_NARA (8 baris sesuai tabel A1), PLACE:REVIER_PAGO (5 baris), dan dua pemegang Radja Bandara (CR12)
  const readEntityCr = async (id) => {
    await page.evaluate((x) => window.adatViz.focus(x), id);
    await page.waitForTimeout(250);
    return page.evaluate(() => {
      const sec = document.getElementById('entity-crossread');
      if (!sec) return { exists: false, ids: [], text: '', negRows: [] };
      const rows = [...sec.querySelectorAll('.crossread-row')];
      return {
        exists: true,
        ids: rows.map((r) => r.dataset.crId).sort(),
        text: sec.innerText || '',
        negRows: rows.filter((r) => r.dataset.relation === 'TIDAK_ADA_PADANAN').map((r) => ({ id: r.dataset.crId, txt: r.innerText || '' })),
      };
    });
  };
  const crSiry = await readEntityCr('TITLE:SIRY_NARA');
  await page.locator('#entity-crossread').scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(150);
  await page.screenshot({ path: SHOTS + '/adat_crossread_siry_1440.png' });
  const crPago = await readEntityCr('PLACE:REVIER_PAGO');
  const crSac = await readEntityCr('H:BENDAHARA_INDRAPURA_SACOMBACK_1673');
  const crZey = await readEntityCr('H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673');

  const wantSiry = ['CR01', 'CR02', 'CR04', 'CR05', 'CR10', 'CR11', 'CR14', 'CR15']; // 8 baris sesuai tabel A1 (koreksi dari 9)
  const wantPago = ['CR01', 'CR02', 'CR03', 'CR04', 'CR10'];
  const v88Pass = crSiry.exists && crSiry.ids.join(',') === wantSiry.join(',')
    && crPago.exists && crPago.ids.join(',') === wantPago.join(',')
    && crSac.exists && crSac.ids.join(',') === 'CR12' && crSac.text.includes(WANT_CR_LABELS.TIDAK_ADA_PADANAN)
    && crZey.exists && crZey.ids.join(',') === 'CR12' && crZey.text.includes(WANT_CR_LABELS.TIDAK_ADA_PADANAN);
  ok('V-88 bagian Pembacaan silang per entitas: TITLE:SIRY_NARA (8 baris tabel A1), PLACE:REVIER_PAGO (5 baris), kedua Radja Bandara Indrapura (CR12)',
    v88Pass,
    `siry=${crSiry.ids.length} pago=${crPago.ids.length} sac=${crSac.ids.join(',')} zey=${crZey.ids.join(',')}`);

  // V-89: kata terlarang, hasil negatif wajib "bukan bukti ketiadaan", 0 tumpang-tindih klaster, 390x844 tanpa gulir horizontal
  const allCrTexts = [v87.panelText || '', crSiry.text, crPago.text, crSac.text, crZey.text];
  const forbHits89 = [...new Set(FORB_V89.filter((w) => allCrTexts.some((t) => t.toLowerCase().includes(w))))];
  const allNegRows = [...(v87.negRows || []), ...crSiry.negRows, ...crPago.negRows, ...crSac.negRows, ...crZey.negRows];
  const badNeg89 = allNegRows.filter((r) => !r.txt.toLowerCase().includes('bukan bukti ketiadaan')).map((r) => r.id);

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(350);
  if ((await page.locator('#btn-crossread').count()) === 1) {
    await page.locator('#btn-crossread').click();
    await page.waitForTimeout(200);
    await page.locator('#crossread-panel').scrollIntoViewIfNeeded().catch(() => {});
    await page.waitForTimeout(150);
  }
  await page.screenshot({ path: SHOTS + '/adat_pembacaan_silang_390.png' });
  const v89MobList = await page.evaluate(() => ({
    exists: !!document.getElementById('crossread-panel'),
    hScroll: document.documentElement.scrollWidth - window.innerWidth,
  }));

  await page.evaluate(() => window.adatViz.focus('TITLE:SIRY_NARA'));
  await page.waitForTimeout(250);
  await page.locator('#entity-crossread').scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(150);
  await page.screenshot({ path: SHOTS + '/adat_crossread_siry_390.png' });
  const v89MobSiry = await page.evaluate(() => ({
    exists: !!document.getElementById('entity-crossread'),
    hScroll: document.documentElement.scrollWidth - window.innerWidth,
  }));

  const v89Pass = v87.exists && forbHits89.length === 0 && badNeg89.length === 0 && (v87.overlap === 0)
    && v89MobList.exists && v89MobList.hScroll <= 1 && v89MobSiry.exists && v89MobSiry.hScroll <= 1;
  ok('V-89 Pembacaan silang tanpa kata terlarang, hasil negatif memuat "bukan bukti ketiadaan", 0 tumpang-tindih klaster, 0 gulir horizontal 390x844',
    v89Pass,
    `forb=${forbHits89.join(',') || '0'} badNeg=${badNeg89.join(',') || '0'} ov=${v87.overlap} mobList(ex=${v89MobList.exists},hs=${v89MobList.hScroll}) mobSiry(ex=${v89MobSiry.exists},hs=${v89MobSiry.hScroll})`);
}

// ---- V-94..V-98: panel "Temuan penting" dan "Pola peralihan" (2026-12-10) ----
{
  const fb = page.locator('#btn-findings');
  const fbOk = (await fb.count()) === 1 && /Temuan penting/i.test(await fb.innerText());
  ok('V-94 tombol "Temuan penting" ada', fbOk);
  if (fbOk) {
    await fb.click(); await page.waitForTimeout(300);
    const cards = await page.locator('#panel-body .finding-card').count();
    const badges = await page.locator('#panel-body .finding-card .evbadge').count();
    ok('V-95 panel Temuan penting memuat 6 kartu, masing-masing dengan lencana jenis bukti', cards === 6 && badges === 6, `kartu=${cards} lencana=${badges}`);
    const txt = await page.locator('#panel-body').innerText();
    ok('V-96 kartu menjaga jarak fakta dan dugaan: lencana "Hipotesis peneliti" dan "Arsip belum terbaca", "tidak ditautkan", tanpa kata terlarang',
      /Hipotesis peneliti/i.test(txt) && /Arsip belum terbaca/i.test(txt) && /tidak ditautkan/i.test(txt) && !/(terbukti|dikonfirmasi|membuktikan|CONFIRMED)/.test(txt));
    await page.locator('#panel-body .finding-card[data-id="F01"] [data-focus]').first().click(); await page.waitForTimeout(500);
    ok('V-97 tautan kartu memfokuskan pemegang (URL memuat fokus)', /fokus=H(%3A|:)RADJA_PARAMPOWAN_1688/.test(page.url()), page.url());
  }
  const pb = page.locator('#btn-patterns');
  const pbOk = (await pb.count()) === 1 && /Pola peralihan/i.test(await pb.innerText());
  if (pbOk) {
    await pb.click(); await page.waitForTimeout(300);
    const ptxt = await page.locator('#panel-body').innerText();
    const rows13 = await page.locator('#panel-body .pattern-b13 tbody tr').count();
    ok('V-98 Pola peralihan: tabel Bagian 13 punya 5 baris, label "terlalu kecil untuk disimpulkan" dan "tidak menentukan", tanpa klaim dominasi atau kata terlarang',
      rows13 === 5 && /terlalu kecil untuk disimpulkan/i.test(ptxt) && /tidak menentukan/i.test(ptxt) && !/(dominan\b|terbukti|dikonfirmasi|membuktikan)/i.test(ptxt), `baris13=${rows13}`);
    const rows14 = await page.locator('#panel-body .pattern-b14 tbody tr').count();
    ok('V-99 Pola peralihan: tabel Bagian 14 punya 14 baris, menyebut negeri, "tanpa pernyataan kerabat", dan tanpa klaim dominasi', rows14 === 14 && /n = 14/.test(ptxt) && /\(indrapura\)/i.test(ptxt) && /tanpa pernyataan kerabat/i.test(ptxt) && !/dominan\b/i.test(ptxt), `baris14=${rows14}`);
  } else {
    ok('V-98 Pola peralihan: tombol ada', false);
  }
}

// ---- V-100..V-101: panel "Uji silang naskah" (2026-12-10) ----
{
  const xb = page.locator('#btn-crosstest');
  const xbOk = (await xb.count()) === 1 && /Uji silang naskah/i.test(await xb.innerText());
  ok('V-100 tombol "Uji silang naskah" ada dan membuka delapan gejala dengan enam belas sel hasil', xbOk);
  if (xbOk) {
    await xb.click(); await page.waitForTimeout(300);
    const groups = await page.locator('#panel-body .xt-gejala').count();
    const cells = await page.locator('#panel-body .xt-cell').count();
    const xtxt = await page.locator('#panel-body').innerText();
    ok('V-101 panel uji silang: 8 gejala, 16 sel, "7 sejalan, 9 perlu diuji, 0 berbeda", "bukan identitas", tidak ada sel belum dicari, sel bergantung tanda baca ditandai, tanpa kata terlarang',
      groups === 8 && cells === 16 && /7 sejalan/i.test(xtxt) && /9 perlu diuji/i.test(xtxt) && /0 berbeda/i.test(xtxt) && /bukan identitas/i.test(xtxt) && !/belum dicari/i.test(xtxt) && /bergantung tanda baca/i.test(xtxt) && !/(terbukti|dikonfirmasi|membuktikan|skor\b|peringkat)/i.test(xtxt), `gejala=${groups} sel=${cells}`);
  }
}

// ---- V-102..V-104: sistem visual Tugas 33 (legenda bukti permanen, bantuan tidak menutup kanvas, kontras WCAG AA terang & gelap) ----
{
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.evaluate(() => { try { localStorage.removeItem('adatviz-help-seen'); } catch { /* abaikan */ } });   // prasyarat: bantuan tampil lagi seperti kunjungan pertama
  await page.goto(URL0);
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(400);

  // V-102: legenda jenis bukti permanen terlihat dengan tiga kelas & bentuk berbeda, tanpa tumpang-tindih
  const leg1440 = await page.evaluate(() => {
    const el = document.getElementById('ev-legend');
    const st = document.getElementById('stage');
    if (!el || !st) return { ok: false };
    const r = el.getBoundingClientRect();
    const sr = st.getBoundingClientRect();
    const txt = el.innerText || '';
    const marks = ['.ev-mark-sezaman', '.ev-mark-tradisi', '.ev-mark-sekunder'].every((s) => !!el.querySelector(s));
    const noOverlap = r.bottom <= sr.top + 1 || r.top >= sr.bottom - 1;
    return { ok: r.height > 0 && r.width > 0 && marks && noOverlap && /Sezaman/.test(txt) && /Tradisi/.test(txt) && /Sekunder/.test(txt), h: Math.round(r.height), noOverlap };
  });

  // V-103: laci bantuan tidak menutup tengah kanvas pada 1440x900; kontrol kamera di dalam #stage; ciutkan panel memperluas kanvas
  const helpLayout = await page.evaluate(() => {
    const h = document.getElementById('help');
    const st = document.getElementById('stage');
    const cam = document.querySelector('#stage .cam-bar');
    if (!h || !st || !cam) return { ok: false };
    const hr = h.getBoundingClientRect();
    const sr = st.getBoundingClientRect();
    const stageCenterX = sr.left + sr.width / 2;
    const doesNotBlockCenter = hr.left > stageCenterX;
    return { ok: doesNotBlockCenter && cam.getBoundingClientRect().width > 0, helpLeft: Math.round(hr.left), stageCenterX: Math.round(stageCenterX), stageW0: Math.round(sr.width) };
  });
  await page.locator('#btn-help-close').click(); await page.waitForTimeout(150);
  await page.locator('#btn-toggle-left').click(); await page.waitForTimeout(150);
  const stageWExpanded = await page.evaluate(() => Math.round(document.getElementById('stage').getBoundingClientRect().width));
  await page.locator('#btn-toggle-left').click(); await page.waitForTimeout(150);
  ok('V-103 laci bantuan tidak menutup tengah kanvas (1440x900), kontrol kamera di kanvas, panel kiri dapat diciutkan',
    helpLayout.ok && stageWExpanded > helpLayout.stageW0 + 100,
    `helpLeft=${helpLayout.helpLeft} > center=${helpLayout.stageCenterX} | stageW=${helpLayout.stageW0}->${stageWExpanded}`);

  // V-104: kontras teks utama (--ink) dan sekunder (--muted) >= 4.5:1 pada terang dan gelap
  const measureContrast = async (theme) => {
    await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, theme);
    await page.waitForTimeout(100);
    return page.evaluate(() => {
      const parseRgb = (str) => {
        const c = document.createElement('canvas'); c.width = c.height = 1;
        const ctx = c.getContext('2d'); ctx.fillStyle = str; ctx.fillRect(0, 0, 1, 1);
        const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
        return [r, g, b];
      };
      const lum = ([r, g, b]) => {
        const f = (v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
      };
      const cr = (a, b) => { const la = lum(parseRgb(a)), lb = lum(parseRgb(b)); return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05); };
      const cs = getComputedStyle(document.documentElement);
      const bg = cs.getPropertyValue('--bg').trim();
      const sf = cs.getPropertyValue('--surface').trim();
      const ink = cs.getPropertyValue('--ink').trim();
      const muted = cs.getPropertyValue('--muted').trim();
      return {
        inkBg: Number(cr(ink, bg).toFixed(2)),
        inkSf: Number(cr(ink, sf).toFixed(2)),
        mutedBg: Number(cr(muted, bg).toFixed(2)),
        mutedSf: Number(cr(muted, sf).toFixed(2)),
      };
    });
  };
  const cLight = await measureContrast('light');
  const cDark = await measureContrast('dark');
  await page.evaluate(() => { delete document.documentElement.dataset.theme; });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(250);
  const leg390 = await page.evaluate(() => {
    const el = document.getElementById('ev-legend');
    const ov = document.documentElement.scrollWidth - window.innerWidth;
    return { vis: !!(el && el.getBoundingClientRect().height > 0), ov };
  });
  ok('V-102 legenda jenis bukti permanen (3 kelas dengan bentuk & warna) terlihat pada 1440px dan 390px tanpa gulir horizontal',
    leg1440.ok && leg390.vis && leg390.ov <= 1,
    `h1440=${leg1440.h} noOverlap=${leg1440.noOverlap} mobVis=${leg390.vis} mobOv=${leg390.ov}`);

  const cPass = Math.min(cLight.inkBg, cLight.inkSf, cLight.mutedBg, cLight.mutedSf, cDark.inkBg, cDark.inkSf, cDark.mutedBg, cDark.mutedSf) >= 4.5;
  ok('V-104 kontras teks utama dan sekunder memenuhi WCAG AA (>= 4.5:1) pada mode terang dan gelap',
    cPass,
    `terang(ink=${cLight.inkBg}/${cLight.inkSf}, muted=${cLight.mutedBg}/${cLight.mutedSf}) | gelap(ink=${cDark.inkBg}/${cDark.inkSf}, muted=${cDark.mutedBg}/${cDark.mutedSf})`);
}

// ---- V-105..V-106: label kolom garis gelar tidak saling menimpa pada tampilan padat; memilih kolom memunculkannya (2026-12-10) ----
if (webgl) {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&tahun=1678'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(900);
  const colState = await page.evaluate(() => {
    const els = [...document.querySelectorAll('.canvas-host .label.col, .canvas-host .label.holder, .canvas-host .label.att')];
    const shown = els.filter((e) => !e.classList.contains('dim') && e.getBoundingClientRect().width > 0);
    const rects = shown.map((e) => e.getBoundingClientRect());
    let overlaps = 0;
    for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
      const a = rects[i], b = rects[j];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlaps++;
    }
    return { total: els.length, shown: shown.length, dim: els.length - shown.length, overlaps };
  });
  ok('V-105 label kolom, pemegang, dan atestasi: yang tampil tidak saling menimpa, minimal 6 tampil, yang tersisa tetap ada di DOM',
    colState.total >= 20 && colState.overlaps === 0 && colState.shown >= 6, JSON.stringify(colState));
  const target = await page.evaluate(() => { const e = [...document.querySelectorAll('.canvas-host .label.col.dim')][0]; return e ? e.textContent : null; });
  let revealed = target === null;   // tidak ada yang diredupkan: tidak ada yang perlu dimunculkan
  if (target) {
    await page.locator('#search').fill(target.slice(0, 12)); await page.waitForTimeout(350);
    const hit = page.locator('#search-results button, #search-results li, #search-results a').first();
    if (await hit.count()) { await hit.click(); await page.waitForTimeout(500); }
    revealed = await page.evaluate((txt) => { const e = [...document.querySelectorAll('.canvas-host .label.col')].find((x) => x.textContent === txt); return !!e && !e.classList.contains('dim'); }, target);
  }
  ok('V-106 label kolom yang diredupkan muncul saat kolomnya dipilih', revealed, 'target=' + target);
}

// ---- V-107: kontrol kanvas (#hint, .pan-bar, .cam-bar) tidak saling menimpa pada 1440x900 dan tombol tema menjaga garis tahun pita waktu ----
if (webgl) {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1'); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
  const bot = await page.evaluate(() => {
    const sels = ['#hint', '.pan-bar', '.cam-bar'];
    const rects = sels.map((s) => {
      const el = document.querySelector(s);
      const r = el ? el.getBoundingClientRect() : null;
      return { s, ok: !!(r && r.width > 0 && r.height > 0), r };
    });
    let overlap = 0;
    for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
      const a = rects[i].r, b = rects[j].r;
      if (a && b && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlap++;
    }
    return { visOk: rects.every((x) => x.ok), overlap, widths: rects.map((x) => x.s + '=' + Math.round(x.r?.width || 0)).join(',') };
  });
  const themeBefore = await page.evaluate(() => document.documentElement.dataset.theme || '');
  await page.locator('#btn-theme').click(); await page.waitForTimeout(150);
  const afterTheme = await page.evaluate(() => {
    const yl = document.querySelector('#ribbon .yearline');
    return { theme: document.documentElement.dataset.theme || '', x1: yl ? Number(yl.getAttribute('x1')) : 0 };
  });
  await page.locator('#btn-theme').click(); await page.waitForTimeout(150);
  ok('V-107 kontrol kanvas (#hint, .pan-bar, .cam-bar) tidak saling menimpa pada 1440x900 dan tombol tema menjaga garis tahun pita waktu',
    bot.visOk && bot.overlap === 0 && afterTheme.theme !== themeBefore && afterTheme.x1 > 200,
    `${bot.widths} ov=${bot.overlap} theme=${themeBefore}->${afterTheme.theme} x1=${Math.round(afterTheme.x1)}`);
}

// ---- V-108..V-109: cakupan linimasa & catatan tanpa padanan linimasa (Tugas 34) ----
{
  const FORB_T34 = /(terbukti|dikonfirmasi|membuktikan|skor\b|peringkat|orang yang sama|identik|disetujui)/i;
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(400);
  const cov1440 = await page.evaluate(() => {
    const el = document.getElementById('tl-coverage');
    if (!el) return { ok: false };
    const r = el.getBoundingClientRect();
    const d = window.adatViz.state.data;
    const linked = d.holders.filter((h) => (d.timeline_links?.[h.id]?.event_ids?.length || 0) > 0).length;
    const expected = `Linimasa: ${linked} dari ${d.holders.length} pemegang bertaut`;
    const cards = [...document.querySelectorAll('.label.card')].filter((c) => {
      const st = getComputedStyle(c); const cr = c.getBoundingClientRect();
      return st.display !== 'none' && st.visibility !== 'hidden' && cr.width > 0 && cr.height > 0;
    }).map((c) => c.getBoundingClientRect());
    let ov = 0;
    for (const cr of cards) {
      if (r.left < cr.right - 1 && cr.left < r.right - 1 && r.top < cr.bottom - 1 && cr.top < r.bottom - 1) ov++;
    }
    const txt = el.innerText.trim();
    return { vis: r.width > 0 && r.height > 0, txt, expected, match: txt === expected, ov };
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(250);
  const cov390 = await page.evaluate(() => {
    const el = document.getElementById('tl-coverage');
    const r = el ? el.getBoundingClientRect() : null;
    return { vis: !!(r && r.width > 0 && r.height > 0), hScroll: document.documentElement.scrollWidth - window.innerWidth };
  });
  ok('V-108 ringkasan cakupan linimasa tampil dengan angka dari data, tanpa tumpang-tindih klaster, tanpa kata terlarang, tanpa gulir horizontal 390x844',
    cov1440.vis && cov1440.match && cov1440.ov === 0 && !FORB_T34.test(cov1440.txt) && cov390.vis && cov390.hScroll <= 1,
    `txt="${cov1440.txt}" exp="${cov1440.expected}" ov=${cov1440.ov} mobVis=${cov390.vis} mobHs=${cov390.hScroll}`);

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&fokus=H:POETY_INDRAPURA_1673');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(350);
  const gap1673 = await page.evaluate(() => {
    const tl = document.getElementById('holder-timeline');
    const gap = tl?.querySelector('.tl-gap-note');
    return {
      tlTxt: tl?.innerText || '',
      gapTxt: gap?.innerText || '',
      hasGapEl: !!gap,
    };
  });
  const measureT34Contrast = async (theme) => {
    await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, theme);
    await page.waitForTimeout(100);
    return page.evaluate(() => {
      const parseRgb = (str) => {
        const c = document.createElement('canvas'); c.width = c.height = 1;
        const ctx = c.getContext('2d'); ctx.fillStyle = str; ctx.fillRect(0, 0, 1, 1);
        const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
        return [r, g, b];
      };
      const lum = ([r, g, b]) => {
        const f = (v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
      };
      const cr = (a, b) => { const la = lum(parseRgb(a)), lb = lum(parseRgb(b)); return Number(((Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)).toFixed(2)); };
      const covEl = document.getElementById('tl-coverage');
      const tbEl = document.querySelector('.timebar');
      const gapEl = document.querySelector('#holder-timeline .tl-gap-note');
      return {
        covCr: cr(getComputedStyle(covEl).color, getComputedStyle(tbEl).backgroundColor),
        gapCr: cr(getComputedStyle(gapEl).color, getComputedStyle(gapEl).backgroundColor),
      };
    });
  };
  const crT34Light = await measureT34Contrast('light');
  const crT34Dark = await measureT34Contrast('dark');
  await page.evaluate(() => { delete document.documentElement.dataset.theme; });

  await page.evaluate(() => window.adatViz.focus('H:RADJA_CARBAO_1663'));
  await page.waitForTimeout(200);
  const gap1663 = await page.evaluate(() => {
    const tl = document.getElementById('holder-timeline');
    return { gapCount: tl?.querySelectorAll('.tl-gap-note').length ?? -1, tlTxt: tl?.innerText || '' };
  });
  await page.evaluate(() => window.adatViz.focus('H:AGMETTHA_LETTER_1669'));
  await page.waitForTimeout(200);
  const gapMappedEmpty = await page.evaluate(() => {
    const tl = document.getElementById('holder-timeline');
    return { gapCount: tl?.querySelectorAll('.tl-gap-note').length ?? -1, tlTxt: tl?.innerText || '' };
  });
  const WANT_GAP = 'Volume ini tidak punya dokumen padanan di linimasa (linimasa_events.csv); pemegang ini berasal dari pembacaan di lapisan ranji. Ketiadaan tautan bukan bukti ketiadaan peristiwa.';
  const crOk = Math.min(crT34Light.covCr, crT34Light.gapCr, crT34Dark.covCr, crT34Dark.gapCr) >= 4.5;
  ok('V-109 catatan tanpa padanan linimasa muncul untuk pemegang DR1673, tidak muncul untuk DR1663 & volume berpadanan, kontras AA terang/gelap, tanpa kata terlarang',
    gap1673.hasGapEl && gap1673.tlTxt.includes('Tidak ada padanan sumber di linimasa') && gap1673.gapTxt.includes(WANT_GAP) && !FORB_T34.test(gap1673.tlTxt) &&
    gap1663.gapCount === 0 && !gap1663.tlTxt.includes('Volume ini tidak punya dokumen padanan di linimasa') &&
    gapMappedEmpty.gapCount === 0 && !gapMappedEmpty.tlTxt.includes('Volume ini tidak punya dokumen padanan di linimasa') && crOk,
    `dr1673=${gap1673.hasGapEl} dr1663=${gap1663.gapCount} mappedEmpty=${gapMappedEmpty.gapCount} crL=${crT34Light.covCr}/${crT34Light.gapCr} crD=${crT34Dark.covCr}/${crT34Dark.gapCr}`);
}

// ---- V-110..V-112: penanda pembacaan ranji di pita waktu & kelompok gejala lintas dua tempat (Tugas 35) ----
{
  const FORB_T35 = /(terbukti|dikonfirmasi|membuktikan|skor\b|peringkat|orang yang sama|identik|disetujui)/i;
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1&mode=klaster&tahun=1663');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(400);

  const rmDesk = await page.evaluate(() => {
    const leg = document.getElementById('ev-legend');
    const st = document.getElementById('stage');
    const legKey = leg?.querySelector('.ev-key-ranji');
    const legMark = leg?.querySelector('.ev-mark-ranji');
    const legR = leg?.getBoundingClientRect();
    const stR = st?.getBoundingClientRect();
    const d = window.adatViz.state.data;
    const expectedYears = new Set((d.reading_markers || []).map((m) => m.year)).size;
    const markers = [...document.querySelectorAll('#ribbon .rm-marker')];
    const allTri = markers.every((m) => !!m.querySelector('.rm-tri'));
    const noLine = markers.every((m) => m.querySelectorAll('line, path').length === 0);
    const c1705 = document.querySelector('#ribbon .rm-marker[data-year="1705"] .rm-count')?.textContent?.trim();
    const c1667 = document.querySelector('#ribbon .rm-marker[data-year="1667"] .rm-count')?.textContent?.trim();
    const rbR = document.getElementById('ribbon')?.getBoundingClientRect();
    const cards = [...document.querySelectorAll('.label.card')].filter((c) => {
      const cs = getComputedStyle(c); const cr = c.getBoundingClientRect();
      return cs.display !== 'none' && cs.visibility !== 'hidden' && cr.width > 0 && cr.height > 0;
    }).map((c) => c.getBoundingClientRect());
    let ov = 0;
    for (const cr of cards) {
      if (rbR && rbR.left < cr.right - 1 && cr.left < rbR.right - 1 && rbR.top < cr.bottom - 1 && cr.top < rbR.bottom - 1) ov++;
    }
    return {
      legOk: !!(legKey && legMark && /Pembacaan ranji/.test(legKey.innerText) && legR && stR && legR.bottom <= stR.top + 1),
      expectedYears,
      markerCount: markers.length,
      allTri,
      noLine,
      c1705,
      c1667,
      ov,
    };
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(250);
  const rmMob = await page.evaluate(() => {
    const k = document.querySelector('#ev-legend .ev-key-ranji')?.getBoundingClientRect();
    return { vis: !!(k && k.width > 0 && k.height > 0), hScroll: document.documentElement.scrollWidth - window.innerWidth };
  });
  ok('V-110 legenda pembacaan ranji, baris penanda segitiga pada pita waktu dikelompokkan per tahun dengan jumlah, tanpa garis antar penanda, tanpa tumpang-tindih atau gulir 390px',
    rmDesk.legOk && rmDesk.markerCount === rmDesk.expectedYears && rmDesk.markerCount === 43 && rmDesk.allTri && rmDesk.noLine &&
    rmDesk.c1705 === '31' && rmDesk.c1667 === '21' && rmDesk.ov === 0 && rmMob.vis && rmMob.hScroll <= 1,
    `markers=${rmDesk.markerCount}/${rmDesk.expectedYears} c1705=${rmDesk.c1705} c1667=${rmDesk.c1667} ov=${rmDesk.ov} mobVis=${rmMob.vis} mobHs=${rmMob.hScroll}`);

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(URL0 + '?tanpabantuan=1');
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(350);

  await page.locator('#ribbon .rm-marker[data-year="1689"]').click();
  await page.waitForTimeout(250);
  const rm1689 = await page.evaluate(() => {
    const pb = document.getElementById('panel-body');
    const txt = pb?.innerText || '';
    const pq100 = (window.adatViz.state.data.reading_markers || []).find((m) => m.id === 'PQ100');
    return {
      txt,
      hasBasis: /pembacaan, bukan peristiwa yang sama dengan linimasa/i.test(txt),
      hasQuote: !!(pq100 && txt.includes(pq100.quote)),
      hasLoc: /baris\s+\d+/.test(txt),
      hasCaveat: !!(pq100 && txt.includes(pq100.caveat)),
      hasEdBadge: /Catatan editor \(bukan pernyataan sumber\)/.test(txt),
      hasPatBadge: /gejala, belum uji/.test(txt),
    };
  });

  await page.locator('#ribbon .rm-marker[data-year="1667"]').click();
  await page.waitForTimeout(250);
  const rm1667 = await page.evaluate(() => {
    const pb = document.getElementById('panel-body');
    const txt = pb?.innerText || '';
    const pq022 = (window.adatViz.state.data.reading_markers || []).find((m) => m.id === 'PQ022');
    return {
      txt,
      hasVocBadge: /Pernyataan sumber VOC/.test(txt),
      hasOverlapBasis: /tumpang lokator/i.test(txt),
      hasQuote: !!(pq022 && txt.includes(pq022.quote)),
    };
  });
  ok('V-111 klik penanda pembacaan ranji membuka panel dengan kutipan Belanda, lokator, caveat, lencana catatan editor tersendiri, dan tautan tumpang lokator tanpa kata terlarang',
    rm1689.hasBasis && rm1689.hasQuote && rm1689.hasLoc && rm1689.hasCaveat && rm1689.hasEdBadge && rm1689.hasPatBadge && !FORB_T35.test(rm1689.txt) &&
    rm1667.hasVocBadge && rm1667.hasOverlapBasis && rm1667.hasQuote && !FORB_T35.test(rm1667.txt),
    `1689(basis=${rm1689.hasBasis},q=${rm1689.hasQuote},ed=${rm1689.hasEdBadge},pat=${rm1689.hasPatBadge}) 1667(voc=${rm1667.hasVocBadge},tumpang=${rm1667.hasOverlapBasis},q=${rm1667.hasQuote})`);

  await page.locator('#btn-rm-pattern').click();
  await page.waitForTimeout(250);
  const patState = await page.evaluate(() => {
    const rb = document.getElementById('ribbon');
    const pb = document.getElementById('panel-body');
    const cards = [...(pb?.querySelectorAll('.rm-card') || [])];
    const groups = [...(pb?.querySelectorAll('.rm-group') || [])];
    const edIds = cards.filter((c) => /Catatan editor \(bukan pernyataan sumber\)/.test(c.innerText)).map((c) => c.dataset.rmId);
    const allHaveBadge = cards.length === 9 && cards.every((c) => (c.querySelector('.ev-POLA_GEJALA')?.innerText?.trim() || '') === 'gejala, belum uji');
    const txt = pb?.innerText || '';
    return {
      highlighted: !!(rb && rb.classList.contains('rm-pattern-highlight')),
      yearMarkers: document.querySelectorAll('#ribbon .rm-marker.has-pattern').length,
      groups: groups.length,
      cards: cards.length,
      allHaveBadge,
      edIds,
      noRuleFraming: /bukan aturan/i.test(txt) && /bukan kesimpulan/i.test(txt) && /bukan hubungan identitas/i.test(txt),
      txt,
    };
  });

  const measureT35Contrast = async (theme) => {
    await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, theme);
    await page.waitForTimeout(100);
    return page.evaluate(() => {
      const parseRgb = (str) => {
        const c = document.createElement('canvas'); c.width = c.height = 1;
        const ctx = c.getContext('2d'); ctx.fillStyle = str; ctx.fillRect(0, 0, 1, 1);
        const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
        return [r, g, b];
      };
      const lum = ([r, g, b]) => {
        const f = (v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
      };
      const cr = (a, b) => { const la = lum(parseRgb(a)), lb = lum(parseRgb(b)); return Number(((Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)).toFixed(2)); };
      const leg = document.getElementById('ev-legend');
      const key = leg.querySelector('.ev-key-ranji');
      const card = document.querySelector('#panel-body .rm-card');
      const badge = card.querySelector('.ev-POLA_GEJALA');
      const btn = document.getElementById('btn-rm-pattern');
      const tb = document.querySelector('.timebar');
      return {
        legCr: cr(getComputedStyle(key).color, getComputedStyle(leg).backgroundColor),
        cardCr: cr(getComputedStyle(card).color, getComputedStyle(card).backgroundColor),
        badgeCr: cr(getComputedStyle(badge).color, getComputedStyle(card).backgroundColor),
        btnCr: cr(getComputedStyle(btn).color, getComputedStyle(tb).backgroundColor),
      };
    });
  };
  const crT35Light = await measureT35Contrast('light');
  const crT35Dark = await measureT35Contrast('dark');
  await page.evaluate(() => { delete document.documentElement.dataset.theme; });
  await page.locator('#btn-rm-pattern').click();
  await page.waitForTimeout(100);

  const crT35Ok = Math.min(crT35Light.legCr, crT35Light.cardCr, crT35Light.badgeCr, crT35Light.btnCr,
    crT35Dark.legCr, crT35Dark.cardCr, crT35Dark.badgeCr, crT35Dark.btnCr) >= 4.5;
  ok('V-112 kelompok pola lintas dua tempat (5 baris, 9 penanda) menyorot penanda, memakai lencana persis "gejala, belum uji", kontras AA terang/gelap, tanpa kata terlarang',
    patState.highlighted && patState.yearMarkers === 5 && patState.groups === 5 && patState.cards === 9 && patState.allHaveBadge &&
    ['PQ100', 'PQ102', 'PO008'].every((id) => patState.edIds.includes(id)) && patState.noRuleFraming && !FORB_T35.test(patState.txt) && crT35Ok,
    `yrs=${patState.yearMarkers} grp=${patState.groups} cards=${patState.cards} crL=${crT35Light.legCr}/${crT35Light.cardCr}/${crT35Light.badgeCr}/${crT35Light.btnCr} crD=${crT35Dark.legCr}/${crT35Dark.cardCr}/${crT35Dark.badgeCr}/${crT35Dark.btnCr}`);
}

// ---- V-113..V-115: pembingkaian kamera per tahun, rentang 1625-1790, dan keterangan tahun tanpa sumber lokal (Tugas 39) ----
{
  const WANT_NOSRC = 'Tidak ada sumber lokal pada tahun ini di korpus yang dibaca; bukan bukti ketiadaan peristiwa.';
  const FORB_T39 = /(terbukti|dikonfirmasi|membuktikan|skor\b|peringkat|orang yang sama|identik)/i;
  if (webgl) {
    const checkCamYear = async (yr, shotName) => {
      await page.setViewportSize({ width: 1440, height: 900 });
      await page.goto(`${URL0}?tanpabantuan=1&tahun=${yr}`);
      await page.waitForFunction(() => document.body.dataset.ready === '1');
      await page.waitForTimeout(800);
      if (shotName) await page.screenshot({ path: `${SHOTS}/${shotName}` });
      return page.evaluate(() => {
        const els = [...document.querySelectorAll('.canvas-host .label.col, .canvas-host .label.holder, .canvas-host .label.att')];
        const shown = els.filter((e) => !e.classList.contains('dim') && e.getBoundingClientRect().width > 0);
        const rects = shown.map((e) => e.getBoundingClientRect());
        let overlaps = 0;
        for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
          const a = rects[i], b = rects[j];
          if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlaps++;
        }
        return { total: els.length, shown: shown.length, overlaps };
      });
    };
    const cam1678 = await checkCamYear(1678, 'tugas39_1678.png');
    const cam1705 = await checkCamYear(1705, 'tugas39_1705.png');
    const cam1755 = await checkCamYear(1755, 'tugas39_1755.png');
    const cam1663 = await checkCamYear(1663, null);
    ok('V-113 kamera awal 1663, 1678, 1705, dan 1755 memuat >= 6 label tanpa tumpang-tindih',
      [cam1663, cam1678, cam1705, cam1755].every((c) => c.shown >= 6 && c.overlaps === 0),
      `1663=${cam1663.shown}(ov=${cam1663.overlaps}) 1678=${cam1678.shown}(ov=${cam1678.overlaps}) 1705=${cam1705.shown}(ov=${cam1705.overlaps}) 1755=${cam1755.shown}(ov=${cam1755.overlaps})`);
  }

  // V-114: keterangan tanpa sumber lokal tampil pada 1740 (dengan kontras AA terang/gelap), tersembunyi pada 1705 & 1755
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${URL0}?tanpabantuan=1&tahun=1740`);
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${SHOTS}/tugas39_1740.png` });
  const ns1740 = await page.evaluate((want) => {
    const el = document.getElementById('year-nosource');
    const r = el ? el.getBoundingClientRect() : null;
    const txt = el ? el.innerText.trim() : '';
    return { vis: !!(el && !el.hidden && r && r.width > 0 && r.height > 0), txt, match: txt === want };
  }, WANT_NOSRC);
  await page.locator('#btn-yearlist').click(); await page.waitForTimeout(250);
  const yl1740 = await page.locator('#panel-body').innerText();
  const measureNsContrast = async (theme) => {
    await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, theme);
    await page.waitForTimeout(100);
    return page.evaluate(() => {
      const parseRgb = (str) => {
        const c = document.createElement('canvas'); c.width = c.height = 1;
        const ctx = c.getContext('2d'); ctx.fillStyle = str; ctx.fillRect(0, 0, 1, 1);
        const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
        return [r, g, b];
      };
      const lum = ([r, g, b]) => {
        const f = (v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
      };
      const cr = (a, b) => { const la = lum(parseRgb(a)), lb = lum(parseRgb(b)); return Number(((Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)).toFixed(2)); };
      const ns = document.getElementById('year-nosource');
      const yp = document.querySelector('#panel-body .year-nosource-panel');
      return {
        bar: cr(getComputedStyle(ns).color, getComputedStyle(ns).backgroundColor),
        panel: cr(getComputedStyle(yp).color, getComputedStyle(yp).backgroundColor),
      };
    });
  };
  const crNsL = await measureNsContrast('light');
  const crNsD = await measureNsContrast('dark');
  await page.evaluate(() => { delete document.documentElement.dataset.theme; });

  await page.goto(`${URL0}?tanpabantuan=1&tahun=1705`);
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(300);
  const ns1705Hidden = await page.evaluate(() => !!document.getElementById('year-nosource')?.hidden);

  await page.goto(`${URL0}?tanpabantuan=1&tahun=1755`);
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(300);
  const ns1755Hidden = await page.evaluate(() => !!document.getElementById('year-nosource')?.hidden);

  const crNsOk = Math.min(crNsL.bar, crNsL.panel, crNsD.bar, crNsD.panel) >= 4.5;
  ok('V-114 keterangan tahun tanpa sumber lokal tampil persis pada 1740 (kontras AA terang/gelap) dan tersembunyi pada 1705 serta 1755',
    ns1740.vis && ns1740.match && yl1740.includes(WANT_NOSRC) && !FORB_T39.test(ns1740.txt) && ns1705Hidden && ns1755Hidden && crNsOk,
    `1740vis=${ns1740.vis} match=${ns1740.match} yl=${yl1740.includes(WANT_NOSRC)} 1705hid=${ns1705Hidden} 1755hid=${ns1755Hidden} cr=${crNsL.bar}/${crNsD.bar}`);

  // V-115: penggeser mencapai 1790, pita waktu memuat 1790 & zona tanpa sumber, 390x844 tanpa gulir horizontal
  await page.locator('#year').fill('1790'); await page.locator('#year').dispatchEvent('input'); await page.waitForTimeout(250);
  const y1790 = await page.evaluate((want) => {
    const sl = document.getElementById('year');
    const out = document.getElementById('year-out')?.innerText?.trim();
    const ns = document.getElementById('year-nosource');
    const rbTexts = [...document.querySelectorAll('#ribbon svg text')].map((t) => t.textContent?.trim());
    const rbBands = document.querySelectorAll('#ribbon .rb-nosource').length;
    return {
      min: sl?.min, max: sl?.max, out,
      nsVis: !!(ns && !ns.hidden && ns.innerText.trim() === want),
      has1790Tick: rbTexts.includes('1790'),
      rbBands,
    };
  }, WANT_NOSRC);

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${URL0}?tanpabantuan=1&tahun=1740`);
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${SHOTS}/tugas39_390_1740.png` });
  const mob1740 = await page.evaluate(() => {
    const ns = document.getElementById('year-nosource')?.getBoundingClientRect();
    return { hScroll: document.documentElement.scrollWidth - window.innerWidth, nsOk: !!(ns && ns.width > 0 && ns.right <= 391) };
  });
  await page.locator('#year').fill('1790'); await page.locator('#year').dispatchEvent('input'); await page.waitForTimeout(200);
  const mob1790 = await page.evaluate(() => ({ hScroll: document.documentElement.scrollWidth - window.innerWidth }));

  ok('V-115 rentang penggeser dan pita waktu 1625-1790 lengkap dengan zona tanpa sumber, serta 0 gulir horizontal 390x844',
    y1790.min === '1625' && y1790.max === '1790' && y1790.out === '1790' && y1790.nsVis && y1790.has1790Tick && y1790.rbBands >= 1 &&
    mob1740.hScroll <= 1 && mob1740.nsOk && mob1790.hScroll <= 1,
    `range=${y1790.min}..${y1790.max} out=${y1790.out} tick1790=${y1790.has1790Tick} bands=${y1790.rbBands} mobHs=${mob1740.hScroll}/${mob1790.hScroll}`);
}

// ---- V-116..V-120: jabatan kolektif dan atribusi lokasi (Tugas 41; data office_statements dan place_attributions) ----
{
  const FORB_T41 = /(terbukti|dikonfirmasi|membuktikan|pasti|skor\b|peringkat|orang yang sama|identik)/i;
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${URL0}?tanpabantuan=1&tahun=1705`); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(500);
  const hasBtn = await page.locator('#btn-jabatan').count();
  await page.locator('#btn-jabatan').click(); await page.waitForTimeout(250);
  const p116 = await page.evaluate(() => {
    const d = window.adatViz.state.data; const exp = d.office_statements.filter((s) => +s.year === 1705); const cards = [...document.querySelectorAll('.ofc-card')];
    return { cards: cards.length, exp: exp.length, head: document.querySelector('#panel-body h2')?.textContent, txt: document.getElementById('panel-body').innerText, active: document.getElementById('btn-jabatan').classList.contains('active'),
      ids: cards.map((c) => c.dataset.id).sort().join(), expIds: exp.map((s) => s.id).sort().join() };
  });
  ok('V-116 tombol "Jabatan & lokasi" membuka panel dengan satu kartu per pernyataan jabatan pada tahun terpilih (1705), peringatan keyakinan, dan "bukan orang"',
    hasBtn === 1 && p116.active && p116.head === 'Jabatan kolektif dan lokasi' && p116.cards > 0 && p116.cards === p116.exp && p116.ids === p116.expIds && p116.txt.includes('belum tentu benar') && p116.txt.includes('bukan orang') && !FORB_T41.test(p116.txt),
    `kartu=${p116.cards}/${p116.exp}`);

  await page.selectOption('#ofc-mode', 'semua'); await page.waitForTimeout(250);
  const p117 = await page.evaluate(() => {
    const d = window.adatViz.state.data; const stmts = d.office_statements; const key = (x) => x.source_csv + '|' + x.row_id; const sk = new Set(stmts.map(key));
    const paU = d.place_attributions.filter((a) => sk.has(key(a))); const hasPl = new Set(paU.map(key));
    const cards = [...document.querySelectorAll('.ofc-card')]; const pl = [...document.querySelectorAll('.ofc-place')];
    return { cards: cards.length, total: stmts.length, noPlaceExp: stmts.filter((s) => !hasPl.has(key(s))).length,
      noPlaceShown: cards.filter((c) => c.querySelector('.ofc-noplace')?.textContent === 'Lokasi tidak tersurat pada kutipan').length,
      places: pl.length, placesExp: paU.length, low: document.querySelectorAll('.ofc-conf.conf-LOW').length, lowExp: paU.filter((a) => a.confidence === 'LOW').length,
      unmapped: pl.filter((e) => e.textContent.includes('(tanpa simpul)')).length, unmappedExp: paU.filter((a) => a.place_id.startsWith('UNMAPPED:')).length,
      seat: document.querySelectorAll('.ofc-badge.scope-SEAT').length, seatExp: paU.filter((a) => a.scope === 'SEAT').length,
      mention: document.querySelectorAll('.ofc-badge.scope-MENTIONED').length, mentionExp: paU.filter((a) => a.scope === 'MENTIONED').length, txt: document.getElementById('panel-body').innerText };
  });
  ok('V-117 semua tahun: 138 pernyataan; tiap atribusi tampil dengan peran dan keyakinan; tempat tanpa simpul diberi keterangan; tanpa atribusi tampil "Lokasi tidak tersurat pada kutipan" persis',
    p117.cards === p117.total && p117.total === 138 && p117.noPlaceExp > 0 && p117.noPlaceShown === p117.noPlaceExp && p117.places === p117.placesExp && p117.low === p117.lowExp && p117.low > 0 &&
    p117.unmapped === p117.unmappedExp && p117.unmapped > 0 && p117.seat === p117.seatExp && p117.mention === p117.mentionExp && !FORB_T41.test(p117.txt),
    `kartu=${p117.cards} tanpaLokasi=${p117.noPlaceShown}/${p117.noPlaceExp} tempat=${p117.places}/${p117.placesExp} rendah=${p117.low}/${p117.lowExp} tanpaSimpul=${p117.unmapped}/${p117.unmappedExp} seat=${p117.seat}/${p117.seatExp}`);

  await page.selectOption('#ofc-class', 'PENGHULU'); await page.waitForTimeout(200);
  const pen = await page.evaluate(() => { const c = [...document.querySelectorAll('.ofc-card')]; return { n: c.length, allPen: c.every((x) => x.querySelector('h3').textContent.includes('penghulu')), exp: window.adatViz.state.data.office_statements.filter((s) => s.classes.split('|').includes('PENGHULU')).length }; });
  await page.selectOption('#ofc-class', ''); await page.selectOption('#ofc-scope', 'REGION'); await page.waitForTimeout(200);
  const reg = await page.evaluate(() => { const c = [...document.querySelectorAll('.ofc-card')]; return { n: c.length, allReg: c.every((x) => x.querySelector('.ofc-badge.scope-REGION')) }; });
  await page.selectOption('#ofc-scope', ''); await page.setViewportSize({ width: 390, height: 844 }); await page.waitForTimeout(300);
  const mob = await page.evaluate(() => ({ hScroll: document.documentElement.scrollWidth - window.innerWidth, cards: document.querySelectorAll('.ofc-card').length }));
  ok('V-118 penyaring jabatan dan peran tempat bekerja (PENGHULU, REGION), dan panel tanpa gulir horizontal pada 390x844',
    pen.n === pen.exp && pen.n > 0 && pen.allPen && reg.n > 0 && reg.allReg && mob.hScroll <= 1 && mob.cards === 138, `penghulu=${pen.n}/${pen.exp} wilayah=${reg.n} mobHs=${mob.hScroll}`);

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${URL0}?tanpabantuan=1&tahun=1705&fokus=H:MARA_LAOUT_PADANG_1705`); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(500);
  const hp = await page.evaluate(() => {
    const items = [...document.querySelectorAll('#panel-body .ofc-place')]; const names = items.map((e) => e.querySelector('a, span[lang]')?.textContent.trim().toLowerCase());
    return { txt: document.getElementById('panel-body').innerText, places: items.length, hasSeat: !!document.querySelector('#panel-body .ofc-badge.scope-SEAT'), noDup: new Set(names).size === names.length };
  });
  await page.goto(`${URL0}?tanpabantuan=1&tahun=1682&fokus=H:SIRRENARRA_SILLIDA_1682`); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(500);
  const hn = await page.evaluate(() => document.getElementById('panel-body').innerText.includes('Lokasi dari bacaan'));
  ok('V-119 panel pemegang 1705 (Mara Laout) menampilkan "Lokasi dari bacaan" lewat irisan lokator dengan peran dan keyakinan; pemegang tanpa bacaan 1700+ tidak menampilkannya',
    hp.txt.includes('Lokasi dari bacaan') && hp.places >= 1 && hp.hasSeat && hp.noDup && hp.txt.includes('belum tentu benar') && !FORB_T41.test(hp.txt) && hn === false, `tempat=${hp.places} seat=${hp.hasSeat} tanpaUlang=${hp.noDup} pemegang1682tanpa=${hn === false}`);

  await page.goto(`${URL0}?tanpabantuan=1&tahun=1705`); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
  await page.locator('#btn-jabatan').click(); await page.selectOption('#ofc-mode', 'semua'); await page.waitForTimeout(250);
  const contrast = () => page.evaluate(() => {
    const parse = (c) => (c.match(/[\d.]+/g) || []).map(Number); const lum = (r, g, b) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
    const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c.length >= 3 && (c.length < 4 || c[3] > 0.5)) return c; } return [255, 255, 255]; };
    const ratio = (el) => { const f = parse(getComputedStyle(el).color); const b = bgOf(el); const a = lum(...f), c = lum(...b); return (Math.max(a, c) + 0.05) / (Math.min(a, c) + 0.05); };
    const sel = ['.ofc-badge.scope-SEAT', '.ofc-badge.scope-MENTIONED', '.ofc-badge.scope-REGION', '.ofc-conf.conf-LOW', '.ofc-noplace', '.ofc-badge.layer'];
    return sel.map((q) => { const e = document.querySelector(q); return e ? +ratio(e).toFixed(2) : null; });
  });
  const crL = await contrast(); await page.locator('#btn-theme').click(); await page.waitForTimeout(300); const theme2 = await page.evaluate(() => document.documentElement.dataset.theme); const crD = await contrast(); await page.locator('#btn-theme').click(); await page.waitForTimeout(200);
  const nums = (a) => a.filter((x) => x !== null);
  ok('V-120 kontras teks lencana peran, keyakinan, dan keterangan tanpa lokasi memenuhi AA (>= 4.5:1) pada mode terang dan gelap; bentuk garis lencana berbeda per peran (tidak hanya warna)',
    nums(crL).length >= 4 && nums(crL).every((x) => x >= 4.5) && nums(crD).length >= 4 && nums(crD).every((x) => x >= 4.5) && !!theme2,
    `terang=${crL.join('/')} gelap(${theme2})=${crD.join('/')}`);
}

// ---- V-121: pemberian jabatan (hanya dari kata kerja sumber) dan pemisahan istilah Melayu-Arab (sultan) dari label Belanda (keyser, koning, prins) ----
{
  const FORB_T121 = /(terbukti|dikonfirmasi|membuktikan|pasti|skor\b|peringkat|orang yang sama|identik)/i;
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${URL0}?tanpabantuan=1&tahun=1705`); await page.waitForFunction(() => document.body.dataset.ready === '1'); await page.waitForTimeout(400);
  await page.locator('#btn-jabatan').click(); await page.selectOption('#ofc-mode', 'semua'); await page.waitForTimeout(250);
  const r121 = await page.evaluate(() => {
    const os = window.adatViz.state.data.office_statements; const codes = (s) => (s.pemberian || 'TIDAK_DINYATAKAN').split('|');
    const cards = new Map([...document.querySelectorAll('.ofc-card')].map((c) => [c.dataset.id, c]));
    const l1Ok = os.filter((s) => s.classes.split('|').includes('KEYSER_KONING')).every((s) => cards.get(s.id)?.innerText.includes('eksonim VOC (L1)'));
    const sultanOnly = os.filter((s) => s.classes.split('|').includes('SULTAN') && !s.classes.split('|').some((c) => ['KEYSER_KONING', 'REGENT'].includes(c)));
    const sultanOk = sultanOnly.length > 0 && sultanOnly.every((s) => !cards.get(s.id)?.innerText.includes('eksonim VOC (L1)') && cards.get(s.id)?.innerText.includes('istilah sumber'));
    const opts = [...document.querySelectorAll('#ofc-class option')].map((o) => o.textContent);
    return { badges: document.querySelectorAll('.ofc-badge.pem').length, expBadges: os.reduce((n, s) => n + codes(s).filter((c) => c !== 'TIDAK_DINYATAKAN').length, 0),
      none: document.querySelectorAll('.ofc-pem').length, expNone: os.filter((s) => codes(s).every((c) => c === 'TIDAK_DINYATAKAN')).length, l1Ok, sultanOk,
      optSultan: opts.includes('sultan (istilah Melayu-Arab)'), optKeyser: opts.includes('keyser, koning, vorst, prins (label Belanda)'), optOld: opts.includes('sultan atau keyser'),
      caution: document.getElementById('panel-body').innerText };
  });
  await page.selectOption('#ofc-pem', 'DISETUJUI_VOC'); await page.waitForTimeout(200);
  const apr = await page.evaluate(() => ({ n: document.querySelectorAll('.ofc-card').length, exp: window.adatViz.state.data.office_statements.filter((s) => (s.pemberian || '').split('|').includes('DISETUJUI_VOC')).length,
    all: [...document.querySelectorAll('.ofc-card')].every((c) => c.innerText.includes('disetujui VOC (approbatie)')) }));
  await page.selectOption('#ofc-pem', ''); await page.waitForTimeout(150);
  const crPem = async () => page.evaluate(() => {
    const parse = (c) => (c.match(/[\d.]+/g) || []).map(Number); const lum = (r, g, b) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
    const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c.length >= 3 && (c.length < 4 || c[3] > 0.5)) return c; } return [255, 255, 255]; };
    const e = document.querySelector('.ofc-badge.pem'); if (!e) return null; const a = lum(...parse(getComputedStyle(e).color)), b = lum(...bgOf(e)); return +((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)).toFixed(2);
  });
  const cL = await crPem(); await page.locator('#btn-theme').click(); await page.waitForTimeout(250); const cD = await crPem(); await page.locator('#btn-theme').click(); await page.waitForTimeout(150);
  ok('V-121 pemberian jabatan hanya dari kata kerja kutipan (lencana sesuai data, "tidak dinyatakan" bila kosong, penyaring disetujui VOC), sultan dipisah dari keyser/koning (label Belanda L1), peringatan label Belanda, kontras AA terang dan gelap',
    r121.badges === r121.expBadges && r121.badges > 0 && r121.none === r121.expNone && r121.l1Ok && r121.sultanOk && r121.optSultan && r121.optKeyser && !r121.optOld &&
    r121.caution.includes('label Belanda (L1)') && r121.caution.includes('pelaku pemilihan atau pengangkatan tidak disimpulkan') && !FORB_T121.test(r121.caution) &&
    apr.n === apr.exp && apr.n > 0 && apr.all && cL !== null && cL >= 4.5 && cD !== null && cD >= 4.5,
    `lencana=${r121.badges}/${r121.expBadges} tanpa=${r121.none}/${r121.expNone} l1=${r121.l1Ok} sultan=${r121.sultanOk} disetujui=${apr.n}/${apr.exp} kontras=${cL}/${cD}`);
}

ok('V-16 tanpa galat konsol, galat halaman, atau HTTP >= 400', errs.length === 0, errs.slice(0, 3).join(' || '));
console.log(JSON.stringify(res));
await browser.close();
