"""Experiment report (EXPERIMENTS.md): the design in words, then per variant the paired difference from the baseline
with a 95% interval and a verdict, cost, archetype and deck rows, game length, errors, lookahead decisions.
    python3 scripts/experiment_report.py experiments/<id>.json res/   -> report.md, result.json (and the step summary)"""
import collections, glob, json, math, os, re, sys, time

spec = json.load(open(sys.argv[1])); RES = sys.argv[2] if len(sys.argv) > 2 else "res"
sets = json.load(open("bench/sets.json"))
arms = [{"name": "base", **spec["baseline"]}] + [{"name": f"v{i + 1}", **v} for i, v in enumerate(spec["variants"])]
AR = {d: k for k, v in json.load(open("bench/archetypes.json")).items() if not k.startswith("_") for d in v}

G = {}                                            # (arm, deck, process) -> {game: (won, ms, rounds)}
HEALTH = {}; ERR = collections.Counter(); ERRKIND = collections.defaultdict(collections.Counter); DEC = collections.defaultdict(lambda: [0] * 5); FIELD = set()
for f in glob.glob(f"{RES}/**/*.log", recursive=True):
    m = re.match(r"(base|v\d)_(.+)_(\d+)\.log$", os.path.basename(f))
    if not m: continue
    arm, d, p = m.groups(); g = G.setdefault((arm, d, p), {}); last = {}
    for l in open(f, errors="replace"):
        x = re.match(r"G(\d+) winner=(\S+) turn=\d+ \(round ([\d.]+)\) (\d+)ms", l)
        if x: g[int(x.group(1))] = (x.group(2) == d.split("@")[0], int(x.group(4)), float(x.group(3)))   # <deck>@<k>: the k-th runner of that deck
        elif l.startswith("FLATMC-STATS "):
            kv = dict(x.split("=", 1) for x in l.split()[1:] if "=" in x)
            HEALTH[(arm, d, p)] = [int(kv.get(k, 0)) for k in ("decisions", "byRollouts", "rollouts", "failures")]   # cumulative: keep the last
        elif l.startswith("MCDEC "):
            q = l.split(); last[q[1]] = [int(v) for v in q[2:7]] + [0] * (7 - len(q))
    for t, v in last.items():
        for i in range(5): DEC[(arm, t)][i] += v[i]
    e = f[:-4] + ".err"
    if os.path.exists(e):
        for l in open(e, errors="replace"):
            if "Exception" in l: ERR[arm] += 1; ERRKIND[arm][re.sub(r"\d+", "#", l.strip())[:160]] += 1
for f in glob.glob(f"{RES}/**/field_*.txt", recursive=True):
    FIELD.add(open(f).read().strip())

def paired(arm, keep=lambda d: True):
    """per-game d = variant won - baseline won over the games both finished; and the ms of both"""
    ds, mv, mb, rv, rb, n_deck = [], 0, 0, 0.0, 0.0, set()
    for (a, d, p), g in G.items():
        if a != arm or not keep(d) or ("base", d, p) not in G: continue
        b = G[("base", d, p)]
        for k in g.keys() & b.keys():
            ds.append(int(g[k][0]) - int(b[k][0])); mv += g[k][1]; mb += b[k][1]; rv += g[k][2]; rb += b[k][2]; n_deck.add(d)
    n = len(ds)
    if not n: return None
    mean = sum(ds) / n; var = sum((x - mean) ** 2 for x in ds) / max(1, n - 1); se = math.sqrt(var / n) if n > 1 else 0
    wb = sum(1 for (a, d, p), g in G.items() if a == arm and keep(d) and ("base", d, p) in G for k in g.keys() & G[("base", d, p)].keys() if G[("base", d, p)][k][0])
    return {"games": n, "decks": len(n_deck), "base_pct": 100 * wb / n, "var_pct": 100 * (wb / n + mean), "diff": 100 * mean,
            "lo": 100 * (mean - 1.96 * se), "hi": 100 * (mean + 1.96 * se), "z": mean / se if se else 0.0,
            "cost": mv / mb if mb else 0.0, "s_base": mb / n / 1000, "s_var": mv / n / 1000, "rounds_base": rb / n, "rounds_var": rv / n}

def verdict(r):
    return "better" if r["lo"] > 0 else "worse" if r["hi"] < 0 else "no clear difference"

decks_desc = (f"the '{spec['decks']}' set ({sets[spec['decks']]['about']})" if isinstance(spec["decks"], str) else f"{len(spec['decks'])} listed decks")
L = [f"# Experiment {spec['id']}", "", f"**Question:** {spec['question']}", "",
     "**Measured:** the win rate of each tested deck in 4-player pods, piloted by "
     + " versus ".join(f"*{a['label']}*" for a in arms)
     + f". Opponents: 3 per game from the prior database pool (120 per runner, the same for every arm), Default AI, no lookahead,"
       f" identical in every arm. Tested decks: {decks_desc}, one runner each, {spec.get('minutes', 60)} minutes."
       " Every arm plays the same games (same seeds, pods, seats and shuffles); each variant is compared with the baseline only on"
       " the games both finished. Difference = variant − baseline in points, 95% interval; verdict *better/worse* only when the"
       " whole interval is on one side of 0.", ""]
