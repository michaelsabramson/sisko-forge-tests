# card_usage_in_necrobloom_bundle_test

Swapped card forced into opening hand (band 0). Same opponents for every list.

| List | Card | Games | Wins | Win rate | Reused |
|---|---|---|---|---|---|
| Necrobloom | Card usage in Necrobloom | 7722 | 712.8333333333335 | 9.2% | 0 |

Gaps (95% interval):


Card usage: how the AI handled each spell it held. 'Stuck' = held 3+ turns with enough lands to cast it and never cast (colors not checked).

| Card | Games held | Cast rate | Median affordable turns before casting | Stuck |
|---|---|---|---|---|
| Life from the Loam | 1538 | 18% | 3 | 59% |
| Victimize | 1249 | 40% | 4 | 38% |
| Splendid Reclamation | 1109 | 42% | 2 | 32% |
| Heroic Intervention | 1125 | 68% | 3 | 23% |
| Conduit of Worlds | 1156 | 52% | 3 | 20% |
| Scute Swarm | 1121 | 65% | 2 | 19% |
| Winding Way | 1121 | 73% | 1 | 19% |
| Felidar Retreat | 1122 | 56% | 2 | 18% |
| Binding the Old Gods | 1105 | 55% | 2 | 18% |
| Deadly Dispute | 1127 | 75% | 2 | 17% |
| Crucible of Worlds | 1154 | 68% | 2 | 17% |
| Ramunap Excavator | 1184 | 72% | 2 | 14% |
| Shamanic Revelation | 1130 | 52% | 1 | 14% |
| Titania, Protector of Argoth | 1191 | 51% | 2 | 14% |
| Cache Grab | 1161 | 80% | 1 | 13% |
| Elvish Rejuvenator | 1154 | 75% | 1 | 13% |
| Dread Return | 1288 | 64% | 2 | 13% |
| Wight of the Reliquary | 1199 | 79% | 1 | 13% |
| World Shaper | 1249 | 61% | 2 | 13% |
| Tireless Provisioner | 1119 | 75% | 1 | 12% |
| Aftermath Analyst | 1160 | 80% | 1 | 12% |
| Oracle of Mul Daya | 1098 | 65% | 2 | 12% |
| Ripples of Undeath | 1157 | 81% | 1 | 11% |
| Moldervine Reclamation | 1070 | 58% | 2 | 11% |
| Six | 1139 | 75% | 1 | 10% |
| Austere Command | 1119 | 54% | 1 | 10% |
| Springbloom Druid | 1154 | 77% | 1 | 10% |
| Sakura-Tribe Elder | 1154 | 83% | 1 | 10% |
| Tireless Tracker | 1176 | 76% | 1 | 10% |
| Sylvan Safekeeper | 1170 | 86% | 1 | 8% |
| Mirari's Wake | 1132 | 62% | 1 | 6% |
| Dryad of the Ilysian Grove | 1120 | 83% | 1 | 6% |
| Disciple of Freyalise | 702 | 37% | 1 | 6% |
| Yedora, Grave Gardener | 1188 | 68% | 1 | 5% |
| Damn | 1158 | 92% | 1 | 4% |
| Arcane Signet | 1248 | 90% | 0 | 4% |
| Foundation Breaker | 1183 | 83% | 0 | 4% |
| Springheart Nantuko | 1136 | 93% | 1 | 4% |
| Assassin's Trophy | 1167 | 94% | 1 | 3% |
| Rampant Growth | 1191 | 95% | 0 | 3% |
| Flare of Cultivation | 1114 | 92% | 0 | 3% |
| The Necrobloom | 362 | 88% | 1 | 2% |
| Beast Within | 1157 | 91% | 1 | 2% |
| Farseek | 1153 | 95% | 0 | 2% |
| Greensleeves, Maro-Sorcerer | 1157 | 74% | 1 | 2% |
| Rampaging Baloths | 781 | 65% | 1 | 2% |
| Three Visits | 1252 | 96% | 0 | 2% |
| Crop Rotation | 1178 | 97% | 0 | 2% |
| Eerie Ultimatum | 1235 | 59% | 1 | 2% |
| Avenger of Zendikar | 753 | 57% | 0 | 2% |
| Lumra, Bellow of the Woods | 824 | 71% | 0 | 1% |
| Sol Ring | 1180 | 96% | 0 | 1% |
| Swords to Plowshares | 1133 | 98% | 1 | 1% |
| Search for Tomorrow | 1046 | 71% | 0 | 1% |
| Path to Exile | 1228 | 98% | 1 | 1% |
| Sun Titan | 761 | 70% | 1 | 1% |
| Generous Gift | 1121 | 95% | 1 | 0% |
| Skullclamp | 1135 | 99% | 0 | 0% |
| Hour of Promise | 1172 | 87% | 0 | 0% |
| Zuran Orb | 1164 | 100% | 0 | 0% |

