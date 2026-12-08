---
name: free-local-story-pipeline
description: 0 Ft-os, fiok nelkuli, kereskedelmileg tiszta (Apache-2.0) gyartasi ut narralt, animalt story-videokhoz a GTX 1660 6GB-os gepen: ComfyUI Flux-schnell GGUF allokepek, Wan 2.2 TI2V-5B GGUF kep-videó, Kokoro-82M TTS (kokoro-onnx), 2.5D ffmpeg parallax es kod-animalt szaj. Hasznald, ha Gazda/nexus "ingyen" ker AI-animalt videot, vagy a felhos free tierek (Kling/Higgsfield/PixVerse/Vidu/Veo) merlegelese merul fel.
---
# Free local story pipeline (0 Ft, GTX 1660 6 GB)

## Mikor hasznald
- "Csinaljuk INGYEN" keres story/animalt videora; kereskedelmi (monetizalt csatorna) felhasznalas.
- Elotte tudd: MINDEN felhos ingyenes szint (Kling 66 kr/nap, Higgsfield 10 kr/nap, PixVerse 60 kr/nap, Vidu off-peak,
  Veo free 5-10/nap, Pika 80/ho, Hedra 100 egyszer) VIZJELES es NEM kereskedelmi (2026-09 allapot,
  agents/tartalomgyar/store/story-series/07-free-animation-pipeline.md). Luma es Grok free megszunt. Csak mozgas-tesztre jok.
- Referencia-projekt: agents/tartalomgyar/store/story-series/ (scriptek, 00-viral-analysis.md, 07-free-animation-pipeline.md).

## Eljaras
1. **Hang eloszor (Kokoro-82M, CPU, ~0.5 s/sor):**
   - venv python3.14: `pip install kokoro-onnx soundfile` (a sima `kokoro` csomag 3.14-en nem epul).
   - Modell: github thewh1teagle/kokoro-onnx releases `kokoro-v1.0.onnx` (325 MB) + `voices-v1.0.bin`.
   - KOTELEZO a rendszer espeak-ng: `Kokoro(model, voices, espeak_config=EspeakConfig(lib_path="/usr/lib/x86_64-linux-gnu/libespeak-ng.so.1", data_path="/usr/lib/x86_64-linux-gnu/espeak-ng-data"))`
     (az espeakng_loader wheel beleegetett /home/runner/... utvonallal bukik: "Error processing file ... phontab").
   - Hangok: am_michael (nyugodt US ferfi, a Roka alap), bm_george (brit), am_fenrir (melyebb). speed 0.95, lang en-us/en-gb.
   - Sorhossz-cel 3.5-5 s; evszamot szoban ne irj ("1879" = 6.8 s), latin/kitalalt szot fonetikusan ("HAL-ih-tuss").
   - Ellenorzes: faster-whisper (~/.local/share/nexus-voice/venv) visszaolvassa a wav-ot.
2. **Allokepek (ComfyUI ~/ComfyUI, venv, Flux.1-schnell Q4_K_S GGUF + t5 Q5 + clip_l):** ~275 s/kep, 2K-ig. Byte-azonos STYLE string minden promptban.
   Karakter-konzisztencia: a meglevo Higgsfield referenciakbol (store/story-01-odorono/v3/refs) szarmaztasd a fo karaktert, Flux csak uj mellekszereplokre/hatterekre.
3. **Animatic:** panelek a Kokoro-hangra vagva ffmpeg-gel, ket keretezes/panel (crop+zoompan a 2K allobol) -> Gazda jovahagyasa a RITMUSRA.
4. **Kep -> video (Wan 2.2 TI2V-5B, csak 3-4 "hero" panelre):**
   - Fajlok: models/unet/Wan2.2-TI2V-5B-Q4_K_M.gguf (QuantStack, 3.4 GB), models/text_encoders/umt5-xxl-encoder-Q4_K_M.gguf (city96, 3.7 GB), models/vae/wan2.2_vae.safetensors (Comfy-Org, 1.4 GB). ComfyUI-GGUF custom node mar telepitve.
   - Inditas/leallitas KIZAROLAG a helperrel: `agents/tartalomgyar/scripts/comfy_ctl.sh start` es minden generalasi sor vegen `... stop`
     (SZABALY, nexus 2026-09-30: a ComfyUI 14,5 GB RAM-ot fog tetlenul is, 38 ora uresjarat betelt memoriat es dashboard-kiesest okozott).
     Hosszabb sornal inditsd mellette a `comfy_ctl.sh idle-watch 15`-ot hatterben: 15 perc ures sor utan magatol leall. (ComfyUI a 16xx-et felismeri: manual cast fp32.)
   - API workflow (scratchpad wan_fox.json minta): UnetLoaderGGUF -> ModelSamplingSD3 shift 8 -> KSampler uni_pc/simple 20 lepes cfg 5; CLIPLoaderGGUF type=wan; Wan22ImageToVideoLatent 480x832 length 49 start_image; VAEDecode -> CreateVideo 24 fps -> SaveVideo.
   - Sebesseg GTX 1660-on: ~94 s/lepes 480x832x49 kockanal = ~30 perc / 2 mp-es klip. VRAM ~5 GB, RAM ~14 GB. Ne futtass mellette Flux-ot.
