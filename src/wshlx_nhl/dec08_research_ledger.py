"""Append-only research reporting, separate from official and personal cards.

Only settled common rows enter paired calibration comparisons. The daily
grader's all-new-goalie rows are retained separately for paper-price metrics.
No selection, fitting, threshold changes, or promotion.
"""
import numpy as np
import pandas as pd
from .daily_shadow import price_fields
from .odds import american_to_decimal

GOALIES=("v0_1","v0_2","v0_3","poisson_empirical","short_mixture_empirical","team_pace","team_pace_schedule")
ATG=("official_probability","shot_probability","boosting_calibrated","low_history_logistic")
GK=["date","game","goalie_id","team","line"]
AK=["date","game","player_id","team"]
FIRST="2026-12-09"

def validate(frame,market,models,paired=False):
    d=frame.copy()
    keys=GK if market=="goalie" else AK
    target="over_target" if market=="goalie" else "target"
    probability="over_probability" if market=="goalie" else "probability"
    required=keys+["model","result","qualifies","profit","odds_american","probability",target,probability]
    if not set(required)<=set(d.columns):raise ValueError("Missing ledger fields")
    if d.empty:return d
    d["date"]=d.date.astype(str)
    if not d.date.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all() or d.date.lt(FIRST).any():raise ValueError("Not fresh dates")
    pd.to_datetime(d.date,errors="raise")
    if d[keys].isna().any().any() or d.duplicated(keys+["model"]).any() or not d.model.isin(models).all():raise ValueError("Invalid or duplicate identity")
    if not d.result.isin(["WIN","LOSS","VOID"]).all() or not d.qualifies.isin([True,False]).all():raise ValueError("Invalid frozen settlement")
    if not d[probability].between(0,1).all() or not d.probability.between(0,1).all():raise ValueError("Invalid probability")
    played=d.result.ne("VOID")
    if not d.loc[played,target].isin([0,1]).all() or d.loc[~played,target].notna().any():raise ValueError("Invalid target")
    if market=="goalie":
        if not d.line.mod(1).eq(.5).all() or not d.selection.isin(["Over","Under"]).all():raise ValueError("Invalid line")
        expected=np.where(d.selection.eq("Over"),d.over_probability,1-d.over_probability)
        if not np.allclose(expected,d.probability,atol=1e-10,rtol=0):raise ValueError("Wrong side probability")
        win=d[target].eq(d.selection.eq("Over").astype(int))
    else:
        if "model_basis" not in d or not d.model_basis.str.contains("limited_history_fallback|rookie_projection_fallback",regex=True,na=False).all():raise ValueError("Not fallback basis")
        win=d[target].eq(1)
    if not d.loc[played,"result"].eq(np.where(win[played],"WIN","LOSS")).all():raise ValueError("Outcome contradiction")
    for r in d.itertuples(index=False):
        fields=price_fields(float(r.probability),int(r.odds_american),.04 if market=="goalie" else .05)
        if r.odds_american!=int(r.odds_american) or fields["qualifies"]!=r.qualifies:raise ValueError("Frozen price gate mismatch")
        profit=american_to_decimal(int(r.odds_american))-1 if r.result=="WIN" else -1. if r.result=="LOSS" else 0.
        if not np.isclose(profit,r.profit,atol=1e-9,rtol=0):raise ValueError("Profit mismatch")
    if paired:
        z=d.groupby(keys,dropna=False)
        if not z.model.nunique().eq(len(models)).all():raise ValueError("Incomplete paired identities")
        if not z[target].nunique(dropna=False).eq(1).all():raise ValueError("Paired outcomes differ")
        if market=="atg" and (not z.odds_american.nunique().eq(1).all() or not z.model_basis.nunique().eq(1).all()):raise ValueError("Paired ATG price/basis differs")
    return d

