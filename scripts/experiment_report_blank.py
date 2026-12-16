"""Experiment report, blanking design (EXPERIMENTS.md): two estimates of every card's worth in each tested deck, from the
same games, side by side.
    python3 scripts/experiment_report_blank.py experiments/<id>.json res/
Arms: base = the full deck; v1 = a random share of its spells blanked, each by a numbered Test Blank in its own library
slot (same seeds, so the blank sits exactly where the card would have been).
  * "When seen" (today's Rank method): from the full-deck games only, win rate in games where the card was seen minus
    games where it was not (observational).
  * "Blanked" (randomized): per game pair, d = won(full deck) - won(blanked); d is explained by the blanked cards whose
    slot was reached (the card seen in the full-deck game). Least squares over all game pairs gives each card's worth.
Report: per deck, the Spearman rank correlation of the two orderings, and the cards they disagree about most."""
import collections, glob, json, math, os, re, sys, time

spec = json.load(open(sys.argv[1])); RES = sys.argv[2]
G = {}   # (arm, deck, process) -> {game: (won, seen set, blanked map card->blank)}
for f in glob.glob(f"{RES}/**/*.log", recursive=True):
    m = re.match(r"(base|v1)_(.+)_(\d+)\.log$", os.path.basename(f))
    if not m: continue
    arm, d, p = m.groups(); r = ""
    if "@" in d: d, r = d.rsplit("@", 1)   # <deck>@<k>: the k-th runner of the deck
    p = f"{r}.{p}"; g = G.setdefault((arm, d, p), {}); seen = set(); blanked = {}
    for l in open(f, errors="replace"):
        l = l.rstrip("\n")
        if l.startswith("PASS\t"):   # reached mode: one file holds both passes of every game
            g = G.setdefault(("base" if l.endswith("0") else "v1", d, p), {}); continue
        if l.startswith("SEEN\t"):
            seen = {x.rsplit("~", 1)[0] for x in l.split("\t")[1:]}
        elif l.startswith("BLANKED\t"):
            blanked = dict(x.split("=", 1) for x in l.split("\t")[1:] if "=" in x)
        else:
            x = re.match(r"G(\d+) winner=(\S+) turn=", l)
            if x:
                g[int(x.group(1))] = (int(x.group(2) == d), seen, blanked); seen = set(); blanked = {}

def solve(rows, cards, ridge=1.0):
    """least squares d ~ sum_c x_c * beta_c with a small ridge; rows = list of (set of cards, d)"""
    idx = {c: i for i, c in enumerate(cards)}; n = len(cards)
    A = [[0.0] * n for _ in range(n)]; b = [0.0] * n
    for xs, d in rows:
        ii = [idx[c] for c in xs if c in idx]
        for i in ii:
            b[i] += d
            for j in ii: A[i][j] += 1
    for i in range(n): A[i][i] += ridge
    # Gaussian elimination (n is at most ~100)
    M = [A[i][:] + [b[i]] for i in range(n)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        if abs(M[c][c]) < 1e-12: continue
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                for k in range(c, n + 1): M[r][k] -= f * M[c][k]
    beta = [M[i][n] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(n)]
    # rough standard errors from the residual variance and the diagonal count (independent-ish blanks)
    res = [d - sum(beta[idx[c]] for c in xs if c in idx) for xs, d in rows]
    s2 = sum(r * r for r in res) / max(1, len(rows) - n)
    se = [math.sqrt(s2 / A[i][i]) for i in range(n)]
    return beta, se

def spearman(a, b):
    def ranks(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v)
        for k, i in enumerate(o): r[i] = k
        return r
    ra, rb = ranks(a), ranks(b); n = len(a)
    if n < 3: return float("nan")
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)); den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else float("nan")

L = [f"# Experiment {spec['id']} (blanking)", "", f"**Question:** {spec['question']}", "",
     (f"**Measured:** each tested deck played every game twice from one seed (rules-only pilot): as listed, then with "
      + (f"{int(spec['count'])} of the spells that game reached" if spec.get('count') else f"{round(100 * float(spec.get('frac', 0.1)))}% of the spells that game reached")
      + " replaced by numbered Test Blanks, each in its own card's library slot." if spec.get("reached") else
      f"**Measured:** each tested deck played the same games twice: as listed, and with a random {round(100 * float(spec.get('frac', 0.1)))}% "
      "of its spells replaced by numbered Test Blanks, each in its own card's library slot.") + " Opponents: 3 per game from the database "
     "pool, as in every experiment. **When seen** = today's Rank estimate (full-deck games: win rate when the card was seen − when "
     "not). **Blanked** = randomized estimate (the drop in the paired game when the card's slot was reached but held a blank). "
     "Both in points. Agreement = Spearman rank correlation of the two orderings over cards with enough data.", ""]
