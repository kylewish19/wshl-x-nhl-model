"""Goalie game-report source recovery; research-only, no PuckAPI.
Require exact archive coverage and reconciliation before using appearances.
"""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from build_goalie_features import session,toi_seconds
from run_daily_core import HASHES,find,digest

URL="https://api.nhle.com/stats/rest/en/goalie/summary"
SEASONS=["20212022","20222023","20232024","20242025","20252026","20262027"]

def fetch_season(season):
    params=dict(isAggregate="false",isGame="true",cayenneExp=f"gameTypeId=2 and seasonId={season}",sort=json.dumps([{"property":"gameId","direction":"ASC"},{"property":"playerId","direction":"ASC"}]),start=0,limit=500)
    if season=="20262027":params["cayenneExp"]+=" and gameDate<='2026-11-24'"
    rows=[];total=None
    with session() as s:
        while True:
            response=s.get(URL,params=params,timeout=45);response.raise_for_status();p=response.json()
            n=int(p["total"])
            if total is None:total=n
            if n!=total:raise ValueError("Changing source total")
            batch=p["data"]
            if not batch and len(rows)<total:raise ValueError("Truncated page")
            rows.extend(batch)
            if len(rows)>=total:break
            params["start"]=len(rows)
    if len(rows)!=total:raise ValueError("Incorrect page count")
    print("SOURCE",season,total,"FIELDS",sorted(rows[0]),flush=True)
    d=pd.DataFrame(rows)
    req={"gameId","gameDate","playerId","teamAbbrev","gamesStarted","timeOnIce","shotsAgainst","saves"}
    if not req<=set(d):raise ValueError("Missing fields "+str(req-set(d)))
    d=d.rename(columns={"gameId":"game_id","gameDate":"source_date","playerId":"goalie_id","teamAbbrev":"team","gamesStarted":"starter_flag","timeOnIce":"toi_seconds","shotsAgainst":"shots_against"})
    d["toi_seconds"]=d.toi_seconds.map(toi_seconds)
    d=d[d.toi_seconds.gt(0)].copy()
    d["season"]=season
    d["goalie_id"]=d.goalie_id.astype(str)
    d["starter_flag"]=d.starter_flag.astype(int)
    if not d.starter_flag.isin([0,1]).all() or d.duplicated(["game_id","goalie_id"]).any() or not d.goalie_id.str.isdigit().all() or not (d.saves.ge(0)&d.saves.le(d.shots_against)).all():raise ValueError("Invalid appearance rows")
    return d[["season","game_id","goalie_id","team","starter_flag","toi_seconds","shots_against","saves","source_date"]]

def reconcile(g,t,a):
    k=["season","game_id","team"]
    for d in (g,t,a):d["season"]=d.season.astype(str)
    g["goalie_id"]=g.goalie_id.astype(str)
    if set(a.game_id)!=set(t.game_id):raise ValueError("Game coverage mismatch")
    if a.duplicated(["game_id","goalie_id"]).any():raise ValueError("Duplicate appearance")
    dates=t[k+["date"]]
    a=a.merge(dates,on=k,how="left",validate="many_to_one")
    if a.date.isna().any() or not pd.to_datetime(a.source_date).eq(pd.to_datetime(a.date)).all():raise ValueError("Unresolved team/game/date")
    check=a[a.starter_flag.eq(1)].merge(g[k+["goalie_id","toi_seconds","shots_against","saves"]],on=k+["goalie_id"],how="outer",indicator=True,suffixes=("_source","_archive"),validate="one_to_one")
    if not check._merge.eq("both").all():raise ValueError("Starter identity mismatch")
    diff=[]
    for col in ["toi_seconds","shots_against","saves"]:
        x=check[~np.isclose(check[col+"_source"],check[col+"_archive"],rtol=0,atol=0)]
        if len(x):diff.append(dict(field=col,count=len(x)))
    totals=a.groupby(k,as_index=False).shots_against.sum().merge(t[k+["shots_against"]],on=k,validate="one_to_one",suffixes=("_source","_archive"))
    bad=int(totals.shots_against_source.ne(totals.shots_against_archive).sum())
    if diff or bad:raise ValueError("Stats discrepancy: "+str((diff,bad)))
    return a

def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    gp=find(a.archive,"2026-11-24_goalie_features.parquet");tp=find(a.archive,"2026-11-24_team_games.parquet")
    assert digest(gp)==HASHES["goalie"] and digest(tp)==HASHES["team"]
    g=pd.read_parquet(gp);t=pd.read_parquet(tp);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    for d in (g,t):d["season"]=d.season.astype(str)
    result=[];counts=[]
    # Current cohort first, cross-check prior audit before committing to other seasons.
    for season in [SEASONS[-1],*SEASONS[:-1]]:
        x=reconcile(g[g.season.eq(season)].copy(),t[t.season.eq(season)].copy(),fetch_season(season))
        counts.append(dict(season=season,games=int(x.game_id.nunique()),appearances=len(x),starts=int(x.starter_flag.sum()),relief=int(x.starter_flag.eq(0).sum())))
        print("RECONCILED",counts[-1],flush=True)
        result.append(x)
    d=pd.concat(result,ignore_index=True)
    d.to_parquet(out/"appearances.parquet",index=False)
    pd.DataFrame(counts).to_csv(out/"coverage.csv",index=False)
    meta=dict(status="SOURCE_RECONCILED_RESEARCH_ONLY",games=int(d.game_id.nunique()),appearances=len(d),starts=int(d.starter_flag.sum()),relief=int(d.starter_flag.eq(0).sum()),sha256=digest(out/"appearances.parquet"),notes=["Same NHL provider separate game-report endpoint. Exact starter identities and stats, team shot sums and game coverage required. No official model changes."])
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== APPEARANCE COVERAGE ===");print(json.dumps(meta));print(pd.DataFrame(counts).to_csv(index=False));print("=== END APPEARANCE COVERAGE ===")
if __name__=="__main__":main()
