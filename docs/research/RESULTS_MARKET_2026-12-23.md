# What is worth betting: test on nearly 3,200 priced games, December 23, 2026
RETROSPECTIVE_RESEARCH_ONLY. Nothing promoted; official v0.2.0, gates, ledgers and grades unchanged. Rules fixed first: PROTOCOL_MARKET_2026-12-23.md.

Prices: public repo nielsenz/odds-api-current-save at 6b1317b (captures of The Odds API). Raw prices are not republished here. FanDuel morning moneylines: 1,312 games 2024-25, 1,311 games 2025-26, 566 games 2026-27. FanDuel morning totals and spreads exist for 2026-27 only; BetMGM and Caesars used for 2023-24, BetMGM for 561 games of 2025-26 (added after the protocol because FanDuel lacked them).
Validation: 125 of 132 of the owner's submitted 2026-27 moneyline prices matched within one probability point; median difference zero.
"Official" is the v0.1 team structure with neutral context, not the exact locked daily forecast.

| Bet | 2023-24 | 2024-25 | 2025-26 | 2026-27 |
|---|---:|---:|---:|---:|
| ML official gate | | 247-435, -49.5u | 204-323, -16.2u | 69-160, -56.3u |
| ML U1 gate | | 134-176, -13.3u | 132-135, +2.6u | 41-52, -11.2u |
| ML every favorite | | 774-506, -46.8u | 701-560, -105.2u | 333-204, +4.0u |
| Totals official gate | 117-107, +5.1u (MGM); 124-109, +13.4u (Caesars) | | 30-38, -10.0u (MGM) | 36-50, -19.6u (FD) |
| Spread official gate | 443-302, -10.9u (MGM); 430-315, -24.6u (Caesars) | | 217-123, +6.6u (MGM) | 140-119, -33.8u (FD) |
| Spread U1 gate | 173-152, -18.6u (MGM); 188-159, +6.8u (Caesars) | | 81-46, +11.4u (MGM) | 35-23, +11.7u (FD) |

- Moneyline, 3,189 games: weight on U1's disagreement with FanDuel .07 (SE .20). The model adds no measurable information to the price.
- Totals: all 28 official Playable totals (19-9) were found and every result agrees. The rebuilt gate selects 21 bets on submitted games (12-9, +1.4u) and 65 on games not submitted (24-41, -21.0u). The 19-9 record does not generalize this season.
- Spread U1 is the only candidate that was positive in both recent samples (116-69, +23.1u), but it lost at BetMGM in 2023-24 and every interval includes zero.
- FanDuel was almost never better than the average fair price of other books, so price comparison offers no volume.
- No tested rule was profitable in every season. No simple blind side was either.
- No free source of historical goalie saves prices was found.
