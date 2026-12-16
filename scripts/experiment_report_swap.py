"""Experiment report, card-swap design (EXPERIMENTS.md): how much a group of cards is worth to the tested deck under two
pilots, and whether the pilot changes that worth.
    python3 scripts/experiment_report_swap.py experiments/<id>.json res/
Arms (same games on every runner): base = pilot A with the cards, v1 = pilot A with them swapped for Wastes,
v2 = pilot B with the cards, v3 = pilot B swapped. Per game:
  worth under A = won(base) - won(v1);  worth under B = won(v2) - won(v3);  pilot effect = worth B - worth A.
Means over the games all four arms finished, with 95% intervals (paired)."""
import collections, glob, json, math, os, re, sys, time

spec = json.load(open(sys.argv[1])); RES = sys.argv[2]
A, B = spec["pilots"]
G = {}   # (arm, item, process) -> {game: won}
for f in glob.glob(f"{RES}/**/*.log", recursive=True):
    m = re.match(r"(base|v\d)_(s\d+-.+)_(\d+)\.log$", os.path.basename(f))
    if not m: continue
    arm, item, p = m.groups(); deck = item.split("-", 1)[1]; g = G.setdefault((arm, item, p), {})
    for l in open(f, errors="replace"):
        x = re.match(r"G(\d+) winner=(\S+) turn=\d+ \(round [\d.]+\) (\d+)ms", l)
        if x: g[int(x.group(1))] = (int(x.group(2) == deck), int(x.group(3)))

def stats(xs):
    n = len(xs)
    if n < 2: return n, 0.0, 0.0
    m = sum(xs) / n; se = math.sqrt(sum((v - m) ** 2 for v in xs) / (n - 1) / n)
    return n, 100 * m, 196 * se

rows = {}   # swap index -> lists
per_deck = collections.defaultdict(lambda: collections.defaultdict(list))
for (arm, item, p), g in G.items():
    if arm != "base": continue
    keys = [("v1", item, p), ("v2", item, p), ("v3", item, p)]
    if not all(k in G for k in keys): continue
    g1, g2, g3 = (G[k] for k in keys)
    si = int(item.split("-", 1)[0][1:])
    for k in g.keys() & g1.keys() & g2.keys() & g3.keys():
        wa = g[k][0] - g1[k][0]; wb = g2[k][0] - g3[k][0]
        r = rows.setdefault(si, {"a": [], "b": [], "d": [], "winA": [], "winB": [], "msA": 0, "msB": 0})
        r["a"].append(wa); r["b"].append(wb); r["d"].append(wb - wa); r["winA"].append(g[k][0]); r["winB"].append(g2[k][0])
        r["msA"] += g[k][1]; r["msB"] += g2[k][1]
        per_deck[si][item.split("-", 1)[1]].append(wb - wa)

L = [f"# Experiment {spec['id']} (card swap)", "", f"**Question:** {spec['question']}", "",
     f"**Measured:** for each group of cards, real database decks that play 3+ of them were played with the cards and with "
     f"every one of them replaced by {spec.get('replacement', 'Test Blank')}, under two pilots for the tested deck: *{A['label']}* and *{B['label']}*. "
     "Opponents: 3 per game from the database pool, rules-only AI, identical in every arm; every arm plays the same games. "
     f"**Worth** = win rate with the cards − without them (points). **Pilot effect** = worth under *{B['label']}* − worth under "
     f"*{A['label']}*: positive means the cards are worth more with the stronger pilot, so a {A['label']} database undervalues them.", "",
     f"| Card group | Decks | Paired games | Win % with cards ({A['label']} / {B['label']}) | Worth, {A['label']} | Worth, {B['label']} | Pilot effect (95%) |",
     "|---|---|---|---|---|---|---|"]
result = {"id": spec["id"], "question": spec["question"], "date": time.strftime("%Y-%m-%d"), "run": os.environ.get("GITHUB_RUN_ID", ""),
          "design": "EXPERIMENTS.md v1 card swap", "pilots": spec["pilots"], "groups": []}
allA, allB, allD = [], [], []
for si, w in enumerate(spec["swaps"]):
    r = rows.get(si)
    if not r:
        L.append(f"| {w['label']} | {len(w['decks'])} | 0 | | | | no games |"); continue
    na, ma, ha = stats(r["a"]); nb, mb, hb = stats(r["b"]); nd, md, hd = stats(r["d"])
    allA += r["a"]; allB += r["b"]; allD += r["d"]
    bold = "**" if abs(md) > hd else ""
    L.append(f"| {w['label']} | {len(per_deck[si])} | {nd} | {100 * sum(r['winA']) / nd:.1f} / {100 * sum(r['winB']) / nd:.1f} | "
             f"{ma:+.1f} (±{ha:.1f}) | {mb:+.1f} (±{hb:.1f}) | {bold}{md:+.1f} (±{hd:.1f}){bold} |")
    result["groups"].append({"label": w["label"], "games": nd, "worth_A": round(ma, 2), "ci_A": round(ha, 2), "worth_B": round(mb, 2),
                             "ci_B": round(hb, 2), "pilot_effect": round(md, 2), "ci_effect": round(hd, 2)})
if allD:
    na, ma, ha = stats(allA); nb, mb, hb = stats(allB); nd, md, hd = stats(allD)
    L.append(f"| **all groups** | | {nd} | | {ma:+.1f} (±{ha:.1f}) | {mb:+.1f} (±{hb:.1f}) | **{md:+.1f} (±{hd:.1f})** |")
L += ["", "Bold: the 95% interval excludes 0. A worth near 0 can mean the AI gets little from those cards, or that the replacement "
      "nearly replaces them.", "", "### Pilot effect per deck (not verdicts: few games each)", "",
      "| Card group | Deck | Games | Pilot effect |", "|---|---|---|---|"]
for si, w in enumerate(spec["swaps"]):
    for d, xs in sorted(per_deck[si].items()):
        n, m, h = stats(xs); L.append(f"| {w['label']} | {d} | {n} | {m:+.1f} |")
txt = "\n".join(L)
open("report.md", "w").write(txt + "\n"); json.dump(result, open("result.json", "w"), indent=1)
print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
