"""Unified shadow-only slate runner consuming a previously frozen core board."""
import argparse,json,subprocess,sys,tempfile
from pathlib import Path
import pandas as pd
import joblib
from concurrent.futures import ThreadPoolExecutor
from assemble_core_slate import TEAM_NAMES
from build_goalie_features import parse_boxscore
from run_atg_pregame import schedule
from wshlx_nhl.margin_consensus_shadow import pregame_margin_features,spread_board,goalie_consensus
from run_atg_pregame import digest,live_cutoff
from wshlx_nhl.daily_shadow import totals_board,goalie_board
from wshlx_nhl.atg_strict_consensus import strict_board
from wshlx_nhl.moneyline_shadow import board as moneyline_board
from wshlx_nhl.binary_market_controls import build_board as binary_board, coverage as binary_coverage
from goalie_workload_live import build as workload_board
from goalie_ratings_live import build as ratings_board
from wshlx_nhl.master_models import State as MasterState, team_probabilities, team_board as master_team_board, goalie_board as master_goalie_board, coverage as master_coverage
from wshlx_nhl.playable_v2 import build as playable_v2, text as playable_text, coverage as playable_coverage
from wshlx_nhl.paper_boards import build as paper_board, coverage as paper_coverage
from run_daily_core import history as core_history

def source_file(root,name):
    hits=list(root.rglob(name))
    if len(hits)!=1:raise ValueError(f"Expected exactly one {name}, found {len(hits)}")
    return hits[0]

def margin_history(path,date):
    raw=pd.read_parquet(path)
    if digest(path)!="8a64b279789ed438ee42df1f9ee2f43936405b5113c3ba5c2422eef6498e6a16":
        raise ValueError("Original team archive hash mismatch")
    target=pd.Timestamp(date)
    last=pd.to_datetime(raw.date).max().normalize()
    jobs={}
    for day in pd.date_range(last+pd.Timedelta(days=1),target-pd.Timedelta(days=1)):
        for g in schedule(day.date().isoformat()):
            if g.get("gameScheduleState")=="PPD":continue
            if g["gameState"] not in ("OFF","FINAL"):raise ValueError("Nonfinal prior team game")
            jobs[int(g["id"])]=str(g["season"])
    def fetch(item):
        gid,season=item
        _,rows=parse_boxscore(gid,season)
        if len(rows)!=2:raise ValueError("Incomplete prior team boxscore")
        return rows
    if jobs:
        with ThreadPoolExecutor(max_workers=8) as ex:
            rows=[r for game in ex.map(fetch,jobs.items()) for r in game]
        raw=pd.concat([raw,pd.DataFrame(rows)],ignore_index=True)
    raw=raw[pd.to_datetime(raw.date)<target].copy()
    if raw.duplicated(["game_id","team"]).any():raise ValueError("Duplicate history")
    return raw

