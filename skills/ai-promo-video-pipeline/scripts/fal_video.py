#!/usr/bin/env python3
"""fal.ai video generation helper (queue API) for the video-ajanlat-termek pipeline.

Usage:
  fal_video.py submit  --model bytedance/seedance-2.0/fast/image-to-video --prompt "..." --image-url URL \
                       [--duration 10] [--resolution 720p] [--aspect 9:16] [--no-audio] [--seed N] [--out clips/c01.mp4]
  fal_video.py status  --model MODEL --request-id ID
  fal_video.py fetch   --model MODEL --request-id ID --out FILE
  fal_video.py cost    --model MODEL --duration 10 --resolution 720p      (offline estimate, no API call)
  --dry-run prints the request without sending anything.

Key: env FAL_KEY, else store/fal-ai-key.txt (chmod 600, placed by nexus). Never printed, never logged.
Every submit/fetch appends a line to store/video-ajanlat-termek/fal-log.jsonl (model, request_id, cost estimate, output file).
Only stdlib (urllib) so it runs anywhere.
"""
import argparse, json, os, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = os.path.join(ROOT, "store", "fal-ai-key.txt")
LOG = os.path.join(ROOT, "store", "video-ajanlat-termek", "fal-log.jsonl")
QUEUE = "https://queue.fal.run"
# USD per second, from fal.ai model pages 2026-09-21 (verify before relying on them)
PRICE = {
    "bytedance/seedance-2.0/fast/image-to-video": {"480p": 0.19, "720p": 0.2419},
    "bytedance/seedance-2.0/image-to-video": {"480p": 0.136, "720p": 0.302, "1080p": 0.68},
    "bytedance/seedance-2.0/mini/reference-to-video": {"480p": 0.0721, "720p": 0.1547},
    "fal-ai/kling-video/v3/standard/image-to-video": {"720p": 0.084, "1080p": 0.084},  # audio off; 0.126 with audio
}

def key():
    k = os.environ.get("FAL_KEY")
    if not k and os.path.exists(KEY_FILE):
        k = open(KEY_FILE).read().strip()
    if not k:
        sys.exit("no FAL_KEY (env) and no store/fal-ai-key.txt -- ask nexus to place the key")
    return k

