"""Build full matched research-only travel table from immutable geographic artifact."""
import argparse,json
from pathlib import Path
import pandas as pd
from run_daily_core import HASHES,find,digest
from wshlx_nhl.travel_features import build,summarize,KEYS,WINDOWS

def main():
    p=argparse.ArgumentParser()
    for n in ("geo","archive","out"):p.add_argument("--"+n,required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    g=pd.read_csv(find(a.geo,"team_travel_proxies.csv"),dtype={"season":str})
    tpath=find(a.archive,"2026-11-24_team_games.parquet");gpath=find(a.archive,"2026-11-24_goalie_features.parquet")
    assert digest(tpath)==HASHES["team"] and digest(gpath)==HASHES["goalie"]
    assert len(g)==13890 and g.game_id.nunique()==6945
    x=build(g)
    t=pd.read_parquet(tpath);s=pd.read_parquet(gpath)
    for d in (t,s):d["season"]=d.season.astype(str)
    cols=["incoming_leg_known","incoming_distance_km","incoming_eastward_hours","incoming_westward_hours","calendar_back_to_back","back_to_back_travel_km","hours_between_scheduled_starts"]
    for n in WINDOWS:cols.extend([f"window_{n}d_complete",f"distance_km_{n}d",f"eastward_hours_{n}d",f"westward_hours_{n}d",f"absolute_timezone_hours_{n}d",f"games_{n}d"])
    d=x[KEYS+["date","home","away","start_utc"]+cols].copy()
    # Match both game date and opponent identity. No outcomes written in feature table.
    d["opponent"]=d.home.where(d.team.eq(d.away),d.away)
    d["is_home"]=d.team.eq(d.home).astype(int)
    for name,y in [("team",t),("goalie",s)]:
        y=y[KEYS+["date","opponent","is_home"]].copy()
        y.date=pd.to_datetime(y.date).dt.strftime("%Y-%m-%d")
        z=d.merge(y,on=KEYS+["date","opponent","is_home"],how="outer",indicator=True,validate="one_to_one")
        assert len(z)==len(d) and z._merge.eq("both").all(),name
    # Each game has two team feature vectors; opposing workload available without outcome joins.
    pair=d[KEYS+cols].rename(columns={"team":"opponent",**{c:"opponent_"+c for c in cols}})
    paired=d.merge(pair,on=["season","game_id","opponent"],validate="one_to_one")
    assert len(paired)==13890
    m=summarize(x)
    paired.to_parquet(out/"team_travel_features.parquet",index=False)
    m.to_csv(out/"coverage.csv",index=False)
    meta={"status":"HISTORICAL_FEATURE_DATA_ONLY","team_games":len(d),"matched_goalie_starts":len(s),"games":d.game_id.nunique(),"source_geo_run":46335030533,"source_geo_artifact":15339886696,"feature_sha256":digest(out/"team_travel_features.parquet"),"windows_days":list(WINDOWS),"official_changed":False,"notes":["Leg assigned to destination scheduled start, including incoming leg; 72/168/336-hour windows, not actual travel itineraries. Boundary-inclusive; complete flag requires season history at/before boundary and all included legs known. No travel from offseason or omitted games inferred.","Positive time-zone shift is eastward clock shift, negative westward; not measured flight direction. Games count prior scheduled games only.","Exact team and starter archive identities reconciled. No outcomes in feature file; no model fitting or predictive validation."]}
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== COVERAGE ===");print(m.to_csv(index=False));print("=== END COVERAGE ===")
    print("=== MANIFEST ===");print(json.dumps(meta));print("=== END MANIFEST ===")
if __name__=="__main__":main()
