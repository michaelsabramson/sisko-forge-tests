"""Split the one-time TopDeck pull (backend/decks/TD-*.dck) into database ladder chunks: each chunk's decks play pods
among themselves, every seat recorded, stopping once each deck's typical card is within ±target (or at the time cap).
Chunk files go to queue/paused/; move one into queue/ to start it.
    python3 scripts/queue_td_chunks.py [chunks=6] [target=5]   (run with backend/ checked out)"""
import glob, json, os, random, sys, time
n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
target = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
decks = sorted(os.path.basename(f)[:-4] for f in glob.glob("backend/decks/TD-*.dck"))
random.Random(20261208).shuffle(decks)      # mixed commanders and colours in every chunk; fixed seed, reproducible
t = time.gmtime(); stamp = time.strftime('%Y%m%d-%H%M%S', t)
os.makedirs("queue/paused", exist_ok=True)
for i in range(n):
    part = sorted(decks[i::n])
    q = {"mode": "ladder", "record_all": True, "target_ci": target, "decks": part,
         "name": f"TopDeck database chunk {i + 1} of {n}: {len(part)} bracket 3 decks against each other, every seat recorded",
         "minutes": 170, "shards": 38, "submitted": time.strftime('%Y-%m-%dT%H:%M:%S+00:00', t)}
    p = f"queue/paused/{stamp}-td-chunk-{i + 1:02d}.json"
    json.dump(q, open(p, "w"), indent=1); print(p, len(part))
