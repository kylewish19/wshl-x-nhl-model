import argparse,json
from pathlib import Path
import pandas as pd
from run_daily_core import HASHES,find,digest
from wshlx_nhl.goalie_fatigue_shadow import benchmark

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",required=True);p.add_argument("--appearances");p.add_argument("--out",required=True)
    a=p.parse_args()
    gp=find(a.archive,"2026-11-24_goalie_features.parquet");tp=find(a.archive,"2026-11-24_team_games.parquet")
    assert digest(gp)==HASHES["goalie"] and digest(tp)==HASHES["team"]
    g=pd.read_parquet(gp);t=pd.read_parquet(tp)
    app=None;source=None
    if a.appearances:
        path=find(a.appearances,"appearances.parquet")
        source=json.loads((path.parent/"manifest.json").read_text())
        assert source["status"]=="SOURCE_RECONCILED_RESEARCH_ONLY" and source["sha256"]==digest(path)
        app=pd.read_parquet(path)
        assert source["games"]==g.game_id.nunique() and source["starts"]==len(g) and set(app.game_id)==set(g.game_id)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    m,d=benchmark(g,t,app)
    meta=dict(status="HISTORICAL_DIAGNOSTIC_ONLY",archive_starts=len(g),all_appearance_source=source,train="2022-23 to 2023-24",calibration="2024-25",evaluation=["2025-26","2026-27 through Nov24"],official_changed=False,notes=["Calendar-date windows, no elapsed-hour or travel estimates. Exclude target date entirely. Regular season only. Fixed Poisson architecture and residual calibration. Already inspected holdouts, not prospective results."])
    for name,frame in [("metrics",m),("line_metrics",d)]:
        frame.to_csv(out/(name+".csv"),index=False)
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== FATIGUE METRICS ===");print(m.to_csv(index=False));print("=== END FATIGUE METRICS ===");print(json.dumps(meta))
if __name__=="__main__":main()
