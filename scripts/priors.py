"""Card-value database for future priors: every finished Rank adds one row per card to cache/priors.jsonl.
A row is what that Rank measured for the card in that deck: its centred change in win rate when seen, the 95% interval
half-width, games seen and played, plus what the value depends on (commander, engine version, opponent pool, bracket).
Not used to score anything yet: once enough decks are ranked it is checked by predicting each deck's card values from
the other decks only (see IDEAS.md). Lands are stored but flagged: their value mostly reflects the deck's land count."""
import json, os, re

PATH = "cache/priors.jsonl"
BACKEND = "backend"   # private repo checkout (scripts/backend.sh): when present, each run gets its own file there instead


def safe(run):
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', run)


def commander(deck):
    p = f"decks/{deck}.dck" if os.path.exists(f"decks/{deck}.dck") else f"decks/ref/{deck}.dck"
    sec, out = None, []
    try:
        for l in open(p):
            l = l.strip()
            if l.startswith('['): sec = l.strip('[]').lower(); continue
            m = re.match(r'^(\d+)\s+(.+)$', l)
            if m and sec == 'commander': out.append(m.group(2).split('|')[0].strip())
    except FileNotFoundError:
        pass
    return out


def record(deck, rows, games, run, finished, engine, opponents, bracket="3", lands=None):
    """Append one Rank's card values. Replaces any rows already stored for the same run (re-aggregation)."""
    old, path = [], PATH
    if os.path.isdir(f"{BACKEND}/.git"):
        os.makedirs(f"{BACKEND}/priors", exist_ok=True); path = f"{BACKEND}/priors/{safe(run)}.jsonl"   # one file per run: no merge conflicts
    elif os.path.exists(PATH):
        old = [l for l in open(PATH) if json.loads(l).get("run") != run]
    cmd = commander(deck)
    with open(path, "w") as fh:
        fh.writelines(old)
        for r in rows:
            fh.write(json.dumps({"card": r["card"], "deck": deck, "commander": cmd, "value": r["diff"], "ci": r.get("ci"),
                                 "seen": r.get("seen"), "games": games, "land": (r["card"] in lands) if lands is not None else None,
                                 "engine": engine, "pool": sorted(opponents), "bracket": bracket, "run": run,
                                 "finished": finished}, separators=(',', ':')) + "\n")
