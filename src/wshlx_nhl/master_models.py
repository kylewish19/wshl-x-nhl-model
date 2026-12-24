"""One combined model per market, fixed weights. SHADOW_ONLY paper research, never official.

Weights were learned from 2022-23 through 2025-26 and live in config/dec23_master_models.json.
Every input comes from games strictly before the target date. Do not retune on graded dates.
"""
import numpy as np
import pandas as pd
from scipy.stats import poisson, skellam
from .daily_shadow import price_fields
from .daily_shadow_grading import settle, summary
from .goalie_ratings_challenger import HALF_LIFE, PENALTY, ShotRatings, save_rate

GOALIE_MODEL = "goalie_master_m1"
MARKETS = ("moneyline_master_paper", "spread_master_paper", "total_master_paper")
COLUMNS = ["date", "game", "market", "model", "selection", "team", "line", "probability", "odds_american", "edge", "expected_roi", "qualifies", "starters_known"]


class State:
    """Prior-only ratings and form for one slate."""

    def __init__(self, starts, teams, date, config):
        self.day = pd.Timestamp(date)
        s, t = starts.copy(), teams.copy()
        for d in (s, t):
            d["date"] = pd.to_datetime(d.date)
            if d.empty or d.date.ge(self.day).any():
                raise ValueError("History must be strictly prior")
            if d.duplicated(["game_id", "team"]).any():
                raise ValueError("Duplicate history")
        s["goalie_id"] = s.goalie_id.astype(str)
        self.s, self.t = s.sort_values(["date", "game_id", "team"]), t.sort_values(["date", "game_id", "team"])
        c = config["team"]
        self.goals = ShotRatings(self.t, "goals_against").fit(self.day, c["goal_half_life"], c["goal_penalty"])
        self.shots = ShotRatings(self.t, "shots_against").fit(self.day, HALF_LIFE, PENALTY)
        w = self.s[self.s.date.ge(self.day - pd.Timedelta(days=400))]
        self.league = float(w.saves.sum() / w.shots_against.sum())

    def conceded(self, team, opponent, home):
        """Expected goals and team shots conceded by team."""
        a = ([team], [opponent], [home])
        return float(self.goals.predict(*a)[0]), float(self.shots.predict(*a)[0])

    def b2b(self, team):
        return float((self.t.date[self.t.team.eq(team)].max() - self.day).days == -1)

    def save(self, goalie):
        g = self.s[self.s.goalie_id.eq(str(goalie))]
        return float(save_rate(g.saves.sum(), g.shots_against.sum(), self.league)), g


def _recent(x, n):
    x = x.tail(n)
    return float(np.log(x.mean())) if len(x) else np.nan


def team_probabilities(state, features, starters, config):
    """features: existing lagged margin features by game. starters: {team: goalie_id}."""
    c, rows = config["team"], {}
    for game, f in features.iterrows():
        away, home = game.split("@")
        base = {home: max(1.5, np.sqrt(f.home_gf * f.away_ga) * 1.02), away: max(1.5, np.sqrt(f.away_gf * f.home_ga) * .98)}
        mean = {}
        for own, opp in ((home, away), (away, home)):
            goals, shots = state.conceded(opp, own, int(opp == home))
            gq = 0. if starters.get(opp) is None else np.log((1 - state.save(starters[opp])[0]) / (1 - state.league))
            x = np.array([1., float(own == home), np.log(base[own]), np.log(goals), np.log(shots), gq, state.b2b(own), state.b2b(opp)])
            mean[own] = float(np.exp(((x - np.array(c["center"])) / np.array(c["scale"])) @ np.array(c["coef"])))
        h, a = mean[home], mean[away]
        raw = dict(home_ml=skellam.sf(0, h, a) + .5 * skellam.pmf(0, h, a), home_minus15=skellam.sf(1, h, a), away_minus15=skellam.cdf(-2, h, a),
                   over55=poisson.sf(5, h + a), over65=poisson.sf(6, h + a) + poisson.pmf(3, h) * poisson.pmf(3, a))
        out = {k: float(1 / (1 + np.exp(-(c["calibration"][k][0] + c["calibration"][k][1] * np.log(p / (1 - p)))))) for k, p in raw.items()}
        rows[game] = {**out, "starters_known": int(starters.get(home) is not None) + int(starters.get(away) is not None)}
    p = pd.DataFrame.from_dict(rows, orient="index")
    if p.empty or not np.isfinite(p.to_numpy(float)).all():
        raise ValueError("Invalid master probabilities")
    return p


def team_board(candidates, p, team_names):
    c = candidates[candidates.active.eq(1) & candidates.market.isin(["moneyline", "spread", "total"])]
    code, rows = {v: k for k, v in team_names.items()}, []
    for (date, game, market), g in c.groupby(["date", "game", "market"]):
        away, home = game.split("@")
        q = p.loc[game]
        if len(g) != 2:
            raise ValueError("Incomplete master pair")
        if market == "total":
            if set(g.selection) != {"Over", "Under"} or g.line.nunique() != 1:
                raise ValueError("Invalid total pair")
            if g.line.iloc[0] not in (5.5, 6.5):
                continue
            over = q.over55 if g.line.iloc[0] == 5.5 else q.over65
            prob = {i: over if r.selection == "Over" else 1 - over for i, r in g.iterrows()}
        else:
            t = g.selection.map(code)
            if set(t) != {away, home}:
                raise ValueError("Unknown team in master pair")
            if market == "moneyline":
                prob = {i: q.home_ml if t[i] == home else 1 - q.home_ml for i in g.index}
            else:
                if set(g.line) != {-1.5, 1.5}:
                    raise ValueError("Invalid spread pair")
                fav = t[g.line.idxmin()]
                win = q.home_minus15 if fav == home else q.away_minus15
                prob = {i: win if g.line[i] < 0 else 1 - win for i in g.index}
        for i, r in g.iterrows():
            rows.append(dict(date=date, game=game, market=market + "_master_paper", model="master_u1", selection=r.selection,
                             team="" if market == "total" else code[r.selection], line=np.nan if market == "moneyline" else r.line,
                             **price_fields(float(prob[i]), r.odds_american, .03), starters_known=int(q.starters_known)))
    b = pd.DataFrame(rows, columns=COLUMNS)
    # Highest-probability moneyline of each date, tracked without any price gate.
    m = b[b.market.eq(MARKETS[0]) & b.probability.gt(.5)]
    top = m.sort_values(["probability", "game"], ascending=[False, True]).drop_duplicates("date").index
    best = m.loc[m.index].assign(model="best_moneyline_of_day", qualifies=m.index.isin(top))
    return pd.concat([b, best], ignore_index=True)


