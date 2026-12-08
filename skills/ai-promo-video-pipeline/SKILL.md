---
name: ai-promo-video-pipeline
description: Realisztikus, "ne latszodjon AI" tipusu 15-40 mp-es fuggoleges promo-video gyartasa kisvallalkozasnak az ugyfel VALODI fotoibol: fal.ai Kling 3.0 std kep-video, magyar ElevenLabs narracio, helyi Whisper szo-idozites, PIL+ffmpeg viralis vagas (kinetikus felirat, badge, logo-pill, CTA, SFX, szemcse), beszelo-targy epizodok H3 Max lip-synckel. Hasznald, ha Gazda/nexus/ertekesito promo-videot, demo-t, "beszelo biztositektabla" epizodot ker, vagy a video-ajanlat-termek projekt barmely gyartasi lepesenel.
---
# AI promo video pipeline (video-ajanlat-termek)

## Mikor hasznald
- Ugyfel-promo (villanyszerelo, keritesepito, barmely szolgaltatas) valodi fotokbol, 9:16, 15-40 mp.
- "A beszelo biztositektabla" tipusu beszelo-targy epizod.
- Barmely lepes: brief, foto-elokeszites, prompt, generalas, vagas, atadas.
Referencia-projekt: ~/.claude/skills/ai-promo-video-pipeline/scripts/ (06-prompt-keretrendszer.md = a szabalykonyv A-J pontokkal; 09/10/12 kutatasok; demo/, talking-box/, sfx/, fonts/, ovl.py, build_viral.py, fal_video.py a scripts/ alatt).

## Eljaras
1. **Brief** (03-sablon-folyamat-draft.md): cegnev, 3 elony, CTA, logo, 5-10 ELES eredeti foto (min. 1500 px rovidebb oldal, nem weboldal-tomoritett; gyenge foto = uj fotot kerunk), tiltasok. Szoveg-jovahagyas ELOTT nincs fizetos lepes.
2. **Hang elobb**: narracio ElevenLabs (Higgsfield text2speech_v2 variant=elevenlabs, preset Desmond 563f728c-e249-5a85-97ab-8461e8c09da6; 0.15-0.3 kr/sor; 429 felett 2-3 sor/batch). Rovid mondatok (max 12 szo). Ebbol jon a snitthossz.
3. **Kezdokepek**: fotok 9:16-ra vagva 1080x1920-ra (PIL), publikus URL: Higgsfield media_upload -> PUT -> media_confirm (0 kredit) vagy fal storage.
4. **Prompt** (06 F+G+I pont): a foto PONTOS leirasa (melyik kez mit fog, targyak, hatter, feny), EGY megnevezett cselekves valos tempoban, EGY kameramozgas sebessegszoval, medium-horgony ("Documentary footage shot on Sony FX3, 35mm, natural color science"), feny-leiras, negativ blokk ("no camera drift, no handheld shake, no micro-jitter, no sudden zooms, no facial warping, no flicker, no motion blur, no warped hands or tools, no text, no logos"). Tilos: cinematic masterpiece, epic, 8k, hyper-detailed, fast. Tukrozodes kerulendo. Amit nem specifikalsz, irj elo hogy MARADJON ugy, ahogy a foton.
5. **Generalas**: `scripts/fal_video.py submit --model fal-ai/kling-video/v3/standard/image-to-video --image-url URL --duration 8 --no-audio --wait --out clips/x.mp4 --prompt "..."` ($0.084/s; a script Kling-sema: start_image_url, duration string, negative_prompt, cfg 0.5). Barmely mas fal vegpont: `fal_video.py raw --model M --json '{...}' --wait --out f`. Kulcs: store/fal-ai-key.txt (nexus teszi le, chmod 600). Statusz/result URL = owner/app bazis (a script kezeli). 2-3 job parhuzamosan. Kocka-szintu QA minden klipre (kezek, szerszam, szoveg); 8 mp klipbol a tiszta 5-6 mp-et hasznald.
6. **Beszelo targy** (talking-box/SCRIPT.md, ep1_spec.json): Nano Banana arc a VALODI targyfotora (eredeti design, semmilyen sorozat-figura/logo), narracio <=14.8 mp reszekre vagva, fal `minimax/h3-max/lip-sync/image-to-video` raw JSON {image_url, audio_url, resolution "768P"} ($0.08/s), majd build_viral.
7. **Vagas**: `build_viral.py spec.json` (JSON: shots[src,in,dur,crop,zoom punch|push,jitter,flash,narration{file,text,keys},captions,badges,sfx], cta, logo, finish{grain,soften,lut}, ambience{file,db}, music null). Ovl.py = Poppins pill-feliratok (futo szoveg feher/sarga kulcsszo fekete@150 pillen, hook fekete sarga pillen, badge sarga pill, logo feher pillen (48,140), CTA gradiens + sarga telefon-gomb). Szabalyok (06 J): elso vagas 1.2-1.5 mp, dupla kontraszt minden vagasnal, statikus snitt max 4 mp, hiba elott kimerevites/punch-in, whoosh a vagason, pop a feliratnal, alapzaj -24 dB, zene csak keresre, szemcse 8-12% + 0.6 px lagyitas, loudnorm -16 LUFS, <60 mp.
8. **Atadas**: delivery <50 MB (crf 23), Higgsfield media_upload -> cloudfront link, SOURCES.md (forras, licenc, job id-k, koltseg), fal-log.jsonl osszesites, napi naplo, kanban.

