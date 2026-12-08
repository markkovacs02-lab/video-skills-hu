// Render still frames at given times (ms) for QA. Usage: node still.cjs <scene.html> <outPrefix> t1 t2 ...
const PW = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROME = process.env.CHROME_PATH || undefined;
const { chromium } = require(PW); const path = require('path');
const [,, html, out, ...ts] = process.argv;
(async () => {
  const b = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox', '--font-render-hinting=none'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exitCode = 2; });
  p.on('console', m => { if (m.type() === 'error') console.error('CONSOLE', m.text()); });
  await p.goto('file://' + path.resolve(html)); await p.waitForFunction(() => window.__ready === true, null, { timeout: 15000 });
  for (const t of ts) {
    const t0 = Date.now();
    await p.evaluate(t => { document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); window.__seek(t); }, +t);
    await p.screenshot({ path: `${out}-${t}.png` }); console.log(`${out}-${t}.png ${Date.now() - t0}ms`);
  }
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
