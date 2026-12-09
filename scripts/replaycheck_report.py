"""Compare scripts/replaycheck.sh logs: originals (A), replays (B) and slot-swapped replays (C)."""
import os, re
D = os.environ["D"]; SW = os.environ.get("SW", "")
def games(path, seed=None):
    """(seed, game) -> (winner, turn, sorted cards seen by the audited deck)"""
    out = {}; cur_seed = seed; seen = None
    if not os.path.exists(path): return out
    for l in open(path, errors="replace"):
        if l.startswith("RSEED "): cur_seed = int(l.split()[1]); seen = None; continue
        if l.startswith("SEEN\t"): seen = sorted({e.rsplit("~", 1)[0] for e in l.rstrip("\n").split("\t")[1:]} - {""}); continue
        m = re.match(r"G(\d+) winner=(\S+) turn=(\d+)", l)
        if m: out[(cur_seed, int(m.group(1)) - 1)] = (m.group(2), int(m.group(3)), seen or []); seen = None
    return out
A = {}; B = {}; C = {}
for p in range(4):
    A.update(games(f"out/A_{p}.log", 9000 + p)); B.update(games(f"out/B_{p}.log")); C.update(games(f"out/C_{p}.log"))
both = [k for k in B if k in A]
same_w = sum(A[k][0] == B[k][0] for k in both); same_all = sum(A[k] == B[k] for k in both)
lines = [f"## Replay check: {D}", f"original games {len(A)}, replayed {len(B)}, matched {len(both)}",
         f"replays reproducing the winner: {same_w}/{len(both)}; winner, turn and cards seen: {same_all}/{len(both)}"]
diff = [k for k in both if A[k] != B[k]][:8]
for k in diff: lines.append(f"  differs {k}: A {A[k][0]} t{A[k][1]} vs B {B[k][0]} t{B[k][1]}")
if SW and C:
    old = SW.split("|")[0]
    cb = [k for k in C if k in B]
    seen_old = [k for k in cb if old in B[k][2]]; unseen = [k for k in cb if old not in B[k][2]]
    ch = lambda ks: sum(B[k][0] != C[k][0] for k in ks)
    ident = lambda ks: sum(B[k][:2] == C[k][:2] for k in ks)
    win = lambda G, ks: sum(G[k][0] == D for k in ks)
    lines += [f"slot swap {SW}: {len(cb)} games replayed both ways",
              f"  old card seen in {len(seen_old)}: winner changed in {ch(seen_old)}; {D} won {win(B, seen_old)} -> {win(C, seen_old)}",
              f"  old card never seen in {len(unseen)}: identical (winner, turn) in {ident(unseen)}, winner changed in {ch(unseen)}"]
# speed and strength of the original games (phase A): mean real ms per game and the tested deck's win share
_ms = []; _w = 0
for p_ in range(4):
    if not os.path.exists(f"out/A_{p_}.log"): continue
    for l in open(f"out/A_{p_}.log", errors="replace"):
        m_ = re.match(r"G\d+ winner=(\S+) .*?(\d+)ms", l)
        if m_: _ms.append(int(m_.group(2))); _w += m_.group(1) == D
if _ms: lines.append(f"original games: {len(_ms)}, mean {sum(_ms) / len(_ms) / 1000:.1f} s per game, {D} won {_w} ({100 * _w / len(_ms):.0f}%)")
# lookahead cost fit (-Dsisko.detCalib=true): real ns per rollout = a + b x playout steps
import glob as _g
S = [0.0] * 5
for f in _g.glob("out/*.err"):
    for l in open(f, errors="replace"):
        if l.startswith("DETCAL "):
            v = [float(x) for x in l.split()[1:6]]; S = [a_ + b_ for a_, b_ in zip(S, v)]
n_, sx, sy, sxy, sxx = S
if n_ > 2 and n_ * sxx - sx * sx > 0:
    b_ = (n_ * sxy - sx * sy) / (n_ * sxx - sx * sx); a_ = (sy - b_ * sx) / n_
    lines.append(f"lookahead cost fit: {int(n_)} rollouts, {sx / n_:.1f} steps each; rollout set-up {a_ / 1e6:.2f} ms + {b_ / 1e6:.3f} ms per step (mean {sy / n_ / 1e6:.2f} ms)")
txt = "\n".join(lines); print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
