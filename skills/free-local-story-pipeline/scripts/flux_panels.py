#!/usr/bin/env python3
"""Queue episode panels on the local ComfyUI (Flux.1-schnell GGUF) and copy results.
Usage: python3 flux_panels.py ep02/panels.json [p01 p05 ...]
Sequential: one job at a time (6 GB VRAM). ~4-5 min per 768x1344 image on GTX 1660."""
import json, sys, time, urllib.request, shutil, os, glob
API = "http://127.0.0.1:8188"
spec = json.load(open(sys.argv[1])); outdir = spec.get("outdir") or os.path.join(os.path.dirname(sys.argv[1]), "panels")
only = set(sys.argv[2:])
def wf(prompt, seed, prefix):
    return {"prompt": {
     "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "flux1-schnell-Q4_K_S.gguf"}},
     "2": {"class_type": "DualCLIPLoaderGGUF", "inputs": {"clip_name1": "clip_l.safetensors", "clip_name2": "t5-v1_1-xxl-encoder-Q5_K_M.gguf", "type": "flux"}},
     "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
     "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": ""}},
     "5": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
     "6": {"class_type": "EmptySD3LatentImage", "inputs": {"width": spec.get("width", 768), "height": spec.get("height", 1344), "batch_size": 1}},
     "7": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["3", 0], "negative": ["4", 0], "latent_image": ["6", 0],
            "seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
     "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["5", 0]}},
     "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": prefix}}}}
def post(p):
    r = urllib.request.urlopen(urllib.request.Request(API + "/prompt", json.dumps(p).encode(), {"Content-Type": "application/json"}))
    return json.load(r)["prompt_id"]
def wait(pid):
    while True:
        h = json.load(urllib.request.urlopen(API + f"/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]; 
            if st.get("status_str") == "error": raise SystemExit("ERROR " + json.dumps(st)[:500])
            return h[pid]["outputs"]
        time.sleep(5)
os.makedirs(outdir, exist_ok=True)
os.makedirs(os.path.join(os.path.dirname(sys.argv[1]), "cast"), exist_ok=True)
for i, p in enumerate(spec.get("sheets", []) + spec["panels"]):
    if only and p["id"] not in only: continue
    text = p["prompt"].format(**spec["cast"]) + ". " + spec["style"]
    t = time.time(); pid = post(wf(text, p.get("seed", 1000 + i), "story/" + p["id"]))
    outs = wait(pid)
    for node in outs.values():
        for im in node.get("images", []):
            src = os.path.expanduser(f"{os.path.expanduser('~')}/ComfyUI/output/{im['subfolder']}/{im['filename']}")
            shutil.copy(src, os.path.join(outdir if not p["id"].startswith("cast_") else os.path.join(os.path.dirname(sys.argv[1]), "cast"), p["id"] + ".png"))
    print(f"{p['id']} done {time.time()-t:.0f}s", flush=True)
