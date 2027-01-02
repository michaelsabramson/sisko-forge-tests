#!/bin/bash
# Private decks (hand-copied lists kept in the private backend repo, named EDH-*) for test runs in this public repo.
#   stage:  copy backend/decks/*.dck into decks/ref/ (git ignores decks/ref/EDH-*.dck, so they are never committed here)
#   pack:   encrypt the private decks a queued test uses into tests/private-decks.enc (LOG_KEY), committed with the request
#   unpack: decrypt tests/private-decks.enc into decks/ref/ on a runner
case "$1" in
  stage)
    # tutor snapshots (card values, private): backend/values/<deck>.json -> decks/values/ (git-ignored here)
    [ -d backend/values ] && mkdir -p decks/values && cp backend/values/*.json decks/values/ 2>/dev/null && echo "privdecks: $(ls backend/values/*.json | wc -l) tutor snapshots staged"
    [ -d backend/decks ] && cp backend/decks/*.dck decks/ref/ 2>/dev/null; echo "privdecks: $(ls decks/ref/EDH-*.dck decks/ref/TD-*.dck decks/ref/SYN-*.dck decks/ref/ARC-*.dck 2>/dev/null | wc -l) private decks staged" ;;
  pack)
    rm -f tests/private-decks.enc tests/tutor-values.enc
    # tutor snapshots of the decks at the table, encrypted with the request (the runners can't read the backend)
    vals=""; for n in $(jq -r '[.arms[].deck, (.arms[].opponents // [])[], (.opponents // [])[]] | unique[]' tests/request.json 2>/dev/null); do
      [ -f "decks/values/$n.json" ] && vals="$vals $n.json"; done
    if [ -n "$vals" ]; then
      [ -n "${LOG_KEY:-}" ] || { echo "privdecks: LOG_KEY not set, tutor snapshots can't be sent to the runners"; exit 1; }
      tar czf - -C decks/values $vals | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:LOG_KEY -out tests/tutor-values.enc
      echo "privdecks: $(echo $vals | wc -w) tutor snapshots packed"
    fi
    names=$(jq -r '[.arms[].deck, (.arms[].opponents // [])[], (.opponents // [])[]] | unique[]' tests/request.json | grep -E '^(EDH|TD|SYN|ARC)-' || true)
    [ -z "$names" ] && exit 0
    files=""; for n in $names; do [ -f "decks/ref/$n.dck" ] || { echo "privdecks: $n.dck missing"; exit 1; }; files="$files $n.dck"; done
    [ -n "${LOG_KEY:-}" ] || { echo "privdecks: LOG_KEY not set, private decks can't be sent to the runners"; exit 1; }
    tar czf - -C decks/ref $files | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:LOG_KEY -out tests/private-decks.enc
    echo "privdecks: $(echo $files | wc -w) private decks packed" ;;
  unpack)
    if [ -f tests/tutor-values.enc ]; then
      [ -n "${LOG_KEY:-}" ] || { echo "privdecks: LOG_KEY not set"; exit 1; }
      mkdir -p decks/values && openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LOG_KEY -in tests/tutor-values.enc | tar xzf - -C decks/values && echo "privdecks: tutor snapshots unpacked"
    fi
    [ -f tests/private-decks.enc ] || exit 0
    [ -n "${LOG_KEY:-}" ] || { echo "privdecks: LOG_KEY not set"; exit 1; }
    openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LOG_KEY -in tests/private-decks.enc | tar xzf - -C decks/ref && echo "privdecks: unpacked" ;;
esac
