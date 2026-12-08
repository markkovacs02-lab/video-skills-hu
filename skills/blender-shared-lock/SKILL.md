---
name: blender-shared-lock
description: Tobb agens (videok, karacsony, Daz, 2feet) osztozik az egy GPU-s gep Blenderen. Hasznald minden Blender-render inditasa elott, es ha agensek egymasra varnak vagy OOM jon.
---
# Kozos Blender-lock (egy gep, egy Blender)

## Mikor hasznald
- Barmely agens Blendert indit (headless render, import, still).
- Agens jelzi, hogy var a lockra, vagy a rendszer kevés memoria miatt leallitott folyamatot.

## Eljaras
1. Minden inditas: `flock ~/projects/blender.lock systemd-run --user --scope -p MemoryMax=10G -p OOMPolicy=continue <blender ...>`.
2. Egy epizod/jelenet teljes renderjehez EGYBEN foglald a lockot (ne snittenkent), utana engedd el, hogy a tobbi agens a ket epizod kozott fusson.
3. Prioritas (nexus dont): elo poszt csereje / Gazda altal vart munka > penzt hozo termek (pl. Mikulas) > organikus tartalom > kiserlet (Daz). Ha kell, kerd meg a masik agenst, hogy tartsa vissza a sorban allo jobjait X percig.
4. Inditas elott: `free -g` -> ha <6 GB elerheto, varj; nagy textura (Daz) 2K-ra, subdivision max 1.

## Buktatok
- A flock NEM sorrendtarto: elengedeskor barki megkaphatja; a prioritast uzenettel kell rendezni.
- A `pgrep -x blender` elozetes varakozo hurok + flock egyutt kieheztet (2026-11-11), csak flock legyen.
- `pkill -f "render_all.sh"` a Bash toolbol a sajat shellt is megoli (exit 144): pgrep -a -> kill <pid>.
- A mempalace transcript-banyaszata 6-8 GB: a HOOKOT ne korlatozd (MemoryHigh alatt a szinkron mentes a 60 s timeoutba fut, egy mentes sem fejezodik be, 2026-11-12). Csak a mine-gyerek kap korlatot: MEMPALACE_PYTHON=scripts/mempalace-mine-python.sh (Blender-lock alatt VAGY 10 GB-nal kevesebb szabad memorianal kihagy, MemoryMax=9G; az audio/TTS jobokat a Blender-lock nem fogja).

## Ellenorzes
- `pgrep -af "blender -b"` egyszerre max 1 Blender.

## Megosztott csomag
- Scripts: ./scripts/heavy-job-gate.sh + heavy-job-gate.py (RAM/lemez-kapu nehez munkak elott, flock + systemd-run scope)
- Kell hozza: systemd --user, flock. A heavy-job-gate a mi flottankra hangolt (kuszobok, ops-alert hivasok): olvasd at es igazitsd.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