## Buktatok
- fal.ai "403 User is locked / Exhausted balance" = nincs egyenleg, a kulcs jo; Gazda tolt fel. Semmi nem szamlazodik.
- fal status URL 405 az almodell-utvonalon: a bazis owner/app utvonal kell (script kezeli).
- Higgsfield: 4+ parhuzamos job hamis "Out of credits"; ElevenLabs 429 4+ sor felett; drawtext "%" elnyeli a sort (expansion=none), fontsize-kifejezes segfault (alpha-luktetes helyette), lekerekitett hatter csak PIL-lel; a videó a 0-s bemenet, az audio indexek 1-tol.
- Narracio hosszabb a snittnel = hangok osszecsusznak: a script automatikusan nyujt, de a spec-ben tervezd 0.15+hang+0.3.
- Whisper GPU-lib hiba -> CPU (small, int8, ~4 mp/sor); a szo-idozitest a SAJAT szoveghez igazitsd szamlalassal.
- Kep-video modell nem erti a fotot: kez-szintu leiras + tiltasok nelkul ket kezzel fogott csavarhuzo lesz.
- Gazda elfogadasi kriteriumai: ne latszodjon AI; nincs rossz zene (Greed krimi-track hiba volt); termeszetes hang; filmszeru+meggyozo prompt; MINDEN elemre pontos leiras.
- Vedjegy: LEGO/Disney/Rick and Morty/Muppet nev es design tilos, csak stilus-hangulat.
- Kulso emailhez (support stb.) mindig Gazda/nexus kulon jovahagyasa.

## Ellenorzes
- ffprobe 1080x1920 h264 aac 48 kHz; ebur128 I ~ -16 LUFS, peak < -1.5; kontakt-lap kocka-szinten; narracio-snitt tabla "OK" minden soron; telefonon megnezve (Higgsfield link).
- Koltseg: fal-log.jsonl osszege = feltoltes-fogyas; egy 30 mp promo nyersanyaga ~$3-5.

## Megosztott csomag
- Scripts: ./scripts/ (build_viral.py vago, ovl.py feliratok/overlay, fal_video.py fal.ai Kling hivas, examples/spec_viral.json, talking-box/ beszelo-targy epizod)
- Kell hozza: sajat fal.ai kulcs (FAL_KEY env, vagy store/fal-ai-key.txt chmod 600; nincs benne), ElevenLabs a narraciohoz, helyi Whisper venv, ffmpeg, sajat SFX (~/video-assets/sfx).
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
