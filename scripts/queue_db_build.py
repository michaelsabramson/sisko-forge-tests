"""Initial database build: fully random 4-player pods over the whole pool (every EDH- and TD- deck), every seat recorded.
Every game seats four decks drawn at random from the whole pool (shard.sh random_seats, Run -Dfixed=0),
so no deck is favoured and coverage stays even however many runs finish. No per-run Ranks or stop rule: each deck's card
values come from all its games across runs (scripts/combine_db.py). New decks after this join by top-up (queue_topup.py:
the new deck in one seat, three random seats from the whole pool). Files go to queue/paused/; move into queue/ to start.
    python3 scripts/queue_db_build.py [runs=6] [minutes=110]   (run with backend/ checked out)"""
import glob, json, os, sys, time
n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
mins = int(sys.argv[2]) if len(sys.argv) > 2 else 110
pool = sorted(os.path.basename(f)[:-4] for f in glob.glob("backend/decks/EDH-*.dck") + glob.glob("backend/decks/TD-*.dck") + glob.glob("backend/decks/ARC-*.dck"))
_x = json.load(open("backend/games/exclude.json")).get("*", {}) if os.path.exists("backend/games/exclude.json") else {}
pool = [d for d in pool if d not in set(_x.get("hold_out", [])) | set(_x.get("skip_decks", []))]   # held out (cEDH-style, joke builds) and rejected decks stay out (Dec 13, 2026)   # real lists only: synthetic lists left the pool 2026-12-10
t = time.gmtime(); stamp = time.strftime('%Y%m%d-%H%M%S', t)
os.makedirs("queue/paused", exist_ok=True)
for i in range(n):
    q = {"mode": "ladder", "record_all": True, "decks": pool, "opponents_all": True, "with_lab": True, "random_seats": True, "fresh": True,
         "name": f"Database build {i + 1} of {n}: random pods from the whole {len(pool)}-deck pool, every seat recorded",
         "minutes": mins, "shards": 38, "submitted": time.strftime('%Y-%m-%dT%H:%M:%S+00:00', t)}
    p = f"queue/paused/{stamp}-db-build-{i + 1:02d}.json"
    json.dump(q, open(p, "w"), indent=1); print(p)
