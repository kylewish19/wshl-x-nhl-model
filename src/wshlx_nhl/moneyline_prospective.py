"""Build one row per clean locked game for future calibration, not selected-only picks."""
import numpy as np
import pandas as pd
from .odds import american_to_implied

COLUMNS=["date","game","home_team","away_team","source_run_id","source_artifact_id","source_upload_utc","home_odds","away_odds","official_home_probability","no_vig_home_probability","market_shrink_50","home_win","home_margin","source_cohort"]

def rows(candidates,finals,meta,lock,team_names):
    date=lock["date"]
    if lock["status"]!="PREGAME_PENDING_ARTIFACT_VERIFICATION" or pd.Timestamp(meta["created_at"])>=pd.Timestamp(lock["first_puck_utc"]):
        raise ValueError("Nonpregame moneyline source")
    c=candidates[candidates.market.eq("moneyline")&candidates.active.eq(1)].copy()
    if not c.date.eq(date).all() or not finals.date.eq(date).all() or finals.game.duplicated().any():
        raise ValueError("Invalid moneyline date/final identity")
    if set(c.game)!=set(finals.game) or c.duplicated(["game","selection"]).any():
        raise ValueError("Incomplete moneyline board")
    rows=[]
    for game,g in c.groupby("game"):
        a,h=game.split("@")
        if len(g)!=2 or set(g.selection)!={team_names[a],team_names[h]} or not g.model_probability.between(0,1).all() or not np.isclose(g.model_probability.sum(),1,rtol=0,atol=1e-9) or not g.odds_american.abs().ge(100).all():
            raise ValueError("Invalid paired moneyline: "+game)
        home=g[g.selection.eq(team_names[h])].iloc[0];away=g[g.selection.eq(team_names[a])].iloc[0]
        margin=finals.loc[finals.game.eq(game),"home_margin"].iloc[0]
        if not np.isfinite(margin) or margin==0 or int(margin)!=margin:raise ValueError("Invalid final margin")
        ph=float(home.model_probability)
        ih,ia=[american_to_implied(v) for v in (home.odds_american,away.odds_american)]
        nv=ih/(ih+ia)
        rows.append([date,game,h,a,meta["workflow_run"]["id"],meta["id"],meta["created_at"],int(home.odds_american),int(away.odds_american),ph,nv,(ph+nv)/2,int(margin>0),int(margin),"CLEAN_CORE_PREGAME"])
    return pd.DataFrame(rows,columns=COLUMNS)

def append(prior,new,historical):
    for d in (prior,new):
        if list(d.columns)!=COLUMNS or not d.source_cohort.eq("CLEAN_CORE_PREGAME").all() or d.duplicated(["date","game"]).any():raise ValueError("Invalid prospective moneyline ledger")
    if set(new.date)&(set(prior.date)|set(historical.date)):raise ValueError("Previously recorded moneyline slate")
    if len(prior) and len(new) and new.date.min()<=prior.date.max():raise ValueError("Nonchronological prospective ledger")
    if len(historical) and len(new) and new.date.min()<=historical.date.max():raise ValueError("Overlapping diagnostic cohort")
    return pd.concat([prior,new],ignore_index=True)
