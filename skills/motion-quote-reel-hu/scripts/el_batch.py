# Usage: el_batch.py script.json outdir  -> one ElevenLabs (via Higgsfield CLI) mp3 per sentence, Arthur voice
import sys, json, subprocess, time, os, urllib.request
spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
VOICE = "30fc8796-ceb6-4a66-b3a7-4a145ef7f346"  # Arthur
for i, s in enumerate(spec["sentences"]):
    dst = f"{out}/s{i:02d}.mp3"
    if os.path.exists(dst): continue
    for attempt in range(4):
        r = subprocess.run(["higgsfield", "generate", "create", "text2speech_v2", "--prompt", s["say"], "--variant", "elevenlabs",
                            "--voice-id", VOICE, "--voice-type", "preset", "--wait", "--json"], capture_output=True, text=True)
        try:
            j = json.loads(r.stdout)[0]; assert j["status"] == "completed"
            urllib.request.urlretrieve(j["result_url"], dst); print("ok", i, flush=True); break
        except Exception as e:
            print("retry", i, attempt, r.stderr[-200:], flush=True); time.sleep(8)
    time.sleep(5)
