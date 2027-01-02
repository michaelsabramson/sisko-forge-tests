#!/bin/bash
# Decrypt downloaded runner logs (scripts/packout.sh) in place: out/<artifact>/out.tar.enc -> out/<artifact>/...
# Jan 2, 2027: one shard of a big run saved 144 MB (compressed) and unpacking filled the runner's disk. Big saves
# (over 40 MB encrypted) list their largest files, and their .err files keep only their first and last 20 MB as they are written
# (stderr is only read for crash tallies); everything else is unpacked as before.
n=0
for f in $(find out -name out.tar.enc 2>/dev/null); do
  d=$(dirname "$f")
  if [ -z "${LOG_KEY:-}" ]; then echo "unpackout: $f is encrypted but LOG_KEY is not set"; continue; fi
  sz=$(stat -c %s "$f")
  if [ "$sz" -gt "${UNPACK_BIG:-40000000}" ]; then
    echo "unpackout: $f is $((sz / 1048576)) MB; largest files:"
    openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LOG_KEY -in "$f" | tar tzvf - 2>/dev/null | sort -k3 -n | tail -4 | awk '{print "  " $3 " " $6}'
    export UD="$d"
    openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LOG_KEY -in "$f" | tar xzf - -C "$d" \
      --to-command='mkdir -p "$UD/$(dirname "$TAR_FILENAME")"; case "$TAR_FILENAME" in *.err) { head -c 20000000; tail -c 20000000; } > "$UD/$TAR_FILENAME";; *) cat > "$UD/$TAR_FILENAME";; esac' \
      && rm -f "$f" && n=$((n + 1))
  else
    openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LOG_KEY -in "$f" | tar xzf - -C "$d" && rm -f "$f" && n=$((n + 1))
  fi
done
df -h / | tail -1 | awk '{print "unpackout: disk free " $4}'
echo "unpackout: $n encrypted saves opened"
