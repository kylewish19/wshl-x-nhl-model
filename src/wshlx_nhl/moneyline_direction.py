"""Paper moneyline boards. SHADOW_ONLY: never changes the official gate, cards or ledgers.

One row per game per policy, passes included. Selection never depends on results.
"""
import numpy as np
import pandas as pd
from .odds import american_to_implied

EDGE, EV = .03, .05
POLICIES = ("primary_direction", "same_direction_gate", "market_favourite_control")
STATUS = "PAPER_RESEARCH_ONLY"


def _win(o):
    return o / 100 if o > 0 else 100 / abs(o)


def board(candidates):
    c = candidates[candidates.market.eq("moneyline")]
    if c.empty or c.duplicated(["date", "game", "selection"]).any():
        raise ValueError("Missing or duplicate moneyline candidates")
    rows = []
    for (date, game), g in c.groupby(["date", "game"], sort=True):
        p, o = g.model_probability.astype(float), g.odds_american.astype(float)
        if len(g) != 2 or not np.isclose(p.sum(), 1) or not p.between(0, 1, inclusive="neither").all() or o.abs().lt(100).any():
            raise ValueError("Incomplete or invalid moneyline pair")
        q = o.map(american_to_implied)
        nv = q / q.sum()
        for policy in POLICIES:
            key = nv if policy == "market_favourite_control" else p
            tie = np.isclose(key.iloc[0], key.iloc[1])
            i = key.idxmax()
            edge, ev = p[i] - q[i], p[i] * (1 + _win(o[i])) - 1
            ok = not tie and (policy != "same_direction_gate" or (edge >= EDGE - 1e-12 and ev >= EV - 1e-12))
            rows.append(dict(date=date, game=game, policy=policy, selection=g.selection[i], probability=p[i], odds_american=int(o[i]),
                             implied=q[i], no_vig=nv[i], edge=edge, expected_roi=ev, selected=bool(ok), status=STATUS))
    return pd.DataFrame(rows)


def grade(b, winners):
    """winners: date, game, winner (same naming as selection)."""
    if b.duplicated(["date", "game", "policy"]).any() or winners.duplicated(["date", "game"]).any():
        raise ValueError("Duplicate rows")
    d = b.merge(winners[["date", "game", "winner"]], on=["date", "game"], how="left", validate="many_to_one")
    if d.winner.isna().any():
        raise ValueError("Missing final")
    won = d.selection.eq(d.winner)
    d["result"] = np.where(won, "WIN", "LOSS")
    d["profit"] = np.where(~d.selected, 0., np.where(won, d.odds_american.map(_win), -1.))
    return d
