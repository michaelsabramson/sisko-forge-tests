# card_usage_in_kess_bundle_test

Swapped card forced into opening hand (band 0). Same opponents for every list.

| List | Card | Games | Wins | Win rate | Reused |
|---|---|---|---|---|---|
| Kess | Card usage in Kess | 12396 | 1132.5833333333335 | 9.1% | 0 |

Gaps (95% interval):


Card usage: how the AI handled each spell it held. 'Stuck' = held 3+ turns with enough lands to cast it and never cast (colors not checked).

| Card | Games held | Cast rate | Median affordable turns before casting | Stuck |
|---|---|---|---|---|
| Toxic Deluge | 2725 | 3% | 5 | 67% |
| Glen Elendra's Answer | 2791 | 0% | - | 58% |
| Narset's Reversal | 2664 | 24% | 0 | 56% |
| Invert Polarity | 2784 | 48% | 2 | 29% |
| Diabolic Intent | 2750 | 60% | 2 | 25% |
| Mission Briefing | 2598 | 65% | 1 | 19% |
| Counterspell | 2828 | 68% | 1 | 18% |
| Archmage Emeritus | 2636 | 57% | 1 | 13% |
| Unexpected Windfall | 2940 | 69% | 1 | 12% |
| Talrand, Sky Summoner | 2771 | 58% | 1 | 12% |
| Goblin Electromancer | 2548 | 76% | 1 | 12% |
| Storm-Kiln Artist | 2554 | 61% | 1 | 11% |
| Guttersnipe | 2592 | 72% | 1 | 10% |
| Young Pyromancer | 2434 | 77% | 1 | 10% |
| An Offer You Can't Refuse | 2878 | 76% | 1 | 9% |
| Faithless Looting | 2515 | 79% | 1 | 9% |
| Baleful Strix | 2488 | 78% | 1 | 8% |
| Spellbook Seeker | 3037 | 69% | 1 | 8% |
| Pact of Negation | 2605 | 84% | 1 | 8% |
| Snapcaster Mage | 2497 | 80% | 1 | 8% |
| Big Score | 2863 | 77% | 0 | 8% |
| Bedevil | 3087 | 85% | 1 | 7% |
| Vandalblast | 2802 | 88% | 1 | 7% |
| Torment of Hailfire | 2799 | 89% | 1 | 7% |
| Unholy Heat | 2738 | 90% | 1 | 6% |
| Night's Whisper | 2792 | 89% | 1 | 5% |
| Expressive Iteration | 2675 | 88% | 1 | 4% |
| Ledger Shredder | 2529 | 90% | 1 | 4% |
| Talisman of Creativity | 2544 | 89% | 0 | 4% |
| Dimir Signet | 2487 | 88% | 0 | 3% |
| Lightning Bolt | 2749 | 94% | 1 | 3% |
| Izzet Signet | 2529 | 88% | 0 | 3% |
| Archmage's Charm | 2835 | 90% | 1 | 3% |
| Consider | 2560 | 90% | 0 | 3% |
| Talisman of Dominance | 2547 | 89% | 0 | 3% |
| Three Steps Ahead | 2642 | 93% | 1 | 3% |
| Talisman of Indulgence | 2507 | 89% | 0 | 2% |
| Arcane Signet | 2539 | 90% | 0 | 2% |
| Feed the Swarm | 2892 | 93% | 0 | 2% |
| Blasphemous Act | 2385 | 74% | 0 | 2% |
| Tyrant's Scorn | 2863 | 95% | 0 | 2% |
| Harmonized Trio | 2371 | 91% | 0 | 2% |
| Chaos Warp | 2885 | 93% | 1 | 2% |
| Sheoldred's Edict | 2826 | 96% | 1 | 2% |
| Force of Negation | 2914 | 92% | 0 | 2% |
| Sleight of Hand | 2592 | 94% | 0 | 2% |
| Opt | 2610 | 95% | 0 | 2% |
| Dragon's Rage Channeler | 2606 | 98% | 0 | 1% |
| Sapphire Medallion | 2584 | 94% | 0 | 1% |
| Coruscation Mage | 2703 | 97% | 0 | 1% |
| Third Path Iconoclast | 2611 | 96% | 1 | 1% |
| Serum Visions | 2702 | 95% | 0 | 1% |
| Kess, Dissident Mage | 745 | 92% | 1 | 1% |
| Ruby Medallion | 2580 | 94% | 0 | 1% |
| Dig Through Time | 2310 | 59% | 0 | 1% |
| Preordain | 2574 | 95% | 0 | 1% |
| Sol Ring | 2397 | 96% | 0 | 1% |
| Frantic Search | 2994 | 95% | 0 | 0% |
| This Town Ain't Big Enough | 2908 | 86% | 0 | 0% |
| Murktide Regent | 3213 | 80% | 0 | 0% |
| Ponder | 2665 | 99% | 0 | 0% |

