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
