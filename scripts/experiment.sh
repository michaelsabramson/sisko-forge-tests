#!/bin/bash
# Experiment runner (EXPERIMENTS.md): one tested deck, every arm on the same seeds, MIN minutes.
#   ARMS (JSON from experiment_plan.py) in the environment; engines in eng-<ref>/{lib,runner} (experiment.yml).
#   scripts/experiment.sh SEEDBASE MIN DECK
# Card data: forge-<ref>/forge-gui/res (each engine its own). Logs: out/<arm>_<deck>_<process>.log. 4 processes per runner, split evenly between arms (4 arms: 1 each; 2 arms: 2).
set -u
SB=$1; MIN=$2; D=$3
ITEM=$D
D=${D%@*}   # blanking design: <deck>@<k> = the k-th runner of that deck (its own seeds)
if [[ "$D" =~ ^s([0-9]+)-(.+)$ ]] && [ -n "${SWAPS:-}" ]; then
  # card-swap design: item s<i>-<deck>; the swapped copy has every card of swap i replaced by the replacement card, same deck name
  SI=${BASH_REMATCH[1]}; D=${BASH_REMATCH[2]}
fi
GT=900
BASE="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods $(grep -v '^#' scripts/ai_flags.txt)"
mkdir -p out/calib/values
[ -d backend/decks ] || { echo "experiment: backend decks missing (the database field needs them)"; exit 1; }
# the field: 120 database-pool lists from the seed (same for every arm and process on this runner), tested deck excluded
X0=$(python3 -c "import json,os;x=json.load(open('backend/games/exclude.json')).get('*',{}) if os.path.exists('backend/games/exclude.json') else {};print(' '.join(set(x.get('hold_out',[]))|set(x.get('skip_decks',[]))))")
OPP=$(ls backend/decks | grep -E '^(EDH|TD|ARC)-.*\.dck$' | sed 's/\.dck$//' | grep -vxF -f <(printf '%s\n' $X0 "$D") | shuf -n 120 --random-source=<(yes $SB) | sed 's#^#decks/ref/#;s#$#.dck#' | tr '\n' ' ')
mkdir -p out; echo "database pool, $(echo $OPP | wc -w) opponents" | tee out/field_$ITEM.txt
TD=decks/$D.dck; [ -f $TD ] || TD=decks/ref/$D.dck
TDS=$TD
if [ -n "${SI:-}" ]; then
  TDS=out/swapped_$D.dck
  python3 - "$TD" "$TDS" "$SI" <<'PY'
import json, os, re, sys
src, dst, si = sys.argv[1], sys.argv[2], int(sys.argv[3]); cards = set(json.loads(os.environ["SWAPS"])[si]); n = 0; out = []
rep = os.environ.get("REPLACEMENT") or "Test Blank"   # the neutral card (no type, cannot be cast); Wastes was used before Dec 16, 2026
sec = ""
for l in open(src, errors="replace"):
    t = l.rstrip("\n")
    if t.startswith("["): sec = t
    m = re.match(r"^(\d+) (.+?)(\|.*)?$", t)
    if sec.lower() == "[main]" and m and m.group(2) in cards:
        out.append(f"{m.group(1)} {rep}"); n += int(m.group(1)); continue
    out.append(t)
open(dst, "w").write("\n".join(out) + "\n"); print(f"swapped {n} cards for {rep} in {src}")
PY
fi
N=$(echo "$ARMS" | jq length); P=$((2 / N)); [ $P -lt 1 ] && P=1   # 2 game processes per runner (Dec 25, 2026; was 4): same games per hour, each game ~2x faster in wall time
for i in $(seq 0 $((N-1))); do
  NAME=$(echo "$ARMS" | jq -r ".[$i].name"); REF=$(echo "$ARMS" | jq -r ".[$i].ref" | tr '/' '_'); FL=$(echo "$ARMS" | jq -r ".[$i].flags")
  DECK=$TD; [ "$(echo "$ARMS" | jq -r ".[$i].swap")" = true ] && DECK=$TDS
  for p in $(seq 0 $((P-1))); do
    RES=forge-$REF/forge-gui/res
    timeout -k 60s ${MIN}m java $BASE -Dsisko.nolog=true $FL -Daudit=$D -Dstart=$((p*1000)) "-Dstrat=$D=@audit" -cp "eng-$REF/runner:eng-$REF/lib/*" Run $RES 100000 $((SB+p)) $GT nolog $DECK $OPP > out/${NAME}_${ITEM}_$p.log 2>out/${NAME}_${ITEM}_$p.err &
  done
done; wait
true
