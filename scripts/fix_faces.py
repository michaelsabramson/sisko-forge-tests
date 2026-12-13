"""Deck files written with "Front // Back" names for modal double-faced and adventure cards (Dec 8-13, 2026): Forge names
only split cards (and Rooms) by both halves; every other card goes by its front face, and a line Forge can't resolve is
silently dropped, so those cards were missing from games (and a modal double-faced commander left the deck with none).
Rewrites such lines to the front face in every .dck under the given folders. Usage: fix_faces.py <cardsfolder> <dir>..."""
import glob, re, sys
CF, dirs = sys.argv[1], sys.argv[2:]
split = set()
for f in glob.glob(f"{CF}/*/*.txt"):
    t = open(f, errors="replace").read()
    if re.search(r"^AlternateMode:Split", t, re.M):
        n = re.findall(r"^Name:(.+)$", t, re.M)
        if len(n) >= 2: split.add(f"{n[0].strip()} // {n[1].strip()}")
files = lines = 0
for d in dirs:
    for p in glob.glob(f"{d}/*.dck"):
        t = open(p).read(); out = []; ch = 0
        for l in t.split("\n"):
            m = re.match(r"(\d+) (.+? // .+?)(\|.*)?$", l)
            if m and m.group(2) not in split:
                l = f"{m.group(1)} {m.group(2).split(' // ')[0]}{m.group(3) or ''}"; ch += 1
            out.append(l)
        if ch:
            open(p, "w").write("\n".join(out)); files += 1; lines += ch
print(f"fix_faces: {lines} lines in {files} deck files rewritten to the front face ({len(split)} split cards kept whole)")
