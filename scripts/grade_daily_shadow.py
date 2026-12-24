"""Grade the immutable unified research artifact using a dated outcome archive."""
import argparse,json
from pathlib import Path
import pandas as pd
from run_atg_pregame import digest
from grade_atg_pregame import load_lock
from wshlx_nhl.atg_grading import grade_matched
from wshlx_nhl.atg_strict_consensus import grade_strict
from wshlx_nhl.moneyline_shadow import grade as grade_moneyline
from wshlx_nhl.binary_market_controls import grade_board as grade_binary, coverage as binary_coverage
from wshlx_nhl.master_models import grade as grade_master, coverage as master_coverage
from wshlx_nhl.playable_v2 import grade as grade_playable, coverage as playable_coverage, ledger_rows as playable_ledger_rows, LEDGER as PLAYABLE_LEDGER
from wshlx_nhl.paper_boards import grade as grade_paper, coverage as paper_coverage
from wshlx_nhl.daily_shadow_grading import grade_totals,grade_goalies,cumulative
from wshlx_nhl.margin_consensus_shadow import grade_spreads,grade_consensus
from wshlx_nhl.atg_basis_grading import basis_summary,update_basis_ledger,cumulative_basis

def verify(root,artifact,replay):
    m=json.loads((root/"manifest.json").read_text())
    if artifact.get("expired") or artifact["name"]!="unified-daily-shadows-"+m["date"]:
        raise ValueError("Invalid unified artifact")
    for name,sha in m["output_hashes"].items():
        path=(root/name).resolve()
        if not path.is_relative_to(root.resolve()) or digest(path)!=sha:raise ValueError("Frozen hash mismatch")
    nested=json.loads((root/"atg/manifest.json").read_text())
    if nested["target_date"]!=m["date"] or nested["status"]!=m["status"]:raise ValueError("Nested lock mismatch")
    if replay:
        if m["status"]!="RETROSPECTIVE_SMOKE_ONLY":raise ValueError("Not replay")
        cohort="RETROSPECTIVE_SMOKE_ONLY"
    else:
        if m["status"]!="PREGAME_PENDING_ARTIFACT_VERIFICATION":raise ValueError("Not a prospective lock")
        stamps=[pd.Timestamp(x) for x in [m["core_artifact_created_at"],nested["created_at_utc"],m["created_at_utc"],artifact["created_at"],m["first_puck_utc"]]]
        # GitHub artifact metadata has whole-second precision. Compare the
        # manifest's upload lower bound at that precision; retain exact cutoff.
        if any(x.tzinfo is None for x in stamps) or not (stamps[0]<=stamps[1]<=stamps[2] and stamps[2].floor('s')<=stamps[3]<stamps[4] and stamps[2]<stamps[4]):
            raise ValueError("Invalid pregame timestamp chain")
        if pd.Timestamp(nested["first_puck_utc"])!=stamps[4]:raise ValueError("Nested cutoff mismatch")
        cohort="CLEAN_SHADOW_PREGAME"
    # The nested lock is hash-bound to the parent; validate its own hashes using
    # the independently verified parent upload timestamp, not a fabricated time.
    _,p,status=load_lock(root/"atg",{**artifact,"name":"atg-pregame-shadow-output"},replay)
    if status!=cohort:raise ValueError("Nested cohort mismatch")
    return m,p,cohort

def outcomes(team,goalie,skater,date,games):
    def day(x):
        return x[pd.to_datetime(x.date).dt.strftime("%Y-%m-%d").eq(date)].copy()
    t=day(team);g=day(goalie);s=day(skater)
    if t.duplicated(["game_id","team"]).any():raise ValueError("Duplicate final team")
    a=t[t.is_home.eq(0)];h=t[t.is_home.eq(1)]
    p=a.merge(h,on="game_id",suffixes=("_a","_h"),validate="one_to_one")
    p["game"]=p.team_a+"@"+p.team_h
    p=p[p.game.isin(games)].copy()
    if set(p.game)!=set(games) or p.game.duplicated().any():raise ValueError("Missing final games")
    if not (p.team_a.eq(p.opponent_h)&p.team_h.eq(p.opponent_a)&p.goals_for_a.eq(p.goals_against_h)&p.goals_for_h.eq(p.goals_against_a)&p.goals_for_a.ne(p.goals_for_h)).all():
        raise ValueError("Invalid final scores")
    finals=p[["game_id","game"]].assign(date=date,total_goals=p.goals_for_a+p.goals_for_h,home_margin=p.goals_for_h-p.goals_for_a)
    g=g.merge(finals[["game_id","game"]],on="game_id",validate="many_to_one")
    s=s.merge(finals[["game_id","game"]],on="game_id",validate="many_to_one")
    if not g.groupby("game_id").size().reindex(p.game_id).eq(2).all() or not g.starter_flag.eq(True).all():
        raise ValueError("Unverified starting goalie outcomes")
    if not s.groupby(["game_id","team"]).size().ge(10).all() or not s.groupby("game_id").team.nunique().reindex(p.game_id).eq(2).all():
        raise ValueError("Incomplete skater outcomes")
    if s.duplicated(["game_id","player_id"]).any() or g.duplicated(["game_id","goalie_id"]).any():raise ValueError("Duplicate identity")
    if g.saves.isna().any() or g.saves.lt(0).any() or g.saves.gt(g.shots_against).any():raise ValueError("Invalid save outcomes")
    for frame in (g,s):
        if not all(team in game.split("@") for team,game in zip(frame.team,frame.game)):raise ValueError("Outcome team mismatch")
        frame["date"]=date
    g["goalie_id"]=g.goalie_id.astype(str)
    return finals,g,s

