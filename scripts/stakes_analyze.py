#!/usr/bin/env python3
"""Answer-bar calibration (Dec 28, 2026; user: "use data first to pick a starting point or curve before testing").

Reads experiment logs run with -Dsisko.stakes.trace=true -Dsisko.turnMark=true. Every seat runs production (Stakes at
every seat), so every STAKES line is a real decision moment: a seat holding a counter (an opponent spell on the stack)
or single-target removal (its best target), with the win-share gain the AI computed. For each kind:
  - how big the offers are, by round;
  - the value of HOLDING one answer at each round: V(r) = E[max(best offer in round r, c(r) * V(r+1))], where c(r) is
    the chance the game goes on to round r+1. The optimal bar in round r is c(r) * V(r+1): use the answer on an offer
    worth more than what keeping it is expected to bring later. (One answer in hand; offers within a round reduced to
    the best one; hindsight-free: expectations over all games.)
Usage: stakes_analyze.py DIR (searched for *.log)"""
import collections, glob, os, re, statistics as st, sys

files = sorted(glob.glob(os.path.join(sys.argv[1], "**", "*.log"), recursive=True))
RX = re.compile(r"^STAKES (\S+) (counter|removal best) (.*?) gain=(-?[0-9.]+)(?: bar=[0-9.]+)?(?: (free|paid))?")
KINDS = ("counter", "counter-free", "counter-paid", "removal", "removal-free", "removal-paid")
offers = {k: collections.defaultdict(list) for k in KINDS}   # round -> best gain per seat-round
lengths = []
holding = {k: collections.Counter() for k in KINDS}   # round -> seats that had shown an answer of that kind by then
nfiles = 0
for f in files:
    rnd = 0.0; seen = {}; got = False
    for l in open(f, errors="ignore"):
        if l.startswith("TM\t"):
            rnd = float(l.split("\t")[2]); got = True; continue
        m = RX.match(l)
        if m:
            kind = "counter" if m.group(2) == "counter" else "removal"
            for kk in ([kind] + ([kind + "-" + m.group(5)] if m.group(5) else [])):
                k = (kk, m.group(1), int(rnd))
                seen[k] = max(seen.get(k, -1), 100 * float(m.group(4)))
            continue
        g = re.match(r"^G\d+ winner=\S+ turn=\d+ \(round ([0-9.]+)\)", l)
        if g:
            lengths.append(float(g.group(1)))
            for (kind, p, r), v in seen.items(): offers[kind][max(1, r)].append(v)
            first = {}
            for (kind, p, r) in seen: first[(kind, p)] = min(first.get((kind, p), 99), max(1, r))
            for (kind, p), r0 in first.items():
                for r in range(r0, int(float(g.group(1))) + 1): holding[kind][r] += 1
            seen = {}; rnd = 0.0
    nfiles += got
print(f"{len(files)} logs ({nfiles} with turn marks), {len(lengths)} games; game length (rounds) median {st.median(lengths) if lengths else 0:.1f}")
if not lengths: sys.exit()
R = int(max(lengths)) + 1
reach = [sum(1 for x in lengths if x >= r) / len(lengths) for r in range(R + 2)]
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else 0
for kind in KINDS:
    O = offers[kind]
    if not O: continue
    tot = sum(len(v) for v in O.values())
    print(f"\n== {kind}: {tot} seat-rounds with an offer (best offer per seat and round, points of win share)")
    print("round  offers  median  p75  p90  >=2  >=5")
    for r in range(1, R + 1):
        v = O.get(r, [])
        if len(v) < 5: continue
        print(f"{r:5d} {len(v):7d} {q(v,.5):7.1f} {q(v,.75):4.1f} {q(v,.9):4.1f} {100*sum(x>=2 for x in v)/len(v):3.0f}% {100*sum(x>=5 for x in v)/len(v):3.0f}%")
    # holding value, from the last round back. P(an offer in round r | holding) = seat-rounds with an offer / seat-rounds
    # holding (a seat counts as holding from its first offer of that kind to the end of the game: an upper bound, since
    # some cast or lose the answer, so P(offer) is understated a little and the bars come out slightly low)
    games = len(lengths); V = [0.0] * (R + 3)
    for r in range(R, 0, -1):
        c = reach[r + 1] / reach[r] if reach[r] > 0 else 0
        cont = c * V[r + 1]
        v = O.get(r, [])
        holders = max(1.0, holding[kind][r])   # seats that had shown an answer of this kind by round r (still in the game)
        p_offer = min(1.0, len(v) / holders)
        e_max = (sum(max(x, cont) for x in v) / len(v)) if v else cont
        V[r] = p_offer * e_max + (1 - p_offer) * cont
    print("optimal bar by round (what keeping one answer is worth from the next offer on):")
    print("  " + "  ".join(f"r{r}:{(reach[r+1]/reach[r] if reach[r] else 0)*V[r+1]:.1f}" for r in range(1, min(R, 14) + 1)))

# ---- free answer usage by arm (Dec 29, 2026; user: free counters should be used ~100%) ----
# Experiment logs are out/<arm>_<deck>_<p>.log and the tested deck plays under its deck name, so its own STAKES lines can
# be picked out. Per game: did it have a free answer with a target ("free" offer), and did it cast one free?
use = collections.defaultdict(lambda: [0, 0, 0])   # arm -> [games with a free offer, of those with a free cast, free casts]
for f in files:
    b = os.path.basename(f)[:-4].split("_")
    if len(b) < 3: continue
    arm, deck = b[0], "_".join(b[1:-1])
    offer = cast = 0
    for l in open(f, errors="ignore"):
        if l.startswith("STAKES " + deck + " ") and " free" in l:
            offer = 1
            if "-> " in l: cast += 1
        elif re.match(r"^G\d+ winner=", l):
            if offer:
                u = use[arm]; u[0] += 1; u[1] += 1 if cast else 0; u[2] += cast
            offer = cast = 0
if use:
    print("\n== free answers (tested deck): games with a free answer and a target -> share where one was cast free")
    for arm in sorted(use):
        g, c, n = use[arm]
        print(f"  {arm:5s} {g:5d} games  cast in {100 * c / max(1, g):3.0f}%  ({n / max(1, g):.2f} free casts per such game)")
