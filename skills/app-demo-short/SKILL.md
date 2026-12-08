---
name: app-demo-short
description: Gazda beszélős (talking head) videójából pörgős 9:16 TikTok/Reels/Shorts vágás megkeresés-szerzéshez (weboldal + AI-szolgáltatás): jump cut, punch-in/whip/shake 2-3 mp-enként, procedurális B-roll (telefon-értesítések, számláló, grafikon, kereső #1, térkép, ikonok, slam-szöveg), szóról szóra felirat, emoji pop-up, SFX, zene, CTA. Használd, ha nexus Gazda arcos klipjeit küldi, vagy "app-demo"/talking-head short kell.
---
# Talking-head short (app-demo sorozat)

## Mikor használd
- nexus/Gazda talking-head rövidvideót kér (Gazda csak magát veszi fel, a vágás a te dolgod).
- Gazda nyers klipjei Telegram -> nexus útvonalon érkeznek.
- Kontextus (nexus 3214, 2026-10-26): NEM építünk appot, nincs képernyőfelvétel. A régi split-screen változat (build_appdemo.py) csak akkor kell, ha mégis van képernyőfelvétel.

## Eljárás
1. Projekt: `agents/tartalomgyar/store/app-demo/` (a README.md a teljes leírás). Új munka: `jobs/<slug>/raw/`, ide a klipek, és `tools/short_template.json` -> `spec.json`.
2. A `script` mezőbe kerül Gazda szövege (a felirat helyesírásához), a `hook.text`-be 4-8 szavas kérdés vagy állítás, a `cta.lines`-ba a kommentkulcsszó.
3. `python3 tools/build_short.py jobs/<slug>/spec.json --transcribe-only` -> ellenőrizd a kivágott és megtartott szavakat.
4. A `broll` lista kifejezésekre horgonyozva: minden 4-6 mp-ben legyen egy betét, ~40-50% beszédlefedettség. Full betét 1.5-3 mp, card 1.8-2 mp. Card módban a telefon helyett értesítés-stack jelenik meg (olvasható). `pops`: 4-6 emoji, `keys`: 1-3 szó.
5. Build (~2.5 perc / 35 mp). Ellenőrizd Read-del a `_contact.jpg`-t és a `_density.png`-t. A `_report.md` Cut density sora alapján legyen 1-2 mp átlagos váltás, és a leghosszabb állókép ne legyen több 4.5 mp-nél.
6. Átadás nexusnak az MP4 útvonalával. Gazda OK-ja nélkül sehova nem kerül ki. Fizetős AI-klip (Higgsfield/Kling) csak kredit-OK után kerülhet `kind: clip` betétként.

## Effektek (v2, nexus 3217)
- A `effects` lista a vetted `effects` skill (agents/tartalomgyar/.claude/skills/effects, VETTING.md) fx.py-át futtatja a zoomolt arc-videón; a mintát a test3/spec_v2.json adja.
- Egy videóba 5-6 effekt + 1-2 mg-betét kerüljön; full B-roll-lal nem fedhetik át egymást.
- A szerző neve/handle-je sok effektben default (headline-wall, glass-widgets "Edited by Claude", pastel-word, cover-star): mindig add meg a saját szövegünket, és nézd át a kockákat.
- Nincs a publikus csomagban: badge-unlock, zoom-through, engraving, eye-dropper, depth-scatter. Helyettesítők: apple-toggles, rabbit-hole, red-collage.

## 2. sablon: green screen a képernyőfelvétel előtt (weboldalas leadek, nexus 3218)
- `tools/build_greenscreen.py` + `tools/greenscreen_template.json`, a README "Template 2" része alapján. Gazda kivágva lent, mögötte a régi oldal, aztán az új oldal telefon-nézetben, piros karikákkal, "Nem biztonságos" sávval, zoommal és nagy számmal.
- Harmadik fél régi oldalán KÖTELEZŐ a maszk (MASK_RE: telefon, e-mail, domain; BLUR_SEL: logó/fejléc), a böngészősávban a domain kitakarva. Publikus videóhoz ügyfél-hozzájárulás vagy erősebb anonimizálás kell.
- Elrendezés (nexus 3228): Gazda kicsi (max. 38% magasság), a jobb alsó sarokban; az oldal a felső 62%-ban teljes szélességben. A címke, a szám és a felirat a bal alsó sötét sávba kerül. A riport "Note visibility" listája mutatja, ha egy karika Gazda mögé vagy a sáv alá esne. A nagy, középre tett kivágott alakot elutasították, mert eltakarta a lényeget.
- Ha egy jegyzet a hero-ra mutat, a felvételnél FIRST_HOLD=3.4 kell, különben a kiemelés már legörgetett tartalomra esik.
- Új oldalnál FIRST_SECTIONS=3: a felvétel ne érjen el az alapító fotójáig vagy a telefonszámig (UgyfelA-szabály, nexus 3216).

## 3. sablon: arc nélküli (faceless) weboldalas short (nexus 3233)
- `tools/build_faceless.py jobs/<slug>/spec.json`, a minta a `jobs/faceless-oldal/` (spec.json, site/phone.html, SOURCES.md). A hang mondatonként egy wav, és a script/Whisper szóidőzítés vezérel mindent.
- A képernyők egy HTML-ben vannak (régi oldal, keresőlista, új oldal, hívás, zárolt képernyő + értesítés). A `window.AT(t)` időfüggvény adja az állapotot, a `tools/record_flow.cjs` kockánként veszi fel. Az ujj-tap/swipe eseményidők a spec `events` mezőjéből jönnek, kifejezésekként ("számot+0.1", "s4" = a 4. mondat eleje).
- A jegyzetek a felvevő által mért `data-r` dobozokra mutatnak (`"r": "num"`, `"notif@last"`). A riport "Note visibility" szekciója jelzi, ha valami képen kívül vagy felirat alá esik. Ha a jegyzet egy zoom-átmenetbe esik, adj neki +0.3 offsetet.
- Kép teteje (URL-sáv) zoomolásakor `"free": true, "fy": 0.2` kell, különben a nézet-clamp levágja a karikát.
- A teljes szélességű elemet ne karikázd be (túllóg). Adj kisebb `data-r` célt (pl. a "Nem biztonságos" span, egy menüpont).
- Kitalált cég, nem létező szám, a domaineket DNS-sel ellenőrizd. Valódi cég vagy ügyfél nem kerülhet bele.
- Motion-design változat (nexus 3237, "komolyabb animáció"): `tools/build_motion.py jobs/faceless-oldal/spec_v2.json`. Az egész kép egy HTML-színpad (stage.html: CSS 3D telefon-mockup + kamera-kulcsok `cam` (s/rx/ry/focus/fy/spin/blur), beszédhez szinkronizált kinetikus szavak `kw` ("*szó" = kiemelő szín), értesítés-kirepülés, számláló, CTA). A telefon képernyője egy iframe-ben fut (site/phone_v2.html, flow M), local http szerverről, a root a store/. A riport a kamera és a szavak idejét is listázza.
- Buktató: a <meta viewport> nélküli színpad mobil-emulációban 980 px-es elrendezést kap, és minden a bal felső negyedbe zsugorodik. A kinetikus szöveg alá kell egy sötét sáv (`#band`), ha a kamera ráközelít, különben a szöveg a telefonra ül.
- Másik téma ugyanazzal a motorral: `jobs/faceless-ai-hivas/` (stage.html + site/phone_ai.html + spec.json). A színpad-specifikus időket a spec `extra` mezőjébe tedd (TL.extra), a `phone_page`/`phone_flow` választja a képernyőt. Visszatekerés = a színpad story(t) időleképezése (telefon + kamera visszafelé), utána egy dur 0.01 kamera-kulccsal vissza kell állni a kezdő pózra.
- Kinetikus feliratblokkok: egyszerre csak egy látszódjon (az előző az új kezdete előtt 0,2 mp alatt eltűnik), különben két blokk egymásra csúszik. Az "AI"-t az XTTS-nek "éjáj"-ként írd. A script "AI-asszisztenssel" egy token, a "rövid" kifejezés-horgony ("AI") a startswith miatt rossz szóra illeszkedhet, ezért többszavas horgony kell ("AI és megmutatom").
- Jelenetes változat (nexus 3245, Gazda: "ne csak a telefont mutassa, legyen több jelenet"): `jobs/faceless-ai-hivas/stage_scenes.html` + spec_v2.json. Hat Flux fotó (kezek / POV / tárgyak / hátulról) Ken Burns-szel (`extra.shots`: t, img, s0/s1, fx/fy, dx/dy, rot, buzz, glow, drop, split top/bot + tag), 1-3 mp-es whip-vágás. A telefon-UI csak betétkártya (`extra.ui` ablakok), a beszélgetés split screenben megy. Flux 768x1344 a GTX 1660-on kb. 6-7 perc/kép, a Wan 2 mp-es klipje kb. 30 perc, ezért határidőre nem fér bele.
- Buktatók: (1) a CSS filter a #shots konténeren fekete képet adott a felvételen, ezért a filtert a látható shot-elemre tedd. (2) Ha a Flux fut, a Whisper GPU OOM miatt CPU small-ra esik, rossz tokenekkel ("hagy üzenetet" összevonva) és eltört horgonyokkal. Ugyanannál a voice.wav-nál a words.json-t másold át a jó futásból. (3) Az izzást/cseppet a fotóréteg gyerekeként rajzold, így követi a Ken Burns-öt. (4) Két betétkártya ugyanazon az y-on ne legyen egyszerre látható (badge és hívás-kártya).
- Hangcsere Gazda felvételére: `tools/voice_swap.py <spec.json> <felvétel(ek)> --build`. Egy hangüzenet az összes mondattal (az ismétlésnél a későbbi take nyer) vagy mondatonként egy fájl. A script Whisperrel megkeresi a mondatokat, tisztít, `voice_host/sN.wav`-ot és `<spec>_host.json`-t ír (tempo 1.0), majd buildel. A mondat a következő mondat kezdetéig tart, így az elhibázott szavak is benne maradnak. A merged/split Whisper-tokenekre a find_phrase már összefűzött betűkkel is keres. Tesztelve mindkét faceless jobon.
- HANG LICENC: az XTTS-v2 CPML (nem kereskedelmi), és a ref_01 egy idegen felolvasó hangja, ezért reklámhoz nem tiszta. Publikus videóhoz Gazda saját hangja vagy licencelt TTS kell.
- Felirat-chunk (nexus 3235): tagadás ne essen szét ("NEM | BIZTONSÁGOS" az ellentétét mondja). A build_faceless nem zár chunkot nem/sem/a/az/és szóval, a pontos tagolás pedig a spec `captions.chunks` mezőjében adható meg ("Nem biztonságos, | ..."). A riport "Caption chunks" sorát mindig olvasd át. A `captions.from` legyen kifejezés, ne "sN": a Whisper a mondatkezdő szót a fájlhatár elé teheti, és a szó kiesik.
- A flux (ComfyUI) és a Whisper GPU egyszerre nem fér el 6 GB-ba (OOM), ezért egymás után fussanak.

## Buktatók
- (2026-11-03) SFX: MINDEN új hangeffektnél ellenőrizd a hosszát és a spektrumát (ffprobe + showspectrumpic). A régi "click" (mixkit_2531) egy 19.6 mp-es gépelés-felvétel volt: 12 kattintásnál végigszólt, és élesben kiment zúgással (SajatBrand reel2). A "whoosh2" (mixkit_2350) 3.5 mp-es, tartott tónusokkal: lassú jelenetnél "beakadt hang"-nak hallatszik. Mix után mérd meg a zajszintet a beszédszünetekben (cél: -45 dB alatt), és használj loudnorm linear=true-t.
- Egy ffmpeg, amely rawvideo pipe-ot és loopolt zene/SFX inputokat is olvas, DEADLOCK-ba kerül (futex wait). Ezért az audio külön passzban megy (mix.wav), majd a mux jön.
- A faster-whisper GPU-n "libcublas.so.12 not found" hibát ad, ha nincs beállítva az LD_LIBRARY_PATH a venv nvidia/cublas és cudnn könyvtáraira (a script beállítja). A CPU small modell rossz magyar leiratot ad, ezért kell a `script` igazítás.
- PIL: a JSON-ból jövő szín lista, ezt `tuple()`-be kell tenni. A NotoColorEmoji csak 109 px-en rasterizál (render, majd resize).
- A zoompan x/y kifejezésekben a vesszőt escape-elni kell (`\\,`), a whip-blur `avgblur ... enable='lt(t,0.17)'`.
- Ha a telefon full módban 540 px széles, az értesítések szövege olvashatatlan: 690 px telefon, 38/32 px betű.
- A slam-szöveg forgatva + 1.6x skálán kilógott: a szélesség 86%-ra korlátozva.
- A density-statisztikában a full betét alatti arc-vágások nem számítanak látható váltásnak.
- fx.py apple-toggles `ticks` = effekt-lokális másodperc (a doksi szerint videó-másodperc, ami téves); a build_short.py `ticks_at` kifejezésekből számolja.
- red-collage közeli szelfin a sorok lecsúsztak a képről; a mi példányunkban lines_y + clamp a javítás.
- A script-igazítás csak a megtartott szavakon fut (retake után dupla szöveg = elcsúszott felirat); ha a Whisper összevont vagy szétszedett szavakat, a script szavai szétosztódnak ("ügyféltelefonon" -> "ügyfél telefonon:").
- A nem mobilos régi oldal páratlan magasságot ad (780x1687): a record_site.cjs scale=trunc-cal javít.
- Gazda: rossz zene tilos (krimi-track hiba volt), csak a `music/` jogtiszta trackjei. Alap: Mixkit 738 Hip Hop 02.
- (Gazda 2026-10-27, TG 4239: "összevissza dolgok az elején, ne csak a telefont mutassa, legyen több jelenet") Faceless short NE egyetlen 3D telefon legyen végig: valódi jelenetek kellenek (kezek/POV/hátulról, helyszín, tárgyak, Flux allókép + parallax), a telefon-UI csak betét. Lebegő, kontextus nélküli ikon-kellék (szürke csavarkulcs a telefon mögött) olcsó és érthetetlen. A nexus QA-nál a kontaktlapon ezt is nézd: minden kocka egyértelmű-e, és van-e jelenetváltás 2-3 mp-enként.

## Ellenőrzés
- ffprobe 1080x1920 h264 30 fps + aac 48 kHz; I ~ -16 LUFS, TP <= -1.5; hossz <= max_len (45).
- Kontaktlap: a hook az első kockától látszik, a card nem takarja az arcot, a felirat nem lóg ki.
- A density PNG-n arc-zoom-sáv 1.2-3 mp-es blokkokkal, W/S jelölések, B-roll-sáv egyenletesen elosztva.

## Megosztott csomag
- Scripts: ./scripts/ (build_short.py/build_appdemo.py/build_faceless.py/build_greenscreen.py/build_motion.py, shortlib.py, mg.py motion graphics, record_site.cjs/record_flow.cjs Playwright felvetel, voice_swap.py, sablon json-ok)
- Kell hozza: ffmpeg, Playwright (NODE_PATH a sajat node_modules-odra), helyi Whisper venv, egy kulso 'effects' skill-csomag (~/.claude/skills/effects, NEM resze ennek a csomagnak; ahol a build_short.py FXDIR-t hasznal, ott sajat effektre kell cserelni), sajat zene/SFX.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
