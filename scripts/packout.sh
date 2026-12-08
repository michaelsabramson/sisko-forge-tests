#!/bin/bash
# What a runner uploads (upload/): its game logs encrypted with the LOG_KEY secret, so the public repo's artifacts are
# useless to anyone without the key (scripts/unpackout.sh reverses it). Without the key the logs go up as they are.
rm -rf upload; mkdir -p upload
if [ -n "${LOG_KEY:-}" ]; then
  tar czf - -C out . 2>/dev/null | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:LOG_KEY -out upload/out.tar.enc
else
  cp -al out/. upload/ 2>/dev/null || cp -a out/. upload/
fi
true