5. **A-snitt (karakter beszel):** kod-animalt szaj/pislogas/fejbillenes a karakterkepen (svg-cartoon-ad kit `mouthAt(t)` RMS-alapon), TV-kapu kompozit post-ban. Wav2Lip/SadTalker rajzolt allatarcon nem mukodik (emberi arcdetektor).
6. **Osszevagas:** build_v3.py minta (felirat soronkent, loudnorm -16 LUFS, Mixkit zene -22 dB, 1080x1920 24 fps, <50 MB delivery).

## Licencek (kereskedelmi OK, nincs vizjel)
Flux.1-schnell Apache-2.0; Wan 2.2 Apache-2.0; Kokoro-82M Apache-2.0; Mixkit Free License. XTTS-v2 CPML = NEM kereskedelmi; edge-tts szurke zona.
Feltoltesnel AI-tartalom cimke kotelezo.

## Buktatok
- Python 3.14 az egesz gepen: `kokoro` (PyTorch-os) pip build elbukik -> kokoro-onnx.
- espeakng_loader adat-utvonal hiba -> rendszer libespeak-ng.so.1 + espeak-ng-data (lasd fent).
- Wan 5B 6 GB-on 480p korul; 1080-ra felskalazva "hero" mozgasokra hasznald, a tobbi panel maradjon eles 2.5D.
- A ComfyUI log tqdm sora \r-rel frissul: `tr '\r' '\n' < server_test.log | grep "it]" | tail -1` a valodi haladas.
- Egyszerre egy GPU-munka (Flux vagy Wan), kulonben OOM.

## Ellenorzes
- Kokoro: 13 sor = 55-62 s narracio (ep02: 59.4 s), Whisper visszaolvasas ertheto.
- Wan klip: ffprobe 480x832 24 fps ~2 s; kontakt-lap (ffmpeg -vf fps=4 tile) a karakter torzulasara.
- Vegso video: 1080x1920, h264+aac 48k, ebur128 I ~ -16.

- **Gazda stilus-dontese (2026-09-28):** a rajzfilmes/allatfigurás (Roka) stilus ELVETVE. Eletszeru, filmes (Flux fotoreal) kep, valodi szereplok, tobb karakter; mai viralis vagas (1,5-2 mp, kamera-mozgas, SFX, szorol szora felirat, loop-zaro). Narrator csak hang: Kokoro am_michael. Atmenet: rámutatas/targy -> ffmpeg zoompan a bemert teglalapra -> pixelpontos valtas teljes kepre. Kep-hibakat (pl. rossz iranyu folyadek) jovahagyas elott ellenorizd a scripthez kepest.

- **Gazda visszajelzes (2026-09-28 este):** az eletszeru reklamtorteneti (Listerine) proba 'szar, nem viral' volt: a TEMA sem volt viralis, es az allokepes Ken Burns kivitel sem eleg. Elobb bizonyitott viralis FORMATUMOT valassz (POV-ebredes, allat-mikrodrama, brainrot), csak utana gyarts. Ingyen helyben max 'igenyes AI-doku' szint; folyamatos mozgas/lip-sync csak fizetos eszkozzel (Kling/Veo/Higgsfield) jon ki - ezt oszinten mondd meg Gazdanak elore.

