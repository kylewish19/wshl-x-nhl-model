"""Separate prospective lock/grade harness. Never changes canonical ledgers."""
import argparse,json,subprocess,tempfile
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from restore_frozen_inputs import restore_bytes
from run_atg_pregame import digest,live_cutoff
from run_daily_core import history
from goalie_workload_live import current_rows
from wshlx_nhl import goalie_pace_challenger as pace, atg_low_history_challenger as low
from wshlx_nhl.daily_shadow import price_fields
from wshlx_nhl.daily_shadow_grading import grade_goalies,settle,summary
from grade_daily_core import fetch_outcomes,outcomes
REPO="kylewish19/wshl-x-nhl-model"
CONFIG=Path("config/dec08_challenger_bundle.json")

def api(p):return subprocess.check_output(["gh","api",f"repos/{REPO}/actions/{p}"])
def load_json(p):return json.loads(Path(p).read_text())
def artifact(run,aid,name,dest,expected=None):
    r=json.loads(api(f"runs/{run}"))
    if r["conclusion"]!="success":raise ValueError("Source run not successful")
    a=[x for x in json.loads(api(f"runs/{run}/artifacts"))["artifacts"] if x["id"]==aid]
    if len(a)!=1 or a[0]["name"]!=name or a[0]["expired"]:raise ValueError("Wrong source artifact")
    a=a[0]
    if expected and (a["digest"]!=expected["zip_digest"] or a["size_in_bytes"]!=expected["size_bytes"]):raise ValueError("Pinned artifact changed")
    restore_bytes(api(f"artifacts/{aid}/zip"),dict(key=name,size_bytes=a["size_in_bytes"],zip_digest=a["digest"],members={}),dest)
    return a

def verify_hashes(root,hashes):
    for p,h in hashes.items():
        if digest(root/p)!=h:raise ValueError("Frozen member mismatch "+p)

def goalie_board(bundle,b,starts,teams,date):
    b=b.reset_index(drop=True)
    x=current_rows(b,starts,teams,date)
    for c in ["team","opponent","goalie_id"]:x[c]=b[c]
    x=pace.goalie_features(x,starts,teams)
    ps=pace.predict(bundle,x,b.line)
    rows=[]
    for i,r in b.iterrows():
        for name,v in ps.items():
            p=float(v["prob"][float(r.line)][i])
            sides=[(s,price_fields(q,int(r[odds]),.04)) for s,q,odds in [("Over",p,"over_odds"),("Under",1-p,"under_odds")]]
            side,fields=max(sides,key=lambda k:k[1]["expected_roi"])
            rows.append(dict(date=date,game=r.game,goalie_id=str(r.goalie_id),goalie_name=r.goalie_name,team=r.team,line=r.line,model=name,over_probability=p,expected_shots=float(v["shots"][i]),expected_saves=float(v["saves"][i]),selection=side,**fields))
    return pd.DataFrame(rows,columns=["date","game","goalie_id","goalie_name","team","line","model","over_probability","expected_shots","expected_saves","selection","probability","odds_american","edge","expected_roi","qualifies"])

def atg_board(bundle,b,date):
    if not b.date.astype(str).eq(date).all() or b.duplicated(["game","player_id"]).any():raise ValueError("Invalid ATG board")
    # Scope matches original fallback basis, not a career-GP approximation.
    x=b[b.model_basis.str.contains("limited_history_fallback|rookie_projection_fallback",regex=True,na=False)].copy()
    cols=["date","game","player_id","player_name","team","model_basis","odds_american","model","probability","edge","expected_roi","qualifies"]
    rows=[]
    if len(x):
        q=low.predict(bundle,x)
        for r,p in zip(x.itertuples(),q):
            fields=price_fields(float(p),int(r.odds_american),.05)
            rows.append(dict(date=date,game=r.game,player_id=int(r.player_id),player_name=r.player_name,team=r.team,model_basis=r.model_basis,model="low_history_logistic",**fields))
    return pd.DataFrame(rows,columns=cols)

