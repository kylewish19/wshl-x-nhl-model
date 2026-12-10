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
        # Matched-price artifacts omit is_home; reconstruct solely from the
        # original frozen game/team identity, never from postgame information.
        sides=x.game.str.split("@",expand=True)
        if sides.shape[1]!=2 or not (x.team.eq(sides[0]) ^ x.team.eq(sides[1])).all():
            raise ValueError("Invalid frozen ATG team identity")
        home=x.team.eq(sides[1]).astype(int)
        if "is_home" in x and not x.is_home.eq(home).all():raise ValueError("Frozen home flag mismatch")
        x["is_home"]=home
        q=low.predict(bundle,x)
        for r,p in zip(x.itertuples(),q):
            fields=price_fields(float(p),int(r.odds_american),.05)
            rows.append(dict(date=date,game=r.game,player_id=int(r.player_id),player_name=r.player_name,team=r.team,model_basis=r.model_basis,model="low_history_logistic",**fields))
    return pd.DataFrame(rows,columns=cols)

def matched_goalie_controls(new,existing,workload):
    keys=["date","game","goalie_id","team","line"]
    x=pd.concat([existing,workload],ignore_index=True)
    for frame in (x,new):
        frame["goalie_id"]=frame.goalie_id.astype(str)
        frame["date"]=frame.date.astype(str)
        if frame.duplicated(keys+["model"]).any():raise ValueError("Duplicate goalie model identity")
    models={"v0_1","v0_2","v0_3","poisson_empirical","short_mixture_empirical"}
    if set(x.model)!=models:raise ValueError("Incomplete goalie comparison models")
    complete=x.groupby(keys).model.nunique().rename("models").reset_index()
    complete=complete[complete.models.eq(5)][keys]
    # Save the original rows as locked, then compare on the exact common set.
    common=complete.merge(new[keys].drop_duplicates(),on=keys,validate="one_to_one")
    return x.merge(common,on=keys,validate="many_to_one"),common

def matched_atg_controls(new,source):
    keys=["date","game","player_id","team","model_basis","odds_american"]
    source=source.copy();source["date"]=source.date.astype(str)
    if new.duplicated(keys).any() or source.duplicated(keys).any():raise ValueError("Duplicate ATG identity")
    x=new[keys].merge(source,on=keys,validate="one_to_one")
    if len(x)!=len(new):raise ValueError("Incomplete ATG comparison")
    rows=[]
    for r in x.itertuples():
        for model in ["official_probability","shot_probability","boosting_calibrated"]:
            fields=price_fields(float(getattr(r,model)),int(r.odds_american),.05)
            if fields["qualifies"]!=getattr(r,model+"_qualifies"):raise ValueError("Frozen ATG gate mismatch")
            rows.append(dict(date=r.date,game=r.game,player_id=int(r.player_id),player_name=r.player_name,team=r.team,model_basis=r.model_basis,model=model,**fields))
    return pd.DataFrame(rows,columns=new.columns)

def attach_frozen_workload(controls,core,research):
    keys=["date","game","goalie_id","team","line"]
    out=controls.copy()
    for model,source in [("v0_2",core),("v0_3",research)]:
        col=model+"_expected_shots"
        x=source[keys+[col]].rename(columns={col:"frozen_shots"})
        z=out[out.model.eq(model)][keys].merge(x,on=keys,how="left",validate="one_to_one")
        if z.frozen_shots.isna().any():raise ValueError("Missing frozen workload")
        out.loc[out.model.eq(model),"expected_shots"]=z.frozen_shots.to_numpy()
    return out

