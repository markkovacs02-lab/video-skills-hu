// Screen recording of the demo quote chat (nexus 3498): LOCAL static build only, every /api/ and external request is
// aborted in the browser, and the run stops BEFORE the "send" button. CDP screencast frames + action log -> frames/, actions.json.
const { chromium } = require("playwright");
const fs = require("fs");
const CHROME = `${process.env.HOME}/.cache/ms-playwright/chromium-1228/chrome-linux64/chrome`;
const BASE = "http://127.0.0.1:4392";
const UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1";
(async () => {
  fs.rmSync("frames", { recursive: true, force: true }); fs.mkdirSync("frames");
  const b = await chromium.launch({ executablePath: CHROME });
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: UA });
  const blocked = [];
  await ctx.route((u) => !u.href.startsWith(BASE) || u.pathname.startsWith("/api/"), (r) => { blocked.push(r.request().url()); r.abort(); });
  const p = await ctx.newPage();
  await p.goto(BASE + "/demo-felujito/", { waitUntil: "networkidle" });
  await p.waitForTimeout(800);
  // tap marker: a soft circle where the finger lands
  await p.addInitScript(() => {});
  await p.evaluate(() => {
    const s = document.createElement("style");
    s.textContent = ".__tap{position:fixed;z-index:2147483647;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(255,212,0,.55);border:3px solid rgba(255,255,255,.9);pointer-events:none;animation:__t .55s ease-out forwards}@keyframes __t{0%{transform:scale(.4);opacity:1}100%{transform:scale(1.4);opacity:0}}";
    document.head.appendChild(s);
    window.__tap = (x, y) => { const d = document.createElement("div"); d.className = "__tap"; d.style.left = x + "px"; d.style.top = y + "px"; document.body.appendChild(d); setTimeout(() => d.remove(), 700); };
  });
  const cdp = await ctx.newCDPSession(p); const frames = []; let n = 0;
  cdp.on("Page.screencastFrame", async (f) => {
    const name = `frames/f${String(n++).padStart(5, "0")}.jpg`; fs.writeFileSync(name, Buffer.from(f.data, "base64"));
    frames.push([f.metadata.timestamp, name]); await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: 780, maxHeight: 1688, everyNthFrame: 1 });
  const acts = []; const mark = (k) => acts.push([Date.now() / 1000, k]);
  const tap = async (loc, k) => {
    await loc.scrollIntoViewIfNeeded(); const bb = await loc.boundingBox();
    await p.evaluate(([x, y]) => window.__tap(x, y), [bb.x + bb.width / 2, bb.y + bb.height / 2]); mark(k); await p.waitForTimeout(180); await loc.click();
  };
  const chip = (txt) => p.locator("#qchat .qc-chips button", { hasText: txt }).first();
  const waitChip = async (txt) => { await chip(txt).waitFor({ state: "visible", timeout: 15000 }); await p.waitForTimeout(450); };
  mark("start"); await p.waitForTimeout(1500);
  await tap(p.locator("[data-open-chat]").first(), "open");
  await waitChip("Fürdőszoba"); await p.waitForTimeout(500); await tap(chip("Fürdőszoba"), "type");
  const comp = p.locator("#qchat .qc-composer input");
  await p.waitForTimeout(1600); mark("m2"); await comp.click(); await comp.type("6", { delay: 160 }); await p.waitForTimeout(300);
  await tap(p.locator("#qchat .qc-composer button"), "m2send");
  for (const [txt, k] of [["Átlagos", "state"], ["Önök szerezzék be", "material"], ["Budapest", "where"], ["1-2 hónapon belül", "when"], ["1-5 M Ft", "budget"], ["Most nincs fotóm", "photo"]]) {
    await waitChip(txt); await tap(chip(txt), k);
  }
  const form = p.locator("#qchat .qc-log form").last(); await form.waitFor({ timeout: 15000 }); await p.waitForTimeout(700);
  await form.scrollIntoViewIfNeeded(); mark("form");
  const fld = (nm) => form.locator(`[name=${nm}]`);
  await tap(fld("name"), "name"); await fld("name").type("Minta Anna", { delay: 70 });
  await tap(fld("phone"), "phone"); await fld("phone").type("+36 30 000 0000", { delay: 55 });
  await tap(fld("consent"), "consent"); await p.waitForTimeout(400);
  // STOP here: the send button is only highlighted, never clicked.
  const send = form.locator("button[type=submit]"); await send.scrollIntoViewIfNeeded(); mark("stop"); await p.waitForTimeout(2500); mark("end");
  await cdp.send("Page.stopScreencast"); await p.waitForTimeout(300);
  fs.writeFileSync("actions.json", JSON.stringify({ frames, acts, blocked }, null, 1));
  console.log("frames", frames.length, "dur", (frames.at(-1)[0] - frames[0][0]).toFixed(1), "blocked", blocked);
  await b.close();
})();
