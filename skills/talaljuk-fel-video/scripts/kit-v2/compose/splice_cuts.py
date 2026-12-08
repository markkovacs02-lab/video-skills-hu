"""Rebuild shots/NN.mp4 when only some cuts were re-rendered (frames/ of the other cuts were deleted to save disk).

usage: python3 splice_cuts.py <ep_root> <shot> [<shot> ...]

For every cut of the shot (order + frame counts parsed from SHOTS in src/ep*.py):
  - frames/NN/<key>_####.png present (fresh render)  -> used as is;
  - otherwise the cut's frame range is extracted from the OLD shots/NN.mp4 into frames/NN/<key>_####.png.
The old shot is kept as shots/NN.prev.mp4, then src/encode.py NN re-encodes the shot.
"""
import glob, os, re, shutil, subprocess, sys

root = os.path.abspath(sys.argv[1])
src = sorted(glob.glob(os.path.join(root, "src", "ep*.py")))[0]
text = open(src).read()
block = text[text.index("SHOTS = {"):]
block = block[:block.index("}\n") + 1] if "}\n" in block else block


def cuts_of(shot):
    m = re.search(r"\b%d: \[(.*?)\]" % shot, block, re.S)
    return [(k, int(n)) for k, n in re.findall(r"\(\"(\w)\", \w+, (\d+)\)", m.group(1))]


for s in sys.argv[2:]:
    shot = int(s); nn = f"{shot:02d}"
    fr = os.path.join(root, "frames", nn); os.makedirs(fr, exist_ok=True)
    old = os.path.join(root, "shots", f"{nn}.mp4")
    prev = os.path.join(root, "shots", f"{nn}.prev.mp4")
    if not os.path.exists(prev):
        shutil.copy2(old, prev)
    start = 0
    for key, n in cuts_of(shot):
        have = sorted(glob.glob(os.path.join(fr, f"{key}_*.png")))
        if len(have) == n:
            print(nn, key, "fresh", n)
        else:
            for p in have:
                os.remove(p)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", prev, "-vf",
                            f"select='between(n\\,{start}\\,{start + n - 1})'", "-vsync", "0", "-start_number", "1",
                            os.path.join(fr, f"{key}_%04d.png")], check=True)
            got = len(glob.glob(os.path.join(fr, f"{key}_*.png")))
            print(nn, key, "from prev", got, "/", n)
            assert got == n, (nn, key, got, n)
        start += n
    subprocess.run([sys.executable, os.path.join(root, "src", "encode.py"), nn], check=True)
