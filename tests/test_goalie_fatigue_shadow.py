import pandas as pd
import pytest
from wshlx_nhl.goalie_fatigue_shadow import load_features

def test_strict_date_lag_and_relief():
    starts=pd.DataFrame(dict(date=["2026-11-10","2026-11-12"],goalie_id=["1","1"],team=["A","A"],opponent=["B","B"],toi_seconds=[3600,3600],shots_against=[30,99]))
    relief=pd.DataFrame(dict(date=["2026-11-11"],goalie_id=["1"],toi_seconds=[600],shots_against=[5]))
    appearances=pd.concat([starts,relief],ignore_index=True)
    teams=pd.DataFrame(dict(date=["2026-11-10","2026-11-11","2026-11-12","2026-11-11"],team=["A","A","A","B"]))
    s=load_features(starts,appearances,teams)
    assert pd.isna(s.iloc[0].appearance_rest)
    assert s.iloc[0].shots_7d==0
    assert s.iloc[1].appearance_rest==1
    assert s.iloc[1].minutes_2d==70
    assert s.iloc[1].shots_2d==35
    assert s.iloc[1].appearances_2d==2
    assert s.iloc[1].team_rest==1
    assert s.iloc[1].team_games_3d==2
    assert s.iloc[1].opponent_games_3d==1
    appearances.loc[appearances.date.eq("2026-11-12"),"shots_against"]=1000
    pd.testing.assert_frame_equal(s,load_features(starts,appearances,teams))
    prior=load_features(starts,starts,teams)
    assert prior.iloc[1].appearance_rest==2 and prior.iloc[1].shots_2d==30
