#!/bin/bash
# Decision tests, one runner's share (decisions.yml; EXPERIMENTS.md layer 2).
#   scripts/decisions.sh MODE STATES ITEM SHARDS MINUTES SEEDBASE      (ARMS in the environment, from the plan job)
#   capture:   ITEM = tested deck; plays MINUTES of baseline games against the database field, saving decision points
#   reference: ITEM = shard; replays this shard's decision points 3 times with the reference arm -> dout/ref.tsv
#   test:      ITEM = shard; replays them once with every arm -> dout/<arm>.tsv
set -u
MODE=$1; STATES=$2; ITEM=$3; SHARDS=$4; MIN=$5; SB=$6
JVM="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods $(grep -v '^#' scripts/ai_flags.txt)"
mkdir -p dout out/calib/values
arm() { echo "$ARMS" | jq -r ".[$1].$2"; }
if [ "$MODE" = capture ]; then
  D=$ITEM; R=$(arm 0 ref | tr '/' '_')
  X0=$(python3 -c "import json,os;x=json.load(open('backend/games/exclude.json')).get('*',{}) if os.path.exists('backend/games/exclude.json') else {};print(' '.join(set(x.get('hold_out',[]))|set(x.get('skip_decks',[]))))")
  OPP=$(ls backend/decks | grep -E '^(EDH|TD|ARC)-.*\.dck$' | sed 's/\.dck$//' | grep -vxF -f <(printf '%s\n' $X0 "$D") | shuf -n 120 --random-source=<(yes $SB) | sed 's#^#decks/ref/#;s#$#.dck#' | tr '\n' ' ')
  TD=decks/$D.dck; [ -f $TD ] || TD=decks/ref/$D.dck
  for p in 0 1 2 3; do
    timeout ${MIN}m java $JVM -Dsisko.dumpStates=dout/states -Dsisko.dumpRate=0.06 -Daudit=$D -Dstart=$((p*1000)) "-Dstrat=$D=@audit" -cp "eng-$R/runner:eng-$R/lib/*" Run forge-$R/forge-gui/res 100000 $((SB+p)) 900 nolog $TD $OPP > dout/cap_$p.log 2>dout/cap_$p.err &
  done; wait
  echo "captured $(ls dout/states 2>/dev/null | wc -l) decision points for $D"; exit 0
fi
ALL=($(ls backend/decisions/$STATES/states/*.state | sort))
MINE=(); for i in "${!ALL[@]}"; do [ $((i % SHARDS)) -eq $ITEM ] && MINE+=("${ALL[$i]}"); done
[ -n "${LIMIT:-}" ] && [ "$LIMIT" -gt 0 ] && MINE=("${MINE[@]:0:$LIMIT}")   # a quick check on a few points
echo "shard $ITEM: ${#MINE[@]} of ${#ALL[@]} decision points"
REP=1; [ "$MODE" = reference ] && REP=3
for i in $(seq 0 $(( $(echo "$ARMS" | jq length) - 1 ))); do
  NAME=$(arm $i name); R=$(arm $i ref | tr '/' '_'); FL=$(arm $i flags)
  for p in 0 1 2 3; do   # 4 processes, every 4th decision point each
    PART=(); for j in "${!MINE[@]}"; do [ $((j % 4)) -eq $p ] && PART+=("${MINE[$j]}"); done
    [ ${#PART[@]} -eq 0 ] && continue
    java $JVM $FL -Ddec.repeat=$REP -cp "eng-$R/runner:eng-$R/lib/*" Decision forge-$R/forge-gui/res dout/${NAME}_$p.tsv "${PART[@]}" > dout/${NAME}_$p.log 2>dout/${NAME}_$p.err &
  done; wait
  cat dout/${NAME}_*.tsv > dout/$NAME.tsv 2>/dev/null; rm -f dout/${NAME}_*.tsv
  E=$(cut -f2 dout/$NAME.tsv | grep -c '^ERROR$'); echo "$NAME: $E errors"; [ "$E" -gt 0 ] && { cut -f3 dout/$NAME.tsv | grep '^error' | sort | uniq -c | sort -rn | head -5; grep -a -m1 -A25 "decision point" dout/${NAME}_*.err | head -40; }
  echo "$NAME: $(wc -l < dout/$NAME.tsv) replays"
done
