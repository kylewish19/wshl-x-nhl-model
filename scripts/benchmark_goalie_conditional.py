import argparse,json
from pathlib import Path
import pandas as pd
from run_daily_core import HASHES,find,digest
from wshlx_nhl.goalie_conditional_shadow import evaluate

def main():
    p=argparse.ArgumentParser()
    for n in ("archive","appearances","out"):p.add_argument("--"+n,required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    gp=find(a.archive,"2026-11-24_goalie_features.parquet");tp=find(a.archive,"2026-11-24_team_games.parquet");ap=find(a.appearances,"appearances.parquet")
    assert digest(gp)==HASHES["goalie"] and digest(tp)==HASHES["team"]
    assert digest(ap)=="86e42b2d5b3717f6948989d7c984af66bc9249d66901126873d04dc98b7d5f8f"
    g,t,apps=map(pd.read_parquet,(gp,tp,ap))
    assert len(g)==13890 and len(apps)==14744 and set(apps.game_id)==set(g.game_id)
    m,s,l=evaluate(g,t,apps)
    for n,f in [("metrics",m),("subgroups",s),("lines",l)]:
        f.to_csv(out/(n+".csv"),index=False)
        print("=== "+n.upper()+" ===");print(f.to_csv(index=False));print("=== END "+n.upper()+" ===")
    meta=dict(status="HISTORICAL_DIAGNOSTIC_ONLY",rows=len(g),training=["20222023","20232024"],calibration="20242025",evaluation=["20252026","20262027"],shrinkage_pseudocount=200,official_changed=False,notes=["Fixed calibration shot tertiles and home/away groups; no target outcomes in forecast grouping. Actual short starts are postgame diagnostics only.","Observed historical holdouts; synthetic lines, no betting profitability inference. No travel feature without dated venues."])
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== MANIFEST ===");print(json.dumps(meta));print("=== END MANIFEST ===")
if __name__=="__main__":main()
