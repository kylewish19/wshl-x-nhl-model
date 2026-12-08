"""Research only: forecast team shot volume, then starter exposure and save rate.

All features are strictly dated before the target. Fixed development/calibration
windows; no sportsbook prices enter fitting. No changes to original models.
"""
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import PoissonRegressor, LogisticRegression
from .goalie_workload_challenger import FEATURES, fit_rate, residual_cdf
from .goalie_fatigue_shadow import load_features, SCHEDULE, LOAD

PACE=["shoot_home","attack_sf5","attack_sf20","defense_sa5","defense_sa20",
      "attack_pace20","defense_pace20","attack_net20","defense_net20"]
SCHED=["attack_rest","defense_rest","attack_games7","defense_games7",
       "attack_games14","defense_games14"]
EXPOSURE=FEATURES+["load_"+c for c in LOAD+SCHEDULE]
MODELS=("team_pace","team_pace_schedule")
LINES=[19.5,22.5,25.5,28.5,31.5]

def pace_features(history,board):
    h=history.copy();h["date"]=pd.to_datetime(h.date).dt.normalize()
    if h.duplicated(["date","team"]).any() or h.duplicated(["game_id","team"]).any():
        raise ValueError("Duplicate team history")
    if h[["shots_for","shots_against"]].isna().any().any() or h[["shots_for","shots_against"]].lt(0).any().any():
        raise ValueError("Invalid team shot counts")
    b=board.copy();b["date"]=pd.to_datetime(b.date).dt.normalize()
    if b.duplicated(["date","team"]).any() or b.team.eq(b.opponent).any() or not b.is_home.isin([0,1]).all():
        raise ValueError("Invalid team target")
    index={}
    for k,z in h.sort_values("date").groupby("team"):
        days=z.date.to_numpy(dtype="datetime64[D]").astype("int64")
        v=z[["shots_for","shots_against"]].to_numpy(float)
        index[k]=(days,np.vstack([np.zeros(2),np.cumsum(v,axis=0)]))
    def query(k,day):
        if k not in index:return [np.nan]*4+[np.nan,0,0]
        dates,s=index[k];i=np.searchsorted(dates,day,side="left")
        def avg(n):
            j=max(0,i-n);return (s[i]-s[j])/(i-j) if i>j else np.full(2,np.nan)
        a=avg(5);z=avg(20)
        return [a[0],a[1],z[0],z[1],min(30,day-dates[i-1]) if i else np.nan,
                i-np.searchsorted(dates,day-7,side="left"),i-np.searchsorted(dates,day-14,side="left")]
    rows=[]
    for r in b.itertuples():
        day=int(np.datetime64(r.date.date(),"D").astype("int64"))
        a=query(r.team,day);d=query(r.opponent,day)
        rows.append([r.is_home,a[0],a[2],d[1],d[3],a[2]+a[3],d[2]+d[3],a[2]-a[3],d[2]-d[3],
                     a[4],d[4],a[5],d[5],a[6],d[6]])
    return pd.DataFrame(rows,index=board.index,columns=PACE+SCHED)

def goalie_features(starts,history,teams):
    d=starts.copy()
    shooting=d[["date","team","opponent","is_home"]].copy()
    shooting[["team","opponent"]]=shooting[["opponent","team"]].to_numpy()
    shooting["is_home"]=1-shooting.is_home
    f=pace_features(teams,shooting)
    loads=load_features(d,history,teams).add_prefix("load_")
    return pd.concat([d,f,loads],axis=1)

def train_bundle(team_train,goalie_train,team_cal,goalie_cal):
    if not max(team_train.date.max(),goalie_train.date.max())<min(team_cal.date.min(),goalie_cal.date.min()):
        raise ValueError("Nonchronological fit")
    fits={}
    for name,cols in zip(MODELS,[PACE,PACE+SCHED]):
        shot=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),PoissonRegressor(alpha=.3,max_iter=500))
        shot.fit(team_train[cols],team_train.shots_for)
        fits[name]=(shot,cols)
    # Fraction of team opponent shots actually faced by this starting goalie.
    # A separate exposure model can learn early exits, without leaking actual TOI.
    x=goalie_train[EXPOSURE]
    n=goalie_train.team_shots_total.to_numpy(float);s=goalie_train.shots_against.to_numpy(float)
    if np.any(s>n) or np.any(s<0):raise ValueError("Invalid starter exposure")
    share=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    share.fit(pd.concat([x,x],ignore_index=True),np.r_[np.ones(len(x)),np.zeros(len(x))],
              logisticregression__sample_weight=np.r_[s,n-s])
    rate=fit_rate(goalie_train)
    b={"fits":fits,"share":share,"rate":rate,"cal_end":str(goalie_cal.date.max().date()),"residuals":{}}
    for name in MODELS:
        sh,sv=components(b,goalie_cal,name)
        b["residuals"][name]={"shots":np.asarray(goalie_cal.shots_against-sh),"saves":np.asarray(goalie_cal.saves-sv)}
    return b

def components(bundle,x,name):
    m,cols=bundle["fits"][name]
    sh=m.predict(x[cols])*bundle["share"].predict_proba(x[EXPOSURE])[:,1]
    return sh,sh*bundle["rate"].predict_proba(x[FEATURES])[:,1]

def predict(bundle,x,lines=None):
    if x.empty or pd.Timestamp(bundle["cal_end"])>=pd.to_datetime(x.date).min():raise ValueError("Overlapping prediction dates")
    lines=LINES if lines is None else sorted(set(float(l) for l in lines))
    if not lines or any(not np.isfinite(l) or l<0 or l%1!=.5 for l in lines):raise ValueError("Invalid lines")
    out={}
    for name in MODELS:
        sh,sv=components(bundle,x,name);r=bundle["residuals"][name]
        sh=np.maximum(0,sh+r["shots"].mean())
        out[name]={"shots":sh,"saves":np.maximum(0,sv+r["saves"].mean()),
                   "prob":{l:residual_cdf(r["saves"],sv,l) for l in lines}}
    return out
