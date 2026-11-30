# Travel research protocol — 2026-11-29
The recovered dataset is a historical feature table, not a trained model or an official pick card. Source run 46335526598, artifact 15340085729, member team_travel_features.parquet SHA256 336356af414322f500e55738cd2708bbdb250d5e7b688021b9a2ad6966bdd0bb.

## Fixed definitions
Incoming leg is straight-line distance between successive scheduled game venues. Windows include legs ending at the current scheduled start and in the preceding 72/168/336 hours; the first game of each team-season has unknown incoming travel. A complete window requires an observed game at/before the window boundary and no unknown included leg. East/west means positive/negative clock offset at the same instant, not route direction. Scheduled start-to-start hours are not time resting. No playoffs, preseason, practice, home stops, flights or actual travel times inferred. Opponent columns are joined by game and team identity, not by result.

## Next validation (predeclared)
- Freeze definitions above; do not optimize distance windows or thresholds against the already observed 2025-26 and current-season historical evaluation cohorts.
- First inspect descriptive coverage and correlations on development seasons 2022-23/2023-24 only. Prespecified hypotheses: incoming distance and clock-shift magnitude interact with consecutive-game-day schedules; own versus opponent cumulative workload may affect team goal and shot-volume predictions. No causal conclusions.
- If training a challenger, use development seasons only for fits and 2024-25 for calibration. Maintain identical paired feature coverage and missing flags, report baseline and challenger on common cases. Do not promote from these observed historical data. Fresh pregame schedules must be captured before puck drop for future prospective evaluation; actual future schedule corrections must not replace locked input.
- First fresh slate priority remains validating already integrated research cards, not introducing untested travel predictions. No travel features in official v0.2.0 or existing research cards until separate review.
