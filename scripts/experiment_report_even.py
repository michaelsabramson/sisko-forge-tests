"""Experiment report, even-table design (EXPERIMENTS.md): pods of 4 database-pool decks, every seat on the arm's AI.
Per arm: each archetype's win rate (wins / seats; the average over all seats is 25% by construction), and per variant
the paired change from the baseline on the same pods, with a 95% interval; the spread between archetypes; cost.
    python3 scripts/experiment_report_even.py experiments/<id>.json res/ backend/combined/archetypes.json"""
import collections, glob, json, math, os, re, sys, time

spec = json.load(open(sys.argv[1])); RES = sys.argv[2]; TAGS = json.load(open(sys.argv[3]))
arms = [{"name": "base", **spec["baseline"]}] + [{"name": f"v{i + 1}", **v} for i, v in enumerate(spec["variants"])]

def arch(deck):
    t = TAGS.get(deck) or {}
    if t.get("cedh"): return "cedh"
    tags = t.get("tags") or []
    return tags[0] if tags else "unlabelled"

G = {}   # (arm, shard, process) -> {game: (pod archetypes, winner archetype or None, ms, rounds)}
for f in glob.glob(f"{RES}/**/*.log", recursive=True):
    m = re.match(r"(base|v\d)_shard(\d+)_(\d+)\.log$", os.path.basename(f))
    if not m: continue
    arm, sh, p = m.groups(); g = G.setdefault((arm, sh, p), {}); pod = None
    for l in open(f, errors="replace"):
        if l.startswith("POD "):
            pod = [x.strip() for x in l[4:].strip().strip("[]").split(",")]
        else:
            x = re.match(r"G(\d+) winner=(\S+) turn=\d+ \(round ([\d.]+)\) (\d+)ms", l)
            if x and pod:
                w = x.group(2)
                g[int(x.group(1))] = ([arch(d) for d in pod], arch(w) if w in pod else None, int(x.group(4)), float(x.group(3)))
                pod = None

def table(arm):
    seats, wins, ms, n = collections.Counter(), collections.Counter(), 0, 0
    for (a, sh, p), g in G.items():
        if a != arm: continue
        for k, (pod, w, t, r) in g.items():
            n += 1; ms += t
            for x in pod: seats[x] += 1
            if w: wins[w] += 1
    return seats, wins, n, (ms / n / 1000 if n else 0)

L = [f"# Experiment {spec['id']} (even table)", "", f"**Question:** {spec['question']}", "",
     "**Measured:** pods of 4 decks drawn at random from the database pool (121 per runner, the same for every arm); "
     "**every seat** plays the arm's AI, as in the database build. An archetype's win rate = its wins / its seats; over all "
     "seats the average is 25% by construction, so archetypes can only gain from each other. Every arm plays the same pods "
     "(same seeds and shuffles); a variant's change is measured on the pods both arms finished, with a 95% interval. "
     "Archetype = the deck's first tag in the database (cEDH lists as cedh).", ""]
L += ["| Arm | Engine (branch) | Flags |", "|---|---|---|"] + [f"| {a['label']} | {a['ref']} | `{a.get('flags', '') or '-'}` |" for a in arms] + [""]
base = table("base")
L += [f"Games: " + ", ".join(f"{a['label']} {table(a['name'])[2]} ({table(a['name'])[3]:.0f} s each)" for a in arms), ""]
result = {"id": spec["id"], "question": spec["question"], "date": time.strftime("%Y-%m-%d"), "run": os.environ.get("GITHUB_RUN_ID", ""),
          "design": "EXPERIMENTS.md v1 even table", "baseline": arms[0], "variants": []}
for a in arms[1:]:
    # paired: the pods both arms finished; per archetype, d = (variant wins - baseline wins) on those pods, per seat
    per = collections.defaultdict(list); seats = collections.Counter(); bw = collections.Counter(); vw = collections.Counter(); mb = mv = 0; npair = 0
    for (x, sh, p), gb in G.items():
        if x != "base" or (a["name"], sh, p) not in G: continue
        gv = G[(a["name"], sh, p)]
        for k in gb.keys() & gv.keys():
            podb, wb, tb, _ = gb[k]; podv, wv, tv, _ = gv[k]
            if podb != podv: continue   # same seed must give the same pod; skip if not
            npair += 1; mb += tb; mv += tv
            for arc in set(podb):
                c = podb.count(arc); seats[arc] += c
                b1 = int(wb == arc); v1 = int(wv == arc); bw[arc] += b1; vw[arc] += v1
                per[arc].append((v1 - b1, c))
    rows = []
    for arc in sorted(seats, key=lambda z: -seats[z]):
        n = seats[arc]; b = bw[arc] / n; v = vw[arc] / n
        diffs = [d for d, c in per[arc]]; m = len(diffs)
        # per-pod difference in wins, scaled to per seat: variance from the pods
        mean = sum(diffs) / m; var = sum((d - mean) ** 2 for d in diffs) / max(1, m - 1)
        se = math.sqrt(var * m) / n
        rows.append((arc, n, 100 * b, 100 * v, 100 * (v - b), 196 * se))
    spread = lambda xs: math.sqrt(sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / len(xs)) if xs else 0
    big = [r for r in rows if r[1] >= 100 and r[0] not in ("cedh", "unlabelled")]
    L += [f"## {a['label']} vs {arms[0]['label']}", "",
          f"{npair} paired games; time per game {mb / max(1, npair) / 1000:.0f} s → {mv / max(1, npair) / 1000:.0f} s ({mv / max(1, mb):.2f}×). "
          f"Spread between archetypes (standard deviation of win rates, archetypes with 100+ seats, cEDH aside): "
          f"{spread([r[2] for r in big]):.1f} → {spread([r[3] for r in big]):.1f} points.", "",
          "| Archetype | Seats | Win % baseline | Win % variant | Change (95% interval) |", "|---|---|---|---|---|"]
    for arc, n, b, v, d, h in rows:
        mark = " **" if abs(d) > h else ""
        L.append(f"| {arc} | {n} | {b:.1f} | {v:.1f} |{mark} {d:+.1f} (±{h:.1f}){mark.strip()} |")
    result["variants"].append({**a, "paired_games": npair, "cost": round(mv / max(1, mb), 3),
                               "archetypes": {r[0]: {"seats": r[1], "base": round(r[2], 2), "variant": round(r[3], 2), "change": round(r[4], 2), "ci95": round(r[5], 2)} for r in rows}})
    L.append("")
L.append("Bold: the 95% interval excludes 0. Rows are not verdicts on their own when the interval is wide; look at the pattern.")
txt = "\n".join(L)
open("report.md", "w").write(txt + "\n"); json.dump(result, open("result.json", "w"), indent=1)
print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
