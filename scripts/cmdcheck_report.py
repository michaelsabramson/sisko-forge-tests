"""Summarise scripts/cmdcheck.sh: per test deck and mode, games, win rate, how often the commander was cast and how
often its abilities were activated (USEP lines), and Java errors."""
import glob, os, re
L = ["## Commander check", "", "| Deck | Commander | AI | Games | Win % | Commander cast in | Mean cast turn | Activations per game | s per game | Errors |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for d in os.environ["DECKS"].split():
    cmd = None
    for l in open(f"decks/cmdcheck/{d}.dck"):
        if cmd == "": cmd = l.strip().split(" ", 1)[1]; break
        if l.strip() == "[Commander]": cmd = ""
    for mode, lab in (("new", "our fix"), ("old", "Forge's filter")):
        g = w = cast = acts = ms = errs = 0; turns = []
        for f in glob.glob(f"out/{d}_{mode}_*.log"):
            use = None
            for l in open(f, errors="replace"):
                if l.startswith("USEP\t") and l.split("\t")[1] == d:
                    use = l
                m = re.match(r"G\d+ winner=(\S+) turn=\d+ \(round [\d.]+\) (\d+)ms", l)
                if m:
                    g += 1; w += m.group(1) == d; ms += int(m.group(2))
                    if use:
                        for e in use.rstrip("\n").split("\t")[2:]:
                            name, t, a = e.rsplit("~", 2)
                            if name.split(" // ")[0] == cmd.split(" // ")[0]:
                                if t != "-": cast += 1; turns.append(int(t))
                                acts += int(a)
                    use = None
        for f in glob.glob(f"out/{d}_{mode}_*.err"):
            errs += sum(1 for l in open(f, errors="replace") if "Exception" in l)
        if g:
            L.append(f"| {d} | {cmd} | {lab} | {g} | {100 * w / g:.0f} | {100 * cast / g:.0f}% | {sum(turns) / len(turns) if turns else 0:.1f} | {acts / g:.1f} | {ms / g / 1000:.0f} | {errs} |")
# diagnostics: a sample of what the logs hold for the first deck (players named in USEP lines, one line)
for f in sorted(glob.glob("out/*_new_0.log"))[:1]:
    us = [l for l in open(f, errors="replace") if l.startswith(("USEP", "POD", "SEENP"))][:6]
    L.append("\nSample " + f + ":\n```\n" + "".join(x[:300] + ("\n" if not x.endswith("\n") else "") for x in us) + "```")
for f in sorted(glob.glob("out/*_new_0.err"))[:1]:
    L.append("Errors " + f + ":\n```\n" + "".join([l for l in open(f, errors="replace") if "Exception" in l][:5]) + "```")
txt = "\n".join(L); print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt + "\n")
