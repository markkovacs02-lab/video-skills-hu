"""drawing-space QA for a tip3d reel with the camera removed (tmp/motion_<reel>.json from `scene_*.py -- --motion`):
freezes > 0.7 s (nothing in the scene changes at all) and low-motion stretches > 1.0 s (< 2 mm total object movement per frame,
no appear/disappear, no layer rebuild, no rain/snow). Plate/ring overlay animation is reported separately (it is not scene motion)."""
import json, sys
reel = sys.argv[1]; m = json.load(open(f"tmp/motion_{reel}.json"))
def runs(pred, minlen):
    out, r0 = [], None
    for i, row in enumerate(m + [[m[-1][0] + 1 / 30, 9, 9, 9, 1]]):
        if pred(row): r0 = row[0] if r0 is None else r0
        else:
            if r0 is not None and row[0] - r0 > minlen: out.append((round(r0, 2), round(row[0] - r0, 2)))
            r0 = None
    return out
frz = runs(lambda r: r[1] < 1e-6 and r[2] == 0 and r[3] == 0 and r[4] == 0, 0.7)
low = runs(lambda r: r[1] < 0.002 and r[2] == 0 and r[3] == 0 and r[4] == 0, 1.0)
print(f"scene (camera removed) freezes > 0.7 s: {frz or 'none'}")
print(f"scene (camera removed) low-motion > 1.0 s: {low or 'none'}")