def pregame(req,archive,out):
    cfg=load_json(CONFIG);date=req["date"]
    if date<cfg["first_eligible_date"]:raise ValueError("Not fresh research date")
    if out.exists():raise ValueError("Refuse overwrite")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);core=root/"core";research=root/"research";frozen=root/"bundle"
        cm=artifact(req["core_run"],req["core_artifact"],"nhl-core-slate-"+date,core)
        rm=artifact(req["research_run"],req["research_artifact"],"unified-daily-shadows-"+date,research)
        lock=load_json(core/(date+"_lock_manifest.json"));m=load_json(research/"manifest.json")
        if lock["date"]!=date or m["date"]!=date or m["core_artifact_id"]!=cm["id"] or m["core_run_id"]!=req["core_run"]:raise ValueError("Source chain mismatch")
        if lock["status"]!="PREGAME_PENDING_ARTIFACT_VERIFICATION" or m["status"]!="PREGAME_PENDING_ARTIFACT_VERIFICATION":raise ValueError("Not full pregame sources")
        verify_hashes(core,lock["hashes"]);verify_hashes(research,m["output_hashes"])
        if digest(core/(date+"_core_candidates.csv"))!=m["source_hashes"]["candidates"] or digest(core/(date+"_goalie_predictions.csv"))!=m["source_hashes"]["goalie"]:raise ValueError("Source member mismatch")
        c=pd.read_csv(core/(date+"_core_candidates.csv"))
        games=set(c.game);first=live_cutoff(date,games)
        if any(pd.Timestamp(a["created_at"])>=first for a in [cm,rm]) or pd.Timestamp(lock["first_puck_utc"])!=first or pd.Timestamp(m["first_puck_utc"])!=first:raise ValueError("Cutoff mismatch")
        a=artifact(cfg["run_id"],cfg["artifact_id"],"dec08-fixed-pace-atg-challenger-research",frozen,cfg)
        p=frozen/"research_bundle.joblib"
        if digest(p)!=cfg["bundle_sha256"]:raise ValueError("Bundle mismatch")
        b=joblib.load(p)
        tp,gp,hm=history(Path(archive),date,root,False)
        if hm["prepared_hashes"]!=lock["history"]["prepared_hashes"]:raise ValueError("Original history parity not established")
        gb=goalie_board(b["goalie"],pd.read_csv(core/(date+"_goalie_predictions.csv"),dtype={"goalie_id":str,"date":str}),pd.read_parquet(gp),pd.read_parquet(tp),date)
        ab=atg_board(b["atg"],pd.read_csv(research/"atg/matched_prices.csv"),date)
        out.mkdir()
        gb.to_csv(out/"goalie.csv",index=False);ab.to_csv(out/"atg.csv",index=False)
        now=pd.Timestamp.now(tz="UTC")
        if now>=first:raise ValueError("Missed fresh lock")
        meta=dict(date=date,status="FRESH_RESEARCH_PENDING_ARTIFACT_VERIFICATION",games=sorted(games),first_puck_utc=str(first),created_utc=str(now),core_run=req["core_run"],core_artifact=cm["id"],research_run=req["research_run"],research_artifact=rm["id"],bundle_sha256=cfg["bundle_sha256"],official_changed=False,history=hm,hashes={p.name:digest(p) for p in out.iterdir()},goalie_rows=len(gb),atg_rows=len(ab))
        (out/"manifest.json").write_text(json.dumps(meta,indent=2))
        print(json.dumps(meta,indent=2))

def grade(req,out):
    cfg=load_json(CONFIG);date=req["date"]
    if date<cfg["first_eligible_date"] or out.exists():raise ValueError("Invalid new grade request")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        a=artifact(req["run_id"],req["artifact_id"],"dec08-prospective-"+date,root)
        m=load_json(root/"manifest.json")
        if m["date"]!=date or m["status"]!="FRESH_RESEARCH_PENDING_ARTIFACT_VERIFICATION" or m["official_changed"] or m["bundle_sha256"]!=cfg["bundle_sha256"]:raise ValueError("Wrong lock")
        if not pd.Timestamp(m["created_utc"])<=pd.Timestamp(a["created_at"])<pd.Timestamp(m["first_puck_utc"]):raise ValueError("Late lock")
        verify_hashes(root,m["hashes"])
        games=set(m["games"])
        t,g,s=fetch_outcomes(date,games);f,starts,skaters=outcomes(t,g,s,date,games)
        gb=pd.read_csv(root/"goalie.csv",dtype={"goalie_id":str,"date":str})
        ab=pd.read_csv(root/"atg.csv",dtype={"date":str})
        if len(gb)!=m["goalie_rows"] or len(ab)!=m["atg_rows"]:raise ValueError("Lock coverage")
        gd,gs=grade_goalies(gb,starts,f)
        out.mkdir();gd.to_csv(out/"goalie_graded.csv",index=False)
        if len(ab):
            sk=skaters[["date","game","player_id","team","goals"]].rename(columns={"team":"actual_team"})
            ab=ab.merge(sk,on=["date","game","player_id"],how="left",validate="one_to_one")
            played=ab.goals.notna()
            if (played & ab.team.ne(ab.actual_team)).any():raise ValueError("ATG outcome team mismatch")
            ab["target"]=np.where(played,ab.goals.gt(0).astype(int),np.nan)
            ab=settle(ab,ab.target.eq(1),~played)
        else:
            for c in ["result","profit","target"]:ab[c]=pd.Series(dtype=float)
        ats=summary("anytime_goal","low_history_logistic",ab,"probability","target")
        ab.to_csv(out/"atg_graded.csv",index=False)
        report=pd.concat([gs,pd.DataFrame([ats])],ignore_index=True)
        report.insert(0,"date",date);report.to_csv(out/"summary.csv",index=False)
        (out/"manifest.json").write_text(json.dumps(dict(date=date,source_run=req["run_id"],source_artifact=a["id"],cohort="FRESH_DEC08_RESEARCH",official_changed=False,hashes={p.name:digest(p) for p in out.iterdir()}),indent=2))
        print(report.to_csv(index=False))

def main():
    p=argparse.ArgumentParser();p.add_argument("--request",required=True);p.add_argument("--archive");p.add_argument("--out",required=True)
    a=p.parse_args();r=load_json(a.request)
    if r["mode"]=="pregame":pregame(r,a.archive,Path(a.out))
    elif r["mode"]=="grade":grade(r,Path(a.out))
    else:raise ValueError("Unknown mode")
if __name__=="__main__":main()
