import argparse,json
from pathlib import Path
import pandas as pd
from run_daily_core import HASHES,find,digest
from wshlx_nhl.travel_development import prepare,evaluate,DEVELOPMENT,TRAVEL_COLS

def main():
    p=argparse.ArgumentParser()
    for n in ("archive","travel","out"):p.add_argument("--"+n,required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    tp=find(a.archive,"2026-11-24_team_games.parquet");gp=find(a.archive,"2026-11-24_goalie_features.parquet");vp=find(a.travel,"team_travel_features.parquet")
    assert digest(tp)==HASHES["team"] and digest(gp)==HASHES["goalie"] and digest(vp)=="336356af414322f500e55738cd2708bbdb250d5e7b688021b9a2ad6966bdd0bb"
    d=prepare(*map(pd.read_parquet,(tp,gp,vp)))
    m,g=evaluate(d)
    for name,f in [("metrics",m),("subgroups",g)]:
        f.to_csv(out/(name+".csv"),index=False)
        print("=== "+name.upper()+" ===");print(f.to_csv(index=False));print("=== END "+name.upper()+" ===")
    meta=dict(status="DEVELOPMENT_ONLY_EXPLORATORY_ABLATION",train=DEVELOPMENT[0],test=DEVELOPMENT[1],rows_by_season=d.groupby("season").size().to_dict(),features=TRAVEL_COLS,official_changed=False,notes=["Identical complete seven-day paired coverage for both models; fixed Ridge alpha100 or logistic C0.1. Baselines are diagnostic controls, not official models.","Only development seasons evaluated; prior 2025-26 and 2026-27 holdouts not scored or used for selection. No market prices or ATG evaluation.","Paired 2000 game-cluster bootstrap intervals exploratory, not adjusted for multiple testing or serial/team dependence. Schedule proxy associations are not causal effects."])
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== MANIFEST ===");print(json.dumps(meta));print("=== END MANIFEST ===")
if __name__=="__main__":main()
