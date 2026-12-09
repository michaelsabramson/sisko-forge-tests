#!/bin/bash
# What a runner uploads (upload/): its game logs encrypted with the LOG_KEY secret, so the public repo's artifacts are
# useless to anyone without the key (scripts/unpackout.sh reverses it). Without the key the logs go up as they are.
rm -rf upload; mkdir -p upload
SRC=out
# database runs: only the lines the tally reads (scripts/trimlogs.py); their full logs outgrow the tally job's disk
if [ -f tests/request.json ] && jq -e '.record_all' tests/request.json >/dev/null 2>&1; then
  rm -rf trimmed && python3 scripts/trimlogs.py out trimmed && SRC=trimmed
fi
if [ -n "${LOG_KEY:-}" ]; then
  tar czf - -C "$SRC" . 2>/dev/null | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:LOG_KEY -out upload/out.tar.enc
else
  cp -al "$SRC"/. upload/ 2>/dev/null || cp -a "$SRC"/. upload/
fi
true