def attach_actual_workload(graded,starts):
    keys=["date","game","goalie_id"]
    x=graded.merge(starts[keys+["shots_against"]],on=keys,how="left",validate="many_to_one")
    played=x.result.ne("VOID")
    if x.loc[played,"shots_against"].isna().any() or x.loc[played,"shots_against"].lt(x.loc[played,"saves"]).any():
        raise ValueError("Missing or invalid goalie shot outcome")
    return x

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
        original=pd.read_csv(core/(date+"_goalie_predictions.csv"),dtype={"goalie_id":str,"date":str})
        original_v3=pd.read_csv(core/(date+"_goalie_v03_research.csv"),dtype={"goalie_id":str,"date":str})
        if digest(core/(date+"_goalie_v03_research.csv"))!=m["source_hashes"]["research"]:raise ValueError("Research source mismatch")
        gb=goalie_board(b["goalie"],original,pd.read_parquet(gp),pd.read_parquet(tp),date)
        ab=atg_board(b["atg"],pd.read_csv(research/"atg/matched_prices.csv"),date)
        # Keep original comparators locked alongside the new models. If an old
        # research component failed, no paired comparison may be manufactured.
        gc,common=matched_goalie_controls(gb,pd.read_csv(research/"goalie_comparison.csv",dtype={"goalie_id":str,"date":str}),pd.read_csv(research/"goalie_workload_comparison.csv",dtype={"goalie_id":str,"date":str}))
        gc=attach_frozen_workload(gc,original,original_v3)
        ac=matched_atg_controls(ab,pd.read_csv(research/"atg/matched_prices.csv"))
        out.mkdir()
        gb.to_csv(out/"goalie.csv",index=False);ab.to_csv(out/"atg.csv",index=False)
        gc.to_csv(out/"goalie_controls.csv",index=False);common.to_csv(out/"goalie_common.csv",index=False);ac.to_csv(out/"atg_controls.csv",index=False)
        now=pd.Timestamp.now(tz="UTC")
        if now>=first:raise ValueError("Missed fresh lock")
        meta=dict(date=date,status="FRESH_RESEARCH_PENDING_ARTIFACT_VERIFICATION",games=sorted(games),first_puck_utc=str(first),created_utc=str(now),core_run=req["core_run"],core_artifact=cm["id"],research_run=req["research_run"],research_artifact=rm["id"],bundle_sha256=cfg["bundle_sha256"],official_changed=False,history=hm,hashes={p.name:digest(p) for p in out.iterdir()},goalie_rows=len(gb),atg_rows=len(ab),goalie_control_rows=len(gc),atg_control_rows=len(ac),common_goalie_lines=len(common))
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
        gc=pd.read_csv(root/"goalie_controls.csv",dtype={"goalie_id":str,"date":str})
        common=pd.read_csv(root/"goalie_common.csv",dtype={"goalie_id":str,"date":str})
        ac=pd.read_csv(root/"atg_controls.csv",dtype={"date":str})
        if len(gc)!=m["goalie_control_rows"] or len(ac)!=m["atg_control_rows"] or len(common)!=m["common_goalie_lines"]:raise ValueError("Control coverage")
        gd,gs=grade_goalies(gb,starts,f)
        gd=attach_actual_workload(gd,starts)
        out.mkdir();gd.to_csv(out/"goalie_graded.csv",index=False)
        keys=["date","game","goalie_id","team","line"]
        common_new=gb.merge(common,on=keys,validate="many_to_one")
        paired=pd.concat([common_new,gc],ignore_index=True)
        if len(paired):
            pg,ps=grade_goalies(paired,starts,f)
            pg=attach_actual_workload(pg,starts)
            pg.to_csv(out/"goalie_paired_graded.csv",index=False)
            ps.to_csv(out/"goalie_paired_summary.csv",index=False)
        ab=pd.concat([ab,ac],ignore_index=True)
        if len(ab):
            sk=skaters[["date","game","player_id","team","goals"]].rename(columns={"team":"actual_team"})
            ab=ab.merge(sk,on=["date","game","player_id"],how="left",validate="many_to_one")
            played=ab.goals.notna()
            if (played & ab.team.ne(ab.actual_team)).any():raise ValueError("ATG outcome team mismatch")
            ab["target"]=np.where(played,ab.goals.gt(0).astype(int),np.nan)
            ab=settle(ab,ab.target.eq(1),~played)
        else:
            ab["qualifies"]=ab.qualifies.astype(bool)
            for c in ["result","profit","target"]:ab[c]=pd.Series(dtype=float)
        ats=[summary("anytime_goal",name,ab[ab.model.eq(name)],"probability","target") for name in ["low_history_logistic","official_probability","shot_probability","boosting_calibrated"]]
        ab.to_csv(out/"atg_graded.csv",index=False)
        report=pd.concat([gs,pd.DataFrame(ats)],ignore_index=True)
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
