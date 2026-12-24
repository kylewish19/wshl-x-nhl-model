import numpy as np, pandas as pd, pytest
from wshlx_nhl.moneyline_direction import board, grade
from wshlx_nhl.goalie_ratings_challenger import ShotRatings, prob_over


def cand(p=.36, dog=315, fav=-410):
    return pd.DataFrame([dict(date="2026-12-26", game="AAA@BBB", market="moneyline", selection="A", model_probability=p, odds_american=dog),
                         dict(date="2026-12-26", game="AAA@BBB", market="moneyline", selection="B", model_probability=1 - p, odds_american=fav)])


def test_never_switches_to_lower_probability_side():
    b = board(cand()).set_index("policy")
    assert b.selection.eq("B").all()  # original gate would take A here
    assert b.loc["primary_direction", "selected"] and not b.loc["same_direction_gate", "selected"]


def test_gate_market_control_and_grade():
    b = board(cand(.55, 120, -140))
    x = b.set_index("policy")
    assert x.loc["same_direction_gate", "selected"] and x.loc["market_favourite_control", "selection"] == "B"
    g = grade(b, pd.DataFrame([dict(date="2026-12-26", game="AAA@BBB", winner="A")])).set_index("policy")
    assert g.loc["primary_direction", "profit"] == pytest.approx(1.2) and g.loc["market_favourite_control", "profit"] == -1


def test_pickem_and_bad_pairs():
    b = board(cand(.52, -110, -110)).set_index("policy")
    assert not b.loc["market_favourite_control", "selected"]
    for bad in (cand().iloc[:1], cand().assign(model_probability=.6), pd.concat([cand(), cand()])):
        with pytest.raises(ValueError):
            board(bad)
    with pytest.raises(ValueError):
        grade(board(cand()), pd.DataFrame(columns=["date", "game", "winner"]))


def season():
    r = np.random.default_rng(1); T = list("ABCDEFGH"); rows = []
    for i in range(200):
        t = list(r.permutation(T)); day = pd.Timestamp("2025-10-01") + pd.Timedelta(days=i)
        for h, a in zip(t[::2], t[1::2]):
            rows.append(dict(date=day, team=h, opponent=a, is_home=1, team_shots_against=r.poisson(36 if a == "A" else 26)))
            rows.append(dict(date=day, team=a, opponent=h, is_home=0, team_shots_against=r.poisson(36 if h == "A" else 28)))
    return pd.DataFrame(rows)


def test_ratings_learn_and_do_not_leak():
    d = season(); cut = "2026-03-01"
    m = ShotRatings(d).fit(cut)
    p = m.predict(["B", "B"], ["A", "C"], [1, 1])
    assert p[0] > p[1] + 3
    z = d.copy(); z.loc[z.date >= cut, "team_shots_against"] = 99
    assert np.allclose(p, ShotRatings(z).fit(cut).predict(["B", "B"], ["A", "C"], [1, 1]), atol=1e-12)


def test_prob_over_monotone():
    r = np.linspace(.5, 1.5, 101)
    assert prob_over([25.], 20.5, r)[0] > prob_over([25.], 27.5, r)[0]
    with pytest.raises(ValueError):
        prob_over([25.], 20., r)
