// Deterministic vertical screen recording of a website (phone viewport), for app-demo inserts.
// Usage: NODE_PATH=~/nexus_ai/node_modules node record_site.cjs <url> <out.mp4> [seconds=20] [maxStops=7]
// Scrolls section by section (eased scroll + hold). Frames are screenshots, so the result is crisp 780x1688.
// Privacy (old client sites shown "before"): MASK_RE="regex" replaces matching text with blocks, BLUR_SEL="css" blurs those elements
// (logos, header banners). Always mask names/phones/emails of third-party sites.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const CHROME = `${process.env.HOME}/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome`;
const [url, outFile, secArg, stopsArg] = process.argv.slice(2);
if (!url || !outFile) { console.error("usage: record_site.cjs <url> <out.mp4> [seconds] [maxStops]"); process.exit(2); }
const FPS = 30, TOTAL = Number(secArg || 20), MAX_STOPS = Number(stopsArg || 7);
const frames = outFile.replace(/\.mp4$/, "") + "_frames";
const IPHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1";

(async () => {
  fs.rmSync(frames, { recursive: true, force: true });
  fs.mkdirSync(frames, { recursive: true });
  const browser = await chromium.launch({ executablePath: CHROME });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: IPHONE_UA });
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForTimeout(1500);
  // Frames are captured slower than real time: kill transitions/animations and force scroll reveals to their final state
  await page.addStyleTag({ content: "*,*::before,*::after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important;scroll-behavior:auto!important}" });
  await page.evaluate(() => {
    document.querySelectorAll("[class*=reveal],[class*=fade],[data-aos]").forEach((el) => { el.classList.add("in", "visible", "is-visible", "aos-animate"); el.style.opacity = "1"; el.style.transform = "none"; });
    document.querySelectorAll("img[loading=lazy]").forEach((i) => (i.loading = "eager"));
  });
  if (process.env.MASK_RE || process.env.BLUR_SEL) {
    await page.evaluate(([re, sel]) => {
      if (re) {
        const rx = new RegExp(re, "gi"); const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        const nodes = []; while (w.nextNode()) nodes.push(w.currentNode);
        nodes.forEach((n) => { if (rx.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(rx, (m) => "█".repeat(Math.min(m.length, 14))); rx.lastIndex = 0; });
      }
      if (sel) document.querySelectorAll(sel).forEach((el) => { el.style.filter = "blur(14px)"; });
    }, [process.env.MASK_RE || "", process.env.BLUR_SEL || ""]);
  }
  // Scroll stops = tops of top-level sections, capped and evenly sampled
  const { stops, maxY } = await page.evaluate(([maxStops, firstN]) => {
    const maxY = document.documentElement.scrollHeight - innerHeight;
    let ys = [...document.querySelectorAll("main > section, body > section, section[id], footer")]
      .map((e) => Math.round(e.getBoundingClientRect().top + scrollY - 10)).filter((y) => y > 200 && y <= maxY + 10);
    ys = [...new Set(ys)].sort((a, b) => a - b);
    if (firstN) ys = ys.slice(0, firstN);   // FIRST_SECTIONS=n: stay in the top of the page (e.g. skip people / contact sections)
    if (ys.length > maxStops) ys = Array.from({ length: maxStops }, (_, i) => ys[Math.round((i * (ys.length - 1)) / (maxStops - 1))]);
    return { stops: ys.map((y) => Math.min(y, maxY)), maxY };
  }, [MAX_STOPS, Number(process.env.FIRST_SECTIONS || 0)]);
  if (!stops.length) for (let i = 1; i <= MAX_STOPS; i++) stops.push(Math.round((maxY * i) / MAX_STOPS));

  let n = 0;
  const frame = async () => { await page.screenshot({ path: path.join(frames, String(n++).padStart(5, "0") + ".jpg"), type: "jpeg", quality: 88 }); };
  const hold = async (sec) => { for (let i = 0; i < Math.round(sec * FPS); i++) await frame(); };
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const scrollTo = async (targetY, sec) => {
    const startY = await page.evaluate(() => window.scrollY);
    const steps = Math.round(sec * FPS);
    for (let i = 1; i <= steps; i++) { await page.evaluate((y) => window.scrollTo(0, y), startY + (targetY - startY) * ease(i / steps)); await frame(); }
  };

  const firstHold = Number(process.env.FIRST_HOLD || 1.6);   // FIRST_HOLD=s: keep the hero on screen longer (notes on the title)
  const per = Math.max(1.2, (TOTAL - firstHold) / stops.length);   // seconds per stop: 45% scroll, 55% hold
  await hold(firstHold);
  for (const y of stops) { await scrollTo(y, per * 0.45); await hold(per * 0.55); }
  await browser.close();
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", path.join(frames, "%05d.jpg"),
    "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", outFile]);  // non-mobile pages can give odd heights
  fs.rmSync(frames, { recursive: true, force: true });
  console.log(`frames ${n}, ${(n / FPS).toFixed(1)} s, ${stops.length} stops -> ${outFile}`);
})();