def main():
    p=argparse.ArgumentParser()
    for k in ["target-date","core-dir","source-metadata","history","bundle","out"]:p.add_argument("--"+k,required=True)
    p.add_argument("--replay",action="store_true")
    p.add_argument("--team-history",required=True)
    p.add_argument("--margin-bundle",required=True)
    a=p.parse_args();date=a.target_date;root=Path(a.core_dir);out=Path(a.out)
    if out.exists() and any(out.iterdir()):raise ValueError("Refuse overwrite")
    out.mkdir(parents=True,exist_ok=True)
    meta=json.loads(Path(a.source_metadata).read_text())
    if meta["expired"] or meta["name"]!="nhl-core-slate-"+date:raise ValueError("Wrong core artifact")
    files={k:source_file(root,date+"_"+v) for k,v in {"candidates":"core_candidates.csv","team":"team_metrics.json","goalie":"goalie_predictions.csv","research":"goalie_v03_research.csv"}.items()}
    c=pd.read_csv(files["candidates"],dtype={"date":str})
    if not c.date.eq(date).all():raise ValueError("Core date mismatch")
    first=None if a.replay else live_cutoff(date,c.game.unique())
    if first is not None and pd.Timestamp(meta["created_at"])>=first:raise ValueError("Core artifact uploaded after cutoff")
    config=json.loads(Path("config/atg_frozen_research_2026-11-25.json").read_text())
    for key,path in [("history",a.history),("bundle",a.bundle)]:
        if digest(path)!=config[key]["sha256"]:raise ValueError("Frozen artifact hash mismatch: "+key)
    t=totals_board(c,json.loads(files["team"].read_text())["team_goal_means"])
    g,e=goalie_board(pd.read_csv(files["goalie"],dtype={"goalie_id":str}),pd.read_csv(files["research"],dtype={"goalie_id":str}))
    if not g.date.eq(date).all():raise ValueError("Goalie date mismatch")
    history=margin_history(a.team_history,date)
    features=pregame_margin_features(history,c.game.unique(),date)
    if digest(a.margin_bundle)!="9c44fd3ac84779c38589495d6336a0d1a5233896c29b8555dbf388223dae0b80":
        raise ValueError("Frozen margin bundle hash mismatch")
    margin=joblib.load(a.margin_bundle)["margin_class"]
    spreads=spread_board(c,json.loads(files["team"].read_text())["team_goal_means"],features,margin,TEAM_NAMES)
    ml=moneyline_board(c,features,margin,TEAM_NAMES)
    ml.to_csv(out/"moneyline_comparison.csv",index=False)
    workload_meta={"status":"NOT_AVAILABLE"}
    ratings_meta={"status":"NOT_AVAILABLE"}
    master_meta={"status":"NOT_AVAILABLE"}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tp,gp,hm=core_history(Path(a.team_history).parent,date,Path(tmp),False)
            wc=workload_board(pd.read_csv(files["goalie"],dtype={"goalie_id":str,"date":str}),pd.read_parquet(gp),pd.read_parquet(tp),date)
            wc.to_csv(out/"goalie_workload_comparison.csv",index=False)
            workload_meta={"status":"FROZEN_RESEARCH","rows":len(wc),"history":hm,"qualified":wc.groupby("model").qualifies.sum().astype(int).to_dict()}
            # Separate failure boundary: a ratings problem never removes the workload boards.
            try:
                rb=ratings_board(pd.read_csv(files["goalie"],dtype={"goalie_id":str,"date":str}),pd.read_parquet(gp),pd.read_parquet(tp),date)
                rb.to_csv(out/"goalie_ratings_comparison.csv",index=False)
                ratings_meta={"status":"FROZEN_RESEARCH","rows":len(rb),"history":hm,"qualified":rb.groupby("model").qualifies.sum().astype(int).to_dict()}
            except Exception as exc:
                (out/"goalie_ratings_comparison.csv").unlink(missing_ok=True)
                ratings_meta={"status":"FAILED_EXCLUDED","error":str(exc)}
            # Combined paper models, isolated from every existing board.
            try:
                mpath=Path("config/dec23_master_models.json");mc=json.loads(mpath.read_text())
                gb=pd.read_csv(files["goalie"],dtype={"goalie_id":str,"date":str})
                # Two listed goalies for one team would make the starter ambiguous; treat as unknown.
                listed=gb.groupby("team").goalie_id.agg(lambda v:v.iloc[0] if v.nunique()==1 else None).dropna().to_dict()
                state=MasterState(pd.read_parquet(gp),pd.read_parquet(tp),date,mc)
                mt=master_team_board(c,team_probabilities(state,features,listed,mc),TEAM_NAMES)
                mg=master_goalie_board(state,gb,mc,date)
                mt.to_csv(out/"master_team_comparison.csv",index=False);mg.to_csv(out/"master_goalie_comparison.csv",index=False)
                master_meta={"status":"FROZEN_RESEARCH","team":master_coverage(mt),"goalie":{"rows":len(mg),"qualified":int(mg.qualifies.sum())},"config_sha256":digest(mpath),"games":int(mt.game.nunique())}
            except Exception as exc:
                for n in ("master_team_comparison.csv","master_goalie_comparison.csv"):(out/n).unlink(missing_ok=True)
                master_meta={"status":"FAILED_EXCLUDED","error":str(exc)}
    except Exception as exc:
        (out/"goalie_workload_comparison.csv").unlink(missing_ok=True)
        workload_meta={"status":"FAILED_EXCLUDED","error":str(exc)}
    binary_meta={"status":"NOT_AVAILABLE"}
    try:
        bc=binary_board(c,pd.read_csv(files["goalie"],dtype={"goalie_id":str,"date":str}),g,TEAM_NAMES)
        bc.to_csv(out/"binary_market_comparison.csv",index=False)
        binary_meta={"status":"FROZEN_RESEARCH","coverage":binary_coverage(bc)}
    except Exception as exc:
        (out/"binary_market_comparison.csv").unlink(missing_ok=True)
        binary_meta={"status":"FAILED_EXCLUDED","error":str(exc)}
    paper_meta={"status":"NOT_AVAILABLE"}
    try:
        rc_path=Path("config/dec23_recalibration.json")
        pb=paper_board(c,json.loads(rc_path.read_text())["calibrators"],TEAM_NAMES)
        pb.to_csv(out/"paper_boards.csv",index=False)
        paper_meta={"status":"FROZEN_RESEARCH","coverage":paper_coverage(pb),"recalibration_sha256":digest(rc_path)}
    except Exception as exc:
        (out/"paper_boards.csv").unlink(missing_ok=True)
        paper_meta={"status":"FAILED_EXCLUDED","error":str(exc)}
    # Official Playable card v2. It is never replaced by the old card: a failure is reported as no card.
    card_meta={"status":"NO_CARD","error":"master models unavailable"}
    if master_meta["status"]=="FROZEN_RESEARCH":
        try:
            cpath=Path("config/playable_card_v2.json");cc=json.loads(cpath.read_text())
            if not a.replay and date<cc["effective_date"]:raise ValueError("Before Playable v2 effective date")
            old=pd.read_csv(Path(a.core_dir)/f"{date}_playable.csv")
            card=playable_v2(pd.read_csv(out/"master_team_comparison.csv"),pd.read_csv(out/"master_goalie_comparison.csv",dtype={"goalie_id":str}),old,cc,date)
            card.to_csv(out/"playable_v2_card.csv",index=False)
            (out/"playable_v2_card.txt").write_text(playable_text(card,date)+"\n")
            card_meta={"status":"LOCKED","role":cc["role"],"coverage":playable_coverage(card),"labels":cc["labels"],"config_sha256":digest(cpath)}
        except Exception as exc:
            for n in ("playable_v2_card.csv","playable_v2_card.txt"):(out/n).unlink(missing_ok=True)
            card_meta={"status":"NO_CARD","error":str(exc)}
    else:card_meta["error"]=str(master_meta.get("error",master_meta["status"]))
    print("=== OFFICIAL PLAYABLE CARD V2 ===");print((out/"playable_v2_card.txt").read_text() if card_meta["status"]=="LOCKED" else "NO CARD: "+card_meta["error"]);print("=== END PLAYABLE CARD V2 ===")
    consensus=goalie_consensus(g)
    spreads.to_csv(out/"spread_comparison.csv",index=False)
    consensus.to_csv(out/"goalie_consensus.csv",index=False)
    t.to_csv(out/"totals_comparison.csv",index=False)
    g.to_csv(out/"goalie_comparison.csv",index=False)
    e.to_csv(out/"goalie_excluded.csv",index=False)
    cmd=[sys.executable,"scripts/run_atg_pregame.py","--history",a.history,"--bundle",a.bundle,"--candidates",str(files["candidates"]),"--target-date",date,"--out-dir",str(out/"atg")]
    if a.replay:cmd.append("--replay")
    subprocess.run(cmd,check=True)
    strict=strict_board(pd.read_csv(out/"atg/matched_prices.csv"))
    strict.to_csv(out/"atg_strict_board.csv",index=False)
    strict[strict.qualifies].sort_values(["probability","consensus_ev"],ascending=False).to_csv(out/"atg_strict_card.csv",index=False)
    strict[strict.fallback_guard_qualifies].sort_values("official_probability",ascending=False).to_csv(out/"atg_fallback_guard_card.csv",index=False)
    now=pd.Timestamp.now(tz="UTC")
    if first is not None and now>=first:raise ValueError("Missed pregame deadline")
    manifest={"date":date,"status":"RETROSPECTIVE_SMOKE_ONLY" if a.replay else "PREGAME_PENDING_ARTIFACT_VERIFICATION","core_run_id":meta["workflow_run"]["id"],"core_artifact_id":meta["id"],"core_artifact_created_at":meta["created_at"],"created_at_utc":now.isoformat(),"first_puck_utc":str(first) if first is not None else None,
              "source_hashes":{k:digest(v) for k,v in files.items()},"output_hashes":{str(p.relative_to(out)):digest(p) for p in out.rglob("*") if p.is_file()},
              "totals_pairs":int(len(t)/6),"matched_goalie_rows":int(len(g)/3),"excluded_goalie_rows":len(e),
              "totals_qualifying":t.groupby("model").qualifies.sum().astype(int).to_dict(),"goalie_qualifying":g.groupby("model").qualifies.sum().astype(int).to_dict(),
              "goalie_workload":workload_meta,
              "binary_market_controls":binary_meta,
              "goalie_ratings":ratings_meta,
              "paper_boards":paper_meta,
              "master_models":master_meta,
              "playable_v2":card_meta,
              "moneyline_pairs":int(len(ml)/8),"moneyline_qualifying":ml.groupby("model").qualifies.sum().astype(int).to_dict(),
              "spread_pairs":int(len(spreads)/6),"spread_qualifying":spreads.groupby("model").qualifies.sum().astype(int).to_dict(),
              "atg_strict_counts":{"matched":len(strict),"qualified":int(strict.qualifies.sum()),"fallback_guard":int(strict.fallback_guard_qualifies.sum())},
              "goalie_consensus_counts":{k:int(consensus[k].sum()) for k in ["unanimous_direction","unanimous_v03_gate","unanimous_all_gates"]},
              "margin_history_sha256":digest(a.team_history),"margin_bundle_sha256":digest(a.margin_bundle),"margin_history_last_date":str(pd.to_datetime(history.date).max().date()),
              "official_records_changed":False,"note":"No new official picks; totals 5.5/6.5 only; analytic control isolates tie effect from Monte Carlo noise; goalie half-lines matched only; ATG nested lock. Live requires independent final artifact timestamp."}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print("=== UNIFIED SHADOW MANIFEST ===");print(json.dumps(manifest,indent=2));print("=== END UNIFIED SHADOW ===")
if __name__=="__main__":main()
