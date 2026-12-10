import numpy as np
import pandas as pd
import pytest
from wshlx_nhl.goalie_pace_challenger import pace_features
from wshlx_nhl.atg_low_history_challenger import prior_season_gp

def test_pace_strictly_prior_and_schedule():
    h=pd.DataFrame(dict(date=["2026-01-01","2026-01-01","2026-01-03","2026-01-03","2026-01-05","2026-01-05"],game_id=[1,1,2,2,3,3],team=["A","B"]*3,shots_for=[30,20,40,25,999,999],shots_against=[20,30,25,40,999,999]))
    b=pd.DataFrame(dict(date=["2026-01-05"],team=["A"],opponent=["B"],is_home=[1]))
    x=pace_features(h,b)
    pd.testing.assert_frame_equal(x,pace_features(h.iloc[:4],b))
    assert x.attack_sf5.iloc[0]==35 and x.defense_sa20.iloc[0]==35
    assert x.attack_rest.iloc[0]==2 and x.attack_games7.iloc[0]==2

def test_pace_reject_duplicate_and_invalid_target():
    h=pd.DataFrame(dict(date=["2026-01-01"]*2,game_id=[1,1],team=["A","A"],shots_for=[1,2],shots_against=[2,1]))
    b=pd.DataFrame(dict(date=["2026-01-02"],team=["A"],opponent=["B"],is_home=[0]))
    with pytest.raises(ValueError):pace_features(h,b)

def test_previous_season_gp_is_not_current_season():
    h=pd.DataFrame(dict(game_id=[1,2,3,4],player_id=[5,5,5,6],season=["20242025","20242025","20252026","20252026"]))
    f=prior_season_gp(h,h)
    assert f.previous_season_gp.tolist()==[0,0,2,0]

def test_prospective_paired_controls():
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
    from dec08_prospective import matched_goalie_controls,matched_atg_controls
    from wshlx_nhl.daily_shadow import price_fields
    k=dict(date="2026-12-09",game="A@B",goalie_id="1",team="A",line=24.5)
    new=pd.DataFrame([{**k,"model":n} for n in ["team_pace","team_pace_schedule"]])
    existing=pd.DataFrame([{**k,"model":n} for n in ["v0_1","v0_2","v0_3"]])
    workload=pd.DataFrame([{**k,"model":n} for n in ["poisson_empirical","short_mixture_empirical"]])
    control,common=matched_goalie_controls(new,existing,workload)
    assert len(control)==5 and len(common)==1
    with pytest.raises(ValueError):matched_goalie_controls(new,existing,workload.iloc[:1])
    row=dict(date="2026-12-09",game="A@B",player_id=2,player_name="Player",team="A",model_basis="limited_history_fallback",odds_american=500)
    a=pd.DataFrame([{**row,"model":"low_history_logistic",**price_fields(.2,500,.05)}])
    source=row.copy()
    for m,p in [("official_probability",.25),("shot_probability",.15),("boosting_calibrated",.12)]:
        source[m]=p;source[m+"_qualifies"]=price_fields(p,500,.05)["qualifies"]
    z=matched_atg_controls(a,pd.DataFrame([source]))
    assert len(z)==3 and z.qualifies.sum()==1
    assert matched_atg_controls(a.iloc[:0],pd.DataFrame([source])).empty
    source["official_probability_qualifies"]=False
    with pytest.raises(ValueError):matched_atg_controls(a,pd.DataFrame([source]))

def test_atg_board_reconstructs_home_from_frozen_identity(monkeypatch):
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
    import dec08_prospective as d
    b=pd.DataFrame(dict(date=["2026-12-10"]*2,game=["A@B"]*2,player_id=[1,2],player_name=["A player","B player"],team=["A","B"],model_basis=["limited_history_fallback"]*2,odds_american=[500,500]))
    def fake(bundle,x):
        assert x.is_home.tolist()==[0,1]
        return np.array([.2,.3])
    monkeypatch.setattr(d.low,"predict",fake)
    assert d.atg_board(None,b,"2026-12-10").probability.tolist()==[.2,.3]
    with pytest.raises(ValueError):d.atg_board(None,b.assign(team=["A","C"]),"2026-12-10")
    with pytest.raises(ValueError):d.atg_board(None,b.assign(is_home=[1,0]),"2026-12-10")
