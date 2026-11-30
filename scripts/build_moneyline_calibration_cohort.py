"""Recover original pregame probabilities and both FanDuel prices, one row per game.
Historical diagnostic only; no trained market calibration or official grades.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from run_daily_core import find,HASHES
from run_atg_pregame import digest
from audit_nov28_followup import final_games
from assemble_core_slate import TEAM_NAMES
from wshlx_nhl.odds import american_to_implied,american_to_decimal
from wshlx_nhl.atg_game_shadow import score

def check(flag,msg):
    if not flag:raise ValueError(msg)

def one_slate(c,prices,actual,date,meta):
    c=c[c.market.eq("moneyline")&c.active.eq(1)].copy()
    p=prices[prices.market.eq("moneyline")].copy()
    k=["date","game","selection"]
    check(c.date.eq(date).all() and p.date.eq(date).all(),"Wrong slate date")
    check(not c.duplicated(k).any() and not p.duplicated(k).any(),"Duplicate price identity")
    d=c.merge(p[k+["odds_american"]],on=k,how="outer",indicator=True,suffixes=("","_input"),validate="one_to_one")
    check(d._merge.eq("both").all() and d.odds_american.eq(d.odds_american_input).all(),"Original FanDuel prices mismatch")
    check(d.model_probability.between(0,1).all() and d.odds_american.abs().ge(100).all(),"Invalid locked probability/odds")
    check(d.groupby("game").size().eq(2).all() and np.allclose(d.groupby("game").model_probability.sum(),1),"Incomplete moneyline pairs")
    rows=[]
    for game,x in d.groupby("game"):
        away,home=game.split("@")
        check(set(x.selection)=={TEAM_NAMES[away],TEAM_NAMES[home]},"Team identity mismatch "+game)
        h=x[x.selection.eq(TEAM_NAMES[home])].iloc[0];a=x[x.selection.eq(TEAM_NAMES[away])].iloc[0]
        f=actual[actual.game.eq(game)]
        check(len(f)==1 and f.iloc[0].home_margin!=0,"Missing or tied final "+game)
        imp_h=american_to_implied(h.odds_american);imp_a=american_to_implied(a.odds_american)
        nv=imp_h/(imp_h+imp_a)
        rows.append(dict(date=date,game=game,home_team=home,away_team=away,source_run_id=meta["workflow_run"]["id"],source_artifact_id=meta["id"],source_upload_utc=meta["created_at"],home_odds=int(h.odds_american),away_odds=int(a.odds_american),official_home_probability=float(h.model_probability),no_vig_home_probability=nv,market_shrink_50=(h.model_probability+nv)/2,home_win=int(f.iloc[0].home_margin>0),home_margin=int(f.iloc[0].home_margin),source_cohort="ARCHIVED_PREGAME_DIAGNOSTIC"))
    return pd.DataFrame(rows)

def price_review(d,model):
    rows=[]
    for r in d.itertuples():
        ph=getattr(r,model)
        for p,o,y in [(ph,r.home_odds,r.home_win),(1-ph,r.away_odds,1-r.home_win)]:
            ev=p*american_to_decimal(o)-1
            if model=="no_vig_home_probability" or p-american_to_implied(o)<.03 or ev<.05:continue
            rows.append((y,american_to_decimal(o)-1 if y else -1))
    n=len(rows);w=sum(y for y,_ in rows);u=sum(x for _,x in rows)
    return dict(qualified=n,wins=w,losses=n-w,profit=u,roi=u/n if n else None)

def main():
    p=argparse.ArgumentParser()
    for x in ["root","archive","out"]:p.add_argument("--"+x,required=True)
    a=p.parse_args();root=Path(a.root);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    tp=find(a.archive,"2026-11-24_team_games.parquet")
    check(digest(tp)==HASHES["team"],"Historical team archive hash")
    hist=pd.read_parquet(tp);hist["date"]=pd.to_datetime(hist.date).dt.strftime("%Y-%m-%d")
    results=[]
    for date in ["2026-11-08","2026-11-09","2026-11-11","2026-11-12","2026-11-25","2026-11-28"]:
        meta=json.loads((root/date/"source_metadata.json").read_text())
        c=pd.read_csv(find(root/date,date+"_core_candidates.csv"))
        prices=pd.read_csv("data/odds/"+date+"_core_FanDuel.csv")
        games=set(c.game)
        # Use fresh independent final boxscore retrieval, reconcile against original archive for earlier dates.
        _,t=final_games(date,games)
        if date<="2026-11-24":
            old=hist[hist.date.eq(date)].copy();old=old[old.game_id.isin(t.game_id)]
            keys=["game_id","team"];cols=["goals_for","goals_against","opponent"]
            z=old[keys+cols].merge(t[keys+cols],on=keys,how="outer",indicator=True,suffixes=("_archive","_fresh"),validate="one_to_one")
            check(z._merge.eq("both").all() and all(z[x+"_archive"].eq(z[x+"_fresh"]).all() for x in cols),"Final score archive disagreement "+date)
        finals=t[t.is_home.eq(1)][["game","goals_for","goals_against"]].assign(home_margin=lambda x:x.goals_for-x.goals_against)
        results.append(one_slate(c,prices,finals,date,meta))
    d=pd.concat(results,ignore_index=True).sort_values(["date","game"])
    check(not d.duplicated(["date","game"]).any(),"Duplicate cohort game")
    rows=[]
    for date,x in [("combined",d),*list(d.groupby("date"))]:
        for model in ["official_home_probability","no_vig_home_probability","market_shrink_50"]:
            rows.append(dict(date=date,model=model,**score(x.home_win,x[model]),**price_review(x,model)))
    m=pd.DataFrame(rows)
    d.to_csv(out/"game_cohort.csv",index=False);m.to_csv(out/"metrics.csv",index=False)
    meta={"status":"ARCHIVED_PREGAME_DIAGNOSTIC_ONLY","games":len(d),"slates":int(d.date.nunique()),"source_run_ids":sorted(d.source_run_id.unique().tolist()),"trained_market_calibration":False,"notes":["Archived probabilities and FanDuel prices, independently verified upload timestamps, fresh NHL final outcomes. No late-lock slates. One row per game avoids duplicated binary targets.","No-vig is benchmark; fixed 50/50 blend is retrospective challenger. No model or gate fit on this cohort; not new official selections.","Coverage only for recovered archived complete boards; selection bias and sample size prevent reliable profitability claims."]}
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== PRICE COHORT ===");print(json.dumps(meta));print("=== METRICS ===");print(m.to_csv(index=False));print("=== END METRICS ===")
if __name__=="__main__":main()
