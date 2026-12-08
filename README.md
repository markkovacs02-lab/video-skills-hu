# Video skillek (Claude Code) -- megosztott csomag

Videogyarto Claude Code skillek egy Nexus/Marveen-szeru agens-flottabol: tipp-reelek (2D es Blender 3D keresztmetszet), AI promo-video, talking-head short, olcso reel-remake, motion-quote reel, kodbol rajzolt rajzfilm-reklam, story-videok (Higgsfield vagy teljesen helyi ComfyUI/Wan), kepernyofelveteles reel, helyi magyar TTS. Minden skill mellett ott a kod is, amit hasznal (`skills/<nev>/scripts/`).

## Telepites

```bash
cp -r skills/<nev> ~/.claude/skills/
# vagy mind:
cp -r skills/* ~/.claude/skills/
```

Utana a Claude Code a `description` alapjan magatol behuzza a megfelelo skillt. Minden SKILL.md vegen van egy "Megosztott csomag" szakasz: `Scripts:` (mi van a scripts/ alatt) es `Kell hozza:` (mi NINCS benne, amit neked kell adni).

Osszefuggesek:
- `sajatbrand-tip3d-section` a `szakmai-tipp-reel/scripts/tipreel` mappat varja a sajat `tip3d` mappaja mellett (rcore.py a ../tipreel/render.py-t importalja).
- `site-flow-screen-reel` az `app-demo-short` scriptjeit (shortlib.py) hasznalja.
- `talaljuk-fel-video` es a 3D tipp-reel a `blender-shared-lock` szabalyai szerint indit Blendert (`flock ~/projects/blender.lock`).
- Narraciohoz a `local-hungarian-tts` (ingyenes, helyi) vagy sajat ElevenLabs/Higgsfield fiok.

## Skillek

