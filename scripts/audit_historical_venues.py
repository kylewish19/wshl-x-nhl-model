"""Read-only venue schedule recovery. No fitting, odds or outcome-based features."""
import argparse,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from build_goalie_features import BASE,get_json,localized
from run_daily_core import HASHES,find,digest

def require(ok,msg):
    if not ok:raise ValueError(msg)

def normalize(g):
    return dict(game_id=int(g["id"]),season=str(g["season"]),date=str(g["gameDate"]),
        home=g["homeTeam"]["abbrev"],away=g["awayTeam"]["abbrev"],
        venue=localized(g.get("venue")),city=localized(g.get("venueLocation")),
        start_utc=g.get("startTimeUTC"),venue_offset=g.get("venueUTCOffset"),
        neutral_site=g.get("neutralSite"),game_state=g.get("gameState"))

def recover(t):
    t=t.copy();t["season"]=t.season.astype(str);t["date"]=pd.to_datetime(t.date).dt.strftime("%Y-%m-%d")
    home=t[t.is_home.eq(1)].copy()
    require(len(t)==2*len(home) and not home.game_id.duplicated().any(),"Invalid archive schedule")
    expected={int(x.game_id):(x.season,x.date,x.team,x.opponent) for x in home.itertuples()}
    tasks=list(t[["season","team"]].drop_duplicates().itertuples(index=False,name=None))
    def fetch(task):
        season,team=task
        data=get_json(f"{BASE}/club-schedule-season/{team}/{season}",timeout=40)
        return task,[normalize(g) for g in data["games"] if int(g["id"]) in expected]
    seen={};sources={}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for (season,team),games in pool.map(fetch,tasks):
            for row in games:
                gid=row["game_id"]
                require((row["season"],row["date"],row["home"],row["away"])==expected[gid],"Schedule identity mismatch")
                require(team in (row["home"],row["away"]) and season==row["season"],"Wrong schedule source")
                require(row["game_state"] in ("OFF","FINAL"),"Nonfinal game")
                if gid in seen:require(row==seen[gid],"Conflicting schedule copies "+str(gid))
                seen[gid]=row
                sources.setdefault(gid,set()).add(team)
    require(set(seen)==set(expected),"Missing archive games")
    require(all(len(s)==2 for s in sources.values()),"Missing two-sided schedule confirmation")
    d=pd.DataFrame(seen.values()).sort_values(["date","game_id"])
    d["start_utc"]=pd.to_datetime(d.start_utc,utc=True,errors="coerce")
    require(d.start_utc.notna().all(),"Missing scheduled start timestamp")
    return d,len(tasks)

def offset_minutes(s):
    if not isinstance(s,str):return None
    import re
    m=re.fullmatch(r"([+-])(\d{2}):(\d{2})",s)
    if not m:return None
    h,n=int(m[2]),int(m[3])
    if h>14 or n>59:return None
    return (1 if m[1]=="+" else -1)*(60*h+n)

def transitions(d):
    g=d.copy()
    g["offset_minutes"]=g.venue_offset.map(offset_minutes)
    h=g.assign(team=g.home);a=g.assign(team=g.away)
    x=pd.concat([h,a],ignore_index=True).sort_values(["season","team","start_utc","game_id"])
    grp=x.groupby(["season","team"],sort=False)
    for c in ("game_id","start_utc","venue","city","offset_minutes","date"):
        x["prior_"+c]=grp[c].shift()
    x["hours_between_scheduled_starts"]=(x.start_utc-x.prior_start_utc).dt.total_seconds()/3600
    require(x.hours_between_scheduled_starts.dropna().gt(0).all(),"Nonchronological team schedule")
    x["calendar_gap"]=(pd.to_datetime(x.date)-pd.to_datetime(x.prior_date)).dt.days
    x["venue_changed"]=x.venue.ne(x.prior_venue).where(x.prior_game_id.notna()&x.venue.ne("")&x.prior_venue.ne(""))
    x["offset_delta_minutes"]=x.offset_minutes-x.prior_offset_minutes
    # Offset changes within same venue can be daylight-saving changes, not travel.
    x["venue_change_offset_delta"]=x.offset_delta_minutes.where(x.venue_changed.eq(True))
    return x

def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    tp=find(a.archive,"2026-11-24_team_games.parquet")
    require(digest(tp)==HASHES["team"],"Original team history hash mismatch")
    t=pd.read_parquet(tp);d,n=recover(t);x=transitions(d)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for season,g in d.groupby("season"):
        z=x[x.season.eq(season)];b=z[z.prior_game_id.notna()]
        rows.append(dict(season=season,games=len(g),venue_named=int(g.venue.ne("").sum()),city_named=int(g.city.ne("").sum()),valid_offsets=int(g.venue_offset.map(offset_minutes).notna().sum()),neutral_site_true=int(g.neutral_site.eq(True).sum()),neutral_site_missing=int(g.neutral_site.isna().sum()),team_transitions=len(b),venue_changes=int(b.venue_changed.eq(True).sum()),offset_changes_at_venue_change=int(b.venue_change_offset_delta.fillna(0).ne(0).sum()),calendar_b2b=int(b.calendar_gap.eq(1).sum())))
    m=pd.DataFrame(rows);v=d.groupby(["venue","city"],dropna=False).size().rename("games").reset_index()
    for name,f in [("coverage",m),("venue_inventory",v),("game_schedule",d),("team_transitions",x)]:f.to_csv(out/(name+".csv"),index=False)
    meta=dict(status="SOURCE_RECONCILED_SCHEDULE_RESEARCH_ONLY",games=len(d),schedule_requests=n,two_sided_confirmed=len(d),venue_names=int(d.venue.ne("").sum()),city_names=int(d.city.ne("").sum()),venue_name_count=int(d.venue.nunique()),team_transitions=int(x.prior_game_id.notna().sum()),distance_computed=False,official_changed=False,notes=["Schedule identities reconciled against frozen archive, both team schedule responses from same NHL provider. Historical records retrieved now, not independent pregame snapshots.","Venue name may be renamed or reused; no physical coordinates inferred from names. UTC offset difference may reflect daylight saving; no actual travel routes or departure times measured. Scheduled start intervals are not rest hours.","Season boundaries excluded from transitions. No outcome fitting, no prospective card changes."])
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== COVERAGE ===");print(m.to_csv(index=False));print("=== END COVERAGE ===")
    print("=== VENUES ===");print(v.to_csv(index=False));print("=== END VENUES ===")
    print("=== MANIFEST ===");print(json.dumps(meta));print("=== END MANIFEST ===")
if __name__=="__main__":main()
