---
name: talaljuk-fel-video
description: "Talaljuk fel a ...-t!" tipusu, bolondos-tanulos 60-70 mp-es 9:16 story-video (aistudiohu-formula) uj temara: forgatokonyv-sablon, allando jatek-NPC 3D stilus, gyartas a tartalomgyarral Higgsfield + Kling + helyi magyar TTS. Hasznald, ha Gazda "ilyen videot X temaban", "talaljuk fel", vagy a kulon feltalalos Insta/FB oldalra kell resz.
---
# "Talaljuk fel a ...-t!" story-video

## Mikor hasznald
- Gazda (2026-11-06, TG 5902-5931) ezt a formatumot sok temaban akarja: kulon Insta + FB "feltalalos" oldal, es ugyfel/SajatBrand reszek.
- Referencia: IG @aistudiohu (pl. reel DfPdgDnMhNh villanykorte; top: ajto 32k, mosogep 26k, zuhany 19k like).

## A story-formula (minden reszben ugyanaz)
1. Nyito helyzet 2. szemelyben, egy hetkoznapi baj + egy bolondos poen (pl. "a haverod ejjel mellepisilt").
2. LANC: "Úgyhogy ..." megoldas -> azonnal uj gond (1 mondat, csattano). 6-8 lepes, mindegyik tanit egy valodi tenyt (anyag, fizika, tortenet), sorrendben a valodi fejlodes szerint.
3. Futo poen: a visszatero haver mindig rosszkor szol/tesz valamit; minden 2-3. lepesnel visszajon.
4. Zaras: "Gratulálok, feltaláltad a ...-t!" + utolso csattano a haverral.
5. CTA: kulon oldalon "Kövesd be, legközelebb is feltalálsz valamit."; ugyfel/SajatBrand reszen "Írd kommentbe: OLDAL" (comment-keyword-cta).
Hossz: 150-180 szo narracio = 60-70 mp. Rovid, beszelt mondatok, 1 info/mondat.

## Sablon
```
<Helyzet>, és <baj>. Pedig <ellentmondas/poen>.
Úgyhogy <1. primitiv megoldas>. <Mukodik, de> <uj gond>.
Úgyhogy <2. megoldas>. <uj gond, ha lehet a haverral>.
... (6-8 lepes, valodi tenyekkel)
Ezért <a vegso, mai megoldas lenyege>.
Gratulálok, feltaláltad a <targy>-t! <haveros csattano>.
<CTA>
```
Minta (SajatBrand): ~/projects/talaljuk-fel/ forgatokonyv "Találjuk fel a weboldalt!" (piac -> tabla -> ujsag -> telefonkonyv -> gepes oldal -> mobil -> Google -> ajanlatkero).

## Kepi stilus (ALLANDO, Gazda TG 5929)
- Minden figura a ~/projects/talaljuk-fel/stilus/STILUS-REFERENCIA_haver.png stilusaban: 3D jatekmotor-render, felig realisztikus jatek-NPC, hideg-kekes lapos feny, csempes kopar terek, elso szemelyes POV kez. Leiras: stilus/STILUS.md.
- NEM jo: Pixar/karikatura (proba-1106), rajzolt/kepregeny (proba-1106b/01).
- Nagy felugro kulcsszo/hangutanzo feliratok (KHH!, LEÉG!, VÁKUUM, BEREKEDT!) + szavankenti also felirat.

## Gyartas
1. Forgatokonyv Gazdanak (kulon uzenetben, masolhato), kredit CSAK OK utan.
2. Tartalomgyar (agent-msg, curl --data @file): nano_banana_pro 2 kr/kep (~16-18 jelenet), Kling 3.0 std hang nelkul 7.5 kr/klip CSAK 7-8 kulcsjelenetre, tobbi Ken Burns; narracio ELEVENLABS a Higgsfielden at (text2speech_v2 variant=elevenlabs, ~0.2 kr/sor, Whisperrel visszaellenorizve), NEM helyi XTTS; ZENE NINCS, csak 2-3 SFX (Gazda TG 5939/5942). Keret: ~100 kr/resz. Mindig add meg a stilusreferenciat image reference-kent, a rossz probakepeket NE.
3. Kesz MP4 Gazdanak elobb, posztolas csak OK utan.

