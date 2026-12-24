import json
from pathlib import Path
import numpy as np, pandas as pd, pytest
from wshlx_nhl.playable_v2 import LEDGER, build, coverage, grade, ledger_rows, text

ROOT = Path(__file__).parents[1]
CFG = json.loads((ROOT / "config/playable_card_v2.json").read_text())
D = "2026-12-26"


def team(**k):
    b = dict(date=D, game="A@B", market="moneyline_master_paper", model="master_u1", selection="Alpha", team="A", line=np.nan, probability=.55, odds_american=110, edge=.0738, expected_roi=.155, qualifies=True)
    return {**b, **k}


def boards():
    t = pd.DataFrame([team(), team(model="best_moneyline_of_day"), team(selection="Beta", team="B", qualifies=False),
                      team(market="spread_master_paper", selection="Beta", team="B", line=-1.5, probability=.45, odds_american=160, edge=.0654, expected_roi=.17)])
    g = pd.DataFrame([dict(date=D, game="A@B", goalie_id="7", goalie_name="Joe Net", team="B", line=24.5, model="goalie_master_m1", selection="Under", probability=.6, odds_american=-110, edge=.0762, expected_roi=.1455, qualifies=True)])
    old = pd.DataFrame([dict(game="A@B", market="moneyline", selection="Beta"), dict(game="A@B", market="goalie_saves", selection="Joe Net Under"), dict(game="A@B", market="anytime_goal", selection="X")])
    return t, g, old


def test_card_labels_order_and_old_card_comparison():
    c = build(*boards(), CFG, D)
    assert coverage(c) == {"moneyline": 1, "spread": 1, "total": 0, "goalie_saves": 1}
    assert c.prop[0] == "spread" and c.label.tolist() == ["WATCH", "DONT_BET_YET", "DONT_BET_YET"]
    assert c.set_index("prop").old_card.to_dict() == {"spread": "not on old card", "moneyline": "opposite pick", "goalie_saves": "same pick"}
    assert "Beta -1.5 (+160)" in text(c, D) and "proven" in text(c, D)


def test_empty_card_and_bad_picks():
    t, g, old = boards()
    e = build(t.assign(qualifies=False), g.assign(qualifies=False), old, CFG, D)
    assert e.empty and "- none" in text(e, D) and ledger_rows(e.assign(result="", profit_units=0.), D, "PLAYABLE_V2", 1, CFG["labels"]).wins.sum() == 0
    with pytest.raises(ValueError):
        build(t.assign(qualifies=True), g, old, CFG, D)  # both sides of one game
    with pytest.raises(ValueError):
        build(t.assign(edge=.01), g, old, CFG, D)


def test_grade_after_csv_round_trip(tmp_path):
    t, g, old = boards(); build(t, g, old, CFG, D).to_csv(tmp_path / "c.csv", index=False)
    c = pd.read_csv(tmp_path / "c.csv", dtype={"goalie_id": str})
    d = grade(c, t.assign(result=["WIN", "WIN", "LOSS", "LOSS"]), g.assign(result="VOID"))
    r = ledger_rows(d, D, "PLAYABLE_V2", 1, CFG["labels"]).set_index("prop")
    assert r.profit_units.to_dict() == {"moneyline": pytest.approx(1.1), "spread": -1., "total": 0., "goalie_saves": 0.} and r.voids["goalie_saves"] == 1
    with pytest.raises(ValueError):
        grade(c, t.iloc[1:3].assign(result="WIN"), g.assign(result="WIN"))


def test_new_record_starts_empty():
    x = pd.read_csv(ROOT / "data/results/playable_v2_ledger.csv")
    assert list(x.columns) == LEDGER and (x.empty or x.date.min() >= CFG["effective_date"])
