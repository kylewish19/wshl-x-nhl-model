"""Strictly lagged calendar-day workload ablation. Research-only."""
import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor,LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from .goalie_workload_challenger import FEATURES,LINES,prep,residual_cdf
from .atg_game_shadow import score

WINDOWS=(2,7,14)
LOAD=["appearance_rest"]+[f"{metric}_{days}d" for days in WINDOWS for metric in ("minutes","shots","appearances")]
SCHEDULE=["team_rest","opponent_rest"]+[f"{side}_games_{n}d" for side in ("team","opponent") for n in (3,7,14)]

def history_index(d,key,cols):
    d=d.copy();d["date"]=pd.to_datetime(d.date).dt.normalize()
    out={}
    for k,x in d.sort_values("date").groupby(key):
        days=x.date.to_numpy(dtype="datetime64[D]").astype("int64")
        vals=x[cols].to_numpy(float)
        out[str(k)]=(days,np.vstack([np.zeros(len(cols)),np.cumsum(vals,axis=0)]))
    return out

def query(index,key,day,windows):
    if str(key) not in index:return np.nan,[np.zeros(3) for _ in windows]
    dates,c=index[str(key)];end=np.searchsorted(dates,day,side="left")
    rest=min(30,day-dates[end-1]) if end else np.nan
    return rest,[c[end]-c[np.searchsorted(dates,day-n,side="left")] for n in windows]

def load_features(starts,appearances,teams):
    a=appearances.copy();a["minutes"]=a.toi_seconds/60;a["count"]=1.
    t=teams.copy();t["count"]=1.
    ai=history_index(a,"goalie_id",["minutes","shots_against","count"])
    ti=history_index(t,"team",["count","count","count"])
    rows=[]
    for r in starts.itertuples():
        day=int(np.datetime64(pd.Timestamp(r.date).date(),"D").astype("int64"))
        rest,values=query(ai,r.goalie_id,day,WINDOWS)
        row={"appearance_rest":rest}
        for n,v in zip(WINDOWS,values):row.update({f"minutes_{n}d":v[0],f"shots_{n}d":v[1],f"appearances_{n}d":v[2]})
        for side in ("team","opponent"):
            rest,values=query(ti,getattr(r,side),day,(3,7,14));row[side+"_rest"]=rest
            for n,v in zip((3,7,14),values):row[f"{side}_games_{n}d"]=v[0]
        rows.append(row)
    return pd.DataFrame(rows,index=starts.index)

def fit_predict(train,cal,test,features):
    if not train.date.max()<cal.date.min()<=cal.date.max()<test.date.min():raise ValueError("Chronology")
    shot=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),PoissonRegressor(alpha=.3,max_iter=500))
    shot.fit(train[features],train.shots_against)
    rate=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    rate.fit(pd.concat([train[features],train[features]],ignore_index=True),np.r_[np.ones(len(train)),np.zeros(len(train))],logisticregression__sample_weight=np.r_[train.saves,train.shots_against-train.saves])
    def predict(x):
        sh=shot.predict(x[features]);return sh,sh*rate.predict_proba(x[features])[:,1]
    cs,cv=predict(cal);rs=np.asarray(cal.shots_against-cs);rv=np.asarray(cal.saves-cv)
    sh,sv=predict(test)
    return sh+rs.mean(),sv+rv.mean(),{l:residual_cdf(rv,sv,l) for l in LINES}

def benchmark(starts,teams,appearances=None):
    d=prep(starts).reset_index(drop=True)
    st=load_features(d,d,teams)
    for c in LOAD+SCHEDULE:d["start_"+c]=st[c]
    models={"base":FEATURES,"team_schedule":FEATURES+["start_"+c for c in SCHEDULE],"starter_workload":FEATURES+["start_"+c for c in LOAD+SCHEDULE]}
    if appearances is not None:
        a=load_features(d,appearances,teams)
        for c in LOAD:d["all_"+c]=a[c]
        models["all_appearance_workload"]=FEATURES+["all_"+c for c in LOAD]+["start_"+c for c in SCHEDULE]
    train=d[d.season.isin(["20222023","20232024"])];cal=d[d.season.eq("20242025")]
    rows=[];details=[]
    for season in ["20252026","20262027"]:
        x=d[d.season.eq(season)]
        for name,cols in models.items():
            sh,sv,ps=fit_predict(train,cal,x,cols)
            scores=[score(x.saves.gt(l),p) for l,p in ps.items()]
            rows.append(dict(season=season,model=name,n=len(x),shot_mae=float(np.abs(sh-x.shots_against).mean()),save_mae=float(np.abs(sv-x.saves).mean()),mean_brier=float(np.mean([s["brier"] for s in scores])),mean_log_loss=float(np.mean([s["log_loss"] for s in scores])),mean_auc=float(np.mean([s["auc"] for s in scores]))))
            for l,p in ps.items():details.append(dict(season=season,model=name,line=l,**score(x.saves.gt(l),p)))
    return pd.DataFrame(rows),pd.DataFrame(details)
