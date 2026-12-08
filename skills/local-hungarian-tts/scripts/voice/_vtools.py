#!/usr/bin/env python3
"""Voice tools for the agent fleet (STT + TTS), local + free.

Subcommands:
  transcribe <file_id> <state_dir>
      Download a Telegram voice file by file_id using the bot token in
      <state_dir>/.env, transcribe it (Hungarian, faster-whisper small),
      print the transcript to stdout.

  speak <voice_onnx> <state_dir> <chat_id> <text...>
      Synthesize <text> with the given Piper voice model, convert to
      ogg/opus, and send it as a Telegram voice message via the bot token
      in <state_dir>/.env. Prints "ok=<bool> id=<message_id>".

  canary <voice_onnx> <expected_text...>
      Local-only self-test, no Telegram/network involved: synthesize
      <expected_text> with Piper, transcribe the resulting audio straight
      back with faster-whisper, and compare. Prints a one-line JSON result
      {"passed": bool, "expected": str, "transcript": str, "ratio": float}
      and exits 0 on pass / 1 on fail. Temp wav is always deleted -- never
      touches the live Telegram-facing stt.sh/tts.sh state or sends anything.

The bot token is read from the caller's OWN state dir at call time, never
hardcoded -- so each agent speaks/listens on its own bot.
"""
import os
import re
import sys
import json
import socket
import subprocess
import tempfile
import urllib.request
import urllib.parse

# api.telegram.org publishes an AAAA record that is not routable from every host, and
# Python's urllib has no happy-eyeballs fallback: each fresh connection stalls on the
# IPv6 attempt before dropping to IPv4. MEASURED 2026-07-27 on the Marveen box: getFile
# took 25.1s with IPv6 allowed vs 0.0s IPv4-only, and a full transcribe ran 2m43s of
# which only 5.5s was CPU. That silently blew the dashboard's 60s STT timeout, so
# /api/voice/directive returned transcript=null and voice messages reached the agent
# untranscribed -- a failure with no error anywhere, just a missing transcript.
# PREFER IPv4, do not EXCLUDE IPv6: an AF_INET-only override would turn a working
# IPv6-only host into a dead one (ENETUNREACH -> transcript=null), which is the same
# silent failure this patch exists to remove, just relocated. Ordering keeps the whole
# measured benefit -- the stalling AAAA attempt no longer comes first -- while a host
# with no IPv4 route still resolves and connects. The caller's own `family` argument is
# passed through untouched, so an explicit AF_INET6 lookup still gets what it asked for.
_orig_getaddrinfo = socket.getaddrinfo


def _getaddrinfo_ipv4_first(host, port, family=0, *args, **kwargs):
    results = _orig_getaddrinfo(host, port, family, *args, **kwargs)
    # Stable sort: AF_INET entries move to the front, every other family keeps the
    # relative order the resolver returned.
    return sorted(results, key=lambda entry: 0 if entry[0] == socket.AF_INET else 1)


socket.getaddrinfo = _getaddrinfo_ipv4_first
# urlretrieve() takes no timeout kwarg -- bound it here so a stalled download can never
# hang unbounded again.
socket.setdefaulttimeout(60)

# Resolved relative to this file so PREFIX-based installs work correctly.
VENV_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "venv", "bin", "python")

# GPU STT models to try in order, most capable first. Each entry is
# (device, model_size, compute_type). "cuda" entries are skipped outright if
# no CUDA device is visible; a CUDA entry that raises at load/transcribe time
# (OOM, driver mismatch, missing cuDNN) falls through to the next one, so a
# 6GB card degrades to a smaller model instead of failing the whole request.
# The final entry is CPU-only and always works -- the pre-GPU fallback this
# file shipped with originally.
_STT_CASCADE = [
    ("cuda", "large-v3", "int8_float16"),
    ("cuda", "medium", "int8_float16"),
    ("cpu", "small", "int8"),
]