def coverage(b):
    return {f"{m}/{k}": dict(rows=int(len(g)), qualified=int(g.qualifies.sum())) for (m, k), g in b.groupby(["market", "model"])}


def grade(b, finals):
    k = ["date", "game"]
    if b.duplicated(k + ["market", "model", "selection", "line"]).any() or finals.duplicated(k).any():
        raise ValueError("Duplicate master rows")
    d = b.merge(finals[k + ["home_margin", "total_goals"]], on=k, how="left", validate="many_to_one")
    if d.home_margin.isna().any() or d.home_margin.eq(0).any():
        raise ValueError("Incomplete master finals")
    home = d.team.eq(d.game.str.split("@").str[1])
    margin, over = np.where(home, d.home_margin, -d.home_margin), d.total_goals.gt(d.line)
    d["target"] = np.select([d.market.eq(MARKETS[0]), d.market.eq(MARKETS[1])], [margin > 0, margin + d.line.fillna(0) > 0],
                            default=np.where(d.selection.eq("Over"), over, ~over)).astype(int)
    d = settle(d, d.target.eq(1), np.zeros(len(d), dtype=bool))
    out = []
    for (market, model), z in d.groupby(["market", "model"]):
        if model == "best_moneyline_of_day":
            one = z
        else:
            one = z[home[z.index] if market == MARKETS[0] else z.line.gt(0) if market == MARKETS[1] else z.selection.eq("Over")]
        s, q = (summary(market, model, x, "probability", "target") for x in (one, z))
        out.append({**s, **{x: q[x] for x in q if x.startswith("paper_")}})
    return d, pd.DataFrame(out)


def goalie_features(state, board):
    t, rows = state.t, []
    for r in board.itertuples():
        away, home = r.game.split("@")
        if r.team not in (away, home) or r.opponent != (away if r.team == home else home):
            raise ValueError("Wrong goalie opponent")
        h = int(r.team == home)
        ga, sa = state.conceded(r.team, r.opponent, h)
        gf, _ = state.conceded(r.opponent, r.team, 1 - h)
        sv, g = state.save(r.goalie_id)
        own, opp = t.shots_against[t.team.eq(r.team)], t.shots_against[t.opponent.eq(r.opponent)]
        last = g.tail(20)
        x = {"shot_rating": np.log(sa), "save_rate": np.log(sv), "save_rate_20": (last.saves.sum() + 300 * sv) / (last.shots_against.sum() + 300),
             "goalie_faced_20": np.log(max(last.shots_against.mean(), 10)) if len(last) else np.nan, "exp_margin": gf - ga, "exp_total": gf + ga,
             "home": float(h), "b2b": state.b2b(r.team), "opp_b2b": state.b2b(r.opponent),
             "rest": float(np.clip((state.day - g.date.max()).days, 1, 14)) if len(g) else 7.,
             "starts7": float(g.date.ge(state.day - pd.Timedelta(days=7)).sum()), "short_rate": (g.toi_seconds.lt(3000).sum() + 1) / (len(g) + 20)}
        for n in (5, 10, 20):
            x[f"own_allowed_{n}"], x[f"opp_shots_{n}"] = _recent(own, n), _recent(opp, n)
        rows.append(x)
    return pd.DataFrame(rows)


def goalie_board(state, board, config, date):
    c, b = config["goalie"], board.reset_index(drop=True)
    b = b.assign(goalie_id=b.goalie_id.astype(str))
    if b.duplicated(["date", "game", "goalie_id", "line"]).any() or not b.date.eq(date).all() or b.line.mod(1).ne(.5).any() or not b.goalie_id.str.fullmatch(r"\d+").all():
        raise ValueError("Invalid locked goalie board")
    x = goalie_features(state, b)[c["columns"]].to_numpy(float)
    x = np.where(np.isnan(x), c["median"], x)
    mean = np.exp(c["intercept"] + ((x - np.array(c["center"])) / np.array(c["scale"])) @ np.array(c["coef"]))
    grid, rows = np.array(c["ratio_quantiles"]), []
    for i, r in b.iterrows():
        p = float(1 - np.interp(r.line / mean[i], grid, np.linspace(0, 1, len(grid))))
        sides = [(s, price_fields(q, int(r[o]), .04)) for s, q, o in (("Over", p, "over_odds"), ("Under", 1 - p, "under_odds"))]
        side, fields = max(sides, key=lambda v: v[1]["expected_roi"])
        rows.append(dict(date=date, game=r.game, goalie_id=r.goalie_id, goalie_name=r.goalie_name, team=r.team, line=r.line, model=GOALIE_MODEL,
                         over_probability=p, expected_saves=float(mean[i]), selection=side, **fields))
    return pd.DataFrame(rows)