<!-- data {"name": "card_usage_in_necrobloom_bundle_test", "title": "Card usage in Necrobloom (bundle test)", "mode": "usage", "run_id": "46837030002", "finished": "2026-12-02T08:25:27Z", "arms": [{"deck": "Necrobloom", "card": "@usage", "games": 7722, "wins": 712.8333333333335, "run_games": 7722, "run_stalls": 53, "run_clean_wins": 694, "reused": 0, "mc": "on", "label": "Card usage in Necrobloom"}], "batching": null, "compare": [], "opponents": ["Edgar", "UrDragon", "Prossh", "Meren", "Talrand_B3", "Krenko_B3", "RafiqoftheMany_B3", "TuvasatheSunlit_B3", "Tatyova_B3", "Kykar_B3"], "cutoffs": {"n": 53, "alive": {"2": 20, "3": 23, "4": 10}, "me_alive": 50, "median_life": 30, "opp": {"UrDragon": [2283, 12], "Meren": [2289, 11], "Krenko_B3": [2367, 21], "Prossh": [2310, 10], "TuvasatheSunlit_B3": [2348, 12], "RafiqoftheMany_B3": [2380, 6], "Tatyova_B3": [2248, 44], "Talrand_B3": [2234, 21], "Edgar": [2338, 11], "Kykar_B3": [2369, 11]}, "why": {"time": 28, "other": 25}, "opp_why": {"Kykar_B3": {"time": 4, "other": 7}, "Krenko_B3": {"time": 13, "other": 8}, "Prossh": {"time": 7, "other": 3}, "UrDragon": {"time": 5, "other": 7}, "Talrand_B3": {"time": 12, "other": 9}, "Tatyova_B3": {"other": 25, "time": 19}, "TuvasatheSunlit_B3": {"other": 4, "time": 8}, "Meren": {"other": 5, "time": 6}, "RafiqoftheMany_B3": {"other": 4, "time": 2}, "Edgar": {"time": 8, "other": 3}}, "game_seconds": {"50": 42, "75": 74, "90": 131, "95": 193, "98": 320, "99": 480}}, "par_tally": {"games": 7722, "seats": 23166, "won": [231, 633, 1213, 1829, 2259, 2518, 2654, 2733, 2776, 2798], "opponents": ["Edgar", "Krenko_B3", "Kykar_B3", "Meren", "Prossh", "RafiqoftheMany_B3", "Talrand_B3", "Tatyova_B3", "TuvasatheSunlit_B3", "UrDragon"], "round_cap": 0, "decks": ["Necrobloom"], "mode": "usage", "game_timeout": 900}, "speed": 0.885, "usage": {"deck": "Necrobloom", "cards": [{"card": "Life from the Loam", "games": 1538, "cast": 0.182, "median_wait": 3, "stuck": 0.589}, {"card": "Victimize", "games": 1249, "cast": 0.4, "median_wait": 4, "stuck": 0.383}, {"card": "Splendid Reclamation", "games": 1109, "cast": 0.416, "median_wait": 2, "stuck": 0.317}, {"card": "Heroic Intervention", "games": 1125, "cast": 0.678, "median_wait": 3, "stuck": 0.228}, {"card": "Conduit of Worlds", "games": 1156, "cast": 0.521, "median_wait": 3, "stuck": 0.2}, {"card": "Scute Swarm", "games": 1121, "cast": 0.649, "median_wait": 2, "stuck": 0.189}, {"card": "Winding Way", "games": 1121, "cast": 0.727, "median_wait": 1, "stuck": 0.186}, {"card": "Felidar Retreat", "games": 1122, "cast": 0.559, "median_wait": 2, "stuck": 0.182}, {"card": "Binding the Old Gods", "games": 1105, "cast": 0.553, "median_wait": 2, "stuck": 0.18}, {"card": "Deadly Dispute", "games": 1127, "cast": 0.752, "median_wait": 2, "stuck": 0.171}, {"card": "Crucible of Worlds", "games": 1154, "cast": 0.681, "median_wait": 2, "stuck": 0.17}, {"card": "Ramunap Excavator", "games": 1184, "cast": 0.719, "median_wait": 2, "stuck": 0.143}, {"card": "Shamanic Revelation", "games": 1130, "cast": 0.522, "median_wait": 1, "stuck": 0.141}, {"card": "Titania, Protector of Argoth", "games": 1191, "cast": 0.515, "median_wait": 2, "stuck": 0.139}, {"card": "Cache Grab", "games": 1161, "cast": 0.798, "median_wait": 1, "stuck": 0.133}, {"card": "Elvish Rejuvenator", "games": 1154, "cast": 0.75, "median_wait": 1, "stuck": 0.132}, {"card": "Dread Return", "games": 1288, "cast": 0.644, "median_wait": 2, "stuck": 0.13}, {"card": "Wight of the Reliquary", "games": 1199, "cast": 0.791, "median_wait": 1, "stuck": 0.129}, {"card": "World Shaper", "games": 1249, "cast": 0.614, "median_wait": 2, "stuck": 0.127}, {"card": "Tireless Provisioner", "games": 1119, "cast": 0.752, "median_wait": 1, "stuck": 0.122}, {"card": "Aftermath Analyst", "games": 1160, "cast": 0.796, "median_wait": 1, "stuck": 0.12}, {"card": "Oracle of Mul Daya", "games": 1098, "cast": 0.646, "median_wait": 2, "stuck": 0.118}, {"card": "Ripples of Undeath", "games": 1157, "cast": 0.81, "median_wait": 1, "stuck": 0.112}, {"card": "Moldervine Reclamation", "games": 1070, "cast": 0.583, "median_wait": 2, "stuck": 0.111}, {"card": "Six", "games": 1139, "cast": 0.754, "median_wait": 1, "stuck": 0.104}, {"card": "Austere Command", "games": 1119, "cast": 0.537, "median_wait": 1, "stuck": 0.104}, {"card": "Springbloom Druid", "games": 1154, "cast": 0.772, "median_wait": 1, "stuck": 0.103}, {"card": "Sakura-Tribe Elder", "games": 1154, "cast": 0.832, "median_wait": 1, "stuck": 0.102}, {"card": "Tireless Tracker", "games": 1176, "cast": 0.755, "median_wait": 1, "stuck": 0.101}, {"card": "Sylvan Safekeeper", "games": 1170, "cast": 0.862, "median_wait": 1, "stuck": 0.083}, {"card": "Mirari's Wake", "games": 1132, "cast": 0.62, "median_wait": 1, "stuck": 0.064}, {"card": "Dryad of the Ilysian Grove", "games": 1120, "cast": 0.831, "median_wait": 1, "stuck": 0.061}, {"card": "Disciple of Freyalise", "games": 702, "cast": 0.37, "median_wait": 1, "stuck": 0.056}, {"card": "Yedora, Grave Gardener", "games": 1188, "cast": 0.675, "median_wait": 1, "stuck": 0.045}, {"card": "Damn", "games": 1158, "cast": 0.916, "median_wait": 1, "stuck": 0.045}, {"card": "Arcane Signet", "games": 1248, "cast": 0.905, "median_wait": 0, "stuck": 0.045}, {"card": "Foundation Breaker", "games": 1183, "cast": 0.831, "median_wait": 0, "stuck": 0.037}, {"card": "Springheart Nantuko", "games": 1136, "cast": 0.926, "median_wait": 1, "stuck": 0.036}, {"card": "Assassin's Trophy", "games": 1167, "cast": 0.936, "median_wait": 1, "stuck": 0.034}, {"card": "Rampant Growth", "games": 1191, "cast": 0.953, "median_wait": 0, "stuck": 0.03}, {"card": "Flare of Cultivation", "games": 1114, "cast": 0.918, "median_wait": 0, "stuck": 0.028}, {"card": "The Necrobloom", "games": 362, "cast": 0.881, "median_wait": 1, "stuck": 0.025}, {"card": "Beast Within", "games": 1157, "cast": 0.908, "median_wait": 1, "stuck": 0.024}, {"card": "Farseek", "games": 1153, "cast": 0.951, "median_wait": 0, "stuck": 0.023}, {"card": "Greensleeves, Maro-Sorcerer", "games": 1157, "cast": 0.736, "median_wait": 1, "stuck": 0.023}, {"card": "Rampaging Baloths", "games": 781, "cast": 0.653, "median_wait": 1, "stuck": 0.022}, {"card": "Three Visits", "games": 1252, "cast": 0.955, "median_wait": 0, "stuck": 0.02}, {"card": "Crop Rotation", "games": 1178, "cast": 0.97, "median_wait": 0, "stuck": 0.018}, {"card": "Eerie Ultimatum", "games": 1235, "cast": 0.588, "median_wait": 1, "stuck": 0.016}, {"card": "Avenger of Zendikar", "games": 753, "cast": 0.571, "median_wait": 0, "stuck": 0.016}, {"card": "Lumra, Bellow of the Woods", "games": 824, "cast": 0.708, "median_wait": 0, "stuck": 0.015}, {"card": "Sol Ring", "games": 1180, "cast": 0.96, "median_wait": 0, "stuck": 0.014}, {"card": "Swords to Plowshares", "games": 1133, "cast": 0.981, "median_wait": 1, "stuck": 0.011}, {"card": "Search for Tomorrow", "games": 1046, "cast": 0.713, "median_wait": 0, "stuck": 0.011}, {"card": "Path to Exile", "games": 1228, "cast": 0.982, "median_wait": 1, "stuck": 0.01}, {"card": "Sun Titan", "games": 761, "cast": 0.703, "median_wait": 1, "stuck": 0.008}, {"card": "Generous Gift", "games": 1121, "cast": 0.951, "median_wait": 1, "stuck": 0.004}, {"card": "Skullclamp", "games": 1135, "cast": 0.991, "median_wait": 0, "stuck": 0.001}, {"card": "Hour of Promise", "games": 1172, "cast": 0.871, "median_wait": 0, "stuck": 0.001}, {"card": "Zuran Orb", "games": 1164, "cast": 0.996, "median_wait": 0, "stuck": 0.0}], "forced": []}} -->
