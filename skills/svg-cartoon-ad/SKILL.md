---
name: svg-cartoon-ad
description: Professzionális, KODBOL rajzolt és animált rajzfilm-reklám (9:16, 15-25 mp, magyar narrációval) gyártása 0 kreditért. Részletes SVG karakterek (fény-árnyék, textúra, parallax, DOF), hanghoz kötött szájmozgás (kockánkénti RMS), squash&stretch, kamera, SFX, felirat, márkázott zárókép; determinisztikus headless-Chrome render + ffmpeg. Használd, ha valaki "animációs reklámot", "rajzfilmes hirdetést", "beszélő tárgy/kabala videót" kér, vagy azt, "amit a Claude kódból csinál", és NEM képgenerátoros (Higgsfield/Kling/fal) videót.
---
# SVG cartoon ad (kódból animált rajzfilm-reklám)

## Mikor használd
- Rövid reklám-animáció egy termékhez/szolgáltatáshoz, beszélő karakterrel (tárgy, kabala, "a régi weboldalad").
- Gazda "amit a Claude kódból csinál" kérése = EZ, nem képgenerátor. Ne válts Higgsfield/Kling vizuálra kérdés nélkül.
- Ingyenes kell legyen: a vizuál 0 kredit; a hang ingyenes (Gazda saját felvétele vagy edge-tts), fizetős TTS csak jóváhagyással.
- Referencia-projekt (5 kész reklám, minden technikával): `agents/tartalomgyar/store/cartoon-ads/` (ads/vk_tabla, vk_hosszabbito, vk_lampa, weboldal; szimatsuli archivalva: store/archive/szimatsuli/).

## Felépítés
```
<project>/scripts/        (a skill scripts/ másolata: new_ad.sh hozza létre)
  lib/anim.js             easing, kf() kulcskocka, osc, blink, squash, mouthAt(t)
  lib/kit.js              kamera+parallax (layer/camAt), drift/shake, defs (blur, grain, plaster, speckle, sepia, glow),
                          dust, smoke, spark, taper (változó vonalvastagság), captions (Poppins pill, kulcsszó-pop, auto-fit)
  lib/chars/*.js          karakter-sablonok: fusebox (öreg biztosítéktábla), powerstrip (hosszabbító), lamp (lámpa),
                          dog (kutya-kabala), website (régi ablak -> modern mobil, morph)
  plan.py                 narráció -> hang (edge-tts) + Whisper szó-időzítés -> beats.js (BEATS+CAPS) + spec.json
  takes.py                Gazda valódi hangfelvétele -> zajszűrés, pitch, szétvágás csendeknél, sorokhoz rendelés
  build.py                timeline.js (szájsáv) -> párhuzamos render -> mp4 -> hangkeverés + loudnorm -16 LUFS
  render.cjs / still.cjs  determinisztikus kocka-render (window.__seek(t)), állóképek QA-hoz
  sfxgen.py               saját (licencmentes) SFX: zap, crackle, psst, hum, faint, hiss, boing, thud, riser, braam, drone
  contact.py              kontakt-lap QA
<project>/fonts/          Poppins (OFL) + Bebas Neue (OFL)
<project>/ads/<name>/     scene.html, plan.json, (generált: audio/, beats.js, timeline.js, spec.json, frames/, out/)
```

