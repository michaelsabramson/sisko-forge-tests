#!/bin/bash
# Experiment runner, even-table design (EXPERIMENTS.md): pods of 4 decks drawn at random from the database pool, every
# seat on the arm's AI (as in the database build: -Dfixed=0, so every seat uses -Dsisko.oppMc), MIN minutes.
#   ARMS (JSON) in the environment; engines in eng-<ref>/{lib,runner}; card data in forge-<ref>/.
#   scripts/experiment_even.sh SEEDBASE MIN SHARD
# Every arm on this runner plays the same pods (same 121 decks, same seeds). Logs: out/<arm>_shard<SHARD>_<process>.log
set -u
SB=$1; MIN=$2; SH=$3
BASE="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods $(grep -v '^#' scripts/ai_flags.txt)"
mkdir -p out/calib/values
[ -d backend/decks ] || { echo "experiment: backend decks missing"; exit 1; }
X0=$(python3 -c "import json,os;x=json.load(open('backend/games/exclude.json')).get('*',{}) if os.path.exists('backend/games/exclude.json') else {};print(' '.join(set(x.get('hold_out',[]))|set(x.get('skip_decks',[]))))")
POOL=$(ls backend/decks | grep -E '^(EDH|TD|ARC)-.*\.dck$' | sed 's/\.dck$//' | grep -vxF -f <(printf '%s\n' $X0) | shuf -n 121 --random-source=<(yes $SB) | sed 's#^#decks/ref/#;s#$#.dck#' | tr '\n' ' ')
echo "even table: database pool, $(echo $POOL | wc -w) decks on this runner" | tee out/field_shard$SH.txt
N=$(echo "$ARMS" | jq length); P=$((4 / N)); [ $P -lt 1 ] && P=1
for i in $(seq 0 $((N-1))); do
  NAME=$(echo "$ARMS" | jq -r ".[$i].name"); REF=$(echo "$ARMS" | jq -r ".[$i].ref" | tr '/' '_'); FL=$(echo "$ARMS" | jq -r ".[$i].flags")
  for p in $(seq 0 $((P-1))); do
    RES=forge-$REF/forge-gui/res
    timeout -k 60s ${MIN}m java $BASE -Dfixed=0 -Dfull=true $FL -Dstart=$((p*1000)) -cp "eng-$REF/runner:eng-$REF/lib/*" Run $RES 100000 $((SB+p)) 900 nolog $POOL > out/${NAME}_shard${SH}_$p.log 2>out/${NAME}_shard${SH}_$p.err &
  done
done; wait
true
