# swap_reuse_trial_sentinel_sliver_for_reflex_sliver_in_sliversoup (early read, run still going)

Natural draws: nothing forced into the opening hand; each new card is dealt where the card it replaces would have been, and the AI keeps or mulligans its real hand. Paired games: every list played the same games. Same opponents for every list.

| List | Card | Games | Wins | Win rate | Reused |
|---|---|---|---|---|---|
| SliverSoup | Current list | 622 | 85.33333333333334 | 13.7% | 0 |
| SliverSoup__pkg_646dc351 | Sentinel Sliver for Reflex Sliver | 638 | 103.25 | 16.2% | 0 |

Gaps (95% interval):

- **Sentinel Sliver for Reflex Sliver vs Current list: +3.0 ± 2.3 points** (paired over 535 games both lists played; 91% came out the same for both; unpaired the range would be ± 3.9)

<!-- data {"ms_per_game": [53308, 53866], "name": "swap_reuse_trial_sentinel_sliver_for_reflex_sliver_in_sliversoup", "title": "Swap reuse trial: Sentinel Sliver for Reflex Sliver in SliverSoup", "mode": "package", "run_id": "53325517425", "swap_run": "53322922850", "settled_read": false, "finished": "2027-01-02T16:36:59Z", "arms": [{"deck": "SliverSoup", "card": "", "games": 622, "wins": 85.33333333333334, "run_games": 622, "run_stalls": 5, "run_clean_wins": 83, "reused": 0, "label": "Current list"}, {"deck": "SliverSoup__pkg_646dc351", "card": "", "games": 638, "wins": 103.25, "run_games": 638, "run_stalls": 6, "run_clean_wins": 101, "reused": 0, "label": "Sentinel Sliver for Reflex Sliver", "swap": {"out": ["Reflex Sliver"], "in": ["Sentinel Sliver"]}}], "batching": null, "compare": [[0, 1]], "opponents": ["B2Ghalta", "B2Gisa", "B2Zurgo", "B2ShikoNarset", "B2Kotis"], "paired": true, "paired_gaps": {"0,1": {"diff": 2.975, "ci": 2.315, "games": 535, "same": 486, "unpaired_ci": 3.934}}, "cutoffs": {"n": 11, "alive": {"3": 4, "2": 6, "4": 1}, "me_alive": 11, "median_life": 18, "opp": {"B2Kotis": [750, 8], "B2Zurgo": [761, 7], "B2Gisa": [738, 5], "B2ShikoNarset": [782, 9], "B2Ghalta": [749, 4]}, "why": {"time": 11}, "opp_why": {"B2Kotis": {"time": 8}, "B2Zurgo": {"time": 7}, "B2ShikoNarset": {"time": 9}, "B2Gisa": {"time": 5}, "B2Ghalta": {"time": 4}}, "game_seconds": {"50": 20, "75": 42, "90": 101, "95": 184, "98": 524, "99": 810}}, "par_tally": {"games": 1260, "seats": 3780, "won": [0, 0, 2, 17, 64, 101, 124, 137, 140, 153, 156, 158], "rounds": [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14], "opponents": ["B2Ghalta", "B2Gisa", "B2Kotis", "B2ShikoNarset", "B2Zurgo"], "round_cap": 0, "decks": ["SliverSoup", "SliverSoup__pkg_646dc351"], "mode": "package", "game_timeout": 900}, "speed": 1.12, "boards": {"0-40": {"games": 539, "minutes": 149.8}, "41-80": {"games": 709, "minutes": 889.3}, "81-120": {"games": 12, "minutes": 86.3}}} -->
