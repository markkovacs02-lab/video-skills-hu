# Print voiced regions (20 ms RMS windows) to find clean splice points.
import sys, wave, numpy as np
for f in sys.argv[1:]:
    with wave.open(f) as w:
        sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    win = int(sr * .01); e = np.array([np.sqrt((a[i:i+win]**2).mean()) for i in range(0, len(a)-win, win)])
    on = e > 0.01; regs = []; s = None
    for i, v in enumerate(on):
        if v and s is None: s = i
        if not v and s is not None:
            regs.append([s, i]); s = None
    if s is not None: regs.append([s, len(on)])
    merged = []
    for r in regs:
        if merged and r[0] - merged[-1][1] < 6: merged[-1][1] = r[1]
        else: merged.append(r)
    print(f, round(len(a)/sr, 2), [(round(r[0]*.01, 2), round(r[1]*.01, 2)) for r in merged])
