import io, json
from pathlib import Path
import numpy as np, pandas as pd, pytest
from wshlx_nhl.margin_consensus_shadow import pregame_margin_features
from wshlx_nhl.master_models import MARKETS, State, coverage, goalie_board, grade, team_board, team_probabilities

CFG = json.loads((Path(__file__).parents[1] / "config/dec23_master_models.json").read_text())
NAMES = {c: "Team " + c for c in "ABCDEFGH"}
DATE = "2026-03-01"


def history():
    r = np.random.default_rng(3); teams, starts = [], []
    for i in range(170):
        t = list(r.permutation(list("ABCDEFGH"))); day = pd.Timestamp("2025-10-01") + pd.Timedelta(days=i)
        for j, (h, a) in enumerate(zip(t[::2], t[1::2])):
            gid = i * 10 + j; sh = {h: r.poisson(38 if h == "A" else 27), a: r.poisson(38 if a == "A" else 27)}
            gl = {h: r.poisson(4 if h == "A" else 2.7), a: r.poisson(4 if a == "A" else 2.7)}
            if gl[h] == gl[a]: gl[h] += 1
            for me, op, home in ((h, a, 1), (a, h, 0)):
                teams.append(dict(date=day, season="20252026", game_id=gid, team=me, opponent=op, is_home=home, shots_for=sh[me], shots_against=sh[op], goals_for=gl[me], goals_against=gl[op]))
                starts.append(dict(date=day, season="20252026", game_id=gid, team=me, opponent=op, is_home=home, goalie_id=str(100 + ord(me)), saves=max(sh[op] - gl[op], 0), shots_against=sh[op], toi_seconds=3600))
    t, s = pd.DataFrame(teams), pd.DataFrame(starts)
    return t[t.date < DATE], s[s.date < DATE], t, s


def cand(game="B@A"):
    a, h = game.split("@")
    r = [("moneyline", a, None, .4, 150), ("moneyline", h, None, .6, -170), ("spread", a, 1.5, .65, -170), ("spread", h, -1.5, .35, 140), ("total", "Over", 6.5, .5, -110), ("total", "Under", 6.5, .5, -110)]
    return pd.DataFrame([dict(date=DATE, game=game, market=m, selection=s if m == "total" else NAMES[s], line=l, model_probability=p, odds_american=o, active=1) for m, s, l, p, o in r])


def goalies():
    return pd.DataFrame([dict(date=DATE, game="B@A", goalie_id=str(100 + ord(t)), goalie_name=t, team=t, opponent=o, line=25.5, over_odds=-115, under_odds=-115) for t, o in (("A", "B"), ("B", "A"))])


def run(t, s):
    st = State(s, t, DATE, CFG); f = pregame_margin_features(t, ["B@A", "D@C"], DATE)
    return st, team_probabilities(st, f, {"A": "165", "B": "166"}, CFG)


def test_strong_team_and_busy_goalie():
    t, s, *_ = history(); st, p = run(t, s)
    assert p.loc["B@A", "home_ml"] > p.loc["D@C", "home_ml"] and p.loc["B@A", "starters_known"] == 2 and p.loc["D@C", "starters_known"] == 0
    g = goalie_board(st, goalies(), CFG, DATE).set_index("team")
    assert g.expected_saves["B"] > g.expected_saves["A"] and g.over_probability.between(0, 1).all()


def test_target_day_history_is_rejected():
    t, s, ft, fs = history()
    with pytest.raises(ValueError):
        State(fs, ft, DATE, CFG)


def test_board_round_trip_and_grade():
    t, s, *_ = history(); _, p = run(t, s)
    b = team_board(pd.concat([cand("B@A"), cand("D@C")]), p, NAMES)
    pair = b[b.model.eq("master_u1")].groupby(["game", "market"]).probability.sum()
    assert np.allclose(pair, 1) and b[b.model.eq("best_moneyline_of_day")].qualifies.sum() == 1
    b = pd.read_csv(io.StringIO(b.to_csv(index=False))).fillna({"team": ""})
    fin = pd.DataFrame([dict(date=DATE, game=g, home_margin=1, total_goals=7) for g in ("B@A", "D@C")])
    d, r = grade(b, fin); x = d[d.model.eq("master_u1") & d.game.eq("B@A")].set_index(["market", "selection"]).result
    assert x[(MARKETS[1], "Team A")] == "LOSS" and x[(MARKETS[1], "Team B")] == "WIN" and x[(MARKETS[2], "Over")] == "WIN" and x[(MARKETS[0], "Team A")] == "WIN"
    assert r.settled_rows.eq(2).all() and coverage(b)["moneyline_master_paper/master_u1"]["rows"] == 4
    with pytest.raises(ValueError):
        team_board(cand().iloc[1:], p, NAMES)
