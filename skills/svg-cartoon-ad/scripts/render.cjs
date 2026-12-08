// Deterministic frame renderer. The scene exposes window.__seek(tMs) (from anim.js) which
// sets every JS-driven property for that instant; CSS animations are paused + seeked too.
// Usage: node render.cjs <scene.html> <framesDir> <seconds> [fps=30] [jpegQuality=0 -> png] [fromFrame] [toFrame]
const PW = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROME = process.env.CHROME_PATH || undefined;
const { chromium } = require(PW); const fs = require('fs'); const path = require('path');
const [,, html, outDir, secs, fpsArg = '30', qArg = '0', fromArg, toArg] = process.argv;
(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const fps = +fpsArg, n = Math.round(+secs * fps), q = +qArg;
  const b = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox','--font-render-hinting=none'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  p.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exitCode = 2; });
  await p.goto('file://' + path.resolve(html)); await p.waitForFunction(() => window.__ready === true, null, { timeout: 15000 });
  await p.evaluate(() => document.fonts.ready);
  const from = fromArg ? +fromArg : 0, to = toArg ? +toArg : n;
  for (let i = from; i < to; i++) {
    const t = i * 1000 / fps;
    await p.evaluate(t => { document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); window.__seek(t); }, t);
    const f = `${outDir}/f${String(i).padStart(5, '0')}.${q ? 'jpg' : 'png'}`;
    await p.screenshot(q ? { path: f, type: 'jpeg', quality: q } : { path: f, type: 'png' });
    if ((i - from) % 60 === 0) console.log(`frame ${i} [${from}-${to})`);
  }
  await b.close(); console.log(`done ${from}-${to}`);
})().catch(e => { console.error(e); process.exit(1); });
