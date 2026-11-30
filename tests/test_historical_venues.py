import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from audit_historical_venues import offset_minutes,transitions

def test_offset_parsing():
    assert offset_minutes("-05:00")==-300
    assert offset_minutes("+05:30")==330
    assert offset_minutes("+00:00")==0
    assert offset_minutes(None) is None
    assert offset_minutes("bad") is None
    assert offset_minutes("+15:00") is None

def test_transition_is_lagged_and_resets_at_season_boundary():
    d=pd.DataFrame(dict(game_id=[1,2,3,4],season=["a","a","a","b"],date=["2025-10-01","2025-10-02","2025-10-03","2026-10-01"],home=["A","B","A","A"],away=["B","A","B","B"],venue=["Arena1","Arena2","Arena2","Arena1"],city=["X","Y","Y","X"],venue_offset=["-05:00","-07:00","-06:00","-05:00"]))
    d["start_utc"]=pd.to_datetime(["2025-10-02T00:00Z","2025-10-03T02:00Z","2025-10-04T01:00Z","2026-10-02T00:00Z"],utc=True)
    t=transitions(d);a=t[t.team.eq("A")].set_index("game_id")
    assert pd.isna(a.loc[1,"prior_game_id"]) and pd.isna(a.loc[4,"prior_game_id"])
    assert a.loc[2,"prior_game_id"]==1 and a.loc[2,"hours_between_scheduled_starts"]==26
    assert a.loc[2,"venue_change_offset_delta"]==-120
    assert pd.isna(a.loc[3,"venue_change_offset_delta"])
    assert a.loc[3,"offset_delta_minutes"]==60
