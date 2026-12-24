# NHL MODEL — CURRENT STATE

Version: **v0.2.0 official**  
Shadow experiments: **Playable Price shadow v0.3**, **goalie simulation v0.3 research**, and skater/ATG research tracks  
Season: **2026-27**  
Repository: **kylewish19/wshl-x-nhl-model**  
Branch: `main`

## Core workflow / locked rules
- Use only games the user supplies for the daily slate.
- Refresh current rosters, injuries, projected lines/PP roles, rest/back-to-back context and current goalie context before the final run.
- Probability stage is **odds-blind**: sportsbook markets/thresholds define the candidate universe, but prices cannot influence model probabilities or Top 10 ranking.
- Produce exactly **10 highest model-probability eligible bets** across the full slate for the Top 10 Probability Card. No forced diversity.
- Lock Top 10 before applying FanDuel prices.
- Apply the Official Playable Price Gate to the full eligible candidate universe. Official card remains uncapped.
- Official playable gates: minimum EV 5%; edge thresholds ML/spread/total 3%, anytime goal 5%, assist 4%, goalie saves 4%, 1+ point 4%, 2+ point 5%.
- Grade Top 10 and Official Playable separately; track W-L, hit rate, Brier/calibration, and flat-stake units/ROI for Playable.
- Structural predictive changes require repeated prospective evidence; implementation/data bugs may be fixed immediately and logged.
- Never rewrite historical locked picks.
- Any slate finalized after the first scheduled puck drop is tagged **LATE_LOCK** and excluded from clean prospective cumulative records and shadow-promotion samples.
- Skipped dates stay skipped.

## Goalie-save eligibility policy — effective 2026-10-05
- If the user sends a FanDuel goalie-save line, use that goalie and exact line immediately.
- Separate starter confirmation is not required.
- If the listed goalie does not start and FanDuel voids the wager, grade **VOID** rather than loss.
- If the goalie starts and later leaves injured, the prop remains graded from his recorded saves unless the sportsbook itself voids it; Oct. 9 Shesterkin U26.5 therefore graded WIN after he started and made 13 saves.

## Official modeling state
- **v0.2.0 is the production model effective 2026-11-11.** The only promoted predictive component is goalie saves; team/game and skater components remain the prior v0.1.0 implementations.
- Training seasons: 2021-22 through 2025-26, with current 2026-27 context appended prospectively.
- Team/game markets: team-goal Poisson hybrid plus opening-season strength/current context.
- Skater goal/assist/point thresholds: transition/count-rate models with probability transforms.
- Official goalie v0.2: two-stage expected-shots-faced + save-rate model with negative-binomial O/U probabilities. v0.1 remains stored as a diagnostic comparator.
- Goalie v0.2 promotion was justified on 2026-11-11 after clearing the pre-written clean prospective review rule.

## Clean prospective record through 2026-10-09
- Sep 29 Top 10: 7-3; Playable: 7-10, -0.9502u.
- Sep 30 Top 10: 6-4; Playable: 6-4, +1.2905u.
- Oct 1 skipped.
- Oct 2 Top 10: 7-3; Playable: 6-2, +4.4427u.
- Oct 3 LATE_LOCK; excluded from clean cumulative.
- Oct 4 Top 10: 7-3; Playable: 5-5, -0.8231u.
- Oct 5 Top 10: 3-6 + 1 VOID; Playable: 1-26, -25.0909u.
- Oct 6 Top 10: 7-3; Playable: 6-14, -9.4475u.
- Oct 8 LATE_LOCK; excluded from clean cumulative.
- Oct 9 Top 10: **4-6**; Playable: **1-3, -2.2424u**.

Clean cumulative:
- **Top 10: 41-28 settled (59.42%)**, expected wins 47.7692, Brier 0.2418.
- **Official Playable: 32-64 (33.33%)**, **-32.8209u**, **-34.19% ROI**, Brier 0.2403.

## Playable Price shadow v0.3 — active shadow, started 2026-10-08
Official Playable remains the control. v0.3 does not alter v0.1 probabilities or Top 10.

v0.3 rules:
1. One-sided market-level reliability haircut using only clean settled Official Playable observations strictly before the target slate; it may reduce raw probability but never increase it.
2. Exclude same-day results and LATE_LOCK evidence from the reliability haircut.
3. Quarantine `limited_history_fallback` and `rookie_projection_fallback` rows.
4. Temporarily quarantine **all anytime-goal wagers** while the market is recalibrated.
5. Absolute adjusted-probability floors: spread 55%, total 55%, assist 50%, goalie saves 58%, 1+ point 55%, 2+ points 45%; moneyline has no hard probability floor.
6. Apply the same official market-specific edge thresholds and 5% minimum EV to the adjusted probability.
7. One executable shadow wager per substantially correlated player/team/goalie cluster; prefer higher calibrated hit probability, then EV.

Promotion review:
- At least **20 new clean independent decisions**, preferably 20-30+.
- Must beat the Official Playable control prospectively on calibration/Brier and flat-stake ROI without materially harming stronger markets.
- LATE_LOCK decisions do not count.
- Oct. 8 was LATE_LOCK and does not count.
- Oct. 9 was the **first clean v0.3 decision**: Rangers ML +118, LOSS. Current clean v0.3 record: **0-1, -1.0u**. No promotion inference.

## Goalie v0.2 historical shadow / current official status
- v0.2 architecture: expected shots faced -> save rate -> expected saves -> negative-binomial O/U probability.
- **Promoted to OFFICIAL effective 2026-11-11.** v0.1 remains the diagnostic control.
- Promotion requires matched prospective FanDuel-listed comparisons, no earlier than 20 clean settled props, and convincing improvement in expected-save MAE plus Brier/calibration without directional bias.
- Oct. 5 matched six-goalie diagnostic favored v0.2 on MAE/Brier.
- Oct. 6 clean 17-goalie comparison also favored v0.2: directional 10-7 vs v0.1 7-10; Brier about 0.2584 vs 0.2896; expected-saves MAE about 4.64 vs 5.03.
- Oct. 8 LATE_LOCK diagnostic went the other way slightly: v0.1 12-7 vs v0.2 11-8; Brier 0.2546 vs 0.2570; MAE 6.5225 vs 6.7184.
- Oct. 9 clean two-goalie comparison: both versions went **1-1** directionally. v0.2 had better Brier (**0.1732 vs 0.2611**) and expected-saves MAE (**6.0907 vs 7.5031**), but two props are far too few for promotion.
- Evidence remains mixed, so **no promotion yet**.

## 2026-10-08 grading — LATE_LOCK diagnostic only
The full Oct. 8 model workflow began at 7:00:11 PM ET, seconds after the first scheduled puck drop. No live scores, outcomes, in-game odds or Oct. 8 game data were used, but standing rules require exclusion from clean records.

Top 10:
- **8-2 (80.0%)**
- Expected wins 7.6314
- Brier 0.1551

Official Playable:
- **14-15 (48.28%)**
- **-2.0136u**, **-6.94% ROI**
- Expected wins 15.7256
- Brier 0.2166
- ATG went 0-4; goalie saves 6-5; assists 2-0; totals 3-3.

Playable v0.3 shadow:
- **4-4**, **-0.1721u**, **-2.15% ROI**
- Calibrated expected wins 4.5063
- Brier 0.2635
- It avoided all four Official Playable ATG losses and materially reduced the loss, but selected-subset Brier was worse and it withheld several winning props.
- **Does not count toward promotion sample because Oct. 8 was LATE_LOCK.**

## 2026-10-09 grading — CLEAN
Final: Washington 3, Rangers 1.

Top 10:
- **4-6 (40.0%)**
- Expected wins 5.8096
- Brier 0.2987
- Wins: Shesterkin U26.5 saves, J.T. Miller 1+ point, Tom Wilson 1+ point, Pavel Dorofeyev 1+ point.
- Losses: NYR +1.5, Zibanejad 1+ point, Thompson O22.5 saves, Over 5.5, Adam Fox 1+ point, Ovechkin 1+ point.

Official Playable:
- **1-3 (25.0%)**
- **-2.2424u, -56.06% ROI**
- Brier 0.3293
- Only winner: Shesterkin U26.5 saves.

Playable v0.3:
- Rangers ML +118 — LOSS.
- Clean record now **0-1, -1.0u**.

## Ladder Challenge
- 2026-10-A: Day 1 VAN +1.5 WIN; Day 2 OTT-BOS O5.5 LOSS — challenge ended.
- 2026-10-B: Day 1 Dobes U26.5 saves LOSS — challenge ended.
- 2026-10-C Day 1 (Oct. 8): Devin Cooley U28.5 saves -120 — WIN.
- 2026-10-C Day 2 (Oct. 9): Logan Thompson O22.5 saves -104 — **LOSS (21 saves)**.
- **Challenge 2026-10-C ended on Day 2.**

## Current lessons / actions
- Keep v0.1.0 official and do not change Top 10 structure from one one-game 4-6 slate.
- Keep Official Playable as the control; performance remains poor enough that v0.3 testing is still justified.
- Keep Playable v0.3 shadow-only and maintain the ATG quarantine; it has only one clean decision so far.
- Keep goalie v0.2 shadow-only; continue matched clean comparisons rather than promoting on mixed/small-sample evidence.
- Full-slate lock must be completed before the first scheduled puck drop to count toward clean records or shadow promotion.
- Do not retroactively apply v0.3 to historical official records as if it had been live.

## Key current files
- `data/results/season_summary.csv`
- `data/results/ladder_summary.csv`
- `data/results/2026-10-09_top10_graded.csv`
- `data/results/2026-10-09_playable_graded.csv`
- `data/results/2026-10-09_playable_shadow_v0.3_graded.csv`
- `data/results/2026-10-09_goalie_shadow_graded.csv`
- `data/results/2026-10-09_summary.csv`
- `data/model_runs/2026-10-09_postgame_review.json`
- `data/model_runs/2026-10-09_postgrade_review.json` (this file contains Oct. 8 grading review created on Oct. 9)
- `config/playable_price_shadow_v0.3.yaml`
- `src/wshlx_nhl/selection_shadow.py`


## 2026-11-08 RESUME REFRESH — COMPLETE
After the Oct. 9 slate, the project paused for roughly one month. Before resuming betting, the model was refreshed through the Nov. 8 current-season sample without rewriting official historical predictions.

Refresh scope:
- **276 completed 2026-27 regular-season games**
- **552 team-game rows**
- **32 teams**
- **74 goalies with at least one 2026-27 start**
- **717 current-roster skaters**
- **727 current-season skater stat rows**

Team/game and goalie-current-context pipelines now include the missed month of completed games. Same-day injuries, scratches, projected lines, PP units, rest and goalie context still must be refreshed before each slate.

### New skater current-season shadow
Audit found that established-skater official v0.1 remains primarily anchored to 2025-26 transition inputs. To measure the value of November form without corrupting the official comparison, a new shadow was added:

**SKATER_CURRENT_SEASON_BLEND_SHADOW_V0_2 — SHADOW_ONLY**

Formula: empirical-Bayes blend of official v0.1 expected rate with actual 2026-27 counts.
- goals: 12-game prior weight
- assists: 10-game prior weight
- points: 10-game prior weight

It has **no Official Top 10 or Official Playable influence yet** and must be tracked prospectively before promotion.

Key files:
- `scripts/build_resume_snapshot.py`
- `scripts/build_current_season_fast_snapshot.py`
- `config/skater_current_season_shadow_v0.2.yaml`
- `data/context/2026-11-08_resume_context.md`
- `logs/2026-11-08_RESUME_REFRESH.md`
- `data/model_runs/2026-11-08_resume_refresh.json`

Both full and fast Nov. 8 refresh workflows completed successfully.

Historical clean record remains unchanged:
- Top 10: **41-28 (59.42%)**
- Official Playable: **32-64 (33.33%), -32.8209u, -34.19% ROI**
- Playable v0.3: **0-1, -1.0u**

Skipped dates remain skipped. Do not retroactively manufacture picks for the break.


## Market scope change — effective 2026-11-08
From this point forward, the active NHL betting workflow is limited to:
- **Spread / puck line**
- **Moneyline**
- **Game total goals O/U**
- **Anytime goal scorer**
- **Goalie total saves O/U**

Temporarily excluded from daily cards and tracking unless the user explicitly re-adds them:
- 1+ point
- 2+ points
- 1+ assist / anytime assist
- other skater props

Top 10 Probability Card and Official/Shadow Playable systems should rank/filter only the active market universe above.
Goalie v0.1/v0.2 shadow tracking continues.
Playable Price v0.3 continues, with the ATG quarantine policy still active unless separately changed.


## 2026-11-08 CORE MARKET SLATE — CLEAN PREGAME LOCK
Market universe was restricted by user to spread, moneyline, game total, anytime goal, and goalie saves only.

User-supplied games:
- VGK@BUF
- TBL@WPG
- NJD@TOR
- PHI@CGY
- PIT@ANA

Lock completed about **2:08 PM ET**, before the first supplied game (VGK@BUF, 3:30 PM ET). Same-day Nov. 8 games were excluded from pregame training/current-form tables.

Top 10 expected wins sum: **6.8222**.
Official Playable: **10 selections**.
Playable Price v0.3: **1 selection — Toronto ML +128**, calibrated probability 48.88%, calibrated expected ROI +11.45%.

Top 10:
1. Calgary +1.5 — 74.995%
2. Buffalo +1.5 — 72.84%
3. Toronto +1.5 — 72.25%
4. Pittsburgh +1.5 — 70.10%
5. Colten Ellis O22.5 saves — 70.01%
6. Devin Cooley O22.5 saves — 69.93%
7. Anthony Stolarz U27.5 saves — 68.44%
8. Winnipeg +1.5 — 64.83%
9. Dan Vladar U24.5 saves — 60.03%
10. Tampa Bay ML — 58.80%

Official Playable contains four fallback ATG longshots (William Stromgren, Zack MacEwen, Cole Knuble, Trevor Connelly), four goalie props, Toronto ML, and Toronto +1.5. v0.3 quarantines all ATGs and all four goalie props after reliability/floor rules, leaving only Toronto ML.

Goalie v0.1/v0.2 directional agreements:
- Ellis Over
- Skinner Over
- Hellebuyck Over
- Stolarz Under
- Cooley Over
- Vladar Under
- Silovs Under
Vasilevskiy is near 50/50 in both versions; both preferred Over by price-selection logic even though raw Under probability is slightly higher.

Current-season ATG shadow leaders:
- Kyle Connor 47.38%
- Cutter Gauthier 46.14%
- Auston Matthews 42.35%
- Tage Thompson 41.35%
- Jack Hughes 41.35%
- Jake Guentzel 40.75%
- William Nylander 40.24%

Identity audit corrected naming variants (Mitch Marner, Nick Paul, Jake McCabe, Nick Robertson, Viggo Bjorck/Björck). Audit had **no impact** on Top 10, Official Playable, or v0.3 card.

Key files:
- `data/model_runs/2026-11-08_top10.csv`
- `data/model_runs/2026-11-08_playable.csv`
- `data/model_runs/2026-11-08_playable_shadow_v0.3.csv`
- `data/model_runs/2026-11-08_goalie_predictions.csv`
- `data/model_runs/2026-11-08_atg_current_shadow_summary.json`
- `data/model_runs/2026-11-08_core_lock_summary.json`


## 2026-11-08 GRADING — COMPLETE
Final scores:
- VGK 4-1 BUF
- WPG 4-3 TBL
- NJD 4-0 TOR
- CGY 4-3 PHI (OT)
- ANA 5-2 PIT

### Top 10
**5-5 (50.0%)**, expected wins 6.8222, Brier 0.2916.
Wins: Calgary +1.5; Devin Cooley O22.5 saves; Anthony Stolarz U27.5 saves; Winnipeg +1.5; Dan Vladar U24.5 saves.
Losses: Buffalo +1.5; Toronto +1.5; Pittsburgh +1.5; Colten Ellis O22.5 saves; Tampa Bay ML.

### Official Playable
**3-7, -4.3974u, -43.97% ROI**, Brier 0.1871.
The four limited-history fallback ATGs (William Stromgren, Zack MacEwen, Cole Knuble, Trevor Connelly) all lost.
Winners: Stolarz U27.5; Cooley O22.5; Vladar U24.5.

### Playable v0.3
Toronto ML +128 — LOSS.
Clean prospective record now **0-2, -2.0u**.
v0.3 correctly withheld all four fallback ATG losses, but still has only two clean decisions and remains SHADOW_ONLY.

### Goalie v0.1 vs v0.2
Both directional cards: **4-4**.
- v0.1 Brier 0.2316, expected-saves MAE 3.3029
- v0.2 Brier 0.2420, expected-saves MAE 3.6486
v0.1 was slightly better on this slate; no promotion.

### Current-season ATG shadow
Top 10 shadow scorers: **2-8**, expected 4.1034, Brier 0.2048.
Winners: Cutter Gauthier (3 goals) and Brandon Hagel.
Official v0.1 ATG top 10 went **3-7**, expected 3.6145, Brier 0.2206.
The shadow had a better Brier but fewer hits on one slate; keep SHADOW_ONLY.

### Updated clean records
- Top 10: **46-33 (58.23%)**, Brier 0.2481
- Official Playable: **35-71 (33.02%)**, **-37.2183u, -35.11% ROI**, Brier 0.2353
- Playable v0.3: **0-2, -2.0u**

### Lessons
- Official Playable remains vulnerable to limited-history fallback ATG inflation; v0.3 quarantine continues to be justified.
- Do not promote v0.3 yet: only two clean prospective selections.
- Do not promote goalie v0.2: this slate favored v0.1 slightly.
- Do not promote the current-season ATG shadow from one slate.
- No official v0.1 structural change from this single restart slate.


## 2026-11-09 POST-GRADE DEVELOPMENT
Active-market clean Official Playable diagnostics through Nov. 8:
- Anytime goal: **1-15, -13.80u, -86.25% ROI**
- Goalie saves: **11-18, -8.2832u, -28.56% ROI**
- Moneyline: **6-8, +0.3349u, +2.39% ROI**
- Spread: **7-7, -2.7325u, -19.52% ROI**
- Total: **4-2, +1.2109u, +20.18% ROI**

Official v0.1 remains unchanged. Playable v0.3 keeps the full ATG quarantine.

New research track:
**ATG_CONSENSUS_SHADOW_V0_1 — SHADOW_ONLY**
- excludes limited-history / rookie fallback projections
- requires current GP >= 8 when available
- consensus probability = lower of official v0.1 ATG probability and current-season ATG shadow probability
- consensus probability >= 30%
- model disagreement <= 12 percentage points
- edge >= 5%
- expected ROI >= 5%
- promotion review no earlier than 25 clean prospective decisions

Files:
- `src/wshlx_nhl/atg_consensus_shadow.py`
- `scripts/build_atg_consensus_shadow.py`
- `config/atg_consensus_shadow_v0.1.yaml`
- `tests/test_atg_consensus_shadow.py`
- `data/results/market_diagnostics_through_2026-11-08.csv`
- `logs/2026-11-09_POSTGRADE_DEVELOPMENT.md`

The ATG consensus shadow does not alter Official Top 10, Official Playable, or Playable v0.3.


## 2026-11-09 CORE MARKET SLATE — CLEAN PREGAME LOCK
Games supplied:
- NYR@EDM — 8:00 PM ET
- PHI@VAN — 9:30 PM ET
- NYI@SJS — 10:00 PM ET

Lock completed about **7:11:54 PM ET**, before the 8:00 PM opener. Same-day Nov. 9 games were excluded from training/current-form inputs.

Luke Glendening was excluded from ATG eligibility after NHL projected lineup listed him scratched.

### Top 10
1. Joseph Woll O22.5 saves — 79.00%
2. Vancouver +1.5 — 71.59%
3. San Jose +1.5 — 70.16%
4. Rangers +1.5 — 66.10%
5. Yaroslav Askarov O23.5 saves — 64.79%
6. Devon Levi O22.5 saves — 63.72%
7. Leevi Merilainen O22.5 saves — 63.72%
8. NYI-SJS U6.5 — 59.12%
9. Ilya Sorokin O23.5 saves — 58.77%
10. Edmonton ML — 57.19%
Expected wins sum: **6.5416**.

### Official Playable
8 selections:
- Cole Knuble ATG +550 — 24.39%
- Joseph Woll O22.5 -112 — 79.00%
- Devon Levi O22.5 -102 — 63.72%
- Yaroslav Askarov O23.5 -118 — 64.79%
- Connor McDavid ATG +115 — 53.36%
- Leevi Merilainen O22.5 -132 — 63.72%
- Ilya Sorokin O23.5 -118 — 58.77%
- NYI-SJS U6.5 -120 — 59.12%

### Playable v0.3 shadow
2 selections:
- Joseph Woll O22.5 -112 — calibrated 60.06%
- NYI-SJS U6.5 -120 — calibrated 59.12%

### Goalie v0.1 vs v0.2
Same direction:
- Garand O24.5
- Levi O22.5
- Merilainen O22.5
- Askarov O23.5
- Sorokin O23.5

Strong disagreement:
- **Joseph Woll O22.5:** v0.1 Over 79.00%; v0.2 Under 60.44%.

### ATG research tracks
Official v0.1 top scorers:
McDavid 53.36%, Draisaitl 43.19%, Celebrini 42.41%, Horvat 33.84%, Zibanejad 33.32%.

