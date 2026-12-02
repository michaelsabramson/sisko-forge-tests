# card_usage_in_necrobloom_bundle_test (early read, run still going)

Swapped card forced into opening hand (band 0). Same opponents for every list.

| List | Card | Games | Wins | Win rate | Reused |
|---|---|---|---|---|---|
| Necrobloom | Card usage in Necrobloom | 6074 | 557.8333333333333 | 9.2% | 0 |

Gaps (95% interval):


Card usage: how the AI handled each spell it held. 'Stuck' = held 3+ turns with enough lands to cast it and never cast (colors not checked).

| Card | Games held | Cast rate | Median affordable turns before casting | Stuck |
|---|---|---|---|---|
| Life from the Loam | 1199 | 18% | 3 | 59% |
| Victimize | 983 | 40% | 4 | 39% |
| Splendid Reclamation | 870 | 40% | 2 | 32% |
| Heroic Intervention | 871 | 67% | 3 | 23% |
| Conduit of Worlds | 904 | 52% | 3 | 20% |
| Winding Way | 860 | 72% | 1 | 19% |
| Deadly Dispute | 878 | 74% | 2 | 18% |
| Scute Swarm | 870 | 66% | 2 | 18% |
| Felidar Retreat | 904 | 55% | 2 | 18% |
| Binding the Old Gods | 860 | 55% | 2 | 18% |
| Crucible of Worlds | 919 | 69% | 2 | 16% |
| Shamanic Revelation | 893 | 52% | 1 | 14% |
| Ramunap Excavator | 937 | 72% | 2 | 14% |
| Cache Grab | 897 | 78% | 1 | 14% |
| Elvish Rejuvenator | 900 | 74% | 1 | 14% |
| Tireless Provisioner | 866 | 75% | 1 | 13% |
| Titania, Protector of Argoth | 937 | 51% | 1 | 13% |
| Dread Return | 1020 | 64% | 2 | 13% |
| Wight of the Reliquary | 935 | 79% | 1 | 12% |
| World Shaper | 975 | 62% | 2 | 12% |
| Aftermath Analyst | 928 | 80% | 1 | 11% |
| Oracle of Mul Daya | 866 | 65% | 2 | 11% |
| Ripples of Undeath | 902 | 80% | 1 | 11% |
| Sakura-Tribe Elder | 902 | 83% | 1 | 11% |
| Moldervine Reclamation | 834 | 59% | 2 | 10% |
| Springbloom Druid | 911 | 78% | 1 | 10% |
| Tireless Tracker | 923 | 75% | 1 | 10% |
| Six | 908 | 76% | 1 | 10% |
| Austere Command | 888 | 55% | 1 | 9% |
| Sylvan Safekeeper | 913 | 86% | 1 | 9% |
| Dryad of the Ilysian Grove | 862 | 83% | 1 | 6% |
| Mirari's Wake | 887 | 62% | 1 | 6% |
| Disciple of Freyalise | 554 | 36% | 1 | 6% |
| Yedora, Grave Gardener | 942 | 67% | 1 | 5% |
| Damn | 898 | 93% | 1 | 4% |
| Arcane Signet | 982 | 91% | 0 | 4% |
| Foundation Breaker | 899 | 84% | 0 | 4% |
| Springheart Nantuko | 888 | 93% | 1 | 3% |
| Assassin's Trophy | 958 | 94% | 1 | 3% |
| Rampant Growth | 939 | 95% | 0 | 3% |
| Flare of Cultivation | 890 | 92% | 0 | 3% |
| Farseek | 902 | 95% | 0 | 3% |
| The Necrobloom | 279 | 87% | 1 | 3% |
| Greensleeves, Maro-Sorcerer | 893 | 75% | 1 | 2% |
| Beast Within | 913 | 91% | 1 | 2% |
| Three Visits | 981 | 95% | 0 | 2% |
| Rampaging Baloths | 595 | 67% | 1 | 2% |
| Crop Rotation | 949 | 97% | 0 | 2% |
| Lumra, Bellow of the Woods | 658 | 71% | 0 | 2% |
| Eerie Ultimatum | 981 | 59% | 1 | 2% |
| Avenger of Zendikar | 595 | 57% | 0 | 2% |
| Sol Ring | 931 | 96% | 0 | 1% |
| Swords to Plowshares | 908 | 98% | 1 | 1% |
| Search for Tomorrow | 806 | 72% | 0 | 1% |
| Sun Titan | 586 | 70% | 1 | 1% |
| Path to Exile | 972 | 99% | 1 | 1% |
| Generous Gift | 879 | 95% | 1 | 1% |
| Skullclamp | 887 | 99% | 0 | 0% |
| Hour of Promise | 887 | 88% | 0 | 0% |
| Zuran Orb | 907 | 100% | 0 | 0% |

