---
name: commons-photos-and-demo-video
description: Free, commercially usable real photos for a demo/sample website when Unsplash/Pexels block automated downloads (Wikimedia Commons API + contact sheet + EXIF/AI check + credits), and a crisp vertical scroll-and-click demo video of a local site built from Playwright frames + ffmpeg (for Instagram DMs). Use when a sample site needs stock photos without paid generation, or a 15-20 s phone video of a site.
---
# Commons photos + vertical demo video

## When to use
- Sample/demo website, no client photos, paid image generation not allowed.
- Someone wants a short vertical video (scroll + booking click-through) to send in DMs, and there is no deploy.

## Photos
1. Unsplash/Pexels/Openverse from curl: Unsplash `napi` = 401 "Authorization required", photo download = Anubis bot wall, Pexels = 403, api.openverse.org timed out (2026-10-22). Do NOT try to get past the bot wall. Use Wikimedia Commons.
2. Search + numbered contact sheet: `python3 -I scripts/commons.py <outdir> "query 1" "query 2" ...` (keeps JPEG, >=1500px, CC0/PD/CC BY/CC BY-SA). Then `Read <outdir>/sheet.jpg`.
   - Commons holds many old Unsplash originals under CC0: prefix queries with "Unsplash" ("Unsplash nails", "Unsplash skincare"). Best hit rate for lifestyle photos.
