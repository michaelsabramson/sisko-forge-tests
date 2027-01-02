"""Result cache: games already played for an exact configuration are reused instead of replayed.

An arm's key covers everything that can change its games: the deck's card list (not its name), the card forced
into the opening hand, the opponent decks' card lists, the Forge commit + patch, the runner, and the game settings.
Change any of them and the key changes, so stale games are never mixed in.
Every run draws fresh seeds (request.seedbase), so cached and new games are independent.
"""
import hashlib, json, os, re

CACHE = "cache/arms.json"
SETTINGS = "timeout=120;hand=7;pod=4;fixed=1;valueSac;bareEngines;tutorValues;adNauseam;protectAll;channel"   # bump if shard.sh game settings change


def _h(b):
    return hashlib.sha256(b).hexdigest()


def deck_sig(name):
    sec, cards = None, []
    path = f"decks/{name}.dck" if os.path.exists(f"decks/{name}.dck") else f"decks/ref/{name}.dck"   # reference decks (power ladder)
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\[(\w+)\]", line)
        if m:
            sec = m.group(1); continue
        m = re.match(r"(\d+)\s+(.+)", line.strip())
        if m and sec in ("Commander", "Main"):
            cards.append(f"{sec}:{m.group(2).split('|')[0].strip()}x{m.group(1)}")
    return _h("\n".join(sorted(cards)).encode())[:16]


# Bump when a runner change alters how games are played (logging-only changes don't need a bump),
# then run scripts/cache_rekey.py only if old games are still valid under the new version.
RUNNER_VERSION = "runner-6"   # runner-6: concession at 2x power / 3x creatures; runner-5: runner-5: no concession while an opponent holds a board wipe; runner-4: runner-4: the concession check also runs as spells resolve and tokens are made; runner-3: a runaway board wins by concession (sisko.concede); runner-2: package rotation; audit logging and ending games once the tracked deck is out added without a bump (results unchanged)


def engine_sig():
    # forge.cards.patch counts too (Dec 27, 2026): it has carried general AI code (AiController, ...) since Dec 15, and a
    # push that changed only that file kept old keys, so a package test reused games from before two new AI rules
    parts = [open(p, "rb").read() for p in ("FORGE_COMMIT", "forge.patch", "forge.cards.patch")]
    for extra in ("decks/combos.txt.gz", "decks/payoffs.txt"):   # the combos the engine plays out (ComboShortcut)
        try:
            parts.append(open(extra, "rb").read())
        except FileNotFoundError:
            pass
    # tutor targets come from each deck's card values (TutorValues). Since Jan 2, 2027 every finished Rank refreshes its
    # deck's snapshot, so the snapshots enter each game's key per deck at the table (values_sig, in full_key), not here:
    # one deck's new values don't void every other deck's cached games
    return _h(b"\0".join(parts) + RUNNER_VERSION.encode() + SETTINGS.encode())[:16]


def arm_key(arm, opponents, band, engine=None, profile=None, opp_profile=None):
    k = {"deck": deck_sig(arm["deck"]), "card": arm.get("card", ""), "band": band,
         "opp": sorted(deck_sig(o) for o in opponents), "engine": engine or engine_sig()}
    if profile and profile != "Default":
        k["profile"] = profile   # the tested deck's AI settings (forge-gui/res/ai/<profile>.ai); Default keeps old keys
    if opp_profile and opp_profile != "Default":
        k["opp_profile"] = opp_profile   # opponents' AI settings; never mixed with games against Default opponents
    blob = json.dumps(k, sort_keys=True)
    return _h(blob.encode())[:20]


# Card-scoped engine changes: forge.cards.patch is applied on top of forge.patch at every build, but it only changes how
# the cards listed in forge.cards.json are played, so it only enters the cache key of games where one of those cards is
# in a deck at the table. Every other deck's games stay valid (and par too, while no pool deck plays such a card).
CARDS_PATCH, CARDS_LIST = "forge.cards.patch", "forge.cards.json"


def card_patch_sig(decks):
    """'' unless one of these decks plays a card the card-scoped patch changes; then a hash of that patch"""
    try:
        cards = set(json.load(open(CARDS_LIST)).get("cards", [])); patch = open(CARDS_PATCH, "rb").read()
    except (FileNotFoundError, ValueError):
        return ""
    if not cards or not patch.strip():
        return ""
    for d in decks:
        try:
            for line in open(f"decks/{d}.dck", encoding="utf-8"):
                m = re.match(r"\d+\s+(.+)", line.strip())
                if m and m.group(1).split("|")[0].strip() in cards:
                    return _h(patch)[:12]
        except FileNotFoundError:
            pass
    return ""


def values_sig(decks):
    """'' when no deck at the table has a tutor snapshot (decks/values/<deck>.json); else a hash of those snapshots"""
    parts = []
    for d in sorted(set(decks)):
        try:
            parts.append(d.encode() + b"=" + open(f"decks/values/{d}.json", "rb").read())
        except FileNotFoundError:
            pass
    return _h(b"\0".join(parts))[:12] if parts else ""


def full_key(arm, opponents, band, engine=None, profile=None, opp_profile=None, mc=None, opp_mc=None, game_timeout=None):
    """arm_key plus Forge's lookahead switches and the game time limit (kept out of arm_key so older keys stay valid)."""
    k = arm_key(arm, opponents, band, engine, profile, opp_profile)
    vs = values_sig([arm["deck"], *opponents])
    if vs:
        k = _h((k + "|values=" + vs).encode())[:20]
    cp = card_patch_sig([arm["deck"], *opponents])
    if cp:
        k = _h((k + "|cards=" + cp).encode())[:20]
    if (mc and mc != "off") or (opp_mc and opp_mc != "off"):
        k = _h((k + "|mc=" + (mc or "off") + "|opp_mc=" + (opp_mc or "off")).encode())[:20]
    if game_timeout and str(game_timeout) != "120":   # "360", or "900r15" with a round cap
        k = _h((k + "|t=" + str(game_timeout)).encode())[:20]
    return k


def load():
    return json.load(open(CACHE)) if os.path.exists(CACHE) else {}


def save(c):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "w") as f:
        json.dump(c, f, indent=1, sort_keys=True)
        f.write("\n")


DEFAULT_OPP = ["Edgar", "UrDragon", "Prossh", "Meren", "Talrand_B3", "Krenko_B3", "RafiqoftheMany_B3", "TuvasatheSunlit_B3", "Tatyova_B3", "Kykar_B3"]   # bracket 3 pool since 2026-11-25