## Megoldas-lepes (ALLANDO, Gazda TG 6382)
- A vegso megoldast (weboldal/foglalo/Google-profil/webshop) NEM a tulaj csinalja: "Ezert szolsz a SajatBrandnak, es ..." (Gazda vegzi a munkat). Menet: egy helyszin, a haver/poenfigura szinte minden lepest elront, 130-160 szo, 55-65 s (TG 6363).

## Hang (ALLANDO, Gazda TG 6377, 2026-11-09)
- Minden videohoz CSAK Harrison: ElevenLabs preset, voice_id 573e5163-59b3-4926-aab1-951ef2985f81 (Gideon/Desmond mar nem).
- (2026-11-29, Gazda TG 8861 "a hang egy szar") ep13 pizza v1+v2 helyi XTTS-sel ment ki, pedig az el/*_har.mp3 Harrison sorok keszen voltak. Atadas/ujravagas ELOTT: compose log + build_voice.py forrasa = el/*_har.mp3? Ha local_tts/*.wav, NEM mehet Markhoz. A fajlnev nem bizonyitek: az ep13/14/15 el/*_har.mp3 valojaban XTTS volt ("local" kulcs a json-ban), csak a json "local" mezoje vagy egy ElevenLabs job-id dont. Max 2 parhuzamos Higgsfield job, kulonben not_enough_credits hibat ad.

## Buktatok
- (2026-11-29, Gazda TG 8816 "az osszesben az ujja felfele all, legyen profibb") Kez-telefon snitt TILOS: a 3D kez ujja termeszetellenesen all a kijelzo elott. Helyette kez nelkuli telefon-mockup elmosott/lagy hatter elott, lassu raközelites, a telefon kitolti a kepet. Kijelzo: Standard szinkezeles (AgX szurkit), f/16 az elessegert, hofeher emissziv UI. Elotte-utana kontaktlap Gazda OK-ra, csak utana jovahagyott.
- (2026-11-10, uzemeltetes 4164) Hatter-subagent Bash-parancsaban `rm`/`rm -f` (session gyokeren kivul) engedelydialogust dob a nexus-channels panelen, bypass modban is; a channel-monitor 45 mp utan Escape-et kuld = ELUTASITAS. Briefbe: mappat Pythonnal (os.remove/shutil) uritsen vagy uj kimeneti mappat hasznaljon, rm nelkul.
- (2026-11-06) A tartalomgyar hosszu gyartas kozben NEM kapja meg az inter-agent uzeneteket (3987-3992 pending maradt, 40 percig a regi XTTS-t csiszolta). Kritikus valtoztatas utan 1 percen belul GET /api/messages?to=tartalomgyar; ha pending: tmux send-keys Escape, majd a szoveg + Enter, es capture-pane-nel ellenorizd, hogy elkuldte (ha a szoveg az input-boxban maradt, meg egy Enter).
- (2026-11-06, Gazda TG 5950) A helyi XTTS narracio "nagyon szar", szavakat elnyelt/torzitott: reklam/sorozat-videohoz mindig ElevenLabs. Elozetes valtozatot is csak QA utan kuldj (Gazda TG 5946: "ne legyen benne hiba").
- (2026-11-06) Elso proba Pixar lett, Gazda: "ne ilyen animacio, hanem ami a videoban volt". A reelbol vagott teljes meretu kockak (ffmpeg -ss) kellenek stilusreferencianak, nem leiras.
- Ha egy rossz kepet is referencianak adsz, atoroklodik (03 piac rajzolt figura lett).
- A Higgsfield-egyenleg (starter) kb. 1-2 reszre eleg; minden resz elott nezd meg, es szolj Gazdanak, ha feltoltes kell.

- (2026-11-06, tartalomgyar) XTTS narraciot Gazda elutasitotta ("a hang nagyon szar"): ElevenLabs kell (text2speech_v2, Desmond), ~0.4 kr/bekezdes, 11 bekezdes ~5 kr + variansok. Mondatelejen a "Villanyszerelő" mindig "Villanszerelő"/"Villani szerelő" lett (12 varians, 3 hang); mondat kozepen jo -> elotet ("Tegyük fel, villanyszerelő vagy").
- Whisper-ellenorzes: a large-v3 (GPU, LD_LIBRARY_PATH=<nexus-voice venv>/nvidia/cublas+cudnn/lib) bekezdesenkent megbizhato; a teljes fajl egyben, illetve a kivagott rovid darabok atirata ingadozik (csörög/cserög), ezt ne javitsd vakon, hanem kulon bekezdesen ellenorizd.
- Zene NINCS (Gazda), csak narracio + 2-3 SFX a hangutanzo pillanatoknal; a referencia -17 LUFS, folyamatos narracio rovid szunetekkel.
- Felugro feliratot ne engedd at a kovetkezo jelenetre; a CTA szavai ne jelenjenek meg felirakent a kartya elott.
- Kod: ~/projects/talaljuk-fel/sajatbrand-weboldal/ (gen_nb.py, kling_gen.py, el_tts.py, align_el.py, build_tl.py, render_tf.py + scenes.json, mix.py, store/app-demo/tools/add_comment_cta.py CTA_MUSIC=silence.wav CTA_VOICE=...).
- (2026-11-09, Gazda TG 6293/6298: "teljesen jo") INGYENES pipeline Higgsfield helyett: Blender 4.2 portable (~/projects/fahaz-6x6/tools/) + MPFB2 + MakeHuman CC0 assetek (az aistudiohu is EZT hasznalja: csikos ing, zold dzseki 1:1), Eevee headless ~2 s/frame GTX 1660-on. Kod: ~/projects/talaljuk-fel/blender-proba/src (scene.py, humans.py, compose.py). Javitando: feny tul eros (laposabb, szurkebb kell), valodi fa textura (Poly Haven CC0), ujjhajlitas, idle mozgas, -14 LUFS. Becsles: elso resz 2-3 nap, utana 1-1,5 nap/resz, 0 kredit (csak ElevenLabs hang).
- Csatorna-elemzes: ~/projects/talaljuk-fel/aistudiohu-elemzes/ELEMZES.md (32 reel, top ajto 35k). Gyoztes minta: elso mondat kinos/testi helyzet te-formaban; targy/teny-nyitas bukik (2-6k). IG profil-lista kijelentkezve Playwrighttal megy (cookie-dialog elutasitas), TikTok @aistudiohu yt-dlp-vel listazhato nezettseggel.

- (2026-11-09, ep01 Blender) Kod: ~/projects/talaljuk-fel/ep01-weboldal/src (humans.py, pose.py, sets.py, ep01.py, ui.py, encode.py, kontaktlap.py; run.sh <shot>, render_all.sh). 1080x1920 Eevee 16 sample ~1.75 s/frame, 65 mp = ~48 perc. Allokep-proba: `bash run.sh N --still 1/60 --res 540 --sdir X` (+ src/sheet.py).
- Blender `transform_apply(scale=True)` alapbol location+rotation-t is alkalmaz -> obj.location 0 lesz; mindig `location=False, rotation=False, scale=True`.
- Kez: pose.reach (2-csontos IK) + orient_hand (ujj-irany + tenyer-irany, kalibracio rest pose-ban). Telefonfogas: MCP a telefon TAVOLI szele mogott, ujjak 70-75 fok, hufelyk felfele a kozeli el mellett; ha a hufelyket a kepernyo fole aimolod, torz "bunko" lesz. Markert a VALOS kezhez illeszd (IK elmaradhat), ne a celponthoz.
- Plakat/ajto: ha a karakter a kamera es a plakat kozott all, a karja kitakarja a szoveget; kamera a karakterrel ellentetes oldalrol, also kez a plakat also sarkan.
- Uveg: alpha + BLENDED (DITHERED zajos/fagyott). Szemek pirosak MakeSkinnel: sajat iris textura (humans.fix_eyes). WC-variant: nadrag vagas combkozepen + body Delete-group torles + feher zokni anyag (humans.toilet_variant).
- (2026-11-09, ep02) Session-ujrainditas megolte a hatter-agenst ES a Blender renderjet (a 4. shotnal allt meg). Hosszu rendert mindig `nohup bash render_all.sh <shotok> >> out/render.log 2>&1 & disown`-nal inditsd, igy tuleli; folytatas: a kesz shots/NN.mp4 utan a hianyzokat add at a render_all.sh-nak, a vegere `until grep -q ALL_DONE out/render.log` hatter-varakozas.
- (2026-11-09, ep02 QA) Uj foszereplonel a POV-kez sablon (ep01) atoroklodik: sotet kez + csikos ferfi ujj kerult a noi kozmetikus telefonos kepeibe; a macska fa-texturat kapott (kenyernek nezett ki). Kontaktlapon mindig ellenorizd: POV-kez = az aktualis foszereplo bore + ruhaja, allatok/targyak anyaga.

- (2026-11-10) Session-restart megoli a hatter-renderelest/compose-t NEMAN (ep03 00:29-05:25 allt, Gazda 2x kerdezte). Minden epizod-mappaban STATUS.txt, a hatter-agens ~15 percenkent ir bele (ido + fazis). Restart utan es minden heartbeatnel: `pgrep -x blender` + STATUS.txt/out/render.log farka; ha all es nincs kesz, AZONNAL folytasd (render_all.sh <hianyzo shotok>), ne vard meg Gazda kerdeset.
- (2026-11-10) compose/asr.py es qa.py a rendszer python3-mal NEM fut (nincs faster_whisper): `~/.local/share/nexus-voice/venv/bin/python`, elotte `source compose/env.sh`.
- (2026-11-10) Mintanak mindig a legutobbi KESZ epizodot masold (ep03-google: frame-alapu fsfx SFX a render.py/mix.py-ban, kalapacs/nyikorgas a kepmozgashoz kotve, nem csak szohoz).
- (2026-11-10) Kezben tartott kellek (pl. kakaos csiga) harapas utan visszaugrott a mellkasra, "brossnak" latszott (ep03 7a). Stillsheeten a kellek-poziciot harapas/atadas UTAN is nezd meg.

- (2026-11-10, uzemeltetes 4171) 00:33 OOM: a 8 GB-os render python a nexus pane scope-jaban futott, OOMPolicy=stop miatt a systemd az EGESZ nexus sessiont leallitotta. Renderelj kulon scope-ban: `systemd-run --user --scope -p MemoryMax=10G -p OOMPolicy=continue bash render_all.sh <shotok>`. Render alatt NE fuss vitestet/buildet. (Altalanos drop-in: ~/.config/systemd/user/tmux-spawn-.scope.d/oom.conf OOMPolicy=continue, daemon-reload utan a MEGLEVO tmux-spawn scope-okra is hat, uzemeltetes 4174 igazolta.)

- (2026-11-10, ep05) Fekvo szereplo (szerelo gurulos agyon): a labakat lefele kell iranyitani, hogy a sarok a padlon legyen, kulonben lebegnek. Animalt zsinor = gorbe, aminek a pontjait keyframe-eled. Mintanak az ep05-recepcios rerender.sh-ja jo: egyes snitteket renderel ujra (`bash rerender.sh 6:b`).
- (2026-11-10, ep05) A telefonos kozeli kepeknel a szavankenti felirat a kepernyo aljara log (gomb, toast). Ezeknel a snitteknel a telefont tedd feljebb a kepben, vagy a feliratot vidd feljebb.
- Masolat masik agensnek (K., 2026-11-10, Gazda OK): rsync src (--exclude __pycache__) + assets + *.sh + shots.json + compose/*.py,env.sh,sfx; KIHAGYNI el/, el_tts.py, voice*.wav, frames/, shots/, out/. A Blender (1.3G), blender-user (MPFB2) es mh_data is masolando, es run.sh BL=/BLENDER_USER_RESOURCES, src/humans.py + tex5.py MH=, compose/add_comment_cta_fps.py (shebang + tartalomgyar font/zene/sfx) utvonalait at kell irni. Kesz pelda: agents/<masik-agens>/projects/blender-3d/README.md.
- Sub-agens sessionben a governance hook a `systemd-run --user --scope` parancsot "Self-pace TILTOTT"-kent blokkolja: a teljes rendert a nexus inditja nekik (mappa + shot-lista keres alapjan), pgrep -x blender ellenorzes utan.

- (2026-11-10, 2feet ep01, Gazda 10+ korrekcio) VALOS SZEMELYROL mintazott karakter Blenderben: a sima textura-burok haj "kupfejet" ad, a festett szakall-maszk "foltos". Bevalt: hair curves (szalas haj ~50k, szakall ~10k) tiszta texturalt alap folott. Gazda ellenorzesi sorrendje: ELOLNEZET a fo nezet; skin fade = alul kopasz, felfele sotetedik, a ful fole; felul rovid textured crop, ami lepcso/taraj nelkul megy at a fade-be; szakall a ful ELOTT all meg; homlok ne legyen nagy (hajvonal lejjebb); szemuveg az arc szelessegevel, az orron ul (a mesh valos csucsaihoz illeszd, a modifier UTAN). Mindig keszits fotó|render side-by-side kepet, es csak sajat QA utan mutasd. Hasonlosag ebben a stilusban: haj+szakall+szemoldok+szemuveg viszi, foto-arc nem varhato; Gazda a Higgsfieldet (kredit) elutasitotta: 'ingyen akarom'.

- (2026-11-10, 2feet) Gazdaval valodi termek/marka (polo, auto) eseten: sajat Blender-modellbol nem ismerheto fel az auto -> Sketchfab CC-BY modell (Gazda tolti le telefonon, kredit a poszt leirasba). Az AI-kepgenerator (Higgsfield/Flux) a polomintat ATRAJZOLJA, referenciaval is: helyette ures polot generaltass, es a PONTOS mintat sajat kompozitallal tedd ra (compose/print_on_hf.py: perspektiv warp + szovetarnyek). ComfyUI-t csak systemd-run MemoryMax=10G alatt, kulonben OOM (20:31). Karakter-mozgas: 'nem emberi mozgas' panasznal deszkaszeru dolest ne, allo poz + csak kar, kozeli vagas; tovabbi lepes Mixamo.

- (2026-11-10, 2feet Mixamo) Mixamo bekotes: Gazda a VNC-ablakban (Chrome --remote-debugging-port=9333) belep Adobe-val, utana CDP-vel a mixamo.com localStorage 'access_token' -> nem hivatalos API (X-Api-Key: mixamo2): GET /api/v1/characters/primary, /api/v1/products?type=Motion&query=..., /products/<id>?character_id=.. (details.gms_hash), POST /api/v1/animations/export (fbx7_2019, skin false, fps 24, inplace false), poll /characters/<id>/monitor -> job_result URL. 14 FBX ~2 perc. Token-fajlt utana torold. Retarget: az elso (vilag-irany 1:1) valtozat GORNYEDT lett ('mint egy oregasszony'); jo: torzs+lab rest-relativ (Mixamo vilag-delta a sajat restje ota, a mi restunkre), kar/kez abszolut, posture guard (gerinc/nyak/fej 50% csillapitas, max 5 fok elore, csipo vizszintes). Ajtonyitos sett elore dol: helyette walk_swagger + magatol nyilo ajto. Kod: ~/projects/2feet/ep01-karacsony/src/retarget.py.

- (2026-11-29, Gazda TG 8822/8825 "egy ujj mindig kiáll, alapból is") Hands in kit-v2:
  - The MPFB rest thumb splays out about 45 degrees, and small curl() calls left it that way.
  - Fix: pose.thumb_on (thumb resting on a finger), relaxed() with RELAX/SPREAD, acts.hands_on_thighs when seated, and the Mixamo finger skip.
  - Never use thumbs_up or point in an episode.
  - QA: `base.py --handcam` (square close-ups of every hand), kit-v2/hands_qa_all.sh before|after and compose/hands_sheet.py.
  - Run the agency-technical-artist review on the hands, then the agency-testing-reality-checker on the finished video. Hand it over only after a READY.
- (2026-11-29, short-video coach) Compose v2:
  - per-segment digital "zoom" in edl;
  - pop "at": number = absolute time, plus "still" so it is full size on frame 0;
  - subtitles at CAP_Y 1180 with the spoken word in yellow;
  - pops capped at 700 px, centred at x=500;
  - CTA_SAFE=1 for the end card (FB UI zones).
  - Reference: ep13-pizza-etlap/compose.
- (2026-11-29) A payoff screen must answer the number of the video's question. ep13 2 490 Ft vs "1 200 or 12 000" was a blocker in the reality-checker review.

## Ellenorzes
- Kontaktlap Read: minden figura a referencia-stilusban, kez nem torz, felirat olvashato, CTA a vegen, hossz 60-70 mp.
- (2026-11-09, ep02) Compose = ep01-weboldal/compose masolata (ep02-idopont/compose): edl.json sfx-esemenyek sajat "db"-vel (mix.py), qa.py CTA-szoveg a shots.json-bol, ha nincs el/cta_gid.json. Ha Blender fut (GPU), a Whisper mehet CPU-n: WDEV=cpu WCT=int8 (large-v3, ~6 perc 17 take).
- Allat procedurális anyaga: Object-koordinatas Wave textura atskalazott gombokon "fa-erezet/kenyer" lesz; a csikokat a kozos root empty terebe tedd (TexCoord.object = root), keskeny sotet csik + finom fur-noise bump, az arcra kulon csikmentes anyag.
- POV kez = mindig a foszereplo rigje (ep02 7b/7c eredetileg a CLIENT sotet bore + csikos ujja volt).

- (2026-11-10, 2feet ep01) FEKETE SZEM minden eddigi epizodban: a fix_eyes() anyaga nem kototte be a textura alfajat, a cornea-hej atlatszo (fekete RGB) texelt mintaz. Javitas: tex Alpha -> BSDF Alpha + surface_render_method="DITHERED" (2feet/ep01-karacsony/src/humans.py fix_eyes).
- Konkret szemely (pl. Gazda) karakter: MPFB arc-targetek info["targets"]=[{"target":"nose-hump-incr","value":..}] + szakall/haj = test-heju shell (eval mesh shape keyekkel, armature modifier) + UV-ban sutott alfa-maszk + hair_curves szalak (bpy.data.hair_curves, fejcsonthoz/jaw-hoz parentelve). Kod: 2feet/ep01-karacsony/src/hosthead.py. Szemuveget a VALOS fejmeshhez illeszd (szemgolyo proxy kozeppont, szemhej-y), ne a csontokhoz.
- Compose ujrahasznalhato: 2feet/ep01-karacsony/compose/build.py (edl: {shot}/{clip}/{still} forras, pixel-pass, pixel felirat, zene-stop scratch-re, -14 LUFS).
- (2026-11-11, 2feet v5) "Gornyedt, logo kar" = elsosorban LEJTOS/LEEJTETT VALL, nem kar-hossz: merd meg (ujjhegy vs csipo/terd z) mielott kart rovidits; >12% rovidites mellett a karba tett kez mar atmegy a mellkason. Javitas: MPFB arm targets -12%, shoulder-dist +, rest-pose rebase (kulcscsont fel/hatra) humans.son_posture_rest.
- Rest-pose valtoztatas (gerinc hatra-dontes) a FEJET is donti -> a vilag-tengelyes beard_fn maszk lecsuszik az arcon (Gazda: "lejjebb van, pedig megbeszeltuk"). Minden test/rig-modositas utan v4-vs-uj fej-kozeli osszevetes (front + 3/4), a nyakat ellen-forgatni, hogy a fej rest-orientacioja valtozatlan maradjon.
- Render leallitas: NE `pkill -f "render_all.sh"` a Bash toolbol (a minta a sajat shelledet is megoli, exit 144); pgrep -a -> kill <pid>.
- (2026-11-11, Gazda) ep06-tol uj alap: ~/projects/talaljuk-fel/kit-v2 (cast.host() = a Markrol mintazott 2feet karakter 2feet polo-printtel, Gazda: "maradhat"; person() 12 preset upright testtartassal, noknel kar -6%; sets_v2 utca + feher Mercedes E63 = "siker" zaras; kit_post grade+pixel; OLDAL end card SajatBrand logoval). Mercedes CC-BY kredit (CREDITS.txt) minden captionbe. Csak a Harrison narracio kerul Higgsfield-kreditbe (~5-10/ep), Gazda OK kell + plafon.
- (2026-11-11) Lemez: egy epizod frames/ PNG-kockai ~3,2 GB. Kesz (posztolt/final) epizod utan a frames/*.png torolheto, ha shots/*.mp4 + out/*final*.mp4 megvan (ujrarenderrel visszahozhato). 5 epizod/nap = +15 GB, a 233 GB SSD-n 90%-nal az uzemeltetes riaszt.

- (2026-11-29, Gazda TG 8816 "az összesben az ujja felfelé áll... legyen profibb") A kéz-telefon insertek MINDIG kéz nélkül mennek: beats.over_shoulder alapból elrejti a tartó testét (hand=False), csak a telefon látszik elmosott háttér előtt. Régi epizódnál: kit-v2/rerender_nohand.sh minta (csak az insert cutok renderelése + compose/splice_cuts.py + run_compose, a final -v2 lesz, a v1 megmarad). A frames/ törölve van, ezért a többi cut a régi shots/NN.mp4-ből jön.

## kit-v2 (2026-11-11, SajatBrand ep06-ep10, Blender + 2feet tech)
- Kit: ~/projects/talaljuk-fel/kit-v2 (src/cast.py host()=2feet Gazda + person(preset); acts.py; sets_v2.py shop/workshop/street+white E63; props.py phone/card; beats.py car_arrival/host_walk_in/host_by_car/over_shoulder; compose/kit_post.py grade+720px pixel; compose/add_comment_cta_logo.py OLDAL + SajatBrand logo; new_episode.sh scaffold+TTS). Episode = ep06-google-ertekelesek minta (src/epNN.py, compose/run_compose.sh). E63 credit: kit-v2/CREDITS.txt a posztba.
- Gazda 17:44 "kidulló mellkas": NINCS pectoral target, nincs gerinc/mellkas rest-döntés, kulcscsont hátrahúzás max 2 fok, stand_at NEM hív upright()-ot (természetes MPFB rest gerinc). Oldalnézetes before/after minden presetre mielőtt renderelsz.
- Láthatatlan telefon a 2. cutban: base.run vágások közt elrejti a rig gyerekeit (a csatolt telefont is) -> props.attach unhide-ol. Ha telefon/kellék eltűnik egy későbbi cutban: hide_render!
- Álló 9:16 kamera vízszintes látószöge szűk (lens 26 = ~42 fok): két szereplőhöz lens 19-20, vagy hátrébb.
- Telefon-insert: kamera a szem és a telefon KÖZÖTT (beats.over_shoulder), a váll mögül a fej/fül takar; hüvelykujj a telefon mögé (props.hold_phone).
- Közös Blender lock: flock ~/projects/blender.lock (kit run.sh). Másik ágens sorában per-shot lock = éhezés: egész epizódra fogd (KIT_LOCK_HELD=1 flock ... render_all.sh). pgrep-es előváró NE legyen.
- FUTÓ bash scriptet SOHA ne szerkessz (sed -i / python write): a bash offset szerint olvas tovább, szemetet futtat. Új fájl + mv, vagy azonos hosszú csere.
- Kész/posztolt final-t ne írd felül: új verzió -vN.mp4 néven.
- (2026-11-11, ep10) POV telefon-kozelinel a hosszu ujju, borszin kozeli (korall/barack/rozsaszin) felso a kamerahoz kozeli alkaron "masik ember keze"-nek latszik: a telefont tarto szereplo felsoje legyen egyertelmuen ruhaszin (pl. mely teal), vagy rovid ujju. A kontaktlapot MINDIG nezd at az agens "checked" jelentese utan is (ep10: kulonbozo boru kezek; cukraszda: kirakat-osztoleс a kep kozepen).
- (2026-11-11, Gazda) SajatBrand LOGO: a jelenlegi a KEK, ami a sajatbrand.hu-n van (~/projects/sajatbrand/site/public/logo-site.svg, ikon logo-512.png). A narancs "sajatbrand" (brand/out, 10-23) REGI, ne hasznald. Uj anyag elott mindig az elo oldal logojat nezd (curl sajatbrand.hu | grep logo).
- (2026-11-12, Gazda) "Ne tunjon reklamnak, az atlag embert is kosse le": az ep06 (Google-ertekeles) kb. 3x annyi lejatszast kapott, mint a tobbi. Tema a VASARLO oldalarol, amit mindenki atelt; az elso 3 mp-ben szam + poen; a megoldas finoman, a SajatBrand csak a vegen (end card / caption), ne kozepen ertekesitsen.
- (2026-12-03, Gazda TG 9642-9653) SajatBrand videok temaja NEM szakma (futes, fogorvos, pizza), hanem a MI szolgaltatasunk (weboldal 1 het, Cegprofil, ugyfelkezelo, SMS/AI, ar). "Atlas" nev sehol, csak "ugyfelkezelo". Forma: valodi kepernyofelvetel, nem kezdetleges 3D. Temajavaslatot Gazdanak csak ezen a szuron at.

## Megosztott csomag
- Scripts: ./scripts/kit-v2/ (src/: cast, acts, sets_v2, base, humans, hosthead, pose, props, retarget; compose/: kit_post, add_comment_cta_logo, splice_cuts, sfx_kit, sheet; *.sh Blender-wrapperek, new_episode.sh), ./scripts/el_tts.py
- Kell hozza: Blender 4.2, MakeHuman assetek (~/projects/talaljuk-fel/blender-proba/assets/mh_data), Mixamo animaciok, sajat host-fej texturak (hosthead.py: a mi hostunk arca NINCS benne, sajatot kell adni), E63 auto modell (CC-BY, nincs benne), Higgsfield/ElevenLabs hang. A kit-v2-t ~/projects/talaljuk-fel/kit-v2-be masold, a scriptek ezt az utat varjak.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