def main():
    ap=argparse.ArgumentParser()
    for k in ["lock-dir","artifact-metadata","team-games","goalie-features","skater-games","out"]:ap.add_argument("--"+k,required=True)
    ap.add_argument("--ledger");ap.add_argument("--replay",action="store_true")
    a=ap.parse_args();root=Path(a.lock_dir);out=Path(a.out)
    if out.exists() and any(out.iterdir()):raise ValueError("Refuse overwrite")
    artifact=json.loads(Path(a.artifact_metadata).read_text())
    m,p,cohort=verify(root,artifact,a.replay)
    t=pd.read_csv(root/"totals_comparison.csv");g=pd.read_csv(root/"goalie_comparison.csv",dtype={"goalie_id":str})
    if len(t)!=6*m["totals_pairs"] or len(g)!=3*m["matched_goalie_rows"]:raise ValueError("Manifest coverage mismatch")
    if not t.date.eq(m["date"]).all() or not g.date.eq(m["date"]).all():raise ValueError("Board date mismatch")
    games=set(t.game)|set(g.game)|set(p.game)
    finals,starts,skaters=outcomes(pd.read_parquet(a.team_games),pd.read_parquet(a.goalie_features),pd.read_parquet(a.skater_games),m["date"],games)
    td,ts=grade_totals(t,finals);gd,gs=grade_goalies(g,starts,finals)
    ad,ats=grade_matched(p,skaters,list(zip(finals.date,finals.game)))
    ats.insert(0,"market","anytime_goal")
    extras=[]
    if "model_basis" in ad:
        bd,bs=basis_summary(ad)
        bs.insert(0,"date",m["date"]);bs.insert(1,"cohort",cohort);bs.insert(2,"source_run_id",artifact["workflow_run"]["id"])
        bp=Path("data/results/atg_basis_ledger.csv")
        prior=pd.read_csv(bp) if bp.exists() else bs.iloc[:0].copy()
        bl=update_basis_ledger(prior,bs,a.replay)
        extras.extend([("atg_basis_graded",bd),("atg_basis_summary",bs),("atg_basis_ledger",bl),("atg_basis_cumulative",cumulative_basis(bl))])
    if "spread_pairs" in m:
        b=pd.read_csv(root/"spread_comparison.csv")
        if len(b)!=6*m["spread_pairs"] or not b.date.eq(m["date"]).all():raise ValueError("Spread lock coverage")
        sd,ss=grade_spreads(b,finals)
        extras.append(("spreads_graded",sd))
    else:ss=ts.iloc[:0].copy()
    if "goalie_consensus_counts" in m:
        b=pd.read_csv(root/"goalie_consensus.csv",dtype={"goalie_id":str})
        if not b.date.eq(m["date"]).all():raise ValueError("Consensus date mismatch")
        for k,v in m["goalie_consensus_counts"].items():
            if int(b[k].sum())!=v:raise ValueError("Consensus lock coverage")
        cd,cs=grade_consensus(b,starts,finals)
        cs.insert(0,"date",m["date"]);cs.insert(1,"cohort",cohort);cs.insert(2,"source_run_id",artifact["workflow_run"]["id"])
        extras.extend([("goalie_consensus_graded",cd),("goalie_consensus_summary",cs)])
        cp=Path("data/results/goalie_consensus_ledger.csv")
        cl=pd.read_csv(cp) if cp.exists() else cs.iloc[:0].copy()
        if not a.replay:cl=pd.concat([cl,cs],ignore_index=True)
        if cl.duplicated(["date","model"]).any():raise ValueError("Duplicate consensus ledger")
        extras.append(("goalie_consensus_ledger",cl))
    strict_summary=ts.iloc[:0].copy()
    if "atg_strict_counts" in m:
        b=pd.read_csv(root/"atg_strict_board.csv")
        counts=m["atg_strict_counts"]
        if len(b)!=counts["matched"] or int(b.qualifies.sum())!=counts["qualified"] or int(b.fallback_guard_qualifies.sum())!=counts["fallback_guard"]:raise ValueError("Strict ATG count mismatch")
        sd,strict_summary=grade_strict(b,ad)
        extras.append(("atg_strict_graded",sd))
    ms=ts.iloc[:0].copy()
    if "moneyline_pairs" in m:
        b=pd.read_csv(root/"moneyline_comparison.csv")
        if len(b)!=8*m["moneyline_pairs"] or not b.date.eq(m["date"]).all():raise ValueError("Moneyline lock coverage")
        for name,count in m["moneyline_qualifying"].items():
            if int(b.loc[b.model.eq(name),"qualifies"].sum())!=count:raise ValueError("Moneyline gate mismatch")
        md,ms=grade_moneyline(b,finals)
        extras.append(("moneyline_graded",md))
    ws=ts.iloc[:0].copy()
    if m.get("goalie_workload",{}).get("status")=="FROZEN_RESEARCH":
        b=pd.read_csv(root/"goalie_workload_comparison.csv",dtype={"goalie_id":str})
        wm=m["goalie_workload"]
        if len(b)!=wm["rows"] or not b.date.eq(m["date"]).all():raise ValueError("Workload lock coverage")
        for name,count in wm["qualified"].items():
            if int(b.loc[b.model.eq(name),"qualifies"].sum())!=count:raise ValueError("Workload gate mismatch")
        wd,ws=grade_goalies(b,starts,finals)
        extras.append(("goalie_workload_graded",wd))
    bs_control=ts.iloc[:0].copy()
    if m.get("binary_market_controls",{}).get("status")=="FROZEN_RESEARCH":
        name="binary_market_comparison.csv"
        if name not in m["output_hashes"]:raise ValueError("Missing frozen binary hash")
        b=pd.read_csv(root/name,dtype={"identity":str},keep_default_na=False)
        if not b.date.eq(m["date"]).all() or binary_coverage(b)!=m["binary_market_controls"]["coverage"]:raise ValueError("Binary market lock coverage")
        bd_control,bs_control=grade_binary(b,starts,finals)
        extras.append(("binary_market_graded",bd_control))
    rs=ts.iloc[:0].copy();ps=ts.iloc[:0].copy()
    if m.get("goalie_ratings",{}).get("status")=="FROZEN_RESEARCH":
        name="goalie_ratings_comparison.csv"
        if name not in m["output_hashes"]:raise ValueError("Missing frozen ratings hash")
        b=pd.read_csv(root/name,dtype={"goalie_id":str});wm=m["goalie_ratings"]
        if len(b)!=wm["rows"] or not b.date.eq(m["date"]).all() or b.groupby("model").qualifies.sum().astype(int).to_dict()!=wm["qualified"]:raise ValueError("Ratings lock coverage")
        rd,rs=grade_goalies(b,starts,finals)
        extras.append(("goalie_ratings_graded",rd))
    if m.get("paper_boards",{}).get("status")=="FROZEN_RESEARCH":
        name="paper_boards.csv"
        if name not in m["output_hashes"]:raise ValueError("Missing frozen paper hash")
        b=pd.read_csv(root/name)
        if not b.date.eq(m["date"]).all() or paper_coverage(b)!=m["paper_boards"]["coverage"]:raise ValueError("Paper lock coverage")
        pd_graded,ps=grade_paper(b,finals)
        extras.append(("paper_boards_graded",pd_graded))
    mts=ts.iloc[:0].copy();mgs=ts.iloc[:0].copy()
    if m.get("master_models",{}).get("status")=="FROZEN_RESEARCH":
        wm=m["master_models"];names=("master_team_comparison.csv","master_goalie_comparison.csv")
        if any(n not in m["output_hashes"] for n in names):raise ValueError("Missing frozen master hash")
        b=pd.read_csv(root/names[0],keep_default_na=True).fillna({"team":""})
        if not b.date.eq(m["date"]).all() or master_coverage(b)!=wm["team"]:raise ValueError("Master team lock coverage")
        mtd,mts=grade_master(b,finals)
        b=pd.read_csv(root/names[1],dtype={"goalie_id":str})
        if not b.date.eq(m["date"]).all() or len(b)!=wm["goalie"]["rows"] or int(b.qualifies.sum())!=wm["goalie"]["qualified"]:raise ValueError("Master goalie lock coverage")
        mgd,mgs=grade_goalies(b,starts,finals)
        extras.extend([("master_team_graded",mtd),("master_goalie_graded",mgd)])
        if m.get("playable_v2",{}).get("status")=="LOCKED":
            pm=m["playable_v2"];name="playable_v2_card.csv"
            if name not in m["output_hashes"]:raise ValueError("Missing Playable v2 hash")
            card=pd.read_csv(root/name,dtype={"goalie_id":str})
            if playable_coverage(card)!=pm["coverage"] or not card.date.eq(m["date"]).all():raise ValueError("Playable v2 lock coverage")
            pvd=grade_playable(card,mtd,mgd)
            pvs=playable_ledger_rows(pvd,m["date"],"PLAYABLE_V2" if not a.replay else "REPLAY_ONLY",artifact["workflow_run"]["id"],pm["labels"])
            pvp=Path("data/results/playable_v2_ledger.csv");pvl=pd.read_csv(pvp) if pvp.exists() else pd.DataFrame(columns=PLAYABLE_LEDGER)
            if not a.replay:pvl=pvs.copy() if pvl.empty else pd.concat([pvl,pvs],ignore_index=True)
            if pvl.duplicated(["date","prop"]).any():raise ValueError("Duplicate Playable v2 ledger date")
            extras.extend([("playable_v2_graded",pvd),("playable_v2_summary",pvs),("playable_v2_ledger",pvl)])
            print("=== PLAYABLE V2 RESULTS ===");print(pvs.to_csv(index=False));print("=== END PLAYABLE V2 RESULTS ===")
    summary=pd.concat([ts,gs,ats,ss,strict_summary,ms,ws,bs_control,rs,ps,mts,mgs],ignore_index=True)
    summary.insert(0,"date",m["date"]);summary.insert(1,"cohort",cohort);summary.insert(2,"source_run_id",artifact["workflow_run"]["id"])
    ledger_path=a.ledger or ("data/results/prospective_shadow_ledger.csv" if not a.replay else None)
    ledger=pd.read_csv(ledger_path) if ledger_path else summary.iloc[:0].copy()
    # Replays never enter the prospective ledger.
    if not a.replay:ledger=pd.concat([ledger,summary],ignore_index=True)
    if not ledger.empty and not ledger.cohort.eq("CLEAN_SHADOW_PREGAME").all():raise ValueError("Nonprospective row in ledger")
    aggregate=cumulative(ledger)
    if "atg_strict_counts" in m:
        extras.append(("atg_strict_consensus_ledger",ledger[ledger.market.eq("atg_consensus")].copy()))
        extras.append(("atg_fallback_guard_ledger",ledger[ledger.market.eq("atg_fallback_guard")].copy()))
    out.mkdir(parents=True,exist_ok=True)
    for name,frame in [("totals_graded",td),("goalies_graded",gd),("atg_graded",ad),("summary",summary),("prospective_ledger",ledger),("cumulative",aggregate)]+extras:
        frame.to_csv(out/(name+".csv"),index=False)
    meta={"date":m["date"],"cohort":cohort,"source_run_id":artifact["workflow_run"]["id"],"source_artifact_id":artifact["id"],"lock_hash":digest(root/"manifest.json"),"outcome_hashes":{k:digest(v) for k,v in [("team",a.team_games),("goalie",a.goalie_features),("skater",a.skater_games)]},"summary_sha256":digest(out/"summary.csv"),"games":len(finals),"ledger_rows":len(ledger),"official_records_changed":False}
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    print("=== UNIFIED GRADE MANIFEST ===");print(json.dumps(meta,indent=2));print("=== UNIFIED GRADE SUMMARY ===");print(summary.to_csv(index=False));print("=== END UNIFIED GRADE ===")
    if "model_basis" in ad:
        print("=== ATG BASIS SUMMARY ===");print(bs.to_csv(index=False));print("=== END ATG BASIS SUMMARY ===")
    if "goalie_consensus_counts" in m:
        print("=== CONSENSUS SUMMARY ===");print(cs.to_csv(index=False));print("=== END CONSENSUS SUMMARY ===")
if __name__=="__main__":main()
