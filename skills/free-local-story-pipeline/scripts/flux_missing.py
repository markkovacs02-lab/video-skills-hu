#!/usr/bin/env python3
"""Print the panel ids of a flux_panels spec whose output PNG does not exist yet (one per line)."""
import json, os, sys
spec = json.load(open(sys.argv[1])); outdir = spec.get("outdir") or os.path.join(os.path.dirname(sys.argv[1]), "panels")
for p in spec.get("sheets", []) + spec["panels"]:
    if not os.path.exists(os.path.join(outdir, p["id"] + ".png")): print(p["id"])