Current-season shadow top:
Draisaitl 53.52%, McDavid 47.39%, Celebrini 37.50%, Horvat 34.69%, Bouchard 33.68%.

ATG consensus shadow produced **0 qualifying selections**. No player passed all consensus, disagreement, edge and EV gates.

Key files:
- `data/model_runs/2026-11-09_top10.csv`
- `data/model_runs/2026-11-09_playable.csv`
- `data/model_runs/2026-11-09_playable_shadow_v0.3.csv`
- `data/model_runs/2026-11-09_goalie_predictions.csv`
- `data/model_runs/2026-11-09_atg_official_top10.csv`
- `data/model_runs/2026-11-09_atg_current_shadow_top10.csv`
- `data/model_runs/2026-11-09_atg_consensus_shadow.csv`
- `data/model_runs/2026-11-09_core_lock_summary.json`

## Next-task rule
For the next user-supplied slate: refresh current context; score v0.1 probabilities odds-blind; include FanDuel-listed goalie-save props immediately; lock the full Top 10 **before first puck**; apply Official Playable prices afterward; also generate Playable v0.3 shadow for prospective comparison; continue matched goalie v0.1/v0.2 tracking; and start a fresh ladder challenge if the user wants to continue the ladder.

## 2026-11-10 grading — LATE_LOCK diagnostic
- Top 10: **8-2 (80.0%)**, expected wins 7.1492, Brier 0.1634.
- Official Playable: **8-5, +1.0451u (+8.04% ROI)**, Brier 0.1414.
- Playable Price v0.3: **2-0, +1.8130u**; diagnostic only.
- Official goalie v0.1 directional board: **8-5**.
- Goalie v0.2 directional board: **5-8**.
- This slate remains excluded from clean cumulative records because the computational lock finished after the first puck drop.

## 2026-11-11 GOALIE MODEL REVIEW / PROMOTION
The goalie market was audited across the recorded clean prospective v0.1/v0.2 matched slates from Oct. 6, Oct. 9, Nov. 8 and Nov. 9.

Clean prospective matched sample (**33 goalie props**):
- **v0.1:** 15-18 (45.5%), saves MAE **5.298**, pick Brier **0.275**.
- **v0.2:** 19-14 (57.6%), saves MAE **4.963**, pick Brier **0.244**.

This clears the Oct. 5 pre-written promotion rule: at least 20 clean matched props plus improvement in expected-save MAE and probability calibration/Brier without a worse directional record.

### Promotion decision
- Overall official model version advances to **v0.2.0** effective **2026-11-11**.
- **Goalie v0.2 becomes the official goalie-save probability source** for both Top 10 ranking and Official Playable Price evaluation.
- v0.1 goalie probabilities remain recorded as a diagnostic control.
- The normal goalie playable gate remains unchanged: **4% minimum edge + 5% minimum expected EV**.
- Historical cards are never rewritten.

### Goalie simulation v0.3 research result
A separate v0.3 experiment was built with current-season retraining, 20-game/start baselines and shots-faced -> save-rate Monte Carlo simulation. Seven normalized FanDuel boards (72 matched starts; clean and LATE_LOCK kept separate) were replayed with date-safe training cutoffs.

Clean backfill comparison (40 rows):
- v0.1: 17-23, MAE 5.794, Brier 0.293.
- v0.2: **20-20, MAE 5.358, Brier 0.248**.
- v0.3: 20-20, MAE 5.538, Brier 0.260.

At the existing 4% goalie edge gate on clean rows:
- v0.2: **9-6, +1.7342u, +11.56% ROI**.
- v0.3: **6-9, -3.6844u, -24.56% ROI**.

Therefore **v0.3 is NOT promoted**. It remains research-only. More complexity did not improve the actionable goalie card.

## Next-task rule — effective 2026-11-11
For the next user-supplied slate: refresh current context; run team/game and ATG components as before; run **goalie v0.2 as the official goalie-save model**; retain v0.1 goalie diagnostics and v0.3 research only; lock Top 10 before first puck; then apply FanDuel prices to the full universe for Official Playable. Do not revert official goalie probabilities to v0.1.

## 2026-11-11 CORE MARKET SLATE — CLEAN PREGAME LOCK
Six supplied games:
- TBL@BUF
- NYR@CGY
- PHI@EDM
- UTA@VGK
- PIT@SJS
- NSH@ANA

Final lock completed at approximately **5:46 PM ET**, before the 7:00 PM ET opener. No same-day outcomes/live data entered the model.

This is the first official slate under **v0.2.0**, with promoted goalie v0.2 probabilities feeding Top 10 and Official Playable.

Top 10 expected wins sum: **6.5789**.
Official Playable: **8 selections**.
Playable Price v0.3: **0 selections**.

Top 10:
1. Nashville +1.5 — 70.925%
2. Calgary +1.5 — 70.145%
3. Buffalo +1.5 — 69.950%
4. San Jose +1.5 — 69.915%
5. Utah +1.5 — 68.030%
6. Edmonton ML — 63.560%
7. Laurent Brossoit O22.5 saves — 62.375% (official goalie v0.2)
8. Dan Vladar U24.5 saves — 61.823% (official goalie v0.2)
9. Tristan Jarry O20.5 saves — 60.621% (official goalie v0.2)
10. Philadelphia +1.5 — 60.550%

Official Playable:
- Tristan Luneau ATG +800
- Connor McDavid ATG +115
- Dan Vladar U24.5 saves -125
- Laurent Brossoit O22.5 saves -130
- Yaroslav Askarov O24.5 saves -120
- PIT-SJS U6.5 +110
- Tristan Jarry O20.5 saves -128
- San Jose +1.5 -192

Lineup validation:
- Nico Myatovic was excluded from Anaheim ATG eligibility after being returned to the AHL.
- Utah Mammoth team-name mapping was corrected before the final lock.

Goalie v0.2 official notable plays:
- Vladar U24.5: 61.82%, expected saves 22.96.
- Brossoit O22.5: 62.37%, expected saves 25.12.
- Askarov O24.5: 60.03%, expected saves 26.82.
- Jarry O20.5: 60.62%, expected saves 22.65.

Goalie v0.3 remains research-only and Playable Price v0.3 produced no qualifying selections.

## 2026-11-11 GRADING
- Clean prospective Top 10: **6-4**, Brier **0.2597**.
- Clean Official Playable: **5-3, +1.0354u, +12.94% ROI**.
- Playable Price shadow v0.3: **0 plays / PASS**.
- Official goalie v0.2 executable plays: **3-1, +1.4146u**.
- Full goalie directional diagnostics: v0.1 **8-3**, v0.2 **6-5**, v0.3 research **8-3**.
- After adding this slate to the promotion-era clean matched sample, v0.2 still leads v0.1 overall: **25-19 vs 23-21**, with better approximate cumulative MAE and Brier.
- No predictive code change. Official version remains **v0.2.0**.

## 2026-11-12 CORE MARKET SLATE — CLEAN PREGAME LOCK
Ten supplied games:
- COL@OTT
- WSH@NJD
- TBL@CBJ
- MIN@TOR
- MTL@BOS
- DET@FLA
- BUF@CHI
- WPG@DAL
- STL@UTA
- NYI@LAK

Final model-card lock completed at approximately **4:49:52 PM ET**, before the 7:00 PM ET opener. No Nov. 12 outcomes/live data entered the model.

Model version: **v0.2.0**.
Official goalie component: **v0.2**.
Top 10 expected wins sum: **7.0176**.
Official Playable: **17 selections**.
Playable Price shadow v0.3: **2 selections**.

Top 10:
1. Utah +1.5 — 75.795%
2. Colorado +1.5 — 75.485%
3. NY Islanders +1.5 — 73.965%
4. Washington +1.5 — 70.205%
5. John Gibson O24.5 saves — 69.382%
6. Detroit +1.5 — 68.780%
7. Spencer Knight O24.5 saves — 67.978%
8. Toronto +1.5 — 67.190%
9. Columbus +1.5 — 66.775%
10. Montreal +1.5 — 66.210%

Official Playable:
- Matthew Poitras ATG +650
- Teddy Blueger ATG +900
- John Gibson O24.5 saves -108
- Alex Ovechkin ATG +370
- Nathan MacKinnon ATG +140
- Spencer Knight O24.5 saves -114
- Roman Kantserov ATG +240
- Jacob Fowler O24.5 saves -106
- Utah ML +105
- Anthony Stolarz U25.5 saves -108
- Toronto +1.5 -160
- STL-UTA O5.5 -130
- Detroit ML +142
- Utah +1.5 -235
- Connor Hellebuyck U22.5 saves -125
- Tampa Bay ML -114
- Detroit +1.5 -188

Playable Price shadow v0.3:
1. STL-UTA O5.5 -130
2. Utah ML +105

Official v0.2 goalie playable subset:
- Gibson O24.5 — 69.38%, expected saves 28.78.
- Knight O24.5 — 67.98%, expected saves 28.47.
- Fowler O24.5 — 57.50%, expected saves 26.34.
- Stolarz U25.5 — 57.62%, expected saves 24.64.
- Hellebuyck U22.5 — 59.99%, expected saves 21.35.

Important goalie disagreements to grade prospectively:
- Hellebuyck: v0.1 Over 22.5 (64.06%) vs official v0.2 Under 22.5 (59.99%).
- Gibson: v0.1 Under 24.5 (54.58%) vs official v0.2 Over 24.5 (69.38%).
- Fowler: v0.1 Under 24.5 (58.47%) vs official v0.2 Over 24.5 (57.50%).
- Wallstedt: v0.1 Over 24.5 vs v0.2 Under 24.5.
- Swayman: v0.1 Over 24.5 vs v0.2 Under 24.5.

Lineup validation:
- Linus Ullmark confirmed to return/start for Ottawa.
- MacKinnon and Makar confirmed available.
- Emil Lilleberg excluded from ATG because NHL projected lineups list him scratched.
- Logan Cooley and Dylan Guenther are out for Utah and were not on the submitted ATG board.
- Kevin Fiala expected to return for Los Angeles.
- Patrick Kane and Nick Schmaltz remained eligible because they were not ruled out at lock; grade VOID if they do not play.
- Jack Roslovic remained eligible because NHL's projected lineup listed him despite an injury-list inconsistency; grade VOID if he does not play.

Current-season ATG shadow top group at lock included Kaprizov, Kyle Connor, MacKinnon, Jason Robertson, Cole Caufield, Tage Thompson, Alex Tuch and Brandon Hagel. ATG consensus shadow produced no qualifying card.

## 2026-11-12 — grading completed 2026-11-25
- Clean Top 10 **5-5**, expected wins 7.01765, Brier 0.27318.
- Official Playable **5-12, -8.29604u, -48.80% ROI**, Brier 0.22903. ATG 0-5 (-5u), goalies 2-3 (-1.13068u), ML 1-2 (-1.12281u), spread 2-1 (-0.04255u), total 0-1 (-1u). All settled. MacKinnon played and exited injured, not a DNP.
- Playable shadow v0.3 **0-2, -2u**, Brier 0.32366; both plays STL@UTA. Consensus ATG shadow PASS. Current-season ATG top eight 4-4, winners Kyle Connor, Caufield, Tage Thompson, Hagel. This is a rank diagnostic, not executable price card.
- Goalie recorded picks v0.1 9-8, v0.2 10-7, v0.3 12-5; expected saves MAE 3.3981 / 3.5682 / 3.4034; over-event Brier 0.25396 / 0.25925 / 0.24636. Saved picks sometimes favor price rather than maximum probability; keep these distinct. Kuemper identity unresolved only in v0.3: keep locked fallback and flag; common 16 known-ID rows yield 9-7 / 9-7 / 11-5. Do not retroactively alter probabilities. Review identity resolver before next live run. Need compare maximum-probability directions and same price gates across versions.
- Official v0.2 goalie playable since promotion 5-4, +0.28391u. Two slates not enough to reverse promotion. Continue v0.1 and v0.3 research.
- Current clean cumulative Top 10 63-46; Official Playable 50-88, -41.8203u; Playable shadow 1-5, -4.1667u (six settled, not enough for promotion).
- Full clean market diagnostics saved: ATG 2-22 +1 void (-19.65u), goalie 19-24 (-7.3240u), ML 7-10 (-0.7879u), spread 10-8 (-2.2542u), totals 6-3 (+2.1442u). Prioritize ATG role/TOI/shot-volume calibration and matched goalie workload audits. Keep official control unchanged; recommend paper testing given substantial observed losses.
- Sources: https://www.nhl.com/news/st-louis-blues-utah-mammoth-game-recap-november-12-2026 ; https://www.nhl.com/news/nathan-mackinnon-cale-makar-exit-game-for-colorado-avalanche ; https://daily.hockey/starting-goalies/2026-11-12 ; https://www.agatetypes.com/hockey/november-12-2026 .
- Nov 13–24 skipped for betting; no retroactive official picks. Refresh completed historical games and current context for next slate. No predictive code change in this grading.

## 2026-11-25 — ATG game-level research and goalie identity audit
- Official NHL v0.2.0 remains active; no formula, card thresholds, or historical locks changed.
- Goalie identity: both goalie runners now prefer unique normalized historical full-name matches strictly before target date; ambiguous or initial-only identities are not guessed. Added regression tests. The original identity tests passed CI. New optional `--identity-board` in v0.3 validates the official board's date/game/name/team/line/player ID and rejects unresolved/mismatched rows. **Use this argument on the next new live workflow** (not retroactively on archived runs). Final CI for this additional guard was pending at checkpoint. This reduces API-dependent inconsistency but does not guarantee resolution if historical names are abbreviated and roster data unavailable.
- Added SHADOW_ONLY ATG game-level research: `src/wshlx_nhl/atg_game_shadow.py`, `scripts/train_atg_game_shadow.py`, `tests/test_atg_game_shadow.py`, `.github/workflows/atg-game-shadow.yml`.
- Compare fixed shrunk goal-rate baseline, shrunk shot-volume/finishing baseline, raw histogram gradient boosting, and logistic-calibrated boosting. Chronological split: 2021-22 warmup, 2022-23/2023-24 train, 2024-25 calibration, 2025-26 and 2026-27 through Nov 24 held out separately. No same-game realized shot, goal, or TOI features; no odds. Unit tests for current/future outcome invariance, probability bounds and duplicate rows passed.
- Historical ATG experiment is conditional on actual participation, not a prospective betting backtest. Missing xG, PP TOI, projected line/goalie and archived FanDuel odds. Baselines are not identical to the original official v0.1. No promotion or ROI claims before appropriate matched comparisons and prospective tracking.
- Refresh workflow run 45713367700 and ATG benchmark run 45713698148 were still running at checkpoint; benchmark test step succeeded, dataset/model results not yet verified. Check completion, coverage and metrics next. No new official picks generated. Full CI for later identity guard run 45713763159 pending.
- Next: verify data cutoff and completeness (including missing game counts), inspect benchmark calibration/Brier/log loss by season and experience/role band, compare with frozen official ATG on future supplied slates; investigate xG/PP TOI availability and prospective lineup inputs before adding them. Preserve all official and shadow tracking.

## 2026-11-25 — refresh verified, goalie matched audit, first ATG benchmark
- Resume refresh run 45713367700 succeeded: 6945 completed games, 13890 goalie starts and team-game rows, 385 current-season games through Nov 24, 32 teams, 78 current-season goalies, 732 current-roster skaters. Live skater aggregate not historical-cutoff certified. Metadata saved in data/model_runs/2026-11-25_resume_refresh.json.
- CI run 45713763159 passed all 23 tests including goalie matched identity guard.
- Nov 11–12 common resolved goalie sample 27 rows (Kuemper v0.3 unknown excluded). v0.1/v0.2/v0.3 odds-blind W-L 15-12/14-13/16-11; price-selected directions 17-10/15-12/19-8; MAE 4.38886/4.68378/4.48307; Brier .238868/.255206/.241564. Identical 4% edge and 5% EV gate on locked forecasts: 8-2 +4.93434u / 5-4 +0.28391u / 3-2 +0.65185u. Two slates only; not enough to reverse prior goalie promotion. Preserve earlier results. Detailed audit in data/results/goalie_matched_postpromotion_2026-11-12.csv and corresponding detail file.
- ATG initial run 45713698148 fetched 6945 games but stopped at invalid counts. Archive audit run 45714769216 succeeded using immutable first-run input. 249950 player-game rows, 23 goals>shots discrepancies (0.0092%); no missing/negative/PP>goals. Under predeclared research sensitivity policy, shots=goals lower-bound proxy only on those rows in lagged histories, exclude them from fitting/calibration/testing, original raw archive preserved. Not verified corrections. Audit and artifact contain rows and heldout predictions.
- First held-out ATG benchmark: train 94423, calibration 47221, test 47221 (2025-26) and 13857 (2026-27 to Nov 24). Brier 2025-26 / 2026-27: goal baseline .1219985/.1235268; shot/finish .1206734/.1220343; raw boosting .1216648/.1235569; calibrated boosting .1204703/.1221938. Shot model improves over goal baseline both seasons, calibrated boosting narrowly better in 2025-26 but not 2026-27. No clear dominance of complex model. Limited-history (<10 prior dataset GP) actual 9.59%/11.03%; goal baseline 14.08%/13.75%; shot 12.97%/12.15%; calibrated boost 11.10%/10.69%. Promising calibration but not proof of profit or superiority over official v0.1. Metrics and bands committed in data/model_runs/2026-11-25_atg_game_shadow_metrics.json and data/results/2026-11-25_atg_game_shadow_bands.csv.
- Decision: retain shot-volume baseline and calibrated boosting as separate research comparators. Do not select a new official ATG or tune on these now-observed holdout seasons. Next build strictly pregame future-board scoring, match original official predictions on identical eligible players, freeze both challengers and log prospective probabilities and FanDuel prices independently. Add role/PP TOI/xG only with dated source and new untouched test window. No official model change, no retroactive picks.

## 2026-11-25 — ATG pregame integration checkpoint
- Added src/wshlx_nhl/atg_pregame.py and scripts/run_atg_pregame.py. Both new ATG challengers score strictly prior player and team history using benchmark-consistent rolling features; use frozen calibrated model bundle from archive audit run 45714769216 and immutable history from run 45713698148, extending only completed regular-season games before target when needed.
- Match against full official ATG candidate CSV using date/game/player ID, listed/resolved teams, and active status. Unknown position, unresolved IDs, inactive and mismatched-team rows audited and excluded from the matched comparison only; original official universe untouched. Historical positions used unless verified position provided; actual participation remains unverified.
- Save odds-free probabilities before matched FanDuel pricing; compare official, shot/finish and calibrated boosting using identical 5pp edge and 5% expected ROI gate. All shadow cards paper only; official v0.2.0 unchanged.
- Live runner verifies Eastern date, NHL schedule matchup and all scheduled games FUT/PRE before first puck, checks time again after scoring, refuses overwrite of nonempty output directory and hashes input, model and output files. Manifest status remains PREGAME_PENDING_ARTIFACT_VERIFICATION until external artifact timestamp is verified. Replay always RETROSPECTIVE_SMOKE_ONLY; no retrospective official selections.
- Added tests/test_atg_pregame.py for training/pregame feature parity, odds invariance, future-date rejection, matching and price gates. Added .github/workflows/atg-pregame-shadow.yml; first archived full Nov 12 board integration test run 45715282170 initiated; final CI and replay outcome not yet verified. Historical artifact expires under GitHub retention policy; pin/recover frozen history and model before expiration. No new prospective predictions or results in this step.
- Next: inspect replay results and fix integration defects if any; save manifest/coverage and set up matched postgame grader before live use. Keep both challengers shadow-only; do not claim historical profit or change official model.

## 2026-11-25 — ATG integration and matched grading verified
- Pregame integration run 45715282170 succeeded; 30 tests passed. Archived Nov 12 full board: 343 candidates, 337 matched, 5 unresolved identities and 1 inactive excluded. Prior data cutoff Nov 11. Equal price gate qualified official 5, shot-based 2, calibrated boost 3. Manifest preserved in data/model_runs/2026-11-25_atg_pregame_smoke_manifest.json.
- Added src/wshlx_nhl/atg_grading.py, scripts/grade_atg_pregame.py, tests/test_atg_grading.py and .github/workflows/atg-shadow-grading.yml. Grader checks source workflow success/path, artifact metadata and timestamp, frozen probability and price hashes, matched player IDs, complete final games, and goal outcomes; DNP paper void. No refitting or postgame re-selection. Live dispatch by source run ID; replay permanently separate.
- Grading run 45715871716 succeeded through grading/artifact upload; 33 tests passed. Ten games, 337 matched, 332 settled, 5 DNP void. Official/shot/boost replay Top 10 4-6/6-4/6-4, Brier .126633/.122669/.124092, log loss .411120/.400432/.401642, AUC .695205/.719078/.710759. Equal price paper records 0-5 (-5u), 0-2 (-2u), 1-2 (+3.5u). RETROSPECTIVE_SMOKE_ONLY; no clean prospective or official season records changed; do not use this previously observed period as independent promotion evidence. Summary and manifest persisted in REPLAY_ONLY result and grading smoke manifest files.
- Frozen research provenance saved in config/atg_frozen_research_2026-11-25.json (hashes, source runs, dependency versions and artifact expiry). Original history artifact expires Dec 25 2026; trained model artifact expires Feb 23 2027. Repo is public, so did not publish binaries to main without explicit authorization. Download/save original artifacts privately before expiry. Refetching historical data may yield changed data; hashes must be checked. Long-term binary preservation still open.
- Next: prospective use with a full official candidate CSV and clean pregame verified upload; run matched grader after final games. Keep official v0.2.0 and both ATG challengers unchanged. Investigate PP TOI, xG and projected lines with dated sources and fresh holdout; improve goalie and team models through separate experiments. No new official picks.

