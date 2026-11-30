"""Chronological goalie workload research. No official model changes."""
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import PoissonRegressor, LogisticRegression
from sklearn.ensemble import HistGradientBoostingRegressor
from .goalie_short_shadow import prepare,FEATURES as SHORT_FEATURES
from .atg_game_shadow import score

FEATURES=SHORT_FEATURES+["team_shots_against_r20","opponent_shots_for_r20","goalie_shots_against_r20","save_pct_r20"]
LINES=[19.5,22.5,25.5,28.5,31.5]
NAMES=["poisson_empirical","boosted_empirical","short_mixture_empirical"]

def prep(raw):
    d=prepare(raw)
    if not d.starter_flag.eq(True).all():raise ValueError("Unverified starter")
    if d.days_rest.ne(d.rest_rebuilt).any() or d.starts_last_7d.ne(d.starts7_rebuilt).any():
        raise ValueError("Archive rest disagrees with lagged reconstruction")
    return d

def model(kind,target,d):
    if kind=="poisson":
        m=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),PoissonRegressor(alpha=.3,max_iter=500))
    else:
        m=HistGradientBoostingRegressor(loss="poisson",max_iter=150,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=40,l2_regularization=3,early_stopping=False,random_state=42)
    m.fit(d[FEATURES],d[target])
    return m

def fit_rate(d):
    # Weighted binomial logistic fit using two rows per observed start.
    x=pd.concat([d[FEATURES],d[FEATURES]],ignore_index=True)
    y=np.r_[np.ones(len(d)),np.zeros(len(d))]
    w=np.r_[d.saves,d.shots_against-d.saves]
    m=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    m.fit(x,y,logisticregression__sample_weight=w)
    return m

def residual_cdf(residuals,mu,line):
    r=np.sort(np.asarray(residuals,dtype=float))
    if not len(r) or not np.isfinite(r).all():raise ValueError("Invalid calibration residuals")
    return 1-np.searchsorted(r,line-np.asarray(mu),side="right")/len(r)

def logit(p):
    p=np.clip(p,1e-6,1-1e-6);return np.log(p/(1-p)).reshape(-1,1)

def fit(train,cal):
    if train.date.max()>=cal.date.min():raise ValueError("Nonchronological fit")
    rate=fit_rate(train)
    risk=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    risk.fit(train[FEATURES],train.short)
    calibrator=LogisticRegression(C=1000,max_iter=500)
    calibrator.fit(logit(risk.predict_proba(cal[FEATURES])[:,1]),cal.short)
    fits={"poisson":model("poisson","shots_against",train),"boosted":model("boosted","shots_against",train)}
    for k,v in [("short",1),("full",0)]:
        fits[k]=model("poisson","shots_against",train[train.short.eq(v)])
    res={}
    for k,m in fits.items():
        z=cal if k in ("poisson","boosted") else cal[cal.short.eq(int(k=="short"))]
        sh=m.predict(z[FEATURES]);sv=rate.predict_proba(z[FEATURES])[:,1]
        res[k]={"shots":np.asarray(z.shots_against-sh),"saves":np.asarray(z.saves-sh*sv)}
    return dict(fits=fits,rate=rate,risk=risk,calibrator=calibrator,residuals=res,train_end=str(train.date.max().date()),cal_end=str(cal.date.max().date()))

def predict(bundle,x,lines=None):
    lines=LINES if lines is None else sorted(set(float(l) for l in lines))
    if not lines or any(not np.isfinite(l) or l<0 or l%1!=.5 for l in lines):raise ValueError('Unsupported save line')
    if pd.Timestamp(bundle["cal_end"])>=x.date.min():raise ValueError("Test overlaps calibration")
    rate=bundle["rate"].predict_proba(x[FEATURES])[:,1]
    risk=bundle["calibrator"].predict_proba(logit(bundle["risk"].predict_proba(x[FEATURES])[:,1]))[:,1]
    components={}
    for k,m in bundle["fits"].items():
        sh=m.predict(x[FEATURES]);sv=sh*rate;r=bundle["residuals"][k]
        # Same conditional empirical residual distribution used for means and O/U.
        components[k]={"shots":np.maximum(0,sh+r["shots"].mean()),"saves":np.maximum(0,sv+r["saves"].mean()),"prob":{l:residual_cdf(r["saves"],sv,l) for l in lines}}
    out={}
    for name,k in zip(NAMES[:2],["poisson","boosted"]):out[name]=components[k]
    s,f=components["short"],components["full"]
    out[NAMES[2]]={"shots":risk*s["shots"]+(1-risk)*f["shots"],"saves":risk*s["saves"]+(1-risk)*f["saves"],"prob":{l:risk*s["prob"][l]+(1-risk)*f["prob"][l] for l in lines}}
    return out,risk

def benchmark(d):
    # Fixed development seasons, separate calibration season, two already
    # observed historical diagnostic seasons. No held-out model selection.
    train=d[d.season.isin(["20222023","20232024"])]
    cal=d[d.season.eq("20242025")]
    b=fit(train,cal); rows=[];counts=[];risks=[]
    for season in ["20252026","20262027"]:
        x=d[d.season.eq(season)]
        out,risk=predict(b,x)
        risks.append(dict(season=season,**score(x.short,risk)))
        for name,o in out.items():
            for group,z in [("all",np.ones(len(x),dtype=bool)),("short",x.short.eq(1).to_numpy()),("full",x.short.eq(0).to_numpy())]:
                if not z.any():continue
                counts.append(dict(season=season,model=name,group=group,n=int(z.sum()),shot_mae=float(np.abs(o["shots"][z]-x.shots_against.to_numpy()[z]).mean()),save_mae=float(np.abs(o["saves"][z]-x.saves.to_numpy()[z]).mean()),shot_bias=float((o["shots"][z]-x.shots_against.to_numpy()[z]).mean()),save_bias=float((o["saves"][z]-x.saves.to_numpy()[z]).mean())))
            for l,p in o["prob"].items():rows.append(dict(season=season,model=name,line=l,**score(x.saves.gt(l),p)))
    return pd.DataFrame(counts),pd.DataFrame(rows),pd.DataFrame(risks),b
