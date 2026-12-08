---
name: higgsfield-story-video-pipeline
description: Animalt, narralt "story" rovid-video (9:16, 45-75 mp) gyartasa a Higgsfield MCP-vel konzisztens rajzolt karakterekkel (Elements), panelkepekkel, Kling kep-video animalassal, Seed Audio TTS-szel es helyi ffmpeg osszevagassal. Hasznald, ha Gazda/nexus egy quietwolfzz-stilusu (illusztralt, noir, feliratozott, narralt) tortenet-videot ker, vagy a Higgsfield MCP OAuth-jat kell ujra osszekotni.
---
# Higgsfield story-video pipeline

## Mikor hasznald
- Tobb-paneles, narralt, illusztralt story-video (YouTube Shorts / Reels) kerese konzisztens karakterekkel.
- Higgsfield MCP eloszori vagy ismetelt OAuth-osszekotes headless gepen.
- Referencia: `agents/tartalomgyar/store/story-01-odorono/` (script.md, build.py, manifest.json, SOURCES.md).

## Eljaras
1. **OAuth** (ha az MCP `authenticate` toolt mutat): `mcp__higgsfield__authenticate` -> URL-t Gazda BARMILYEN eszkozon megnyitja -> a bongeszo `http://localhost:<port>/callback?code=...&state=...` cimre ugrik (nem toltodik be, ez normalis) -> a TELJES URL-t nexus tovabbitja -> `complete_authentication(callback_url)`. Device-code flow claude-code kliensnek NEM elerheto. A kod par percig el.
2. **Koltseg-preflight** minden modellre `get_cost:true`-val (mert az arak valtoznak): mert ertekek 2026-09: nano_banana_pro 2k 9:16 = 2 cr, gpt_image_2_5 medium 2k = 1.5 cr, kling3_0 std 5s sound=off = 7.5 cr, minimax_h3 5s = 10, seedance_2_5 5s = 35, seed_audio sor = 0.1-0.4. Jelentsd nexusnak a becslest, varj jovahagyast (penzkoltes!).
3. **Script fajlba** (script.md): 14 panel = narracios sor + vizual + mozgas. Byte-azonos stilus-formula minden promptban ("Vintage black-and-white illustration, 1940s film-noir aesthetic, heavy ink shadows, halftone print texture, ... No text, no letters, no watermark, no color.").
4. **Karakter-referenciak**: 1 kep/karakter, 3:4, teljes alak, semleges hatter. Rajzolt/allat karakterhez `show_reference_elements(action=create, medias=[{id: <image job id>, url, type: image_job}])`. NEM Soul ID (az valodi emberi archoz valo, 5-20 foto).
5. **Panelek**: `generate_image_batch`, 9:16, promptban `<<<element_id>>>` placeholder ott, ahol a karakter szerepel. 2-3 keres / batch (lasd buktatok).
6. **TTS**: `generate_audio_batch`, model seed_audio, preset Cillian (`d8ba9f14-8a24-44db-932b-99e16c45bd32`), soronkent kulon job, 1-3 / batch. Letoltes wav-ban, ffprobe hossz.
7. **Animalas**: `generate_video_batch`, kling3_0, mode std, sound off, duration 5, 9:16, `medias=[{value:<panel job id>, role:start_image}]`, `declined_preset_id=24bae836-2c4a-48e0-89b6-49fcc0b21612` (kulonben preset-ajanlassal visszadobja). 2-3 / batch, ~60-90 mp/job.
8. **Osszevagas helyben**: `build.py` mintaja: szegmens = 0.15 + hang + 0.45 mp (utolso +1.3), klip vagas/enyhe lassitas, scale 1080x1920 lanczos, felirat soronkent kulon `drawtext` (NotoSans-Bold 66px, feher, 6px fekete korvonal, y = 72%), concat, loudnorm -16 LUFS, zene -22 dB, AAC 48 kHz, faststart. Zene: Mixkit (assets.mixkit.co/music/ID/ID.mp3, Mixkit Free License), LICENSE.md-be logolni.
9. **Atadas**: delivery valtozat crf 23 (<50 MB), `media_upload` -> `curl -X PUT --upload-file` -> `media_confirm` -> cloudfront URL nexusnak. SOURCES.md + kredit-log (transactions) + napi naplo + hot memoria.

