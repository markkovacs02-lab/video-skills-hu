"""Local synthesized SFX for kit-v2 episodes (no downloads): car_arrive (V8 rumble decelerating + soft brake), car_door (thunk).
python3 sfx_kit.py -> kit-v2/compose/sfx/*.wav (48 kHz mono 16-bit). Copy into the episode compose/sfx/."""
import os, wave
import numpy as np
SR = 48000; rng = np.random.default_rng(7)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx")


def save(name, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.89
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())


def lp(x, a):
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)


d = 3.0; t = np.arange(int(d * SR)) / SR
rpm = 2400 * np.exp(-t / 1.1) + 750                                     # decelerating V8
f = rpm / 60 * 4                                                         # 8 cyl / 2
ph = 2 * np.pi * np.cumsum(f) / SR
eng = np.tanh(2.5 * np.sin(ph)) + 0.5 * np.sin(0.5 * ph) + 0.3 * np.sin(2 * ph)
eng = lp(eng, 0.08) * (0.4 + 0.6 * np.exp(-t / 1.6))
tyre = lp(rng.standard_normal(len(t)), 0.05) * 0.35 * np.clip(1.6 - t, 0, 1)
brake = np.sin(2 * np.pi * 2900 * t) * 0.05 * ((t > 1.6) & (t < 2.05)) * np.sin(np.pi * np.clip((t - 1.6) / 0.45, 0, 1))
fade = np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.5)
save("car_arrive", (eng * 0.8 + tyre + brake) * fade)
t = np.arange(int(0.5 * SR)) / SR
thunk = np.sin(2 * np.pi * (70 * t)) * np.exp(-t * 22) + lp(rng.standard_normal(len(t)), 0.3) * np.exp(-t * 45) * 0.6
save("car_door", thunk)
print("ok")
# tune: tinny autoplay-website jingle (square wave, 2.4 s)
notes = [523, 659, 784, 1047, 784, 659, 523, 659, 784, 659]
seg = []
for i, fr in enumerate(notes):
    t = np.arange(int(0.24 * SR)) / SR
    seg.append(np.sign(np.sin(2 * np.pi * fr * t)) * 0.5 * np.exp(-t * 6) + 0.3 * np.sin(2 * np.pi * fr / 2 * t) * np.exp(-t * 4))
save("tune", np.concatenate(seg))
print("tune ok")
