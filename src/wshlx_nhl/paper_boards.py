"""December 23 paper boards for the unified research runner. SHADOW_ONLY.

Moneyline direction policies plus fixed recalibration of frozen official spread and total
probabilities. Official probabilities, cards, gates and ledgers are inputs only.
"""
import numpy as np
import pandas as pd
from .daily_shadow import price_fields
from .daily_shadow_grading import settle, summary
from .moneyline_direction import board as direction_board

COLUMNS = ["date", "game", "market", "model", "selection", "team", "line", "probability", "odds_american", "edge", "expected_roi", "qualifies"]
MARKETS = ("moneyline_direction_paper", "spread_recalibrated_paper", "total_recalibrated_paper")


def recalibrate(p, c):
    if not 0 < p < 1 or len(c) != 2 or not np.isfinite(c).all():
        raise ValueError("Invalid recalibration input")
    return float(1 / (1 + np.exp(-(c[0] + c[1] * np.log(p / (1 - p))))))


def build(candidates, calibrators, team_names):
    c = candidates[candidates.active.eq(1)]
    code = {v: k for k, v in team_names.items()}
    rows = []
    for r in direction_board(c).itertuples():
        p = r.no_vig if r.policy == "market_favourite_control" else r.probability
        rows.append(dict(date=r.date, game=r.game, market=MARKETS[0], model=r.policy, selection=r.selection, team=code[r.selection], line=np.nan,
                         **{**price_fields(p, r.odds_american, .03), "qualifies": r.selected}))
    for (date, game), g in c[c.market.eq("spread")].groupby(["date", "game"]):
        a, h = game.split("@")
        g = g.assign(team=g.selection.map(code))
        if len(g) != 2 or set(g.line) != {-1.5, 1.5} or set(g.team) != {a, h} or not np.isclose(g.model_probability.sum(), 1):
            raise ValueError("Incomplete spread pair")
        fav = g[g.line.eq(-1.5)].iloc[0]
        q = recalibrate(float(fav.model_probability), calibrators["home_minus15" if fav.team == h else "away_minus15"])
        for r in g.itertuples():
            rows.append(dict(date=date, game=game, market=MARKETS[1], model="official_recalibrated", selection=r.selection, team=r.team, line=r.line,
                             **price_fields(q if r.line < 0 else 1 - q, r.odds_american, .03)))
    t = c[c.market.eq("total") & c.line.isin([5.5, 6.5])]
    for (date, game, line), g in t.groupby(["date", "game", "line"]):
        if len(g) != 2 or set(g.selection) != {"Over", "Under"} or not np.isclose(g.model_probability.sum(), 1):
            raise ValueError("Incomplete total pair")
        q = recalibrate(float(g[g.selection.eq("Over")].model_probability.iloc[0]), calibrators["over55" if line == 5.5 else "over65"])
        for r in g.itertuples():
            rows.append(dict(date=date, game=game, market=MARKETS[2], model="official_recalibrated", selection=r.selection, team="", line=line,
                             **price_fields(q if r.selection == "Over" else 1 - q, r.odds_american, .03)))
    return pd.DataFrame(rows, columns=COLUMNS)


def coverage(b):
    return {m: dict(rows=int(len(g)), qualified={k: int(v) for k, v in g.groupby("model").qualifies.sum().items()}) for m, g in b.groupby("market")}


def grade(b, finals):
    k = ["date", "game"]
    if b.duplicated(k + ["market", "model", "selection", "line"]).any() or finals.duplicated(k).any():
        raise ValueError("Duplicate paper rows")
    d = b.merge(finals[k + ["home_margin", "total_goals"]], on=k, how="left", validate="many_to_one")
    if d.home_margin.isna().any() or d.home_margin.eq(0).any():
        raise ValueError("Incomplete paper finals")
    margin = np.where(d.team.eq(d.game.str.split("@").str[1]), d.home_margin, -d.home_margin)
    over = d.total_goals.gt(d.line)
    d["target"] = np.select([d.market.eq(MARKETS[0]), d.market.eq(MARKETS[1])], [margin > 0, margin + d.line.fillna(0) > 0],
                            default=np.where(d.selection.eq("Over"), over, ~over)).astype(int)
    d = settle(d, d.target.eq(1), np.zeros(len(d), dtype=bool))
    reports = []
    for (market, model), z in d.groupby(["market", "model"]):
        # One probability per game for calibration; every qualifying side for paper results.
        one = z if market == MARKETS[0] else z[z.line.gt(0) if market == MARKETS[1] else z.selection.eq("Over")]
        s = summary(market, model, one, "probability", "target")
        q = summary(market, model, z, "probability", "target")
        reports.append({**s, **{x: q[x] for x in q if x.startswith("paper_")}})
    return d, pd.DataFrame(reports)
