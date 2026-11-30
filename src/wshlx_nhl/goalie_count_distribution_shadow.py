"""Fixed save-count distributions, risk controls and paired game-cluster uncertainty.
Historical diagnostics only. No tuning against evaluation seasons.
"""
import numpy as np
import pandas as pd
from scipy.stats import poisson, nbinom
from .goalie_workload_challenger import FEATURES, LINES, prep, fit, predict
from .atg_game_shadow import score

GRID=np.arange(0,81)
MODELS=("single_empirical","single_nb","constant_empirical_mixture","learned_empirical_mixture","learned_nb_mixture")

def empirical_pmf(mu,res):
    # Round the translated calibration residuals to counts (half ties down), with endpoint tails.
    mu=np.asarray(mu,float);res=np.asarray(res,float)
    if not len(res) or not np.isfinite(res).all() or not np.isfinite(mu).all():raise ValueError("Invalid residual distribution")
    r=np.sort(res)
    cdf=np.searchsorted(r,GRID[:-1][None,:]+.5-mu[:,None],side="right")/len(r)
    return np.diff(np.c_[np.zeros(len(mu)),cdf,np.ones(len(mu))],axis=1)

def nb_pmf(mu,alpha):
    mu=np.maximum(np.asarray(mu,float),1e-8)
    if not np.isfinite(mu).all() or not np.isfinite(alpha) or alpha<0:raise ValueError("Invalid count parameters")
    cdf=poisson.cdf(GRID[:-1][None,:],mu[:,None]) if alpha<1e-8 else nbinom.cdf(GRID[:-1][None,:],1/alpha,1/(1+alpha*mu[:,None]))
    return np.diff(np.c_[np.zeros(len(mu)),cdf,np.ones(len(mu))],axis=1)

def dispersion(y,mu):
    return max(0.,float(np.sum((np.asarray(y)-mu)**2-y)/max(np.sum(mu**2),1e-8)))

def mix(short,full,risk):
    risk=np.asarray(risk,float)
    if not np.isfinite(risk).all() or ((risk<0)|(risk>1)).any():raise ValueError("Invalid mixture weights")
    return risk[:,None]*short+(1-risk[:,None])*full

def fit_distribution(train,cal):
    b=fit(train,cal)
    params={}
    for k in ("poisson","short","full"):
        z=cal if k=="poisson" else cal[cal.short.eq(int(k=="short"))]
        sh=b["fits"][k].predict(z[FEATURES])
        mu=sh*b["rate"].predict_proba(z[FEATURES])[:,1]
        bias=float(b["residuals"][k]["saves"].mean())
        params[k]={"bias":bias,"alpha":dispersion(z.saves.to_numpy(),np.maximum(mu+bias,1e-8))}
    return b,params,float(cal.short.mean())

def distributions(b,params,prior,x):
    _,risk=predict(b,x)
    rate=b["rate"].predict_proba(x[FEATURES])[:,1]
    emp={};nb={}
    for k in ("poisson","short","full"):
        mu=b["fits"][k].predict(x[FEATURES])*rate
        emp[k]=empirical_pmf(mu,b["residuals"][k]["saves"])
        nb[k]=nb_pmf(mu+params[k]["bias"],params[k]["alpha"])
    return dict(single_empirical=emp["poisson"],single_nb=nb["poisson"],
                constant_empirical_mixture=mix(emp["short"],emp["full"],np.full(len(x),prior)),
                learned_empirical_mixture=mix(emp["short"],emp["full"],risk),
                learned_nb_mixture=mix(nb["short"],nb["full"],risk)),risk

def paired_interval(diff,game_ids,n=2000):
    # Resample game clusters, keeping both goalies and all five lines together.
    d=pd.DataFrame({"delta":diff,"game":game_ids}).groupby("game").delta.agg(["sum","count"])
    if len(d)<2:raise ValueError("Too few game clusters")
    rng=np.random.default_rng(20261129)
    idx=rng.integers(0,len(d),size=(n,len(d)))
    estimates=d["sum"].to_numpy()[idx].sum(axis=1)/d["count"].to_numpy()[idx].sum(axis=1)
    return float(np.quantile(estimates,.025)),float(np.quantile(estimates,.975))

def benchmark(raw):
    d=prep(raw)
    train=d[d.season.isin(["20222023","20232024"])]
    cal=d[d.season.eq("20242025")]
    b,params,prior=fit_distribution(train,cal)
    rows=[];risk_rows=[];lines=[];intervals=[]
    for season in ("20252026","20262027"):
        x=d[d.season.eq(season)]
        if not train.date.max()<cal.date.min()<=cal.date.max()<x.date.min():raise ValueError("Chronology")
        pmfs,risk=distributions(b,params,prior,x)
        actual=x.saves.to_numpy(int)
        if not np.array_equal(actual,x.saves) or (actual<0).any() or (actual>=GRID[-1]).any():raise ValueError("Unsupported actual count")
        for k,p in [("constant",np.full(len(x),prior)),("learned",risk)]:
            risk_rows.append(dict(season=season,model=k,**score(x.short,p)))
        targets=actual[:,None]>np.asarray(LINES)[None,:]
        losses={}
        for name,p in pmfs.items():
            if not np.allclose(p.sum(axis=1),1) or (p< -1e-12).any():raise ValueError("Invalid PMF")
            mean=p@GRID
            cdf=p.cumsum(axis=1)
            pred=np.column_stack([p[:,GRID>l].sum(axis=1) for l in LINES])
            bs=(pred-targets)**2
            losses[name]=bs.mean(axis=1)
            # CRPS on all integer thresholds, not just selected save lines.
            crps=((cdf[:,:-1]-(actual[:,None]<=GRID[:-1]))**2).sum(axis=1)
            lo=(cdf>=.10).argmax(axis=1);hi=(cdf>=.90).argmax(axis=1)
            ms=[score(targets[:,i],pred[:,i]) for i in range(len(LINES))]
            rows.append(dict(season=season,model=name,n=len(x),save_mae=float(np.abs(mean-actual).mean()),
                  mean_brier=float(bs.mean()),mean_log_loss=float(np.mean([m["log_loss"] for m in ms])),
                  crps=float(crps.mean()),coverage80=float(((actual>=lo)&(actual<=hi)).mean()),interval_width=float((hi-lo).mean())))
            for l,m in zip(LINES,ms):lines.append(dict(season=season,model=name,line=l,**m))
        for name,loss in losses.items():
            if name=="single_empirical":continue
            delta=loss-losses["single_empirical"];lo,hi=paired_interval(delta,x.game_id)
            intervals.append(dict(season=season,model=name,delta_brier=float(delta.mean()),ci_low=lo,ci_high=hi,game_clusters=int(x.game_id.nunique())))
    return pd.DataFrame(rows),pd.DataFrame(risk_rows),pd.DataFrame(lines),pd.DataFrame(intervals),dict(params=params,calibration_short_rate=prior)
