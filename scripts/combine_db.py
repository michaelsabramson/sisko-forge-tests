"""Combine every recorded game (backend/games/ladder/*.json.gz) into card values per deck and a par tally, weighting each
game by what changed since it was played:
  engine:  1 for games on the newest engine, ENGINE_OLD (0.5) for any older engine
  age:     halves every HALF_LIFE days (180) after the game was recorded (slow meta drift)
  hold out: backend/games/exclude.json "*".hold_out lists decks that are not bracket 3 decks the pilot plays as intended
           (cEDH-style lists, land-heavy joke builds; scripts/archetypes.py): their games stay in, but they get no card values
           or deck entry of their own and games with one of them are left out of the database par (dbpar) (Dec 13, 2026)
  exclude: backend/games/exclude.json {"<file name>": {"skip_decks": [...]}} drops games with those decks (bad runs); "*" applies to every run (decks rejected later, e.g. bracket 3 combos); "*".skip_prefixes drops every game a deck with that name prefix sat in (SYN-: synthetic lists, 2026-12-10)
Per deck: weighted "seen vs not seen" card values centred on the deck's average card, with the effective game count
n_eff = (sum w)^2 / sum w^2 behind each number. Par: share of wins by round for pool-only games of the current pool
(POOL, default every EDH- deck in backend/decks), each game weighted the same way.
Writes backend/combined/cards.json and backend/combined/summary.md."""
import glob, gzip, json, math, os, re, subprocess, time
B = "backend"; HALF = float(os.environ.get("HALF_LIFE", "180")); OLD = float(os.environ.get("ENGINE_OLD", "0.5"))
excl = json.load(open(f"{B}/games/exclude.json")) if os.path.exists(f"{B}/games/exclude.json") else {}
pool = set(os.environ["POOL"].split(",")) if os.environ.get("POOL") else {os.path.basename(f)[:-4] for f in glob.glob(f"{B}/decks/EDH-*.dck")}
files = sorted(glob.glob(f"{B}/games/ladder/*.json.gz"))
runs = []
# one file in memory at a time (Dec 12, 2026: holding every run's games at once ran the export runner out of memory at
# ~20 database runs, which also stopped the queue): a first pass keeps only each file's engine and date
for f in files:
    d = json.load(gzip.open(f, "rt"))
    rec = d.get("recorded") or subprocess.run(["git", "-C", B, "log", "-1", "--format=%cI", "--", os.path.relpath(f, B)],
                                             capture_output=True, text=True).stdout.strip() or time.strftime('%Y-%m-%dT%H:%M:%SZ')
    runs.append((f, d.get("engine"), rec)); del d
newest = max((r[2], r[1]) for r in runs)[1] if runs else None
now = time.time()
hold = set(excl.get("*", {}).get("hold_out", []))
tal = {}; par = {}; used = 0; cut = 0
dbp = {"won": [0.0] * 10, "F": 0.0, "S": 0.0, "n": 0}   # database par: the average seat's share of games won by each round
PACE_R = list(range(5, 15))
def unfinished(g):
    """A draw with two or more players alive is a game Forge cut off (real-time limit, loop or stall limit), not a result:
    left out of card values and par (Dec 11, 2026). A draw with nobody (or one) left alive is a real simultaneous loss."""
    if g.get("winner") != "Draw": return False
    pl = g.get("place")
    return not pl or sum(":alive:" in p for p in pl) >= 2
