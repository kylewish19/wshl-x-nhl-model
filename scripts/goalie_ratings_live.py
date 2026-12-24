"""Research-only GOALIE_RATINGS_R1 forecast for locked goalie identities and original prices."""
import numpy as np
import pandas as pd
from wshlx_nhl.daily_shadow import price_fields
from wshlx_nhl.goalie_ratings_challenger import ShotRatings, prob_over, save_rate

MODEL = "goalie_ratings_r1"


def _rows(teams):
    return teams[["date", "team", "opponent", "is_home", "shots_against"]].rename(columns={"shots_against": "team_shots_against"})


def _league(starts, day):
    w = starts[(starts.date < day) & (starts.date >= day - pd.Timedelta(days=400))]
    return w.saves.sum() / w.shots_against.sum()


def _raw(ratings, starts, x, day):
    """x: team, opponent, is_home, goalie_id for one date; strictly earlier starts only."""
    prior = starts[starts.date < day].groupby("goalie_id")[["saves", "shots_against"]].sum().reindex(x.goalie_id).fillna(0)
    sv = save_rate(prior.saves.to_numpy(), prior.shots_against.to_numpy(), _league(starts, day))
    return ratings.fit(day).predict(x.team, x.opponent, x.is_home) * sv


def build(board, starts, teams, date):
    target = pd.Timestamp(date)
    starts, teams = starts.copy(), teams.copy()
    for d in (starts, teams):
        d["date"] = pd.to_datetime(d.date)
        if d.date.ge(target).any():
            raise ValueError("Future goalie history")
    starts["goalie_id"] = starts.goalie_id.astype(str)
    b = board.reset_index(drop=True).copy()
    b["goalie_id"] = b.goalie_id.astype(str)
    if b.duplicated(["date", "game", "goalie_id", "line"]).any() or not b.date.eq(date).all() or not b.goalie_id.str.fullmatch(r"\d+").all() or b.line.mod(1).ne(.5).any():
        raise ValueError("Invalid locked goalie board")
    away, home = b.game.str.split("@").str[0], b.game.str.split("@").str[1]
    if not ((b.team.eq(home) & b.opponent.eq(away)) | (b.team.eq(away) & b.opponent.eq(home))).all():
        raise ValueError("Wrong goalie opponent")
    b["is_home"] = b.team.eq(home).astype(int)
    ratings = ShotRatings(_rows(teams))
    cal = starts[starts.season.astype(str).eq("20242025")]
    if len(cal) != 2624:
        raise ValueError("Calibration season coverage")
    ratios = np.concatenate([g.saves.to_numpy() / _raw(ratings, starts, g, day) for day, g in cal.groupby("date")])
    raw = _raw(ratings, starts, b, target)
    rows = []
    for i, r in b.iterrows():
        p = float(prob_over([raw[i]], r.line, ratios)[0])
        sides = [(s, price_fields(q, int(r[o]), .04)) for s, q, o in (("Over", p, "over_odds"), ("Under", 1 - p, "under_odds"))]
        side, fields = max(sides, key=lambda x: x[1]["expected_roi"])
        rows.append(dict(date=date, game=r.game, goalie_id=r.goalie_id, goalie_name=r.goalie_name, team=r.team, line=r.line, model=MODEL,
                         over_probability=p, expected_saves=float(raw[i] * ratios.mean()), selection=side, **fields))
    return pd.DataFrame(rows)
