---
name: short-video-content-pipeline
description: YouTube Shorts / Instagram Reels tipusu napi rovid-video tartalomgyartas felallitasa nem-jogvedett forrasokbol (kozkincs/CC klip + sajat hozzaadott ertek). Hasznald ha valaki napi tobb-videos short-form content pipeline-t ker, vagy egy meglevo ilyen projektet kell tovabbfejleszteni/hibaelharitani.
---
# Rövid-videó tartalomgyártás (Shorts/Reels)

## Mikor használd
- Napi/rendszeres YouTube Shorts + Instagram Reels gyártás kérése, nem jogvédett forrásból (közkincs/CC).
- Meglévő ilyen pipeline (pl. `agents/tartalomgyar`) hibaelhárítása, bővítése.

## Eljárás
1. **Forrás**: elsődlegesen közkincs (NASA Image and Video Library kiváló, US kormányzati munka), másodlagosan CC0 stock-video (Pexels/Pixabay/Mixkit/Coverr, kereskedelmi felhasználásra is jó, attribúció nem kötelező). archive.org/Wikimedia csak fájlonkénti licenc-ellenőrzéssel. Élő vadonleső-kamerák (explore.org-típus) TILTOTTAK saját ToS szerint, ne építs rájuk terv nélkül külön engedély nélkül.
2. **Formátum-választás, KRITIKUS jogi/platform szempont**: a YouTube "Reused Content" policy és az Instagram originalitás-szabályai CSATORNA-szinten büntetnek egy naiv "közkincs klip + zene, semmi hozzáadott érték" modellt (a demonetizáció/láthatóság-vesztés nem videónkénti, hanem az EGÉSZ csatornát érintheti). Oktató/tényközlő keretezés (hook -> tény -> forrás) EXPLICIT védett kategória -- ez egyszerre jogtiszta és platform-biztonságos. Mindig legyen saját keretezés/kommentár/brand-stílus, ne nyers klip-összevágás.
3. **Vágó eszköz**: helyi ffmpeg (ingyenes) bőven elég valódi klipek vágásához -- NE fizetős AI video-gen API-t válassz alapértelmezettként napi 10+ videónál (kb. 15-225 USD/nap lenne), csak ha a forrásklip-alapú modell tényleg nem elég.
4. **Zeneforrás**: Mixkit/Pixabay Music oldalak listing-HTML-je gyakran JSON-LD structured data-ban tartalmazza a közvetlen mp3-URL-t -- egyszerű parse+curl elég, NEM kell hozzá böngésző-automatizálás/Playwright (próbáld ezt ELŐSZÖR, mielőtt Flotta-7 scraper-jóváhagyást kérnél). A YouTube Audio Library számai KIZÁRÓLAG YouTube-on használhatók -- ha ugyanazt a videót Instagramra is feltöltöd, ez ToS-sértés, használj platform-független forrást (Mixkit/Pixabay) helyette.
5. **ffmpeg lánc sorrend-buktató**: ha van hangerő-normalizálás (`loudnorm`) ÉS fade-out is a láncban, a fade-nek MINDIG a lánc VÉGÉN kell lennie -- ha a normalizálás a fade UTÁN fut, észrevétlenül "kijavítja"/visszahúzza az elhalkulást. Ellenőrzés: `silencedetect` filter a kimeneten.
6. **Feltöltés-automatizálás vs kézi**: NE feltételezd hogy a tulajdonos automatizált feltöltést akar -- kérdezd meg explicit, lehet hogy elég ha ő maga posztolja a kész fájlokat (egyszerűbb, gyorsabb setup). Ha mégis automatizálás kell:
   - **YouTube**: a meglévő Google OAuth refresh-token mintával (lásd `headless-google-oauth` skill) megoldható, `youtube.upload` scope, resumable upload API, napi kvóta (100 hívás) bőven elég kis mennyiséghez.
   - **Instagram Graph API**: NEM kell feltétlenül a heteket váró App Review! Ha a Meta Developer App **Development Mode**-ban marad, és a célzott Instagram Business/Facebook fiókot **Tester szerepkörrel** hozzáadod az apphoz, a `instagram_business_content_publish` jogosultság Standard Access szinten AZONNAL használható -- de KIZÁRÓLAG a saját/kezelt fiókra, nem harmadik felekére. App Review csak akkor kell, ha idegen fiókokra posztolnál vagy nyilvános "Live" módba váltanál. Az egyetlen manuális lépés: a tulajdonos elfogadja a Tester-meghívást az Instagram appban (Beállítások → Appok és weboldalak).
   - Instagram API-nál a feltöltés egy PUBLIKUSAN elérhető `video_url`-t húz le a saját szerveréről -- egy Tailscale-only URL nem jó erre, kell publikus (átmeneti) hosting.
