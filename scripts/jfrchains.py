"""Top call chains (self frame <- 4 callers) from `jfr print --events jdk.ExecutionSample` on stdin, with line numbers,
to see exactly where the hot methods are called from (replay.yml profiling)."""
import re, sys
from collections import Counter
import os
FOCUS = os.environ.get('FOCUS', '')   # regex: also count, for samples inside a matching frame, the game/AI code that called it
callers = Counter(); nf = 0
chains = Counter(); n = 0; frames = None
for line in sys.stdin:
    if 'stackTrace = [' in line: frames = []; continue
    if frames is None: continue
    s = line.strip()
    if s.startswith(']') or s == '...':
        if frames:
            n += 1; chains[' <- '.join(frames[:int(__import__('os').environ.get('DEPTH','5'))])] += 1
            if FOCUS:
                hit = [i for i, f in enumerate(frames) if re.search(FOCUS, f)]
                if hit:
                    nf += 1; up = frames[hit[-1] + 1:]
                    outside = [f for f in up if not f.startswith(('java.', 'com.google.', 'forge.card.', 'forge.util.', 'forge.StaticData', 'jdk.'))]
                    callers[' <- '.join(outside[:4]) or '(beyond stack depth)'] += 1
        frames = None; continue
    m = re.match(r'([\w.$<>]+)\(.*?line:\s*(\d+)', s)
    if m: frames.append(f"{m.group(1).replace('forge.game.','').replace('forge.ai.','ai.')}:{m.group(2)}")
print(f"CHAINS: {n} samples")
for c, k in chains.most_common(40):
    print(f"{100*k/n:5.1f}%  {c}")
if FOCUS:
    print(f"FOCUS {FOCUS}: {nf} samples ({100*nf/max(1,n):.1f}%), called from:")
    for c, k in callers.most_common(25):
        print(f"{100*k/max(1,n):5.1f}%  {c}")
