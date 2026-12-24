# Unified one-model-per-market test, fixed before results (2026-12-23)
RETROSPECTIVE_RESEARCH_ONLY. Same evidence classes as PROTOCOL_2026-12-23.
Team model U1: Poisson regression of each side's goals on: official structure log mean, decayed goal ratings, decayed shot ratings, opposing starter's shrunk save rate, own/opponent back-to-back. Fitted on all earlier seasons, scored on the next. One goal added to simulated ties. Then intercept+slope calibration per market on the same earlier seasons.
Goal-rating decay {120,240,480 d} and penalty {20,50,100} chosen on 2022-24 only. Ablation without the goalie term reported. Actual starters are used (normally known by puck drop).
PRICED uses fits through 2025-26. Goalie saves G1: plain average of v0.1, v0.2, v0.3 and R1. Market blend: fixed 50/50. Existing gates unchanged.
