"""Development-only chronological travel ablation; no observed holdout reuse."""
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge, LogisticRegression
from .goalie_workload_challenger import FEATURES,prep
from .goalie_count_distribution_shadow import paired_interval

DEVELOPMENT=("20222023","20232024")
KEYS=["season","game_id","team"]
TRAVEL=["incoming_distance_km","incoming_eastward_hours","incoming_westward_hours","distance_km_7d","absolute_timezone_hours_7d","games_7d"]
EXTRA=["calendar_back_to_back","opponent_calendar_back_to_back","b2b_distance","b2b_clock_shift","opponent_b2b_distance","opponent_b2b_clock_shift"]
TEAM_BASE=["is_home"]+[f"{side}_{stat}_r20" for side in ("own","opp") for stat in ("shots_for","shots_against","goals_for","goals_against")]
TRAVEL_COLS=TRAVEL+["opponent_"+c for c in TRAVEL]+EXTRA

def prepare(teams,starts,travel):
    t=teams.copy()
    for x in (t,travel):x["season"]=x.season.astype(str)
    t["date"]=pd.to_datetime(t.date)
    t=t.sort_values(["team","date","game_id"])
    if t.duplicated(KEYS).any() or travel.duplicated(KEYS).any():raise ValueError("Duplicate source")
    for col in ("shots_for","shots_against","goals_for","goals_against"):
        t["own_"+col+"_r20"]=t.groupby("team")[col].transform(lambda s:s.shift().rolling(20,min_periods=1).mean())
    own=[c for c in TEAM_BASE if c.startswith("own_")]
    opp=t[KEYS+own].rename(columns={"team":"opponent",**{c:c.replace("own_","opp_",1) for c in own}})
    t=t.merge(opp,on=["season","game_id","opponent"],validate="one_to_one")
    g=prep(starts)
    g["season"]=g.season.astype(str)
    goaliecols=[c for c in FEATURES if c not in t]
    g=g[KEYS+goaliecols+["saves","shots_against"]].rename(columns={"shots_against":"starter_shots"})
    t=t.merge(g,on=KEYS,validate="one_to_one")
    v=travel[KEYS+["date","opponent","is_home","window_7d_complete","opponent_window_7d_complete"]+TRAVEL+["opponent_"+c for c in TRAVEL]+["calendar_back_to_back","opponent_calendar_back_to_back"]].copy()
    v["date"]=pd.to_datetime(v.date)
    d=t.merge(v,on=KEYS+["date","opponent","is_home"],validate="one_to_one")
    if len(d)!=len(t) or len(d)!=len(travel):raise ValueError("Incomplete match")
    d=d[d.season.isin(DEVELOPMENT)].copy()
    d=d[d.window_7d_complete & d.opponent_window_7d_complete].copy()
    for side in ("","opponent_"):
        b=d[side+"calendar_back_to_back"].astype(float)
        d[side+"b2b_distance"]=b*d[side+"incoming_distance_km"]
        d[side+"b2b_clock_shift"]=b*(d[side+"incoming_eastward_hours"]+d[side+"incoming_westward_hours"])
        d[side+"calendar_back_to_back"]=b
    if not np.isfinite(d[TRAVEL_COLS].to_numpy(float)).all():raise ValueError("Missing complete travel value")
    if not d.groupby(["season","game_id"]).size().eq(2).all():raise ValueError("Incomplete game pairs")
    d["margin"]=d.goals_for-d.goals_against
    d["total_goals"]=d.goals_for+d.goals_against
    d["win"]=d.margin.gt(0).astype(int)
    return d

def pipeline(binary):
    return make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(C=.1,max_iter=500) if binary else Ridge(alpha=100.))

def evaluate(d):
    train=d[d.season.eq(DEVELOPMENT[0])]
    test=d[d.season.eq(DEVELOPMENT[1])]
    if train.date.max()>=test.date.min():raise ValueError("Chronology")
    metrics=[];groups=[]
    # Home rows only for game-level targets; both team rows for team/goalie targets.
    for target,base,home,binary in [("saves",FEATURES,False,False),("starter_shots",FEATURES,False,False),("shots_for",TEAM_BASE,False,False),("goals_for",TEAM_BASE,False,False),("total_goals",TEAM_BASE,True,False),("margin",TEAM_BASE,True,False),("win",TEAM_BASE,True,True)]:
        a=train[train.is_home.eq(1)] if home else train
        b=test[test.is_home.eq(1)] if home else test
        y=b[target].to_numpy(float);losses={}
        for name,cols in [("baseline",base),("travel",base+TRAVEL_COLS)]:
            m=pipeline(binary).fit(a[cols],a[target])
            pred=m.predict_proba(b[cols])[:,1] if binary else m.predict(b[cols])
            losses[name]=(pred-y)**2 if binary else np.abs(pred-y)
            metrics.append(dict(target=target,model=name,n_train=len(a),n_test=len(b),metric="brier" if binary else "mae",loss=float(losses[name].mean()),bias=float((pred-y).mean())))
            if name=="baseline":
                for label,mask in [("all",np.ones(len(b),bool)),("b2b",b.calendar_back_to_back.eq(1)),("not_b2b",b.calendar_back_to_back.eq(0)),("b2b_1000km_plus",b.calendar_back_to_back.eq(1)&b.incoming_distance_km.ge(1000)),("eastward",b.incoming_eastward_hours.gt(0)),("westward",b.incoming_westward_hours.gt(0)),("no_clock_shift",(b.incoming_eastward_hours+b.incoming_westward_hours).eq(0))]:
                    z=np.asarray(mask,bool)
                    if z.any():groups.append(dict(target=target,group=label,n=int(z.sum()),actual=float(y[z].mean()),predicted=float(pred[z].mean()),actual_minus_pred=float((y[z]-pred[z]).mean())))
        delta=losses["travel"]-losses["baseline"]
        lo,hi=paired_interval(delta,b.game_id)
        metrics[-1].update(delta=float(delta.mean()),ci_low=lo,ci_high=hi)
    return pd.DataFrame(metrics),pd.DataFrame(groups)
