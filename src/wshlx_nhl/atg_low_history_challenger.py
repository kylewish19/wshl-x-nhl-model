"""Fixed low-history ATG research model. No official fallback replacement."""
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from .atg_game_shadow import FEATURES

def prior_season_gp(raw, features):
    d=raw.copy();d["season"]=d.season.astype(str)
    if d.duplicated(["game_id","player_id"]).any():raise ValueError("Duplicate player history")
    q=d.groupby(["season","player_id"]).size().rename("previous_season_gp").reset_index()
    q["season"]=(q.season.astype(int)+10001).astype(str)
    x=features.copy();x["season"]=x.season.astype(str)
    x=x.merge(q,on=["season","player_id"],how="left",validate="many_to_one")
    x["previous_season_gp"]=x.previous_season_gp.fillna(0).astype(int)
    return x

def fit(train,cal):
    train=train[train.previous_season_gp.lt(10)];cal=cal[cal.previous_season_gp.lt(10)]
    if min(len(train),len(cal))==0 or train.date.max()>=cal.date.min():raise ValueError("Chronology or cohort")
    m=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    m.fit(train[FEATURES],train.target)
    c=LogisticRegression(C=1000,max_iter=500)
    c.fit(logit(m.predict_proba(cal[FEATURES])[:,1]),cal.target)
    return {"model":m,"calibrator":c,"cal_end":str(cal.date.max().date()),"train_rows":len(train),"cal_rows":len(cal)}

def logit(p):
    p=np.clip(p,1e-6,1-1e-6)
    return np.log(p/(1-p)).reshape(-1,1)

def predict(bundle,x):
    if x.empty:return np.array([])
    if pd.Timestamp(bundle["cal_end"])>=pd.to_datetime(x.date).min():raise ValueError("Overlap")
    return bundle["calibrator"].predict_proba(logit(bundle["model"].predict_proba(x[FEATURES])[:,1]))[:,1]
