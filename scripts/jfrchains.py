"""Top call chains (self frame <- 4 callers) from `jfr print --events jdk.ExecutionSample` on stdin, with line numbers,
to see exactly where the hot methods are called from (replay.yml profiling)."""
import re, sys
from collections import Counter
chains = Counter(); n = 0; frames = None
for line in sys.stdin:
    if 'stackTrace = [' in line: frames = []; continue
    if frames is None: continue
    s = line.strip()
    if s.startswith(']') or s == '...':
        if frames:
            n += 1; chains[' <- '.join(frames[:int(__import__('os').environ.get('DEPTH','5'))])] += 1
        frames = None; continue
    m = re.match(r'([\w.$<>]+)\(.*?line:\s*(\d+)', s)
    if m: frames.append(f"{m.group(1).replace('forge.game.','').replace('forge.ai.','ai.')}:{m.group(2)}")
print(f"CHAINS: {n} samples")
for c, k in chains.most_common(40):
    print(f"{100*k/n:5.1f}%  {c}")
