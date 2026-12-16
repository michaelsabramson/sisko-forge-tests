"""Experiment plan (EXPERIMENTS.md): validate a spec and print the GitHub outputs the workflow needs.
    python3 scripts/experiment_plan.py experiments/<id>.json   [--check: validate only, no outputs]
Outputs (to $GITHUB_OUTPUT): decks (JSON list, one runner each), refs (JSON list of distinct branches to build), arms
(JSON list of {name, label, ref, flags}), id."""
import json, os, re, subprocess, sys

def fail(msg):
    print(f"experiment spec error: {msg}", file=sys.stderr); sys.exit(1)

path = sys.argv[1]
try:
    s = json.load(open(path))
except Exception as e:
    fail(f"{path}: {e}")
if s.get("design") == "blanking":
    # every tested deck: the same games with and without a random share of its spells blanked in their own slots
    for k in ("ref", "decks"):
        if k not in s: fail(f"blanking: missing '{k}'")
    frac = float(s.get("frac", 0.1))
    if not 0.02 <= frac <= 0.3: fail("blanking: frac between 0.02 and 0.3")
    pf = s.get("pilot_flags", "")
    if s.get("reached"):
        # one arm plays every game twice from the same seed: full deck, then a share of the spells that game reached blanked
        # (runner -Dsisko.blankReached; exact pairs need a deterministic pilot, so rules only unless pilot_flags say otherwise)
        pf = pf or "-Dsisko.mc=off"
        cnt = int(s.get("count", 0))
        if cnt < 0 or cnt > 10: fail("blanking: count 0 (use frac) to 10")
        what = f"{cnt} reached spell{'s' if cnt > 1 else ''}" if cnt else f"{round(100 * frac)}% of the reached spells"
        s["baseline"] = {"label": f"full deck, then {what} blanked (same seed)", "ref": s["ref"],
                         "flags": (pf + f" -Dsisko.blankReached={frac}" + (f" -Dsisko.blankCount={cnt}" if cnt else "")).strip()}
        s["variants"] = []
    else:
        s["baseline"] = {"label": "full deck", "ref": s["ref"], "flags": pf}
        s["variants"] = [{"label": f"{round(100 * frac)}% of spells blanked", "ref": s["ref"], "flags": (pf + f" -Dsisko.blankFrac={frac}").strip()}]
    rpd = int(s.get("runners_per_deck", 1))
    if not 1 <= rpd <= 20: fail("blanking: runners_per_deck 1 to 20")
    if rpd > 1: s["decks"] = [f"{d}@{k}" for d in s["decks"] for k in range(rpd)]
if s.get("design") == "card-swap":
    # pilots x {with the cards, cards swapped for Wastes}: 4 arms, every tested deck
    for k in ("pilots", "swaps", "ref"):
        if k not in s: fail(f"card-swap: missing '{k}'")
    if len(s["pilots"]) != 2: fail("card-swap: exactly 2 pilots")
    P0, P1 = s["pilots"]
    s["baseline"] = {"label": f"{P0['label']}, with the cards", "ref": s["ref"], "flags": P0.get("flags", "")}
    s["variants"] = [{"label": f"{P0['label']}, cards swapped out", "ref": s["ref"], "flags": P0.get("flags", ""), "swap": True},
                     {"label": f"{P1['label']}, with the cards", "ref": s["ref"], "flags": P1.get("flags", "")},
                     {"label": f"{P1['label']}, cards swapped out", "ref": s["ref"], "flags": P1.get("flags", ""), "swap": True}]
    s["decks"] = [f"s{i}-{d}" for i, w in enumerate(s["swaps"]) for d in w["decks"]]
    for w in s["swaps"]:
        if not w.get("label") or not w.get("cards") or not w.get("decks"): fail("card-swap: every swap needs label, cards, decks")
for k in ("id", "question", "baseline", "variants", "decks"):
    if k not in s: fail(f"missing '{k}'")
