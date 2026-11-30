# norin_stax_package_light_vs_heavy (early read, run still going)

Package swap: each game forces one card of the package (or of the cards it replaces) into the opening hand, rotating through them. Same opponents for every list.

| List | Card | Games | Wins | Win rate | Reused |
|---|---|---|---|---|---|
| NorinB3 | Pandemonium, Chaos Warp, Jeska's Will | 607 | 54 | 8.9% | 0 |
| NorinB3__pkg_87f03ab6 | Chalice of the Void, Silent Arbiter, Smoke for Pandemonium, Chaos Warp, Jeska's Will | 517 | 63 | 12.2% | 0 |
| NorinB3 | Pandemonium, Chaos Warp, Jeska's Will +2 | 642 | 61 | 9.5% | 0 |
| NorinB3__pkg_c72f1c71 | Chalice of the Void, Silent Arbiter, Smoke +2 for Pandemonium, Chaos Warp, Jeska's Will +2 | 597 | 56 | 9.4% | 0 |

Gaps (95% interval):

- **Chalice of the Void, Silent Arbiter, Smoke for Pandemonium, Chaos Warp, Jeska's Will vs Pandemonium, Chaos Warp, Jeska's Will: +3.3 ± 3.6 points**
- **Chalice of the Void, Silent Arbiter, Smoke +2 for Pandemonium, Chaos Warp, Jeska's Will +2 vs Pandemonium, Chaos Warp, Jeska's Will +2: -0.1 ± 3.3 points**

<!-- data {"name": "norin_stax_package_light_vs_heavy", "title": "Norin stax package: light vs heavy", "mode": "package", "run_id": "46485664408", "finished": "2026-11-30T18:34:02Z", "arms": [{"deck": "NorinB3", "card": "Pandemonium|Chaos Warp|Jeska's Will", "games": 607, "wins": 54, "run_games": 607, "run_stalls": 0, "run_clean_wins": 54, "reused": 0, "mc": "on", "label": "Pandemonium, Chaos Warp, Jeska's Will"}, {"deck": "NorinB3__pkg_87f03ab6", "card": "Chalice of the Void|Silent Arbiter|Smoke", "games": 517, "wins": 63, "run_games": 517, "run_stalls": 0, "run_clean_wins": 63, "reused": 0, "mc": "on", "label": "Chalice of the Void, Silent Arbiter, Smoke for Pandemonium, Chaos Warp, Jeska's Will", "swap": {"out": ["Pandemonium", "Chaos Warp", "Jeska's Will"], "in": ["Chalice of the Void", "Silent Arbiter", "Smoke"]}}, {"deck": "NorinB3", "card": "Pandemonium|Chaos Warp|Jeska's Will|Light Up the Stage|Wheel of Fortune", "games": 642, "wins": 61, "run_games": 642, "run_stalls": 0, "run_clean_wins": 61, "reused": 0, "mc": "on", "label": "Pandemonium, Chaos Warp, Jeska's Will +2"}, {"deck": "NorinB3__pkg_c72f1c71", "card": "Chalice of the Void|Silent Arbiter|Smoke|Winter Orb|Damping Sphere", "games": 597, "wins": 56, "run_games": 597, "run_stalls": 0, "run_clean_wins": 56, "reused": 0, "mc": "on", "label": "Chalice of the Void, Silent Arbiter, Smoke +2 for Pandemonium, Chaos Warp, Jeska's Will +2", "swap": {"out": ["Pandemonium", "Chaos Warp", "Jeska's Will", "Light Up the Stage", "Wheel of Fortune"], "in": ["Chalice of the Void", "Silent Arbiter", "Smoke", "Winter Orb", "Damping Sphere"]}}], "batching": {"runners": 92, "claimed": 295, "retries": 0, "unclaimed": 0}, "compare": [[0, 1], [2, 3]], "opponents": ["Edgar", "UrDragon", "Prossh", "Meren", "Talrand_B3", "Krenko_B3", "RafiqoftheMany_B3", "TuvasatheSunlit_B3", "Tatyova_B3", "Kykar_B3"], "par_tally": {"games": 2363, "seats": 7089, "won": [68, 159, 313, 466, 564, 634, 670, 680, 683, 688], "opponents": ["Edgar", "Krenko_B3", "Kykar_B3", "Meren", "Prossh", "RafiqoftheMany_B3", "Talrand_B3", "Tatyova_B3", "TuvasatheSunlit_B3", "UrDragon"], "round_cap": 0, "decks": ["NorinB3", "NorinB3__pkg_87f03ab6", "NorinB3__pkg_c72f1c71"], "mode": "package", "game_timeout": 900}, "speed": 1.449} -->
