"""Summarise scripts/clockbench.sh: per clock, each tested deck's win rate and game time, and lookahead work by turn."""
import math, os, re
DECKS = os.environ["DECKS"].split()
NAMES = {"T": "time-based (today)", "D": "deterministic, flat cost", "S": "deterministic, board-size costs"}
L = ["## Lookahead clock bench", ""]
if os.path.exists("out/sizes.txt"): L.append(open("out/sizes.txt").read().strip()); L.append("")
L += ["| Clock | Deck | Games | Win % | 95% range | s per game |", "|---|---|---|---|---|---|"]
tot = {}
for ph in ("T", "D", "S"):
    G = W = MS = 0
    for p, d in enumerate(DECKS):
        f = f"out/{ph}_{p}.log"
        if not os.path.exists(f): continue
        g = w = ms = 0
        for l in open(f, errors="replace"):
            m = re.match(r"G\d+ winner=(\S+) turn=\d+ \(round [\d.]+\) (\d+)ms", l)
            if m: g += 1; ms += int(m.group(2)); w += m.group(1) == d
        if g:
            r = w / g; ci = 196 * math.sqrt(r * (1 - r) / g)
            L.append(f"| {NAMES[ph]} | {d} | {g} | {100 * r:.1f} | ±{ci:.1f} | {ms / g / 1000:.1f} |")
        G += g; W += w; MS += ms
    if G:
        r = W / G; tot[ph] = (G, W, MS)
        L.append(f"| **{NAMES[ph]}** | **all** | **{G}** | **{100 * r:.1f}** | **±{196 * math.sqrt(r * (1 - r) / G):.1f}** | **{MS / G / 1000:.1f}** |")
L += ["", "Lookahead work per decision, by turn:", "", "| Clock | Turns | Decisions | Rollouts per decision | ms per decision |", "|---|---|---|---|---|"]
for ph in ("T", "D", "S"):
    S = [[0, 0, 0] for _ in range(4)]
    for p in range(4):
        f = f"out/{ph}_{p}.err"
        if not os.path.exists(f): continue
        for l in open(f, errors="replace"):
            if l.startswith("MCSTAT "):
                v = l.split(); b = int(v[1])
                for i in range(3): S[b][i] += int(v[2 + i])
    for b, lab in enumerate(("1-3", "4-6", "7-9", "10+")):
        n, r, ns = S[b]
        if n: L.append(f"| {NAMES[ph]} | {lab} | {n:,} | {r / n:.2f} | {ns / n / 1e6:.0f} |")
txt = "\n".join(L); print(txt); open("out/clockbench.md", "w").write(txt + "\n")
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