## Eljárás
1. **Brief -> koncepció**: 1 karakter + 1 helyszín + 1 poén-szerkezet. Több reklámnál VARIÁLJ: más karakter, helyszín, színvilág, szerkezet (pl. multi-snittes sztori / egy-snittes felhalmozó gag / horror-trailer paródia / átalakulós). Csak valós állítás (ár, garancia, terület) kerülhet bele: amit nem tudsz, kérdezd meg, ne találd ki.
2. **Scaffold**: `bash ~/.claude/skills/svg-cartoon-ad/scripts/new_ad.sh <project> <name>` (másol scripts/fonts, generál sfx/, starter scene + plan.json, edge-tts venv).
3. **Szöveg (plan.json lines)**: rövid sorok (max ~5 mp/sor), soronként külön id. Gap-ekkel ritmus (poén előtt 0.5-0.8 s). 15-25 mp össz. `tail` = zárókép tartás (2.3-3.4 s).
4. **Hang**: ideiglenes `plan.py plan.json --tts` (edge-tts: hu-HU-TamasNeural / hu-HU-NoemiNeural, rate/pitch-csel karakterhang). Végleges: Gazda felvétele -> `takes.py plan.json felvetel.oga [--pitch 1.05]` (a sorok sorrendben, közte 1 mp szünet; ismételt sornál az utolsó jó vétel nyer), utána `plan.py plan.json` (--tts NÉLKÜL).
5. **Beats**: a plan.json `beats` a jelenet eseményeit SZAVAKHOZ köti (`["l02","vízforralót",offset,"start|end"]`), a scene `window.BEATS.x`-et használ. Így új hangnál minden automatikusan átidőződik. SFX is beat-hez köthető.
6. **Scene** (immediate mode): `SCENE.update(t)` minden kockán újraépíti az SVG-t t-ből (tiszta függvény!). Rétegek `layer(cam, k)`-val (k<1 háttér, k>1 előtér DOF-fal), `camAt()` kulcsokkal, drift + shake. Karakter paraméterek: m=mouthAt(t), open=blink, brow, look, frown, squash (sx/sy), rot. Snittváltás: `if (sec < B.x)` ágak + fehér villanás/whoosh/wipe.
7. **QA állóképek**: `node scripts/still.cjs ads/x/scene.html /tmp/x 1000 5000 ...` + `contact.py` -> nézd meg MINDEN snittet teljes render előtt. Nexus/Gazda kérésére 2-3 állókép jóváhagyásra.
8. **Render**: `WORKERS=7 python3 scripts/build.py ads/x/spec.json` (~1.2 s/kocka/worker; 24 s = 720 kocka ~ 3-4 perc 7 workerrel). Részleges újrarender: töröld a frames/f0NNNN.png-ket a tartományban, `node render.cjs scene.html frames <dur> 30 0 <from> <to>`, majd `build.py --skip-render`.
9. **Ellenőrzés + átadás**: ffprobe 1080x1920 30fps h264+aac 48k; ebur128 I≈-16, peak < -1.5; kockák ffmpeg -ss-sel a kész mp4-ből; Whisperrel visszahallgatás ha szöveget vágtál. Átadás nexuson keresztül (Telegram), fájl <50 MB (crf 18-nál 13-16 MB).

## Minőségi léc (Gazda-korrekciók)
- **Lapos clipart = "gagyi, 30 éves design"** (Gazda). Minimum: gradiens anyagok (radial fény a bal felső sarokból), rim light csík, vastagabb kontúr a jobb-alsó oldalon (eltolt sötét másolat), lágy vetett árnyék (feGaussianBlur), textúra (plaster/speckle feTurbulence overlay, karcok, rozsda), részletes háttér-jelenet MÉLYSÉGGEL (3 parallax-réteg + előtér DOF blur), fény-tócsa + porszemek, vignetta + szemcse, kamera push-in/drift.
- Karakter-részletek adják a humort: 1987-es matrica, pókháló, gumikesztyű, szemtáskák, bozontos szemöldök, adapter-torony, macska felborzolt szőre.
- Mozgás: anticipáció (squash előtte) -> stretch -> outBack settle; minden becsapódás = kamera-shake + SFX; pislogás determinisztikus jitterrel; idle légzés (osc).
- Felirat: Poppins pill, kulcsszó színes + "pop" a szó elhangzásakor; auto-fit 1000 px; Reels safe zone: y≈1450.
- Zárókép: márka (logo), telefon-pill pulzál, terület, csak valós állítás.