# ctranslate2 (faster-whisper's backend) dlopen's libcublas/libcudnn at
# model-load time using the process's LD_LIBRARY_PATH -- but ld.so only reads
# that variable ONCE, at process startup. Mutating os.environ after the
# interpreter is already running does not reach it (measured: model load
# still raised "Library libcublas.so.12 is not found" with os.environ set
# mid-process). The caller (dashboard's routes/voice.ts) spawns this script
# directly with a plain env, so the fix has to live here: re-exec ourselves
# once, with LD_LIBRARY_PATH pointing at the pip-installed nvidia-cublas-cu12
# / nvidia-cudnn-cu12 wheel dirs in this same venv, before ld.so has locked in
# its search path.
def _reexec_with_cuda_libs():
    if os.environ.get("_NEXUS_VOICE_CUDA_LIBS_SET"):
        return
    site_packages = os.path.join(os.path.dirname(VENV_PY), "..", "lib")
    try:
        base = next(
            os.path.join(site_packages, d, "site-packages", "nvidia")
            for d in os.listdir(site_packages)
            if os.path.isdir(os.path.join(site_packages, d, "site-packages", "nvidia"))
        )
    except (StopIteration, FileNotFoundError):
        return
    libs = [os.path.join(base, pkg, "lib") for pkg in ("cublas", "cudnn")]
    libs = [p for p in libs if os.path.isdir(p)]
    if not libs:
        return
    existing = os.environ.get("LD_LIBRARY_PATH", "")
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = ":".join(libs + ([existing] if existing else []))
    env["_NEXUS_VOICE_CUDA_LIBS_SET"] = "1"
    os.execve(sys.executable, [sys.executable] + sys.argv, env)


def _token(state_dir):
    env = open(os.path.join(state_dir, ".env")).read()
    m = re.search(r"^TELEGRAM_BOT_TOKEN=(.+)$", env, re.M)
    if not m:
        sys.exit("no TELEGRAM_BOT_TOKEN in " + state_dir)
    return m.group(1).strip().strip('"').strip("'")


def _cascade():
    """The model cascade to try, with an env-driven override.

    NEXUS_STT_MODEL (+ optional NEXUS_STT_DEVICE / NEXUS_STT_COMPUTE) pins a
    single model ahead of the defaults, so a model swap or a VRAM experiment
    does not need an edit here -- see scripts/transcribe.sh --model. The CPU
    entry stays appended as a safety net, so a bad pin degrades instead of
    failing outright.
    """
    model = os.environ.get("NEXUS_STT_MODEL")
    if not model:
        return _STT_CASCADE
    device = os.environ.get("NEXUS_STT_DEVICE", "cuda")
    compute = os.environ.get(
        "NEXUS_STT_COMPUTE", "int8_float16" if device == "cuda" else "int8")
    pinned = (device, model, compute)
    return [pinned] + [c for c in _STT_CASCADE if c[0] == "cpu" and c != pinned]


def _to_wav(path):
    """Decode any input into 16 kHz mono PCM, the shape the decoder wants.

    Telegram sends voice messages as .oga/opus and video_notes as .mp4;
    faster-whisper can usually read those itself through its bundled av
    bindings, but doing it here explicitly means odd sample rates, stereo
    clips and exotic containers all arrive normalized instead of depending
    on the decoder's goodwill. Returns (path_to_transcribe, tmp_to_delete);
    tmp is None when the original file is used, which is also the fallback
    if ffmpeg is missing or fails -- a conversion problem must not cost us
    the transcript.
    """
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path,
             "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", out],
            check=True, stdin=subprocess.DEVNULL)
        return out, out
    except (OSError, subprocess.CalledProcessError) as e:
        print("[stt] ffmpeg decode failed (%s); feeding the original file" % e,
              file=sys.stderr)
        try:
            os.unlink(out)
        except OSError:
            pass
        return path, None


def _whisper(path):
    from faster_whisper import WhisperModel
    path, tmp_wav = _to_wav(path)
    try:
        _whisper_run(WhisperModel, path)
    finally:
        if tmp_wav:
            try:
                os.unlink(tmp_wav)
            except OSError:
                pass


def _whisper_run(WhisperModel, path):
    last_err = None
    for device, model_size, compute_type in _cascade():
        try:
            m = WhisperModel(model_size, device=device, compute_type=compute_type)
            # vad_filter drops silence/near-silence before it reaches the decoder.
            # Without it, short or quiet clips (video_note round videos especially --
            # mic far from mouth, heavy opus compression) made the model hallucinate
            # fixed phrases it saw in training captions, e.g. "Feliratok az Amara.org
            # kozossegetol" -- a known faster-whisper artifact on silent input, not a
            # real transcription. condition_on_previous_text=False stops one bad
            # segment from dragging the rest of the transcript into a repeat-loop.
            segs, _ = m.transcribe(
                path, language="hu", beam_size=5,
                vad_filter=True, vad_parameters=dict(min_silence_duration_ms=500),
                condition_on_previous_text=False,
            )
            text = " ".join(s.text.strip() for s in segs).strip()
            print(f"[stt] {device}/{model_size}/{compute_type}", file=sys.stderr)
            print(text)
            return
        except Exception as e:  # CUDA OOM, missing driver/cuDNN, etc.
            last_err = e
            print(f"[stt] {device}/{model_size}/{compute_type} failed: {e}", file=sys.stderr)
    sys.exit(f"all STT models failed, last error: {last_err}")


