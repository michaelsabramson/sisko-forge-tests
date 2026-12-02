# card_usage_in_kess_bundle_test (early read, run still going)

Swapped card forced into opening hand (band 0). Same opponents for every list.

| List | Card | Games | Wins | Win rate | Reused |
|---|---|---|---|---|---|
| Kess | Card usage in Kess | 9709 | 870.1666666666666 | 9.0% | 0 |

Gaps (95% interval):


Card usage: how the AI handled each spell it held. 'Stuck' = held 3+ turns with enough lands to cast it and never cast (colors not checked).

| Card | Games held | Cast rate | Median affordable turns before casting | Stuck |
|---|---|---|---|---|
| Toxic Deluge | 2137 | 3% | 5 | 66% |
| Glen Elendra's Answer | 2192 | 0% | - | 57% |
| Narset's Reversal | 2088 | 23% | 1 | 57% |
| Invert Polarity | 2170 | 48% | 2 | 29% |
| Diabolic Intent | 2137 | 59% | 2 | 25% |
| Mission Briefing | 2005 | 64% | 1 | 19% |
| Counterspell | 2249 | 68% | 1 | 18% |
| Archmage Emeritus | 2069 | 58% | 1 | 13% |
| Unexpected Windfall | 2273 | 68% | 1 | 12% |
| Talrand, Sky Summoner | 2167 | 58% | 1 | 12% |
| Goblin Electromancer | 1976 | 77% | 1 | 12% |
| Storm-Kiln Artist | 2009 | 61% | 1 | 12% |
| Guttersnipe | 2008 | 72% | 1 | 10% |
| Young Pyromancer | 1898 | 78% | 1 | 10% |
| Faithless Looting | 1932 | 78% | 1 | 10% |
| An Offer You Can't Refuse | 2244 | 76% | 1 | 9% |
| Spellbook Seeker | 2347 | 68% | 1 | 9% |
| Pact of Negation | 2032 | 84% | 1 | 8% |
| Snapcaster Mage | 1915 | 80% | 1 | 8% |
| Baleful Strix | 1964 | 79% | 1 | 8% |
| Big Score | 2235 | 77% | 0 | 8% |
| Vandalblast | 2232 | 88% | 1 | 7% |
| Bedevil | 2436 | 85% | 1 | 7% |
| Torment of Hailfire | 2178 | 88% | 1 | 7% |
| Unholy Heat | 2120 | 91% | 1 | 5% |
| Night's Whisper | 2165 | 89% | 1 | 4% |
| Expressive Iteration | 2065 | 89% | 1 | 4% |
| Ledger Shredder | 1970 | 90% | 1 | 4% |
| Dimir Signet | 1928 | 88% | 0 | 4% |
| Talisman of Creativity | 1966 | 89% | 0 | 4% |
| Lightning Bolt | 2120 | 94% | 1 | 4% |
| Izzet Signet | 1981 | 88% | 0 | 3% |
| Consider | 1994 | 90% | 0 | 3% |
| Archmage's Charm | 2244 | 91% | 1 | 3% |
| Three Steps Ahead | 2075 | 93% | 1 | 3% |
| Talisman of Dominance | 1973 | 89% | 0 | 3% |
| Talisman of Indulgence | 1977 | 88% | 0 | 3% |
| Arcane Signet | 1978 | 89% | 0 | 2% |
| Chaos Warp | 2226 | 93% | 1 | 2% |
| Feed the Swarm | 2250 | 94% | 1 | 2% |
| Blasphemous Act | 1879 | 72% | 0 | 2% |
| Harmonized Trio | 1873 | 91% | 0 | 2% |
| Force of Negation | 2296 | 92% | 0 | 2% |
| Tyrant's Scorn | 2234 | 95% | 0 | 2% |
| Sleight of Hand | 2022 | 94% | 0 | 2% |
| Sheoldred's Edict | 2199 | 96% | 1 | 2% |
| Opt | 2024 | 95% | 0 | 2% |
| Dragon's Rage Channeler | 2033 | 98% | 0 | 1% |
| Coruscation Mage | 2097 | 97% | 0 | 1% |
| Third Path Iconoclast | 2028 | 96% | 1 | 1% |
| Serum Visions | 2093 | 94% | 0 | 1% |
| Sapphire Medallion | 2039 | 94% | 0 | 1% |
| Dig Through Time | 1824 | 59% | 0 | 1% |
| Kess, Dissident Mage | 571 | 92% | 1 | 1% |
| Ruby Medallion | 2000 | 94% | 0 | 1% |
| Sol Ring | 1887 | 95% | 0 | 1% |
| Preordain | 1986 | 96% | 0 | 1% |
| Frantic Search | 2324 | 95% | 0 | 0% |
| This Town Ain't Big Enough | 2247 | 87% | 0 | 0% |
| Murktide Regent | 2490 | 79% | 0 | 0% |
| Ponder | 2077 | 99% | 0 | 0% |

