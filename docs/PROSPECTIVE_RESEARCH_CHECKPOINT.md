# Prospective research checkpoint — 2026-11-29

## Freeze and review
Official v0.2.0, original Top10 and official price gates remain unchanged. Retain the existing unified research cards, including goalie v0.1/v0.2/v0.3, original strict three-way goalie consensus, Poisson and short empirical mixture, ATG strict and fallback guard, moneyline direct margin and fixed 50/50 market shrink. Negative-binomial distribution, fatigue and conditional feature experiments remain archived diagnostics, not daily models. Do not tune again on the already inspected 2025-26 or 2026-27 through Nov24 evaluation sets.

Review gates (research planning choices, not statistical power guarantees):
- First new clean slate: verify actual unified pregame artifacts and postgame grade plumbing, exact matched identities/prices, cutoff, all-source hashes, and isolated failures. No promotion.
- After at least 100 settled common goalie lines over at least 10 new slate dates: compare probabilities, count MAE, Brier and log loss on matched identities only, with paired by-game uncertainty and per-slate sensitivity. Keep original price gates. This is an interim review, not automatic promotion.
- At least 100 settled qualified selections per challenger before a formal price performance review; report uncertainty, flat-unit returns, sample sizes, voids and overlap. No forced volume or automatic promotion. Strict consensus and zero-qualifier dates must be recorded independently. Samples may need to be substantially larger.
- For ML, append all paired original FanDuel prices and locked odds-blind probabilities plus final outcomes, separate from historical recovered cohort. Review after at least 100 new distinct games, do not fit and validate a learned calibrator on the same games. Stage B only for market-aware research.
- For ATG use matched identity universe, distinguish fallback and established rows; evaluate both calibration and qualification results. Do not tune thresholds using known winners.

Preserve source IDs and immutable hashes. No late-lock, replay, diagnostic or already graded date may enter a fresh prospective cohort. Do not manufacture picks for missing models or markets. Preserve existing official cumulative totals and all previous research cohorts.

## Operational next steps
Validate existing daily integration on next user-supplied pregame FanDuel slate; grade only once all games are final. Original raw history artifacts expire December 25, 2026. Exact copies of twelve archives were verified and committed to private-data main by run 46333194365; active runner migration to authenticated restore remains outstanding. Do not move raw backups into public git or disclose private tokens. No PuckAPI calls or paid work while paused.

Moneyline cohort capture: core grader now proposes `official/moneyline_game_cohort.csv` and `official/proposed_moneyline_prospective_game_cohort.csv`, even when no research artifact is supplied. Review prior-ledger hashes (including historical cohort hash), exact output hashes and absent-file state before publication to `data/results/moneyline_prospective_game_cohort.csv`. Keep the 51-game historical dataset separate. Reject replays and dates already represented in either cohort. No model fitting.