- **Tartalom-irany (Gazda, 2026-09-28 20:00):** 'furcsa, de jo story + meno hangeffektek + felirat'. Bizarr, IGAZ tortenelmi esetek POV-ban (Dancing Plague 1518, Emu War, Molasses Flood, Tarrare, nevetesjarvany). Retegzett SFX (bass drop, glitch, heartbeat, riser/hit), animalt szorol szora felirat (pop, kulcsszo szin + shake). Flux-kezeken gyakori a 4/6 ujj: minden kezes kepet ellenorizz.

## Kiegeszites 2026-09-28 este: eletszeru POV rovidfilm (Gazda iranya: "furcsa, de igaz tortenet", meno hang, animalt felirat)
- Referencia: agents/tartalomgyar/store/story-series/strasbourg/ (hook_proof.json, panels.json, sfx/, audio/words.json) es build_cinematic.py.
- **Format**: POV (a nezo keze/laba a kepen), 1,5-2,5 mp-es snittek, whip/shake, VO Kokoro am_michael, csavar + loop-zaro.
- **Flux POV promptok**: "the viewer's own hand ... five clearly separated fingers" + korhu reszletek; MINDIG 2 seed, kezek/labak
  nagyitva ellenorizve (6 ujj, vorös ujjbegy, modern cipo = kidobas). "atrium/roof" jellegu szavakra a Flux modern csarnokot rajzol,
  irj le explicit szerkezetet (open square hole in the tiled roof, rainwater pool).
- **Wan I2V prompt** (video-prompting skill Wan 2.2 szabalya): csak MOZGAS + KAMERA, 2-6 esztetikai horgony, rovid negativ lista.
- **Feliratok**: drawtext fontsize-kifejezes hosszu lancban SIGSEGV -> PIL-lel renderelt atlatszo PNG-sorozat (pop overshoot, kulcsszo
  szines + razkodas, pill), ffmpeg overlay. Script-szavak Whisper-idozitessel; ha a tokenszam elter, egyenletes szetosztas.
- **SFX 0 Ft**: numpy-szintezis (bassdrop, glitch, heartbeat, drumloop, torz fiddle, riser, rumble, hiss, wind, crowd) a
  strasbourg/sfx/ generatoraval; amix normalize=0 + loudnorm I=-15 TP=-1.5; VO -> input index 1-tol (a 0. a video).
- **Hook**: ig-reel/hookscore.py --hook "..." (a "targy eloszor, te masodik" sorrend pontozott jobban); 8-12 mp proba ELOBB, Gazda donti.
- **Buktatok**: `pkill -f minta` a sajat shellt is megoli (exit 144) -> `pkill -f "[m]inta"`; ffmpeg tile kontakt-lapnal `-frames:v 1`;
  Wikipedia-osszefoglalobol csak igazolt szamot mondj (Pompeji datumvita, tancjarvany halalozas: NEM allitunk).

- **Irany-valtas 21:41 (Gazda):** 'ne legyen okori, inkabb uj trendekkel' -> tortenelmi POV is elvetve. Lecke: Gazda az AKTUALIS (1-2 hetes) trendformatumokat akarja (OH BOY eszkalacio, luxusreklam hetkoznapi targyrol, mozgas-sablon). Mindig friss trend-riportbol indulj (datumozott forras), es a helyi gephez a targy-alapu (nincs kez/arc) formatum illik legjobban.

## Kiegeszites 2026-09-29: trend-formatumok (OH BOY reveal, luxusreklam-parodia)
- Referencia: store/story-series/ohboy/ (mug/hammer/pizza.json, make_wan.py, run_wan.sh), luxad/ (sock.json), 11-current-trend-ideas-2026-09.md.
- **Wan 2.2 5B egyetlen targyon**: "felfujodik/lebeg" promptra alig mozdul, vagy furcsan deformal (kalapacs felall, zokni osszegorbul).
  Targy-reveal formatumhoz a crash-zoom a klipre (build_cinematic.py `zoom` + `zoom_pow` mp4-en is) es a hard cut a "sok ugyanabbol"
  allokepre viszi a poent; `clip_max` a klip elejet tartja meg, a tobbi kimerevitve. Wan-t hangulati mozgasra hasznald (tomeg, hamu, fust).
