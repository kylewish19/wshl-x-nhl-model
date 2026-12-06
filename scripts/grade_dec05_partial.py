"""Settle immutable Dec5 partial matchup cards without changing any official ledger."""
import json,subprocess
from pathlib import Path
import pandas as pd
from restore_frozen_inputs import restore_bytes
from grade_daily_core import fetch_outcomes,outcomes,settle,grade_card,digest,read,CARDS
from grade_atg_pregame import load_lock
from wshlx_nhl.daily_shadow_grading import grade_totals,grade_goalies
from wshlx_nhl.margin_consensus_shadow import grade_consensus,grade_spreads
from wshlx_nhl.moneyline_shadow import grade as grade_moneyline
from wshlx_nhl.binary_market_controls import grade_board
from wshlx_nhl.atg_grading import grade_matched
from wshlx_nhl.atg_strict_consensus import grade_strict
DATE="2026-12-05"
GAMES={"UTA@LAK","DAL@VAN"}
RUN=47598405363
REPO="kylewish19/wshl-x-nhl-model"
OUT=Path("partial_grade")
def api(path):return subprocess.check_output(["gh","api",f"repos/{REPO}/actions/{path}"])
def restore(aid,name,size,sha,dest):
    r=json.loads(api(f"runs/{RUN}"))
    assert r["conclusion"]=="success" and r["head_sha"]=="1a6a59c106708c9dc4253f230f079297a6a98437"
    a=[a for a in json.loads(api(f"runs/{RUN}/artifacts"))["artifacts"] if a["id"]==aid]
    assert len(a)==1 and a[0]["name"]==name and a[0]["digest"]=="sha256:"+sha and not a[0]["expired"]
    restore_bytes(api(f"artifacts/{aid}/zip"),dict(key=name,size_bytes=size,zip_digest=a[0]["digest"],members={}),dest)
    return a[0]
