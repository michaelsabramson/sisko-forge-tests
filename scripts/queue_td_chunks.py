"""Run the one-time TopDeck pull (backend/decks/TD-*.dck) through the database as fully random pods over the WHOLE pool
(every EDH- and TD- deck), every seat recorded. Each chunk is a time-capped ladder whose fixed seat cycles through its
share of the TD decks (so every deck is guaranteed games) while the other three seats are drawn at random from all
decks (opponents_all). No per-run stop rule: a deck's values come from all its games across runs (scripts/combine_db.py).
Chunk files go to queue/paused/; move them into queue/ to start.
    python3 scripts/queue_td_chunks.py [chunks=6] [minutes=110]   (run with backend/ checked out)"""
import glob, json, os, random, sys, time
n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
mins = int(sys.argv[2]) if len(sys.argv) > 2 else 110
td = sorted(os.path.basename(f)[:-4] for f in glob.glob("backend/decks/TD-*.dck"))
pool = sorted(os.path.basename(f)[:-4] for f in glob.glob("backend/decks/EDH-*.dck")) + td
random.Random(20261208).shuffle(td)
t = time.gmtime(); stamp = time.strftime('%Y%m%d-%H%M%S', t)
os.makedirs("queue/paused", exist_ok=True)
for f in glob.glob("queue/paused/*-td-chunk-*.json"): os.remove(f)
for i in range(n):
    part = sorted(td[i::n])
    q = {"mode": "ladder", "record_all": True, "focus": part, "decks": pool, "opponents_all": True, "focus_ranks_only": True,
         "name": f"TopDeck database chunk {i + 1} of {n}: {len(part)} decks in random pods from the whole {len(pool)}-deck pool, every seat recorded",
         "minutes": mins, "shards": 38, "submitted": time.strftime('%Y-%m-%dT%H:%M:%S+00:00', t)}
    p = f"queue/paused/{stamp}-td-chunk-{i + 1:02d}.json"
    json.dump(q, open(p, "w"), indent=1); print(p, len(part))
