# Generate missing scene images with z_image (max 3 concurrent), recovering finished jobs from history.
import json, os, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
SUFFIX = ", photorealistic, no text, no letters, no signs, no logos, no watermark"
prompts = [l.rstrip("\n").split("\t") for l in open(sys.argv[1] if len(sys.argv) > 1 else "prompts.tsv") if l.strip()]
hist = json.loads(subprocess.run(["higgsfield", "generate", "list", "--image", "--size", "40", "--json"], capture_output=True, text=True).stdout or "[]")
done = {}
for j in hist if isinstance(hist, list) else []:
    p = (j.get("params") or {}).get("prompt", "")
    if j.get("status") == "completed" and j.get("result_url"):
        done.setdefault(p, j["result_url"])
def fetch(sid, url):
    urllib.request.urlretrieve(url, f"img/{sid}.png"); print("ok", sid, flush=True)
def run(item):
    sid, p = item
    if os.path.exists(f"img/{sid}.png"):
        return
    full = p + SUFFIX
    if full in done:
        return fetch(sid, done[full])
    for attempt in range(6):
        r = subprocess.run(["higgsfield", "generate", "create", "z_image", "--prompt", full, "--aspect_ratio", "9:16", "--wait", "--json"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return fetch(sid, json.loads(r.stdout)[0]["result_url"])
        if "rate_limit" in r.stderr + r.stdout:
            time.sleep(15); continue
        print("FAIL", sid, r.stderr[:300], flush=True); return
with ThreadPoolExecutor(3) as ex:
    list(ex.map(run, prompts))
