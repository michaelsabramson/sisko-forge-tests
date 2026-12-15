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
for k in ("id", "question", "baseline", "variants", "decks"):
    if k not in s: fail(f"missing '{k}'")
if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{3,80}", s["id"]): fail("id: lower-case letters, digits, dots and dashes")
if os.path.basename(path) != s["id"] + ".json": fail(f"file name must be {s['id']}.json")
if not isinstance(s["variants"], list) or not 1 <= len(s["variants"]) <= 3: fail("variants: 1 to 3 (4 arms per runner)")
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
    arms.append({"name": "base" if i == 0 else f"v{i}", "label": a["label"], "ref": a["ref"], "flags": flags})
if len({a["label"] for a in arms}) != len(arms): fail("arm labels must differ")
if len({(a["ref"], a["flags"]) for a in arms}) != len(arms): fail("two arms are identical (same ref and flags)")

design = s.get("design", "tested-deck")
if design not in ("tested-deck", "even-table"): fail("design: 'tested-deck' (default) or 'even-table'")
if design == "even-table":
    # every seat plays the arm's AI: lookahead is set with -Dsisko.oppMc (with no fixed deck, every seat is an "opponent")
    if s["decks"] != "database": fail("even-table: decks must be 'database' (pods are drawn from the database pool)")
    for a in arms:
        if "-Dsisko.mc=" in a["flags"]: fail(f"even-table, arm {a['label']}: use -Dsisko.oppMc (every seat), not -Dsisko.mc")
    runners = int(s.get("runners", 20))
    if not 1 <= runners <= 40: fail("runners: 1 to 40")
    decks = [f"shard{i}" for i in range(runners)]
sets = json.load(open("bench/sets.json"))
if design == "even-table":
    pass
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
lines = [f"id={s['id']}", f"design={design}", f"minutes={mins}", "decks=" + json.dumps(decks), "refs=" + json.dumps(refs), "arms=" + json.dumps(arms)]
if out:
    open(out, "a").write("\n".join(lines) + "\n")
print("\n".join(lines))