7. **Kész fájlok eljuttatása a tulajdonoshoz**: ha nincs kijelölt megosztott tárhely (Drive stb.), a legegyszerűbb út a natív Telegram reply tool `files` paramétere -- pár MB-os rövid videók simán elférnek az 50MB-os határon belül, nem kell külön infrastruktúra.

## Buktatók
- Ne fogadj el "brandelt promó-videót" (pl. hivatalos NASA highlight-videó beégetett saját feliratozással) forrásklipnek -- ütközik a saját brand-sablonoddal, keress helyette nyers/kevésbé brandelt forrást.
- Feliratsor-hossz: egy adott fontméretnél (pl. 58px) kb. 26 karakter után túlfut a doboz szélén -- teszteld vizuálisan a tényleges legrosszabb esetet (leghosszabb várható mondat), ne csak egy rövid mintaszöveggel.
- Gyors, egymást keresztező irányváltások (VNC/OAuth kell -> mégse kell -> mégis) normálisak egy élő tulajdonossal folytatott egyeztetésben -- mindig a LEGUTOLSÓ instrukciót kövesd, és nyugodtan kérdezz vissza ha két üzenet ellentmond egymásnak.

- (2026-11-03, SajatBrand, Gazda: "zugas van, valami beakadt") A kozos SFX-listaban a 'click' (mixkit_2531) valojaban 19,6 mp-es gepeles-felvetel volt, a 'whoosh2' (mixkit_2350) tartott sipolo felhangokat ad: mind a 10 kesz videot elrontotta. Uj SFX-nel merd a hosszat es nezd meg a spektrumot (`showspectrumpic`), mielott a konyvtarba kerul; kesz videonal spektrum-QA (vizszintes csikok = beakadt hang, szeles sav = zug). Javitas a mentett keverobol (tartalomgyar: store/app-demo/tools/remix_fc_audiofix.py).
- (Gazda 2026-11-03) MINDEN social video VEGEN komment-kulcsszo CTA kartya ("IRD KOMMENTBE: <SZO>" + mit kap), es ugyanez a captionben is. Csak captionben NEM eleg. Eszkoz: tartalomgyar store/app-demo/tools/add_comment_cta.py.- (2026-11-17, GTA V vs 6 shortok) Kodbol (numpy) generalt "zene" szurt zajjal/whoosh-sal: Gazda szerint "eleg szar, mintha valaki belefujna". Ne hasznalj procedurális zenet. Jogtiszta valodi zene kell (Pixabay Music / YouTube Audio Library, licenc feljegyezve), plusz egy zene nelkuli _nomusic valtozat, hogy Gazda feltolteskor a platformon beluli felkapott hangot tehessen ala. Kuldes elott hallgasd meg / astats.

## Konzisztens AI-karakteres stílus (Higgsfield, 2026-09-20)
Ha a cél NEM valós archív felvétel + vágás, hanem konzisztens, rajzolt/illusztrált karakterekkel elmesélt sztoris videó (pl. egy Instagram-fiók stílusát referenciaként küldik) -- ez MÁR fizetős kép/videó-generálást igényel, az ffmpeg-es vágó lánc nem elég. Higgsfield API-val ez megoldható:
- Regisztráció (cloud.higgsfield.ai/sign-up, email/SSO) nem igényel azonnal kártyát, de a tényleges API-generáláshoz kártya + minimum feltöltés kell -- ezt a fiók tulajdonosának kell elvégeznie, nem a sub-agentnek.
- **Karakterkonzisztencia (Soul ID) API-elérhetősége bizonytalan a dokumentációból** -- a hivatalos blogposztok webapp-only funkcióként írják le, de a REST API-n valójában létezik: `GET /v1/custom-references/list` és `POST /v1/custom-references` (kötelező mezők: `name`, `input_images`) ténylegesen működik és 200-at ad. NE higgy a puszta dokumentáció-keresésnek (ellentmondásos eredményt adhat) -- validáld közvetlen, hitelesített API-hívással (üres/teszt body is elég, ez ingyenes, nem generálás).
- Auth: `hf-api-key` + `hf-secret` header-pár működött a `/v1/custom-references` végpontokon; a generálási végpontokhoz a docs egy másik formátumot (`Authorization: Key id:secret`) is említ -- tesztelendő külön.
- **Etikai/jogi óvatosság**: ha egy konkrét referencia-videó konkrét, felismerhető karaktereket mutat (pl. egy másik alkotó saját figurái), NE másold le szó szerint azokat -- tervezz saját, eredeti karaktert ugyanabban a stílusban/hangulatban, és kérdezz vissza a tulajdonosnál ha nem egyértelmű hogy ez elvárás.

