"""Historical feature parity and synthetic price/settlement smoke only; never a pick lock."""
import json,joblib,argparse
from pathlib import Path
import numpy as np
import pandas as pd
from run_daily_core import find,HASHES,digest
from wshlx_nhl import goalie_pace_challenger as pace, goalie_workload_challenger as old
from wshlx_nhl.atg_pregame import pregame_features
from wshlx_nhl.atg_game_shadow import build_features,FEATURES
from audit_atg_archive import audit_counts
from dec08_prospective import goalie_board,atg_board,artifact,CONFIG,load_json,grade_goalies,settle,summary

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",required=True);p.add_argument("--skater",required=True);p.add_argument("--out",required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir()
    cfg=load_json(CONFIG)
    artifact(cfg["run_id"],cfg["artifact_id"],"dec08-fixed-pace-atg-challenger-research",out/"bundle",cfg)
    b=out/"bundle/research_bundle.joblib";assert digest(b)==cfg["bundle_sha256"]
    bundle=joblib.load(b)
    gp=find(a.archive,"2026-11-24_goalie_features.parquet");tp=find(a.archive,"2026-11-24_team_games.parquet")
    assert digest(gp)==HASHES["goalie"] and digest(tp)==HASHES["team"]
    g=pd.read_parquet(gp);t=pd.read_parquet(tp);g.date=pd.to_datetime(g.date);t.date=pd.to_datetime(t.date)
    target=pd.Timestamp("2026-11-24");date=str(target.date())
    # Actual historical starters only for input parity; synthetic prices not historical wagers.
    prior=g[g.date.lt(target)];teams=t[t.date.lt(target)]
    q=g[g.date.eq(target)].copy()
    q["game"]=np.where(q.is_home.eq(1),q.opponent+"@"+q.team,q.team+"@"+q.opponent)
    board=q[["game","goalie_id","goalie_name","team","opponent","is_home"]].copy()
    board["date"]=date;board["line"]=24.5;board["over_odds"]=-110;board["under_odds"]=-110
    board.goalie_id=board.goalie_id.astype(str)
    gb=goalie_board(bundle["goalie"],board,prior,teams,date)
    d=old.prep(g).reset_index(drop=True);d=pace.goalie_features(d,d,t)
    z=d[d.date.eq(target)].copy()
    pred=pace.predict(bundle["goalie"],z,[24.5])
    for name,v in pred.items():
        control=z[["goalie_id","team"]].copy();control["expected_shots"]=v["shots"];control["expected_saves"]=v["saves"];control["over_probability"]=v["prob"][24.5]
        x=gb[gb.model.eq(name)].merge(control,on=["goalie_id","team"],suffixes=("_live","_hist"),validate="one_to_one")
        assert len(x)==len(control)
        for c in ["expected_shots","expected_saves","over_probability"]:assert np.allclose(x[c+"_live"],x[c+"_hist"],atol=1e-8,rtol=0),c
    starts=q[["game","goalie_id","team","saves"]].copy();starts["date"]=date;starts.goalie_id=starts.goalie_id.astype(str)
    gd,gs=grade_goalies(gb,starts,pd.DataFrame({"date":date,"game":q.game.unique()}))
    assert len(gd)==len(gb) and not gd.result.eq("VOID").any()
    raw=pd.read_parquet(a.skater);c=json.loads(Path("config/atg_frozen_research_2026-11-25.json").read_text())
    assert digest(a.skater)==c["history"]["sha256"]
    repaired,_=audit_counts(raw,out/"audit");repaired.date=pd.to_datetime(repaired.date)
    r=repaired[repaired.date.eq(target)].copy().head(40).reset_index(drop=True)
    r["game"]=np.where(r.is_home.eq(1),r.opponent+"@"+r.team,r.team+"@"+r.opponent)
    r["player_name"]=r.player_id.astype(str);r["model_basis"]="limited_history_fallback_smoke";r["odds_american"]=500
    features=pregame_features(repaired[repaired.date.lt(target)],r,date)
    from wshlx_nhl.atg_low_history_challenger import predict
    x=pd.concat([r.drop(columns=["date","is_home"]),features],axis=1);x["date"]=date
    # This verifies feature/scoring parity, not the historical fallback eligibility.
    h=build_features(repaired);h=h[h.date.eq(target)].set_index("player_id").loc[r.player_id].reset_index()
    assert np.allclose(features[FEATURES],h[FEATURES],equal_nan=True,atol=1e-8,rtol=0)
    ab=atg_board(bundle["atg"],x,date)
    assert np.allclose(ab.probability,predict(bundle["atg"],h),atol=1e-10,rtol=0)
    report=dict(status="HISTORICAL_FEATURE_PARITY_SMOKE_ONLY",goalie_starts=len(q),goalie_model_rows=len(gb),atg_rows=len(ab),synthetic_prices=True,official_changed=False,prospective_rows=0)
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print("=== SMOKE REPORT ===");print(json.dumps(report))
if __name__=="__main__":main()
