"""Summarise the pilot bench: per tested deck and engine, games, win %, seconds per game, Java errors; and the total
with a two-proportion z for the win rate difference (pilot - main)."""
import glob, re, math, collections
T = collections.defaultdict(lambda: [0, 0, 0, 0])   # (deck, arm) -> games, wins, ms, errors
RD = collections.defaultdict(list)   # arm -> game lengths in rounds (Dec 13, 2026: rule changes that shift how players attack also shift game length)
PG = {}   # (arm, deck, process) -> {game number: won}: both arms play the same pods game by game (same seeds)
for f in glob.glob("res/**/*.log", recursive=True):
    arm, d, proc = re.match(r"(main|pilot)_(.+)_(\d+)\.log", f.split("/")[-1]).groups()
    for l in open(f, errors="replace"):
        m = re.match(r"G(\d+) winner=(\S+) turn=\d+ \(round ([\d.]+)\) (\d+)ms", l)
        if m:
            r = T[(d, arm)]; r[0] += 1; r[1] += m.group(2) == d; r[2] += int(m.group(4)); RD[arm].append(float(m.group(3)))
            PG.setdefault((arm, d, proc), {})[int(m.group(1))] = m.group(2) == d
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


# paired: only the games both arms finished (same deck, process and game number = same pod and seed). The slower arm
# finishes fewer games, so the unpaired totals compare different sets of games; this compares the same ones.
_pw = [0, 0, 0, 0]   # games, main wins, pilot wins, pilot-only minus main-only
_ad = {}
for (arm, d, proc), gm in PG.items():
    if arm != "main" or ("pilot", d, proc) not in PG: continue
    gp = PG[("pilot", d, proc)]
    for g in gm.keys() & gp.keys():
        _pw[0] += 1; _pw[1] += gm[g]; _pw[2] += gp[g]
        a = _ad.setdefault(d, [0, 0, 0]); a[0] += 1; a[1] += gm[g]; a[2] += gp[g]
        if gm[g] != gp[g]: _pw[3] += 1
if _pw[0]:
    _n = _pw[0]; _diff = _pw[2] - _pw[1]
    _z = _diff / math.sqrt(_pw[3]) if _pw[3] else 0.0   # McNemar: only the games the arms split count
    _pt = f"\n### Paired (same games in both arms)\n\n{_n} games: main {100*_pw[1]/_n:.1f}%, pilot {100*_pw[2]/_n:.1f}%, difference {100*_diff/_n:+.1f} (z {_z:+.2f}; {_pw[3]} games won by one arm only)"
    try:
        import json as _jj
        _AR = {dd: k for k, v in _jj.load(open("bench/archetypes.json")).items() if not k.startswith("_") for dd in v}
        _agg = {}
        for d, a in _ad.items():
            k = _AR.get(d)
            if k: b = _agg.setdefault(k, [0, 0, 0]); b[0] += a[0]; b[1] += a[1]; b[2] += a[2]
        if _agg:
            _pt += "\n\n| Archetype | Paired games | Win % main | Win % pilot | Difference |\n|---|---|---|---|---|\n"
            _pt += "\n".join(f"| {k} | {v[0]} | {100*v[1]/v[0]:.1f} | {100*v[2]/v[0]:.1f} | {100*(v[2]-v[1])/v[0]:+.1f} |" for k, v in sorted(_agg.items()))
    except Exception:
        pass
    print(_pt)
    if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(_pt + "\n")

# lookahead per decision type (-Dsisko.mcDecisionLog=true): the last cumulative MCDEC block of every log, per arm
import glob as _g, re as _re
_dec = {}
for _f in _g.glob("res/**/*.log", recursive=True):
    _arm = _f.split("/")[-1].split("_")[0]
    _last = {}
    for _l in open(_f, errors="replace"):
        if _l.startswith("MCDEC "):
            _p = _l.split()
            if len(_p) >= 6: _last[_p[1]] = [int(x) for x in _p[2:7]] + [0] * (5 - len(_p[2:7]))
    for _t, _v in _last.items():
        _a = _dec.setdefault((_arm, _t), [0] * 5)
        for _i in range(5): _a[_i] += _v[_i]
if _dec:
    print("\n### Lookahead by decision type\n")
    print("| Engine | Decision | Count | Close calls | Searched again | Choice changed | ms per decision |")
    print("|---|---|---|---|---|---|---|")
    for (_arm, _t), _v in sorted(_dec.items()):
        print(f"| {_arm} | {_t} | {_v[0]} | {100*_v[4]/max(1,_v[0]):.0f}% | {_v[1]} | {_v[2]} | {_v[3]/max(1,_v[0]):.0f} |")
