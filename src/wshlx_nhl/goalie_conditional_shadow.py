"""Goalie conditional residual calibration and shot interaction research.
Fixed architecture, chronological training/calibration, no official changes.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor,LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from .goalie_workload_challenger import FEATURES,LINES,prep,residual_cdf
from .goalie_fatigue_shadow import load_features
from .atg_game_shadow import score

INTERACTIONS=["shot_product","shot_difference_abs","home_opp_shots","home_team_shots"]
WEIGHT=200.0

def enrich(d):
    d=d.copy()
    a=d.team_shots_against_r20;b=d.opponent_shots_for_r20
    d["shot_product"]=(a-30)*(b-30)
    d["shot_difference_abs"]=(a-b).abs()
    d["home_opp_shots"]=d.is_home*(b-30)
    d["home_team_shots"]=d.is_home*(a-30)
    return d

def fit_pair(train,cols):
    sh=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),PoissonRegressor(alpha=.3,max_iter=500))
    sh.fit(train[cols],train.shots_against)
    rate=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    rate.fit(pd.concat([train[cols],train[cols]],ignore_index=True),np.r_[np.ones(len(train)),np.zeros(len(train))],logisticregression__sample_weight=np.r_[train.saves,train.shots_against-train.saves])
    return sh,rate

def components(pair,x,cols):
    sh=pair[0].predict(x[cols]);return sh,sh*pair[1].predict_proba(x[cols])[:,1]

def pooled(res,mu,groups_cal,groups_test,line):
    """Shrink conditional empirical survival to global; weights fixed before evaluation."""
    res=np.asarray(res);mu=np.asarray(mu);gc=np.asarray(groups_cal);gt=np.asarray(groups_test)
    p=residual_cdf(res,mu,line);bias=np.full(len(mu),res.mean())
    for key in np.unique(gt):
        v=res[gc==key];idx=gt==key
        if not len(v):continue
        w=len(v)/(len(v)+WEIGHT)
        p[idx]=(1-w)*p[idx]+w*residual_cdf(v,mu[idx],line)
        bias[idx]=(1-w)*res.mean()+w*v.mean()
    return p,bias

def groups(x,sh,cut):
    # Groups are exclusively pregame variables; actual short starts only used in diagnostics.
    return np.asarray(x.is_home,dtype=int)*3+np.digitize(sh,cut)

def evaluate(starts,teams,apps):
    d=enrich(prep(starts)).reset_index(drop=True)
    load=load_features(d,apps,teams)
    for c in ["appearance_rest","minutes_7d","team_rest","opponent_rest"]:d[c]=load[c]
    train=d[d.season.isin(["20222023","20232024"])];cal=d[d.season.eq("20242025")]
    models={name:fit_pair(train,cols) for name,cols in [("base",FEATURES),("interaction",FEATURES+INTERACTIONS)]}
    rows=[];sub=[];line_rows=[]
    for season in ["20252026","20262027"]:
        x=d[d.season.eq(season)].copy()
        assert train.date.max()<cal.date.min()<=cal.date.max()<x.date.min()
        for label,cols,conditional in [("base",FEATURES,False),("interaction",FEATURES+INTERACTIONS,False),("conditional_residual",FEATURES,True),("interaction_conditional",FEATURES+INTERACTIONS,True)]:
            pair=models["interaction" if label.startswith("interaction") else "base"]
            cs,cv=components(pair,cal,cols);sh,sv=components(pair,x,cols)
            rs=np.asarray(cal.shots_against-cs);rv=np.asarray(cal.saves-cv)
            cut=np.quantile(cs,[1/3,2/3]);gc=groups(cal,cs,cut);gt=groups(x,sh,cut)
            ps={}
            for l in LINES:
                if conditional:
                    ps[l],bias=pooled(rv,sv,gc,gt,l)
                    _,shot_bias=pooled(rs,sh,gc,gt,l)
                else:
                    ps[l]=residual_cdf(rv,sv,l);bias=rv.mean();shot_bias=rs.mean()
            sh=sh+shot_bias;sv=sv+bias
            metrics=[score(x.saves.gt(l),p) for l,p in ps.items()]
            rows.append(dict(season=season,model=label,n=len(x),shot_mae=float(np.abs(sh-x.shots_against).mean()),save_mae=float(np.abs(sv-x.saves).mean()),mean_brier=float(np.mean([m["brier"] for m in metrics])),mean_log_loss=float(np.mean([m["log_loss"] for m in metrics]))))
            for l,m in zip(LINES,metrics):line_rows.append(dict(season=season,model=label,line=l,**m))
            masks={"home":x.is_home.eq(1),"away":x.is_home.eq(0),"short_actual":x.short.eq(1),"full_actual":x.short.eq(0),"team_back_to_back":x.team_rest.eq(1),"opponent_back_to_back":x.opponent_rest.eq(1),"appearance_back_to_back":x.appearance_rest.eq(1),"high_minutes_7d":x.minutes_7d.ge(180),"high_opp_shots":x.opponent_shots_for_r20.ge(32),"low_opp_shots":x.opponent_shots_for_r20.le(28)}
            for group,z in masks.items():
                if not z.any():continue
                sub.append(dict(season=season,model=label,group=group,n=int(z.sum()),save_bias=float((sv[z]-x.saves[z]).mean()),save_mae=float(np.abs(sv[z]-x.saves[z]).mean()),mean_brier=float(np.mean([np.mean((p[z]-x.saves[z].gt(l))**2) for l,p in ps.items()]))))
    return pd.DataFrame(rows),pd.DataFrame(sub),pd.DataFrame(line_rows)
