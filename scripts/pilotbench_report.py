"""Summarise the pilot bench: per tested deck and engine, games, win %, seconds per game, Java errors; and the total
with a two-proportion z for the win rate difference (pilot - main)."""
import glob, re, math, collections
T = collections.defaultdict(lambda: [0, 0, 0, 0])   # (deck, arm) -> games, wins, ms, errors
RD = collections.defaultdict(list)   # arm -> game lengths in rounds (Dec 13, 2026: rule changes that shift how players attack also shift game length)
for f in glob.glob("res/**/*.log", recursive=True):
    arm, d = re.match(r"(main|pilot)_(.+)_\d+\.log", f.split("/")[-1]).groups()
    for l in open(f, errors="replace"):
        m = re.match(r"G\d+ winner=(\S+) turn=\d+ \(round ([\d.]+)\) (\d+)ms", l)
        if m: r = T[(d, arm)]; r[0] += 1; r[1] += m.group(1) == d; r[2] += int(m.group(3)); RD[arm].append(float(m.group(2)))
    e = f[:-4] + ".err"
    T[(d, arm)][3] += sum(1 for l in open(e, errors="replace") if "Exception" in l) if glob.glob(e) else 0
L = ["## Pilot bench: main engine vs pilot engine", "", "| Deck | Engine | Games | Win % | s per game | Errors |", "|---|---|---|---|---|---|"]
tot = {"main": [0, 0, 0, 0], "pilot": [0, 0, 0, 0]}
for (d, arm), r in sorted(T.items()):
    if r[0]:
        L.append(f"| {d} | {arm} | {r[0]} | {100 * r[1] / r[0]:.1f} | {r[2] / r[0] / 1000:.1f} | {r[3]} |")
        tot[arm] = [a + b for a, b in zip(tot[arm], r)]
a, b = tot["main"], tot["pilot"]
if a[0] and b[0]:
    p1, p2 = a[1] / a[0], b[1] / b[0]; p = (a[1] + b[1]) / (a[0] + b[0])
    z = (p2 - p1) / math.sqrt(p * (1 - p) * (1 / a[0] + 1 / b[0])) if 0 < p < 1 else 0
    L.append(f"| **all** | main | {a[0]} | {100 * p1:.1f} | {a[2] / a[0] / 1000:.1f} | {a[3]} |")
    L.append(f"| **all** | pilot | {b[0]} | {100 * p2:.1f} | {b[2] / b[0] / 1000:.1f} | {b[3]} |")
    L.append(f"\nWin rate difference (pilot - main): {100 * (p2 - p1):+.1f} points, z = {z:+.2f}. Speed: {100 * (b[2] / b[0] / (a[2] / a[0]) - 1):+.0f}% time per game.")
# per archetype (bench/archetypes.json): the same totals for each group of decks
try:
    import json as _j
    AR = {d: k for k, v in _j.load(open("bench/archetypes.json")).items() if not k.startswith("_") for d in v}
except Exception:
    AR = {}
if AR:
    G = collections.defaultdict(lambda: {"main": [0, 0, 0, 0], "pilot": [0, 0, 0, 0]})
    for (d, arm), r in T.items():
        if d in AR: G[AR[d]][arm] = [x + y for x, y in zip(G[AR[d]][arm], r)]
    L += ["", "### By archetype", "", "| Archetype | Games (main / pilot) | Win % main | Win % pilot | Difference | z |", "|---|---|---|---|---|---|"]
    for k, g in sorted(G.items()):
        a, b = g["main"], g["pilot"]
        if not (a[0] and b[0]): continue
        p1, p2 = a[1] / a[0], b[1] / b[0]; p = (a[1] + b[1]) / (a[0] + b[0])
        z = (p2 - p1) / math.sqrt(p * (1 - p) * (1 / a[0] + 1 / b[0])) if 0 < p < 1 else 0
        L.append(f"| {k} | {a[0]} / {b[0]} | {100 * p1:.1f} | {100 * p2:.1f} | {100 * (p2 - p1):+.1f} | {z:+.2f} |")
if RD.get("main") and RD.get("pilot"):
    L.append(f"\nGame length: main {sum(RD['main']) / len(RD['main']):.2f} rounds, pilot {sum(RD['pilot']) / len(RD['pilot']):.2f} rounds.")
txt = "\n".join(L); print(txt)
import os
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
