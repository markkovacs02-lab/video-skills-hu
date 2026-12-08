// Phone screenshots of the LOCAL demo build for the carousel (no /api/, no external requests).
const { chromium } = require("playwright");
const CHROME = `${process.env.HOME}/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome`;
const BASE = "http://127.0.0.1:4392";
(async () => {
  const b = await chromium.launch({ executablePath: CHROME });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ctx.route((u) => !u.href.startsWith(BASE) || u.pathname.startsWith("/api/"), (r) => r.abort());
  const p = await ctx.newPage();
  await p.goto(BASE + "/demo-felujito/", { waitUntil: "networkidle" });
  await p.addStyleTag({ content: "*{transition:none!important;animation:none!important}" });
  await p.evaluate(() => document.querySelectorAll("[class*=reveal]").forEach((e) => { e.classList.add("in", "visible", "is-visible"); e.style.opacity = 1; e.style.transform = "none"; }));
  await p.screenshot({ path: "c_top.png" }); await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 400) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 120)); } scrollTo(0, 0); }); await p.waitForTimeout(800); await p.screenshot({ path: "c_full.png", fullPage: true });
  const info = await p.evaluate(() => [...document.querySelectorAll("section, h2")].map((e) => [e.tagName, e.id, (e.textContent || "").trim().slice(0, 50), Math.round(e.getBoundingClientRect().top + scrollY)]));
  console.log(JSON.stringify(info));
  await b.close();
})();
