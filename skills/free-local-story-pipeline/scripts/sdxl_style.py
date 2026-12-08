#!/usr/bin/env python3
"""SDXL style transfer that keeps structure + face: xinsir ControlNet-Union (canny edges) + IP-Adapter plus-face, local ComfyUI.
Spec: {"photo": "<file in ~/ComfyUI/input>", "edges": "<file in input>", "outdir", "width", "height", "negative",
       "panels": [{"id","prompt","seed","cn": 0.6, "ip": 0.6, "steps": 25, "cfg": 6, "denoise": 1.0}]}
Usage: sdxl_style.py spec.json [ids...]"""
import json, sys, time, urllib.request, shutil, os
API = "http://127.0.0.1:8188"
spec = json.load(open(sys.argv[1])); only = set(sys.argv[2:]); outdir = spec["outdir"]; os.makedirs(outdir, exist_ok=True)
def wf(p):
    g = {
     "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
     "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": p["prompt"]}},
     "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": p.get("negative", spec.get("negative", ""))}},
     "4": {"class_type": "LoadImage", "inputs": {"image": spec["photo"]}},
     "5": {"class_type": "LoadImage", "inputs": {"image": spec["edges"]}},
     "6": {"class_type": "ControlNetLoader", "inputs": {"control_net_name": "xinsir_controlnet_union_sdxl_promax.safetensors"}},
     "7": {"class_type": "SetUnionControlNetType", "inputs": {"control_net": ["6", 0], "type": p.get("cn_type", "canny/lineart/anime_lineart/mlsd")}},
     "8": {"class_type": "ControlNetApplyAdvanced", "inputs": {"positive": ["2", 0], "negative": ["3", 0], "control_net": ["7", 0], "image": ["5", 0],
            "strength": p.get("cn", 0.6), "start_percent": 0.0, "end_percent": p.get("cn_end", 0.8), "vae": ["1", 2]}},
     "9": {"class_type": "IPAdapterUnifiedLoader", "inputs": {"model": ["1", 0], "preset": "PLUS FACE (portraits)"}},
     "10": {"class_type": "IPAdapter", "inputs": {"model": ["9", 0], "ipadapter": ["9", 1], "image": ["4", 0], "weight": p.get("ip", 0.6),
             "start_at": 0.0, "end_at": 1.0, "weight_type": "standard"}},
     "12": {"class_type": "VAEDecode", "inputs": {"samples": ["13", 0], "vae": ["1", 2]}},
     "14": {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": "sdxl/" + p["id"]}},
    }
    if p.get("denoise", 1.0) < 1.0:
        g["15"] = {"class_type": "ImageScale", "inputs": {"image": ["4", 0], "upscale_method": "lanczos", "width": spec["width"], "height": spec["height"], "crop": "center"}}
        g["11"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["15", 0], "vae": ["1", 2]}}
    else:
        g["11"] = {"class_type": "EmptyLatentImage", "inputs": {"width": spec["width"], "height": spec["height"], "batch_size": 1}}
    g["13"] = {"class_type": "KSampler", "inputs": {"model": ["10", 0], "positive": ["8", 0], "negative": ["8", 1], "latent_image": ["11", 0],
               "seed": p.get("seed", 1), "steps": p.get("steps", 25), "cfg": p.get("cfg", 6.0), "sampler_name": "dpmpp_2m", "scheduler": "karras", "denoise": p.get("denoise", 1.0)}}
    return {"prompt": g}
def post(w):
    r = urllib.request.urlopen(urllib.request.Request(API + "/prompt", json.dumps(w).encode(), {"Content-Type": "application/json"})); return json.load(r)["prompt_id"]
def wait(pid):
    while True:
        h = json.load(urllib.request.urlopen(API + f"/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]
            if st.get("status_str") == "error": raise SystemExit("ERROR " + json.dumps(st)[:800])
            return h[pid]["outputs"]
        time.sleep(5)
for p in spec["panels"]:
    if only and p["id"] not in only: continue
    t = time.time()
    try: outs = wait(post(wf(p)))
    except urllib.error.HTTPError as e: raise SystemExit("HTTP " + str(e.code) + " " + e.read().decode()[:800])
    for node in outs.values():
        for im in node.get("images", []):
            shutil.copy(os.path.expanduser(f"{os.path.expanduser('~')}/ComfyUI/output/{im['subfolder']}/{im['filename']}"), os.path.join(outdir, p["id"] + ".png"))
    print(f"{p['id']} done {time.time()-t:.0f}s cn={p.get('cn')} ip={p.get('ip')} denoise={p.get('denoise',1.0)}", flush=True)