## 2026-11-25 — advanced ATG source feasibility and team identity coverage
- Reviewed MoneyPuck data terms (https://moneypuck.com/data.htm): free noncommercial/ad-hoc journalist use with credit; no ingestion performed. NHL website terms (https://www.nhl.com/info/terms-of-service) also limit use and prohibit unauthorized automated collection. API-specific permission and intended commercial-use rights are not established; no new full-scale advanced-stat collection or redistribution authorized. Continue developing offline code with synthetic or appropriately licensed/authorized inputs; obtain applicable permission/source terms before bulk collection and commercial deployment. Earlier historical research artifacts are not a commercial license.
- Added scripts/probe_atg_advanced_sources.py, tests/test_atg_advanced_sources.py, .github/workflows/atg-advanced-source-audit.yml and docs/ATG_ADVANCED_DATA_PROTOCOL.md. Source audit run 45716267696 succeeded, 36 tests passed. First/middle/last archived game from each of six seasons: 18 games, 1,568 unblocked attempts including 111 goal events; 0 missing/unmatched shooter IDs, geometry, strength or opposing-goalie state; one missing shot type. NHL game-level timeonice and powerplay reports each returned 648 rows; observed ppTimeOnIce, evTimeOnIce, shTimeOnIce, ppShots and ppIndividualSatFor fields, including actual zeros. Sample feasibility only; not full coverage or verified all-row PP joins. Persisted source coverage CSV and example schemas JSON under data/results and data/model_runs. No xG fit yet.
- Fixed missing CAR and SEA in scripts/assemble_core_slate.py TEAM_NAMES map and added test requiring all 32 active teams; CI run 45716355962 pending at checkpoint. Identity mapping correction only; no predictive formula changed and no historical lock rewritten.
- Next: develop offline shot-level xG cross-fitting and PP usage feature ingestion with synthetic/authorized inputs, verify full coverage only once source rights resolved; retain frozen ATG challengers and focus also on existing-data goalie/team model diagnostics. No new official picks, no model promotion, official v0.2.0 unchanged.

## 2026-11-25 — direct final-score team-market research
- Existing official game_markets.simulate_game resolves simulated ties only for ML; spread and total calculations use unadjusted independent Poisson scores. This is a structural limitation, not evidence by itself of an advantage for any challenger. Official formulas and historical locks untouched.
- Added src/wshlx_nhl/team_market_shadow.py, scripts/benchmark_team_market_shadow.py, tests/test_team_market_shadow.py and .github/workflows/team-market-shadow.yml. Direct multinomial final-margin classes (away 2+, away 1, home 1, home 2+) and total classes (<=5, 6, >=7), regularized logistic classifiers with prior/current goal averages, lagged 5/20-game goals/shots and rest. Chronological feature tests passed; baseline is analytic infinite-simulation equivalent of official v0.1 team model with zero context. No new data downloads, reused archived refresh artifact.
- Benchmark run 45716648252 completed scoring, 40 tests passed. 6,945 games; 3,936 train (2022-23 through 2024-25), 1,312 2025-26 and 385 2026-27 diagnostic games through Nov 24. Direct model lost all five Brier comparisons in 2025-26; won two of five in 2026-27 (home ML .238001 vs .241238; away -1.5 .196028 vs .198435). Baseline won remaining eight of ten season-market comparisons. Direct model overpredicted home -1.5 (35.26% vs actual 30.11%; 34.70% vs actual 29.35%), underpredicted over 5.5 (52.27% vs 57.32%; 51.25% vs 59.48%). No promotion, no prospective challenger deployment justified by this benchmark. Metrics and manifest archived.
- Limitations: shots derived from goalie shots faced, not exact team SOG; no verified pregame goalie/lineup context, no archived odds; previously observed seasons are development diagnostics only. Do not tune to these results then claim independent validation.
- Next team research: isolate final-score tie treatment from rate-model changes, assess score distribution and era calibration on earlier training/calibration windows, freeze before genuinely new prospective slates; consider goalie quality only with dated pregame identities. Next goalie research: audit shots-faced workload prediction and short-start effects using existing archived data. Advanced xG/PP full collection still blocked by unresolved permissions; frozen ATG shadows ready. Official NHL v0.2.0 unchanged; no new picks or season record changes.

## 2026-11-25 — isolated team tie treatment and goalie workload audit
- Added team_tie_shadow.py, benchmark_team_tie_shadow.py, regression tests and team-tie-shadow workflow. Run 45717100136 succeeded, 42 tests passed. Analytic comparison on existing 6,945-game archive: unchanged baseline, resolve tied simulated score with one credited goal, preserve expected final total by solving regulation scale, and mean-preserving version with factor 0.993493 fitted on 2024-25 only. With fixed rates, tie resolution leaves ML, +/-1.5, and O5.5 unchanged; O6.5 gains probability of simulated 3-3. 2025-26/2026-27 baseline O6.5 Brier .250934/.253872; tie-only .248502/.250762; mean-preserving .249211/.251875; calibrated .249591/.252342. Actual O6.5 frequencies 46.875%/49.091%; baseline 41.946%/43.477%; tie-only 46.885%/48.348%. Mean reductions hurt O5.5 on both evaluation seasons. Tie-only promising diagnostic for totals, not promoted; regulation labels unavailable, expected means currently based on final scores (risk of double-counting), previously observed seasons not independent promotion evidence. Metrics and manifest saved.
- Added scripts/audit_goalie_workload.py and goalie-workload-audit workflow. Run 45717165583 succeeded through scoring/upload, 42 tests passed. Reconstructed official v0.2 trained from pre-July 2026 archive (13,120 input rows, internal chronological split); 770 actual 2026-27 starts through Nov 24 evaluated. Overall shots MAE 5.0602, saves MAE 5.0997, expected minus actual shots +0.4599, saves +0.6819. 38 starts under 50 min (4.94%) had actual shots 13.76 vs predicted 27.60, saves MAE 14.9084; 89 starts 50–<58 min saves MAE 4.3989; 643 starts >=58 min saves MAE 4.6171. Realized duration only diagnostic, never pregame feature; short starts not necessarily pulls. Actual total team shots minus starter shots averaged 12.32 in short cohort vs zero in >=58 min cohort. All 770 rows reported rest >=2 days: verify source goalie IDs/date order and rest feature distribution before using fatigue as a discriminator; no evidence for short-rest effects from this sample. Metrics and manifest persisted. Historical diagnostics conditional on actual starters, not frozen daily predictions or betting backtest.
- Next: investigate rest-feature coverage and archived starter identity integrity; test a pregame-only short-start mixture with fixed earlier-season training/calibration and common test rows, not actual minutes as input. Develop totals shadow integration only after evaluating regulation assumptions and freezing prospective protocol. Preserve existing official and shadow cards. No new picks, no promotion, official v0.2.0 unchanged.

## 2026-11-25 — goalie rest integrity and shortened-start mixture benchmark
- Added src/wshlx_nhl/goalie_short_shadow.py, scripts/benchmark_goalie_short_shadow.py, tests/test_goalie_short_shadow.py and .github/workflows/goalie-short-shadow.yml. Run 45717517239 succeeded through scoring/artifact upload, 44 tests passed. Reused existing archive only.
- Independently rebuilt days between starts and previous seven-day start counts by stable goalie ID/date. All 13,890 rows matched archived rest and seven-day counts exactly; all had explicit starter flag. Rest <=1 day by season: 66, 46, 16, 28, 35, 0 (2021-22 through current 2026-27). Thus the current zero is present in source history, not explained by a rest calculation bug. Not externally verified; no inference about relief appearances, true fatigue or league schedule. Do not fabricate back-to-back records.
- Short-start (TOI <3000s) risk model trained on 5,248 starts 2022-23/2023-24, calibration 2,624 starts 2024-25, fixed risk 4.8018%; 2025-26 and 2026-27 diagnostic sets 2,624 and 770. Lagged short-start rate, recent goalie/team stats, home, rest and prior starts only; realized duration is label only. Learned risk modestly beat constant risk on Brier (.048325 vs .048469; .046509 vs .046917) and log loss, AUC .57394/.62892. No independent prospective evidence.
- Compared matched simple Poisson regression means with calibrated NB single distribution, constant short/full mixture and learned mixture on synthetic half-goal save lines 20.5/24.5/28.5. Single distribution won all 3 Brier comparisons in 2025-26; current season constant mixture narrowly won 20.5 (.203108 vs single .203823), single won 24.5 (.239797), learned mixture marginally won 28.5 (.176965 vs single .176999). Single distribution had best saves MAE in both seasons (5.40925/5.07566 vs learned 5.41797/5.08048). No compelling overall mixture improvement. This is not a direct comparison to official v0.2, no actual FanDuel lines or prices, actual-starter conditional and previously examined evaluation windows.
- Decision: retain existing goalie v0.2 official and v0.1/v0.3 comparators. Do not promote or deploy short-start mixture; keep risk finding for future research. No historical record changes. Archive rest/risk/counts/metrics and manifest. Next: build a prospective paper-only totals tie-treatment comparator (only fixed 5.5/6.5 scope) and prepare one integrated workflow for existing ATG and goalie comparators on next user-submitted slate. Verify archived data source completeness before relying on unusual rest patterns; advanced-stat rights and artifact preservation remain unresolved.

## 2026-11-25 — unified daily shadow comparison
- Added src/wshlx_nhl/daily_shadow.py, scripts/run_daily_shadow.py, tests/test_daily_shadow.py and .github/workflows/daily-shadows.yml. New runner consumes successful frozen official core workflow artifact (date, game, model board, team means, goalie v0.1/v0.2/v0.3 files), checks source workflow metadata, frozen ATG model/history hashes, date and first-puck cutoff. Live result remains PREGAME_PENDING_ARTIFACT_VERIFICATION until independent output upload timestamp is checked. Archived replay is RETROSPECTIVE_SMOKE_ONLY; never counted toward prospective records.
- Totals shadow fixed to 5.5/6.5: official locked probabilities vs analytic Poisson control vs tie-only adjustment; 6.5 over gets probability of 3-3 tie, 5.5 unchanged. Uses exact archived team means, no estimated future score inputs; edge>=3pp, EV>=5%. Goalie comparison: matched resolved player IDs, game, team, half-line and prices across v0.1/v0.2/v0.3, excludes mismatches from research only; choose higher-EV side, edge>=4pp, EV>=5%. Nested frozen ATG paper boards use original 5pp/5% gates. No model/official threshold change.
- Unified workflow run 45718113354 initiated with Nov 12 archived board; final smoke result and CI not verified at time of initial entry. Existing original daily cards and earlier shadows remain separate. No live slate generated. Next verify run and persist manifest; implement unified postgame grading for totals/goalies, plus wrapper to verify parent artifact timestamp for nested ATG, and maintain separate prospective cumulative log. Live use requires a successful official pregame artifact in time before first puck; not a replacement for official core run. Long-term frozen artifact retention still unresolved.

## 2026-11-25 — unified daily comparison and grading verified
- Unified comparison run 45718113354 succeeded (46 tests). Archived Nov 12 slate: 10 total pairs, 16 matched goalie lines (1 identity mismatch excluded), 337 ATG candidates. Manifest saved data/model_runs/2026-11-25_unified_shadow_smoke_manifest.json.
- Added src/wshlx_nhl/daily_shadow_grading.py, scripts/grade_daily_shadow.py, tests/test_daily_shadow_grading.py, .github/workflows/daily-shadow-grading.yml. Validates parent/nested artifact hash and pregame timestamp chain, reads completed game-level team, starter and skater outcomes, grades paper selections without recomputation. Totals and goalie calibration use one Over probability per line. Goalie requires explicit starter flag and nonstarter void; ATG DNP void. Cumulative Brier/log loss observation-weighted; duplicate date/market/model blocked. No automatic official changes.
- Grading replay run 45719012128 completed successfully (49 tests), 10 games, 0 prospective ledger rows. ATG official/shot/boost Brier .126633/.122669/.124092 and price records 0-5 (-5u), 0-2 (-2u), 1-2 (+3.5u). Goalies v0.1/v0.2/v0.3 Brier .249003/.260592/.246601, price 4-2 (+1.42716u), 2-3 (-1.13068u), 2-2 (-.14815u); agree with earlier matched Nov 12 audit. Totals official/analytic/tie-only Brier .257549/.258349/.246890, price 0-1 (-1u), 0-1 (-1u), 1-1 (+.12u). Replay results never independent promotion evidence; no official record edits.
- Initialized data/results/prospective_shadow_ledger.csv (header only), docs/DAILY_SHADOW_GRADING.md. Live grader defaults to existing canonical ledger, outputs updated ledger/cumulative artifacts; reviewed commit required to persist, no automatic write rights. Last default-ledger-path change after replay is pending its own CI verification. Live requires a successful pregame official core and unified artifact plus authorized complete finalized outcome files; no live slate tested yet. Existing artifact retention and advanced data permissions still unresolved.
- Next: verify current CI, address retention/provenance, then execute next fresh user-submitted slate and record clean prospective results. Do not keep tuning on the already examined evaluation seasons. Official v0.2.0 remains unchanged.

## 2026-11-25 — slate readiness and frozen research recovery
- Latest canonical ledger default-path CI run 45719086287 succeeded; 49 tests passed. Prior prospective ledger still header-only.
- Added scripts/preflight_slate.py, tests/test_preflight_slate.py, .github/workflows/slate-readiness.yml. Offline exact-date and game/team validation, complementary spreads, finite numeric context, integer American odds, full six core prices per matchup, duplicate player/line checks, explicit missing ATG/goalie game coverage and input SHA-256 hashes. Requires four nonempty boards; partial/late boards remain separate, not silently filled. Does not independently authenticate sportsbook, current schedule, player eligibility or timestamp. Workflow 45719463447 succeeded (52 tests) on archived Nov 12: 10 games, 60 core rows, 343 ATG rows, 17 goalie lines, no games without either player market. Verified original artifact availability and expiry metadata (not payload hashes in this workflow); manifest data/model_runs/2026-11-25_slate_readiness_smoke.json. No new picks.
- Added scripts/verify_research_backup.py, tests/test_research_backup.py, docs/FROZEN_RESEARCH_RECOVERY.md. Verifies original four binary payload hashes from private ZIP copies without extraction/unpickling. Actual private backup has NOT been created; no private destination supplied, public raw-data publication avoided. Original history 15067769899 and team/goalie 15069296241 expire Dec 25 2026, ATG bundle 15068418480 expires Feb 23 2027; download before expiry, verify and retain privately. Current workflows still reference original runs; recovery after expiry requires reconfiguring authorized artifact source. Backup tests pending CI at checkpoint.
- Next: use next fresh user-supplied FanDuel slate; complete dated official core run with independently checked schedule, pregame context and authorized current data, then unified research grading. Generic reusable official core runner has not been built; existing date-specific workflow is the basis. No official predictive or record changes. Advanced data rights unresolved, no further historical tuning justified absent fresh prospective evidence.


## 2026-11-25 — first fresh official and unified live slate locked
- User supplied 14 games, 84 core prices, 481 ATG rows, 24 goalie lines; 613 raw selections. Source inputs and context committed. Four known scratches excluded (Raddysh, Chaffee, Mayfield, Ethen Frank); no unresolved IDs in official matching. Missing TBL/NSH/UTA/CHI goalie lines not invented. Reused verified Nov24 prior team/goalie history and Nov25 pregame skater transition snapshot; exact identity corrections logged in data/context/2026-11-25_pregame.md. No invented numeric context adjustments or new xG/PP features. Official formulas and gates unchanged.
- Official run 45723015990 success, artifact 15073700466 uploaded 18:40:24 ET before 19:00 ET first puck. Clean Top10 10 (expected 6.9189122759), Official Playable 20 (expected 9.6658369601), price shadow 4 (expected 2.0982105222), ATG consensus PASS. Frozen card CSVs, 24 goalie rows for each official/control and v0.3, current ATG top30 and core lock summary committed. Full original candidate/artifact remains authoritative; stdout CSV copies do not replace exact original artifact. No grades yet.
- Unified live run 45723215283 success (54 tests), artifact 15073920102 uploaded 18:41:33 ET, independently before cutoff; first clean prospective unified lock. 14 totals pairs, 24 common goalie lines, zero excluded goalie rows; qualifying totals official/analytic/tie 3/2/1; goalie v0.1/v0.2/v0.3 15/8/5. Frozen ATG comparisons included in artifact; exact ATG card counts not printed in parent manifest. Verified manifest committed data/model_runs/2026-11-25_unified_shadow_live_manifest.json. No promotion or grading yet. Workflow push fallback now references this live core run; use explicit date/run input for next slate rather than rerunning stale fallback.
- Next: grade Nov25 official and paper cohorts only after all games final, with authorized complete outcome data; preserve artifact hashes/timestamps and update season summary, lessons, reviewed prospective ledger. Private original-artifact backup and advanced data rights remain unresolved. No clean records change until grading.

## 2026-11-26 — Nov25 clean grading and prospective diagnostics
- Verified all 14 finalized games, original core artifact 15073700466 and research artifact 15073920102 against pregame timestamps/hashes. Grading run 45828937854 succeeded; artifact 15122245729. Official Top10 5–5 (expected 6.9189, Brier .29616), Playable 10–10 (+17.78056u, ROI .88903), price shadow 3–1 (+1.56210u). All official selections settled; no voids. Cumulative clean Top10 68–51 (57.14%), Playable 60–98 (37.97%, -24.0397u), price shadow 4–6 (-2.6046u). Late-lock cohorts unchanged. Cumulative Brier uses previous rounded aggregate.
- Top10 nine puck lines went 4–5, Oettinger O21.5 won with 24 saves. Do not force diversity or change weights after one slate. Investigate persistent puck-line calibration and underestimation of multi-goal margins using existing chronological data rather than this slate alone. Official price ATG 2–4 (+17u) because Simashev +1500 and Knuble +600 scored; five limited-history qualifiers 2–3, do not infer fallback calibration from two high-paying hits. Excluding ATG, official price 8–6 (+0.78056u). Totals 3–0, goalie saves 4–4, spread 1–1, ML 0–1.
- First clean unified prospective ledger: totals official 3–0 (+2.5621u), analytic 2–0 (+1.6530u), tie-only 1–0 (+.8197u); matched 14 Brier .241212/.240640/.249376 respectively. Goalie v0.1 9–6 (+2.02834u), v0.2 4–4 (-.32502u), v0.3 4–1 (+2.72552u); 24 matched/settled, Brier .252743/.249866/.243781, saves MAE 3.7758/4.0476/3.8557. Unanimous goalie directions 7–4; unanimous and v0.3 price gate 4–1; all three price gates 3–0 (Oettinger, Tarasov, Merilainen). These groups were displayed pregame, but not official cards; preserve as separate prospective diagnostic, sample too small, two picks share VAN@DET game. No promotion. ATG matched 476, 473 settled, 3 void; official/shot/boost Brier .133812/.131314/.131625; top10 2–8/5–5/4–6; price 2–4 (+17u)/0–4 (-4u)/0–4 (-4u). Current-season blend full-board top10 5–5, consensus pass. Different matched/full populations noted. No new ATG model promotion; lower Brier and higher top10 accuracy do not imply profitability.
- Persisted three official graded CSVs, grading summary JSON, updated season summary and first nine prospective ledger rows. No predictive code or gate changes. Next: retain frozen models, grade future slates on identical cohorts, maintain agreement diagnostic separately; analyze persistent calibration and limited-history risk only with chronological evidence. Grading fetched finalized box scores for this one slate, not a full historical refresh or advanced-data acquisition. Private backup/advanced-data permissions remain unresolved.

## 2026-11-26 — selected +1.5 puck-line calibration audit
- Re-read all 12 clean official Top10 and Playable graded cards, excluded late locks and voids; every tracked puck-line pick in these cohorts was +1.5. Top10 28–22/50 (56.00%) vs mean 70.5419%, expected 35.27096 wins, Brier .269413; before Nov25 24–17/41 vs expected 29.01821. Sep–Oct 13–6 vs 13.65036 expected; November 15–16 vs 21.6206 expected. Probability bands .60–.65: 3/3; .65–.70: 10/19; .70–.75: 11/22; .75+: 4/6. Playable 11–9, mean 69.2716%, -2.71074u, ROI -13.5537%; cohorts overlap and must not be pooled.
- Existing archived zero-context analytic benchmark (2026-11-25_team_tie_shadow_metrics.csv baseline) implies multi-goal margin frequencies predicted vs observed: 2024–25 53.91% vs 61.74%, 2025–26 53.86% vs 56.78%, current season through Nov24 54.48% vs 58.44%. This supports a broad margin underestimation issue, but full-schedule baseline and selected actual card gaps are not interchangeable. The direct final-score class challenger did not consistently beat baseline Brier across spread directions and seasons; tie-only correction leaves ±1.5 unchanged. No further tuning on observed holdouts, no arbitrary 14.5pp haircut, no official changes. Keep matched prospective spread comparison as next implementation task, alongside consensus goalie tracking.
- Created scripts/audit_puckline_calibration.py (read-only, exact clean filename matching; script not independently executed yet) and data/results/2026-11-26_puckline_calibration_audit.json (computed directly from archived graded rows and existing benchmark metrics). No new games or advanced data gathered, no new predictive fit or picks.

## 2026-11-26 — prospective margin and goalie consensus integration
- Added src/wshlx_nhl/margin_consensus_shadow.py, four parameterized/unit tests, extended unified runner/grader and workflows; original trained direct final-score classifier frozen (training seasons 2022–23 to 2024–25; no refit), archive and bundle hashes pinned. Strict pregame prior team data, extends with prior finalized games only; analytic same-means control and original official ±1.5 probabilities, 3pp/5% price gate, one +1.5 event per game for scoring, both sides eligible for price. Goalie unanimous direction uses strict probability sign, price groups require same direction to qualify, no ties counted; separate ledger and paper records, average probability diagnostic only. Older locks remain gradeable. Nov25 seed labeled PREGAME_DISPLAYED_DIAGNOSTIC, not independent new card: 7–4 direction, 4–1 (+2.72552u) v0.3 gate, 3–0 (+2.78213u) all gates. Future ledger rows CLEAN_SHADOW_PREGAME. Never pool overlapping groups.
- Successful Nov12 replay pregame 45830267675 artifact 15122077351 and grading 45830415087 artifact 15122427061; 58 tests passed; audit script executed. Spread official 2–1 (-.04255u), analytic 3–1 (+.34206u), direct 3–2 (+2.11553u), Brier .203713/.202461/.208852 on 10 pairs. Consensus 5–2 direction, 2–1 v0.3 gate, zero all gates. Archived summaries explicitly REPLAY_ONLY, no new clean entries or promotion. Final hash guard and empty-group flag validation committed after smoke; latest CI status to be checked. Docs MARGIN_CONSENSUS_SHADOW.md. Live dispatch explicitly requires date/core run; push fallback now Nov12 replay. Next verify first fresh live expanded lock and commit both prospective ledgers after grading; original private archive backup and advanced-data permission remain unresolved. No new predictive fit or official code/price changes.

## 2026-11-26 — ATG limited-history fallback and selected price audit
- Read actual official fallback code: previous-season GP<10 triggers current goals plus five games of prior position median, divided by current GP+5, Poisson ATG conversion; not career GP<10. No direct shot volume, TOI, finishing or opponent adjustment. All 12 clean official price cards: ATG 4–26, 1 void, 8.04368 expected wins, 26.8123% mean P vs 13.3333% hit, -2.65u (-8.8333% ROI); before Nov25 2–22 (-19.65u). Price bands +100–299 2–4 (-1.65u), +300–599 0–6 (-6u), +600–999 1–10 (-4u), +1000+ 1–6 (+9u). No odds cutoff inferred from small samples.
- Added scripts/audit_atg_fallback.py and workflow atg-fallback-audit.yml. Run 45830831807 artifact 15122162548, 58 tests passed, 6921 matched historical player-games with previous season GP<10 (5731 in 2025-26,1190 current through Nov24). Lagged current season counts, previous season medians from original archive, F/D rather than exact C/L/R/D codes so baseline is explicitly proxy, not exact official historical predictions. Actual-participant cohort, previously viewed seasons, no odds. Overall proxy P 11.164%/11.033% vs actual 11.063%/11.092%; Brier proxy .098356/.098138, shot .097208/.097224, frozen calibrated boosting .096643/.096988. Proxy P>=20%: 542 rows 2025-26 (24.10% vs 15.87% actual), 152 rows current (25.15% vs 22.37% actual), both challengers improve Brier there. No uniform overconfidence across all fallback players. No refit or threshold tuning.
- Nov25 immutable matched board 476 rows, 473 settled. Fallback 45 settled, 9 goalscorers (20%) vs official mean 11.95%; Brier .144804 official, .147044 shot, .151083 boosting. Fallback qualifiers 2–3 (+18u) official, 0–2 (-2u) shot, 0–1 (-1u) boosting. Established-anchor 428 settled/3 void; mean 13.81% official vs actual 16.12%, Brier .132656 official, .129660 shot, .129579 boosting. Official five fallback qualifiers included Simashev +1500 and Knuble +600; both alternatives would exclude both winners at identical 5pp/5% gates. Retrospective hybrid (official anchor, replace fallback with shot/boost) full-board Brier .134025/.134409 vs official .133812; paper 0–3/0–2 vs official 2–4. Do NOT promote hybrid or blanket-reduce fallback: historical proxy evidence modest, fresh slate contradictory. No new clean cohort created. Next implement basis-stratified matched prospective reporting and separate fallback/anchor price metrics; collect more slates before considering any architecture/gate changes. Audit output CSVs, manifest and workflow archived. Latest prior integration CI 45830614589 passed; no model promotion. Original data permissions/private backup outstanding.

## 2026-11-26 — ATG basis-stratified prospective grading integration
- Added src/wshlx_nhl/atg_basis_grading.py and 4 tests; exact pregame official model_basis retained in nested ATG probability/price outputs and checked against manifest counts and both file hashes. Three disjoint groups: limited_history (limited_history_fallback prefix), established_anchor (transition_ml_anchor), other_or_unknown. Identical matched participants, original frozen qualifying flags and profits; no new picks, fit, gate or promotion. Each group/model reports coverage, settled/void, observed and expected goalscorers, Brier/log loss/AUC, and paper records/ROI. Cumulative observation-weighted metrics, no pooled AUC. Separate ledger rejects duplicate date/group/model; excludes replay and segregates prior frozen-source subgroup review from clean future subgroup locks. Older locks remain gradeable.
- Verified Nov25 original core candidate hash, pregame unified artifact timestamps/hashes, exact identity/probability/price/flag match to original graded artifact. Frozen basis review workflow 45831401192 success, artifact 15122537876, 62 tests passed. Independently reproduced prior audit: 45 fallback settled, 9 scorers, 431 anchor matched/428 settled/3 void, 69 scorers, no unknown. Fallback official/shot/boost price 2–3 (+18u)/0–2 (-2u)/0–1 (-1u); anchor 0–1/0–2/0–3. Ledger data/results/atg_basis_ledger.csv seeded with 9 rows explicitly FROZEN_SOURCE_SUBGROUP_REVIEW (classification added after outcomes, not new clean validation). Docs ATG_BASIS_GRADING.md. New pregame runner and unified grader integration committed and unit-tested, not yet run end-to-end on a fresh live lock. Official and existing prospective ledgers unchanged. Next fresh slate: verify expanded lock and grade all research outputs, commit basis/consensus/spread ledgers separately. Do not keep tuning on viewed dates; consider reusable daily core runner and artifact retention before more research. Private backup and advanced-data permissions remain unresolved.

## 2026-11-26 — reusable daily core runner
- Added scripts/run_daily_core.py, core-slate.yml, reviewed date-specific context JSON, 3 tests and docs/DAILY_CORE_RUNNER.md. Explicit live workflow dispatch or commit config/daily_core_request.json with date/mode after four FanDuel input boards and dated context review. Same official model, odds-blind Top10/full price universe and gates. No date-specific workflow needed. Legacy assembler scratch preserved for archived workflows, reusable path uses explicit dated scratches only. Exact ATG identity/alias review and unresolved audit, goalie identities fail closed. Original 6945-game archive hashes verified; incremental prior finalized game fetch with identity/count/starter checks and lagged new goalie feature generation, original rows preserved. Live snapshot only before first puck, original replay snapshot/goalie IDs reused. No raw history or fitted binaries uploaded. Live request serialization, duplicate artifact guard and independent GitHub upload timestamp verification added. Unified shadow workflow auto-triggered on successful reusable core completion, only live-named artifact; replay/failure skips. Existing manual research dispatch supported. Official/shadow grading and ledger review still separate manual steps; context/screenshot ingestion manual.
- First replay 45831929445 failed strict float parity on tiny goalie solver drift (largest rounded-log difference about 6.54e-6 absolute), same card counts. Corrected parity requires exact identities, ranks, prices, active flags and order; non-goalie probability tolerance 1e-10, goalie max absolute 1e-4 (0.01 percentage point), actual differences reported. Successful replay 45832161726 artifact 15122339343 reproduced all 613 rows and 10/20/4 cards with zero reported probability drift. Final guarded workflow replay 45832211357 artifact 15122129759 passed; parity {"core_candidates":{"rows":613,"max_absolute_probability_delta":{"model_probability":0},"exact_selection_price_rank":true},"top10":{"rows":10,"max_absolute_probability_delta":{"model_probability":0},"exact_selection_price_rank":true},"playable":{"rows":20,"max_absolute_probability_delta":{"model_probability":0},"exact_selection_price_rank":true},"playable_shadow_v0.3":{"rows":4,"max_absolute_probability_delta":{"model_probability":0,"calibrated_probability":0},"exact_selection_price_rank":true}}; 65 tests passed, no research error. Manifest archived REPLAY_ONLY. Automatic research skip verified run 45832321618; independent full research replay 45832065555 succeeded with 65 tests. No original records changed, no new prospective evidence, no predictive weights/gates changed. Live-only duplicate/cutoff check and incremental history fetch not exercised end-to-end on fresh slate; first expanded live lock pending. Legacy Nov11 workflow was triggered by assembler edit; not an eligible new lock or grading source. Private artifact backup/advanced-data permissions remain outstanding. Reusable official runner is scoped to current 2026–27 season and requires nonempty four boards; fully missing market needs explicit supported partial handling. Next: verify fresh live end-to-end and improve reusable postgame grading/ledger review, address private archive retention before expiry. Do not repeatedly tune on old results.

## 2026-11-26 — reusable postgame grading
- Added scripts/grade_daily_core.py, grade-core.yml, 3 settlement/ledger tests and docs/DAILY_CORE_GRADING.md. Explicit target_date/core_run_id/optional research_run_id via workflow dispatch or config/postgame_grade_request.json. Verify successful main workflow metadata, clean original core timestamp, all frozen core hashes, candidate/card probabilities/prices, research artifact linkage and source hashes. Fetch finalized locked games only, strict date/game/team/start/participation validation via existing boxscore parsers; settle original frozen picks, no rescoring. Grade Top10, Playable, price shadow, ATG blend Top10, ATG consensus; unified grader handles totals, goalies, spreads, goalie consensus, ATG and basis where present. Pushes/DNP/nonstarter excluded from settled accuracy; empty cards supported. Raw outcome data not uploaded. Produce derived grading artifacts, proposed season summary and separate research ledgers, prior ledger hashes for publication review; no automatic canonical writes. Reject duplicate graded dates; optional official-only run explicitly marks research not supplied. Preserve existing historical cumulative rounding convention. Later research-only grading uses existing workflow.
- Original Nov25 frozen-source review run 45832841597 succeeded, artifact 15122942468; all 34 frozen official/price-shadow card rows and original summary metrics reproduced, all nine original unified research summary rows matched. Top10 5–5, Playable 10–10 +17.780559u, price shadow 3–1 +1.562096u; blend 5–5, ATG consensus no qualifiers. 14 finalized games. No duplicate prospective ledger appended; review output labeled FROZEN_SOURCE_REVIEW_ONLY. Archived verification manifest. Separate CI run 45832869469 passed 68 tests. Final dated-request and prior-ledger-hash safeguards committed; verification run 45833011900 started, status to verify before claiming final revision tested. No fresh slate has used the new live grading proposal, expanded research grading or incremental daily core yet. Private archive backup and advanced-data permissions remain unresolved. No model/gate promotion, no official historical record changes. Next prioritize archive retention and fresh live end-to-end, rather than further retrospective tuning.

- Final reusable grading verification 45833011900 succeeded; artifact 15124370152, 68 tests passed, same original grades and research summary, four prior ledger hashes recorded. Review manifest updated; no new canonical grade or live-slate evidence.

## 2026-11-26 — frozen archive retention and recovery audit
- Confirmed repository visibility public and original dependency archives still available: team/goalie 15069296241 and skater 15067769899 expire Dec25 2026; ATG bundle 15068418480 and margin bundle 15069647695 expire Feb23 2027. Added original Nov25 core 15073700466, research 15073920102 and grading 15122245729 evidence to inventory. config/frozen_archive_inventory.json pins seven original run/artifact IDs, ZIP digests, source commits, expiration and five essential payload hashes. Extended existing recovery utility via scripts/backup_frozen_archives.py, two tests and docs/FROZEN_RESEARCH_RECOVERY.md; optional authenticated gh CLI downloads exact ZIPs outside public checkout, verifies whole ZIP and critical members, rejects mismatches/overwrite, no unpickling or uploads. Existing member-only verification retained.
- Integrity workflow 45833447775 succeeded, artifact 15123566078, 70 tests passed; all seven original ZIP digests and five pinned payload hashes verified. Temporary runner downloads deleted, only checksum report published; data/model_runs/2026-11-26_frozen_archive_integrity.json committed. No permanent private backup created or confirmed: no authorized private storage destination provided. User given original download run links and recovery instructions. Current public Actions depend on original artifact IDs; after expiry authorized private restoration/execution configuration still needed. No source permissions or commercial use rights established. No new historical data, model fit, grades or predictive changes. Next: confirm private backup before Dec25; verify first expanded prospective slate and investigate advanced data licensing only with approved source rights. Official v0.2.0 remains unchanged.

## 2026-11-26 — advanced data rights review and offline feature prototype
- Reviewed MoneyPuck download rights, NHL EDGE/terms, PuckAPI rights and actual terms (updated Nov25), onice terms and Sportradar official API docs. MoneyPuck noncommercial/ad-hoc journalism with attribution; other use requires permission. PuckAPI provider permits commercial derived forecasts/model training subject to terms and upstream limits, prohibits standalone raw redistribution, no league rights or confirmed pregame starter feed; 500 free credits, Starter $19/10k credits, Pro $49/30k credits advertised. onice commercial API plan required; Sportradar commercial license quote. No account activated, purchase, bulk collection or source-specific approval. Confirm coverage, licensing, current timestamps and FanDuel-specific availability before actual ingestion; no price substitution.
- Re-read original 18-game probe: no missing shooter/geometry/strength/goalie presence, one missing shot type, both PP reports 36 rows/game; sample only, actual full participation and units still require reconciliation. Added offline src/wshlx_nhl/advanced_shot_research.py: chronological logistic xG cross-fit, defended ordinary unblocked shots, no shootout/blocked inputs (caller responsibility), empty net/penalty shot separate; fixed features geometry/strength/type, no same-game goal labels in fitted features. Explicit complete-game reconciliation contract, matched participants and explicit PP zero rows, lagged player xG/attempts/danger proxy/PP time features with valid counts. Danger proxy xG>=.20 is project-defined, not measured superiority. Three synthetic tests, CI 45833910414 73 passed; final additional index/game coverage guards in a60c103, CI 45833929062 pending at this checkpoint. No actual advanced-data fit or comparative model evidence. Docs ATG_ADVANCED_DATA_PROTOCOL.md updated. Next: confirm source rights and normalized data adapter, then independently reconcile counts and PP units; test on common chronological rows only after authorized inputs. Prioritize fresh live end-to-end and private backup; official v0.2.0 and historical grades unchanged.

## 2026-11-26 — advanced-data import contract and coverage checks
- Added src/wshlx_nhl/advanced_data_contract.py and scripts/check_advanced_data_bundle.py. Offline provider-neutral CSV schema for expected final schedule, player participation, shots (ordinary/empty-net/penalty-shot unblocked events; shootouts excluded), explicit PP time, independent goals/SOG/unblocked attempt reference counts. Manifest verifies schema, units, row counts, file SHA256 and declared research authorization. Synthetic default; real data requires explicit flag and provider/rights reference, not independent legal verification. Exact game/participant IDs, team/date match, no duplicate events, PP seconds <= TOI and independent count reconciliation including zero rows. Reject incomplete bundle instead of silently removing games; source-specific mappings and independent source completeness still require verification. Optional chronological xG/lagged usage smoke construction returns summary only; no raw export or network access. Eight synthetic tests added, CI 45834283335 succeeded with 81 tests. No source-specific adapter, actual advanced statistics or fitted real-data model; no purchase/credentials/licensing approval. Docs ATG_ADVANCED_DATA_PROTOCOL.md expanded. Prior offline prototype final CI 45833929062 confirmed success. Official v0.2.0 and all grades unchanged. Next substantive step requires authorized real inputs or a new clean slate; permanent private archive copy also outstanding. Do not equate software test count with forecast performance.

## 2026-11-26 — private backup package and free-tier data acquisition decision
- Retrieved the seven original archive ZIPs through authenticated GitHub artifact downloads into the current private chat working environment. Independently verified all seven whole ZIP SHA256 digests, archive CRCs and five pinned member digests without unpickling. Created WSHL_X_NHL_PRIVATE_BACKUP_2026-11-26.zip (4,151,336 bytes, SHA256 fe378756f4418f344d3fff37a73f0d39d7c126dd5e3a0e766f390b649af55ba6) containing exact original ZIPs, verification report and instructions, delivered to user for private local saving. Not encrypted; keep private. No raw data committed to public repo, no persistent off-platform copy or user download confirmed. Four foundational dependencies and three Nov25 evidence artifacts only; code/ledgers remain in GitHub. Public runner recovery after expiry still requires private execution/storage configuration.
- Rechecked PuckAPI pricing, terms and endpoint docs: 500 monthly free credits, no card; get_shot_map and get_situation_time 10 credits each, season standings 2. Proposed bounded feasibility pilot: 18 already selected historical games (three per season across 2021-22 to 2026-27) x two calls = 360 credits plus six season standings calls = 12 credits; 372 estimated, excluding pagination or unexpected calls, stop at cap. Season aggregates are coverage checks only, not retrospective pregame features (provider recalibrates using full season results). Provider's team/goalie xG exists but individual/per-shot xG must be derived from shot data. Full shot season provider example 820 credits; game-level usage calls can be more expensive; confirm scope/coverage/rights and real sample before any paid decision. No account/API key connected, no new advanced observations acquired, no charge. Do not put API key in chat or public code. MoneyPuck noncommercial data terms and third-party upstream rights remain unresolved for commercial use. User can create free account; authorized export/local private acquisition required before model fit. No official predictions, grades or model change.

- 2026-11-26: User created private data repository and configured encrypted PuckAPI secret. Verified private visibility and connected write access; authenticated bounded 20-credit pilot succeeded, credits remaining reported 478. Raw responses and detailed validation provenance retained in private repository only. Initial internal checks passed; independent archive reconciliation and orientation/penalty-shot handling still needed before training. No further credits used, no official model changes. Private archive artifact retention remains finite.

## 2026-11-26 — authenticated advanced data feasibility expansion
- Original PuckAPI pilot independently matched frozen archive player identities/goals/SOG/TOI (36/36), official PBP unblocked events/coordinates/orientation/goalie presence (77/77, two confirmed empty-net attempts), and NHL time-on-ice PP seconds (36/36 exact, 20 explicit zero rows). Private reports retain provenance. No new credits for these checks.
- Completed the originally planned 18-game sample across all six seasons using 360 credits total (20 pilot +180 first batch +160 remaining batch), 138 free credits reported remaining; no paid plan activated. First batch stopped on provider-incomplete 2023021312 (256/259 strength events agree); quarantined without retry, acquired only eight previously unrequested games in second bounded run. 17 games passed internal/provider checks; only first game fully independently reconciled. No raw data published; private artifacts and report retained. One missing shot-type event and other missing goalie IDs need explicit classification. No real xG training, no changes to official model or grades. Next independently reconcile all accepted sample games and normalize events/PP units, address penalty-shot identification, then estimate full acquisition cost and rights before further credits. Private artifacts expire Feb24 2027; permanent backup remains separate.

## 2026-11-26 — full acquired-sample independent reconciliation
- Private workflow 45838844741 succeeded, private normalized feasibility artifact 15127297403, expires 2027-02-24; detailed report retained privately. Used original three acquired artifacts and per-response hashes. Independently checked 17 provider-accepted sample games against bounded reference boxscores/play-by-play/PP time reports; no new PuckAPI credits (last reported 138). Exact player identities/team/goal/SOG/TOI/PP seconds plus exact unblocked-event count, unique event match, coordinates, recorded attacking direction, goalie presence and shooter-relative strength required. Penalty-shot clues screened, not certified definitive classification. One original provider-incomplete game remained excluded. 12 passed, 5 failed first independent check: two total TOI, one PP seconds, one player goal/SOG, one ambiguous/unmatched shot. By season accepted 0/2/1/3/3/3 out of three sampled each; recent three seasons all passed sample only. No silent repair or imputation. Normalized private dataset 12 games, 432 participation/PP/reference rows each, 1,028 unblocked attempts; manifest FEASIBILITY_ONLY intentionally rejected by real-data training loader. Sparse sample not representative or continuous historical data. No actual xG training, predictions or official model changes. Next targeted mismatch audit (first-error counts not exhaustive), explicit penalty-shot identification and source/rights review, evaluate bulk-credit acquisition options and cost before requesting paid plan. Private retention still finite. Official v0.2.0 unchanged.

## 2026-11-28 — held-game discrepancy audit and acquisition cost review
- Private audit 46156148708 (artifact 15267178801) checked all six held games, using saved PuckAPI responses and bounded independent reference reports. All six unblocked event/coordinate multisets agree. Early-season shift-derived TOI differences up to 3s and 9s; PP differences up to 2s/9s/2s, one boxscore SOG discrepancy (+1 provider/event-derived vs reference), one provider-incomplete strength reconstruction (no override). Oct10 2023 duplicate event keys uniquely resolved by exact coordinates; V2 still failed unusual manpower state. Targeted diagnostic 46156265103 verified explicit PS award immediately followed by same-clock penalty-shot goal, state 1v0. V3 requires explicit immediate same-period/time PS sequence plus corresponding manpower/goalie state, flags separately for xG exclusion; ambiguous cases held. No assumptions of universal penalty-shot labeling. V3 run 46156316101 success, private artifact 15267851915, expires Feb26 2027. 13/18 games reconciled, 468 skater-game/PP/reference rows, 1,124 unblocked attempts. Five held. Original v1/v2 immutable. No new PuckAPI credits spent, last reported 138 Nov26. No continuous history, no model training or official changes.
- Current pricing docs Nov28: per-game both endpoints 138,900 credits gross for 6,945 games; bulk shot estimate ~5,000 plus 69,450 situation credits ~74,450, contingent on complete filters and caps (2,000 shots per call), date-batched situation still per-game cost. Provider example 820 credits full 2025-26 shot season, not verified for our target. Private acquisition decision doc records possible Scale $149/125k monthly or staged Pro $49/30k; no paid plan/charge authorized. Ask provider for exhaustive bulk retrieval/export, penalty-shot labels and licensing/retention details before expenditure. Preserve free credits. Private permanent backup and fresh official prospective evidence remain outstanding.

## 2026-11-28 — bulk shot pagination and full team-season feasibility
- Rechecked current PuckAPI shot docs: explicit limit max 2,000, offset/next_offset, regular season/game_type and team-season filters are now documented (supersedes prior uncertainty about shot pagination). Situation-time remains 10 credits per game, even date-batched. No paid plan or commercial upstream permission assumed. Private workflow 46156504640 (artifact 15268350106) spent 40 credits: 60+50 known pilot shot rows exact multiset vs original, then 2,000+2,000 EDM 2025-26 rows covering 69 games, no cross-page exact overlap, correct team/season. Bounded continuation 46156580562 (artifact 15267837512) spent 10 credits for final 805 rows and terminal next_offset null, no cross-page exact overlap. Team season 4,805 shot events, 82 unique games for 30 credits (20 credits separately used to validate known-game paging). Frozen independent archive reference 46156552404 verified exact 82 game ID set and 282 goals, but PuckAPI-derived SOG 2441 vs frozen 2438, positive player-game rows 1092 vs 1091; both game/player count hashes differ. No silent correction, no real model training. Private report reports/2026-11-28_bulk_shot_pagination.json records provenance. Last live balance 88 credits; project used 410 total, no paid upgrade. Team-season route roughly 32*30=960 credits per full season if similar page sizes, rough six-season allowance 6,000 credits before validation and backfill, not a guaranteed full dataset. Separate expensive PP acquisition remains ~69,450 gross. Next isolate per-game/player count mismatches from frozen reference and ask provider for rights/complete historical export/pricing; do not spend more credits before resolving. Private artifacts expire Feb26 2027; no permanent backup confirmation. Official v0.2.0 unchanged.

## 2026-11-28 — live slate locked
- Reusable official v0.2.0 core run 46158907536, artifact 15268253295 uploaded 15:16:45 UTC before first puck 21:00 UTC; 81 tests passed. 13 games, 579 submitted, 574 scored (446 ATG, 78 team, 50 goalie); five unresolved ATG excluded, no Seattle goalie line. Top10 10, playable 31, price shadow 2. Original archive extended by 29 games through Nov27 (6,974 total); no permanent updated raw copy. Archived all three cards and core lock summary in data/model_runs/2026-11-28_*. Research run 46159025076 artifact 15268692187 uploaded 15:17:42 UTC before first puck, 443 ATG common candidates (three team mismatch exclusions), 13 spread/total pairs, 25 goalie lines, consensus 15 direction / 6 v0.3 gate / 3 all gates. Both original artifacts independently time verified; no grading yet, grade after finals using reusable grader with original run IDs. PuckAPI paused. No official model changes.

## 2026-11-28 — graded November 29
- Original clean core/research run IDs 46158907536/46159025076 graded by run 46328115667 artifact 15336766943, all 13 final; prior ledger and output SHA256 checks required before publishing. Top10 7-3 (-0.0301u diagnostic), official playable 10-19-2 -10.1160u, price shadow 1-1 -0.1071u. Cumulative clean Top10 75-54 (1 void), playable 70-117 (3 voids) -34.1557u, price shadow 5-7 -2.7117u.
- Official spread 4-0 +2.6657u, totals 2-0 +2.34u, ML 0-4 -4u, ATG 1-7-1 -5.8u, goalie 3-8-1 -5.3217u. Goalie v0.1 9-8-2 -0.2132u, v0.3 3-5-1 -2.1294u; strict prospective goalie consensus 2-1 +0.9091u (Wolf/Kochetkov wins, Silovs loss). Nov25 strict 3-0 +2.7821u remains distinct diagnostic cohort. ATG fallback 0-4-1 -4u, no existing or three-way ATG consensus qualifiers. ATG shot 1-3 +1.6u, boosting 0-1 -1u. Cumulative clean research totals official 5-0 +4.9021u, goalie v0.3 7-6-1 +0.5962u.
- Lessons: highest probability not sufficient for value, strict consensus promising but only three clean selections, limited-history ATG price tails continue to require separate audit, goalie workload error persists. No predictive changes on this slate alone. Continue prospective research; add dedicated strict ATG consensus research ledger only after validation; PuckAPI paused.

## 2026-11-29 — followup development
- Strict three-model ATG consensus implemented in src/wshlx_nhl/atg_strict_consensus.py, daily pregame/grade research integration; same 5pp edge + 5% EV per model, min of three probabilities for strict reporting, no forced picks; separate fallback guard requires both challengers for fallback only, preserves official probabilities and anchor selection; matched universe only. Dedicated derived ledgers in future grading outputs, canonical prospective ledger source. No new prospective slates locked yet. Original Nov25/28 records unchanged.
- Audit run 46329637719 artifact 15337587237 completed with four verified source archives. First attempts failed on ID dtype and actual/frozen save mismatch; corrected ID normalization and explicitly quarantined Jesper Wallstedt Nov25 (fresh 17, frozen 16, both under 24.5), no outcome changed. 46 reconciled starts, all >=50m; v0.2 shot MAE 4.77/save MAE 4.69, v0.3 4.50/4.51. Nov28 23 starters, shot MAE 5.68/5.49, save MAE 5.52/5.40, volume rather than conversion drives mean error. Prior 770-start historical short-start audit still relevant, do not attribute Nov28 losses to early pulls. Full prospective workload improvement not yet validated.
- ATG 919 matched rows across two dates: official 3-11-1 +11.2u, fallback subgroup 2-7-1 +14u, established 1-4 -2.8u, strict zero, fallback guard 1-4 -2.8u; would remove BOTH Nov25 longshot winners, so no promotion. Research-only guard. Moneyline all 13 clean dated price cards: 7-15 -5.7879u; positive odds 4-14 -7.57u (8.242 expected wins), negative odds 3-1 +1.7821u. +100 to +149 2-9 -6.64u; +150 to +199 1-2 -.38u; +200+ 1-3 -.55u. Latest 27 game home win Brier official .23496, FanDuel no-vig .22006; 24 no-vig underdogs 5 wins vs 10.582 expected, 5 official qualifying dogs 0-5. No odds blending or price gate change to official. Next: calibrated price-aware ML shadow on separate prospective cohort, historical goalie short-start + volume variance challenger with correct lagged features; verify rest feature integrity before retraining. Totals unchanged and strict goalie consensus tracked separately. PuckAPI remains paused. No model promoted.

## 2026-11-29 — workload and moneyline challenger checkpoint
- Historical goalie workload run 46330123415 artifact 15337851009, SHA256 bf13d56b85aa6dc9f3b6ab8c68b91943c1bb97b6c1e603ea2d611081a05f7350; 13,890 verified archived starts, fixed train 2022-24/calibration 2024-25, evaluated 2025-26 (2,624) and 2026-27 through Nov24 (770). Poisson empirical and short-mixture empirical improve reconstructed v0.2/v0.3 on save MAE and mean Brier across five synthetic lines both seasons: 2025-26 MAE 5.365/5.367 vs 5.583/5.479; Brier .18928/.18938 vs .19786/.19440; 2026-27 MAE 5.069/5.068 vs 5.216/5.136; Brier .18199/.18184 vs .18761/.18586. Boosting not selected. Observed holdouts, not independent prospective results; existing architectures reconstructed with common earlier cutoff, v0.3 simulated 4k draws for benchmark. Short-risk discrimination limited; current archive zero back-to-back starts still requires independent schedule/source investigation. Frozen empirical distributions use only fixed training/calibration dates. No real historical odds beyond archived slate boards.
- Added independent daily goalie Poisson and short mixture boards, using original core resolved goalie IDs, hash-checked original history plus verified prior games, actual half-lines, original FanDuel prices, same 4pp/5% gates. Integrated separate grading and manifest hashes in unified research runner; failure isolated and recorded, never changes official or three-model consensus. Moneyline comparison integrated: official control, frozen direct margin home-win probability, FanDuel no-vig diagnostic (never qualifies), fixed 50/50 market shrink Stage B only (3pp/5% gates). No odds-aware effect on Stage A. Not fitted market calibration; insufficient archived odds for reliable estimation.
- End-to-end RETROSPECTIVE_DIAGNOSTIC_ONLY run 46330551478 artifact 15337762760, SHA256 6066872c0deffc56b4b10b6647844bd3a5c61562679e7991b59b5a6a04963e99, 87 tests passed; verified six original artifacts; reconstructed only through Nov24/27. Goalie 24/25 matched listed lines, frozen actual saves (including prior Wallstedt discrepancy preserved); Poisson 3-1 +1.5216u then 2-6-1 -4.0909u, combined 5-7-1 -2.5693u; mixture 2-1 +.7403u then 2-6-1 -4.0909u, combined 4-7-1 -3.3506u. Direct margin ML 4-4 -1.1566u then 5-3 +.6192u, combined 9-7 -.5374u; shrink 0 then 0-1 -1u; original ML 0-5 -5u. ATG strict zero both, guard 1-4 -2.8u. All these new comparisons retrospective, no new official grades, no promotion. Smoke and metrics saved in data/results/2026-11-29_*; unified runner/grader wired, not yet exercised on fresh live artifact. Next validate actual unified live run and grade; investigate goalie archive date/rest anomaly and long-term backup (original archives expire Dec25), expand prospective price calibration dataset. PuckAPI paused. Official v0.2.0 unchanged.

## 2026-11-29 — archive rest integrity and expanded moneyline cohort
- Fresh NHL schedule/explicit starter reconciliation completed run 46331100539 artifact 15337933295 SHA256 dd47815cdc1593aa54ba94e80d25360fd4bb5242c11fce84f562e2f8fb6ed3f5. First audit window erroneously began Oct1 and omitted 8 Sep29/30 games (42 spurious rest discrepancies); corrected Sep1-Nov24 full window and exact coverage assertion. All 385 games, 770 starter records, team results/counts, and original days_rest/starts_last_7d exactly matched; zero discrepancies. 89 team consecutive-day game occurrences, zero same-goalie consecutive-day starts, 42 relief appearances, 7 starters had appeared in relief on the prior day. Existing rest feature is correctly calculated between starts, not all appearances; fresh data same upstream NHL provider, not independent second provider. Do not 'fix' the zero start count. Next test all-appearance rest, recent minutes/shots, team rest and travel as research-only features across historical seasons; no predictive changes in this checkpoint.
- Moneyline recovery run 46331068875 artifact 15337823317 SHA256 cd1a5932782b0ced2b54c9c8ca886273818af8e685f67f7d084c8673bdd93932. Six original artifact IDs verified (Nov8 13630895312, Nov9 13723486248, Nov11 13896479846, Nov12 13987606460, Nov25 15073700466, Nov28 15268253295), upload before first covered puck, same exact FanDuel board prices, verified final scores; 51 game rows vs 27 before. Official Brier .2403408/logloss .6736567/AUC .63538, shrink50 .2332481/.6591455/.69231, no-vig .2269798/.6460276/.72231. Same fixed 3pp/5% gate retrospective: official 1-8 -7.1228u, shrink 0-1 -1u; no-vig benchmark only. No learned calibration fit; small recovered sample, retrospective only. Permanent derived cohort published workflow 46331252865: data/results/2026-11-29_moneyline_calibration_game_cohort.csv, SHA256 b37e21d03a630e12ce8a53df8db9b0cde1cd4f4a7d34ea320b9d57f865a7ff06; audit/metrics/manifest committed separately. No official grade changes. Future calibration dataset must include all eligible paired prices, actual outcomes and frozen source IDs, never use late-lock or selected-only cards as full-board calibration. Next append new prospective game-level cohort separately and investigate historical relief workload features. PuckAPI paused; original raw archives still expire Dec25, durable private backup unconfirmed. Official v0.2.0 unchanged.

## 2026-11-29 — goalie all-appearance workload recovery and ablation
- Separate NHL Stats REST goalie/summary game-report endpoint (`isGame=true`, gameTypeId=2, season filter; current through Nov24) recovered all six seasons via 500-row pagination. First run 46331574435 failed on schema difference `teamAbbrevs` vs observed `teamAbbrev`; corrected schema and added exact date reconciliation. Successful run 46331662572 artifact 15337713737 ZIP SHA256 20da49b474cdd039ae43385f3a0df4aeaf1583ebb10bd91645ef82c536daccac, appearances.parquet SHA256 86e42b2d5b3717f6948989d7c984af66bc9249d66901126873d04dc98b7d5f8f. Exact 6,945 games, 14,744 goalie appearances, 13,890 explicit starter identities/stat rows, 854 relief appearances, team-shot totals and source dates reconciled against original archive. Season relief 194/161/173/140/144/42. Same upstream NHL provider separate endpoint. PuckAPI not used. Raw artifact only, no durable private raw backup confirmed; original archive expiration unchanged. Coverage and manifest saved in data/results/2026-11-29_goalie_appearance_coverage.csv and data/model_runs/2026-11-29_goalie_appearance_recovery.json.
- Added src/wshlx_nhl/goalie_fatigue_shadow.py, leakage-safe calendar-day features: days since last appearance, minutes/shots/appearances prior 2/7/14 dates, team/opponent rest and games in prior 3/7/14 days. Not exact elapsed hours, no travel or playoff workloads. Target-day excluded; test perturbs target outcomes and verifies features invariant. Fixed Poisson architecture and existing training/calibration/evaluation cohorts, no holdout tuning. Run 46331783992 artifact 15338336727 ZIP SHA256 90ada6f79a297decb963248981e50aa891cb0ef7570e4c6ca50918e2d89ddbe7, 88 tests passed. 2025-26 base/schedule/starter/full-appearance save MAE 5.3646/5.3680/5.3705/5.3743 and Brier .189281/.189417/.189545/.189721. Current 770 starts save MAE 5.0692/5.0769/5.0805/5.0742 and Brier .181991/.182381/.182545/.182397. All added feature sets slightly worse than simple base on both cohorts; no promotion, no live runner changes. Prior observed holdouts and synthetic lines only, not proof about price profitability or all possible fatigue specifications. Metrics committed. Next examine prespecified fatigue subgroups and game/venue travel features only with verified dated arena data; consider regularized residual improvements rather than feature accumulation. Continue prospective validation of already integrated goalie Poisson/mixture and moneyline/ATG challengers. No official picks or grades altered, official v0.2.0 unchanged.

## 2026-11-29 — conditional goalie probability and interaction benchmark
- Added research-only src/wshlx_nhl/goalie_conditional_shadow.py, fixed Poisson/weighted binomial control, shot interactions (own shots against x opponent shots for, absolute shot difference, home interactions), conditional residual survival distributions by home/away and predicted-shot tertiles fitted only on 2024-25 calibration; fixed shrinkage pseudocount 200, unseen groups use global distribution. Existing train 2022-24, evaluation 2025-26 and current through Nov24. Actual short starts are postgame diagnostic only; no outcome-based group in inference. Tests ensure monotonic probabilities, shrinkage, target-outcome isolation. Run 46332169878 artifact 15337579763 ZIP SHA256 7f8ce01b085b1fdcd6d3186fcddb8eb5d0b01753c72286a730e91564f852f922, 90 tests passed. Results committed data/results/2026-11-29_goalie_conditional_{metrics,subgroups,lines}.csv and manifest. 2025-26 base/interaction/conditional/both save MAE 5.3646/5.3605/5.3664/5.3538, Brier .189281/.189101/.189458/.189027; current MAE 5.0692/5.0951/5.0671/5.0708, Brier .181991/.182343/.182650/.182390. No consistent probability improvement, no promotion or daily changes. Current base actual short-start MAE 13.825 (38) vs full 4.615 (732), home 4.937 (385) vs away 5.201 (385); high opponent volume >=32 prior r20 MAE 5.279 (25) vs <=28 4.983 (529); prior-day appearances 7 starts MAE 5.723/bias -4.429, too few to fit. 2025-26 high opponent volume 121 MAE 6.556; prior-day appearances 49 MAE 5.289/bias -.348. No stable fatigue correction or causal inference. Observed holdouts and synthetic lines only. Next evaluate count-distribution and short-start risk calibration with fixed development/calibration and grouped uncertainty; stop repeatedly tuning on these same observed holdouts, reserve future clean dates for validation. Travel requires dated venue data; not yet tested. Official v0.2.0, previous research cards and all grades unchanged; PuckAPI paused. Raw private backup still unconfirmed.

## 2026-11-29 — goalie count distribution and prospective freeze
- Implemented research-only goalie_count_distribution_shadow.py, discrete 0–80 count PMFs (endpoint tails), empirical residual and negative-binomial count models, fixed vs learned short-start risk. Fits on 2022–24, calibrated 2024–25, evaluated on previously inspected 2025–26 and current through Nov24. Run 46332699520 artifact 15338492786 ZIP SHA256 e5a5d7c4883bf52ae182897ab1f7b9c15a8eb59d2b7b11c07a052e57fa1d6aad; 93 tests passed. 2025-26 empirical/single NB/constant mix/learned empirical/learned NB Brier .18928125/.18962922/.18962489/.18938331/.18933103; current .18199052/.18280951/.18198198/.18183802/.18169064. Current learned NB delta vs base -.00029989, paired game bootstrap individual 95% interval [-.00082126,.00024858], 2000 resamples; all current intervals include zero. No evidence of reliable improvement. Current short risk constant .048018 vs learned mean .047864, actual .049351, AUC .61716; prior season learned AUC .56025. Learned NB 80% nominal interval coverage 83.38%, width 16.38 saves, CRPS 3.64309 current vs base 3.65030. Bootstrap does not account for serial/team dependence or multiple comparisons. Synthetic lines only; no profitability conclusion. Metrics/risk/lines/intervals/manifest committed under data/results/2026-11-29_goalie_distribution_*. No new daily models or official changes. Stop tuning these observed evaluation cohorts. docs/PROSPECTIVE_RESEARCH_CHECKPOINT.md records proposed fixed interim review checkpoints (100 matched settled goalie lines/10 slate dates; 100 qualified settled selections for price review; 100 new ML games), not power guarantees or automatic promotion. Next actual clean user-supplied slate and grade; preserve raw archive before Dec25 expiration. PuckAPI paused.

## 2026-11-29 — durable private backup and prospective moneyline capture
- Private repo kylewish19/wshl-x-nhl-private-data verified private before and after write. Run 46333194365 committed 12 exact original ZIPs (4,871,907 bytes) under backup/archives, with pinned inventory and backup/verified-report.json. Original seven archives plus Nov28 core/research/grade, six-season appearance history and goalie workload trained bundle. Every ZIP hash, size, CRC and pinned member hash verified; remote main tree checked for all 12. No new token needed, no PuckAPI calls, no raw public git writes. Private restore rehearsal 46333408435 independently checked committed ZIPs and restored six pinned members (team/goalie/skater histories, ATG/margin bundles, appearance parquet) into temporary scratch, hash matched, deleted scratch. Original source artifact IDs and timestamps unchanged. Public config/frozen_archive_inventory.json records PRIVATE_BACKUP_VERIFIED. Original raw artifacts still expire Dec25; live workflows still use original artifact IDs, private-to-runner restore/migration not yet wired. Private backup is a separate copy, not automatic ongoing replication or license clearance. Next test private authenticated workflow restoration and migrate runner safely before expiration.
- Added src/wshlx_nhl/moneyline_prospective.py and integrated core grader review-only outputs official/moneyline_game_cohort.csv and official/proposed_moneyline_prospective_game_cohort.csv. One row per final game, both original FanDuel prices and odds-blind locked probability, no-vig and fixed shrink50, final outcome, source IDs/upload time. Refuses incomplete pairs, nonpregame timestamps, duplicate or overlapping diagnostic dates, nonchronological append; prior existing ledger and historical cohort hashes included in grading manifest. Canonical future ledger path data/results/moneyline_prospective_game_cohort.csv must be reviewed and published manually, including absent-file check if first publication. Replays excluded, works without research artifact. 95 tests passed CI 46333364145. No fresh prospective games yet; historical 51-game cohort untouched. No trained calibrator, official v0.2.0 and gates unchanged, no historical grade changes. Next actual clean slate integration validation; travel research still untested, historical tuning remains frozen per docs/PROSPECTIVE_RESEARCH_CHECKPOINT.md.

## 2026-11-29 — historical runner restoration integration
- Added scripts/restore_frozen_inputs.py and safe exact-archive extraction tests. Core and unified daily research workflows now restore four pinned original historical input archives via metadata/size/ZIP SHA256/member checks, optional read-only private backup fallback only on original unavailability; mismatched bytes fail closed. Private API raw contents attempt failed run 46333716687, replaced with private git tree/blob base64 retrieval; private run 46333841055 restored all four exact ZIPs using private repo's scoped token. Public restore run 46333873773 restored all four original artifacts successfully and explicitly logged PRIVATE_FALLBACK_TOKEN_NOT_CONFIGURED. CI 46333823463 98 tests passed. No picks generated. Removed workflow-file push triggers for core/shadows to prevent stale dated requests on edits, retain explicit core request push/dispatch and successful same-repository main core workflow_run trigger for research. Original daily frozen pick artifact provenance unaffected; no model changes. Cross-repo unattended fallback remains blocked until owner configures public Actions secret NHL_PRIVATE_ARCHIVE_READ_TOKEN using fine-grained read-only Contents access to only private-data repo, then manually tests verify-daily-archive-restore workflow. Never share token in chat. docs/PRIVATE_ARCHIVE_RESTORE.md documents setup. Existing older diagnostic workflows not migrated. Private backup verified, no raw data exposed, no PuckAPI calls. Next fresh pregame slate validation, travel research only after reliable historical venue source, no more tuning observed cohorts. Official v0.2.0 unchanged.

## 2026-11-29 — historical venue schedule and identity recovery
- Added scripts/audit_historical_venues.py; run 46334266534 artifact 15339611389 ZIP SHA256 1d8f6f472b34f3e4ce57cd2237ca965e843e82530804879aeb9bd866a672c77e. Hash-verified original team archive; 192 team-season NHL club-schedule requests; all 6,945 games exact matching date, season, home/away identity and both team schedule responses, finalized state, venue name and UTC start/offset present. 57 venue names, 30 neutral-site flagged games, 13,698 within-season team schedule transitions, 9,752 venue-name changes, 4,034 venue-name changes with nonzero offset difference, 2,120 calendar back-to-backs. Schedule source omitted venue city for all rows. Counts of name changes are not physical travel counts; offset differences can include DST; scheduled start-to-start intervals are not actual rest. No geometry or model fitting. Output coverage/venue inventory/manifest committed, dated game schedule and transitions in artifact. CI 46334323747: 100 tests passed (offset parsing, lagged transitions and season boundaries, same-venue DST exclusion).
- Added scripts/probe_venue_identity.py, run 46334439275 artifact 15339387220 ZIP SHA256 18871756d96da76d3645571765b7e43b2996493ce9538dd297dca3f92bf1756a. First/last game per venue name, 102 unique games across all 57 names. Landing and boxscore both matched archive venue names and supplied city for all sampled games; landing supplied time-zone identifiers for all 102, boxscore none. Neither supplied stable venue ID or coordinate fields. Same upstream NHL provider, not independent source. Source-observed venue/city/timezone inventory and manifest saved in data/results/2026-11-29_venue_identity_*. Next verify dated physical arena aliases and coordinates using reliable location sources (do not assume home franchise arena or merge same-city distinct arenas), reconcile complete game-level timezone identities, then derive geodesic distance proxies; no actual travel itineraries inferred. No predictive changes or tuning observed cohorts. Historical venue artifacts not yet added to permanent private backup. Fresh user-supplied pregame slate needed to validate daily research cards; cross-repo fallback secret still pending. Official v0.2.0, historical grades unchanged, PuckAPI paused.

## 2026-11-29 — physical venue aliases and coordinate candidates
- Reopened source-observed 57-name venue/city/timezone inventory. Reviewed six same-building renames with dated NHL/team announcements or reporting; config/venue_physical_aliases.json preserves source URLs and explicit page-title candidates. 51 physical venue candidates, no grouping by team or city. scripts/recover_venue_coordinates.py retrieves Wikipedia coordinates/page identity and Wikidata P625, checks city text, unique entity, coordinate agreement within 1 km and archived UTC offsets at every game start. Initial run 46334924227 matched 50/51 venues and 13,694/13,698 transitions; generic Nissan Stadium lookup selected ambiguous/new stadium and was excluded. Reviewed Nashville government and Titans 2022 Stadium Series source, pinned original Nissan Stadium (Nashville), not the 2027 replacement. Successful run 46335030533 artifact 15339886696 ZIP SHA256 b349f10b92fe1d29aff2771258a1fe6b20f83996159669203a574c84dd54786d: 51/51 source-matched coordinate candidates, 6,945/6,945 games with matched archive UTC offsets, 13,698/13,698 within-season team transitions with geodesic distance proxies, 9,752 nonzero. Compare time-zone offsets at same current instant to avoid same-venue DST effect. Results registry/manifest committed data/results/2026-11-29_venue_coordinate_*, full dated game venues and team travel proxies artifact. 102 tests passed CI 46334955997. Wikipedia and Wikidata related sources; city/coordinate checks are source-matched candidates, not independently certified geometry. No actual travel routes, cumulative travel, rest hours or travel times inferred. No modeling or outcome fitting; official v0.2.0 and prior cards/grades unchanged. Next build fixed calendar/time windows for cumulative distance and direction with missing-history/season boundary flags and preserve venue artifacts privately; evaluate only predeclared historical diagnostics or fresh prospective cohorts, no further tuning prior evaluation sets. Cross-repository private restoration token pending; PuckAPI paused.

## 2026-11-29 — cumulative travel feature dataset and durable backup
- Added src/wshlx_nhl/travel_features.py and scripts/build_historical_travel_features.py. Run 46335526598 artifact 15340085729 ZIP SHA256 cc5fa5c04eebe973a94a5649c4250860cfbbeff4b7a2c993ffbf6f8461aa12ff; team_travel_features.parquet SHA256 336356af414322f500e55738cd2708bbdb250d5e7b688021b9a2ad6966bdd0bb. All 13,890 team-games and starter identities matched original archive, paired opponent features, no outcomes in feature table. 13,698 known incoming legs, mean 817.29 km, eastward/westward clock shifts 1,965/1,983 legs, 2,120 calendar back-to-backs (1,816 nonzero travel). Complete 3/7/14-day windows 13,490/13,178/12,585; median cumulative distances 1475.91/3098.15/5445.27 km; p90 3635.28/5422.56/8879.07 km. Windows are elapsed 72/168/336 hours, including legs assigned to destination scheduled start, not measured journeys; require history at/before boundary, exclude missing legs, reset season; prior game counts exclude target. 104 tests passed CI 46335504992. Coverage and manifest committed. docs/TRAVEL_RESEARCH_PROTOCOL.md freezes definitions and prespecifies development-only descriptive analysis, no retuning observed holdouts, no promotion. No predictive fit or live integration.
- Private backup run 46335669139 succeeded, all 16 archives verified, 6,856,154 bytes. Added venue schedule, venue identity, coordinates and travel features to prior twelve, verified private report. Original source provenance unchanged. Unattended cross-repository restore still requires owner's read-only secret. Official v0.2.0 and all historical grades unchanged, no PuckAPI usage. Next priority development-only travel association diagnostics or fresh pregame slate validation; no claim of predictive improvement.

## 2026-11-29 — travel development-only predictive ablation
- Added src/wshlx_nhl/travel_development.py, scripts/benchmark_travel_development.py and workflow. Run 46336091008 artifact 15340545050 ZIP SHA256 2e3403b82dac88de1d641d4302c5eb2f7f306bb2ab31e973b7a17c1d32f04c05, 104 tests passed. Verified original goalie/team and travel hashes. Fixed complete paired 7-day cohort: 2022-23 fit 2,490 team rows/1,245 games, 2023-24 evaluation 2,504/1,252. Ridge alpha100 or logistic C.1 with baseline lagged stats and home vs same plus 18 own/opponent travel, scheduling and b2b interaction features. Diagnostic baselines not official, no 2024-25 calibration or 2025-26/2026-27 evaluation used, no historical prices or ATG. Baseline/travel MAE saves 5.636584/5.652422, starter shots 5.618858/5.627088, team shots 5.011224/5.010166, team goals 1.391373/1.390308, totals 1.851873/1.848237, margin 2.168888/2.163933; ML Brier .239767/.240602. All individual paired 2,000 game-cluster bootstrap intervals include zero (not adjusted for multiple comparisons or serial/team dependence). No promotion or integration. 350 b2b team rows baseline actual-minus-pred saves +.695, starter shots +.827, team shots -.560, team goals -.158; 28 b2b >=1000km rows starter shots +1.154, team shots -1.046; 116 home b2b rows actual win .4828 vs predicted .5475. Exploratory conditional associations, not causal effects or reliable adjustments. Metrics/subgroups/manifest committed. Retain travel feature dataset privately; do not optimize on known holdouts. Next prioritize actual fresh pregame slate validation and grading, no need to add unproven models. Cross-repository private restore authorization remains pending. Official v0.2.0, all picks/grades unchanged, PuckAPI paused.


## 2026-11-30 — pregame core artifact verification incident
- All six submitted games, 203 ATG rows, 36 game lines, nine goalie lines (18 selections) ingested. Core run 46474025618, commit d61b96d101e8b9be07989e75e850e83fc4e444af, tests/restoration/scoring/upload succeeded; first puck 18:00 UTC. Manifest created 17:31:19.841293 UTC; GitHub run artifact listing independently returned artifact 15403918053, created 17:31:20 UTC, SHA256 86ee35ab0bdba0276a3ba5f2e3aa86ffc2cc9cf7c57f71aa391029c907076288. All 44 new finalized games through Nov29 appended, 6,989 total. 10 Top10, 14 official playable, 3 price shadow, original ATG consensus zero; goalie v0.3 completed. Final independent upload-check step failed at immediate artifact GET HTTP 404; workflow status failure, unified research run 46474273046 skipped. No late-lock claim: independent metadata precedes puck but existing successful-run gate has not been satisfied. Original outputs preserved, no rerun, no new grading or promotion. Need review recovery using pinned exact artifact, source manifest and all hashes; do not bypass success checks or include in clean ledgers before documented recovery. Future upload verification should handle delayed metadata availability without loosening cutoff. Full unified research not produced. Context coverage incomplete; no model changes. PuckAPI paused.


## 2026-11-30 — frozen pregame recovery succeeded
- Recovery run 46476361318, artifact 15405726240, ZIP SHA256 a51b9718e27720677df88f4b9f5c52a3b984b453166e33f6e7eb2e694d8476e9, uploaded 17:43:37 UTC before 18:00 UTC puck cutoff. 104 tests passed. Original 46474025618/15403918053 ZIP bytes, all 11 frozen CSV hashes, all five input hashes, source job successful execution/live upload, and final HTTP 404 evidence independently verified; core uploaded 17:31:20 UTC. No original picks regenerated. First recovery failed duplicate named step, second failed CLI terminal escape restriction; corrected both, third succeeded. Permanent run-scoped metadata lookup retry in core workflow commit f769c7a62754b412d46f242f7dd99196e742ac28, CI 46476107530 passed. No predictive changes.
- Research matched all nine goalie lines, 200 ATG rows, six team-game pairs. Goalie v0.1/v0.2/v0.3 qualified 6/3/2; six unanimous directions, one v0.3-gated and one all-gates (Skinner O19.5 -120). Poisson and short-mixture both qualify Saros O23.5 and Skinner O19.5. Official total/spread/ML counts 2/2/2, direct margin spread 3, direct margin ML 2, shrink ML 1; strict ATG and fallback guard zero, shot ATG 1, boosting zero. All outputs and proof referenced in data/model_runs/2026-11-30_recovery_summary.json. Original failed-run conclusion and dated research workflow path still require narrowly scoped grading adapter, including research/ subdirectory, verified proof and ZIP hashes; do not weaken general source guards. Grade after all finals only; no cumulative changes yet. Private archive authorization pending, PuckAPI paused.


## 2026-11-30 — supplemental goalie board rejected by integrity checks
- User supplied Vejmelka 22.5 (-102/-130), Commesso 25.5 (-112/-118), Vladar 23.5 (-118/-112) after first slate puck drop; separate input data/odds/2026-11-30_goalie_saves_supplemental_FanDuel.csv, commit 3b8174421b849671dce13f0b9b3a2c52556a3d55. Original full-slate and personal cards unchanged. Initial supplemental workflow 46534764527 failed exact prepared historical hashes; second 46534966607 confirmed 6,989 prior games through Nov29 but failed original nine-line prediction parity. Max absolute over-probability deltas v0.1=0, v0.2=.005285803796240884, v0.3=.01915; expected saves max deltas 0, .09441362453254598, .23163508136391897 respectively. Refetched history hash team 7a328884904944641bb61403ee8ea666d7087b1c35c77aefe8195729648eaff7, goalie 443da92a61a186d14e06a367a656819fbd7323f16deca9c66f5f9f24ac16f36c, differ from original core manifest. Cause not established; no supplemental forecast artifact published or qualified picks. Do not loosen parity gates or substitute control replay for original picks. Future work: retain exact prepared daily historical snapshot and model state in authorized private storage, diagnose source revisions/order/feature changes, and test separate matchup-pregame supplement workflow before live use. No predictive changes or grading updates.


## 2026-12-01 — November 30 grading and Sunday recovery
- Verified grading run 46736507768, artifact 15534148862, original core and research ZIP digests and all grading output hashes checked. Prior canonical ledgers verified before publication; no model changes or retrospective picks. Top10 8–2; official playable 5–8 with one void, -0.382505u; price shadow 2–1 +0.617495u. Cumulative Top10 83–56; playable 75–125 -34.5382u; price shadow 7–8 -2.0942u. Goalie strict unanimous all gates 0–1 -1u, direction-only 5–1. Supplementals remain excluded.
- Sunday Nov29 two games (MIN@CHI, VAN@BOS) and Monday Nov30 six games reconciled: 16 team rows, 16 starter rows, 288 skater rows. Sunday is history only; no retroactive predictions. Coverage artifact 15533894782; no raw player data published. Current daily history runner refetches all completed games strictly before target. Private data archive refresh is separate.
- Lessons: consensus is not a guarantee (Skinner 13 saves), preserve data snapshots and inspect shot-volume errors; official ATG fallback still fragile, all official ATG qualifiers used fallback and one was void, 1–3 settled at 0u; no promotion based on a single slate. Preserve existing thresholds.


## 2026-12-01 — daily state retention and Nov30 goalie diagnostic
- Snapshot inventory and private-only archive utility added (ef67ebc747e0c3657cddbd2060fb258bbe67d1ee); live core lock binds state manifest checksum (7e82fce6f43416386aed6453966645d84c41084f), workflow archive attempt after official upload validation (87b3fc28c0f651b79dc215c1bc317a428a515586). CI 46741401897: 107 tests passed. Exact prepared team/goalie parquet, skater snapshot, original input files, fitted goalie v0.1/v0.2/v0.3 states and dependencies inventoried. No raw state published publicly. Private upload and readback verification require owner-provisioned NHL_PRIVATE_ARCHIVE_WRITE_TOKEN; not operationally verified yet. Unified challenger fitted-state persistence and supplemental replay still unfinished. No predictive or price-gate changes.
- Private diagnostic run 46741571455; report reports/2026-11-30_goalie_shot_volume_diagnostic.json in private repo. Skinner 13 saves on 16 shots, 3 GA, 57:48 TOI, .8125 SV%. Four shot-volume models forecast 24.07–24.89 shots and 21.89–22.64 saves; v0.1 forecast 23.77 saves with no separate shot forecast. Algebraic error decomposition assigns ~82–84% of save overestimate to shot volume, remainder save-rate error; descriptive, not causal. Reconstructed through Nov29 (not exact original state) CHI shots for last5/10/20 22.6/22.9/23.8; WPG shots against 29.8/27.7/27.8. CHI played Nov29. Both workload challengers across all nine locked goalies mean shot overestimate ~0.13–0.14, shot MAE ~4.72, Skinner largest individual shot overestimate. No evidence of slate-wide systematic overestimate from this sample; no new handicap or model promotion. Track low-shot/back-to-back conditional errors prospectively; retain prior gates, strict agreement and price cohort distinctions. Nov30 grades/personal results unchanged; Dec1 ready for user odds intake.


## 2026-12-02 — December 1 grading
- Verified original pregame core 46744082908 / 15538578705 and unified research 46744419747 / 15538343890; grade 46972082792 / 15652644995. All 9 finals and prior ledger hashes checked; no prediction changes. Top10 5–5; playable 3–19 -8.030769u; shadow 1–3 -2.230769u. Cumulative Top10 88–61; official 78–144; shadow 8–11. Strict goalie 0–1, cumulative 5–3; directional agreement 1–7. Goalie v0.2 0–6; all four official spread and four ML picks lost. ATG 2–5 +5.2u; no strict ATG picks. Personal four selections 1–3 -2.230769u, cumulative 10–9 +0.2781u, privately recorded.
- Review: Ellis made 20 saves, only 22 shots faced vs forecast ~28.7–29.1 from v0.2/v0.3; shot-volume error warrants prospective diagnostic, not threshold relaxation. All-gates consensus is not independent evidence. Official ATG fallback remains poorly calibrated despite one longshot win. Keep official/challenger records separate; no coefficient or gate changes; private exact raw state retention token still missing.


## 2026-12-02 — frozen goalie/spread residual and market-control research
- Completed residual audit run 46972967384, artifact 15655906293, ZIP SHA256 d05a13b977f2d296e4df53a69169c7a81ef0185feeeaede80d041dd7babb2cb0. Verified three original core and research artifacts, source cutoff and every locked output hash; matched 51 listed goalie lines, 49 settled starters and 28 games (Nov28, Nov30, Dec1). Source outcomes re-fetched from NHL; not exact historical raw snapshot parity. Original v0.1/v0.2/v0.3 save MAE 5.20368/5.28923/5.08498 on same 49, signed mean error -.08889/+.33195/-.28995. v0.2/v0.3 shot MAE 5.52054/5.26897, signed shot errors +.33239/-.31301. Workload models only 26 settled starts. Residual correlations .949–.991 for original three, .9557–1.000 rounded with workload models; common actual term contributes to correlations, not proof of model innovation dependence. Never multiply model agreement as independent confidence. Dec1 v0.2 shot-volume misses for Tarasov 28.10 vs16, Oettinger 27.02 vs16, Lankinen 30.39 vs19, Ellis 28.66 vs22, Swayman 27.26 vs38. Both over- and underestimation; no blanket adjustment. Official +1.5 expected cover 68.31% vs actual 67.86% on 28 games; official qualifying +1.5 5–5. Direct margin +1.5 qualifiers 5–1, total spread 7–8, hence -1.5 qualifiers 2–7; small exploratory sample only. Aggregate report saved data/results/2026-12-02_frozen_residual_diagnostic.json. Do not optimize already observed dates.
- Implemented fixed binary-market no-vig and 50/50 official-market blend controls with seven tests (src/wshlx_nhl/binary_market_controls.py, tests/test_binary_market_controls.py). Same existing edge/EV thresholds; no-vig never qualifies; blend Stage B only, no weight tuning. Retrospective audit script scripts/audit_binary_market_controls.py consumes exact residual artifact and original core pairs, uses 49 settled goalie lines and 28 +1.5 pairs. Workflow 46975419770 triggered; not yet reviewed. No live integration, no model replacement, no official or personal card changes. Existing prospective research checkpoint sample thresholds remain binding. Private exact fitted-state storage still requires authorization; PuckAPI paused.

- Binary-market audit completed successfully: run 46975419770, artifact 15657686721, ZIP SHA256 4b5b638c561ad8e46b5340952e250fb884e5cf4dd721732486877780a255b6a2, 114 tests passed. Matched 49 goalie half-lines and 28 spread pairs on three previously observed dates. Goalie official/no-vig/shrink50 Brier .280784/.249731/.263532, log loss .756442/.692608/.720421; official 4–16 -12.52168u, shrink50 2–2 -.09091u. Spread official/no-vig/shrink50 Brier .208375/.204960/.205247, log loss .607410/.600413/.600810; official 5–5 -1.44146u, shrink50 2–2 -.21429u. Dec1 goalie shrink50 zero qualifiers; spread shrink50 0–2. Retrospective diagnostic only, no original pick changes or profitability claim. Aggregate report data/results/2026-12-02_binary_market_controls_diagnostic.json. Proposed next step: add fixed no-vig and shrink50 as separately tracked Stage B research controls to future pregame boards and paired settlement on common identities, without new threshold tuning or promotions. Not yet wired into live runner. Preserve existing 100-line/10-slate interim review and 100-qualified-selection price review targets.


## 2026-12-02 — binary market controls daily integration
- Added frozen paired board, validation and settlement in src/wshlx_nhl/binary_market_controls.py (c7fac4868373bf5cffb9e285d8543dd23368d614), integrated run_daily_shadow.py (c9b3ed9f985da54af3e2363396e54af03ca75c52) and grade_daily_shadow.py (07172605512ee09047d8233f0c2699310c629734). Separate goalie_saves_market_control and spread_market_control ledger keys; official_control, no_vig_control (never qualifies), fixed market_shrink_50. Complete source identity and price pairs, half-lines only, original v0.2 official goalie probability, official +1.5 spread probability; existing 4pp/3pp edge and .05 EV gates. Both sides complementary; no Stage A changes. Manifest records hash, coverage and gate counts, isolated build failure explicit FAILED_EXCLUDED. Grade frozen pairs, nonstarters void, one side per pair for probability metrics, all qualifying sides for price metrics. Proposed ledger uses existing review-only publication; retain binary_market_graded.csv on future reviewed publication. Existing source artifacts without binary section remain compatible. No retrospective entries in prospective ledger.
- Integration smoke run 46976180630 succeeded, artifact 15656753002 ZIP SHA256 3dfb173d98bbfc2b2df6c74b7bb69b5c7132f2783549135e2e2239622878422b; all 117 tests passed. Verified original Dec1 core/research locks and 26 pairs (17 goalie, 9 spread), 156 rows, all settled. Reproduced benchmark official goalie 0–6, shrink50 zero picks; official spread 0–4, shrink50 0–2; no-vig zero qualifiers. Smoke only, not prospective results. Docs PROSPECTIVE_RESEARCH_CHECKPOINT.md updated with required future publication. Next fresh pregame slate: verify new comparison hash, counts and timestamp, grade and review publication; no promotion or weight tuning until prespecified sample targets. No changes to official picks, coefficients, strict consensus or historical ledgers. Private exact state retention still blocked by missing authorization; PuckAPI paused.


## 2026-12-03 — December 2 grading
- Verified original clean pregame core 46977529679 / 15655919519 and unified research 46977811110 / 15658970096; grade 47205321867 / 15774881294. All three final scores verified and 117 tests passed. Top10 7–3 (hypothetical +1.748745u, official ledger probability-only); playable 4–2 +1.45817u; playable shadow 0–1 -1u. Cumulative Top10 95–64, official 82–146, shadow 8–12. Strict goalie zero qualifiers, cumulative unchanged 5–3 including Nov25 diagnostic; unanimous direction and v0.3 gated Vasilevskiy under both win. Goalie v0.1 1–0 +1u, v0.2 2–0 +1.81373u, v0.3 2–0 +1.90632u. Direct-margin ML 3–0 +3.08627u. Both new binary market controls froze and graded all 6 goalie and 3 spread pairs, zero shrink50 qualifiers, no-vig diagnostic only. Retain separate prospective results; no backfill. All three total models lose TBL@MTL O5.5; official and shot ATG 0–1 each, strict zero. 96 matched ATG rows, 94 settled, 2 void. No confirmed personal card, personal cumulative unchanged 10–9 +0.2781u. One good slate is not promotion evidence; no coefficient/threshold changes. Continue fixed prospective review targets. Exact private raw-state retention remains blocked by absent token.


## 2026-12-05 — December 3 grading
- Original core 47228218494 / 15785906711 and research 47228424709 / 15785537656 verified pregame; Kokko alias fix only, 118 tests. Grade 47597593496 / 15966270079: Top10 4–6, official 15–16 +1.385423u, shadow 1–2 -1.122807u. Strict goalie 2–0 +1.677193u, original v0.1 8–5 (1 void), v0.2 6–2, v0.3 7–1. ATG official 3–5 +1.4u, limited history 0–3, fallback guard 3–2 +4.4u, boosting 2–2 +9.9u. No model promotion. Supplemental Greaves rejected (original v0.3 probability parity drift 0.0021 vs .0001 allowed) despite exact history bytes. Personal eight pending private settlement. Dec4 missed, no retrospective picks. Dec5 separate late two-game research workflow 47598405363; do not merge partial cohort with official records; no earlier same-day outcomes used, pending validation. Exact private raw state storage still blocked.


## 2026-12-06 — weekend reconciliation
- Dec3 grades and private eight-pick card verified already published; personal 5–3 +1.0300804u, cumulative 15–12 +1.3082u (rounded). Full-slate Top10 99–70, official playable 97–162 -39.7254u, shadow 9–14 -6.4478u. Strict goalie full-slate 7–3 including Nov25 diagnostic; no duplicate grade.
- Private historical backfill run 47664195848 completed: Dec4 4 games (8 team, 8 starter, 144 skater rows), Dec5 12 games (24 team, 24 starter, 432 skater rows); archives backup/daily_history/2026-12-04 and 2026-12-05 with final scores and checksums. Four Friday and ten Saturday games have no pregame cards; history-only, never retrospective picks. Two Saturday late games separately tracked.
- Dec5 partial run 47598405363, core artifact 15965672955 and research 15965767057, both verified pregame. Partial grading 47664293017 / 15993921731 ZIP SHA256 590124da04253184346d30bdebbd123285f12756035db7633192f72d455c4de6; summary data/results/partial/2026-12-05_grading_summary.json. UTA 1–4 LAK, DAL 5–2 VAN. Strict Oettinger O20.5 lost (10 saves on 12 shots); shadow Vancouver ML lost. Primary candidates 0–2 -2u, NOT confirmed personal bets. Partial Top10 5–5, playable 1–5 -4.166667u; no canonical full-slate ledger changes. Lankinen O22.5 won (26 saves). Partial ATG fallback guard actually qualified Zuccarello and lost (prior pregame summary omitted it). All 118 tests passed. Oettinger miss again dominated by shot volume; no new model coefficient or price gate changes; no promotional evidence. Exact raw fitted-state retention remains blocked. Next full slate historical refresh must include completed data through Dec5; prior-only as usual.


## 2026-12-07 — Sunday catch-up and December archive reconciliation
- Sunday Dec6 history-only backfill completed in private repository run 47930045319; manifest backup/daily_history/2026-12-06/manifest.json records all 6 games, 12 team rows, 12 verified starter rows, 216 skater rows, four parquet SHA256 values, no postponed games. Unpriced games BUF@SEA, EDM@CHI, NSH@STL, OTT@MTL, SJS@PIT, WPG@ANA; no retrospective cards or grade entries.
- Filled permanent daily archive gap for already graded Dec1–3, private run 47930176286: 9/3/12 games (48 team, 48 starter, 864 skater rows total). Private daily history now covers Dec1–6 consecutively, 46 completed games, 92 team and starter records each, 1656 skater rows. Newly retrieved postgame snapshots are not replacements for original frozen inputs. Next live refresh expected 7041 completed games through Dec6; verify in runner before lock.
- Checked all four personal CSVs, zero pending rows, 15–12 +1.3081811u cumulative. Saturday Dec5 partial candidates 0–2 remain separately graded; no confirmation of personal bets. Last full official graded date Dec3; no subsequent ungraded locked card found. Full-slate records unchanged. No predictive code, coefficients, thresholds or official ledgers changed. Raw fitted-state storage authorization remains outstanding; PuckAPI paused.


## 2026-12-08 — December 7 partial evening grade
- Verified frozen Dec7 run 47931427764, core 16109103159 and research 16110710230, pregame 17:13 ET; partial grade 48181310120 artifact 16225029443 SHA256 9d8fe9dd6dfbfe833b87f9113613d25c9476d627dcb6058373ea659d95ac1854. Top10 2–8, playable 0–8 -8u, shadow 0–1 -1u, strict goalie zero qualifiers. Hellebuyck over lost with 21 saves; Greaves under lost with NHL grading count 34 saves (other sources report 35); Merilainen over lost with 18 saves; v0.3 Vasilevskiy under won with 19 saves; ATG boosting Kartye +390 won. No confirmed personal bets. Full-slate ledger unchanged. Partial grading summary stored data/results/partial/2026-12-07_grading_summary.json.
- Private history backfill 48181333604 completed all four games including unpriced COL@NYI; 8 team rows, 8 starter rows, 144 skater rows, hashes saved. Expected 7045 historical games through Dec7 for next live run. Goalie workload errors remain bidirectional, limited-history ATG 0–2; no coefficients or gates changed. Raw fitted-state retention remains blocked. No retrospective predictions.


## 2026-12-08 — expanded goalie residual diagnostic (in progress)
- Added scripts/audit_dec08_goalie_residuals.py and .github/workflows/2026-12-08-residual-audit.yml to extend the read-only Nov28/Nov30/Dec1 diagnostic to Dec2/Dec3 and the separate Dec5/Dec7 partial cohorts. Exact source artifact identities, sizes, hashes, prior grading manifests and pregame cutoffs checked. Five-model probability and expected-save comparisons on common settled identities; separate shot-volume and save-rate absolute components by actual short/full starts. No model refit or threshold change. First audit run 48182077658 failed on duplicate derived game column during partial outcome merge; corrected at 47d2c9eea4f6195c2a2725a3e243d684f6bbd304. Corrected run 48182162573 triggered at 43543f574e2e61408c16d35debdc6a723de0587a; inspect conclusion and artifact before claiming results. Existing prospective 100 common lines/10 slate interim review and 100 qualified selections formal price review remain binding. This observed-date diagnostic is not prospective validation. No historical ledger changes.

- Expanded audit completed successfully: run 48182162573 / artifact 16227396356 ZIP SHA256 65e58abe8acd43e5ea69e97d5b71973e36ff201c172d586387a749b62a0bdb87; 118 tests passed. Report data/results/2026-12-08_frozen_residual_diagnostic.json. 90 listed goalie lines, 87 settled original-model starts across seven dates; 64 common starts over six dates for all five (Nov28 workload not available). Common v0.1/v0.2/v0.3/Poisson/mixture save MAE 5.343/5.365/5.160/5.170/5.169, Brier .26654/.25974/.25160/.25495/.25501; v0.3 best on this observed sample only. Official shot MAE 5.606 on 87, full-start absolute decomposition 4.925 shot vs 1.107 rate (81.65% of sum of absolute components), short-start 6.833 vs 3.113 (68.70%, six starts). Dec7 Greaves expected 26.71 shots vs36, Merilainen 28.61 vs21, Hellebuyck 27.83 vs23. Shared signed save residual correlations .9606–1.000 rounded; common actual contributes, not proof of independent model innovations. No promotion, refit or gate tuning. Next bounded experiment: inspect prior-only team-opponent shot pace features and schedule-conditioned workload alternatives; predefine historical dev/calibration and future evaluation, no selection on observed dates. Prospective review targets unchanged.


## 2026-12-08 — priorities 2–7 development checkpoint
- Implemented distinct team-shot pace → starter exposure → save-rate challenger (`src/wshlx_nhl/goalie_pace_challenger.py`) and fixed schedule ablation; prior-only team/opponent rest, pace and workload, starter-only fatigue history, no price input. Low-history logistic ATG (`src/wshlx_nhl/atg_low_history_challenger.py`) fits and calibrates preceding-season GP<10 historical cohort separately. Fixed development 2022–24/calibration 2024–25; already inspected 2025–26/current season through Nov24 are diagnostic only. Historical benchmark run 48183135361 / artifact 16228920643 ZIP SHA256 7a13768c2da915597e6907145ed5f03cc84f6aca33c1a27fa73964b4c7c5c9b3, bundle SHA256 d38ecb53880e7ae603f690f66b2c1b92a5cc9140bba961964b8969bae72bf1b8. Results data/results/2026-12-08_challenger_benchmark.json, 121 tests passed. Goalie shot MAE Team Pace/Schedule/Poisson/Mixture 5.337/5.338/5.352/5.355 (2624 starts 2025–26) and 5.051/5.057/5.034/5.032 (770 current starts); small mixed differences, no promotion. ATG low-history cohort 5731/1190, logistic Brier .096281/.096367 vs boosting .096643/.096988 and historical fallback proxy .098356/.098138, log loss also improves; proxy is not exact official basis, no prices. 23 original count anomalies treated per existing audit, excluded from supervised fit/evaluation. No replacement.
- Historical feature parity smoke 48183750112 / 16227204696 ZIP SHA256 cc989e8cfad4cd2b235d4b300d334ad7b214599df241ee330e4c414c73117568 succeeded: 2 goalie starts, 4 research rows, 36 ATG rows, synthetic prices only; 121 tests. Fresh prospective pipeline `scripts/dec08_prospective.py`, `.github/workflows/dec08-prospective-challengers.yml`, pinned bundle config and idle request config created. Start fresh dates >=Dec9; full-slate core/research locks and original prepared history parity mandatory. Follow docs/PROSPECTIVE_RESEARCH_CHECKPOINT.md request schema and matched comparator design; separately grade and publish once per fresh date. Paired-control extension commit 159782793fd7386a48d5cacee55a7683040a7e9b and regression test commit 74ecb2f46605ecc718856900d853189f2f189308; CI 48184189716 pending at checkpoint. No prospective observations yet; future end-to-end source-chain validation still required. Original models, thresholds, picks, ledgers unchanged. Raw-state private storage still blocked. Priorities 2–5 and 7 implemented/benchmarked; 6 harness prepared, not a completed prospective evaluation.


## 2026-12-08 — fresh challenger cumulative publication
- Separate prospective ledger/report module, immutable daily grade publisher, idle publication request/workflow and empty cohort root implemented. Exact original lock/grade artifact identities, chronology and member hashes verified by publisher; frozen rows must match grade coverage, probability, price and gate fields. Duplicate date/source/grade IDs rejected, prior daily bytes retained, official/partial/personal ledgers untouched. Paired common goalie seven models and low-history ATG four models, game-cluster bootstrap Brier/log-loss differences, paper ROI, voids, distinct-line/date review counters and shot/save MAE and bias with actual coverage. Frozen v0.2/v0.3 expected shot columns restored from original lock, actual shots attached at grading; unavailable v0.1 shot count is reported missing. Idle publication test run 48184883572 passed 127 tests; final workload extension run 48185164261 succeeded. No fresh grades yet (only README in data/results/dec08_prospective), first eligible date Dec9. First real pregame/grade/publication end-to-end still needs verification; no promotion or model refit. Exact private fitted-state backup remains blocked. Request schema in docs/PROSPECTIVE_RESEARCH_CHECKPOINT.md.


## 2026-12-08 — full live slate frozen, awaiting finals
- User submitted all ten matchups, 344 ATG lines, 19 goalie lines (no Anaheim goalie price), 60 team selections, 442 total priced sides before exclusion. Core run 48187687826 / artifact 16229019323, ZIP 73553 bytes SHA256 86ea2e5b04ee08a6fe0e31c77c4473ad4c4ddaf7fd73f1a7bd96b58c3ce10425, uploaded 23:33:52Z before 00:00Z first puck. 7045 prior games through Dec7; 129 tests passed. Research run 48187900426 / artifact 16229049448, 139268 bytes SHA256 4131c70c52ef3463b077db6c5fb428bfed94d62ba9fe179fc893110789a07ef8, uploaded 23:35:06Z pregame. Verified hashes and exact frozen outputs in inspect run 48188140976 job 147908544132. No changes to models or thresholds. 342 ATG identities resolved, 341 active matched (Holtz and Kerins unresolved, Rosen inactive). All 19 goalie lines scored; Knight/Saros/Wedgewood/Kokko likely, Hill source text inconsistent. No personal bets confirmed. Official Top10 10, playable 25 (5 goalies, 1 total, 5 spread, 6 ML, 8 ATG); shadow 2 NYR ML +315 and NYR@CAR U6.5 -122. Strict goalie original 3/3 two: Kochetkov O19.5 -110 (5/5 price gates), Daws O22.5 -104 (3/5; workload challengers below 50%). Strict ATG 0, fallback guard 3 (Marchand, Terry, McDavid). Binary goalie shrink 0; spread shrink NYR +1.5 only. New Dec8 research challengers not counted today (first eligible Dec9). Exact private core-state upload unavailable: write token absent; manifest retained. Grade frozen core and research only after all games final; normal full-slate ledger, no partial cohort.


## 2026-12-10 — December 8–9 reconciliation
- Dec8 frozen full-slate core 48187687826 / 16229019323 and research 48187900426 / 16229049448 verified before first puck. Grade 48652157565 / 16459566161 ZIP SHA256 6056bf07653007a43d48b52c6f715aee764633d19e49fdc9181e72ec453c1244: Top10 6–4 (expected wins 6.881); official 4–20, 1 void, -16.353673u; shadow 1–1 -0.180328u; strict goalie 1–1 -0.038462u; goalie v0.1 4–8, v0.2 1–3 1 void, v0.3 2–2; official ATG limited history 0–5, established 1–2. Shot-based ATG 1–3 +5.5u. No confirmed personal bets; no retroactive picks. Official goalie save MAE 8.3923 on 18 starts; v0.3 8.2998. Market no-vig Brier lower than original goalie, spread and ML on this date; no promotion or model changes. Private archive run 48652169068 verified Dec8 10 games, Dec9 3 games; 26 team records, 26 starting goalie records, 468 skater records total; three Dec8 outcome parquet hashes match grading exactly. Dec9 unpriced DET@NJD, TOR@DAL, SJS@LAK; no fresh challenger locks, prospective cohort remains empty. Next history refresh expected 7058 completed games through Dec9. Private fitted-state authorization remains blocked.


## 2026-12-11 — December 10 reconciliation
- Dec10 frozen core 48654850032 / 16460220256 and research 48655179090 / 16460075674 verified pregame; first grading run 48820494708 stopped because parent manifest 21:47:51.034831Z was compared to whole-second artifact timestamp 21:47:51Z. Precision-only correction 60d8d1cbbcd23a2374c7c49f42a5289156ed3044 with regression test; exact pregame cutoff unchanged. Corrected grade 48821309521 / 16543006666 ZIP SHA256 81fdf7289e67a55d7f0692d947f3f253ba8fbef460507dbd740a8b1f9588e1da: Top10 4–6, official 8–20 -12.403480u, shadow 2–0 +1.676017u, strict goalie 1–1 -0.122807u. No confirmed personal bets. Original goalie v0.1 5–4 +0.206070u, v0.2 1–2 -1.122807u, v0.3 3–2 +0.650577u. Private backfill 48820516937: 11 games, 22 team and 22 starter rows, 396 skater rows, matching all three outcome parquet hashes. Expected next history 7069 through Dec10.
- New challengers first fresh lock 48655806222 / 16460305686 uploaded 21:51:12Z before 00:00Z; home-flag data fix only. Grade 48820504953 / 16543550409, published separately in 48821318481; 20 matched goalie lines, 45 settled fallback ATG observations (1 void), 1 date. Team Pace 0–3 -3u, Schedule 0–4 -4u, Low-History Logistic zero qualifiers; Brier .074392 vs original fallback .080319, shot .077693, boosting .075661. New goalie shot MAE 6.289/6.281 vs official 6.322; no meaningful advantage established. 131 tests passed. No promotion, refit, or threshold changes. Private fitted-state authorization remains unresolved.


## 2026-12-11 — Friday full slate locked, awaiting finals
- Four submitted matchups NYR@DET, NYI@CAR, CGY@PHI, LAK@SJS; 139 ATG, 8 goalie lines, 24 team sides =179 priced selections. All 8 goalies scored; 137 ATG identities matched, Anton Blidh (screenshot team conflict) and Rory Kerins unresolved. Five starters confirmed, Korpisalo/Bussi/Kuemper likely. Neutral context, final lineups incomplete. Core 48883832788 / 16573891106 ZIP 35773 bytes SHA256 6b9517aed98e67328e2ad0f6b13aac8ec1d02b9f645c258e7ec85faee04d52b9 uploaded 21:55:43Z; existing research 48883999203 / 16573731942 ZIP 62256 bytes SHA256 00b4bf64a70ab9925674501090c6e7617cd4c59447a3b1400046f41d135b592f uploaded 21:56:52Z; both before first puck 2026-12-12T00:00Z; inspect 48884235426 job 150333607787 verified. 7069 completed prior games through Dec10; 131 tests. Top10 10, official playable 7 (1 goalie,1 total,2 spread,2 ML,1 ATG), shadow sole NYI@CAR U6.5 -120. Strict goalie 0, strict ATG 0, fallback guard 0. Goalie v0.1 six/v0.2 one/v0.3 one/Poisson zero/Mixture one qualifiers. Binary goalie shrink zero, spread shrink two. No personal bets confirmed. No model or threshold changes. Exact private raw-state upload remains blocked by missing write token; state manifest retained.
- Second fresh challenger lock 48884226008 / 16572986952 ZIP 8051 bytes SHA256 e74d8d658ee20ca393bcbb4c588c7ea81ff2ebaa44d6f1dcc03eff08bf146105 uploaded 21:58:01Z; verified run and member hashes in inspect 48884449149 job 150334384283. Eight common goalie lines, 16 new goalie rows plus 40 original controls; 11 low-history ATG rows plus 33 controls. Team Pace and Team Pace Schedule both qualify Varlamov O28.5 -114 and Cooley O23.5 -125 (over probabilities .684070/.680259 and .617378/.616616 respectively); no Low-History Logistic ATG qualifiers. Grade original sources and new research separately after all finals, publish once using documented requests. Previously published prospective totals 20 settled goalie lines and 45 settled ATG observations over one date; Dec11 pending, do not count yet.


## 2026-12-12 — December 11 reconciliation
- Dec11 frozen core 48883832788 / 16573891106 and research 48883999203 / 16573731942 graded successfully in 48974293093 / 16616409422 ZIP SHA256 05097056f98fbefd6338282da9b99dcdbd26e25d070a04843a7b73d3a61e0016. Top10 8–2 +3.491675u hypothetical, official 3–4 -1.106995u, shadow 1–0 +0.833333u. Strict goalie zero qualifiers; unanimous direction Bussi and Cooley both won (2–0 direction only). v0.1 4–2 +1.344323u, v0.2 1–0 +0.819672u, v0.3 1–0 +0.909091u. Official ATG 0–1; existing model matched 137 ATG lines, 133 settled and four voids. No personal wagers confirmed. Private backfill 48974316414: four games, eight team and starter rows each, 144 skater rows; all three outcome parquet checksums match grading exactly. Expected history through Dec11 7073 games. New challengers grade 48974296096 / 16616069337: both pace models 1–1 -0.2u each; low-history logistic zero qualifiers, 10 settled rows and one void, Brier .138117 vs official fallback .143751, shot .134860 and boosting .122794. No promotion, refit or threshold changes. Separate prospective publication requested; two-day totals subject to verified publication. 131 tests passed; permanent raw fitted-state write authorization outstanding.


## 2026-12-20 — missed-date historical backfill and resume readiness
- Verified no pregame model locks, grades or confirmed personal wagers for Dec12–19. Existing Dec11 remains last graded slate. No retrospective picks; existing official, research, partial and personal ledgers untouched. Clean Top10 117–82, official playable 112–206 -69.5896u, shadow 13–15 -4.1188u; personal 15–12 +1.3081811u, zero pending. Strict goalie full-slate clean-only 6–5 +0.4250153u; Nov25 displayed diagnostic separately 3–0 +2.7821277u (combined displayed 9–5 +3.2071430u). Partial sessions still separate.
- All eight skipped days archived once in private repo `backup/daily_history/2026-12-12` through `2026-12-19`: 13/4/5/11/4/8/8/9 games respectively; 62 unique completed regular-season games, 124 team-game and 124 starting-goalie rows, 2232 skater-game rows, zero postponed games; final scores and four parquet hashes per date. NHL final boxscore workflow 50638720205 succeeded, archive commit c6c37d186dff21d28115feab098fde342d9f01f9. Skater archive follows existing ATG schema (goals, shots, TOI, PP goals; no assist column). No live price data fabricated.
- Prior-only readiness workflow 50639098344 succeeded, private receipt artifact 17370794285 SHA256 e474d3abb9d31cdac3ef6d96ff7d5378d58a061638fc1cb438668f1adc8208a7. Restored exact pinned team/goalie and skater archives, independently exercised existing `history` and `extend_history` through Dec19, reconciled all 62 new games with archived data (team goals/shots, starting goalie identity/saves/shots, skater identity/goals/shots/TOI/PP goals) and verified daily file hashes. Both historical corpora now validate at 7135 completed games, 14270 team and 14270 starter rows, 256790 skater rows; strict cutoff before Dec20. First readiness run 50638937791 failed on incorrect assumed assist field; fixed validation-only schema in ded3b74fca0fab25fb3b94606af2b6e0349ee6fc; no model change. Existing live runner will re-prepare prior-only inputs at next actual lock. No retraining or promotion decisions based on unpriced dates. Raw fitted-state write authorization remains unresolved.
- Dec20 has a game already underway (OTT@CHI) as of resume; do not count a late full-slate lock as clean. If user supplies upcoming matchups, use separately labeled partial pregame research before their individual first puck only, exclude already started games and same-day outcomes; follow existing partial cohort handling. Otherwise next clean full slate. No new forecasts without user FanDuel boards.


## 2026-12-20 — chronological missed-date research and isolated candidate refresh
- User authorized historical backtest/refits prior to live slate. Private run 50640374645 succeeded (131 tests passed), artifact 17371882836 ZIP SHA256 b65b34a0b264c87041b5a66df7065584fa76ece670351f01214eb3b450fdcf89; bundle SHA256 3711ea13ce053e8577278fec7257e9d60e23d1566a2f6284491b47a623f33bc5. Permanent private preservation run 50640640306 verified artifact identity, ZIP and five listed member hashes; archive and metrics in backup/research/2026-12-20, private commit 359351f7647e791a79bf492bcc60bedc2705ba8e. The new research bundle is NOT a promoted or live-integrated model. Original code/config/locks/all ledgers unchanged.
- Prior-only 62-game Dec12–19 historical diagnostic, 124 actual starter rows, 2232 actual skater rows (one goals>shots anomaly excluded per existing policy, 2231 valid; 214 low-history proxy rows). Fixed research reconstructions trained 2022–24/cal 2024–25; architecture-preserving refits trained from July 2022 before Nov14, calibrated Nov14–Dec11. Holdout results not used in test training; features only earlier dates. Refit for future-only research after evaluation: train before Nov22/cal Nov22–Dec19, plus original v0.3 refit with all eligible prior history, v0.2 and v0.1 reconstructed from existing historical training policy (not new coefficient promotion). Neutral-context team rates updated through Dec19. Actual participants known retrospectively, synthetic half-lines only, no original prices, no exact historical official ATG fallback identity or lineup context, no paper bets/ROI/prospective record changes. One existing v0.3 guarded denominator numerical RuntimeWarning appeared after successful metrics, no failed run; investigate before structural changes. Still require matched clean prospective reviews.
- Goalie Brier v0.2 reconstructed .193762 (save MAE 5.538), v0.3 .195902 (5.561), v0.1 .209821 (5.837). Fixed pace/schedule/Poisson/mixture .196858/.196630/.198134/.198413; pre-holdout refits .195536/.195469/.196390/.196636, modest calibration improvement only. Official v0.2 remained best on this sample, no promotion. ATG all goal-rate/shot/fixed boosting/refit boosting Brier .123246/.120679/.120088/.119827; low-history fallback proxy/shot/fixed boosting/refit boosting/fixed low logistic/refit low logistic .088916/.087357/.086233/.086343/.086737/.087633. Fixed boosting remains low-history leader; no threshold change. Team neutral-context daily/stale Dec11 Brier ML .251728/.251225, synthetic home -1.5 .187019/.187603, synthetic O6.5 .255736/.256372; mixed and small effects. No prospective predictions from missed dates. Future-only refreshed research bundle isolated, not validated live yet. Continue original model panel and price gates on next supplied slate; separately integrate new research only with explicit pregame frozen comparisons; no automatic switch. Dec20 OTT@CHI already underway, only remaining user-supplied games can be partial pregame cohort.


## 2026-12-20 — submitted team-market-only partial pregame lock
- User restricted Dec20 to spread, moneyline and total goals ONLY; no goalie or player selections. Eight submitted games PHI@BOS, DAL@WPG, TBL@DET, LAK@BUF, NYR@NYI, NSH@NJD, ANA@EDM and SEA@COL; excluded already-underway OTT@CHI. 48 exact user-supplied FanDuel sides frozen, no prices invented. Workflow commit 22b4a6c6a6b6e059e13af4dc046c9ef9863e147c, run 50641709522, independently verified artifact 17372153772 (created 2026-12-20T15:08:57Z before first selected puck 18:00Z). 131 tests passed. Cohort PARTIAL_TEAM_MARKETS_RESEARCH, not a clean full-slate official ledger entry. Do not rerun or overwrite; grade frozen artifact separately when all eight games final, preserve exact original rows and odds, no retrospective additions. Run archive contains full FanDuel input, core candidates, top10, playable, shadow v0.3, totals/spread/moneyline and spread-market-control boards, manifest and all CSV hashes; independently verified upload cutoff in job 156263142043.
- Existing neutral team goals model (20k simulations per game, no unverified context adjustments), pinned margin classifier, existing price-gate logic and 323 prior clean Playable grading rows. Strict prior history 7135 games ending Dec19; no Dec20 outcomes. No model promotion, no official ledger modification. Top10 BOS +1.5, WPG +1.5, DET +1.5, NYR +1.5, LAK +1.5, NSH +1.5, ANA +1.5, COL ML, SEA +1.5, TBL@DET U6.5. Primary Playable six: SEA ML +260, SEA +1.5 +110, BOS ML -106, BOS +1.5 -265, TBL@DET U6.5 -130, LAK +1.5 -188. Playable shadow v0.3 one: TBL@DET U6.5 -130. Three spread probability-model+price unanimous only BOS +1.5 -265 (market-aware 50% shrink does not qualify). No three totals comparators all pass price; no all four ML price consensus (no-vig benchmark cannot qualify by design). Separate research boards retained, no promotion.


## 2026-12-20 — later submitted goalie-only partial pregame lock
- User subsequently provided seven exact FanDuel saves markets in five not-yet-started games; does not alter morning team-market frozen lock. Workflow commit b609c92ba4854d37a91b5abc7eca9d10e723dd98, successful run 50689129533, job 156412018126, independently verified artifact 17391297715 created 2026-12-20T22:34:21Z before first selected puck 23:00Z. 131 tests passed. Cohort PARTIAL_GOALIE_MARKETS_RESEARCH; grade separately, don't merge into full-slate or modify team lock. All seven goalie IDs resolved; exact original sides/odds in artifact, 14 core candidate rows, 21 comparator rows, four directional-consensus rows, strict gate, original metrics, hashes. No same-day games in history (7135 through Dec19), 323 prior clean playable history rows. Existing v0.2 official and v0.1/v0.3 comparators unchanged. Listed starters need not be confirmed; void when nonstarter per user's screenshot.
- Explicit submitted lines: BUF Luukkonen 23.5 -114/-114; LAK Carter George 24.5 -122/-108; NYR Dylan Garand 24.5 -114/-114; NJD Hellebuyck 23.5 -110/-120; NSH Annunen 27.5 -102/-130; EDM Levi 23.5 -128/-104; COL Nabokov 20.5 -132/+100. Current teams verified, no extra players or lines.
- Official Playable four: Annunen U27.5 -130 (75.2013%), Levi U23.5 -104 (60.7706%), Luukkonen O23.5 -114 (59.6979%), Garand O24.5 -114 (58.7064%). Shadow Playable v0.3 zero. Unanimous probability direction four: Annunen U (69.9043% mean), Luukkonen O, Garand O, Nabokov O; only Annunen unanimous v0.3 gate and all three price gates, raw v0.1/v0.2/v0.3 Under p .6961168/.7520127/.649. Nabokov has only 4 historical starts; v0.1 league fallback; v0.2 probability direction Over but its price-selected side Under +100 at 47.6081%, both fail. George 0 historical starts; v0.1 fallback for George/Levi/Nabokov. All model and card grades to use exact frozen artifacts; no retrospective outcomes or promotion.


## 2026-12-23 — both Dec20 partial locks graded; complete historical catch-up through Dec22
- Verified public workflow history: only the two Dec20 partial locks since Dec11 grading; no Dec21–23 frozen picks or confirmed personal wagers. Dec20 morning team and later goalie frozen artifact digests verified, manifests/member hashes rechecked, pregame timestamps independently validated; grade run 51471318960 / artifact 17720897131 ZIP SHA256 e83a52d0a45003ce8989c86857fae2b38208a2dd5739fb3c10d6c3638a368cb9, 131 tests passed. Permanent separate archive published run 51471572754 commit fc40fd64e1c75a171bddfc75b0134b482515f4e5 under data/results/partial/2026-12-20 (frozen_team, frozen_goalie, graded, receipt). All original predictions/odds and grade CSVs retained; DO NOT regrade/overwrite or merge into full-slate or personal totals. All 48 team sides, 14 goalie sides, 21 goalie comparisons, spread/ML/totals/binary comparisons, consensus, and cards settled; 0 voids/pushes. Raw goalie-only Top10 6–4 +1.009956u includes opposing sides; direction-only 5–2 +2.100865u, preferred diagnostic. Team Top10 7–3 +0.957725u hypothetical; directions 16–8 (ML 5–3, spread 5–3, total 6–2), +2.796080u diagnostic. Team playable 2–4 -2.130769u, goalie playable 3–1 +1.523617u, aggregate 5–5 -0.607153u at one unit risked. Shadow Playable v0.3 team 1–0 +0.769231u (TBL@DET U6.5), goalie 0. Strict goalie Annunen U27.5 won (19 saves) 1–0 +0.769231u; all four unanimity directions 4–0. These are overlapping separate paper cohorts, never sum. Primary goalie directions: Luukkonen O23.5 26 W; George O24.5 26 W; Garand O24.5 26 W; Hellebuyck U23.5 26 L; Annunen U27.5 19 W; Levi U23.5 35 L; Nabokov O20.5 27 W. Price-gate v0.1 2–0 +1.526807u, v0.2 3–1 +1.523617u, v0.3 1–2 -1.230769u; no promotion on seven lines. No model changes or new bets.
- Private archive backfill run 51471170660, commit d3936cbc0d5168dec5153c0bff3d87e69991bc00, complete 9/5/11/0 games Dec20/21/22/23 (25 distinct game IDs, zero postponed), 50 team-game rows, 50 starting goalie rows, 900 skater-game rows, 25 raw final NHL boxscore JSONs plus model-ready parquet and per-date manifests/hashes. OTT@CHI history-only; eight Dec20 priced partial matchups, 16 Dec21–22 unpriced games. Dec23 schedule empty; no retrospective picks. All source model pipeline inputs independently verified through Dec22 by run 51471422940, artifact 17720821843 SHA256 c4c984e24a1bed8f3a8e3e40ffe37910dd9f1a13d97aee82f584f1bfac00f55e, matched all 25 games with archived stats/hashes and confirmed no duplicate or target-date observations. Both team/goalie and skater historical corpora now 7160 games, 14320 team and starter rows each, 257690 skater rows. No retraining/promotions or research benchmark changes yet on new data; canonical clean full-slate/personal totals unchanged. Next live slate after holiday break Dec26, await user actual FanDuel inputs and don't rerun Dec20.


## 2026-12-23 ET — permanent recovery rehearsal before Dec25 expiration
- Private repository confirmed private; private permanent-recovery verification workflow at commit `825840cb85814029d49f4c18929179e7aa759667`, run **51483445674**, succeeded. All 51 original archive ZIPs (9,497,861 bytes) verified against whole byte size/SHA256, CRC, safe unique paths; 7 pinned inventory entries and five critical foundation member hashes. All 37 recent-history files for 25 games (Dec20–22), and five member hashes in the Dec20 future-only research fitted-bundle ZIP verified. Restored four foundational archives team_goalie, skater_history, atg_bundle, margin_bundle from private checkout and forced private Git blob API using the private scoped runner token; compared extracted trees identical. No original expiring Actions archives accessed for the restore. Original private backup and source provenance unchanged. No data deleted, no models trained/promoted, no picks/grades modified. Private workflow first attempt 51483332345 found manifest member not separately unpacked; corrected verifier to validate the original ZIP member; final run passed.
- Public recovery-only workflow commit `896a43878b29ee94972331896ac3de53eceefd66` requires the read-only cross-repo secret, forces private restore and checks normal auto restore against it even after original artifact expiry. CI 51483386531 passed 131 tests. Public run **51483386558** deliberately failed `PRIVATE_FALLBACK_TOKEN_NOT_CONFIGURED`; owner needs to create restricted fine-grained Contents-read-only token for private-data repo, save it directly into public model repo Actions secret `NHL_PRIVATE_ARCHIVE_READ_TOKEN`, then dispatch **Verify daily historical input restore** on main, verify both `CROSS_REPOSITORY_PRIVATE_FALLBACK_VERIFIED` and `DAILY_AUTO_RESTORE_IDENTICAL_TO_PRIVATE_BACKUP`. Do not disclose token. Recovery docs updated commit `722bc81e34f24a4044e1c18e5f195c8f00892042`. Existing private recovery is operational while public cross-repo automatic restore remains blocked on access; never expose raw data or treat this as a model change. Separate fitted-state write credential still unconfigured/unverified. User explicitly wants data/model preservation before switching chat. Resume the ML/goalie research and normal slate process only under verified access; next game board requires actual FanDuel lines, no reruns of old dates.


## 2026-12-23 ET — paper boards and combined master models merged; market test; recovery token working
- Status: research only. Official v0.2.0, official gates, frozen picks, grades, canonical and personal ledgers unchanged. Nothing promoted.
- Recovery: owner configured `NHL_PRIVATE_ARCHIVE_READ_TOKEN`; verification run 51486817023 on main passed both `CROSS_REPOSITORY_PRIVATE_FALLBACK_VERIFIED` and `DAILY_AUTO_RESTORE_IDENTICAL_TO_PRIVATE_BACKUP`. The token has an expiry date chosen by the owner. The Dec8 challenger bundle (artifact 16228920643, expires 2027-03-08) is backed up privately as `dec08_challenger_bundle.zip` but its workflow still downloads the original artifact; migrate before March 8.
- History: Nov25–28 (42 games) added to private daily history, run 51479725185. All 7,160 completed games through Dec22 are preserved.
- New paper boards in the unified research runner, each isolated and hash-locked: `paper_boards.csv` (moneyline primary side, same-direction gate, market-favorite control, recalibrated spread and totals), `goalie_ratings_comparison.csv` (R1), `master_team_comparison.csv` (U1 moneyline, spread, totals, plus best moneyline of day), `master_goalie_comparison.csv` (M1). Graded into the existing research ledger under their own market/model names. Fixed settings: `config/dec23_recalibration.json`, `config/dec23_master_models.json`; do not retune on graded dates. Missing starters use a league-average goalie and are flagged by `starters_known`.
- Evidence and protocols: `docs/research/`. Priced-game test used 3,189 FanDuel moneylines (2024-25 to 2026-27) from public repo nielsenz/odds-api-current-save at 6b1317b; raw prices are not republished. Main findings: no card is profitable enough to bet. The moneyline model adds no measurable information to FanDuel's price. The 19–9 totals Playable record does not generalize (rebuilt gate 36–50, −19.6u over this season's priced games). Master spread is the only candidate positive in both recent samples (116–69, +23.1u) but was mixed in 2023-24; paper only. Master goalie model improves accuracy over every single goalie model tested, does not beat FanDuel's line (18–18, −1.8u on 219 lines).
- Owner decisions: totals card stays as is; no betting on closing-line tracking by hand; staying on free data. Planned next: free The Odds API key (`ODDS_API_KEY`, private-data repo) to test and then collect daily goalie-saves and player-shots prices; then a player shots model. PuckAPI balance was 8 credits on Dec23; no paid plan.
- Existing review minimums stand: 100 new ML games; 100 goalie lines over 10 dates; 100 settled qualifiers.


