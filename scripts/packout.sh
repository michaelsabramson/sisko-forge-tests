#!/bin/bash
# What a runner uploads (upload/): its game logs encrypted with the LOG_KEY secret, so the public repo's artifacts are
# useless to anyone without the key (scripts/unpackout.sh reverses it). Without the key the logs go up as they are.
rm -rf upload; mkdir -p upload
SRC=out
# database runs: only the lines the tally reads (scripts/trimlogs.py); their full logs outgrow the tally job's disk
if [ -f tests/request.json ] && jq -e '.record_all' tests/request.json >/dev/null 2>&1; then
  # grep/tail, not Python: a 2-hour build runner's raw logs run to gigabytes (mostly .err), and the Python trimmer took
  # minutes per checkpoint, which stretched build runs by an hour (2026-12-09)
  rm -rf trimmed && mkdir -p trimmed
  (cd out && find . -type d) | while read -r d; do mkdir -p "trimmed/$d"; done
  (cd out && find . -type f) | while read -r f; do
    case "$(basename "$f")" in
      arm*.log) grep -aE '^(RSEED |POD |G[0-9]|USE	|USEP	|TOP |SEEN	|SEENP	|HAND	|HANDP	|DEALP	|SEAT6	|LIB	|DEAL	|HOLD	|CTR	|CTRO	|STAKES |CRASH	|PLACE |FORCE |EARLY |SLOW |OFF |STRAT |PACTEXIT|DETCAL|MCSTAT|CMDR	)' "out/$f" > "trimmed/$f" ;;
      arm*.err) { grep -aE '^(DETCAL|MCSTAT)' "out/$f"; tail -n 200 "out/$f"; } > "trimmed/$f" ;;
      *) cp "out/$f" "trimmed/$f" ;;
    esac
  done
  echo "trimlogs: $(du -sm out | cut -f1) MB -> $(du -sm trimmed | cut -f1) MB"
  SRC=trimmed
fi
if [ -n "${LOG_KEY:-}" ]; then
  tar czf - -C "$SRC" . 2>/dev/null | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:LOG_KEY -out upload/out.tar.enc
else
  cp -al "$SRC"/. upload/ 2>/dev/null || cp -a "$SRC"/. upload/
fi
true
