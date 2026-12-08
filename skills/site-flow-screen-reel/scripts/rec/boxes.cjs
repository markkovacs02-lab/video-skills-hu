const { chromium } = require("playwright");
const CHROME = `${process.env.HOME}/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome`;
(async () => {
  const b = await chromium.launch({ executablePath: CHROME });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ctx.route((u) => !u.href.startsWith("http://127.0.0.1:4392") || u.pathname.startsWith("/api/"), (r) => r.abort());
  const p = await ctx.newPage(); await p.goto("http://127.0.0.1:4392/demo-felujito/", { waitUntil: "networkidle" });
  const r = await p.evaluate(() => { const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top + scrollY, r.width, r.height].map(Math.round); };
    const btn = [...document.querySelectorAll("a,button")].find((e) => /Ajánlatot kérek/.test(e.textContent));
    return { btn: box(btn), ba: box(document.querySelector(".ba")), work: box(document.querySelector("#munkaink")), svc: box(document.querySelector("#szolgaltatasok")), tel: box(document.querySelector("a[href^='tel:']")) }; });
  console.log(JSON.stringify(r)); await b.close();
})();