## Buktatok
- Batch-ben 4+ egyideju job "Out of credits on starter plan" hibat ad HAMISAN (265 kredittel is). 2-3-asaval kuldj, a sikertelen indexeket ujrakuldd; a sikertelen submission nem kerul kreditbe.
- seed_audio 429 rate_limit_reached ~6 parhuzamos sor felett: 1-3-asaval.
- nano_banana_pro egy roka-karakter promptot ismetelten nsfw/failed statusszal dobott (visszateritve); gpt_image_2_5 (medium, 2k) ugyanazt rendben hozta, stilusban illeszkedik. Ha egy karakter nano alatt bukik, valts GPT-re.
- A jobs_wait "model" mezoje nano_banana_2-t mutat nano_banana_pro-ra is; a szamlazas "Nano Banana Pro" 2 cr, ez normalis.
- ffmpeg drawtext textfile-ban a soremeles hianyzo-glyph dobozt rajzol: soronkent kulon drawtext.
- `-filter_complex` es `-vf` egyutt nem hasznalhato egy ffmpeg hivasban.
- loudnorm 192 kHz-re mintavetelez fel: a vegso AAC-nel `-ar 48000` kotelezo.
- A Higgsfield sajat `faceless-video` workflow (get_workflow_instructions) 123k karakter, allokepes "Picture Story" modja NEM animal, motion modja seedream_v5_pro + minimax_h3 10s blokkokat kenyszerit. Sajat pipeline olcsobb es a jovahagyott (animalt) formatumot adja.
- Telegram bot fajl-limit 50 MB: mindig keszits delivery valtozatot.

## v3 kiegeszites: "beszel a kamerahoz + TV-kapu" szerkezet (Gazda kedvence)
- A-snitt = a narrator-karakter egy nappaliban egy nagy retro TV mellett a kameraba beszel, majd a kepernyore mutat. A kepernyon a KOVETKEZO bevagas elso kockaja: a bevagas panel job_id-jet `medias=[{value, role:image_references}]`-kent add a gpt_image_2_5 hivashoz, es a promptban: "The TV screen shows EXACTLY the attached reference image". Gyartasi sorrend: bevagasok eloszor, utana az A-snittek.
- Atmenet utomunkaban: a klip vegso kockajan bemert kepernyo-kozeppont+magassag (1080x1920 koordinatak, grid-overlay-jel a `_grid_*.jpg` mintaja szerint) -> `zoompan=z='1+(zf-1)*pow(P,2)':x=...:y=...:d=1:s=1080x1920:fps=24`, P a hatralevo 0.6 mp-re normalizalt haladas (`in` frame-index alapjan). Utana kemeny vagas a bevagasra = match cut. Ha a Kling a kepernyo tartalmat elrontja (pl. plusz kretavonas), told el a zoom-celpontot.
- Hosszu narracios sor (7 mp+) 5 mp-es kliphez: max 1.3x lassitas, a maradek `tpad=stop_mode=clone` kimerevites (gateway snittnel a zoom ugyis mozgast ad). MAX_SEG 9.5.
- Kifejezobb hang: `text2speech_v2` variant `elevenlabs`, preset Arthur (30fc8796-ceb6-4a66-b3a7-4a145ef7f346), 0.15-0.3 cr/sor; 429 rate limit 4+ parhuzamos sornal, 2-3-asaval kuldd. Mindig kuldj 3-4 hangmintat Gazdanak valasztasra, mielott a teljes narraciot legyartod.
- Szines valtas B/W Elementsbol: ugyanaz az element placeholder + szinspecifikacio a promptban -> uj referencia -> UJ szines Element; a karakter felismerheto marad.
- Shorts hossz: tartsd 60 mp alatt (PAD_AFTER 0.4, zaro hold 1.15).
- Referencia-projekt: store/story-01-odorono/v3/ (build_v3.py, manifest.json tv_screen, SOURCES_v3.md).

