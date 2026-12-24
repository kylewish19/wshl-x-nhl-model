# One combined model per market, December 23, 2026
RETROSPECTIVE_RESEARCH_ONLY. Not promoted, not in the daily runner. Official v0.2.0, gates, ledgers and grades unchanged. Protocol fixed first (PROTOCOL_UNIFIED_2026-12-23.md).

Team model U1: goals for each side from the official structure, decayed goal and shot ratings, opposing starter save rate and back-to-backs; tie goal added; calibrated on earlier seasons. Goalie model G1: average of v0.1, v0.2, v0.3 and R1.

Mean Brier over five team markets, walk-forward (lower is better):
| Season | Official | Recalibrated | U1 without goalie | U1 |
|---|---:|---:|---:|---:|
| 2023-24 (development) | .22884 | .22819 | .22660 | .22676 |
| 2024-25 (development) | .23084 | .22984 | .22832 | .22807 |
| 2025-26 (seen) | .22856 | .22851 | .22828 | .22841 |
| 2026-27 to Dec 22 (600 games) | .22717 | .22649 | .22366 | .22332 |

Priced FanDuel lines, Brier and existing gates replayed:
| Market | Official | One model | No-vig | Official gate | One-model gate |
|---|---:|---:|---:|---:|---:|
| Moneyline (133) | .2374 | .2259 | .2245 | 13-40, -21.59u | 12-13, -0.54u |
| Spread (137) | .2635 | .2484 | .2463 | 25-32, -15.65u | 11-6, +5.46u |
| Total (114) | .2490 | .2485 | .2489 | 17-9, +5.97u | 7-7, +0.04u |
| Goalie saves (192) | .2567 | .2517 | .2508 | 28-36, -11.78u | 18-17, -1.27u |

- U1 closes about 89% of the moneyline and 88% of the spread Brier gap to no-vig. It does not beat no-vig in any market beyond noise. All one-model gate intervals include zero.
- U1 was worse than recalibration on totals in 2025-26 (over 6.5: +.0027, interval +.0003 to +.0051). No totals change is supported.
- Starting-goalie save rate added almost nothing. Goal and shot ratings carry the gain.
- A fixed 50/50 blend with the market almost never qualifies a bet.
- Leakage test: scrambling every result from December 10 on changed no forecast through that date.
- Actual starters were used; live use needs confirmed or expected starters. Scripts in docs/research/scripts use session-local paths and are a record, not a runner.
