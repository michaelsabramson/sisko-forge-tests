#!/bin/bash
# Decrypt downloaded runner logs (scripts/packout.sh) in place: out/<artifact>/out.tar.enc -> out/<artifact>/...
n=0
for f in $(find out -name out.tar.enc 2>/dev/null); do
  d=$(dirname "$f")
  if [ -z "${LOG_KEY:-}" ]; then echo "unpackout: $f is encrypted but LOG_KEY is not set"; continue; fi
  openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LOG_KEY -in "$f" | tar xzf - -C "$d" && rm -f "$f" && n=$((n + 1))
done
echo "unpackout: $n encrypted saves opened"