3. Bigger preview of a shortlist: `python3 -I scripts/pick.py pick.jpg set:index ...` and Read it.
4. Download 2000px renders + credits: `python3 -I scripts/fetch.py raw key=set:index ...` -> raw/*.jpg + raw/credits.json.
5. AI check: query `prop=categories|imageinfo&iiprop=metadata` per file; real camera Model + DateTimeOriginal in EXIF and no "AI-generated" category = keep. Descriptions that read AI-written are not proof either way.
6. Crop/encode with sharp (portrait 4:5 at 500/800, hero 600/900/1200 webp), credits page with title, author, source link, licence + link, "cropped and resized" (TASL for CC BY/BY-SA).

## Vertical video
- Use deterministic frames, not recordVideo (which is low-res): viewport 390x844, DPR 2, isMobile/hasTouch, iPhone UA; screenshot every frame (jpeg q88) while scrolling with easing in JS, 30 fps virtual timeline; ffmpeg `-framerate 30 -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart`. Result 780x1688, ~6 MB for 20 s.
- Example with tap-dot, typing and holds: `scripts/video-example.cjs`.

## Pitfalls
- Frames are captured slower than real time, so CSS scroll-reveal transitions show half-faded: before recording add `.reveal{transition:none}` and add the `in` class to all reveals.
- A smooth-scrolling "Book" button keeps scrolling after the click: call `window.scrollTo(0, window.scrollY)` before your own scroll.
- Aim for 15-20 s: holds of ~1.4 s hero, 1.6 s success screen, 1 frame per typed character.
- Skill QA scripts in client-site-quick-build hardcode `~/nexus_ai/node_modules/playwright`: agents that must not touch nexus_ai (e.g. webdev-agens) copy them and swap in a local `npm i playwright` + `executablePath` of `~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome`.
- Lighthouse on a local python http.server: the first run can show huge "Unattributable" TBT (77 perf); rerun twice before believing it (next runs 98-99).

- `fetch.py` now creates the output folder itself (2026-10-27: it crashed with FileNotFoundError on a fresh `raw/`).
- The Commons User-Agent must not carry anyone's personal email; the scripts use a neutral UA string.
- Non-English sites (e.g. Hungarian ő/ű): self-host the latin-ext subset of every font as well, with unicode-range, and check `document.fonts.check('16px "Font"', "őű")`.
- A checkbox label that contains a link: clicking the label centre can hit the link and leave the page (form data lost). Open such links with target=_blank, and tick the input directly in tests.
- A success tick inside a `<p>` gets overridden by `.done > p { color }` rules: exclude it (`p:not(.done-mark)`).

- Commons answers HTTP 429 after ~3-4 back-to-back search+thumbnail runs (2026-10-27): wrap get() in a retry with 5/10/15 s backoff and sleep ~0.3 s between thumbnails.
- Commons full-text search with long phrases returns little; use 1-3 word queries, and for niche subjects list `Category:...` members (generator=categorymembers&gcmtype=file, gcmlimit<=50 or imageinfo is dropped). Paint/renovation shots: `Category:Paint rollers`, `Category:House painting`.
- Reject: manufacturer renders (e.g. RAVAK, quartz-countertop brands: no EXIF, 'software based' in description), and anything from the USVI/Little Saint James government dump. Zoom-crop appliances for brand logos (Bosch on dishwashers); retouch small ones and say so in the credit.
- Some Flickr-origin photos are monochrome (JPEG components=1): check `file` output before choosing a hero.

## Check
- Read every contact sheet and the final screenshots/frames yourself; ffprobe the mp4 (duration, size).

- Reel footage at exactly 1080x1920: viewport 405x720 with deviceScaleFactor 8/3. On a live Netlify free-tier site hide `#nl-badge-frame` in the recording, set `spellcheck=false` on inputs (red squiggles under typed names), and hold the end still by copying the last frame file (not by screenshotting more frames, which can still animate). If a calendar's current month is nearly empty, page to the next month before picking a day.
- Pages with CSS animations or JS timers (floating mockups, chat demos): capture under CDP virtual time so every frame advances exactly 1/30 s: `Emulation.setVirtualTimePolicy({policy:"pause"})`, then per frame `{policy:"advance", budget:33.3}` + wait for `Emulation.virtualTimeBudgetExpired` + screenshot. A bigger budget fast-forwards a slow demo. Re-create the CDP session after each `page.goto`. Example: agents/webdev-agens/projects/simple-sites-london/docs/marketing/src/reel.cjs (2026-10-31).
- Ad images from real UI: lay them out in an HTML template at exact pixel size (1080x1350 feed, 1080x1920 story with ~250 px top / ~330 px bottom kept free for the story UI) and screenshot; put live UI captures (element screenshots at DPR 3) into CSS phone frames sized by height, not width, or they overflow the footer.

- Desktop footage at exactly 1920x1080 that still shows the laptop layout: viewport 1536x864 with deviceScaleFactor 1.25; draw an SVG mouse cursor and ease it to each click (2026-11-06, Borbély).
- Under CDP virtual time `page.screenshot` can hang forever at a fixed scroll position (the same frame every run, even with iframes removed). Recover: catch the timeout (screenshot timeout 3000), set the policy to plain `advance` (real time), wait 50 ms, pause again, retry. Costs ~1 frame of animation. Example: agents/webdev-agens/projects/borbely-demo/scripts/video.cjs.
- Embedded map iframes (OpenStreetMap): screenshot the iframe on a separate page first and swap it for that still image in the recorded page, so no tiles load mid-recording.
- Replay hero load-in animations after setup with `document.getAnimations().forEach(a => { a.cancel(); a.play(); })` once virtual time is paused. Fix the page clock (`page.clock.setFixedTime`) when the page shows live "open now" text.
- fetch.py retries HTTP 429 itself (10/30/60/120 s backoff) and skips images already in the folder, so after a crash just rerun the same command (credits.json is rebuilt from the API).
- Self-published or Flickr nail-art photos often have no camera EXIF at all; with no "AI-generated" category and a natural-looking hand they are fine to use.
- Check the uploader/author name before choosing a photo for a client sample: a competitor brand as author (e.g. "Criteria Pro Lash" on a lash studio preview) has to appear in the TASL credit, so pick another photo (k-agens 4441, 2026-11-12).
- Commons throttles non-standard thumbnail widths hard (2026-11-13: endless 429 "use thumbnail images in sizes listed on https://w.wiki/GHai"). fetch.py now asks for 1920 px, a standard width; keep to standard widths (e.g. 330, 500, 960, 1280, 1920) in any new script.

## Megosztott csomag
- Scripts: ./scripts/ (commons.py, fetch.py, pick.py, video-example.cjs)
- Kell hozza: Playwright, ffmpeg.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
