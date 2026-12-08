"""side-by-side crops of stills for review: qa_pair.py out.png a.png b.png [c.png]"""
import sys
from PIL import Image
ims = [Image.open(p).crop((40, 100, 1040, 1450)).resize((700, 945)) for p in sys.argv[2:]]
S = Image.new("RGB", (700 * len(ims), 945), "white")
for i, im in enumerate(ims): S.paste(im, (700 * i, 0))
S.save(sys.argv[1])
