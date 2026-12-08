#!/usr/bin/env python3
"""make_wan.py <clip_id> <prompt> [seed] -> writes wan_<clip_id>.json (Wan 2.2 TI2V-5B I2V, 480x832x49, uses input image ohboy_<clip_id>.png)"""
import json, sys
cid, prompt = sys.argv[1], sys.argv[2]; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 7
w = json.load(open("../strasbourg/wan_d03.json"))
w["prompt"]["4"]["inputs"]["text"] = prompt
w["prompt"]["5"]["inputs"]["text"] = "extra objects, hands, people, text, watermark, cartoon, morphing into a different object, flicker, blurry, low quality"
w["prompt"]["7"]["inputs"]["image"] = f"ohboy_{cid}.png"; w["prompt"]["9"]["inputs"]["seed"] = seed
w["prompt"]["12"]["inputs"]["filename_prefix"] = f"video/ohboy_{cid}"
json.dump(w, open(f"wan_{cid}.json", "w"), indent=1); print("wrote", f"wan_{cid}.json")