## 2026-12-24 ET — free prop price collector live; player shots master model S1 (paper only)
- Private repo workflow `collect-prop-odds.yml` (commit d07c5b5) saves pregame goalie-saves and player-shots prices from The Odds API free tier (500 credits a month, secret `ODDS_API_KEY`) into `backup/prop_odds/<date>/`. Checks every 30 minutes; pulls once per market per game inside 115 minutes of the start; stops at 10 credits left. FanDuel player shots confirmed on Dec24. FanDuel goalie saves NOT yet confirmed; check on Dec26.
- Player shots model S1: `src/wshlx_nhl/shots_master.py`, `config/dec24_shots_master.json`, evidence in `docs/research/RESULTS_PLAYER_SHOTS_2026-12-24.md`. Do not retune on graded dates.
- Score and grade saved prices with `scripts/score_prop_prices.py` (needs strictly prior skater, team and goalie history; pass history that includes the slate date to grade). Keep prices and row-level output in the private repo.
- Next: Dec26 slate (11 games, first 6:00 PM ET) and Dec27 slate. Nothing promoted; official records unchanged.


## 2026-12-24 ET — OWNER-APPROVED: Playable card v2 is the official Playable card from 2026-12-26
- Owner decision ("do all 3"): (1) master models U1/M1 produce the official Playable card for moneyline, spread, totals and goalie saves; (2) labels: spread WATCH, other three DONT_BET_YET; (3) new record starts 0–0 in `data/results/playable_v2_ledger.csv`. This supersedes "totals card stays as is".
- This is an owner change, not a claim of proven profit. Evidence: `docs/research/RESULTS_PLAYABLE_V2_2026-12-24.md`. On submitted games the new engine was 48–44, +3.2u against 89–122, −42.9u for the old one; no filter rule learned on earlier seasons held up in 2026-27.
- The old PLAYABLE_PRICE card, its gate, `make_cards.py`, `season_summary.csv` and all frozen history are unchanged. It continues as a background comparison and must be presented as such. Top 10 is unchanged. Goal scorers are not on v2.
- Code: `src/wshlx_nhl/playable_v2.py`, `config/playable_card_v2.json`. Output of the unified daily run: `playable_v2_card.csv/.txt`; graded into `playable_v2_graded.csv` and the v2 ledger. Publishing a graded slate must also commit the updated `playable_v2_ledger.csv`.
- Present the v2 card first, always with its labels. If the run reports NO CARD, say so; never substitute the old card. Partial-slate runners do not build v2 yet, so a full board including goal scorers is needed.
