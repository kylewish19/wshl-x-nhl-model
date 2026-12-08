"""Fixed predeclared research architecture; observed historical diagnostics only."""
import argparse,json,joblib
from pathlib import Path
import numpy as np
import pandas as pd
from run_daily_core import HASHES,find,digest
from audit_atg_archive import audit_counts
from audit_atg_fallback import fallback_proxy
from wshlx_nhl import goalie_pace_challenger as pace, goalie_workload_challenger as old
from wshlx_nhl import atg_low_history_challenger as low
from wshlx_nhl.atg_game_shadow import build_features,FEATURES,score

def split(d):
    d=d.copy();d["season"]=d.season.astype(str);d["date"]=pd.to_datetime(d.date)
    return d[d.season.isin(["20222023","20232024"])],d[d.season.eq("20242025")]

def goalie(archive,out):
    gp=find(archive,"2026-11-24_goalie_features.parquet");tp=find(archive,"2026-11-24_team_games.parquet")
    assert digest(gp)==HASHES["goalie"] and digest(tp)==HASHES["team"]
    raw=pd.read_parquet(gp);t=pd.read_parquet(tp)
    t["date"]=pd.to_datetime(t.date);t["season"]=t.season.astype(str)
    assert len(raw)==len(t)==13890 and t.date.max()==pd.Timestamp("2026-11-24")
    assert set(zip(raw.game_id,raw.team))==set(zip(t.game_id,t.team))
    d=old.prep(raw).reset_index(drop=True)
    d=pace.goalie_features(d,d,t)
    d=d.merge(t[["game_id","team","shots_against"]].rename(columns={"shots_against":"team_shots_total"}),on=["game_id","team"],validate="one_to_one")
    assert d.shots_against.le(d.team_shots_total).all()
    tf=pd.concat([t,pace.pace_features(t,t)],axis=1)
    tr,cal=split(d);tt,tc=split(tf)
    b=pace.train_bundle(tt,tr,tc,cal);base=old.fit(tr,cal)
    rows=[];predrows=[]
    for season in ["20252026","20262027"]:
        z=d[d.season.eq(season)]
        p=pace.predict(b,z);o,_=old.predict(base,z)
        for name,v in {**p,**{k:o[k] for k in ("poisson_empirical","short_mixture_empirical")}}.items():
            scores=[score(z.saves.gt(l),q) for l,q in v["prob"].items()]
            rows.append(dict(season=season,model=name,n=len(z),shot_mae=float(np.abs(z.shots_against-v["shots"]).mean()),save_mae=float(np.abs(z.saves-v["saves"]).mean()),shot_bias=float((v["shots"]-z.shots_against).mean()),save_bias=float((v["saves"]-z.saves).mean()),brier=float(np.mean([x["brier"] for x in scores])),log_loss=float(np.mean([x["log_loss"] for x in scores]))))
            q=z[["date","game_id","goalie_id","team","saves","shots_against","toi_seconds"]].copy()
            q["model"]=name;q["expected_shots"]=v["shots"];q["expected_saves"]=v["saves"]
            for l,prob in v["prob"].items():q[f"over_{l}"]=prob
            predrows.append(q)
    pd.concat(predrows).to_parquet(out/"goalie_holdout.parquet",index=False)
    return pd.DataFrame(rows),b

def atg(path,bundle_path,out):
    cfg=json.loads(Path("config/atg_frozen_research_2026-11-25.json").read_text())
    assert digest(path)==cfg["history"]["sha256"] and digest(bundle_path)==cfg["bundle"]["sha256"]
    raw=pd.read_parquet(path);assert raw.game_id.nunique()==6945
    repaired,audit=audit_counts(raw,out/"audit")
    d=low.prior_season_gp(repaired,build_features(repaired))
    d=d[~d.count_anomaly].copy()
    proxy=fallback_proxy(repaired)[["game_id","player_id","fallback_proxy"]]
    d=d.merge(proxy,on=["game_id","player_id"],validate="one_to_one")
    tr,cal=split(d);b=low.fit(tr,cal);existing=joblib.load(bundle_path)
    rows=[];predrows=[]
    for season in ["20252026","20262027"]:
        z=d[d.season.eq(season)&d.previous_season_gp.lt(10)].copy()
        z["low_history_logistic"]=low.predict(b,z)
        z["boosting_calibrated"]=existing["calibrator"].predict_proba(low.logit(existing["model"].predict_proba(z[FEATURES])[:,1]))[:,1]
        names=["fallback_proxy","baseline_probability","shot_probability","boosting_calibrated","low_history_logistic"]
        assert z[names].notna().all().all()
        for label,q in [("all_fallback",z),("career_0_9",z[z.prior_gp.lt(10)]),("career_10_plus",z[z.prior_gp.ge(10)])]:
            if len(q):
                for name in names:rows.append(dict(season=season,group=label,model=name,**score(q.target,q[name])))
        predrows.append(z[["date","game_id","player_id","previous_season_gp","prior_gp","target"]+names])
    pd.concat(predrows).to_parquet(out/"atg_holdout.parquet",index=False)
    return pd.DataFrame(rows),b

def main():
    p=argparse.ArgumentParser()
    for k in ["archive","skater","atg-bundle","out"]:p.add_argument("--"+k,required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir()
    g,gb=goalie(a.archive,out);g.to_csv(out/"goalie_metrics.csv",index=False)
    print("=== GOALIE METRICS ===");print(g.to_csv(index=False),flush=True)
    z,ab=atg(a.skater,a.atg_bundle,out);z.to_csv(out/"atg_metrics.csv",index=False)
    print("=== ATG METRICS ===");print(z.to_csv(index=False),flush=True)
    joblib.dump({"goalie":gb,"atg":ab},out/"research_bundle.joblib")
    # Bundle is frozen for future research, not the existing official pipeline.
    meta=dict(status="HISTORICAL_DIAGNOSTIC_ONLY",train=["20222023","20232024"],calibration="20242025",evaluation=["20252026","20262027 through Nov24"],goalie_candidate="team_pace_schedule",atg_candidate="low_history_logistic",historical_prices_available=False,official_changed=False,notes=["Prespecified schedule candidate; pace without schedule is an ablation, no selection on observed holdouts.","Starter exposure learned from historical starter share of all team shots, using starter-only workload; no relief appearance history in this candidate.","ATG previous season GP<10 proxy, not exact historical official model basis; compare matched actual participants, exclude count anomalies.","New prospective validation only for fresh locks; no existing slate reruns as picks."],hashes={p.name:digest(p) for p in out.iterdir() if p.is_file()})
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== DEVELOPMENT MANIFEST ===");print(json.dumps(meta));print("=== END DEVELOPMENT ===")
if __name__=="__main__":main()
