#!/usr/bin/env python3
"""Flux.1-schnell img2img on the local ComfyUI: one reference image, several style prompts.
Spec JSON: {"image": "<file in ~/ComfyUI/input>", "outdir": ..., "width":1024, "height":1024,
            "panels": [{"id","prompt","seed","denoise"}]}   Usage: flux_img2img.py spec.json [ids...]"""
import json, sys, time, urllib.request, shutil, os
API = "http://127.0.0.1:8188"
spec = json.load(open(sys.argv[1])); only = set(sys.argv[2:]); outdir = spec["outdir"]; os.makedirs(outdir, exist_ok=True)
def wf(p):
    return {"prompt": {
     "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "flux1-schnell-Q4_K_S.gguf"}},
     "2": {"class_type": "DualCLIPLoaderGGUF", "inputs": {"clip_name1": "clip_l.safetensors", "clip_name2": "t5-v1_1-xxl-encoder-Q5_K_M.gguf", "type": "flux"}},
     "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": p["prompt"]}},
     "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": ""}},
     "5": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
     "10": {"class_type": "LoadImage", "inputs": {"image": p.get("image", spec["image"])}},
     "11": {"class_type": "ImageScale", "inputs": {"image": ["10", 0], "upscale_method": "lanczos", "width": spec.get("width", 1024), "height": spec.get("height", 1024), "crop": "center"}},
     "12": {"class_type": "VAEEncode", "inputs": {"pixels": ["11", 0], "vae": ["5", 0]}},
     "7": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["3", 0], "negative": ["4", 0], "latent_image": ["12", 0],
            "seed": p.get("seed", 7), "steps": p.get("steps", 4), "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": p.get("denoise", 0.75)}},
     "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["5", 0]}},
     "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "i2i/" + p["id"]}}}}
def post(w):
    r = urllib.request.urlopen(urllib.request.Request(API + "/prompt", json.dumps(w).encode(), {"Content-Type": "application/json"})); return json.load(r)["prompt_id"]
def wait(pid):
    while True:
        h = json.load(urllib.request.urlopen(API + f"/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]
            if st.get("status_str") == "error": raise SystemExit("ERROR " + json.dumps(st)[:500])
            return h[pid]["outputs"]
        time.sleep(5)
for p in spec["panels"]:
    if only and p["id"] not in only: continue
    t = time.time(); outs = wait(post(wf(p)))
    for node in outs.values():
        for im in node.get("images", []):
            shutil.copy(os.path.expanduser(f"{os.path.expanduser('~')}/ComfyUI/output/{im['subfolder']}/{im['filename']}"), os.path.join(outdir, p["id"] + ".png"))
    print(f"{p['id']} done {time.time()-t:.0f}s denoise={p.get('denoise')}", flush=True)
