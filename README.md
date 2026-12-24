# WSHL_X NHL Model

Current official version: **v0.2.0** (effective 2026-11-11). The version change promotes the goalie-save two-stage v0.2 component; team/game and skater models are unchanged from v0.1.0.

Season-long NHL prediction and grading framework for:

- Moneyline
- Puck line / spread
- Game total goals O/U
- Anytime goal scorer
- Anytime assist
- Goalie saves O/U
- Player 1+ point
- Player 2+ points

## Official workflow

1. Build the slate from the games Kyle sends.
2. Refresh current rosters, injuries, expected lines/PP units, and projected/confirmed goalies.
3. Run models **without odds**.
4. Lock the **Top 10 Probability Card**: the 10 eligible picks with the highest calibrated hit probability.
5. Add FanDuel odds after the Top 10 is locked.
6. Run the independent **Playable Price Gate** using implied probability, model edge, and expected value.
7. Save both cards separately.
8. Next day, grade both cards and calculate W-L, hit rate, Brier score/calibration, and (for priced picks) ROI.
9. Append lessons to `logs/LESSONS.md`. Change code only when evidence supports a repeatable improvement; never rewrite history.

## Data window

Initial training window: regular seasons 2021-22 through 2025-26. The live 2026-27 season is appended game by game. Historical observations are recency-weighted, so recent seasons matter more without discarding useful older samples.

Primary data sources:

- NHL public web endpoints: schedule, rosters, boxscores, play-by-play and player game logs.
- MoneyPuck downloadable data for xG, shot quality and richer skater/goalie/team features. Credit MoneyPuck.com when its data is used.

## Modeling design

This project deliberately does **not** use one generic model for everything.

- `game_goals_home` and `game_goals_away`: gradient-boosted Poisson regressors estimate expected team goals. Monte Carlo simulation derives ML, puck line and game-total probabilities.
- `player_goals`, `player_assists`, `player_points`: gradient-boosted Poisson regressors estimate expected event counts. Negative-binomial probability layers handle overdispersion and produce P(1+), P(2+), etc.
- `goalie_saves` (official v0.2): a two-stage model predicts expected shots faced and goalie save rate, combines them into expected saves, then uses a negative-binomial O/U probability layer. v0.1 is retained as a diagnostic comparator.
- Optional isotonic calibration maps raw probabilities to better out-of-sample probabilities on validation data.

All validation is chronological. Random train/test splits are prohibited because they leak future hockey context into the past.

## Selection rules

### Top 10 Probability Card

- This is always the **10 highest-probability eligible bets produced by the models across the entire slate**.
- Odds are completely invisible to this stage.
- Rank all eligible candidate picks by calibrated model probability and lock exactly 10 when at least 10 eligible markets exist.
- Do not diversify by market or game unless a future documented rule explicitly changes this; pure probability rank controls selection.
- A pick remains in this cohort even if its later sportsbook price is poor.
- Track W-L, hit rate, Brier/calibration, and performance by market/probability band.

### Official Playable Card v2 (from 2026-12-26)

- Owner decision of 2026-12-24. Picks come from the combined master models (`config/dec23_master_models.json`) for moneyline, spread, total goals and goalie saves, using the same edge and expected-return gate.
- Every prop carries a label from `config/playable_card_v2.json`: spread is **Watch**; moneyline, total goals and goalie saves are **Don't bet yet**. No label means a proven bet, and labels change only by a dated owner decision.
- Produced by the unified daily run as `playable_v2_card.csv` / `.txt`. If the master models fail there is no card; the old card is never substituted.
- Own record from 0-0: `data/results/playable_v2_ledger.csv`. Goal scorers are not on this card.

### Background: former Playable Price Card (v0.2.0)

Official through 2026-12-25; from 2026-12-26 it keeps running unchanged for comparison only, with its existing record.


- Created only **after** the Top 10 Probability Card is locked and FanDuel odds are supplied.
- Evaluate the **full eligible slate**, not only the Top 10.
- Model probabilities never change because of odds.
- Include every candidate that clears the documented market-specific probability edge and expected-value gates; the card is **not forced to exactly 10 picks**.
- Track this cohort independently: W-L, hit rate, units/ROI, edge calibration, market splits, and closing-line value when available.
- Grade both official cards after every slate and use the growing prospective evidence to decide whether lessons or code changes are justified.

## Important slate rules

- A FanDuel-listed goalie-save line is eligible immediately; separate starter confirmation is not required.
- If the listed goalie does not start and FanDuel voids the market, grade the wager VOID. If he starts and later leaves, grade the recorded saves unless the sportsbook itself voids it.
- Injured/out players are excluded. Questionable players require an availability flag.
- Current line/PP role matters heavily for player props, especially early in the season.
- No same-day result information may enter prediction features.

## Quick start

```bash
python -m venv .venv
# Windows
.venv\\Scripts\\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
pytest -q
```

Train from prepared feature tables:

```bash
python scripts/train_models.py --data-dir data/processed --model-dir models
```

Create a probability card from a slate candidate CSV:

```bash
python scripts/make_cards.py \
  --candidates data/manual/candidates.csv \
  --top10-out data/picks/top10.csv
```

After odds are added to the candidate file:

```bash
python scripts/make_cards.py \
  --candidates data/manual/candidates_with_odds.csv \
  --top10-out data/picks/top10.csv \
  --playable-out data/picks/playable.csv
```

Grade a locked card:

```bash
python scripts/grade_card.py \
  --picks data/picks/top10.csv \
  --results data/results/results.csv \
  --out data/results/top10_graded.csv
```

## Versioning

- `v0.1.x`: plumbing/bug fixes only.
- `v0.x.0`: justified model/feature change after grading evidence.
- Every change gets an entry in `logs/LESSONS.md` with the problem, evidence, change, and expected effect.
