"""Research-only goalie forecast from archived strictly prior features and locked goalie IDs."""
import numpy as np
import pandas as pd
from run_goalie_board import recent_team,recent_goalie
from wshlx_nhl.goalie_workload_challenger import prep,fit,predict,FEATURES
from wshlx_nhl.daily_shadow import price_fields

MODELS=("poisson_empirical","short_mixture_empirical")

def current_rows(board,starts,teams,date):
    target=pd.Timestamp(date)
    for d in (starts,teams):
        if pd.to_datetime(d.date).ge(target).any():raise ValueError("Future goalie history")
    keys=["date","game","goalie_id","line"]
    if board.duplicated(keys).any() or not board.date.eq(date).all():raise ValueError("Invalid locked goalie board")
    rows=[]
    for r in board.itertuples():
        gid=str(r.goalie_id)
        if not gid.isdigit() or not np.isfinite(r.line) or r.line%1!=.5:raise ValueError("Unsupported goalie identity or line")
        a,h=r.game.split("@")
        if r.team not in (a,h) or r.opponent!=(a if r.team==h else h):raise ValueError("Wrong goalie opponent")
        own=recent_team(teams,r.team,target);opp=recent_team(teams,r.opponent,target)
        prior=starts[starts.goalie_id.astype(str).eq(gid)]
        gr=recent_goalie(starts,gid,target)
        rows.append(dict(date=target,is_home=int(r.team==h),rest_rebuilt=gr["days_rest"],starts7_rebuilt=gr["starts_last_7d"],
            prior_starts=len(prior),short_rate_prior=(prior.toi_seconds.lt(3000).sum()+1)/(len(prior)+20),
            **{k:v for k,v in own.items() if k.startswith("team_")},
            **{"opponent_"+k:v for k,v in opp.items() if not k.startswith("team_")},
            **{k:v for k,v in gr.items() if k.startswith(("goalie_","save_pct"))}))
    x=pd.DataFrame(rows)
    if set(FEATURES)-set(x):raise ValueError("Missing pregame features")
    return x

def build(board,starts,teams,date):
    # Match the completed benchmark training and calibration windows exactly.
    historical=prep(starts[pd.to_datetime(starts.date)<pd.Timestamp("2025-07-01")].copy())
    bundle=fit(historical[historical.season.isin(["20222023","20232024"])],historical[historical.season.eq("20242025")])
    b=board.reset_index(drop=True)
    x=current_rows(b,starts,teams,date)
    preds,risk=predict(bundle,x,b.line)
    rows=[]
    for i,r in b.iterrows():
        for name in MODELS:
            o=preds[name];p=float(o["prob"][float(r.line)][i])
            sides=[(s,price_fields(q,int(r[odds]),.04)) for s,q,odds in [("Over",p,"over_odds"),("Under",1-p,"under_odds")]]
            side,fields=max(sides,key=lambda item:item[1]["expected_roi"])
            rows.append(dict(date=date,game=r.game,goalie_id=str(r.goalie_id),goalie_name=r.goalie_name,team=r.team,line=r.line,
                model=name,over_probability=p,expected_saves=float(o["saves"][i]),expected_shots=float(o["shots"][i]),
                short_risk=float(risk[i]),selection=side,**fields))
    return pd.DataFrame(rows)