result = {"id": spec["id"], "question": spec["question"], "date": time.strftime("%Y-%m-%d"), "run": os.environ.get("GITHUB_RUN_ID", ""),
          "design": "EXPERIMENTS.md v1 blanking", "decks": {}}
summary = []
for d in sorted({d for (a, d, p) in G}):
    base_games = [(gm, k) for (a, dd, p), gm in G.items() if a == "base" and dd == d for k in gm]
    # when seen (full deck)
    tot = collections.Counter(); won = collections.Counter(); n_all = 0; w_all = 0
    for (a, dd, p), gm in G.items():
        if a != "base" or dd != d: continue
        for k, (w, seen, _) in gm.items():
            n_all += 1; w_all += w
            for c in seen: tot[c] += 1; won[c] += w
    # blanked (pairs)
    rows = []
    for (a, dd, p), gb in G.items():
        if a != "base" or dd != d or ("v1", dd, p) not in G: continue
        gv = G[("v1", dd, p)]
        for k in gb.keys() & gv.keys():
            wb, seen_b, _ = gb[k]; wv, _, blanked = gv[k]
            reached = {c for c in blanked if c in seen_b}
            rows.append((reached, wb - wv))
    cards = sorted({c for xs, _ in rows for c in xs})
    if not rows or not cards: continue
    beta, se = solve(rows, cards)
    reach = collections.Counter(c for xs, _ in rows for c in xs)
    data = []
    for c, bv, sv in zip(cards, beta, se):
        if reach[c] < 8 or tot[c] < 15 or tot[c] == n_all: continue
        p_seen = won[c] / tot[c]; p_not = (w_all - won[c]) / max(1, n_all - tot[c])
        data.append((c, 100 * (p_seen - p_not), 100 * bv, 196 * sv, tot[c], reach[c]))
    if len(data) < 5: continue
    rho = spearman([x[1] for x in data], [x[2] for x in data])
    summary.append((d, len(rows), len(data), rho))
    data.sort(key=lambda x: -abs(x[1] - x[2]))
    L += [f"## {d}", "", f"{len(rows)} paired games; {len(data)} cards with enough data; agreement (Spearman) **{rho:+.2f}**.", "",
          "| Card | When seen | Blanked (95%) | Games seen | Slots reached while blanked |", "|---|---|---|---|---|"]
    L += [f"| {c} | {ws:+.1f} | {bl:+.1f} (±{h:.1f}) | {nt} | {nr} |" for c, ws, bl, h, nt, nr in data[:15]]
    L += ["", "(the 15 cards where the two estimates differ most)", ""]
    result["decks"][d] = {"pairs": len(rows), "cards": len(data), "spearman": round(rho, 3),
                          "cards_detail": [{"card": c, "when_seen": round(ws, 2), "blanked": round(bl, 2), "ci95": round(h, 2), "seen": nt, "reached": nr} for c, ws, bl, h, nt, nr in data]}
# parse check, so an empty table can be told apart from a broken log: games, games with SEEN / BLANKED lines, per arm
chk = collections.Counter()
for (a, d, p), gm in G.items():
    for k, (w, seen, bl) in gm.items(): chk[(a, "games")] += 1; chk[(a, "seen")] += bool(seen); chk[(a, "blanked")] += bool(bl)
PC = ["Parse check: " + "; ".join(f"{a}: {chk[(a,'games')]} games, {chk[(a,'seen')]} with SEEN, {chk[(a,'blanked')]} with BLANKED" for a in ("base", "v1")) +
      ". A card enters the table at 8+ games where its slot was reached while blanked and 15+ games seen.", ""]
head = ["## Agreement per deck", "", "| Tested deck | Paired games | Cards | Agreement (Spearman) |", "|---|---|---|---|"] + [f"| {d} | {n} | {c} | {r:+.2f} |" for d, n, c, r in summary] + [""]
L = L[:6] + head + PC + L[6:]
txt = "\n".join(L)
open("report.md", "w").write(txt + "\n"); json.dump(result, open("result.json", "w"), indent=1)
print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
