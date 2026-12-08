// Deterministic recording of a scripted phone UI flow (faceless shorts): the page exposes window.AT(t), which sets the
// whole visual state for time t (finger taps, swipes, screen changes), and window.RECTS(), boxes of [data-r] elements.
// Usage: NODE_PATH=~/nexus_ai/node_modules node record_flow.cjs <url-with-#json> <out.mp4> <seconds>
// Writes <out>.rects.json: {name: {t, box: [x, y, w, h], t_last, box_last}} = first / last time each element is visible, frame fractions.
// Viewport 390x693 @2x = 780x1386, i.e. exactly 9:16 once scaled to 1080x1920. VIEWPORT=540x960 records a full 1080x1920 stage.
// A page may expose window.READY (promise) for async setup; RECTS is optional.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const CHROME = `${process.env.HOME}/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome`;
const [url, outFile, secArg] = process.argv.slice(2);
if (!url || !outFile || !secArg) { console.error("usage: record_flow.cjs <url> <out.mp4> <seconds>"); process.exit(2); }
const FPS = 30, TOTAL = Number(secArg);
const frames = outFile.replace(/\.mp4$/, "") + "_frames";

(async () => {
  fs.rmSync(frames, { recursive: true, force: true });
  fs.mkdirSync(frames, { recursive: true });
  const browser = await chromium.launch({ executablePath: CHROME, args: ["--allow-file-access-from-files"] });
  const [VW, VH] = (process.env.VIEWPORT || "390x693").split("x").map(Number);
  const ctx = await browser.newContext({ viewport: { width: VW, height: VH }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: "load", timeout: 60000 });
  await page.evaluate(() => window.READY);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(500);
  const rects = {};
  const n = Math.round(TOTAL * FPS);
  for (let i = 0; i < n; i++) {
    const t = i / FPS;
    await page.evaluate((t) => window.AT(t), t);
    if (i % 3 === 0) {
      const r = await page.evaluate(() => (typeof window.RECTS === "function" ? window.RECTS() : {}));
      for (const [k, box] of Object.entries(r)) {
        if (!(box[1] < 1 && box[1] + box[3] > 0)) continue;
        if (!rects[k]) rects[k] = { t: +t.toFixed(2), box };
        rects[k].t_last = +t.toFixed(2); rects[k].box_last = box;
      }
    }
    await page.screenshot({ path: path.join(frames, String(i).padStart(5, "0") + ".jpg"), type: "jpeg", quality: 90 });
  }
  await browser.close();
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", path.join(frames, "%05d.jpg"),
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", outFile]);
  fs.writeFileSync(outFile.replace(/\.mp4$/, ".rects.json"), JSON.stringify(rects, null, 1));
  fs.rmSync(frames, { recursive: true, force: true });
  console.log(`frames ${n}, ${TOTAL.toFixed(2)} s -> ${outFile}`);
})();
