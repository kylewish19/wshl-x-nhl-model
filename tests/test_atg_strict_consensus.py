import pandas as pd
import pytest
from wshlx_nhl.atg_pregame import price_comparison
from wshlx_nhl.atg_strict_consensus import strict_board,grade_strict

def sample():
    d=pd.DataFrame(dict(date=["2026-11-29"]*3,game=["A@B"]*3,player_id=[1,2,3],
        player_name=["A","B","C"],team=["A"]*3,model_basis=["anchor"]*3,
        official_probability=[.4,.4,.4],shot_probability=[.38,.29,.38],boosting_calibrated=[.36,.36,.36]))
    return price_comparison(d,d[["date","game","player_id"]].assign(odds_american=250))

def test_strict():
    p=sample();b=strict_board(p)
    assert b.qualifies.tolist()==[True,False,True]
    assert b.probability.tolist()==[.36,.29,.36]
    g=p.assign(result=["WIN","LOSS","VOID"],target=[1,0,float("nan")],goals=[1,0,float("nan")])
    d,s=grade_strict(b,g)
    assert s.iloc[0].paper_wins==1 and s.iloc[0].paper_voids==1
    assert s.iloc[0].paper_profit_units==2.5
    assert s.iloc[0].candidate_count==3

def test_bad_lock():
    p=sample();b=strict_board(p);b.loc[0,"qualifies"]=False
    g=p.assign(result="LOSS",target=0,goals=0)
    with pytest.raises(ValueError):grade_strict(b,g)
    p.loc[1,"shot_probability_qualifies"]=True
    with pytest.raises(ValueError):strict_board(p)

def test_zero_qualifiers():
    p=sample();p["boosting_calibrated"]=.1
    p=price_comparison(p.drop(columns="odds_american"),p[["date","game","player_id","odds_american"]])
    b=strict_board(p)
    _,s=grade_strict(b,p.assign(result="LOSS",target=0,goals=0))
    assert s.iloc[0].paper_count==0 and s.iloc[0].paper_profit_units==0

def test_fallback_guard_is_separate():
    p=sample()
    p["model_basis"]=["limited_history_fallback_reconstruction","transition_ml_anchor","limited_history_fallback_reconstruction"]
    p.loc[2,"shot_probability"]=.29
    p=price_comparison(p.drop(columns="odds_american"),p[["date","game","player_id","odds_american"]])
    b=strict_board(p)
    assert b.qualifies.tolist()==[True,False,False]
    assert b.fallback_guard_qualifies.tolist()==[True,True,False]
    _,s=grade_strict(b,p.assign(result=["WIN","LOSS","LOSS"],target=[1,0,0],goals=[1,0,0]))
    assert s.iloc[1].paper_count==2 and s.iloc[1].paper_profit_units==1.5