def api(method, url, body=None):
    req = urllib.request.Request(url, method=method, headers={"Authorization": "Key " + key(), "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} {url}: {e.read().decode()[:500]}")

def log(rec):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    rec["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    open(LOG, "a").write(json.dumps(rec, ensure_ascii=False) + "\n")

def base(model):
    # queue status/result URLs use only owner/app (first two path segments), not the sub-path
    return "/".join(model.split("/")[:2])

def estimate(model, duration, resolution):
    p = PRICE.get(model, {}).get(resolution)
    return round(p * duration, 3) if p else None

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("submit"); s.add_argument("--model", required=True); s.add_argument("--prompt", required=True)
    s.add_argument("--image-url"); s.add_argument("--end-image-url"); s.add_argument("--duration", type=int, default=10)
    s.add_argument("--resolution", default="720p"); s.add_argument("--aspect", default="9:16"); s.add_argument("--no-audio", action="store_true")
    s.add_argument("--seed", type=int); s.add_argument("--out"); s.add_argument("--wait", action="store_true"); s.add_argument("--dry-run", action="store_true")
    st = sub.add_parser("status"); st.add_argument("--model", required=True); st.add_argument("--request-id", required=True)
    f = sub.add_parser("fetch"); f.add_argument("--model", required=True); f.add_argument("--request-id", required=True); f.add_argument("--out", required=True)
    r = sub.add_parser("raw"); r.add_argument("--model", required=True); r.add_argument("--json", required=True); r.add_argument("--out"); r.add_argument("--wait", action="store_true"); r.add_argument("--usd", type=float, default=None)
    c = sub.add_parser("cost"); c.add_argument("--model", required=True); c.add_argument("--duration", type=int, default=10); c.add_argument("--resolution", default="720p")
    a = ap.parse_args()

    if a.cmd == "cost":
        print(json.dumps({"model": a.model, "duration": a.duration, "resolution": a.resolution, "usd": estimate(a.model, a.duration, a.resolution)})); return
    if a.cmd == "raw":
        body = json.loads(a.json)
        r = api("POST", f"{QUEUE}/{a.model}", body)
        rid = r["request_id"]; log({"event": "submit", "model": a.model, "request_id": rid, "usd_estimate": a.usd, "status_url": r.get("status_url"), "response_url": r.get("response_url"), "body": body})
        print(json.dumps({"request_id": rid, "usd_estimate": a.usd}))
        if not a.wait: return
        while True:
            time.sleep(8)
            stt = api("GET", r.get("status_url") or f"{QUEUE}/{base(a.model)}/requests/{rid}/status")
            print("status:", stt.get("status"), stt.get("queue_position", ""), file=sys.stderr)
            if stt.get("status") == "COMPLETED": break
            if stt.get("status") not in ("IN_QUEUE", "IN_PROGRESS"): sys.exit(f"failed: {stt}")
        a.request_id = rid; a.cmd = "fetch"
        if not a.out: a.out = f"{rid}.mp4"
    if a.cmd == "submit":
        body = {"prompt": a.prompt, "duration": a.duration, "resolution": a.resolution, "aspect_ratio": a.aspect, "generate_audio": not a.no_audio}
        if a.image_url: body["image_url"] = a.image_url
        if a.end_image_url: body["end_image_url"] = a.end_image_url
        if a.seed is not None: body["seed"] = a.seed
        if a.model.startswith("fal-ai/kling-video/"):
            # Kling v3 schema: start_image_url, duration as string, no resolution/aspect_ratio/seed
            body = {"prompt": a.prompt, "start_image_url": a.image_url, "duration": str(a.duration), "generate_audio": not a.no_audio,
                    "negative_prompt": "blur, distort, low quality, time-lapse, fast motion, extra limbs, warped hands", "cfg_scale": 0.5}
            if a.end_image_url: body["end_image_url"] = a.end_image_url
        est = estimate(a.model, a.duration, a.resolution)
        if a.dry_run:
            print(json.dumps({"POST": f"{QUEUE}/{a.model}", "body": body, "usd_estimate": est}, indent=1, ensure_ascii=False)); return
        r = api("POST", f"{QUEUE}/{a.model}", body)
        rid = r["request_id"]; log({"event": "submit", "model": a.model, "request_id": rid, "usd_estimate": est, "status_url": r.get("status_url"), "response_url": r.get("response_url"), "body": body})
        print(json.dumps({"request_id": rid, "usd_estimate": est}))
        if not a.wait: return
        while True:
            time.sleep(8)
            stt = api("GET", r.get("status_url") or f"{QUEUE}/{base(a.model)}/requests/{rid}/status")
            print("status:", stt.get("status"), stt.get("queue_position", ""), file=sys.stderr)
            if stt.get("status") == "COMPLETED": break
            if stt.get("status") not in ("IN_QUEUE", "IN_PROGRESS"): sys.exit(f"failed: {stt}")
        a.request_id = rid; a.cmd = "fetch"
        if not a.out: a.out = f"{rid}.mp4"
    if a.cmd == "status":
        print(json.dumps(api("GET", f"{QUEUE}/{base(a.model)}/requests/{a.request_id}/status?logs=1"), indent=1)); return
    if a.cmd == "fetch":
        res = api("GET", f"{QUEUE}/{base(a.model)}/requests/{a.request_id}")
        url = res["video"]["url"]
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        urllib.request.urlretrieve(url, a.out)
        log({"event": "fetch", "model": a.model, "request_id": a.request_id, "out": a.out, "seed": res.get("seed"), "url": url})
        print(json.dumps({"out": a.out, "seed": res.get("seed"), "file_size": res["video"].get("file_size")}))

if __name__ == "__main__":
    main()
