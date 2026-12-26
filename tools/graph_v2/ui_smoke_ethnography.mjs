// Uji asap UI headless untuk tautan header Etnografi di Graf v2 dan Atlas Etnografi SWK v2 (:8097).
// Pemakaian: node tools/graph_v2/ui_smoke_ethnography.mjs [url]
import { createRequire } from 'module';

const require = createRequire(
  process.env.PW_REQUIRE_FROM || '/Users/ladangid/Documents/wsl-recovery/naro/tanah/frontend/package.json'
);
const { chromium } = require('playwright');

const URL0 = process.argv[2] || 'http://127.0.0.1:8097/';

const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});

const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
const failedUrls = [];
page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));
page.on('response', (res) => {
  if (res.status() >= 400) failedUrls.push(`${res.status()} ${res.url()}`);
});
page.on('console', (msg) => {
  if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
});

await page.goto(URL0, { waitUntil: 'networkidle', timeout: 30000 });
const tabCountEthno = await page.locator('#view-tabs [data-view="ethnography"]').count();
if (tabCountEthno !== 0) {
  throw new Error(`Ethnography tab must NOT be in #view-tabs, found ${tabCountEthno}`);
}

await page.waitForSelector('#link-etnografi', { timeout: 10000 });
await Promise.all([
  page.waitForNavigation({ waitUntil: 'networkidle', timeout: 30000 }),
  page.click('#link-etnografi'),
]);
await page.waitForSelector('#etn-root .etn-editorial-card', { timeout: 15000 });

const summary = await page.evaluate(() => {
  const kpis = document.querySelectorAll('.etn-kpi-card').length;
  const chips = document.querySelectorAll('.etn-theme-chip').length;
  const cards = document.querySelectorAll('.etn-editorial-card').length;
  const tables = Array.from(document.querySelectorAll('#etn-root .etn-table tbody')).map(
    (tb) => tb.querySelectorAll('tr').length
  );
  const hasMap = !!document.querySelector('#etn-spatial-map');
  const hasChartThemes = !!document.querySelector('#etn-chart-themes svg');
  const hasChartMatrix = !!document.querySelector('#etn-chart-matrix svg');
  const bodyText = document.body.innerText || '';
  return {
    url: window.location.href,
    kpis,
    chips,
    cards,
    tables,
    hasMap,
    hasChartThemes,
    hasChartMatrix,
    hasUncheckedLabel: bodyText.includes('HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI'),
    hasKerbau: bodyText.includes('Membantai Kerbau'),
  };
});

if (summary.hasUncheckedLabel) {
  throw new Error('Found raw HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI label in ethnography page DOM');
}
if (
  !summary.hasKerbau ||
  summary.kpis < 5 ||
  summary.chips < 9 ||
  summary.cards < 60 ||
  !summary.hasMap ||
  !summary.hasChartThemes ||
  !summary.hasChartMatrix
) {
  throw new Error(`Unexpected ethnography UI structure: ${JSON.stringify(summary)}`);
}

await page.selectOption('#etn-theme-select', 'RITUAL_MEMBANTAI_KERBAU');
const kerbauCards = await page.evaluate(() => document.querySelectorAll('.etn-editorial-card').length);
if (kerbauCards < 8 || kerbauCards >= summary.cards) {
  throw new Error(`Theme filter RITUAL_MEMBANTAI_KERBAU unexpected card count: ${kerbauCards}`);
}

await page.click('#btn-view-table');
const kerbauTableRows = await page.evaluate(
  () => document.querySelectorAll('#etn-root .etn-table tbody')[0].querySelectorAll('tr').length
);
if (kerbauTableRows !== kerbauCards) {
  throw new Error(`Table toggle mismatch: cards=${kerbauCards} vs tableRows=${kerbauTableRows}`);
}

const realErrors = errors.filter((e) => !e.includes('status of 404'));
const nonBenign404 = failedUrls.filter((u) => !u.includes('favicon.ico') && !u.includes('/enclosure/api/config'));
if (realErrors.length > 0 || nonBenign404.length > 0) {
  throw new Error(`Browser errors detected:\n${realErrors.join('\n')}\nHTTP >=400:\n${nonBenign404.join('\n')}`);
}

await browser.close();
console.log(JSON.stringify({ ok: true, summary, kerbauCards, kerbauTableRows }, null, 2));
