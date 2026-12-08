"""Queue a top-up ladder for newly added private decks: arms for the new decks only, pods drawn from every EDH deck in the
backend, every seat recorded, stop once each new deck's typical card is within ±target.
    python3 scripts/queue_topup.py EDH-Atraxa-1 EDH-Atraxa-3 ...   (run with backend/ checked out)"""
import glob, json, os, sys, time
new = sys.argv[1:]
pool = sorted(os.path.basename(f)[:-4] for f in glob.glob("backend/decks/EDH-*.dck"))
miss = [d for d in new if d not in pool]
if miss: sys.exit(f"not in backend/decks: {miss}")
t = time.gmtime()
q = {"mode": "ladder", "record_all": True, "target_ci": 3.0, "focus": new, "decks": pool,
     "name": f"EDHREC top-up {time.strftime('%Y-%m-%d %H%M', t)}: {len(new)} new decks against the {len(pool)}-deck pool, every seat recorded",
     "minutes": 120, "shards": 38, "submitted": time.strftime('%Y-%m-%dT%H:%M:%S+00:00', t)}
p = f"queue/{time.strftime('%Y%m%d-%H%M%S', t)}-edhrec-topup.json"
json.dump(q, open(p, "w"), indent=1); print(p)
