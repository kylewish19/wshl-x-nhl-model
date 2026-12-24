"""PLAYER_SHOTS_S1. One fixed-weight model for skater shots on goal. SHADOW_ONLY paper research.

Every input uses dates strictly before the target. Weights: config/dec24_shots_master.json.
Assumes the player dresses; a scratched player is a void. Do not retune on graded dates.
"""
import numpy as np
import pandas as pd
from scipy.stats import nbinom
from .goalie_ratings_challenger import ShotRatings

MODEL = "player_shots_s1"


def _decayed(player, x, half_life, prior, weight):
    d = .5 ** (1 / half_life)
    mean = x.groupby(player).transform(lambda v: v.shift().ewm(halflife=half_life).mean()).fillna(0)
    n = x.groupby(player).cumcount()
    eff = (1 - d ** n) / (1 - d)
    return (mean * eff + weight * prior) / (eff + weight)


def features(skaters, teams, date, players):
    """players: player_id, team, opponent, is_home for one slate (unique player_id)."""
    day = pd.Timestamp(date)
    s, t, p = skaters.copy(), teams.copy(), players.reset_index(drop=True)
    for d in (s, t):
        d["date"] = pd.to_datetime(d.date)
        if d.empty or d.date.ge(day).any():
            raise ValueError("History must be strictly prior")
    if s.duplicated(["game_id", "player_id"]).any() or p.empty or p.player_id.duplicated().any():
        raise ValueError("Duplicate skater rows")
    level = s[s.date.ge(day - pd.Timedelta(days=30))]
    s = s[s.player_id.isin(p.player_id)].sort_values(["player_id", "date", "game_id"])
    if set(p.player_id) - set(s.player_id):
        raise ValueError("Player without history")
    new = p[["player_id", "team", "opponent", "is_home"]].assign(date=day, game_id=-1, shots=0, toi_seconds=0, pp_goals=0,
                                                                 position=p.player_id.map(s.groupby("player_id").position.last()))
    z = pd.concat([s, new], ignore_index=True).sort_values(["player_id", "date", "game_id"], kind="stable").reset_index(drop=True)
    # League level: daily totals over the 30 days before the slate, excluding each row's own date.
    daily = skaters.assign(date=pd.to_datetime(skaters.date)).groupby("date").shots.agg(["sum", "size"])
    daily.loc[day] = [0, 0]
    roll = daily.sort_index().shift().rolling("30D").sum()
    if level.empty:
        raise ValueError("No recent league history")
    g, D = z.player_id, z.position.eq("D")
    F = pd.DataFrame(index=z.index)
    F["league"] = np.log(z.date.map((roll["sum"] / roll["size"]).ffill()).fillna(1.7))
    prior, ice = np.where(D, .8, 1.09) * np.exp(F.league), np.where(D, 1180., 960.)
    for h in (5, 15, 40):
        F[f"sog{h}"] = np.log(_decayed(g, z.shots.astype(float), h, prior, 4))
    toi = z.toi_seconds.astype(float)
    t5, t15, t40 = (_decayed(g, toi, h, ice, 3) for h in (5, 15, 40))
    F["rate_toi5"], F["rate_toi15"] = np.log(np.exp(F.sog40) / t40 * t5), np.log(np.exp(F.sog40) / t40 * t15)
    F["toi_trend"], F["toi15"] = np.log(t5 / t15), np.log(t15)
    F["ppg"] = _decayed(g, z.pp_goals.astype(float), 40, .05, 10)
    F["D"], F["home"] = D.astype(float), z.is_home.astype(float)
    F["exp"] = np.log1p(g.groupby(g).cumcount().clip(upper=200))
    F["off"] = (z.date - z.groupby("player_id").date.shift()).dt.days.clip(1, 10).fillna(10)
    keep = z.date.eq(day)
    z, F = z[keep], F[keep].copy()
    t = t.sort_values(["date", "game_id", "team"])
    ratings = ShotRatings(t, "shots_against").fit(day)
    x = ratings.predict(z.opponent, z.team, 1 - z.is_home)
    own = t.groupby("team")
    r20 = z.team.map(own.shots_for.apply(lambda v: v.tail(20).mean())).to_numpy(float)
    F["team_x"], F["matchup"] = np.log(x), np.log(x / r20)
    F["b2b"] = (day - z.team.map(own.date.max())).dt.days.eq(1).astype(float)
    F["player_id"], F["prior_games"] = z.player_id.to_numpy(), g[keep].index.map(z.assign(n=z.player_id.map(s.groupby("player_id").size())).n)
    return F.reset_index(drop=True)


def expected_shots(F, config):
    x = F[config["columns"]].to_numpy(float)
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite shot features")
    b = np.array(config["coef"])
    return np.exp(b[0] + ((x - np.array(config["center"])) / np.array(config["scale"])) @ b[1:])


def prob_over(mean, line, config):
    line = np.asarray(line, float)
    if (line % 1 != .5).any():
        raise ValueError("Half-shot lines only")
    k = config["dispersion"]
    return nbinom.sf(np.floor(line), k, k / (k + np.asarray(mean, float)))
