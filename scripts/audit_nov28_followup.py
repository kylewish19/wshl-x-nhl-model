"""Two-slate postmortem on immutable predictions; not a model fit or a new pick card."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from run_atg_pregame import schedule,digest
from build_goalie_features import parse_boxscore
from assemble_core_slate import TEAM_NAMES
from wshlx_nhl.odds import american_to_implied,american_to_decimal
from wshlx_nhl.atg_pregame import MODELS

def final_games(date,games):
    jobs=[g for g in schedule(date) if g["awayTeam"]["abbrev"]+"@"+g["homeTeam"]["abbrev"] in games]
    assert len(jobs)==len(games) and all(g["gameState"] in ("OFF","FINAL") for g in jobs)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows=list(pool.map(lambda g:parse_boxscore(int(g["id"]),str(g["season"])),jobs))
    s=pd.DataFrame([r for a,b in rows for r in a]);t=pd.DataFrame([r for a,b in rows for r in b])
    assert len(t)==len(s)==2*len(games) and s.starter_flag.all()
    assert not s.duplicated(["date","game_id","team"]).any()
    for d in (s,t):d["game"]=np.where(d.is_home.eq(1),d.opponent+"@"+d.team,d.team+"@"+d.opponent)
    return s,t

def goalie(core,graded,starts,date):
    g=pd.read_csv(core/(date+"_goalie_predictions.csv"))
    r=pd.read_csv(core/(date+"_goalie_v03_research.csv"))
    k=["date","game","goalie_id","team","line"]
    for frame in (g,r,starts,graded):
        frame["goalie_id"]=pd.to_numeric(frame.goalie_id,errors="raise").astype("int64")
    d=g.merge(r[k+["v0_3_expected_shots","v0_3_expected_save_pct","v0_3_expected_saves"]],on=k,validate="one_to_one")
    d=d.merge(starts[["date","game","goalie_id","team","shots_against","saves","toi_seconds"]],on=k[:-1],how="left",validate="one_to_one")
    z=graded[graded.model.eq("v0_2")][k+["saves","result"]]
    d=d.merge(z,on=k,validate="one_to_one",suffixes=("","_frozen"))
    assert len(d)==len(g)==len(z), (date,len(d),len(g),len(z))
    match=np.isclose(d.saves,d.saves_frozen,equal_nan=True)
    discrepancies=d.loc[~match,["date","game","goalie_name","goalie_id","team","saves","saves_frozen","result"]].copy()
    print("=== GOALIE RECONCILIATION "+date+" ===");print(discrepancies.to_csv(index=False));print("=== END RECONCILIATION ===")
    d=d[match & d.saves.notna()].copy()
    d["short"]=d.toi_seconds.lt(3000)
    rows=[]
    for v in ("v0_2","v0_3"):
        s=d.copy();s["model"]=v
        s["shot_error"]=s[v+"_expected_shots"]-s.shots_against
        s["save_error"]=s[v+"_expected_saves"]-s.saves
        # Algebraic decomposition of forecast minus actual, not a causal attribution.
        s["workload_component"]=s.shot_error*s[v+"_expected_save_pct"]
        s["conversion_component"]=s.shots_against*s[v+"_expected_save_pct"]-s.saves
        s["other_component"]=s.save_error-s.workload_component-s.conversion_component
        rows.append(s)
    return pd.concat(rows,ignore_index=True),discrepancies

def moneyline(core,teams,date):
    d=pd.read_csv(core/(date+"_core_candidates.csv"))
    d=d[d.market.eq("moneyline")&d.active.eq(1)].copy()
    d["team"]=d.selection.map({v:k for k,v in TEAM_NAMES.items()})
    d=d.merge(teams[["date","game","team","goals_for","goals_against"]],on=["date","game","team"],validate="one_to_one")
    assert len(d)==len(teams) and d.groupby("game").size().eq(2).all()
    assert np.allclose(d.groupby("game").model_probability.sum(),1)
    d["target"]=d.goals_for.gt(d.goals_against).astype(int)
    d["implied"]=d.odds_american.map(american_to_implied)
    d["no_vig"]=d.implied/d.groupby("game").implied.transform("sum")
    d["profit"]=np.where(d.target.eq(1),d.odds_american.map(american_to_decimal)-1,-1.)
    return d

def atg(core,graded,date):
    d=pd.read_csv(core/(date+"_core_candidates.csv"))
    k=["date","game","player_id"]
    c=d[d.market.eq("anytime_goal")&d.active.eq(1)][k+["model_basis","model_probability"]]
    q=graded.drop(columns="model_basis",errors="ignore").merge(c,on=k,validate="one_to_one")
    assert len(q)==len(graded) and np.allclose(q.official_probability,q.model_probability)
    q["fallback"]=q.model_basis.str.contains("limited_history_fallback|rookie_projection_fallback",regex=True)
    q["strict"]=q[[m+"_qualifies" for m in MODELS]].all(axis=1)
    q["profit"]=np.where(q.result.eq("WIN"),q.odds_american.map(american_to_decimal)-1,np.where(q.result.eq("LOSS"),-1.,0.))
    return q

def price_summary(label,d,flag):
    q=d[flag];w=int(q.result.eq("WIN").sum());l=int(q.result.eq("LOSS").sum())
    return dict(model=label,qualified=len(q),wins=w,losses=l,voids=len(q)-w-l,profit=float(q.profit.sum()),roi=float(q.profit.sum()/(w+l)) if w+l else None)

def main():
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    root=Path(a.root);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    gs=[];ms=[];ats=[];discrepancies=[]
    for suffix in ("25","28"):
        date="2026-11-"+suffix;core=root/("core"+suffix);grade=root/("grade"+suffix)
        c=pd.read_csv(core/(date+"_core_candidates.csv"))
        gpath=grade/("shadow_grade" if suffix=="25" else "research")
        g=pd.read_csv(gpath/"goalies_graded.csv");q=pd.read_csv(gpath/"atg_graded.csv")
        s,t=final_games(date,set(c.game))
        go,dis=goalie(core,g,s,date);gs.append(go);discrepancies.append(dis);ms.append(moneyline(core,t,date));ats.append(atg(core,q,date))
    g=pd.concat(gs,ignore_index=True);ml=pd.concat(ms,ignore_index=True);at=pd.concat(ats,ignore_index=True)
    discrepancies=pd.concat(discrepancies,ignore_index=True)
    discrepancies.to_csv(out/"goalie_discrepancies.csv",index=False)
    gr=[]
    for date,b in [("combined",g),*list(g.groupby("date"))]:
        for name,x in b.groupby("model"):
            for label,z in [("all",x),("short",x[x.short]),("full",x[~x.short])]:
                if len(z):gr.append(dict(date=date,model=name,group=label,n=len(z),shot_bias=z.shot_error.mean(),shot_mae=z.shot_error.abs().mean(),save_bias=z.save_error.mean(),save_mae=z.save_error.abs().mean(),workload_bias=z.workload_component.mean(),conversion_bias=z.conversion_component.mean(),other_bias=z.other_component.mean()))
    mr=[]
    for date,b in [("combined",ml),*list(ml.groupby("date"))]:
        for label,z in [("all_home",b[b.team.eq(b.game.str.split("@").str[1])]),("underdog",b[b.no_vig.lt(.5)]),("underdog_price_gate",b[b.odds_american.gt(0)&(b.model_probability-b.implied).ge(.03)&(b.model_probability*(1+b.odds_american/100)-1).ge(.05)])]:
            if len(z):mr.append(dict(date=date,group=label,n=len(z),wins=int(z.target.sum()),expected_wins=z.model_probability.sum(),market_expected=z.no_vig.sum(),brier=((z.model_probability-z.target)**2).mean(),market_brier=((z.no_vig-z.target)**2).mean(),profit=z.profit.sum()))
    ar=[]
    for date,b in [("combined",at),*list(at.groupby("date"))]:
        f=b.official_probability_qualifies
        for label,flag in [("official",f),("fallback_only",f&b.fallback),("anchor_only",f&~b.fallback),("strict_all",b.strict),("fallback_requires_both_challengers",f&(~b.fallback|(b.shot_probability_qualifies&b.boosting_calibrated_qualifies)))]:
            ar.append(dict(date=date,**price_summary(label,b,flag)))
    for name,frame in [("goalie_workload",pd.DataFrame(gr)),("goalie_detail",g[["date","game","goalie_name","model","shots_against","saves","toi_seconds","shot_error","save_error","workload_component","conversion_component","other_component"]]),("moneyline",pd.DataFrame(mr)),("atg_filters",pd.DataFrame(ar))]:
        frame.to_csv(out/(name+".csv"),index=False)
        if name!="goalie_detail":print("=== "+name+" ===");print(frame.to_csv(index=False));print("=== END "+name+" ===")
    meta={"status":"RETROSPECTIVE_DIAGNOSTIC_ONLY","dates":["2026-11-25","2026-11-28"],"games":int(ml.game.nunique()),"game_date_pairs":int(len(ml)/2),"goalies_matched":int(len(g)/2),"goalie_outcome_discrepancies":len(discrepancies),"atg_matched":len(at),"no_promotion":True,"notes":["Full goalie component errors use verified starters and actual boxscore workload, excluding disagreements with frozen grading; not future predictors. Never alter settled records from this diagnostic.","No-vig is same-book diagnostic not odds substitution. Two slates, not evidence of long-run calibration.","Fallback exclusion and strict agreement comparisons are retrospective and do not modify frozen picks."]}
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== AUDIT ===");print(json.dumps(meta));print("=== END AUDIT ===")
if __name__=="__main__":main()
