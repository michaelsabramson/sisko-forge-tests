import os
"""Summarise scripts/cmdcheck.sh: per test deck and mode, games, win rate, how often the commander was cast and how
often its abilities were activated (USEP lines), and Java errors."""
import glob, os, re
L = ["## Commander check", "", "| Deck | Commander | AI | Games | Win % | Commander cast in | Mean cast turn | Activations per game | Mana burn per game (opp. / own) | s per game | Errors |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
for d in os.environ["DECKS"].split():
    cmd = None
    src = next(x for x in (f"decks/cmdcheck/{d}.dck", f"decks/ref/{d}.dck", f"decks/{d}.dck") if os.path.exists(x))
    for l in open(src):
        if cmd == "": cmd = l.strip().split(" ", 1)[1]; break
        if l.strip() == "[Commander]": cmd = ""
    for mode, lab in (("new", "our fix"), ("old", "Forge's filter")):
        g = w = cast = acts = ms = errs = bo = bs = 0; turns = []
        for f in glob.glob(f"out/{d}_{mode}_*.log"):
            use = None
            for l in open(f, errors="replace"):
                if l.startswith("BURN\t"):   # BURN <player> <life lost to mana burn this game>, printed before the G line
                    x = l.rstrip("\n").split("\t")
                    if x[1] == d: bs += int(x[2])
                    else: bo += int(x[2])
                if l.startswith("CMDR\t") and l.split("\t")[1] == d:
                    use = l
                m = re.match(r"G\d+ winner=(\S+) turn=\d+ \(round [\d.]+\) (\d+)ms", l)
                if m:
                    g += 1; w += m.group(1) == d; ms += int(m.group(2))
                    if use:   # CMDR <player> <commander> <casts> <first cast turn or -1> <activations>
                        x = use.rstrip("\n").split("\t")
                        if int(x[3]) > 0: cast += 1; turns.append(int(x[4]))
                        acts += int(x[5])
                    use = None
        for f in glob.glob(f"out/{d}_{mode}_*.err"):
            errs += sum(1 for l in open(f, errors="replace") if "Exception" in l)
        if g:
            L.append(f"| {d} | {cmd} | {lab} | {g} | {100 * w / g:.0f} | {100 * cast / g:.0f}% | {sum(turns) / len(turns) if turns else 0:.1f} | {acts / g:.1f} | {bo / g:.1f} / {bs / g:.1f} | {ms / g / 1000:.0f} | {errs} |")
# why the AI does or doesn't use each commander (-Dsisko.debugCommander): decisions by kind, opinion, discovery and guard
from collections import Counter
for d in os.environ["DECKS"].split():
    cnt = Counter()
    for f in glob.glob(f"out/{d}_new_*.log"):
        for l in open(f, errors="replace"):
            if l.startswith("CMDRDBG\t") and l.split("\t")[1] == d:
                x = l.rstrip("\n").split("\t")
                cnt[(x[3], x[4], x[6], x[8], x[9])] += 1
    if cnt:
        L.append(f"\n{d}: commander decisions (our fix) — kind, heuristic opinion, discovery, guard, offered: count")
        for k, v in cnt.most_common(12): L.append(f"- {' | '.join(k)}: {v}")
# instants and sorceries (INST lines, -Dsisko.debugInstants): when and on what the pilot uses them, per test deck
for d in os.environ["DECKS"].split():
    rows = []
    for f in glob.glob(f"out/{d}_new_*.log"):
        rows += [l.rstrip("\n").split("\t") for l in open(f, errors="replace") if l.startswith(f"INST\t{d}\t")]
    if not rows: continue
    by = Counter()
    for x in rows:
        api, phase, turn, resp, tg = x[3], x[4], x[5], x[6], x[7] if len(x) > 7 else ""
        when = "own main" if turn == "own" and phase.startswith("MAIN") else f"{turn} {phase.lower()}"
        r = "responding to opp" if "~opp~" in resp else ("responding to own" if "~mine~" in resp else "")
        tgt = "targets opp" if "~opp" in tg else ("targets mine" if "~mine" in tg else "")
        by[(api, when, r, tgt)] += 1
    L.append(f"\n{d}: {len(rows)} instants/sorceries cast — by card: " + ", ".join(f"{k} x{v}" for k, v in Counter(x[2] for x in rows).most_common(14)))
    watch = [w.strip() for w in os.environ.get("WATCH", "").split(";") if w.strip()]
    if watch:
        cnt = Counter(x[2] for x in rows)
        L.append(f"{d}: watched casts: " + ", ".join(f"{w} x{cnt.get(w, 0)}" for w in watch))
    L.append(f"{d}: effect | when | responding | targets: count")
    for k, v in by.most_common(15): L.append(f"- {' | '.join(i for i in k if i)}: {v}")
    # removal and counters against the table (ctx field): share aimed at the leader, at the biggest creature, at attackers
    ctx = [x[8] for x in rows if len(x) > 8 and x[8]]
    if ctx:
        n = len(ctx)
        L.append(f"  aimed at opponents: {n} casts; at the leader {100 * sum('leader' in c for c in ctx) / n:.0f}%, at the biggest creature {100 * sum('biggest' in c for c in ctx) / n:.0f}%, at an attacking creature {100 * sum('attacking' in c for c in ctx) / n:.0f}%")
    eh = []
    for f in glob.glob(f"out/{d}_new_*.log"):
        eh += [l.rstrip("\n").split("\t") for l in open(f, errors="replace") if l.startswith(f"ENDHAND\t{d}\t")]
    lost = [x for x in eh if x[2] == "lost"]
    if lost:
        held = Counter(c for x in lost for c in (x[4].split(";") if len(x) > 4 else []) if c)
        L.append(f"  when it lost ({len(lost)} games): {sum(int(x[3]) for x in lost) / len(lost):.1f} cards in hand, instants still held: " + ", ".join(f"{k} x{v}" for k, v in held.most_common(8)))
    # answers held while an opponent's wipe or big spell went on the stack (THREAT), and whether one was cast in response
    th = []
    for f in glob.glob(f"out/{d}_new_*.log"):
        th += [l.rstrip("\n").split("\t") for l in open(f, errors="replace") if l.startswith(f"THREAT\t{d}\t")]
    if th:
        resp = Counter(x[6].split("~")[0] for x in rows if len(x) > 6 and x[6] != "none")
        answered = sum(1 for x in th if resp.get(x[3], 0) > 0)
        L.append(f"  opponents' wipes/big spells while it held an answer and the mana: {len(th)} ({sum(x[2] == 'wipe' for x in th)} wipes); answered (approx., by name) {answered}")
        L.append("    held answers: " + ", ".join(f"{k} x{v}" for k, v in Counter(a.split('~')[0] for x in th for a in x[5].split(';') if a).most_common(8)))
    ctr = [x for x in rows if x[3] == "Counter"]
    if ctr:
        L.append("  countered: " + "; ".join(f"{t}" for t in Counter(x[7].split(";")[0] for x in ctr if len(x) > 7).most_common(8)))
# turns (TURN / HELD / DMG lines, -Dsisko.debugTurns): mana use, hand, board and damage taken, per test deck
import statistics as _st
for d in os.environ["DECKS"].split():
    T, H, DM = [], [], []
    for f in glob.glob(f"out/{d}_new_*.log"):
        for l in open(f, errors="replace"):
            x = l.rstrip("\n").split("\t")
            if len(x) < 3 or x[1] != d: continue
            if x[0] == "TURN": T.append([int(v) for v in x[2:]])
            elif x[0] == "HELD": H.append([int(v) for v in x[2:]])
            elif x[0] == "DMG": DM.append(x[2:])
    if not T: continue
    L.append(f"\n{d}: turns (own turn: spells cast, mana value cast, lands, mana sources left untapped, hand at end, creatures, life)")
    for k in range(1, 11):
        r = [t for t in T if t[0] == k]
        if len(r) < 10: break
        m = lambda i: _st.mean(t[i] for t in r)
        L.append(f"- turn {k} ({len(r)}): spells {m(6):.1f}, MV {m(7):.1f}, lands {m(3):.1f}, untapped {m(4):.1f}, hand {m(2):.1f}, creatures {m(5):.1f}, life {m(1):.0f}")
    mid = [t for t in T if 4 <= t[0] <= 10]
    if mid:
        L.append(f"  own turns 4-10: no spell {100 * sum(t[6] == 0 for t in mid) / len(mid):.0f}%, 1-2 spells {100 * sum(1 <= t[6] <= 2 for t in mid) / len(mid):.0f}%, 3+ spells {100 * sum(t[6] >= 3 for t in mid) / len(mid):.0f}%, 5+ spells {100 * sum(t[6] >= 5 for t in mid) / len(mid):.0f}%")
    st_ = [t for t in T if len(t) > 9]
    if st_:
        L.append(f"  own turns ending with a spell the untapped mana could pay by amount but not by color: {100 * sum(t[8] > 0 for t in st_) / len(st_):.0f}%; with a spell it could pay and didn't cast: {100 * sum(t[9] > 0 for t in st_) / len(st_):.0f}%")
    mm = [t for t in T if len(t) > 10]
    if mm:
        L.append(f"  own turns ending with a mana-positive spell (Sol Ring, a ritual) in hand that would have paid for another spell in hand: {100 * sum(t[10] > 0 for t in mm) / len(mm):.1f}%")
    full = [t for t in T if t[2] >= 8]
    held = [h for h in H if h[2] >= 4]
    L.append(f"  own turns ending with 8+ cards in hand: {100 * len(full) / len(T):.0f}%; rounds where 3+ mana sources stayed untapped all the way to our next turn: {100 * sum(1 for h in held if h[1] >= 3) / max(1, len(held)):.0f}% (of rounds with 4+ lands)")
    tot = sum(int(x[2]) for x in DM)
    if tot:
        comb = sum(int(x[2]) for x in DM if x[3] == "combat")
        L.append(f"  damage taken: {tot} in all, {100 * comb / tot:.0f}% combat, {100 * sum(int(x[2]) for x in DM if x[1] == 'self') / tot:.0f}% self-inflicted")
# combos the tested deck went off with (ComboShortcut COMBO lines), per test deck
for d in os.environ["DECKS"].split():
    went, fail = Counter(), 0
    for f in glob.glob(f"out/{d}_new_*.log"):
        for l in open(f, errors="replace"):
            if l.startswith(f"COMBO {d} |"): went[l.split("|")[1].strip()[:80]] += 1
            elif l.startswith(f"COMBOFAIL {d} |"): fail += 1
    bh = []
    for f in glob.glob(f"out/{d}_new_*.log"):
        bh += [l.rstrip("\n").split(" | ") for l in open(f, errors="replace") if l.startswith(f"BAREHAND {d} |")]
    if bh:
        cards = Counter(c for x in bh for c in (x[3].split(";") if len(x) > 3 else []) if c)
        L.append(f"  after a loop with no payoff ({len(bh)}): hand {sum(len([c for c in x[3].split(';') if c]) for x in bh if len(x) > 3) / len(bh):.1f} cards; most held: " + ", ".join(f"{k} x{v}" for k, v in cards.most_common(12)))
    dig = []
    for f in glob.glob(f"out/{d}_new_*.log"):
        dig += [l for l in open(f, errors="replace") if l.startswith(f"COMBODIG {d} |")]
    if dig:
        L.append(f"  dug for a finisher after a loop: {len(dig)} times")
    if went or fail:
        L.append(f"\n{d}: combos gone off {sum(went.values())} (broken in response {fail}): " + "; ".join(f"{k} x{v}" for k, v in went.most_common(5)))
# diagnostics: a sample of what the logs hold for the first deck (players named in USEP lines, one line)
for f in sorted(glob.glob("out/*_new_0.log"))[:1]:
    us = [l for l in open(f, errors="replace") if l.startswith(("CMDR", "POD", "G"))][:6]
    L.append("\nSample " + f + ":\n```\n" + "".join(x[:300] + ("\n" if not x.endswith("\n") else "") for x in us) + "```")
for f in sorted(glob.glob("out/*_new_0.err"))[:1]:
    L.append("Errors " + f + ":\n```\n" + "".join([l for l in open(f, errors="replace") if "Exception" in l][:5]) + "```")
txt = "\n".join(L); print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