if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{3,80}", s["id"]): fail("id: lower-case letters, digits, dots and dashes")
if os.path.basename(path) != s["id"] + ".json": fail(f"file name must be {s['id']}.json")
if not isinstance(s["variants"], list) or not (0 if s.get("reached") else 1) <= len(s["variants"]) <= 3: fail("variants: 1 to 3 (4 arms per runner)")
if s.get("field", "database") != "database": fail("field: only 'database' (EXPERIMENTS.md: the design does not change per test)")
mins = int(s.get("minutes", 60))
if not 10 <= mins <= 120: fail("minutes: 10 to 120")

arms = []
for i, a in enumerate([s["baseline"]] + s["variants"]):
    for k in ("label", "ref"):
        if not a.get(k): fail(f"arm {i}: missing '{k}'")
    flags = a.get("flags", "")
    if re.search(r"[;&|`$<>\\\"']", flags): fail(f"arm {a['label']}: flags may hold only -D/-X options")
    if any(not f.startswith(("-D", "-X")) for f in flags.split()): fail(f"arm {a['label']}: flags must start with -D or -X")
    arms.append({"name": "base" if i == 0 else f"v{i}", "label": a["label"], "ref": a["ref"], "flags": flags, "swap": bool(a.get("swap"))})
if len({a["label"] for a in arms}) != len(arms): fail("arm labels must differ")
if len({(a["ref"], a["flags"], a["swap"]) for a in arms}) != len(arms): fail("two arms are identical (same ref, flags and deck)")

design = s.get("design", "tested-deck")
if design not in ("tested-deck", "even-table", "card-swap", "blanking"): fail("design: 'tested-deck' (default), 'even-table', 'card-swap' or 'blanking'")
if design == "even-table":
    # every seat plays the arm's AI: lookahead is set with -Dsisko.oppMc (with no fixed deck, every seat is an "opponent")
    if s["decks"] != "database": fail("even-table: decks must be 'database' (pods are drawn from the database pool)")
    for a in arms:
        if "-Dsisko.mc=" in a["flags"]: fail(f"even-table, arm {a['label']}: use -Dsisko.oppMc (every seat), not -Dsisko.mc")
    runners = int(s.get("runners", 20))
    if not 1 <= runners <= 40: fail("runners: 1 to 40")
    decks = [f"shard{i}" for i in range(runners)]
sets = json.load(open("bench/sets.json"))
if design in ("even-table", "card-swap"):
    if design == "card-swap": decks = s["decks"]
elif isinstance(s["decks"], str):
    if s["decks"] not in sets or s["decks"].startswith("_"): fail(f"decks: unknown set '{s['decks']}' (bench/sets.json)")
    decks = sets[s["decks"]]["decks"]
else:
    decks = list(s["decks"])
if not decks or len(decks) > 40: fail("decks: 1 to 40 tested decks (or runners)")

refs = sorted({a["ref"] for a in arms})
if os.environ.get("GITHUB_ACTIONS"):
    for r in refs:
        if subprocess.run(["git", "rev-parse", "--verify", "-q", f"origin/{r}"], capture_output=True).returncode:
            fail(f"ref '{r}' does not exist on the remote")

if "--check" in sys.argv:
    print(f"ok: {s['id']}: {len(arms)} arms, {len(decks)} tested decks, refs {refs}"); sys.exit(0)
out = os.environ.get("GITHUB_OUTPUT")
lines = [f"id={s['id']}", f"design={design}", f"replacement={s.get('replacement', 'Test Blank')}", "swaps=" + json.dumps([w["cards"] for w in s.get("swaps", [])]), f"minutes={mins}", "decks=" + json.dumps(decks), "refs=" + json.dumps(refs), "arms=" + json.dumps(arms)]
if out:
    open(out, "a").write("\n".join(lines) + "\n")
print("\n".join(lines))
