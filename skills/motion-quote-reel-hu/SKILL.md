---
name: motion-quote-reel-hu
description: Hungarian dark motion-graphic quote reels (minimalist figures, green accents, narration + synced subtitles, 9:16, 35-47 s) like the "Gazdagra hangolva" reference. Use when Gazda asks for "ilyen klippeletet" in that style; engine + ElevenLabs (Arthur) per-sentence voice.
---
# Motion quote reel (klippelo)

## Eljárás
1. Story first: hard claim, one concrete image, twist, imperative ending. Every number computed (python), ~11-12 sentences. Write `vNN/script.json`: `{"sentences":[{"say":..., "show":...}]}`. show markup: `*word*` green italic, `!!TEXT` big line, `|` line break. Subtitle must match the spoken text.
2. Voice: `python3 work/tools/el_batch.py vNN/script.json vNN/audio` (Higgsfield text2speech_v2 elevenlabs, Arthur voice, ~0.16 credit/sentence, ~2 credits per video). Needs Gazda's credit cap first. Check `higgsfield account status` before/after.
3. Scene: copy a scene file (work/tools/v02.py, v04.py, v05.py, v06.py) built on work/tools/engine.py (Scene, person, Timeline starts, render_video). Preview: `~/voice-tts/xtts/bin/python tools/vNN.py preview <secs...>` then `tools/sheet.py vNN` contact sheet; delete old pv_*.png first. Full render: run without args (background, CPU, ~3-5 min).
4. Send to Gazda via Telegram reply with files. Never upload anywhere without per-item OK.

## Buktatók
- Local XTTS/edge-tts voices were rejected by Gazda; use ElevenLabs Arthur.
- Chips overlapping grids/figures: check preview sheet; keep chips at y~560 or ~1100.
- Old-man narrator rejected; story quality matters most (emotional, concrete, personal).
- Facebook channel not viewable without login; ask Gazda for reel links/videos.

## Megosztott csomag
- Scripts: ./scripts/ (engine.py jelenet-motor, v02/v04/v05/v06.py pelda-jelenetek, el_batch.py ElevenLabs/Higgsfield hang, tts_batch.py helyi XTTS, sheet.py kontaktlap)
- Kell hozza: Higgsfield CLI + sajat kredit (el_batch.py), vagy helyi XTTS-v2 (~/voice-tts/xtts venv), ffmpeg. A work/ kimeneti mappa: ~/video-projects/motion-quote.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
