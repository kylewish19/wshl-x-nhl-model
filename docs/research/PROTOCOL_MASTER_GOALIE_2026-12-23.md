# Master goalie saves model M1, fixed before results (2026-12-23). RETROSPECTIVE_RESEARCH_ONLY
One Poisson regression of saves on all inputs at once, weights learned from earlier seasons only, scored on the next season.
Inputs: opponent-adjusted shot rating; shots allowed by own team last 5/10/20; shots taken by opponent last 5/10/20; goalie shots faced last 20; career save rate (shrunk); save rate last 20; expected goal margin and total from decayed goal ratings (game script); home; own/opponent back-to-back; days rest; starts last 7 days; past short-start rate.
Ridge {5,50,500} chosen on 2023-24 only. Spread of outcomes: empirical ratio on the training seasons. Priced lines use fits through 2025-26, existing 4pp/5% gate. Comparators: R1, v0.2, average of four, no-vig.