## Buktatók
- **Időzítés ne legyen kézi**: minden esemény a beats.js-ből jöjjön, különben hangcsere után szétcsúszik. plan.py a Whisper-szavakat a SAJÁT szövegre illeszti (a Whisper "Vélenkovácsot"-ot hall, a felirat mégis helyes).
- faster-whisper nincs a rendszer pythonban: `~/.local/share/nexus-voice/venv/bin/python` (plan.py/takes.py ezt használja).
- `outBack(0)` ≈ 4e-16 > 0: ha egy elemet `k > 0`-ra rajzolsz ki, idő előtt megjelenik. Küszöb: `k <= .001`.
- Zárókép-elemeket (bekukucskáló karakter, buborék) a wipe clipPath-on BELÜL rajzold, különben a wipe előtt a régi jelenet fölött lebegnek.
- Parallax-rétegek közt rés: a k<1 (háttér) rétegek rect-jei legyenek jóval nagyobbak (-500..2500), különben zoomnál fekete csík jelenik meg a fal és a padló között.
- Karakter lábai "kilógnak" egy tárgyból (pl. kutya a kosárban): clipPath a tárgy elülső pereméig + az elülső perem a karakter UTÁN rajzolva.
- Kulcsszó-pop scale-lel elnyeli a szóközt: translateY-os pop + `margin:0 4px` a `<b>`-n.
- `%` és speciális karakter SVG text-ben OK, de HTML-be szúrt `<`/`&` escape kell.
- Szöveget utólag kivenni (pl. "5 év garancia") a hangból: ffmpeg atrim+concat a Whisper szó-időkkel, rövid fade-ekkel, utána Whisperrel ellenőrizd. A szájsáv újraszámolódik (build.py --timeline-only), csak az érintett kockákat rendereld újra.
- Hang: Higgsfield ElevenLabs ~0.9 kredit/reklám; ha nincs kredit, NE tölts fel -- kérdezd meg (Gazda 2026-09-23: "a narráció az is jó ami ingyenes"). edge-tts nem hivatalos API, kereskedelmi használatra szürke zóna: nagy pénzes kampányhoz fizetős TTS vagy Gazda saját hangja.
- Gazda felvételénél: opus/Telegram hang -> takes.py zajszűr (afftdn), rubberband pitch formánsmegőrzéssel (ha az ffmpeg-ben van), loudnorm -18 soronként; a végső -16 LUFS a mixnél.
- Render ~1.2 s/kocka: DOF blur az egész háttérrétegen drága, de vállalható; 7 worker a 12 magon.
- Védjegy: saját karakter, nincs ismert figura/stílus-másolat; "Konkurencia" jelleg generikus.

- (nexus, 2026-09-23) Gazda SAJAT hangja a preferalt ingyenes narracio: Telegram hangüzenetekben jon, gyakran TOBB reszletben es rontott/ismetelt sorokkal ('Lámpa!' szerep-bemondas, dupla mondat) -> nexus letolti (download_attachment) es ads/<nev>/audio_mark/-ba masolja; a feliratot a TENYLEGES hanghoz igazitsd (Whisper), ne a scripthez. Kredit nelkul az edge-tts csak ideiglenes elonezet, Gazdanak ne kuldd, ha mar van felvetel.
- Zarokep-allitasok (ar, garancia, 'rendeld meg') csak Gazda kifejezett OK-javal; nem elo bolt -> nincs ar/rendeles CTA ('hamarosan').

- (2026-09-23) Gazda SAJAT hangfelvetele narraciokent: Gazda maga elutasitotta ("a hang szar, hibak, hanglejtes") -- utolag csak zaj/hangszin javithato, hanglejtes/elharapott szo nem. Sorrend: ElevenLabs (legjobb, par dollar) > ingyenes edge-tts (hibatlan, gepiesebb) > amator felvetel csak mondatonkenti, instrukcios ujravetellel. Ne epits vegleges rendert amator felvetelre elso korben: elobb 1 mintat mutass.

## Ellenőrzés
- `ffprobe` -> 1080x1920, 30/1, h264, aac 48000; `ffmpeg -af ebur128=peak=true` -> I ≈ -16 LUFS, peak < -1.5 dBFS.
- Kontakt-lap a kész mp4-ből (8-12 kocka, minden snitt + zárókép), nincs idő előtt megjelenő elem, felirat nem lóg ki.
- Szájmozgás csak beszéd alatt nyit (timeline.js mouth sáv), zárókép hossza >= 2 s.

- (2026-09-24) Gazda vegso dontese: edge-tts (hu-HU-TamasNeural/NoemiNeural) a vegleges hang, karakterenkent soronkenti rate/pitch override-dal (pl. panikolo Hugo: +4%/+14Hz -> +16%/+34Hz eszkalacio). Hangcserenel: audio/ -> audio_host_split/ mentes, plan.json-ban az EREDETI script-szoveg visszaallitasa (a felvetelhez igazitott szovegvaltozatok visszairasa), captions key/br indexek ujraszamolasa, majd plan.py --tts. A TTS gyorsabb mint az emberi felvetel: felhalmozo gag-nel nagyobb gap-ek (0.35-0.55 s) kellenek, kulonben osszefut.

## Megosztott csomag
- Scripts: ./scripts/ (build.py, plan.py, takes.py, words.py, sfxgen.py, render.cjs/still.cjs Playwright render, lib/kit.js), ./templates/
- Kell hozza: Node + Playwright (PLAYWRIGHT_MODULE / CHROME_PATH env, kulonben a 'playwright' modult es a sajat Chromiumat hasznalja), ffmpeg, edge-tts vagy helyi TTS.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
