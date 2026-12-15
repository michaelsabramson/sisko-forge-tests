"""Decision test report (EXPERIMENTS.md, layer 2): how often each arm of an experiment spec makes the reference's choice
on the saved decision points, and its time per decision.
    python3 scripts/decisions_report.py experiments/<id>.json backend/decisions/<set>/reference.tsv res/
The reference replays every decision point 3 times; only points where at least 2 of the 3 agree count ("settled"), and
their most common first action is the reference choice. An arm's score is the share of settled points where its first
action is the reference choice, with a 95% interval; its difference from the baseline is paired (same points)."""
import collections, glob, json, math, os, sys

spec = json.load(open(sys.argv[1])); ref_file = sys.argv[2]; res = sys.argv[3]
arms = [{"name": "base", **spec["baseline"]}] + [{"name": f"v{i + 1}", **v} for i, v in enumerate(spec["variants"])]

def rows(path):
    for l in open(path, errors="replace"):
        p = l.rstrip("\n").split("\t")
        if len(p) >= 4: yield p[0], p[1], p[2], int(p[3]) if p[3].isdigit() else 0

ref = collections.defaultdict(list)
for name, first, _, _ in rows(ref_file):
    ref[name.split("#")[0]].append(first)
settled = {}
for k, v in ref.items():
    top, n = collections.Counter(v).most_common(1)[0]
    if n >= 2 and top not in ("ERROR", "TIMEOUT"): settled[k] = top
agree_ref = sum(1 for k, v in ref.items() if len(set(v)) == 1)

got = {a["name"]: {} for a in arms}; ms = {a["name"]: [] for a in arms}
for a in arms:
    for f in glob.glob(f"{res}/**/{a['name']}.tsv", recursive=True):
        for name, first, _, t in rows(f):
            got[a["name"]][name] = first; ms[a["name"]].append(t)

def score(name, keys):
    hits = [int(got[name].get(k) == settled[k]) for k in keys]
    n = len(hits); p = sum(hits) / n if n else 0
    return n, p, 1.96 * math.sqrt(p * (1 - p) / n) if n else 0

L = [f"# Decision test: {spec['id']}", "",
     f"**Measured:** on {len(ref)} saved decision points (the tested deck's first main phase, from database-field games), "
     f"how often each arm's first spell or ability matches the reference choice (a far deeper search, played 3 times). "
     f"Settled points (at least 2 of 3 reference replays agree): {len(settled)}; all 3 agree on {agree_ref}.", "",
     "| Arm | Points | Matches reference (95%) | Difference from baseline (paired) | ms per decision |", "|---|---|---|---|---|"]
keys = [k for k in settled if all(k in got[a["name"]] for a in arms)]
for a in arms:
    n, p, h = score(a["name"], keys)
    d = ""
    if a["name"] != "base" and keys:
        x = [int(got[a["name"]][k] == settled[k]) - int(got["base"][k] == settled[k]) for k in keys]
        m = sum(x) / len(x); se = math.sqrt(sum((v - m) ** 2 for v in x) / max(1, len(x) - 1) / len(x))
        d = f"{100 * m:+.1f} ({100 * (m - 1.96 * se):+.1f} to {100 * (m + 1.96 * se):+.1f})"
    t = ms[a["name"]]
    L.append(f"| {a['label']} | {n} | {100 * p:.1f}% (±{100 * h:.1f}) | {d} | {sum(t) / len(t):.0f} |" if t else f"| {a['label']} | 0 | | | |")
print("\n".join(L))
