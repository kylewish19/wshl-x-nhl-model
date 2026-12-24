# Player shots master model S1, December 24, 2026
RETROSPECTIVE_RESEARCH_ONLY. Paper only. Protocol fixed first (PROTOCOL_PLAYER_SHOTS_2026-12-24.md). 257,690 player-games, October 2021 to December 22, 2026.

Regression beat boosted trees on 2023-24 (log loss 1.57927 against 1.58067) and was used from then on. Main sample: players with a decayed average of at least 1.75 shots and 20 prior games. The test line comes from the decayed average, not from the model.

| Season | Player-games | Brier S1 | Decayed average | Season average | Last 10 |
|---|---:|---:|---:|---:|---:|
| 2023-24 (form chosen here) | 18,841 | .24160 | .24333 | .24780 | .25177 |
| 2024-25 | 16,458 | .24031 | .24164 | .24734 | .25127 |
| 2025-26 | 15,522 | .23987 | .24174 | .24680 | .25116 |
| 2026-27 to Dec 22 | 6,563 | .23980 | .24210 | .25141 | .25114 |

- S1 beat every comparator in every season; all 95% intervals exclude zero.
- Calibration 2024-25 onward (38,543): every probability band is within about two points of the actual rate. In 2025-26 the forecast ran low (44.6% over against 46.8% actual).
- Last-10 average was the worst or near-worst method every season.
- About 78% of the variation in a player's shots is count noise; S1 explained 8.1% in 2025-26.
- Not modelled: power-play time, line changes, injuries. None is in the saved data.
- No free historical shots prices exist, so nothing here shows an edge over FanDuel.
- Live path matched research forecasts exactly on four dates using truncated history (also a leakage check). Players without NHL history are skipped.

Paper tracking: `scripts/score_prop_prices.py` scores FanDuel prices saved by the private collector for shots (S1) and goalie saves (M1), plus a no-model comparison against other books' fair price at the same line. Rule fixed now: 4 points of edge and 5% expected return; other-books rule needs two or more books and positive expected return. Prices and row-level output stay private.