| Skill | Mit csinal |
|---|---|
| ai-promo-video-pipeline | Realisztikus, "ne latszodjon AI" tipusu 15-40 mp-es fuggoleges promo-video gyartasa kisvallalkozasnak az ugyfel VALODI fotoibol: fal.ai Kling 3.0 std kep-video, magyar ElevenLabs narracio, helyi Whisper szo-idozites, PIL+ffmpeg viralis vagas (kinetikus felirat, badge, logo-pill, CTA, SFX, szemcse), beszelo-targy epizodok H3 Max lip-synckel. Hasznald, ha Gazda/nexus/ertekesito promo-videot, demo-t, "beszelo biztositektabla" epizodot ker, vagy a video-ajanlat-termek projekt barmely gyartasi lepesenel. |
| app-demo-short | Gazda beszélős (talking head) videójából pörgős 9:16 TikTok/Reels/Shorts vágás megkeresés-szerzéshez (weboldal + AI-szolgáltatás): jump cut, punch-in/whip/shake 2-3 mp-enként, procedurális B-roll (telefon-értesítések, számláló, grafikon, kereső #1, térkép, ikonok, slam-szöveg), szóról szóra felirat, emoji pop-up, SFX, zene, CTA. Használd, ha nexus Gazda arcos klipjeit küldi, vagy "app-demo"/talking-head short kell. |
| blender-shared-lock | Tobb agens (videok, karacsony, Daz, 2feet) osztozik az egy GPU-s gep Blenderen. Hasznald minden Blender-render inditasa elott, es ha agensek egymasra varnak vagy OOM jon. |
| cartoon-avatar-intro | Gazda rövid (3-5 mp) animált intrót kér valakiről rajzfilmfiguraként (pl. "vlogmas intro a barátnőmnek", "legyen róla egy animált karakter"). Fotóból cartoon karakter Higgsfield nano_banana_2-vel, kiválasztás gombokkal, Kling 3.0 animáció, saját jogtiszta csilingelő zene ffmpeg-gel. |
| cheap-reel-remake-hu | Egy referencia-reel (motivációs, beszélő fej + B-roll, kinetikus felirat) magyar újragyártása olcsón, arc nélkül: Higgsfield z_image állóképek (0.15 kr/kép), helyi XTTS-v2 narráció CPU-n, Ken Burns + szavankénti felirat PIL+ffmpeg-gel, saját generált zene. Használd, ha nexus/Gazda egy reelt "csináld újra magyarul, jelenetekkel, olcsón" kéréssel küld. |
| commons-photos-and-demo-video | Free, commercially usable real photos for a demo/sample website when Unsplash/Pexels block automated downloads (Wikimedia Commons API + contact sheet + EXIF/AI check + credits), and a crisp vertical scroll-and-click demo video of a local site built from Playwright frames + ffmpeg (for Instagram DMs). Use when a sample site needs stock photos without paid generation, or a 15-20 s phone video of a site. |
| free-local-story-pipeline | 0 Ft-os, fiok nelkuli, kereskedelmileg tiszta (Apache-2.0) gyartasi ut narralt, animalt story-videokhoz a GTX 1660 6GB-os gepen: ComfyUI Flux-schnell GGUF allokepek, Wan 2.2 TI2V-5B GGUF kep-videó, Kokoro-82M TTS (kokoro-onnx), 2.5D ffmpeg parallax es kod-animalt szaj. Hasznald, ha Gazda/nexus "ingyen" ker AI-animalt videot, vagy a felhos free tierek (Kling/Higgsfield/PixVerse/Vidu/Veo) merlegelese merul fel. |
| higgsfield-story-video-pipeline | Animalt, narralt "story" rovid-video (9:16, 45-75 mp) gyartasa a Higgsfield MCP-vel konzisztens rajzolt karakterekkel (Elements), panelkepekkel, Kling kep-video animalassal, Seed Audio TTS-szel es helyi ffmpeg osszevagassal. Hasznald, ha Gazda/nexus egy quietwolfzz-stilusu (illusztralt, noir, feliratozott, narralt) tortenet-videot ker, vagy a Higgsfield MCP OAuth-jat kell ujra osszekotni. |
| local-hungarian-tts | Helyben futo magyar szoveg-hang (TTS) ezen a gepen (GTX 1660 6GB) - F5-TTS magyar finomhangolas vagy XTTS-v2, es a kesz hang kuldese Telegram hangüzenetkent. Hasznald, ha Gazda hangban kér választ, vagy magyar narracio/hangfajl kell kredit nelkul. |
| motion-quote-reel-hu | Hungarian dark motion-graphic quote reels (minimalist figures, green accents, narration + synced subtitles, 9:16, 35-47 s) like the "Gazdagra hangolva" reference. Use when Gazda asks for "ilyen klippeletet" in that style; engine + ElevenLabs (Arthur) per-sentence voice. |
| sajatbrand-tip3d-section | SajatBrand "szakmai tipp" reel as a real 3D low-poly CROSS-SECTION rendered in Blender/Eevee (pilot: támfal, 2026-12-05). Use when a tip reel must be 3D instead of the flat 2D cairo drawings, reusing the shared tipreel captions, twist, OLDAL card and QA. |
| short-video-content-pipeline | YouTube Shorts / Instagram Reels tipusu napi rovid-video tartalomgyartas felallitasa nem-jogvedett forrasokbol (kozkincs/CC klip + sajat hozzaadott ertek). Hasznald ha valaki napi tobb-videos short-form content pipeline-t ker, vagy egy meglevo ilyen projektet kell tovabbfejleszteni/hibaelharitani. |
| site-flow-screen-reel | 9:16 reel or carousel from a REAL screen recording of one of our own websites' flows (quote chat, booking, form) without sending anything live. Use when nexus/Gazda asks for "valódi képernyőfelvétel" of sajatbrand.hu or a client demo for social content. |
| svg-cartoon-ad | Professzionális, KODBOL rajzolt és animált rajzfilm-reklám (9:16, 15-25 mp, magyar narrációval) gyártása 0 kreditért. Részletes SVG karakterek (fény-árnyék, textúra, parallax, DOF), hanghoz kötött szájmozgás (kockánkénti RMS), squash&stretch, kamera, SFX, felirat, márkázott zárókép; determinisztikus headless-Chrome render + ffmpeg. Használd, ha valaki "animációs reklámot", "rajzfilmes hirdetést", "beszélő tárgy/kabala videót" kér, vagy azt, "amit a Claude kódból csinál", és NEM képgenerátoros (Higgsfield/Kling/fal) videót. |
| szakmai-tipp-reel | SajatBrand "szakmai pro tipp" reel (referencia-csatorna mintara, Gazda 2026-12-05 TG 9863-9867): egy szakmunka "es kesz" -> "Csakhogy" kar -> "Ezert" megoldas -> rejtett masodik hiba -> megoldas -> "Kesz a X" -> SajatBrand zaras. Hasznald MINDEN SajatBrand tipp-videonal; ez feluliral minden regi video-skillt (talaljuk-fel, ai-promo, short-video stb.) erre a formatumra. |
| talaljuk-fel-video | "Talaljuk fel a ...-t!" tipusu, bolondos-tanulos 60-70 mp-es 9:16 story-video (aistudiohu-formula) uj temara: forgatokonyv-sablon, allando jatek-NPC 3D stilus, gyartas a tartalomgyarral Higgsfield + Kling + helyi magyar TTS. Hasznald, ha Gazda "ilyen videot X temaban", "talaljuk fel", vagy a kulon feltalalos Insta/FB oldalra kell resz. |

## Kovetelmenyek

- Linux, Python 3.10+, ffmpeg, Node 18+ + Playwright (Chromium) a felvetelekhez/SVG-renderhez, PIL/cairo.
- GPU (nalunk GTX 1660 6 GB + 22 GB RAM): Blender 4.2 Eevee renderhez, helyi Whisper (faster-whisper), F5-TTS / XTTS-v2 magyar hanghoz, ComfyUI Flux/Wan-hoz. CPU-n is megy, csak lassan.
- Opcionalis fizetos szolgaltatasok, SAJAT fiokkal/kulccsal: Higgsfield (kepek, Kling video, text2speech), fal.ai (`FAL_KEY`), ElevenLabs. A csomagban semmilyen kulcs, token, cookie vagy bongeszoprofil nincs.
- Telegramos hangkuldeshez sajat bot token (`TELEGRAM_BOT_TOKEN`) es `TG_CHAT_ID`.

## Fenntartasok

- A skillek magyarul (reszben angolul) irodnak, magyar piacra/hangra hangolva.
- A mi flottankra szabtuk: agens-nevek (nexus, tartalomgyar stb.), jovahagyasi szokasok, kredit-plafonok, RAM-szabalyok. Ezeket ird at a sajatodra.
- Anonimizalva: szemelyek, ugyfelek (UgyfelA/UgyfelB...), sajat markank (SajatBrand), telefonszamok (+36 20 123 4567), chat/page ID-k (`<CHAT_ID>`, `<PAGE_ID>`) helyettesitve. A "Gazda" a flotta tulajdonosa.
- Az abszolut utak `~/...` placeholderre cserelve (~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music, ~/video-projects/...). Media (renderek, frame-ek, hangfelvetelek, zene, SFX, modellek, texturak) NINCS benne, csak kod es pelda-konfig. JSON spec-ekben a `~` nem bomlik ki, ott irj abszolut utat.
- A kod munkapeldany: mukodott nalunk, de nincs altalanos tesztkeszlete; elso futtatas elott olvasd at az utakat.
- Fontok: csak OFL licencu (Poppins, Bebas Neue, `svg-cartoon-ad/assets/fonts`, licenc: OFL-Poppins.txt; a Bebas Neue szinten SIL OFL 1.1).
