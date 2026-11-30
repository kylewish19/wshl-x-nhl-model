import numpy as np
import pandas as pd
import pytest
from wshlx_nhl.travel_features import build

def fixture():
    return pd.DataFrame(dict(season=["a"]*5+["b"],team=["A"]*6,game_id=[1,2,3,4,5,6],date=["2025-10-01","2025-10-03","2025-10-04","2025-10-08","2025-10-09","2026-10-01"],start_utc=["2025-10-01T20:00Z","2025-10-03T20:00Z","2025-10-04T20:00Z","2025-10-08T20:00Z","2025-10-09T20:00Z","2026-10-01T20:00Z"],prior_game_id=[np.nan,1,2,3,4,np.nan],prior_start_utc=[None,"2025-10-01T20:00Z","2025-10-03T20:00Z","2025-10-04T20:00Z","2025-10-08T20:00Z",None],distance_proxy_km=[np.nan,100,200,300,400,np.nan],timezone_delta_hours=[np.nan,1,-2,0,3,np.nan]))

def test_windows_and_season_boundary():
    d=build(fixture()).set_index("game_id")
    assert not d.loc[3,"window_3d_complete"] # first game at boundary has unknown incoming leg
    assert d.loc[4,"distance_km_3d"]==300
    assert d.loc[5,"distance_km_7d"]==1000
    assert d.loc[5,"eastward_hours_7d"]==4
    assert d.loc[5,"westward_hours_7d"]==2
    assert d.loc[5,"games_7d"]==3
    assert d.loc[5,"back_to_back_travel_km"]==400
    assert pd.isna(d.loc[6,"distance_km_7d"])

def test_missing_leg_and_future_isolation():
    raw=fixture()
    d=build(raw)
    raw.loc[4,"distance_proxy_km"]=9000
    pd.testing.assert_frame_equal(d.iloc[:4],build(raw).iloc[:4])
    raw.loc[2,"distance_proxy_km"]=np.nan
    assert pd.isna(build(raw).set_index("game_id").loc[5,"distance_km_7d"])
    raw.loc[2,"prior_game_id"]=1
    with pytest.raises(ValueError,match="Broken lag identity"):build(raw)
