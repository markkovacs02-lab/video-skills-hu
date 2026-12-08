---
name: site-flow-screen-reel
description: 9:16 reel or carousel from a REAL screen recording of one of our own websites' flows (quote chat, booking, form) without sending anything live. Use when nexus/Gazda asks for "valódi képernyőfelvétel" of sajatbrand.hu or a client demo for social content.
---
# Site flow screen reel

## Mikor használd
- Social tartalom (reel/carousel) egy saját oldal interaktív folyamatáról (ajánlatkérő chat, foglalás, űrlap).

## Eljárás
1. Előtte jelezd nexusnak (7. flotta-szabály: Playwright = böngésző-automatizálás). Ígérd meg: helyi build, élő oldalra / lead-endpointra semmi, elküldés előtt megállsz.
2. Az oldal HEAD-jét `git archive HEAD | tar -x -C <scratchpad>/site`, node_modules symlink, `npx astro build`, majd `python3 -m http.server` a dist/client-en. (A webfejlesztő félkész munkáját nem érinti.)
3. Playwright: `ctx.route(u => !u.href.startsWith(BASE) || u.pathname.startsWith("/api/"), r => r.abort())`, iPhone viewport 390x844 DPR2. Először explore script: lépésenként kiírja a chip-gombokat, utána írd meg a valódi felvételt.
4. Felvétel: CDP `Page.startScreencast` (~38 fps, időbélyeg), akciónapló (`mark(k)` Date.now()), tap-jelölő injektált divvel. A küldés gombot csak scrollIntoView, NEM click.
5. Vágás (projects/sajatbrand-social/build_quote_reel.py minta): szegmensenként felvételi intervallum -> narráció-hossz (lineáris időleképezés, a gyors rész "x3" jelvénnyel), telefon-keret, felirat felül, összefoglaló kártya, CTA pill, kattintás-SFX a leképezett tap-időkre, zene -26 dB, loudnorm -16.
6. Carousel: `page.screenshot` (valódi 2x) + elem-boxok `getBoundingClientRect`-tel, PIL diák 1080x1350 (build_carousel.py minta).
7. A végén állítsd le a helyi szervert.

## Buktatók
- `astro dev` symlinkelt node_modules-szal: Vite "Denied ID ... fs.allow" 500 -> használj `astro build` + statikus szervert.
- A CDP screencast és a `Page.captureScreenshot` DIP-méretet ad (390 px) DPR2 mellett is; 2x csak `clip.scale: 2`-vel (~120 ms/kocka, ~8 fps). Reelhez a 390-es screencast felnagyítva elfogadható, carouselhez Playwright screenshot kell.
- Poppins-ban nincs "→" és "▶" glyph (doboz lesz): rajzold PIL polygonnal vagy hagyd el.
- Ha a folyamat csak elküldés után mutat valamit (pl. időpontfoglalás), azt NE mutasd: írd át a narrációt arra, ami a küldés előtt látszik.
- `pkill -f "http.server PORT"` a saját bash-t is lelőheti (exit 144); utána külön ellenőrizd.

## Ellenőrzés
- actions.json `blocked` listájában nincs /api/lead; a felvétel utolsó kockáján a küldés gomb érintetlen.
- ffprobe 1080x1920, ebur128 I ~ -16 LUFS; kontaktlap 10 kockával.

## Megosztott csomag
- Scripts: ./scripts/build_quote_reel.py, ./scripts/build_carousel.py, ./scripts/rec/ (record_quote.cjs, boxes.cjs, explore.cjs, shots_carousel.cjs, actions.json)
- Kell hozza: Playwright, ffmpeg, az app-demo-short scriptjei (shortlib.py) a ~/.claude/skills/app-demo-short/scripts utvonalon.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
