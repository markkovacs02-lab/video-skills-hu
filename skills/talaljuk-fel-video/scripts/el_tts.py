# ElevenLabs via Higgsfield text2speech_v2: one mp3 per paragraph, max 2 parallel (429 above). Usage: el_tts.py VOICE_ID TAG key=text ...
import sys, json, subprocess, urllib.request, os, concurrent.futures as cf
VOICE, TAG = sys.argv[1], sys.argv[2]; items = [a.split("=", 1) for a in sys.argv[3:]]
def job(kt):
    k, t = kt; out = f"el/{k}_{TAG}.mp3"
    if os.path.exists(out): return f"{out} skip"
    r = subprocess.run(["higgsfield", "generate", "create", "text2speech_v2", "--prompt", t, "--variant", "elevenlabs", "--voice_id", VOICE,
                        "--voice_type", "preset", "--wait", "--json"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    open(out.replace(".mp3", ".json"), "w").write(r.stdout + r.stderr)
    try:
        d = json.loads(r.stdout); d = d[0] if isinstance(d, list) else d
        urllib.request.urlretrieve(d["result_url"], out); return f"{out} OK"
    except Exception as e: return f"{out} FAIL {e} {r.stderr[-200:]}"
with cf.ThreadPoolExecutor(2) as ex:
    for res in ex.map(job, items): print(res, flush=True)
