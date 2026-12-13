"""Queue a top-up ladder for newly added private decks (EDH- or TD-): the new decks take the fixed seat, the other three
seats are drawn at random from the WHOLE database pool (every EDH- and TD- deck, opponents_all), every seat recorded,
stop once each new deck's typical card is within ±target. Same field as the TopDeck chunks, so new decks land on the
same scale as everything else.
    python3 scripts/queue_topup.py EDH-Atraxa-1 EDH-Atraxa-3 ...   (run with backend/ checked out)"""
import glob, json, os, sys, time
new = sys.argv[1:]
pool = sorted(os.path.basename(f)[:-4] for f in glob.glob("backend/decks/EDH-*.dck") + glob.glob("backend/decks/TD-*.dck") + glob.glob("backend/decks/ARC-*.dck"))
_x = json.load(open("backend/games/exclude.json")).get("*", {}) if os.path.exists("backend/games/exclude.json") else {}
pool = [d for d in pool if d not in set(_x.get("hold_out", [])) | set(_x.get("skip_decks", []))]   # held out (cEDH-style, joke builds) and rejected decks stay out (Dec 13, 2026)   # real lists only: synthetic lists left the pool 2026-12-10
miss = [d for d in new if d not in pool]
if miss: sys.exit(f"not in backend/decks: {miss}")
t = time.gmtime()
q = {"mode": "ladder", "record_all": True, "target_ci": 3.0, "focus": new, "decks": pool, "opponents_all": True, "with_lab": True, "focus_ranks_only": True,
     "name": f"Database top-up {time.strftime('%Y-%m-%d %H%M', t)}: {len(new)} new decks against the {len(pool)}-deck pool, every seat recorded",
     "minutes": 120, "shards": 38, "submitted": time.strftime('%Y-%m-%dT%H:%M:%S+00:00', t)}
p = f"queue/{time.strftime('%Y%m%d-%H%M%S', t)}-db-topup.json"
json.dump(q, open(p, "w"), indent=1); print(p)