def main():
    assert not OUT.exists()
    core=Path("frozen_partial_core");shadow=Path("frozen_partial_shadow")
    cm=restore(15965672955,"nhl-partial-core-"+DATE,22988,"5bb702f86fc1ece637b01b0e95d588ab0f4dab77452ea0f7ff4942367e428dff",core)
    rm=restore(15965767057,"nhl-partial-shadows-"+DATE,35417,"b2a117d1ed603a375c6c836a4028e4cd155d292a63b8ec640c6e2206e6b1ca6a",shadow)
    c=json.loads((core/(DATE+"_lock_manifest.json")).read_text())
    m=json.loads((shadow/"manifest.json").read_text())
    for a in (c,m):
        assert a["status"]=="PARTIAL_MATCHUP_PREGAME_PENDING_ARTIFACT_VERIFICATION" and a["cohort"]=="PARTIAL_LATE_TWO_GAME_RESEARCH" and a["date"]==DATE and not a["official_records_changed"]
    assert set(c["games"])==GAMES and c["history_cutoff"]==m["margin_history_last_date"]=="2026-12-04"
    assert m["core_run_id"]==RUN and m["core_artifact_id"]==cm["id"]
    times=[pd.Timestamp(t) for t in (c["created_utc"],cm["created_at"],m["created_at_utc"],rm["created_at"],c["first_puck_utc"])]
    assert times==sorted(times) and times[-2]<times[-1] and pd.Timestamp(m["first_puck_utc"])==times[-1]
    for n,h in c["hashes"].items():assert digest(core/n)==h
    for n,h in m["output_hashes"].items():assert digest(shadow/n)==h
    for k,n in {"candidates":"core_candidates.csv","team":"team_metrics.json","goalie":"goalie_predictions.csv","research":"goalie_v03_research.csv"}.items():assert digest(core/(DATE+"_"+n))==m["source_hashes"][k]
    nested,p,_=load_lock(shadow/"atg",{**rm,"name":"atg-pregame-shadow-output"},False)
    assert nested["candidate_file_sha256"]==m["source_hashes"]["candidates"] and nested["history_last_date"]=="2026-12-04"
    candidates=read(core,DATE,"core_candidates")
    assert set(candidates.game)==GAMES and not candidates.duplicated(["date","game","market","selection","line"]).any()
    t,g,s=fetch_outcomes(DATE,GAMES)
    f,starts,skaters=outcomes(t,g,s,DATE,GAMES)
    gboard=read(core,DATE,"goalie_predictions")
    ids={(x.game,x.goalie_name,x.team):str(int(x.goalie_id)) for x in gboard.itertuples()}
    settler=lambda r:settle(r,f.set_index("game"),starts,skaters,ids)
    OUT.mkdir()
    f.to_csv(OUT/"final_scores.csv",index=False)
    stats={}
    for n in CARDS:
        b=read(core,DATE,n)
        assert b.date.eq(DATE).all() and set(b.game)<=GAMES
        cols=["date","game","market","selection","line","odds_american","model_probability"]
        merged=b[cols].merge(candidates[cols+["active"]],on=cols,how="left",validate="one_to_one")
        assert merged.active.eq(1).all()
        d,stats[n]=grade_card(b,settler,"calibrated_probability" if n.endswith("v0.3") else "model_probability")
        d.to_csv(OUT/(n+"_graded.csv"),index=False)
    summaries=[]
    def save(n,d,r):
        d.to_csv(OUT/(n+"_graded.csv"),index=False)
        summaries.append(r)
    def board(n,**kw):return pd.read_csv(shadow/(n+".csv"),**kw)
    save("totals",*grade_totals(board("totals_comparison"),f))
    save("goalies",*grade_goalies(board("goalie_comparison",dtype={"goalie_id":str}),starts,f))
    save("goalie_workload",*grade_goalies(board("goalie_workload_comparison",dtype={"goalie_id":str}),starts,f))
    cd,cs=grade_consensus(board("goalie_consensus",dtype={"goalie_id":str}),starts,f)
    save("goalie_consensus",cd,cs)
    save("spreads",*grade_spreads(board("spread_comparison"),f))
    save("moneyline",*grade_moneyline(board("moneyline_comparison"),f))
    save("binary_market",*grade_board(board("binary_market_comparison",dtype={"identity":str},keep_default_na=False),starts,f))
    ad,ats=grade_matched(p,skaters,list(zip(f.date,f.game)))
    ats.insert(0,"market","anytime_goal")
    save("atg",ad,ats)
    save("atg_strict",*grade_strict(board("atg_strict_board"),ad))
    summary=pd.concat(summaries,ignore_index=True);summary.insert(0,"cohort","PARTIAL_LATE_TWO_GAME_RESEARCH");summary.insert(0,"date",DATE)
    summary.to_csv(OUT/"research_summary.csv",index=False)
    strict=cd[cd.unanimous_all_gates]
    assert len(strict)==1 and strict.iloc[0].goalie_name=="Jake Oettinger" and strict.iloc[0].selection=="Over"
    strict.to_csv(OUT/"strict_candidates.csv",index=False)
    meta=dict(date=DATE,cohort="PARTIAL_LATE_TWO_GAME_RESEARCH",source_run=RUN,core_artifact=cm["id"],research_artifact=rm["id"],games=sorted(GAMES),cards=stats,official_records_changed=False,personal_bets_confirmed=False,hashes={p.name:digest(p) for p in OUT.iterdir()})
    (OUT/"manifest.json").write_text(json.dumps(meta,indent=2,allow_nan=False)+"\n")
    print("=== PARTIAL GRADES ===");print(json.dumps(meta,indent=2))
    for n in ["final_scores.csv","strict_candidates.csv","playable_shadow_v0.3_graded.csv","playable_graded.csv","research_summary.csv"]:
        print("=== "+n+" ===");print((OUT/n).read_text())
if __name__=="__main__":main()