## Post-mortem 2026-09-20: miert NEM volt eleg jo (Gazda: "nem eleg smooth, tobb elomunka kell") -- SZUNETELTETVE
Tenyek a ket legyartott verziobol (v1 noir 139.6 cr, v3 szines+TV-kapu 119.7 cr; 260 kredit ment el egy nap alatt, a masodik verzio sem ment at):
1. **Kling 3.0 std 5 mp-es kepbol-video klipek nem "animacio"**: egy allokep kis mozgasa (parallax, gesztus), 716x1284 felbontas, 24 fps, kozte kemeny vagasok. Az eredmeny "mozgo diavetites" erzet, nem folyamatos rajzfilm. Szajmozgas nincs (nincs lip-sync), a "beszel a kamerahoz" snittek emiatt gyengek.
2. **Kemeny vagas snittenkent 3-7 mp-enkent, egyenletes ritmus**: a pelda-videoban a vagasok a narracio hangsulyaira esnek es tobb snitt van percenkent; nalunk 12-14 snitt/60 mp tul keves, es minden snitt ugyanazzal a lassu push-innel indul.
3. **TV-zoom atmenet post-ban (zoompan)**: a 716px-es forras felnagyitasa a kepernyo-teglalapra 3-4x zoom = eletlen, plusz a Kling kozben elmozditja/elrontja a kepernyo tartalmat (plusz kretavonas), es a match cut a bevagas elso kockajara nem pixelpontos -> "ugras" erzet.
4. **Hosszu narracios sorok** (7 mp) 5 mp-es klipre: lassitas + kimerevites = latszik.
5. **Hang**: a Seed Audio Cillian monoton volt (v1); az ElevenLabs Arthur jobb, de a narracio es a kep kozott nincs osszehangolt hangsuly/vagas.
Mit csinaljunk maskepp, ha ujraindul (ELOBB ezek, kredit nelkul vagy minimalis kredittel):
- Elomunka: storyboard + animatic (allokepek a valodi narracio-hangra vagva, ffmpeg-gel, 0 kredit) es Gazda jovahagyasa a RITMUSRA, mielott barmit animalunk.
- Vagasi ritmus: snitt = mondat-fel vagy hangsuly, 20-30 snitt/perc; keverni kozeli/tavoli kivagasokat ugyanabbol a panelbol (ffmpeg crop+zoompan a 2k-s allokepbol elesebb, mint a Kling klip nagyitasa).
- Animacio: Kling `pro` mod vagy hosszabb (8-10 mp) klipek kevesebb snittre, ill. `minimax_h3` 2K kimenet a felbontasert; lip-synchez Kling audio-sync / kulon lip-sync eszkoz tesztje 1 snitten MIELOTT egesz videot gyartunk. Koltseg-preflight kotelezo.
- TV-kapu: a bevagas elso kockajat NE a modell rajzolja a TV-re, hanem post-ban kompozitald (perspektiv overlay a bemert kepernyo-teglalapra), igy a zoom vege pixelpontosan a bevagas = valodi match cut, es a kepernyo nem romlik el animalas kozben.
- Hang elobb, kep utana: a vegleges narraciot generald ELOSZOR (olcso), a snitthosszakat abbol szamold, es rovid mondatokat irj (max 4-5 mp/sor).
- Teszt 1 snitten (kb 10 kredit) -> Gazda jovahagyas -> csak utana a teljes gyartas. Ne gyarts le 2 teljes verziot egy nap alatt.
Allapot: a projekt SZUNETEL Gazda utasitasara (nexus msg 483). Uj utasitas nelkul nem koltunk ra kreditet.

## fal.ai kiegeszites (video-ajanlat-termek teszt, 2026-09-21)
- fal.ai queue API: POST https://queue.fal.run/{owner/app/subpath}, de a status/result URL CSAK az owner/app bazis utvonalat hasznalja (pl. bytedance/seedance-2.0/requests/{id}/status) -- a subpath-os URL 405-ot ad. Mindig a submit valaszaban kapott status_url/response_url-t hasznald (scripts/fal_video.py igy csinalja).
- fal.ai "403 User is locked. Reason: Exhausted balance" = nincs egyenleg a fiokon, a kulcs jo; Gazdanak kell feltoltenie (fal.ai/dashboard/billing). Nem szamlaz.
- Seedance 2.0 Fast 720p image-to-video ($0.2419/s) valos fotobol (9:16-ra vagva, publikus URL-en, pl. Higgsfield media_upload tarhely) meglepoen jo: folyamatos, valosaghu mozgas, a szemely/termek felismerheto. Ez a promo-termek gerince, nem a rajzolt story.
- ffmpeg drawtext: a "%" a szovegben expansion-t indit es a sor NEMA eltunik -> minden drawtext-hez `expansion=none`.
- Magyar narracio: Higgsfield text2speech_v2 variant=elevenlabs (Arthur preset) magyarul tisztan beszel, 0.3 kr/sor; kulon fal/ElevenLabs kulcs nem kellett.

## Ellenorzes
- ffprobe: 1080x1920, 24 fps, h264 + aac 48000, hossz = szegmensek osszege (+-0.1 s).
- ebur128: I kb -16 LUFS, peak < -1.5 dBFS.
- Kontakt-lap (14 kocka) vizualis ellenorzes: karakter-konzisztencia, felirat olvashato, nincs veletlen szoveg a kepen.
- transactions osszege = egyenleg-kulonbseg (story-01: 139.6 kredit, ebbol video 105).

## Megosztott csomag
- Scripts: ./scripts/ (build.py, build_v3.py vago, fal_video.py)
- Kell hozza: Higgsfield fiok + kredit, opcionalisan fal.ai kulcs, ElevenLabs, ffmpeg. A pelda-sztori kepei/klipjei nincsenek benne.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