<!-- data {"name": "card_usage_in_kess_bundle_test", "title": "Card usage in Kess (bundle test)", "mode": "usage", "run_id": "46829422442", "finished": "2026-12-02T07:02:49Z", "arms": [{"deck": "Kess", "card": "@usage", "games": 9709, "wins": 870.1666666666666, "run_games": 9709, "run_stalls": 16, "run_clean_wins": 866, "reused": 0, "mc": "on", "label": "Card usage in Kess"}], "batching": null, "compare": [], "opponents": ["Edgar", "UrDragon", "Prossh", "Meren", "Talrand_B3", "Krenko_B3", "RafiqoftheMany_B3", "TuvasatheSunlit_B3", "Tatyova_B3", "Kykar_B3"], "cutoffs": {"n": 16, "alive": {"3": 6, "4": 8, "2": 2}, "me_alive": 14, "median_life": 34, "opp": {"RafiqoftheMany_B3": [2917, 3], "Edgar": [2951, 2], "TuvasatheSunlit_B3": [2907, 5], "Prossh": [2870, 0], "Meren": [2943, 6], "UrDragon": [2937, 3], "Tatyova_B3": [2872, 15], "Kykar_B3": [2855, 5], "Krenko_B3": [2992, 5], "Talrand_B3": [2883, 4]}, "why": {"other": 11, "time": 5}, "opp_why": {"Krenko_B3": {"other": 4, "time": 1}, "Meren": {"other": 5, "time": 1}, "Tatyova_B3": {"other": 11, "time": 4}, "Talrand_B3": {"time": 2, "other": 2}, "TuvasatheSunlit_B3": {"time": 2, "other": 3}, "Kykar_B3": {"time": 3, "other": 2}, "UrDragon": {"time": 1, "other": 2}, "Edgar": {"other": 2}, "RafiqoftheMany_B3": {"time": 1, "other": 2}}, "game_seconds": {"50": 32, "75": 49, "90": 80, "95": 109, "98": 158, "99": 221}}, "par_tally": {"games": 9709, "seats": 29127, "won": [210, 595, 1124, 1708, 2210, 2567, 2836, 3011, 3100, 3146], "opponents": ["Edgar", "Krenko_B3", "Kykar_B3", "Meren", "Prossh", "RafiqoftheMany_B3", "Talrand_B3", "Tatyova_B3", "TuvasatheSunlit_B3", "UrDragon"], "round_cap": 0, "decks": ["Kess"], "mode": "usage", "game_timeout": 900}, "speed": 1.352, "usage": {"deck": "Kess", "cards": [{"card": "Toxic Deluge", "games": 2137, "cast": 0.027, "median_wait": 5, "stuck": 0.665}, {"card": "Glen Elendra's Answer", "games": 2192, "cast": 0.0, "median_wait": null, "stuck": 0.568}, {"card": "Narset's Reversal", "games": 2088, "cast": 0.231, "median_wait": 1, "stuck": 0.567}, {"card": "Invert Polarity", "games": 2170, "cast": 0.481, "median_wait": 2, "stuck": 0.289}, {"card": "Diabolic Intent", "games": 2137, "cast": 0.593, "median_wait": 2, "stuck": 0.248}, {"card": "Mission Briefing", "games": 2005, "cast": 0.636, "median_wait": 1, "stuck": 0.195}, {"card": "Counterspell", "games": 2249, "cast": 0.683, "median_wait": 1, "stuck": 0.177}, {"card": "Archmage Emeritus", "games": 2069, "cast": 0.582, "median_wait": 1, "stuck": 0.128}, {"card": "Unexpected Windfall", "games": 2273, "cast": 0.684, "median_wait": 1, "stuck": 0.123}, {"card": "Talrand, Sky Summoner", "games": 2167, "cast": 0.577, "median_wait": 1, "stuck": 0.122}, {"card": "Goblin Electromancer", "games": 1976, "cast": 0.766, "median_wait": 1, "stuck": 0.12}, {"card": "Storm-Kiln Artist", "games": 2009, "cast": 0.607, "median_wait": 1, "stuck": 0.12}, {"card": "Guttersnipe", "games": 2008, "cast": 0.724, "median_wait": 1, "stuck": 0.102}, {"card": "Young Pyromancer", "games": 1898, "cast": 0.777, "median_wait": 1, "stuck": 0.096}, {"card": "Faithless Looting", "games": 1932, "cast": 0.78, "median_wait": 1, "stuck": 0.095}, {"card": "An Offer You Can't Refuse", "games": 2244, "cast": 0.763, "median_wait": 1, "stuck": 0.093}, {"card": "Spellbook Seeker", "games": 2347, "cast": 0.683, "median_wait": 1, "stuck": 0.085}, {"card": "Pact of Negation", "games": 2032, "cast": 0.84, "median_wait": 1, "stuck": 0.083}, {"card": "Snapcaster Mage", "games": 1915, "cast": 0.796, "median_wait": 1, "stuck": 0.081}, {"card": "Baleful Strix", "games": 1964, "cast": 0.788, "median_wait": 1, "stuck": 0.079}, {"card": "Big Score", "games": 2235, "cast": 0.772, "median_wait": 0, "stuck": 0.077}, {"card": "Vandalblast", "games": 2232, "cast": 0.884, "median_wait": 1, "stuck": 0.073}, {"card": "Bedevil", "games": 2436, "cast": 0.85, "median_wait": 1, "stuck": 0.07}, {"card": "Torment of Hailfire", "games": 2178, "cast": 0.882, "median_wait": 1, "stuck": 0.069}, {"card": "Unholy Heat", "games": 2120, "cast": 0.906, "median_wait": 1, "stuck": 0.054}, {"card": "Night's Whisper", "games": 2165, "cast": 0.894, "median_wait": 1, "stuck": 0.043}, {"card": "Expressive Iteration", "games": 2065, "cast": 0.885, "median_wait": 1, "stuck": 0.042}, {"card": "Ledger Shredder", "games": 1970, "cast": 0.897, "median_wait": 1, "stuck": 0.038}, {"card": "Dimir Signet", "games": 1928, "cast": 0.882, "median_wait": 0, "stuck": 0.038}, {"card": "Talisman of Creativity", "games": 1966, "cast": 0.89, "median_wait": 0, "stuck": 0.038}, {"card": "Lightning Bolt", "games": 2120, "cast": 0.937, "median_wait": 1, "stuck": 0.036}, {"card": "Izzet Signet", "games": 1981, "cast": 0.88, "median_wait": 0, "stuck": 0.032}, {"card": "Consider", "games": 1994, "cast": 0.898, "median_wait": 0, "stuck": 0.031}, {"card": "Archmage's Charm", "games": 2244, "cast": 0.907, "median_wait": 1, "stuck": 0.029}, {"card": "Three Steps Ahead", "games": 2075, "cast": 0.932, "median_wait": 1, "stuck": 0.027}, {"card": "Talisman of Dominance", "games": 1973, "cast": 0.893, "median_wait": 0, "stuck": 0.026}, {"card": "Talisman of Indulgence", "games": 1977, "cast": 0.884, "median_wait": 0, "stuck": 0.026}, {"card": "Arcane Signet", "games": 1978, "cast": 0.894, "median_wait": 0, "stuck": 0.024}, {"card": "Chaos Warp", "games": 2226, "cast": 0.93, "median_wait": 1, "stuck": 0.022}, {"card": "Feed the Swarm", "games": 2250, "cast": 0.936, "median_wait": 1, "stuck": 0.022}, {"card": "Blasphemous Act", "games": 1879, "cast": 0.725, "median_wait": 0, "stuck": 0.021}, {"card": "Harmonized Trio", "games": 1873, "cast": 0.911, "median_wait": 0, "stuck": 0.02}, {"card": "Force of Negation", "games": 2296, "cast": 0.923, "median_wait": 0, "stuck": 0.02}, {"card": "Tyrant's Scorn", "games": 2234, "cast": 0.95, "median_wait": 0, "stuck": 0.019}, {"card": "Sleight of Hand", "games": 2022, "cast": 0.935, "median_wait": 0, "stuck": 0.018}, {"card": "Sheoldred's Edict", "games": 2199, "cast": 0.962, "median_wait": 1, "stuck": 0.017}, {"card": "Opt", "games": 2024, "cast": 0.948, "median_wait": 0, "stuck": 0.015}, {"card": "Dragon's Rage Channeler", "games": 2033, "cast": 0.975, "median_wait": 0, "stuck": 0.015}, {"card": "Coruscation Mage", "games": 2097, "cast": 0.973, "median_wait": 0, "stuck": 0.014}, {"card": "Third Path Iconoclast", "games": 2028, "cast": 0.96, "median_wait": 1, "stuck": 0.013}, {"card": "Serum Visions", "games": 2093, "cast": 0.945, "median_wait": 0, "stuck": 0.012}, {"card": "Sapphire Medallion", "games": 2039, "cast": 0.939, "median_wait": 0, "stuck": 0.012}, {"card": "Dig Through Time", "games": 1824, "cast": 0.592, "median_wait": 0, "stuck": 0.009}, {"card": "Kess, Dissident Mage", "games": 571, "cast": 0.916, "median_wait": 1, "stuck": 0.009}, {"card": "Ruby Medallion", "games": 2000, "cast": 0.942, "median_wait": 0, "stuck": 0.008}, {"card": "Sol Ring", "games": 1887, "cast": 0.955, "median_wait": 0, "stuck": 0.007}, {"card": "Preordain", "games": 1986, "cast": 0.956, "median_wait": 0, "stuck": 0.006}, {"card": "Frantic Search", "games": 2324, "cast": 0.95, "median_wait": 0, "stuck": 0.003}, {"card": "This Town Ain't Big Enough", "games": 2247, "cast": 0.865, "median_wait": 0, "stuck": 0.002}, {"card": "Murktide Regent", "games": 2490, "cast": 0.791, "median_wait": 0, "stuck": 0.001}, {"card": "Ponder", "games": 2077, "cast": 0.987, "median_wait": 0, "stuck": 0.0}], "forced": []}} -->
