"""Dump beat + word timings (global seconds, same timeline as the final reel) for the Blender scene -> tmp/timing.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rcore
R = rcore.R
out = dict(end=R.END, tc0=R.TC0, fps=R.FPS, trans=R.TRANS, beats=[])
for b in R.BEATS:
    out["beats"].append(dict(key=b["key"], t0=b["t0"], t1=b["t1"], words=[dict(w=R.disp(w["w"]), s=w["s"], e=w["e"]) for w in b["ws"]]))
json.dump(out, open(os.path.join(rcore.HERE, "tmp", "timing.json" if rcore.REEL == "tamfal" else f"timing_{rcore.REEL}.json"), "w"), ensure_ascii=False, indent=1)
print("ok", round(R.END, 2))
