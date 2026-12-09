"""Database runs (record_all): copy the runner's logs keeping only the lines the tally reads, and report what took the
space. Build runs (1,300-deck random pods) left ~300 MB of compressed logs per runner, more than the tally job's disk
holds for a whole run (2026-12-09). Usage: trimlogs.py SRC DST  (SRC is the live out/ dir; it is only read)."""
import os, re, shutil, sys
from collections import Counter
SRC, DST = sys.argv[1], sys.argv[2]
KEEP = re.compile(r"^(RSEED |POD |G\d|USE\t|USEP\t|TOP |SEEN\t|SEENP\t|HAND\t|HANDP\t|PLACE |FORCE |EARLY |SLOW |OFF |STRAT |PACTEXIT|DETCAL|MCSTAT)")
size_in = size_out = 0; by = Counter(); kinds = Counter()
for root, _, files in os.walk(SRC):
    rel = os.path.relpath(root, SRC); os.makedirs(os.path.join(DST, rel), exist_ok=True)
    for f in files:
        s, d = os.path.join(root, f), os.path.join(DST, rel, f)
        try: n = os.path.getsize(s)
        except OSError: continue
        size_in += n; kinds[os.path.splitext(f)[1] or f] += n
        if re.match(r"arm\d+_\d+\.(log|err)$", f):
            keep_tail = f.endswith(".err"); tail = []
            with open(s, errors="replace") as fi, open(d, "w") as fo:
                for l in fi:
                    m = re.match(r"^(\S{1,12})", l); by[re.sub(r"\d+", "#", m.group(1)) if m else "(blank)"] += len(l)
                    if KEEP.match(l): fo.write(l)
                    elif keep_tail:
                        tail.append(l); tail = tail[-200:]
                if keep_tail: fo.writelines(tail)   # an error file keeps its last 200 lines for diagnosis
        else:
            shutil.copy2(s, d)
        size_out += os.path.getsize(d)
print(f"trimlogs: {size_in / 1e6:.0f} MB -> {size_out / 1e6:.0f} MB; by file type: " +
      ", ".join(f"{k} {v / 1e6:.0f} MB" for k, v in kinds.most_common(5)))
print("trimlogs: largest line kinds: " + ", ".join(f"{k} {v / 1e6:.0f} MB" for k, v in by.most_common(10)))
