# Master goalie saves model M1, December 23, 2026
RETROSPECTIVE_RESEARCH_ONLY. Not promoted, not in the daily runner. Protocol fixed first. Supersedes the plain four-model average (G1) as the combined goalie candidate.

One regression on 18 inputs, weights learned from earlier seasons only.

| Season | Starts | Brier M1 / R1 | Difference (95%) |
|---|---:|---:|---:|
| 2023-24 (penalty chosen here) | 2,624 | .18916 / .18970 | -.00054 (-.00116 to +.00007) |
| 2024-25 | 2,624 | .18889 / .18964 | -.00075 (-.00145 to -.00006) |
| 2025-26 | 2,624 | .18650 / .18745 | -.00094 (-.00158 to -.00027) |
| 2026-27 to Dec 22 | 1,200 | .18238 / .18257 | -.00019 (-.00118 to +.00078) |

219 FanDuel lines: Brier no-vig .2501, M1 .2512, v0.2 .2555, R1 .2555. Replayed 4pp gate: M1 18-18, -1.77u; v0.2 34-41, -11.65u.
- Closes about 80% of v0.2's Brier gap to no-vig. Does not beat the price; no profit shown.
- The opponent-adjusted shot rating carries most of the weight. Save rate adds little.
- Leakage test passed. Do not adjust weights to improve graded FanDuel results.
- Totals: the combined team model did not improve totals (7-7 against 17-9 on 114 lines). Keep the existing totals card.

Integrated for paper tracking the same evening (`src/wshlx_nhl/master_models.py`). Live-path forecasts matched the research predictions on five dates: largest team probability difference .00015, largest expected-saves difference .0005.
