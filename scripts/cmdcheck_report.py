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
                cnt[(x[3], x[4], x[6], x[8], x[9], x[10] if len(x) > 10 else '')] += 1
    if cnt:
        L.append(f"\n{d}: commander decisions (our fix) — kind, heuristic opinion, discovery, guard, offered, phase: count")
        for k, v in cnt.most_common(12): L.append(f"- {' | '.join(k)}: {v}")
# commanders as Forge loaded them (CZ lines, -Dsisko.debugCommander): one example per test deck
for d in os.environ["DECKS"].split():
    for f in sorted(glob.glob(f"out/{d}_new_*.log"))[:1]:
        cz = next((l.strip() for l in open(f, errors="replace") if l.startswith(f"CZ\t{d}\t")), None)
        L.append(f"\n{d}: loaded commanders {cz.split(chr(9), 2)[2] if cz else 'none reported'}")
# diagnostics: a sample of what the logs hold for the first deck (players named in USEP lines, one line)
for f in sorted(glob.glob("out/*_new_0.log"))[:1]:
    us = [l for l in open(f, errors="replace") if l.startswith(("CMDR", "POD", "G"))][:6]
    L.append("\nSample " + f + ":\n```\n" + "".join(x[:300] + ("\n" if not x.endswith("\n") else "") for x in us) + "```")
for f in sorted(glob.glob("out/*_new_0.err"))[:1]:
    L.append("Errors " + f + ":\n```\n" + "".join([l for l in open(f, errors="replace") if "Exception" in l][:5]) + "```")
txt = "\n".join(L); print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
