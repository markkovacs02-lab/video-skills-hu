// Builds a ~18 s vertical demo video (scroll + booking walkthrough) from deterministic frames.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const CHROME = `${process.env.HOME}/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome`;
const url = process.argv[2] || "http://127.0.0.1:4815/";
const outFile = process.argv[3] || path.join(__dirname, "..", "docs", "video", "fern-and-fig-demo.mp4");
const FPS = 30;
const frames = path.join(path.dirname(outFile), "frames");
const IPHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1";

(async () => {
  fs.rmSync(frames, { recursive: true, force: true });
  fs.mkdirSync(frames, { recursive: true });
  const browser = await chromium.launch({ executablePath: CHROME });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: IPHONE_UA });
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: "networkidle" });
  await page.waitForTimeout(1600);
  await page.evaluate(() => {
    document.documentElement.style.scrollBehavior = "auto";
    // Frames are captured slower than real time, so show scroll reveals in their final state
    const st = document.createElement("style");
    st.textContent = ".js .reveal{transition:none!important}";
    document.head.appendChild(st);
    document.querySelectorAll(".reveal").forEach((el) => el.classList.add("in"));
    const dot = document.createElement("div");
    dot.id = "tapdot";
    dot.style.cssText = "position:fixed;z-index:999;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;background:rgba(36,26,31,.28);border:2px solid rgba(255,255,255,.9);pointer-events:none;opacity:0;transition:opacity .15s,transform .25s;transform:scale(.6)";
    document.body.appendChild(dot);
  });

  let n = 0;
  const frame = async () => { await page.screenshot({ path: path.join(frames, String(n++).padStart(5, "0") + ".jpg"), type: "jpeg", quality: 88 }); };
  const hold = async (sec) => { for (let i = 0; i < Math.round(sec * FPS); i++) await frame(); };
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const scrollTo = async (targetY, sec) => {
    const startY = await page.evaluate(() => window.scrollY);
    const steps = Math.round(sec * FPS);
    for (let i = 1; i <= steps; i++) {
      await page.evaluate((y) => window.scrollTo(0, y), startY + (targetY - startY) * ease(i / steps));
      await frame();
    }
  };
  const yOf = (sel, offset = 0) => page.evaluate(([s, o]) => document.querySelector(s).getBoundingClientRect().top + window.scrollY - o, [sel, offset]);
  const tap = async (sel) => {
    const box = await page.locator(sel).first().boundingBox();
    const x = box.x + box.width / 2, y = box.y + box.height / 2;
    await page.evaluate(([x, y]) => { const d = document.getElementById("tapdot"); d.style.left = x + "px"; d.style.top = y + "px"; d.style.opacity = "1"; d.style.transform = "scale(1)"; }, [x, y]);
    await hold(0.25);
    await page.locator(sel).first().click();
    await hold(0.15);
    await page.evaluate(() => { const d = document.getElementById("tapdot"); d.style.opacity = "0"; d.style.transform = "scale(.6)"; });
    await hold(0.2);
  };
  const type = async (sel, text) => {
    await page.locator(sel).focus();
    for (const ch of text) { await page.keyboard.type(ch); await frame(); }
  };

  // 1. Hero
  await hold(1.4);
  // 2. Prices, switch tab
  await scrollTo(await yOf("#treatments", 70), 1.3);
  await hold(0.6);
  await tap("#tab-lashes");
  await hold(0.8);
  // 3. Book from the price list
  await tap('.price-row[data-name="Lash lift and tint"] .pr-book');
  await page.evaluate(() => window.scrollTo(0, window.scrollY)); // stop smooth scroll from the button
  await scrollTo(await yOf("#booker", 76), 1.1);
  await hold(0.4);
  // 4. Day, time, details
  await tap(".day >> nth=1");
  await scrollTo(await yOf("#bk-days", 120), 0.7);
  await hold(0.2);
  await tap(".time:not([disabled]) >> nth=2");
  await scrollTo(await yOf("#bk-name", 160), 0.8);
  await type("#bk-name", "Sophie");
  await type("#bk-phone", "07700 900123");
  await page.evaluate(() => document.activeElement.blur());
  await hold(0.3);
  await scrollTo(await yOf("#bk-summary", 300), 0.6);
  await hold(0.5);
  await tap("#bk-submit");
  await hold(0.9);
  await page.waitForSelector("#booker-done:not([hidden])");
  await scrollTo(await yOf("#booker", 90), 0.5);
  await hold(1.6);
  // 5. Gallery and find us
  await page.evaluate(() => document.querySelectorAll(".reveal").forEach((el) => el.classList.add("in")));
  await scrollTo(await yOf("#work", 70), 1.2);
  await hold(0.7);
  await scrollTo(await yOf("#visit", 70), 1.2);
  await hold(1.1);

  await browser.close();
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", path.join(frames, "%05d.jpg"),
    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", outFile]);
  console.log(`frames ${n}, ${(n / FPS).toFixed(1)} s -> ${outFile}`);
})();
