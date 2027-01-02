# swap_reuse_trial_sentinel_sliver_for_reflex_sliver_in_sliversoup (early read, run still going)

Natural draws: nothing forced into the opening hand; each new card is dealt where the card it replaces would have been, and the AI keeps or mulligans its real hand. Paired games: every list played the same games. Same opponents for every list.

| List | Card | Games | Wins | Win rate | Reused |
|---|---|---|---|---|---|
| SliverSoup | Current list | 494 | 68 | 13.8% | 0 |
| SliverSoup__pkg_646dc351 | Sentinel Sliver for Reflex Sliver | 515 | 82 | 15.9% | 0 |

Gaps (95% interval):

- **Sentinel Sliver for Reflex Sliver vs Current list: +2.9 ± 2.6 points** (paired over 409 games both lists played; 93% came out the same for both; unpaired the range would be ± 4.4)

<!-- data {"ms_per_game": [44333, 42098], "name": "swap_reuse_trial_sentinel_sliver_for_reflex_sliver_in_sliversoup", "title": "Swap reuse trial: Sentinel Sliver for Reflex Sliver in SliverSoup", "mode": "package", "run_id": "53324700364", "swap_run": "53322922850", "settled_read": false, "finished": "2027-01-02T16:31:08Z", "arms": [{"deck": "SliverSoup", "card": "", "games": 494, "wins": 68, "run_games": 494, "run_stalls": 0, "run_clean_wins": 68, "reused": 0, "label": "Current list"}, {"deck": "SliverSoup__pkg_646dc351", "card": "", "games": 515, "wins": 82, "run_games": 515, "run_stalls": 0, "run_clean_wins": 82, "reused": 0, "label": "Sentinel Sliver for Reflex Sliver", "swap": {"out": ["Reflex Sliver"], "in": ["Sentinel Sliver"]}}], "batching": null, "compare": [[0, 1]], "opponents": ["B2Ghalta", "B2Gisa", "B2Zurgo", "B2ShikoNarset", "B2Kotis"], "paired": true, "paired_gaps": {"0,1": {"diff": 2.934, "ci": 2.613, "games": 409, "same": 379, "unpaired_ci": 4.384}}, "par_tally": {"games": 1009, "seats": 3027, "won": [0, 0, 2, 15, 51, 79, 101, 108, 111, 118, 119, 120], "rounds": [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14], "opponents": ["B2Ghalta", "B2Gisa", "B2Kotis", "B2ShikoNarset", "B2Zurgo"], "round_cap": 0, "decks": ["SliverSoup", "SliverSoup__pkg_646dc351"], "mode": "package", "game_timeout": 900}, "speed": 1.389, "boards": {"0-40": {"games": 437, "minutes": 128.6}, "41-80": {"games": 567, "minutes": 586.0}, "81-120": {"games": 5, "minutes": 11.7}}} -->
