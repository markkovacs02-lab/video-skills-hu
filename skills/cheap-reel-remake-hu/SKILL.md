---
name: cheap-reel-remake-hu
description: Egy referencia-reel (motivációs, beszélő fej + B-roll, kinetikus felirat) magyar újragyártása olcsón, arc nélkül: Higgsfield z_image állóképek (0.15 kr/kép), helyi XTTS-v2 narráció CPU-n, Ken Burns + szavankénti felirat PIL+ffmpeg-gel, saját generált zene. Használd, ha nexus/Gazda egy reelt "csináld újra magyarul, jelenetekkel, olcsón" kéréssel küld.
---
# Olcsó magyar reel-remake (állókép + helyi TTS)

## Mikor használd
- Referencia-mp4 + szó szerinti magyar szöveg + jelenet-ötletek, szigorú kreditkeret (pl. max. 5 kr, video modell tilos).

## Eljárás (munkamappa: work/<projekt>/; scriptek: scripts/)
1. `date`, `free -m` (>= 4096 MB available), `nvidia-smi` (ha a GPU foglalt, a TTS CPU-n fut). Referencia-kontaktlap: `ffmpeg -vf fps=1/2,scale=240:-1,tile=6x4`.
2. `higgsfield account status` + `higgsfield generate cost z_image --prompt x --aspect_ratio 9:16`.
3. lines.txt (1 sor = 1 mondat, ékezetekkel) -> `tts_batch.py` háttérben (CPU, ref_01.wav = férfi hang, 2 take).
4. prompts.tsv (id<TAB>prompt; "Cinematic film still ..., 35mm film grain", a script hozzáteszi: no text/logo) -> `gen_images.py` (max. 3 párhuzamos; ha megszakad, a history-ból menti a kész jobokat). Kontaktlap, ellenőrzés, a rosszakat újragenerálni.
5. `align.py` (Whisper medium, CPU): a legjobb take soronként. A gyenge sorok: `tts_extra.py` bekezdésben -> `split_para.py` -> `align.py` újra.
6. `music.py out.wav <mp>` + ffmpeg aecho/loudnorm -> zene.
7. `build_timeline.py` -> voice.wav + timeline.json; a render.py CUTS listáját (sor, szóindex, kép, mozgás) és az EMPH szavakat igazítsd a szöveghez -> `render.py`.
8. Mix: hang loudnorm -15, zene volume 0.22, amix; majd 2 menetes 6 Mbps újrakódolás (a beégetett szemcse miatt CRF 18-cal 200+ MB lenne).
9. QA: kontaktlap, 3 kocka, Whisper a kész mp4-ről (szóegyezés + felirat-eltérés mediánja), SOURCES.md, jelentés: útvonal, hossz, kredit.

## Buktatók
- Higgsfield starter: legfeljebb 4 párhuzamos job, efölött rate_limit_reached. A sikertelen hívás nem költ kreditet, de a --wait JSON üres maradhat: a `generate list --json` alapján kell visszaszerezni.
- XTTS rövid soroknál szétesik: generáld bekezdésben, és kontextusban ellenőrizd (lásd local-hungarian-tts).
- A Whisper szóhatár-időzítése pontatlan, a splice-pontokat a `segs.py` energia-régióival keresd meg.
- A z_image néha nem a kért etnikumot vagy kompozíciót adja: a promptban legyen konkrét ("Central European adults of mixed ages", "Y-shaped fork clearly visible").

## Ellenőrzés
- ffprobe: 1080x1920, 30 fps, a megadott hossz, aac. Whisper-visszaírás legalább 85%-os szóegyezéssel, a felirat-eltérés mediánja legfeljebb 0.1 mp. A fájl 50 MB alatt legyen.

## Megosztott csomag
- Scripts: ./scripts/ (gen_images.py, tts_batch.py, align.py, build_timeline.py, render.py, music.py ...)
- Kell hozza: Higgsfield fiok (z_image), helyi XTTS-v2 + sajat referencia-hangminta, ffmpeg.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
