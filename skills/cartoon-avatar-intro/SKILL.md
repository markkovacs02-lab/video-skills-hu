---
name: cartoon-avatar-intro
description: Gazda rövid (3-5 mp) animált intrót kér valakiről rajzfilmfiguraként (pl. "vlogmas intro a barátnőmnek", "legyen róla egy animált karakter"). Fotóból cartoon karakter Higgsfield nano_banana_2-vel, kiválasztás gombokkal, Kling 3.0 animáció, saját jogtiszta csilingelő zene ffmpeg-gel.
---
# Animált cartoon-intró fotóból

## Mikor használd
- Személyes intró/avatar videó (vlog, születésnap, ünnep) egy ember fotója alapján.

## Eljárás
1. Fotók: privát mappába (projects/<nev>/ref, chmod 600). Kérj 1-2 jó, szemből készült képet. Ha Gazda stílusmintát küld, az is ref.
2. Költség előre: `higgsfield account status` + `higgsfield generate cost nano_banana_2 ...` (2 kredit/kép), Kling 3.0 std 5 mp hang nélkül 7,5 kredit. Gazdanak gombbal OK, és minden körben írd ki: elköltött / maradt.
3. Vázlatok: `higgsfield generate create nano_banana_2 --prompt ... --image ref/foto.jpg [--image ref/stilus.jpg] --aspect_ratio 9:16 --resolution 2k` (job id), `generate wait <id>`, letöltés, 720 px-es előnézet (PIL), MINDET Read-del megnézni, 2-3 változat egyszerre, gombok (1|2|3).
4. Módosítás egy választott képen: a választott képet első --image-ként add, "edit minimally, change nothing else" + a kért elem (szemüveg, köröm).
5. Animáció: `kling3_0 --start-image <kép> --aspect_ratio 9:16 --duration 5 --mode std --sound off`, prompt: egyszerű mozdulat (integet, kortyol), "keep face/text exactly". Kontaktlap ffmpeg-gel, nézd meg.
6. Zene: saját generált dallam (pl. Jingle Bells = közkincs) numpy szinusz + harang-burok, ffmpeg mux (`-c:v copy -c:a aac -shortest`). Mondd meg, hogy le lehet venni és trendi zenét tenni alá.

## Buktatók
- (12-03 Gazda) "Inkább cartoonos": a 3D/Pixar/anime vázlatok nem kellettek; kezdj eleve 2D cartoon + egy stílusmintával. Ha Gazda mintaképet küld, az a második ref, és a promptban: "exactly the style of the second reference".
- "De hasonlítson rá": a stílusmintás generálás általános babaarcot ad. A prompt sorolja fel az arc konkrét jegyeit (arcforma, szemöldök, orr, piercing oldala, hajválaszték), és adj 2 fotót refként.
- Védett figurát (Hello Kitty) ne generálj: "generic kitten face pattern, no logos".
- Ha Gazda két egymásnak ellentmondó kérést küld gyorsan (szemüveg igen, majd "csak köröm"), csináld meg mindkét változatot (2 kredit), és gombbal válasszon.
- A Telegram nagy képet (sendPhoto) elutasít: 2000 px fölött szeletelj vagy kicsinyíts.
- Ígért határidőt (pl. "reggelre vázlat") tarts be, vagy előre szólj: 12-03-án csúszott, Gazda rákérdezett.

- (12-03 TG 9596-9603) Egy 5 mp-es Kling-klip "nem komoly animáció" (Gazda: "rágja a levegőt", "23 tokenért semmi"). Ami bevált: 4-5 jelenet (kívülről ráközelítés, besétál, közeli gesztus, akció, záró kép a felirattal), Kling 4.0 image-to-video 1080p (18,75 kr/jelenet), szájra: "lips closed smile, no talking". Előbb állókép-storyboard (2 kr/kép) + ffmpeg vázlatvideó (zoompan, 0 kr), utána EGY jelenet mintának, csak OK után a többi. Vágás: jelenetenként 2,6-4,6 mp, ütemre; saját zene numpy-val (dallam + basszus + whoosh a vágásokon + csengő a feliratnál). Végső: 16 mp, kb. 137 kredit a próbákkal.
- ffmpeg drawtext dinamikus fontsize kifejezéssel segfault: fix méret + alpha/y animáció.
- Gazda a végeredményt a jelenetek tartalmában akarja irányítani (pl. "a végén a kutyáját simogassa"): a storyboard-lépésnél kérdezd meg, van-e háziállat / kedvenc tárgy / hely.

## Ellenőrzés
- Minden kiküldött kép és a videó kontaktlapja megnézve; kredit-összesítő Gazdanak; kanban kártya lezárva.

## Megosztott csomag
- Kell hozza: Higgsfield fiok + kredit (nano_banana_2, Kling 3.0), ffmpeg.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
