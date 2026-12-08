# Procedural soft piano + pad bed (self-generated, royalty-free). Usage: music.py out.wav seconds
import sys, numpy as np, wave
sr = 44100; dur = float(sys.argv[2]); n = int(sr * dur)
out = np.zeros(n + sr * 4)
def note(f, t0, length, amp):
    t = np.arange(int(sr * length)) / sr
    env = np.exp(-t * 1.6) * (1 - np.exp(-t * 200))
    s = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * k * 0.6) for k, a in [(1, 1), (2, .45), (3, .18), (4, .08)])
    i = int(t0 * sr); out[i:i + len(t)] += amp * env * s
def pad(fs, t0, length, amp):
    t = np.arange(int(sr * length)) / sr
    env = np.minimum(1, t / 1.5) * np.minimum(1, (length - t) / 1.5)
    s = sum(np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2.003 * t) for f in fs)
    i = int(t0 * sr); out[i:i + len(t)] += amp * env * s
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
# Am - F - C - G, 4 s per chord
prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
arp = [0, 1, 2, 1, 2, 1, 0, 2]
bar = 4.0; t = 0.0; c = 0
rng = np.random.default_rng(7)
while t < dur:
    ch = prog[c % 4]
    pad([mid(m - 12) for m in ch], t, bar + 1.5, 0.018)
    note(mid(ch[0] - 24), t, 3.5, 0.10)
    for k, idx in enumerate(arp):
        note(mid(ch[idx] + 12), t + k * bar / 8, 2.5, 0.05 + 0.015 * rng.random())
    if c % 2 == 1:
        note(mid(ch[2] + 24), t + 2.0, 3, 0.03)
    t += bar; c += 1
out = out[:n]
fade = int(sr * 2.5); out[-fade:] *= np.linspace(1, 0, fade); out[:int(sr*.5)] *= np.linspace(0, 1, int(sr*.5))
out = out / np.abs(out).max() * 0.6
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype(np.int16).tobytes())