<!-- data {"name": "card_usage_in_kess_bundle_test", "title": "Card usage in Kess (bundle test)", "mode": "usage", "run_id": "46826366668", "finished": "2026-12-02T07:07:01Z", "arms": [{"deck": "Kess", "card": "@usage", "games": 12396, "wins": 1132.5833333333335, "run_games": 12396, "run_stalls": 32, "run_clean_wins": 1123, "reused": 0, "mc": "on", "label": "Card usage in Kess"}], "batching": null, "compare": [], "opponents": ["Edgar", "UrDragon", "Prossh", "Meren", "Talrand_B3", "Krenko_B3", "RafiqoftheMany_B3", "TuvasatheSunlit_B3", "Tatyova_B3", "Kykar_B3"], "cutoffs": {"n": 32, "alive": {"3": 11, "4": 13, "2": 8}, "me_alive": 29, "median_life": 33, "opp": {"RafiqoftheMany_B3": [3720, 9], "Edgar": [3753, 3], "TuvasatheSunlit_B3": [3698, 11], "Prossh": [3667, 4], "Meren": [3700, 11], "UrDragon": [3769, 7], "Tatyova_B3": [3678, 24], "Kykar_B3": [3709, 9], "Krenko_B3": [3799, 9], "Talrand_B3": [3695, 9]}, "why": {"time": 13, "other": 19}, "opp_why": {"Edgar": {"time": 1, "other": 2}, "Talrand_B3": {"time": 5, "other": 4}, "TuvasatheSunlit_B3": {"time": 8, "other": 3}, "Krenko_B3": {"other": 6, "time": 3}, "Meren": {"other": 6, "time": 5}, "Tatyova_B3": {"other": 18, "time": 6}, "Kykar_B3": {"time": 4, "other": 5}, "UrDragon": {"time": 3, "other": 4}, "Prossh": {"other": 3, "time": 1}, "RafiqoftheMany_B3": {"other": 6, "time": 3}}, "game_seconds": {"50": 32, "75": 48, "90": 78, "95": 108, "98": 160, "99": 232}}, "par_tally": {"games": 12396, "seats": 37188, "won": [254, 740, 1412, 2156, 2806, 3267, 3626, 3848, 3974, 4040], "opponents": ["Edgar", "Krenko_B3", "Kykar_B3", "Meren", "Prossh", "RafiqoftheMany_B3", "Talrand_B3", "Tatyova_B3", "TuvasatheSunlit_B3", "UrDragon"], "round_cap": 0, "decks": ["Kess"], "mode": "usage", "game_timeout": 900}, "speed": 1.359, "usage": {"deck": "Kess", "cards": [{"card": "Toxic Deluge", "games": 2725, "cast": 0.027, "median_wait": 5, "stuck": 0.667}, {"card": "Glen Elendra's Answer", "games": 2791, "cast": 0.0, "median_wait": null, "stuck": 0.578}, {"card": "Narset's Reversal", "games": 2664, "cast": 0.241, "median_wait": 0, "stuck": 0.565}, {"card": "Invert Polarity", "games": 2784, "cast": 0.483, "median_wait": 2, "stuck": 0.292}, {"card": "Diabolic Intent", "games": 2750, "cast": 0.595, "median_wait": 2, "stuck": 0.248}, {"card": "Mission Briefing", "games": 2598, "cast": 0.652, "median_wait": 1, "stuck": 0.19}, {"card": "Counterspell", "games": 2828, "cast": 0.682, "median_wait": 1, "stuck": 0.176}, {"card": "Archmage Emeritus", "games": 2636, "cast": 0.573, "median_wait": 1, "stuck": 0.129}, {"card": "Unexpected Windfall", "games": 2940, "cast": 0.688, "median_wait": 1, "stuck": 0.121}, {"card": "Talrand, Sky Summoner", "games": 2771, "cast": 0.579, "median_wait": 1, "stuck": 0.12}, {"card": "Goblin Electromancer", "games": 2548, "cast": 0.761, "median_wait": 1, "stuck": 0.119}, {"card": "Storm-Kiln Artist", "games": 2554, "cast": 0.61, "median_wait": 1, "stuck": 0.114}, {"card": "Guttersnipe", "games": 2592, "cast": 0.724, "median_wait": 1, "stuck": 0.1}, {"card": "Young Pyromancer", "games": 2434, "cast": 0.772, "median_wait": 1, "stuck": 0.099}, {"card": "An Offer You Can't Refuse", "games": 2878, "cast": 0.763, "median_wait": 1, "stuck": 0.093}, {"card": "Faithless Looting", "games": 2515, "cast": 0.786, "median_wait": 1, "stuck": 0.089}, {"card": "Baleful Strix", "games": 2488, "cast": 0.784, "median_wait": 1, "stuck": 0.084}, {"card": "Spellbook Seeker", "games": 3037, "cast": 0.687, "median_wait": 1, "stuck": 0.08}, {"card": "Pact of Negation", "games": 2605, "cast": 0.844, "median_wait": 1, "stuck": 0.079}, {"card": "Snapcaster Mage", "games": 2497, "cast": 0.801, "median_wait": 1, "stuck": 0.078}, {"card": "Big Score", "games": 2863, "cast": 0.774, "median_wait": 0, "stuck": 0.075}, {"card": "Bedevil", "games": 3087, "cast": 0.851, "median_wait": 1, "stuck": 0.074}, {"card": "Vandalblast", "games": 2802, "cast": 0.882, "median_wait": 1, "stuck": 0.072}, {"card": "Torment of Hailfire", "games": 2799, "cast": 0.886, "median_wait": 1, "stuck": 0.068}, {"card": "Unholy Heat", "games": 2738, "cast": 0.899, "median_wait": 1, "stuck": 0.056}, {"card": "Night's Whisper", "games": 2792, "cast": 0.893, "median_wait": 1, "stuck": 0.047}, {"card": "Expressive Iteration", "games": 2675, "cast": 0.884, "median_wait": 1, "stuck": 0.041}, {"card": "Ledger Shredder", "games": 2529, "cast": 0.896, "median_wait": 1, "stuck": 0.038}, {"card": "Talisman of Creativity", "games": 2544, "cast": 0.89, "median_wait": 0, "stuck": 0.036}, {"card": "Dimir Signet", "games": 2487, "cast": 0.885, "median_wait": 0, "stuck": 0.035}, {"card": "Lightning Bolt", "games": 2749, "cast": 0.937, "median_wait": 1, "stuck": 0.033}, {"card": "Izzet Signet", "games": 2529, "cast": 0.884, "median_wait": 0, "stuck": 0.029}, {"card": "Archmage's Charm", "games": 2835, "cast": 0.904, "median_wait": 1, "stuck": 0.029}, {"card": "Consider", "games": 2560, "cast": 0.899, "median_wait": 0, "stuck": 0.028}, {"card": "Talisman of Dominance", "games": 2547, "cast": 0.893, "median_wait": 0, "stuck": 0.026}, {"card": "Three Steps Ahead", "games": 2642, "cast": 0.933, "median_wait": 1, "stuck": 0.026}, {"card": "Talisman of Indulgence", "games": 2507, "cast": 0.888, "median_wait": 0, "stuck": 0.025}, {"card": "Arcane Signet", "games": 2539, "cast": 0.896, "median_wait": 0, "stuck": 0.023}, {"card": "Feed the Swarm", "games": 2892, "cast": 0.934, "median_wait": 0, "stuck": 0.022}, {"card": "Blasphemous Act", "games": 2385, "cast": 0.736, "median_wait": 0, "stuck": 0.021}, {"card": "Tyrant's Scorn", "games": 2863, "cast": 0.949, "median_wait": 0, "stuck": 0.021}, {"card": "Harmonized Trio", "games": 2371, "cast": 0.912, "median_wait": 0, "stuck": 0.021}, {"card": "Chaos Warp", "games": 2885, "cast": 0.929, "median_wait": 1, "stuck": 0.02}, {"card": "Sheoldred's Edict", "games": 2826, "cast": 0.959, "median_wait": 1, "stuck": 0.019}, {"card": "Force of Negation", "games": 2914, "cast": 0.922, "median_wait": 0, "stuck": 0.018}, {"card": "Sleight of Hand", "games": 2592, "cast": 0.937, "median_wait": 0, "stuck": 0.016}, {"card": "Opt", "games": 2610, "cast": 0.951, "median_wait": 0, "stuck": 0.015}, {"card": "Dragon's Rage Channeler", "games": 2606, "cast": 0.977, "median_wait": 0, "stuck": 0.014}, {"card": "Sapphire Medallion", "games": 2584, "cast": 0.935, "median_wait": 0, "stuck": 0.013}, {"card": "Coruscation Mage", "games": 2703, "cast": 0.974, "median_wait": 0, "stuck": 0.013}, {"card": "Third Path Iconoclast", "games": 2611, "cast": 0.963, "median_wait": 1, "stuck": 0.012}, {"card": "Serum Visions", "games": 2702, "cast": 0.947, "median_wait": 0, "stuck": 0.011}, {"card": "Kess, Dissident Mage", "games": 745, "cast": 0.915, "median_wait": 1, "stuck": 0.011}, {"card": "Ruby Medallion", "games": 2580, "cast": 0.942, "median_wait": 0, "stuck": 0.01}, {"card": "Dig Through Time", "games": 2310, "cast": 0.589, "median_wait": 0, "stuck": 0.009}, {"card": "Preordain", "games": 2574, "cast": 0.955, "median_wait": 0, "stuck": 0.007}, {"card": "Sol Ring", "games": 2397, "cast": 0.958, "median_wait": 0, "stuck": 0.006}, {"card": "Frantic Search", "games": 2994, "cast": 0.945, "median_wait": 0, "stuck": 0.005}, {"card": "This Town Ain't Big Enough", "games": 2908, "cast": 0.86, "median_wait": 0, "stuck": 0.002}, {"card": "Murktide Regent", "games": 3213, "cast": 0.797, "median_wait": 0, "stuck": 0.001}, {"card": "Ponder", "games": 2665, "cast": 0.988, "median_wait": 0, "stuck": 0.0}], "forced": []}} -->
