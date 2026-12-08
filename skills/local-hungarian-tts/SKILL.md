---
name: local-hungarian-tts
description: Helyben futo magyar szoveg-hang (TTS) ezen a gepen (GTX 1660 6GB) - F5-TTS magyar finomhangolas vagy XTTS-v2, es a kesz hang kuldese Telegram hangüzenetkent. Hasznald, ha Gazda hangban kér választ, vagy magyar narracio/hangfajl kell kredit nelkul.
---
# Helyi magyar TTS (F5-TTS HU / XTTS-v2) + Telegram hangüzenet

## Mikor használd
- Gazda hangban kér választ (voice-output), vagy ingyenes, helyi magyar hang kell.

## Felépítés
- ~/voice-tts/f5 (venv, torch cu128, f5-tts) + models/f5hu (Maxdorger29/f5-tts-hungarian: model_last_final.safetensors, vocab.txt, samples/ref_*.wav, hungarian_preprocessing.py). Script: ~/voice-tts/f5_say.py "szöveg" out.wav [ref.wav] [ref_text]
- ~/voice-tts/xtts (venv, coqui-tts 0.27.5 + transformers<5 + coqui-tts[codec] + nvidia-npp-cu12). Script: ~/voice-tts/xtts_say.py "szöveg" out.wav [speaker.wav]. Futtatás: LD_LIBRARY_PATH=<xtts site-packages>/nvidia/*/lib
- Küldés: "$(dirname "$0")"/tg-send-voice.sh <chat_id> <wav> [reply_to] [caption] (ffmpeg -> ogg/opus 48k, Bot API sendVoice; a plugin csak photo/document-et tud, a plugint NEM módosítjuk).
- A dashboardban már van voice infrastruktúra: /api/voice/tts (Piper, hu_HU-imre/anna), per-agent voice config responseMode text|voice|auto, voice-reply-directive.py hook.

## Buktatók
- GTX 16xx: az F5 automatikusan fp16-ot választ (compute 7.5) -> teljesen telitett zaj (rms=1.0). Megoldás: `tts.ema_model = tts.ema_model.float()` betöltés után. Utána ~24 mp / 9 mp hang (RTF ~2.6).
- F5: a ref_text-nek PONTOSAN egyeznie kell a ref hanggal; a kimenet elején warmup-zaj -> adaptiv energia-trim. Mondat eleji konszonáns-torzulás ("Délután"->"Mélután", "A szia") előfordul - még nyitott.
- XTTS py3.14-en: transformers 5.x -> ImportError isin_mps_friendly -> `pip install "transformers<5"`; torch 2.9+ -> torchcodec kell (`coqui-tts[codec]`), ami libnppicc.so.12-t kér -> `pip install nvidia-npp-cu12` + LD_LIBRARY_PATH. XTTS ~6 mp / 9 mp hang, tisztább mondatkezdés.
- Minőség-ellenőrzés hallás nélkül: visszaírás a scripts/transcribe.sh-val (Whisper); a nevek ("Gazda") gyakran elcsúsznak.
- (2026-09-23) Gazda élesben elutasította az F5-öt ("szétcsúszik a hang, nem lehet normálisan kommunikálni") -> a scripts/voice-reply.sh alapértelmezése XTTS-v2 (VOICE_ENGINE=f5 opcionális). A whisper-visszaírás 'majdnem jó' eredménye NEM elég: a mondatkezdeti torzulás fülre zavaró. Hívásonként ~28 mp (15 mp modell-betöltés) -- ha zavaró, állandóan futó XTTS-szerver kell.
- (2026-09-23) Gazda: a hangüzenet mellé MINDIG küldd el ugyanazt szövegben is (reply tool) -- hang önmagában nem elég.
- (2026-11-02) XTTS a nagyon rövid soroknál (2-4 szó, pl. "Posztolsz? Ciki vagy.", "Kilépsz? Nincs jövőd.") szétesik: hiányzó kezdő mássalhangzó, hozzáadott szótagok ("Ash!", "Höh?"). Megoldás: több mondatot egyben generálni (bekezdés, temperature 0.5-0.75, 3 take), majd Whisper szó-időzítéssel a mondathatárok közepén szétvágni. Helyesírási trükkök (kötőjel, "...", ismételt betű) NEM segítenek. A Whisper-ellenőrzést kontextusban (az előző és a következő sorral összefűzve) végezd: a rövid klipet egyedül félrehallja, összefűzve már helyesen ismeri fel. A szóvégi "sz"-t a modell gyakran lenyeli ("csinálsz" -> "csinál").
- (2026-11-02) CPU-n (CUDA_VISIBLE_DEVICES="", torch 6-8 szál) ~10-25 mp/mondat, RAM ~2-3 GB: jól megy, amikor a GPU-t más használja (pl. ComfyUI).
- CLAUDE.md eredetileg "sosem hangban" -- Gazda 2026-09-23-án kérte a kapcsolható hangválaszt (alapból szöveg).

## Ellenőrzés
- wav rms 0.05-0.3 (nem 1.0), Whisper-visszaírás egyezik, tg-send-voice.sh "OK message_id=...".

## Buktatók (2026-11-11)
- A ~/voice-tts/f5 venv (F5-TTS) TOROLVE helyhiany miatt (Gazda OK). Csak az XTTS-v2 maradt (~/voice-tts/xtts). A ~/voice-tts/models/f5hu/samples referenciahangok megvannak, az XTTS ezeket hasznalja klonozasra.

## Megosztott csomag
- Scripts: ./scripts/ (f5_say.py, xtts_say.py, voice-reply.sh, tg-send-voice.sh, transcribe.sh, install-voice.sh, voice/_vtools.py + stt.sh/tts.sh)
- Kell hozza: ~/voice-tts alatt F5-TTS magyar finomhangolt modell es/vagy XTTS-v2 venv (sajat letoltes), sajat referencia-hangminta (ref_01.wav, nincs benne), faster-whisper (install-voice.sh), Telegram kuldeshez sajat bot token (TELEGRAM_BOT_TOKEN a TG_ENV fajlban, alap: ~/.claude/channels/telegram/.env) es TG_CHAT_ID env.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
