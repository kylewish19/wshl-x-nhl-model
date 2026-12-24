# Player shots master model S1, fixed before results (2026-12-24). RETROSPECTIVE_RESEARCH_ONLY
One model for shots on goal per skater, given that he plays. All inputs from earlier dates only.
Inputs: decayed shots per game (half-life 5, 15, 40 games), decayed shots per 60 (40) times decayed ice time (5, 15), ice-time trend, power-play goal rate, forward/defence, expected team shots tonight (opponent-adjusted ratings incl. arena), that matchup against the team's recent average, league shot level last 30 days, home, back-to-back, days off, experience. Early averages shrunk to position mean.
Two forms compared on 2023-24 only (fit 2022-23): Poisson regression and Poisson boosted trees. Lower log loss wins and is used after that. Count spread: negative binomial fitted on training seasons.
Walk forward: 2024-25, 2025-26 (first look for this model) and 2026-27 to Dec 22 are each scored from earlier seasons only.
Comparators: season average, last-10 average, decayed average, each with the same count spread treatment.
Main sample: players with decayed average >= 1.75 shots and at least 20 prior games (closest to those books list). Line set by the decayed average, not by the model: nearest of 1.5/2.5/3.5/4.5.
No historical shots prices are available for free, so no profit claim is possible. Paper only.
