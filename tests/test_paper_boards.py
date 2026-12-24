import io, json
from pathlib import Path
import numpy as np, pandas as pd, pytest
from wshlx_nhl.paper_boards import build, coverage, grade, recalibrate, MARKETS

NAMES = {"AAA": "Alpha", "BBB": "Beta"}
CAL = json.loads((Path(__file__).parents[1] / "config/dec23_recalibration.json").read_text())["calibrators"]


def cand():
    r = [("moneyline", "Alpha", None, .36, 315), ("moneyline", "Beta", None, .64, -410), ("spread", "Alpha", 1.5, .70, -120), ("spread", "Beta", -1.5, .30, 100),
         ("total", "Over", 6.5, .42, -105), ("total", "Under", 6.5, .58, -115)]
    return pd.DataFrame([dict(date="2026-12-26", game="AAA@BBB", market=m, selection=s, line=l, model_probability=p, odds_american=o, active=1) for m, s, l, p, o in r])


def test_known_biases_shrink_and_pairs_stay_complementary():
    b = build(cand(), CAL, NAMES)
    s = b[b.market.eq(MARKETS[1])].set_index("line").probability
    t = b[b.market.eq(MARKETS[2])].set_index("selection").probability
    assert s[1.5] < .70 and t["Over"] > .42
    assert s.sum() == pytest.approx(1) and t.sum() == pytest.approx(1)
    assert recalibrate(.4, [0, 1]) == pytest.approx(.4)


def test_round_trip_and_grading():
    b = build(cand(), CAL, NAMES)
    b = pd.read_csv(io.StringIO(b.to_csv(index=False)))
    assert coverage(b)[MARKETS[0]]["qualified"] == {"market_favourite_control": 1, "primary_direction": 1, "same_direction_gate": 0}
    d, r = grade(b, pd.DataFrame([dict(date="2026-12-26", game="AAA@BBB", home_margin=1, total_goals=7)]))
    x = d.set_index(["market", "selection", "model"]).result
    assert x[(MARKETS[1], "Alpha", "official_recalibrated")] == "WIN" and x[(MARKETS[1], "Beta", "official_recalibrated")] == "LOSS"
    assert x[(MARKETS[2], "Over", "official_recalibrated")] == "WIN" and x[(MARKETS[0], "Beta", "primary_direction")] == "WIN"
    assert r.settled_rows.eq(1).all() and len(r) == 5


def test_incomplete_boards_fail_closed():
    for i in (1, 3, 5):
        with pytest.raises(ValueError):
            build(cand().drop(index=i), CAL, NAMES)
    with pytest.raises(ValueError):
        grade(build(cand(), CAL, NAMES), pd.DataFrame(columns=["date", "game", "home_margin", "total_goals"]))
