import argparse,json
from pathlib import Path
import pandas as pd
from run_daily_core import HASHES,find,digest
from wshlx_nhl.goalie_count_distribution_shadow import benchmark

def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    gp=find(a.archive,"2026-11-24_goalie_features.parquet")
    assert digest(gp)==HASHES["goalie"]
    g=pd.read_parquet(gp);assert len(g)==13890
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    m,r,l,i,params=benchmark(g)
    for name,frame in [("metrics",m),("risk",r),("lines",l),("intervals",i)]:
        frame.to_csv(out/(name+".csv"),index=False)
        print("=== "+name.upper()+" ===");print(frame.to_csv(index=False));print("=== END "+name.upper()+" ===")
    meta=dict(status="HISTORICAL_DIAGNOSTIC_ONLY",rows=len(g),train=["20222023","20232024"],calibration="20242025",evaluation=["20252026","20262027"],bootstrap_replicates=2000,bootstrap_seed=20261129,official_changed=False,**params,notes=["Count grid 0-80 with endpoint tails, fixed synthetic half-lines, no historical price inference. Bootstrap paired by game, not simultaneous intervals and not accounting for serial/team dependence.","Already observed historical evaluation seasons, no promotion or tuning. Future prospective validation required."])
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== MANIFEST ===");print(json.dumps(meta));print("=== END MANIFEST ===")
if __name__=="__main__":main()