def transcribe(file_id, state_dir):
    # Accept an already-downloaded local file as well as a Telegram file_id: the channel
    # plugin's download_attachment tool hands back a PATH, and feeding that to getFile as
    # a file_id fails with HTTP 400 (hit live 2026-07-27).
    if os.path.isfile(file_id):
        _whisper(file_id)
        return
    token = _token(state_dir)
    d = json.load(urllib.request.urlopen(
        f"https://api.telegram.org/bot{token}/getFile?file_id={urllib.parse.quote(file_id)}",
        timeout=20))
    fp = d["result"]["file_path"]
    fd, out = tempfile.mkstemp(suffix=".ogg")
    os.close(fd)
    try:
        urllib.request.urlretrieve(f"https://api.telegram.org/file/bot{token}/{fp}", out)
        _whisper(out)
    finally:
        try:
            os.unlink(out)
        except OSError:
            pass


def speak(voice_onnx, state_dir, chat_id, text):
    token = _token(state_dir)
    fd_wav, wav = tempfile.mkstemp(suffix=".wav")
    os.close(fd_wav)
    fd_ogg, ogg = tempfile.mkstemp(suffix=".ogg")
    os.close(fd_ogg)
    try:
        subprocess.run([VENV_PY, "-m", "piper", "-m", voice_onnx, "-f", wav],
                       input=text.encode(), check=True)
        # Optional voice style: deeper + slower (e.g. a melancholic android tone).
        # asetrate lowers pitch AND slows playback; aresample restores the container
        # rate (so the lower pitch sticks). Distribution-safe default = 1.0 (off,
        # natural Piper voice); set VOICE_PITCH in the host env (e.g. dashboard
        # plist) to style a specific deployment. TODO: per-agent voice-style config.
        pitch = os.environ.get("VOICE_PITCH", "1.0")
        af = []
        if pitch and pitch != "1.0":
            af = ["-af", "asetrate=22050*%s,aresample=22050" % pitch]
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", wav, *af, "-c:a", "libopus", "-b:a", "32k", ogg], check=True)
        b = "----fleetvoice"
        fd = open(ogg, "rb").read()
        body = (("--" + b + "\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n" + str(chat_id) + "\r\n").encode()
                + ("--" + b + "\r\nContent-Disposition: form-data; name=\"voice\"; filename=\"v.ogg\"\r\nContent-Type: audio/ogg\r\n\r\n").encode()
                + fd + b"\r\n" + ("--" + b + "--\r\n").encode())
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendVoice", data=body)
        req.add_header("Content-Type", "multipart/form-data; boundary=" + b)
        r = json.load(urllib.request.urlopen(req, timeout=30))
        print("ok=%s id=%s" % (r.get("ok"), (r.get("result") or {}).get("message_id")))
    finally:
        for p in (wav, ogg):
            try:
                os.unlink(p)
            except OSError:
                pass


def _normalize(s):
    s = s.lower()
    s = re.sub(r"[^\w\sáéíóöőúüű]", "", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def canary(voice_onnx, expected_text):
    fd_wav, wav = tempfile.mkstemp(suffix=".wav")
    os.close(fd_wav)
    try:
        subprocess.run([VENV_PY, "-m", "piper", "-m", voice_onnx, "-f", wav],
                       input=expected_text.encode(), check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        from faster_whisper import WhisperModel
        m = WhisperModel("small", device="cpu", compute_type="int8")
        segs, _ = m.transcribe(wav, language="hu", beam_size=5)
        transcript = " ".join(s.text.strip() for s in segs).strip()
        exp_words = _normalize(expected_text).split()
        got_words = set(_normalize(transcript).split())
        common = sum(1 for w in exp_words if w in got_words)
        ratio = common / max(1, len(exp_words))
        passed = ratio >= 0.8
        print(json.dumps({"passed": passed, "expected": expected_text,
                           "transcript": transcript, "ratio": round(ratio, 2)}))
        sys.exit(0 if passed else 1)
    finally:
        try:
            os.unlink(wav)
        except OSError:
            pass


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "transcribe":
        _reexec_with_cuda_libs()
        transcribe(sys.argv[2], sys.argv[3])
    elif cmd == "speak":
        speak(sys.argv[2], sys.argv[3], sys.argv[4], " ".join(sys.argv[5:]))
    elif cmd == "canary":
        canary(sys.argv[2], " ".join(sys.argv[3:]))
    else:
        sys.exit("usage: _vtools.py transcribe <file_id> <state_dir> | speak <voice_onnx> <state_dir> <chat_id> <text...> | canary <voice_onnx> <expected_text...>")