for f, eng, rec in runs:
    d = json.load(gzip.open(f, "rt"))
    age = (now - time.mktime(time.strptime(rec[:19], "%Y-%m-%dT%H:%M:%S"))) / 86400
    w = (1.0 if eng == newest else OLD) * 0.5 ** (max(0, age) / HALF)
    skip = set(excl.get(os.path.basename(f), {}).get("skip_decks", [])) | set(excl.get("*", {}).get("skip_decks", []))   # "*": every run
    skip_pre = tuple(excl.get("*", {}).get("skip_prefixes", []))   # e.g. "SYN-": every game a synthetic list sat in
    names = d["cards"]
    for g in d["games"]:
        if skip & set(g["pod"]) or (skip_pre and any(dk.startswith(skip_pre) for dk in g["pod"])): continue
        if unfinished(g): cut += 1; continue
        used += 1
        if not (hold & set(g["pod"])) and g.get("round") is not None:
            dbp["S"] += w * len(g["pod"]); dbp["n"] += 1
            if g["winner"] in g["shares"] and g["shares"][g["winner"]] == 1.0:
                dbp["F"] += w
                for j, b in enumerate(PACE_R):
                    if g["round"] < b + 1: dbp["won"][j] += w
        for dk in g["pod"]:
            if dk in hold: continue
            t = tal.setdefault(dk, {"W": 0.0, "N": 0.0, "N2": 0.0, "c": {}})
            s = g["shares"][dk]; t["W"] += w * s; t["N"] += w; t["N2"] += w * w
            # win curve (Dec 13, 2026, for the sample decks' pages): a clean win by the end of round r (the app's rule: round < r + 1)
            if s == 1.0 and g.get("round") is not None:
                pc = t.setdefault("pace", [0.0] * len(PACE_R))
                for j, b in enumerate(PACE_R):
                    if g["round"] < b + 1: pc[j] += w
                t["F"] = t.get("F", 0.0) + w
            for i in g["seen"][dk]:
                e = t["c"].setdefault(names[i], [0.0, 0.0, 0.0]); e[0] += w; e[1] += w * s; e[2] += w * w
        if set(g["pod"]) <= pool and g.get("round"):
            r = int(math.ceil(g["round"])); e = par.setdefault(r, [0.0, 0.0]); e[0] += w
            e[1] += w * len(g["pod"])
out = {}
for dk, t in tal.items():
    rows = []
    for c, (n1, w1, q1) in t["c"].items():
        n0, w0, q0 = t["N"] - n1, t["W"] - w1, t["N2"] - q1
        e1 = n1 * n1 / q1 if q1 else 0; e0 = n0 * n0 / q0 if q0 > 0 else 0   # effective games seen / not seen
        if e1 < 30 or e0 < 30: continue
        p1, p0 = w1 / n1, w0 / n0
        rows.append({"card": c, "diff": 100 * (p1 - p0), "ci": 196 * math.sqrt(p1 * (1 - p1) / e1 + p0 * (1 - p0) / e0), "n_eff": round(e1)})
    if rows:
        mu = sum(r["diff"] for r in rows) / len(rows)
        for r in rows: r["diff"] = round(r["diff"] - mu, 2); r["ci"] = round(r["ci"], 2)
    rows.sort(key=lambda r: r["diff"])
    cis = sorted(r["ci"] for r in rows)
    out[dk] = {"n_eff": round(t["N"] ** 2 / t["N2"]) if t["N2"] else 0, "win": round(100 * t["W"] / t["N"], 2) if t["N"] else None,
               "median_ci": cis[len(cis) // 2] if cis else None, "cards": rows,
               "pace": {"rounds": PACE_R, "won": [round(100 * x / t["N"], 2) for x in t.get("pace", [0.0] * len(PACE_R))],
                        "final": round(100 * t.get("F", 0.0) / t["N"], 2), "games": round(t["N"] ** 2 / t["N2"])} if t["N"] else None}
os.makedirs(f"{B}/combined", exist_ok=True)
cum = 0.0; tot = sum(v[0] for v in par.values()); curve = []
for r in sorted(par):
    cum += par[r][0]; curve.append({"round": r, "games_won_by": round(100 * cum / tot, 2) if tot else None})
json.dump({"engine": newest, "half_life_days": HALF, "engine_old_weight": OLD, "games_used": used, "games_cut_off": cut, "pool": sorted(pool),
           "par_games": round(tot), "par_curve": curve,
           "dbpar": {"rounds": PACE_R, "par": [round(100 * x / dbp["S"], 2) for x in dbp["won"]], "final": round(100 * dbp["F"] / dbp["S"], 2),
                     "games": dbp["n"], "held_out": len(hold)} if dbp["S"] else None, "decks": out}, open(f"{B}/combined/cards.json", "w"), indent=0)
md = [f"# Combined database ({time.strftime('%Y-%m-%d')})\n", f"{used:,} games from {len(runs)} runs ({cut:,} games Forge cut off left out); newest engine weight 1, older {OLD}; half-life {HALF:.0f} days.\n",
      f"Par: {round(tot):,} weighted pool-only games for the {len(pool)}-deck pool.\n", "| Deck | Effective games | Win rate | Cards ranked | Typical card ± |", "|---|---|---|---|---|"]
for dk, v in sorted(out.items()):
    md.append(f"| {dk} | {v['n_eff']:,} | {v['win']}% | {len(v['cards'])} | {v['median_ci']} |")
open(f"{B}/combined/summary.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
