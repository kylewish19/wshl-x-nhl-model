"""Verify archive schedule and starting goalies against freshly retrieved NHL data.
Read-only diagnostic. Never substitutes fresh outcomes into frozen records.
"""
import argparse,hashlib,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from build_goalie_features import get_json,BASE,parse_goalie,add_goalie_features
from run_daily_core import HASHES,find
from run_atg_pregame import schedule
from wshlx_nhl.goalie_short_shadow import prepare

def require(flag,msg):
    if not flag:raise ValueError(msg)

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def fetch(game):
    gid=int(game["id"]);date=game["gameDate"]
    p=get_json(f"{BASE}/gamecenter/{gid}/boxscore")
    require(int(p["id"])==gid and p["gameDate"]==date,"Boxscore identity/date mismatch")
    require(p["gameState"] in ("OFF","FINAL") and int(p["gameType"])==2,"Nonfinal/nonregular boxscore")
    rows=[];teamrows=[];apps=[]
    for side,opp in (("awayTeam","homeTeam"),("homeTeam","awayTeam")):
        t=p[side]["abbrev"];o=p[opp]["abbrev"]
        require(t==game[side]["abbrev"] and o==game[opp]["abbrev"],"Schedule/boxscore team mismatch")
        gs=[parse_goalie(x) for x in p["playerByGameStats"][side]["goalies"]]
        starters=[x for x in gs if x["starter_flag"]]
        require(len(starters)==1 and starters[0]["toi_seconds"]>0,"Missing or ambiguous explicit starter")
        base=dict(date=date,season=str(game["season"]),game_id=gid,team=t,opponent=o,is_home=int(side=="homeTeam"))
        for g in gs:
            require(g["goalie_id"].isdigit() and 0<=g["saves"]<=g["shots_against"] and g["toi_seconds"]>=0,"Invalid goalie stats")
            if g["toi_seconds"]>0:apps.append({**base,**g})
        rows.append({**base,"win":int(p[side]["score"]>p[opp]["score"]),**starters[0]})
        teamrows.append({**base,"goals_for":p[side]["score"],"goals_against":p[opp]["score"],"shots_against":sum(g["shots_against"] for g in gs)})
    for t,o in ((teamrows[0],teamrows[1]),(teamrows[1],teamrows[0])):t["shots_for"]=o["shots_against"]
    return rows,teamrows,apps

def normalize(d):
    d=d.copy();d["date"]=pd.to_datetime(d.date).dt.normalize()
    if "goalie_id" in d:d["goalie_id"]=d.goalie_id.astype(str)
    d["season"]=d.season.astype(str)
    return d

def compare(arch,new,keys,cols):
    require(not arch.duplicated(keys).any() and not new.duplicated(keys).any(),"Duplicate comparison key")
    d=arch[keys+cols].merge(new[keys+cols],on=keys,how="outer",indicator=True,suffixes=("_archive","_fresh"),validate="one_to_one")
    fields=[]
    for k in cols:
        a,b=d[k+"_archive"],d[k+"_fresh"]
        mismatch=~(a.eq(b)|(a.isna()&b.isna()))
        for _,row in d[mismatch & d._merge.eq("both")].iterrows():
            fields.append({**{key:row[key] for key in keys},"field":k,"archive":str(row[k+"_archive"]),"fresh":str(row[k+"_fresh"])})
    return d[d._merge.ne("both")],pd.DataFrame(fields,columns=keys+["field","archive","fresh"])

def rest_rows(starts,apps,teams):
    d=starts.sort_values(["goalie_id","date","game_id"]).copy()
    d["prior_start_date"]=d.groupby("goalie_id").date.shift()
    d["start_gap"]=(d.date-d.prior_start_date).dt.days
    t=teams.sort_values(["team","date","game_id"]).copy()
    t["team_gap"]=(t.date-t.groupby("team").date.shift()).dt.days
    d=d.merge(t[["game_id","team","team_gap"]],on=["game_id","team"],validate="one_to_one")
    app=apps.sort_values(["goalie_id","date","game_id"]).copy()
    app["prior_appearance_date"]=app.groupby("goalie_id").date.shift()
    app["appearance_gap"]=(app.date-app.prior_appearance_date).dt.days
    d=d.merge(app[["game_id","goalie_id","appearance_gap"]],on=["game_id","goalie_id"],validate="one_to_one")
    return d

