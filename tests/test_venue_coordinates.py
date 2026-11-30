import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from recover_venue_coordinates import haversine,derive,city_matches

def test_distance_and_city_check():
    assert haversine(0,0,0,0)==0
    assert haversine(0,0,0,1)==pytest.approx(111.195,rel=1e-4)
    assert haversine(0,179,0,-179)==pytest.approx(222.39,rel=1e-4)
    assert city_matches("St. Paul","Arena in Saint Paul, Minnesota")
    assert not city_matches("Raleigh","Arena in Nashville")

def test_same_venue_rename_and_dst():
    s=pd.DataFrame(dict(game_id=[1,2,3],season=["a"]*3,venue=["Old","New","Road"],home=["A"]*3,away=["B"]*3,start_utc=["2025-11-01T20:00Z","2025-11-03T20:00Z","2025-11-05T20:00Z"],venue_offset=["-04:00","-05:00","-08:00"]))
    a=pd.DataFrame(dict(venue=["Old","New","Road"],physical=["East","East","West"],landing_city=["NY","NY","LA"],landing_timezone=["America/New_York","America/New_York","America/Los_Angeles"]))
    r=pd.DataFrame(dict(physical=["East","West"],latitude=[40.75,34.05],longitude=[-73.99,-118.24],status=["SOURCE_MATCHED_CANDIDATE"]*2))
    d,x=derive(s,a,r)
    assert d.offset_verified.all()
    y=x[x.team.eq("A")].set_index("game_id")
    assert pd.isna(y.loc[1,"distance_proxy_km"])
    assert y.loc[2,"distance_proxy_km"]==0 and y.loc[2,"timezone_delta_hours"]==0
    assert y.loc[3,"timezone_delta_hours"]==-3
    assert y.loc[3,"distance_proxy_km"]>3900
    r.loc[1,"status"]="UNRESOLVED"
    _,x=derive(s,a,r)
    assert x.loc[x.game_id.eq(3),"distance_proxy_km"].isna().all()
