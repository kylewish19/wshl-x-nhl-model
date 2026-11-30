"""Retrospective end-to-end smoke test; never writes prospective ledgers."""
import argparse,json,tempfile
from pathlib import Path
import joblib
import pandas as pd
from run_daily_core import history
from run_atg_pregame import digest
from goalie_workload_live import build
from assemble_core_slate import TEAM_NAMES
from wshlx_nhl.margin_consensus_shadow import pregame_margin_features
from wshlx_nhl.moneyline_shadow import board,grade
from wshlx_nhl.daily_shadow_grading import grade_goalies
from wshlx_nhl.atg_strict_consensus import strict_board,grade_strict
from audit_nov28_followup import final_games

def main():
    p=argparse.ArgumentParser()
    for n in ["root","archive","margin","out"]:p.add_argument("--"+n,required=True)
    a=p.parse_args();root=Path(a.root);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    assert digest(a.margin)=="9c44fd3ac84779c38589495d6336a0d1a5233896c29b8555dbf388223dae0b80"
    margin=joblib.load(a.margin)["margin_class"]
    reports=[]
    for suffix in ["25","28"]:
        date="2026-11-"+suffix
        core=root/("core"+suffix);groot=root/("grade"+suffix)/("shadow_grade" if suffix=="25" else "research")
        c=pd.read_csv(core/(date+"_core_candidates.csv"))
        locked=pd.read_csv(core/(date+"_goalie_predictions.csv"),dtype={"goalie_id":str})
        with tempfile.TemporaryDirectory() as tmp:
            tp,gp,meta=history(a.archive,date,Path(tmp),False)
            t=pd.read_parquet(tp);g=pd.read_parquet(gp)
            w=build(locked,g,t,date)
            m=board(c,pregame_margin_features(t,c.game.unique(),date),margin,TEAM_NAMES)
        _,actual=final_games(date,set(c.game))
        finals=actual[actual.is_home.eq(1)][["date","game","goals_for","goals_against"]].assign(home_margin=lambda x:x.goals_for-x.goals_against)
        frozen=pd.read_csv(groot/"goalies_graded.csv",dtype={"goalie_id":str})
        starts=frozen[frozen.model.eq("v0_2")&frozen.result.ne("VOID")][["date","game","goalie_id","team","saves"]]
        wd,ws=grade_goalies(w,starts,finals)
        md,ms=grade(m,finals)
        # Use the previously frozen matched ATG estimates, never refit with outcomes.
        ag=pd.read_csv(groot/"atg_graded.csv")
        if "model_basis" not in ag:
            keys=["date","game","player_id"]
            ag=ag.merge(c[c.market.eq("anytime_goal")][keys+["model_basis"]],on=keys,validate="one_to_one")
        sd,ss=grade_strict(strict_board(ag),ag)
        for name,frame in [("goalie",wd),("moneyline",md),("atg",sd)]:frame.to_csv(out/(date+"_"+name+".csv"),index=False)
        s=pd.concat([ws,ms,ss],ignore_index=True);s.insert(0,"date",date);reports.append(s)
        print("HISTORY",date,meta["last_date"],meta["games"],"GOALIE BOARD",len(w),"ML",len(m),"ATG",len(sd))
    summary=pd.concat(reports,ignore_index=True);summary.to_csv(out/"summary.csv",index=False)
    print("=== SMOKE SUMMARY ===");print(summary.to_csv(index=False));print("=== END SMOKE ===")
    (out/"manifest.json").write_text(json.dumps({"status":"RETROSPECTIVE_DIAGNOSTIC_ONLY","dates":["2026-11-25","2026-11-28"],"official_changed":False,"notes":["Fixed challenger training; dated history reconstructed before target. Historical results already known; no new prospective picks.","Goalie grading uses frozen saves to preserve original settlement. Fresh final team results checked by existing parser."]},indent=2))
if __name__=="__main__":main()
