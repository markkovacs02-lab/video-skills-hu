// Explore the demo quote chat flow on the LOCAL static build; /api/* is blocked so nothing leaves the machine.
const { chromium } = require("playwright");
const CHROME = `${process.env.HOME}/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome`;
(async () => {
  const b = await chromium.launch({ executablePath: CHROME });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ctx.route(/\/api\//, (r) => { console.log("BLOCKED", r.request().method(), r.request().url()); r.abort(); });
  await ctx.route((u) => !u.href.startsWith("http://127.0.0.1:4392"), (r) => { console.log("EXTERNAL BLOCKED", r.request().url()); r.abort(); });
  const p = await ctx.newPage();
  await p.goto("http://127.0.0.1:4392/demo-felujito/", { waitUntil: "networkidle" });
  await p.screenshot({ path: "x0.png" });
  await p.locator("[data-open-chat]").first().click();
  for (let i = 1; i < 12; i++) {
    await p.waitForTimeout(2200);
    const chips = await p.locator("#qchat .qc-chips button").allInnerTexts();
    const forms = await p.locator("#qchat .qc-log form input").count();
    const last = await p.locator("#qchat .qc-log > *").last().innerText().catch(() => "");
    console.log(`STEP ${i} chips=${JSON.stringify(chips)} formInputs=${forms} last=${JSON.stringify(last.slice(0, 160))}`);
    await p.screenshot({ path: `x${i}.png` });
    if (chips.length) await p.locator("#qchat .qc-chips button").first().click();
    else if (forms) { console.log("FORM reached, stop"); break; }
    else { await p.locator("#qchat .qc-composer input").fill("80"); await p.locator("#qchat .qc-composer button").click(); }
  }
  await b.close();
})();