def model_report(d,market,models):
    target="over_target" if market=="goalie" else "target"
    probability="over_probability" if market=="goalie" else "probability"
    rows=[]
    for model in models:
        x=d[d.model.eq(model)]
        z=x[x.result.ne("VOID")];q=x[x.qualifies.astype(bool)]
        p=z[probability].clip(1e-6,1-1e-6);y=z[target]
        n=len(z);w=int(q.result.eq("WIN").sum());l=int(q.result.eq("LOSS").sum())
        net=float(q.profit.sum())
        rows.append(dict(model=model,slates=int(x.date.nunique()),matched_rows=len(x),settled_rows=n,void_rows=len(x)-n,
            brier=float(((p-y)**2).mean()) if n else None,log_loss=float((-y*np.log(p)-(1-y)*np.log(1-p)).mean()) if n else None,
            mean_probability=float(z[probability].mean()) if n else None,actual_rate=float(y.mean()) if n else None,
            qualified=len(q),wins=w,losses=l,qualified_voids=len(q)-w-l,profit_units=net,roi=net/(w+l) if w+l else None,
            price_review_ready=w+l>=100))
        if market=="goalie":
            for prediction,actual,prefix in [("expected_saves","saves","save"),("expected_shots","shots_against","shot")]:
                eligible=z.dropna(subset=[prediction,actual]) if {prediction,actual}<=set(z.columns) else z.iloc[:0]
                rows[-1][prefix+"_count"]=len(eligible)
                rows[-1][prefix+"_mae"]=float((eligible[prediction]-eligible[actual]).abs().mean()) if len(eligible) else None
                rows[-1][prefix+"_bias"]=float((eligible[prediction]-eligible[actual]).mean()) if len(eligible) else None
    return rows

def paired_deltas(d,market,models,reference,seed=20261208,reps=2000):
    """Descriptive game-cluster bootstrap; not a promotion or significance rule."""
    keys=GK if market=="goalie" else AK
    target="over_target" if market=="goalie" else "target"
    probability="over_probability" if market=="goalie" else "probability"
    z=d[d.result.ne("VOID")].copy()
    if z.empty:return []
    p=z[probability].clip(1e-6,1-1e-6);y=z[target]
    z["brier"]=(p-y)**2;z["log_loss"]=-y*np.log(p)-(1-y)*np.log(1-p)
    rows=[]
    for metric in ("brier","log_loss"):
        pivot=z.pivot(index=keys,columns="model",values=metric)
        for model in models:
            if model==reference:continue
            v=(pivot[model]-pivot[reference]).rename("delta").reset_index()
            groups=v.groupby(["date","game"]).delta.agg(["sum","size"])
            n=len(groups);ci=None
            if n>=2:
                rng=np.random.default_rng(seed)
                idx=rng.integers(0,n,size=(reps,n))
                samples=groups["sum"].to_numpy()[idx].sum(axis=1)/groups["size"].to_numpy()[idx].sum(axis=1)
                ci=[float(x) for x in np.quantile(samples,[.025,.975])]
            rows.append(dict(model=model,reference=reference,metric=metric,rows=len(v),games=n,mean_delta=float(v.delta.mean()),cluster_bootstrap_95=ci))
    return rows

def report(goalie,atg,all_goalie,dates):
    g=validate(goalie,"goalie",GOALIES,True)
    a=validate(atg,"atg",ATG,True)
    u=validate(all_goalie,"goalie",GOALIES[-2:],True)
    common=g[g.model.eq("v0_2") & g.result.ne("VOID")]
    fallback=a[a.model.eq("official_probability") & a.result.ne("VOID")]
    # Thresholds refer to distinct observations, not seven/four model rows.
    return dict(cohort="FRESH_DEC08_RESEARCH",official_changed=False,graded_dates=sorted(dates),
        goalie_common_lines=len(common),goalie_common_dates=int(common.date.nunique()),
        goalie_interim_ready=len(common)>=100 and common.date.nunique()>=10,
        atg_common_rows=len(fallback),atg_common_dates=int(fallback.date.nunique()),
        atg_interim_ready=len(fallback)>=300 and fallback.date.nunique()>=10,
        goalie_paired=model_report(g,"goalie",GOALIES),goalie_all_new=model_report(u,"goalie",GOALIES[-2:]),atg_paired=model_report(a,"atg",ATG),
        goalie_deltas=paired_deltas(g,"goalie",GOALIES,"v0_2"),atg_deltas=paired_deltas(a,"atg",ATG,"official_probability"),
        note="Separate paper research. Bootstrap intervals are descriptive, clustered by game; review thresholds are planning minima, not promotion criteria.")
