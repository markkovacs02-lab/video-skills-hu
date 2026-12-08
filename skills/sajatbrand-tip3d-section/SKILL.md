---
name: sajatbrand-tip3d-section
description: SajatBrand "szakmai tipp" reel as a real 3D low-poly CROSS-SECTION rendered in Blender/Eevee (pilot: támfal, 2026-12-05). Use when a tip reel must be 3D instead of the flat 2D cairo drawings, reusing the shared tipreel captions, twist, OLDAL card and QA.
---
# SajatBrand tip reel in 3D section (Blender)

## Mikor használd
- nexus/Gazda asks for a tip reel in the 3D section style (projects/sajatbrand-social/tip3d/).

## Eljárás
1. Inputs: voice take in tipreel/el/, Whisper words in tipreel/compose/asr.json (add Whisper-medium with
   `~/.local/share/nexus-voice/venv/bin/python compose/asr_medium.py el/<take>` from tipreel/), script json like tip3d/tamfal.json.
2. `tip3d/rcore.py` imports the shared tipreel/render.py WITHOUT editing shared files (injects display text, registers VIDEOS['W3']).
   `python3 src/timing.py` -> tmp/timing.json (global word times).
3. `src/scene3d.py` (Blender 4.2 headless, Eevee Next): every state is a function of global t; section plane y=0; heightfield
   earth layers with front-face holes for pipes/shafts; pipes = tube_data + EXACT boolean cut (section_cut).
   Modes: `--stills t1,t2 --res 50 --tag X`, `--probe 3` (projection only: right 12 % / anchor check), `--range a b [--world W --prefix x]`.
   Always `flock ~/projects/blender.lock`, nohup + log, no systemd-run, one Blender at a time.
4. `src/compose3d.py --stills X` overlays labels+captions on stills; full build: tmp/build_v1.sh (compose -> kit-v2 CTA card
   CTA_SAFE=1 no music -> finalize -14 LUFS -> kontaktlap -> tipreel/compose/qa.py run from tip3d with tip3d/groups.json).
5. Camera: tune keys with tmp/camtune.py (same projection math); key objects < x 950 px; labels in SAFE (40,230,950,1235).

## Új reel (since terko, 12-05)
- `TIP3D_REEL=<reel>` selects the reel in rcore.py (tamfal default, frozen); `TIP3D_TAKE` overrides the voice file. The take needs its own key in compose/asr.json (+ asr_medium).
- Blender side: `src/b3d.py` holds the shared helpers (generated from scene3d.py by tmp/mk_b3d.py). A reel is `src/scene_<reel>.py` (`from b3d import *` ... `run(state, t_switch, t_end, reel, events)`), compositor `src/compose_<reel>.py`.
- Template plates, red rings and the KÉSZ badge are drawn with tipreel/tipkit.py on a `Canvas(clip=False)` over the 3D frame. Captions use the VID flags capstyle="box" and continuous=True.
- Drawing-space QA with the camera removed: `scene_<reel>.py -- --motion 1` writes tmp/motion_<reel>.json, which compose writes into meta draw_static (qa.py prints it). `src/motion_qa.py <reel>` shows it standalone.
- The terko first pass froze at the car park, slope-done, kerbs-done and end. Fixes: slower car roll, water drops down the slope, a kerb wave along y, an earlier screed, and a rain then snow test at the end.

## Buktatók
- Render speed ~1 s/frame alone, 4-5 s/frame when other agents run ffmpeg (CPU-bound Python + PNG save).
- grep in a pipeline buffers: count files in frames/ instead of trusting the log.
- Other agents edit tipreel/render.py during the day (12-05 12:20 cut-guard change moved beat t0 by 0.25 s): re-run timing.py right before the full render.
- Booleans only on closed manifold meshes (tube_data with annulus caps); open surfaces get front-face holes instead.
- Eevee: per-frame material values via a shared node group (gset), not ID props; remesh caches in a Python dict.
- Daily-log/API calls: localhost:3420 only (Safety Net blocks the tailnet URL).
- RC round 1 (12-05, C+) caught, keep avoiding:
  - every horizontal layer face of the heightfield earth shows through a front-face hole: no shafts in the section; keep pipe bores clear of layer boundaries.
  - a camera yaw swing makes a constant tilt look like it snaps back: keep yaw steady and draw a plumb line.
  - a Voronoi Color output gives a pastel "candy" texture: go through RGBToBW, then MapRange, then multiply.
  - a leader must point INTO the material and follow its fill level, starting at the voice onset.
  - the shared engine treats "1 m" as a short opener, so the caption lands late: fix_onsets() in compose3d with measured onsets.
  - finalize.py falls back to dynamic loudnorm when the needed gain hits the TP limit, which flattens the soft start. Pre-level main + CTA to about -14.2 LUFS with a limiter.
  - duck the SFX to 8 dB or more under the voice.
  - put the water-in-soil tint at alpha about 0.36 (opaque reads as a pond).
- Hillside / side-entrance scenes (h13 v4, 12-07): use two view modes with hard cuts, O = outdoor 3/4 view, S = section at y=0 that hides everything at y<0 (FRONTSET list). Split the near terrain mesh at the facade plane (y<0 and y>=0 objects) so S mode only hides the front part. The yard-cut floor must equal the real yard level (prof far value), otherwise a 6 cm step shows as a dark line across the grass. Spoil heap = heightfield solid_data, not a displaced ico (that reads as a boulder). An excavator leaving the site must not drive through wing walls or the camera; check the path against both.
- Caption-safe check: add chk_* anchors (door bottom, arch top/feet) and read their pixel y from qa/<reel>_anch_<TAG>.json; door/arch must stay < 1270 px of 1920 in every still. In section cameras, lower the target z (~0.6 m) to lift the floor line above the caption band.

## Ellenőrzés
- qa/<name>-qa.txt: -14 LUFS, freezes none, low-motion none, LATE captions none, lone words none, label overlap/clip none.
- Look at the contact sheet yourself: pipe at base-course level behind the wall, outlet visible, gravel+geotextile between backfill and wall.

## Megosztott csomag
- Scripts: ./scripts/tip3d/ (rcore.py, src/b3d.py + scene3d.py + compose3d.py + timing.py + motion_qa.py, pelda-reel: scene_terko.py/compose_terko.py, tmp/*.sh build-lancok)
- Kell hozza: Blender 4.2 (BLENDER env vagy blender a PATH-on), a szakmai-tipp-reel/scripts/tipreel mappa a tip3d MELLE masolva (rcore.py a ../tipreel/render.py-t importalja), a talaljuk-fel-video kit-v2 CTA-kartyaja, blender-shared-lock. Hangfelvetelek, frame-ek, qa/anch_*.json kimaradtak.
- A ~/ kezdetu utak placeholderek (pl. ~/video-assets/fonts, ~/video-assets/sfx, ~/video-assets/music): tedd oda a sajat fontjaidat/hangeffektjeidet/zenedet, vagy ird at az utat. JSON spec-ekben a ~ nem bomlik ki automatikusan, ott irj abszolut utat.