- **Deadpan formatum**: Kokoro am_michael speed 0.9, sorok 1,5-2 mp, bass drop + pukk + ding szintetizalva (ohboy/sfx), 8-9 mp, loop.
- **Luxusreklam-parodia**: bm_george speed 0.85, drone + swell + hit, feliratszin #E8D9B0, cap_y 0.80; a Flux talapzatra evszamot rajzol ->
  `anchor` [0.5,0.25] + zoom 1.45 vagja ki; a Flux "atrium" es "levitating" promptok megbizhatobbak, mint a Wan-mozgas.

## SZABALY 2026-09-30 (nexus 1643): ComfyUI eletciklus
- ComfyUI-t CSAK generalashoz inditsd (`scripts/comfy_ctl.sh start`), a sor kiurulese utan (max 15 perc tetlenseg) allitsd le (`stop`, vagy hatterben `idle-watch 15`).
- Batch/chain scriptek vege: mindig `comfy_ctl.sh stop`. Soha ne hagyd ejszakara futni.
- Ellenorzes: `comfy_ctl.sh status` (not running = rendben, ha nincs munka); `free -g` RAM.
- `pkill -f "[r]un2.sh"` IS megoli a sajat shellt, ha a parancssor mashol tartalmazza a "run2.sh" szoveget (pl. `cat > run2.sh`): a bracket-trukk
  csak a minta szovegere ved. Megoldas: valtozon at hivatkozz (`N=run2; pkill -f "[b]ash ${N}.sh"`), vagy kulon Bash-hivasban olj.

## Buktató (2026-10-03): a lánc hibás "kész" jelzése + pkill önkill újra
- A `python3 flux_panels.py spec && echo "X finished"` minta `;`-vel írva akkor is "finished"-et ír, ha a flux lefutás hibával (RAM-őr leállította a ComfyUI-t, connection refused) megszakadt, és a következő szett elindul. Használd helyette a `store/story-series/flux_set.sh spec.json [ramlog]` futtatót: csak a hiányzó id-kat generálja (`flux_missing.py`), újraindítja a ComfyUI-t, max 4 kísérlet, hiányzó képpel sosem jelöl készt ("SET FAILED" sor).
- `pkill`/`pgrep -f` minta: a `A=alias_names; pgrep -f "$A"` is megöli a saját shellt, mert a literál az értékadásban is benne van a parancssorban. Vagy ne öld meg (ha úgyis kilép magától), vagy a mintát darabolva add meg (`A="alias_""names"`), vagy PID-del ölj.
- A ComfyUI (fp32 cast + GGUF) RSS kb. 8,6 GB; 31 GB-os hoston sok claude-session mellett a 3000 MB-os RAM-őr könnyen elsül. A futtató ezért folytatásképes, nem a küszöböt csökkentettük.
- Monitor/tail-f figyelőnél a `grep --line-buffered` után NE tegyél `cut`-ot vagy más pufferelő lépést: a `cut` blokkonként ír, az események nem érkeznek meg. Vagy `stdbuf -oL cut`, vagy hagyd el a vágást, vagy `until grep -q ...` ciklus.
- (2026-11-01, K. ejszakai 70 kep) A ComfyUI --lowvram mellett is ~9 GB RAM-ot foglalt, a swap 8/8 GB megtelt: a flotta lelassult, egy Telegram-uzenet 18 percet kesett, es az OOM leloett egy masik agens elonezeti szerveret. Hosszu batch-nel: korok kozott comfy stop, uj kor csak ha `free -m` available >= 4096 MiB, kulonben varj / reggelre halaszd.

## Buktatók (2026-11-11)
- A ~/ComfyUI mappa (Flux-schnell, Wan 2.2 GGUF modellek, 27 GB) Gazda OK-javal TOROLVE lett helyhiany miatt. Ujrahasznalat elott ujra kell telepiteni es a modelleket letolteni (kb. 27 GB, nezd meg elotte a szabad helyet: df -h /).

## Megosztott csomag
- Scripts: ./scripts/ (comfy_ctl.sh ComfyUI start/stop, flux_panels.py/flux_set.sh/flux_missing.py/flux_img2img.py/sdxl_style.py kepgeneralas, build_cinematic.py/build_animatic.py vagas, wan/ Wan2.x kep-video, hookscore.py, download_style_models.sh)
- Kell hozza: ~/ComfyUI telepitve + Flux/SDXL/Wan modellek (sajat letoltes), GPU, helyi Whisper/TTS. A download_style_models.sh a flotta agent-msg.sh-jat hivja ertesitesre: ha nincs ilyened, torold azt a sort.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