## Realisztikus (nem "AI-szagú") mozgás termékpromó klipeknél (fal.ai/Kling/Seedance, 2026-09-21)
Ha a cél egy valós ügyfélfotóból animált, hiteles (nem rajzolt/stilizált) termékpromó klip (pl. kisvállalkozásnak eladott AI-videó szolgáltatás), a fő elfogadási kritérium NEM a technikai futás, hanem hogy **a végeredményen ne látszódjon hogy AI-generált**. Ehhez:
- **Sose adj a mozgás-modellnek (Kling 3.0, Seedance) puszta hangulati instrukciót** ("lassú, nyugodt mozgás") -- a modell nem érti mi van a képen, és fizikailag értelmetlen cselekvést gyárt (pl. csavarhúzót két kézzel fog).
- **Eljárás ami bevált**: (1) írd le a forrásképet szó szerint, ízület/kéz-szinten pontosan (melyik kéz mit fog, testtartás, tárgyak, háttér, fényirány, kamera-pozíció); (2) ezt a leírást szó szerint építsd a mozgás-promptba, a cselekvést is ízületre bontva ("csak a bal csukló forgatja X-et két negyedfordulattal, a jobb kéz mozdulatlanul tartja Y-t"); (3) adj explicit TILTÁSOKAT is ("a tárgy csak a bal kézben marad, lábak/váll/kamera mozdulatlan"); (4) ami nincs specifikálva, arra írd elő hogy maradjon pontosan úgy, ahogy a forrásfotón van.
- Ez a szabály NEM csak kéz/eszköz-interakcióra vonatkozik, hanem MINDEN látható elemre (testtartás, termék, háttér, fény, kamera, idő) -- általános elv, nem kivétel.
- A modell 8 mp-es klipnél jellemzően csak az első ~6 mp-ig tartja pontosan a leírt fizikai logikát, utána elkezd elcsúszni/közelíteni -- számolj ezzel, és vágd le a klipet a még hiteles résznél.
- **Háttérzene alapból KI** egy komoly/professzionális kisvállalkozói promónál, hacsak a megrendelő explicit nem kér zenét -- egy rosszul illő stock-zene (pl. véletlen "krimi"-hangulat) önmagában lerontja a hitelességet.
- **TTS-hang nyelvi illeszkedés**: egy angol-akcentusú preset-hang (pl. ElevenLabs alap Arthur/Desmond/Helena/Grady) magyar szövegen önmagában "AI-jel" lehet még ha a kiejtés érthető is -- ha a megrendelő elutasítja az összes presetet, a következő lépés magyar anyanyelvű TTS-hang keresése (ElevenLabs voice library HU szűrő, vagy más motor HU támogatással) vagy valódi emberi felmondás, ne ugyanazon angol presetek közül válogass tovább.
- **Ár-referencia (2026-09-21-i állapot)**: fal.ai pay-as-you-go, nincs havidíj -- Kling 3.0 std 8mp ~$0.67-1, Seedance 2.0 Fast 720p 8mp ~$2.42, Seedance Std 720p ~$3.02. Higgsfield előfizetéses (Starter $19/270kr, Plus $59/1200kr) csak nagy volumennél (15+ videó/hó) éri meg jobban mint a fal.ai egyenkénti ár.

## Ellenőrzés
- A kész videó 9:16, feliratblokk a platform-UI biztonsági zónáján kívül, brand-tag olvasható világos ÉS sötét háttéren is.
- Minden tényhez van forrás-URL naplózva (hitelesítés).
- A hangsáv normalizálva, a fade valóban hallhatóan elhalkul a végén (nem "javítja vissza" a normalizálás).

## Megosztott csomag
- Scripts: ./scripts/add_comment_cta.py ("Ird kommentbe: SZO" zarokartya), ./scripts/remix_fc_audiofix.py
- Kell hozza: ffmpeg, PIL, Poppins font (svg-cartoon-ad/assets/fonts, OFL), sajat zene/SFX. A posztolas (FB/IG/YouTube API) a sajat fiokjaiddal megy, nincs benne.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