def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    gp=find(a.archive,"2026-11-24_goalie_features.parquet");tp=find(a.archive,"2026-11-24_team_games.parquet")
    require(sha(gp)==HASHES["goalie"] and sha(tp)==HASHES["team"],"Archive hash mismatch")
    g=normalize(pd.read_parquet(gp));t=normalize(pd.read_parquet(tp))
    ag=g[g.season.eq("20262027")];at=t[t.season.eq("20262027")]
    require(len(ag)==len(at)==770,"Unexpected original current cohort")
    days=pd.date_range("2026-09-01","2026-11-24")
    with ThreadPoolExecutor(max_workers=6) as pool:
        boards=list(pool.map(lambda d:schedule(d.date().isoformat()),days))
    matches={}
    for day,board in zip(days,boards):
        for x in board:
            if int(x.get("gameType",0))!=2 or str(x.get("season"))!="20262027":continue
            if x.get("gameScheduleState")=="PPD":continue
            require(x["gameDate"]==day.date().isoformat(),"Schedule returned wrong date")
            require(x["gameState"] in ("OFF","FINAL"),"Nonfinal scheduled game")
            gid=int(x["id"]);require(gid not in matches,"Duplicate schedule ID");matches[gid]=x
    with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(fetch,matches.values()))
    fg,ft,fa=[normalize(pd.DataFrame([row for result in results for row in result[i]])) for i in range(3)]
    require(len(fg)==len(ft)==2*len(matches),"Incomplete NHL starter coverage")
    require(set(matches)==set(at.game_id),"Archive and fresh schedule game coverage disagree")
    require(not fa.duplicated(["game_id","goalie_id"]).any(),"Duplicate appearance")
    missing_g,diff_g=compare(ag,fg,["game_id","team"],["date","goalie_id","opponent","is_home","starter_flag","saves","shots_against","toi_seconds"])
    missing_t,diff_t=compare(at,ft,["game_id","team"],["date","opponent","is_home","goals_for","goals_against","shots_for","shots_against"])
    f=rest_rows(fg,fa,ft)
    ar=prepare(g)
    ar=ar[ar.season.eq("20262027")].copy()
    # Recompute the exact original feature builder over archive prehistory plus fresh current rows.
    rawcols=list(fg.columns)
    new=add_goalie_features(pd.concat([g[~g.season.eq("20262027")][rawcols],fg],ignore_index=True),pd.concat([t[~t.season.eq("20262027")],ft],ignore_index=True))
    nr=prepare(normalize(new));nr=nr[nr.season.eq("20262027")]
    base=["game_id","team"];restcols=["days_rest","starts_last_7d"]
    _,dr=compare(ar,nr,base,restcols)
    summary=dict(status="READ_ONLY_SOURCE_RECONCILIATION",archive_games=int(at.game_id.nunique()),fresh_games=len(matches),archive_starts=len(ag),fresh_starts=len(fg),
        missing_schedule_game_ids=sorted(set(matches)-set(at.game_id)),extra_archive_game_ids=sorted(set(at.game_id)-set(matches)),
        archive_team_key_discrepancies=len(missing_t),archive_goalie_key_discrepancies=len(missing_g),
        goalie_field_discrepancies=len(diff_g),team_field_discrepancies=len(diff_t),rest_feature_discrepancies=len(dr),
        archive_b2b_starts=int(ar.days_rest.le(1).sum()),fresh_b2b_starts=int(nr.days_rest.le(1).sum()),
        current_team_b2b_games=int(f.team_gap.eq(1).sum()),same_goalie_b2b_starts=int(f.start_gap.eq(1).sum()),
        prior_day_appearance_starts=int(f.appearance_gap.eq(1).sum()),relief_appearances=int((~fa.starter_flag).sum()),
        notes=["Fresh schedule and boxscores are separate retrievals from the original archive, but same upstream NHL provider.","Calendar-day rest differs from elapsed hours and includes starts only; relief appearance rest measured separately for current season.","Historical prior seasons retained unchanged; no official grades, picks or model code changed."])
    for name,frame in [("goalie_key_discrepancies",missing_g),("team_key_discrepancies",missing_t),("goalie_field_discrepancies",diff_g),("team_field_discrepancies",diff_t),("rest_discrepancies",dr),("b2b_starts",f[f.start_gap.eq(1)|f.appearance_gap.eq(1)]),("rest_histogram",f.groupby(["team_gap","start_gap"],dropna=False).size().rename("n").reset_index())]:
        frame.to_csv(out/(name+".csv"),index=False)
        if name not in ("rest_histogram",):print(name,len(frame),flush=True);print(frame.head(30).to_csv(index=False),flush=True)
    (out/"manifest.json").write_text(json.dumps(summary,indent=2))
    print("=== REST INTEGRITY ===");print(json.dumps(summary,indent=2));print("=== END REST INTEGRITY ===")
if __name__=="__main__":main()
