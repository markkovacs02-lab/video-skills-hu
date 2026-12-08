#!/usr/bin/env python3
"""Procedural cartoon SFX (original, no licence needed). Usage: sfxgen.py <outDir>
Writes 48 kHz mono WAVs: zap, crackle, psst, hum, faint, hiss, boing, thud, riser, braam, drone."""
import sys, os, wave, numpy as np
SR = 48000; rng = np.random.default_rng(7)
def save(name, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.9; x = (x * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())
def t(d): return np.arange(int(SR * d)) / SR
def env(n, a=0.005, r=0.2):
    e = np.ones(n); na, nr = int(SR * a), int(SR * r); e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr) ** 2; return e
def hp(x, k=0.95):  # one-pole high-pass
    y = np.zeros_like(x); p = 0.0; q = 0.0
    for i, v in enumerate(x): y[i] = k * (q + v - p); p = v; q = y[i]
    return y
def lp(x, k=0.2):
    y = np.zeros_like(x); s = 0.0
    for i, v in enumerate(x): s += k * (v - s); y[i] = s
    return y
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
# zap: sharp electric discharge = crackle bursts + 120 Hz buzz with falling pitch
d = .55; tt = t(d); n = len(tt)
bursts = (rng.random(n) < 0.02).astype(float); bursts = np.convolve(bursts, np.exp(-np.arange(300) / 40), "same")
crack = hp(rng.standard_normal(n), .97) * bursts
buzz = np.sign(np.sin(2 * np.pi * (140 - 80 * tt) * tt)) * 0.4 * np.exp(-tt * 6)
save("zap", (crack * 1.4 + buzz) * env(n, .001, .25))
# crackle: small sizzling (loose wire)
d = .4; n = len(t(d)); b = (rng.random(n) < 0.01).astype(float); b = np.convolve(b, np.exp(-np.arange(200) / 25), "same")
save("crackle", hp(rng.standard_normal(n), .98) * b * env(n, .001, .15))
# psst: can opening = click + filtered noise burst
d = .5; tt = t(d); n = len(tt); nz = hp(rng.standard_normal(n), .9) * np.exp(-tt * 9); clk = np.zeros(n); clk[:240] = np.hanning(240) * np.sin(2 * np.pi * 2400 * tt[:240])
save("psst", nz * .8 + clk * 1.5)
# hum: boiler/heater 50 Hz mains hum with harmonics + slow wobble (1.8 s)
d = 1.8; tt = t(d); n = len(tt); h = sum(np.sin(2 * np.pi * 50 * k * tt) / k for k in (1, 2, 3, 4, 6)) * (1 + .15 * np.sin(2 * np.pi * 3 * tt))
save("hum", h * env(n, .08, .3))
# faint: cartoon descending slide whistle
d = .9; tt = t(d); n = len(tt); f = 900 * np.exp(-tt * 1.8) + 120; ph = 2 * np.pi * np.cumsum(f) / SR
save("faint", (np.sin(ph) + .3 * np.sin(2 * ph)) * (1 + .3 * np.sin(2 * np.pi * 7 * tt)) * env(n, .02, .25))
# hiss: smoke/steam
d = 1.6; n = len(t(d)); save("hiss", lp(hp(rng.standard_normal(n), .97), .5) * env(n, .3, .6))
# boing: wake-up spring
d = .45; tt = t(d); n = len(tt); f = 220 + 160 * np.sin(2 * np.pi * 9 * tt) * np.exp(-tt * 5); ph = 2 * np.pi * np.cumsum(f) / SR
save("boing", np.sin(ph) * np.exp(-tt * 5) * env(n, .003, .1))
# thud: soft body impact
d = .35; tt = t(d); n = len(tt); f = 90 * np.exp(-tt * 8) + 40; ph = 2 * np.pi * np.cumsum(f) / SR
save("thud", (np.sin(ph) + lp(rng.standard_normal(n), .05) * 2) * np.exp(-tt * 12))
# riser: short tension riser before the CTA
d = .8; tt = t(d); n = len(tt); f = 200 + 900 * (tt / d) ** 2; ph = 2 * np.pi * np.cumsum(f) / SR
save("riser", (np.sin(ph) * .5 + hp(rng.standard_normal(n), .95) * .5 * (tt / d)) * (tt / d) ** 1.5 * env(n, .01, .05))
# braam: trailer brass hit = detuned low saws, lowpassed, slow swell + long decay
d = 2.6; tt = t(d); n = len(tt); x = sum(((tt * f) % 1.0 * 2 - 1) for f in (55, 55.4, 82.5, 110.3)) / 4
x = lp(x, .04) * np.minimum(1, tt / .25) * np.exp(-np.maximum(0, tt - .6) * 1.6); save("braam", x)
# drone: dark ambient bed (loopable 4 s)
d = 4.0; tt = t(d); n = len(tt); x = np.sin(2 * np.pi * 43 * tt) + .5 * np.sin(2 * np.pi * 64.7 * tt + np.sin(2 * np.pi * .3 * tt)) + .2 * lp(rng.standard_normal(n), .02)
save("drone", x * env(n, .5, .5))
print("ok", sorted(os.listdir(OUT)))