<!-- data {"name": "card_usage_in_necrobloom_bundle_test", "title": "Card usage in Necrobloom (bundle test)", "mode": "usage", "run_id": "46840516387", "finished": "2026-12-02T08:21:44Z", "arms": [{"deck": "Necrobloom", "card": "@usage", "games": 6074, "wins": 557.8333333333333, "run_games": 6074, "run_stalls": 31, "run_clean_wins": 547, "reused": 0, "mc": "on", "label": "Card usage in Necrobloom"}], "batching": null, "compare": [], "opponents": ["Edgar", "UrDragon", "Prossh", "Meren", "Talrand_B3", "Krenko_B3", "RafiqoftheMany_B3", "TuvasatheSunlit_B3", "Tatyova_B3", "Kykar_B3"], "cutoffs": {"n": 31, "alive": {"2": 13, "4": 4, "3": 14}, "me_alive": 28, "median_life": 32, "opp": {"Meren": [1813, 6], "UrDragon": [1812, 8], "Talrand_B3": [1738, 12], "Kykar_B3": [1837, 8], "Tatyova_B3": [1767, 27], "RafiqoftheMany_B3": [1885, 3], "Edgar": [1818, 7], "Krenko_B3": [1846, 10], "TuvasatheSunlit_B3": [1864, 7], "Prossh": [1842, 5]}, "why": {"time": 14, "other": 17}, "opp_why": {"UrDragon": {"time": 4, "other": 4}, "Talrand_B3": {"time": 6, "other": 6}, "Krenko_B3": {"time": 6, "other": 4}, "Tatyova_B3": {"other": 17, "time": 10}, "RafiqoftheMany_B3": {"other": 2, "time": 1}, "Kykar_B3": {"other": 7, "time": 1}, "Edgar": {"other": 2, "time": 5}, "Prossh": {"other": 2, "time": 3}, "Meren": {"other": 3, "time": 3}, "TuvasatheSunlit_B3": {"other": 4, "time": 3}}, "game_seconds": {"50": 43, "75": 76, "90": 132, "95": 192, "98": 306, "99": 453}}, "par_tally": {"games": 6074, "seats": 18222, "won": [182, 501, 969, 1450, 1789, 2005, 2104, 2165, 2200, 2216], "opponents": ["Edgar", "Krenko_B3", "Kykar_B3", "Meren", "Prossh", "RafiqoftheMany_B3", "Talrand_B3", "Tatyova_B3", "TuvasatheSunlit_B3", "UrDragon"], "round_cap": 0, "decks": ["Necrobloom"], "mode": "usage", "game_timeout": 900}, "speed": 0.89, "usage": {"deck": "Necrobloom", "cards": [{"card": "Life from the Loam", "games": 1199, "cast": 0.183, "median_wait": 3, "stuck": 0.586}, {"card": "Victimize", "games": 983, "cast": 0.398, "median_wait": 4, "stuck": 0.39}, {"card": "Splendid Reclamation", "games": 870, "cast": 0.398, "median_wait": 2, "stuck": 0.323}, {"card": "Heroic Intervention", "games": 871, "cast": 0.674, "median_wait": 3, "stuck": 0.233}, {"card": "Conduit of Worlds", "games": 904, "cast": 0.523, "median_wait": 3, "stuck": 0.201}, {"card": "Winding Way", "games": 860, "cast": 0.722, "median_wait": 1, "stuck": 0.192}, {"card": "Deadly Dispute", "games": 878, "cast": 0.737, "median_wait": 2, "stuck": 0.181}, {"card": "Scute Swarm", "games": 870, "cast": 0.662, "median_wait": 2, "stuck": 0.179}, {"card": "Felidar Retreat", "games": 904, "cast": 0.552, "median_wait": 2, "stuck": 0.179}, {"card": "Binding the Old Gods", "games": 860, "cast": 0.553, "median_wait": 2, "stuck": 0.179}, {"card": "Crucible of Worlds", "games": 919, "cast": 0.686, "median_wait": 2, "stuck": 0.163}, {"card": "Shamanic Revelation", "games": 893, "cast": 0.522, "median_wait": 1, "stuck": 0.144}, {"card": "Ramunap Excavator", "games": 937, "cast": 0.717, "median_wait": 2, "stuck": 0.143}, {"card": "Cache Grab", "games": 897, "cast": 0.784, "median_wait": 1, "stuck": 0.143}, {"card": "Elvish Rejuvenator", "games": 900, "cast": 0.742, "median_wait": 1, "stuck": 0.137}, {"card": "Tireless Provisioner", "games": 866, "cast": 0.751, "median_wait": 1, "stuck": 0.132}, {"card": "Titania, Protector of Argoth", "games": 937, "cast": 0.511, "median_wait": 1, "stuck": 0.131}, {"card": "Dread Return", "games": 1020, "cast": 0.639, "median_wait": 2, "stuck": 0.13}, {"card": "Wight of the Reliquary", "games": 935, "cast": 0.793, "median_wait": 1, "stuck": 0.122}, {"card": "World Shaper", "games": 975, "cast": 0.624, "median_wait": 2, "stuck": 0.117}, {"card": "Aftermath Analyst", "games": 928, "cast": 0.795, "median_wait": 1, "stuck": 0.114}, {"card": "Oracle of Mul Daya", "games": 866, "cast": 0.645, "median_wait": 2, "stuck": 0.113}, {"card": "Ripples of Undeath", "games": 902, "cast": 0.802, "median_wait": 1, "stuck": 0.113}, {"card": "Sakura-Tribe Elder", "games": 902, "cast": 0.83, "median_wait": 1, "stuck": 0.106}, {"card": "Moldervine Reclamation", "games": 834, "cast": 0.585, "median_wait": 2, "stuck": 0.104}, {"card": "Springbloom Druid", "games": 911, "cast": 0.784, "median_wait": 1, "stuck": 0.102}, {"card": "Tireless Tracker", "games": 923, "cast": 0.75, "median_wait": 1, "stuck": 0.102}, {"card": "Six", "games": 908, "cast": 0.763, "median_wait": 1, "stuck": 0.099}, {"card": "Austere Command", "games": 888, "cast": 0.551, "median_wait": 1, "stuck": 0.095}, {"card": "Sylvan Safekeeper", "games": 913, "cast": 0.863, "median_wait": 1, "stuck": 0.088}, {"card": "Dryad of the Ilysian Grove", "games": 862, "cast": 0.828, "median_wait": 1, "stuck": 0.06}, {"card": "Mirari's Wake", "games": 887, "cast": 0.623, "median_wait": 1, "stuck": 0.059}, {"card": "Disciple of Freyalise", "games": 554, "cast": 0.359, "median_wait": 1, "stuck": 0.056}, {"card": "Yedora, Grave Gardener", "games": 942, "cast": 0.672, "median_wait": 1, "stuck": 0.05}, {"card": "Damn", "games": 898, "cast": 0.925, "median_wait": 1, "stuck": 0.041}, {"card": "Arcane Signet", "games": 982, "cast": 0.905, "median_wait": 0, "stuck": 0.039}, {"card": "Foundation Breaker", "games": 899, "cast": 0.836, "median_wait": 0, "stuck": 0.036}, {"card": "Springheart Nantuko", "games": 888, "cast": 0.928, "median_wait": 1, "stuck": 0.033}, {"card": "Assassin's Trophy", "games": 958, "cast": 0.935, "median_wait": 1, "stuck": 0.032}, {"card": "Rampant Growth", "games": 939, "cast": 0.953, "median_wait": 0, "stuck": 0.031}, {"card": "Flare of Cultivation", "games": 890, "cast": 0.921, "median_wait": 0, "stuck": 0.027}, {"card": "Farseek", "games": 902, "cast": 0.951, "median_wait": 0, "stuck": 0.027}, {"card": "The Necrobloom", "games": 279, "cast": 0.875, "median_wait": 1, "stuck": 0.025}, {"card": "Greensleeves, Maro-Sorcerer", "games": 893, "cast": 0.746, "median_wait": 1, "stuck": 0.025}, {"card": "Beast Within", "games": 913, "cast": 0.906, "median_wait": 1, "stuck": 0.024}, {"card": "Three Visits", "games": 981, "cast": 0.952, "median_wait": 0, "stuck": 0.021}, {"card": "Rampaging Baloths", "games": 595, "cast": 0.671, "median_wait": 1, "stuck": 0.02}, {"card": "Crop Rotation", "games": 949, "cast": 0.97, "median_wait": 0, "stuck": 0.02}, {"card": "Lumra, Bellow of the Woods", "games": 658, "cast": 0.708, "median_wait": 0, "stuck": 0.017}, {"card": "Eerie Ultimatum", "games": 981, "cast": 0.593, "median_wait": 1, "stuck": 0.015}, {"card": "Avenger of Zendikar", "games": 595, "cast": 0.571, "median_wait": 0, "stuck": 0.015}, {"card": "Sol Ring", "games": 931, "cast": 0.959, "median_wait": 0, "stuck": 0.014}, {"card": "Swords to Plowshares", "games": 908, "cast": 0.982, "median_wait": 1, "stuck": 0.009}, {"card": "Search for Tomorrow", "games": 806, "cast": 0.721, "median_wait": 0, "stuck": 0.009}, {"card": "Sun Titan", "games": 586, "cast": 0.7, "median_wait": 1, "stuck": 0.009}, {"card": "Path to Exile", "games": 972, "cast": 0.987, "median_wait": 1, "stuck": 0.006}, {"card": "Generous Gift", "games": 879, "cast": 0.947, "median_wait": 1, "stuck": 0.006}, {"card": "Skullclamp", "games": 887, "cast": 0.99, "median_wait": 0, "stuck": 0.001}, {"card": "Hour of Promise", "games": 887, "cast": 0.88, "median_wait": 0, "stuck": 0.001}, {"card": "Zuran Orb", "games": 907, "cast": 0.996, "median_wait": 0, "stuck": 0.0}], "forced": []}} -->
