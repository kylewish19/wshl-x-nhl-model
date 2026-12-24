"""GOALIE_RATINGS_R1. SHADOW_ONLY research challenger, not promoted.

Opponent-adjusted team shot ratings with home edge and arena scoring bias, exponentially decayed.
Decay and penalty were chosen on 2022-23 and 2023-24 only; do not retune on later seasons.
"""
import numpy as np
import pandas as pd

HALF_LIFE, PENALTY, SAVE_PRIOR = 120, 200, 1000
_EPOCH = pd.Timestamp("2021-01-01")


class ShotRatings:
    def __init__(self, rows, target="team_shots_against"):
        """rows: date, team, opponent, is_home and a count conceded by team (shots by default)."""
        d = rows.copy()
        d["date"] = pd.to_datetime(d.date)
        if d.duplicated(["date", "team"]).any() or d[target].isna().any():
            raise ValueError("Duplicate or missing team shots")
        d = d.sort_values(["date", "team"], kind="stable")
        teams = sorted(set(d.team) | set(d.opponent) | {"UTA"})
        self.ix = {t: i for i, t in enumerate(teams)}
        self.n, self.k = len(teams), 2 + 3 * len(teams)
        self.day = (d.date - _EPOCH).dt.days.to_numpy()
        self.y = d[target].to_numpy(float)
        self.c, self.h = self._design(d.team, d.opponent, d.is_home)

    def _design(self, team, opponent, is_home):
        team, opponent, is_home = pd.Series(list(team)), pd.Series(list(opponent)), np.asarray(is_home, int)
        f = lambda s: s.replace("ARI", "UTA").map(self.ix).to_numpy()  # franchise continuity, arenas stay separate
        arena = pd.Series(np.where(is_home == 1, team, opponent)).map(self.ix).to_numpy()
        c = np.c_[np.zeros(len(team), int), 2 + f(opponent), 2 + self.n + f(team), 2 + 2 * self.n + arena]
        return c, (1 - is_home).astype(float)

    def fit(self, target_date, half_life=HALF_LIFE, penalty=PENALTY):
        """Uses games strictly before target_date."""
        day = (pd.Timestamp(target_date) - _EPOCH).days
        end, lo = np.searchsorted(self.day, day), np.searchsorted(self.day, day - 6 * half_life)
        if end - lo < 200:
            raise ValueError("Insufficient prior history")
        c, h, y = self.c[lo:end], self.h[lo:end], self.y[lo:end]
        w = .5 ** ((day - self.day[lo:end]) / half_life)
        pen = np.r_[1e-6, 1e-3, np.full(self.k - 2, float(penalty))]
        b = np.zeros(self.k)
        b[0] = np.log(np.average(y, weights=w))
        for _ in range(25):
            mu = np.exp(b[c].sum(1) + b[1] * h)
            r, v = w * (y - mu), w * mu
            g = np.bincount(c.ravel(), np.repeat(r, 4), self.k) - pen * b
            g[1] += r @ h
            H = np.bincount((c[:, :, None] * self.k + c[:, None, :]).ravel(), np.repeat(v, 16), self.k ** 2).reshape(self.k, self.k)
            x = np.bincount(c.ravel(), np.repeat(v * h, 4), self.k)
            H[1] += x; H[:, 1] += x; H[1, 1] += v @ (h * h)
            H[np.diag_indices(self.k)] += pen
            step = np.linalg.solve(H, g)
            b = b + step
            if np.abs(step).max() < 1e-10:
                self.b = b
                return self
        raise RuntimeError("Ratings did not converge")

    def predict(self, team, opponent, is_home):
        c, h = self._design(team, opponent, is_home)
        return np.exp(self.b[c].sum(1) + self.b[1] * h)


def save_rate(saves, shots, league):
    return (saves + SAVE_PRIOR * league) / (shots + SAVE_PRIOR)


def prob_over(raw_mean, line, calibration_ratios):
    """calibration_ratios: actual saves / raw mean on the 2024-25 calibration season."""
    r = np.sort(np.asarray(calibration_ratios, float))
    if not len(r) or not np.isfinite(r).all() or line % 1 != .5:
        raise ValueError("Invalid calibration ratios or line")
    return 1 - np.searchsorted(r, line / np.asarray(raw_mean, float), side="right") / len(r)
