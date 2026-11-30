import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
import yaml,joblib
from run_atg_pregame import digest
from wshlx_nhl.goalie_workload_challenger import prep,benchmark,LINES
from wshlx_nhl.goalie_shadow import train_goalie_two_stage_shadow,train_goalie_simulation_shadow
from wshlx_nhl.atg_game_shadow import score

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--features",required=True);ap.add_argument("--out",required=True)
    a=ap.parse_args()
    assert digest(a.features)=="b660defbe324f39cfc17868636ab95bcfbe962157f7d28deee2e1684b2e54a6c"
    d=prep(pd.read_parquet(a.features))
    assert len(d)==13890 and d.date.max()<pd.Timestamp("2026-11-25")
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    counts,metrics,risk,bundle=benchmark(d)
    # Existing architectures fitted on same development seasons plus calibration
    # season; their internal chronological 20% validation is retained.
    base=d[d.season.isin(["20222023","20232024","20242025"])]
    cr=[];pr=[]
    for ver,trainer in [("v0.2",train_goalie_two_stage_shadow),("v0.3",train_goalie_simulation_shadow)]:
        cfg=yaml.safe_load(Path("config/goalie_shadow_"+ver+".yaml").read_text())
        w,s=cfg["workload"],cfg["save_rate"]
        m=trainer(base,w["numeric"]+w["categorical"],w["categorical"],s["numeric"]+s["categorical"],s["categorical"])
        for season in ["20252026","20262027"]:
            x=d[d.season.eq(season)]
            sh,sv,sa=m.predict_components(x)
            for group,z in [("all",np.ones(len(x),dtype=bool)),("short",x.short.eq(1).to_numpy()),("full",x.short.eq(0).to_numpy())]:
                if not z.any():continue
                cr.append(dict(season=season,model=ver+"_reconstructed",group=group,n=int(z.sum()),shot_mae=float(np.abs(sh[z]-x.shots_against.to_numpy()[z]).mean()),save_mae=float(np.abs(sa[z]-x.saves.to_numpy()[z]).mean()),shot_bias=float((sh[z]-x.shots_against.to_numpy()[z]).mean()),save_bias=float((sa[z]-x.saves.to_numpy()[z]).mean())))
            for l in LINES:
                p=m.prob_over(x,l) if ver=="v0.2" else m.simulate_probabilities(x,l,n_sims=4000)[0]
                pr.append(dict(season=season,model=ver+"_reconstructed",line=l,**score(x.saves.gt(l),p)))
    counts=pd.concat([counts,pd.DataFrame(cr)],ignore_index=True);metrics=pd.concat([metrics,pd.DataFrame(pr)],ignore_index=True)
    compact=metrics.groupby(["season","model"],as_index=False).agg(mean_brier=("brier","mean"),mean_log_loss=("log_loss","mean"),mean_auc=("auc","mean"))
    for name,frame in [("counts",counts),("metrics",metrics),("risk",risk),("compact",compact)]:
        frame.to_csv(out/(name+".csv"),index=False)
        print("=== "+name+" ===");print(frame.to_csv(index=False));print("=== END "+name+" ===",flush=True)
    joblib.dump(bundle,out/"research_bundle.joblib")
    meta=dict(status="HISTORICAL_DIAGNOSTIC_ONLY",rows=len(d),train_end=bundle["train_end"],cal_end=bundle["cal_end"],test_seasons=["20252026","20262027"],source_sha256=digest(a.features),official_changed=False,notes=["Observed holdout seasons, not fresh prospective results. No historical prices; synthetic lines only.","Existing architectures reconstructed with fixed development cutoff, not exact daily locked forecasts. v0.3 uses 4000 simulations per row and line for comparison.","Empirical residual CDF estimated on calibration season only; short/long outcome used only for fit and diagnostic grouping, not target features. Archive rest is internally consistent; zero back-to-back starts in current sample still requires source verification.","No promotion or daily integration."])
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== manifest ===");print(json.dumps(meta));print("=== END manifest ===")
if __name__=="__main__":main()