if FIELD: L.append("Field check: " + "; ".join(sorted(FIELD)) + "\n")
L += ["| Arm | Engine (branch) | Flags |", "|---|---|---|"] + [f"| {a['label']} | {a['ref']} | `{a.get('flags', '') or '-'}` |" for a in arms] + [""]
L += ["## Result", "", "| Variant vs baseline | Paired games | Baseline win % | Variant win % | Difference (95% interval) | z | Verdict | Time per game |",
      "|---|---|---|---|---|---|---|---|"]
result = {"id": spec["id"], "question": spec["question"], "date": time.strftime("%Y-%m-%d"), "run": os.environ.get("GITHUB_RUN_ID", ""),
          "design": "EXPERIMENTS.md v1 (database field, paired)", "baseline": arms[0], "variants": []}
for a in arms[1:]:
    r = paired(a["name"])
    if not r:
        L.append(f"| {a['label']} | 0 | | | | | no games | |"); continue
    L.append(f"| **{a['label']}** | {r['games']} | {r['base_pct']:.1f} | {r['var_pct']:.1f} | **{r['diff']:+.1f}** ({r['lo']:+.1f} to {r['hi']:+.1f}) | {r['z']:+.2f} | **{verdict(r)}** | {r['s_base']:.0f} s → {r['s_var']:.0f} s ({r['cost']:.2f}×) |")
    result["variants"].append({**a, **{k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}, "verdict": verdict(r)})
for a in arms[1:]:
    rows = []
    for k in sorted(set(AR.values())):
        r = paired(a["name"], lambda d, k=k: AR.get(d) == k)
        if r: rows.append(f"| {k} | {r['games']} | {r['base_pct']:.1f} | {r['var_pct']:.1f} | {r['diff']:+.1f} ({r['lo']:+.1f} to {r['hi']:+.1f}) |")
    deck_rows = []
    for d in sorted({d for (x, d, p) in G if x == a["name"]}):
        r = paired(a["name"], lambda dd, d=d: dd == d)
        if r: deck_rows.append(f"| {d} | {r['games']} | {r['base_pct']:.1f} | {r['var_pct']:.1f} | {r['diff']:+.1f} | {r['cost']:.2f}× |")
    L += ["", f"## {a['label']}: where (not verdicts: too few games per row)", ""]
    if rows: L += ["| Archetype | Paired games | Baseline % | Variant % | Difference (95%) |", "|---|---|---|---|---|"] + rows + [""]
    L += ["| Tested deck | Paired games | Baseline % | Variant % | Difference | Time |", "|---|---|---|---|---|---|"] + deck_rows
    r = paired(a["name"])
    if r: L.append(f"\nGame length: baseline {r['rounds_base']:.2f} rounds, variant {r['rounds_var']:.2f}. Java errors: baseline {ERR['base']}, variant {ERR[a['name']]}.")
    for arm_name in ("base", a["name"]):
        if ERRKIND[arm_name]:
            L.append(f"Most common Java errors ({'baseline' if arm_name == 'base' else 'variant'}): " + "; ".join(f"`{k}` ×{v}" for k, v in ERRKIND[arm_name].most_common(3)))
    dt = [(t, v) for (x, t), v in sorted(DEC.items()) if x == a["name"]]
    if dt:
        L += ["", "| Lookahead decision (variant arm) | Decisions | Close calls | Searched again | Choice changed | ms each |", "|---|---|---|---|---|---|"]
        L += [f"| {t} | {v[0]} | {100 * v[4] / max(1, v[0]):.0f}% | {v[1]} | {v[2]} | {v[3] / max(1, v[0]):.0f} |" for t, v in dt]
hl = []
for a in arms:
    v = [sum(h[i] for (x, d, p), h in HEALTH.items() if x == a["name"]) for i in range(4)]
    if v[0]: hl.append(f"| {a['label']} | {v[0]} | {100 * v[1] / v[0]:.0f}% | {v[2]} | {v[3]} | {100 * v[3] / max(1, v[0]):.1f}% |")
if hl:
    L += ["", "## Lookahead health (tested deck)", "",
          "| Arm | Lookahead decisions | Decided by rollouts | Rollouts | Failures (fell back to the rules) | Failures per decision |",
          "|---|---|---|---|---|---|"] + hl
txt = "\n".join(L)
open("report.md", "w").write(txt + "\n"); json.dump(result, open("result.json", "w"), indent=1)
print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
