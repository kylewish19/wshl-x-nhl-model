"""Publish a reviewed fresh grade only, into its own append-only ledger."""
import argparse,json,shutil,tempfile
from pathlib import Path
import pandas as pd
from dec08_prospective import artifact,verify_hashes,load_json,CONFIG,api
from run_atg_pregame import digest
from wshlx_nhl.dec08_research_ledger import report,GOALIES,ATG,GK,AK,FIRST

COHORT="FRESH_DEC08_RESEARCH"
FILES=("goalie_graded.csv","atg_graded.csv","summary.csv")
PAIR=("goalie_paired_graded.csv","goalie_paired_summary.csv")

def read(root,name):
    return pd.read_csv(root/name,dtype={"date":str,"goalie_id":str,"player_id":str})

def empty(market):
    cols=(GK+["over_probability","over_target","selection"] if market=="goalie" else AK+["target","model_basis"])
    return pd.DataFrame(columns=cols+["model","result","qualifies","profit","odds_american","probability"])

def frozen_equal(graded,locked,keys):
    # Exact identity coverage and original probability, price and gate values.
    if graded.duplicated(keys).any() or locked.duplicated(keys).any():raise ValueError("Duplicate frozen rows")
    cols=list(locked.columns)
    if not set(cols)<=set(graded.columns):raise ValueError("Missing frozen grade fields")
    a=graded[cols].sort_values(keys).reset_index(drop=True)
    b=locked[cols].sort_values(keys).reset_index(drop=True)
    pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=0,atol=1e-10)

def grade_frames(root):
    m=load_json(root/"manifest.json")
    if m["cohort"]!=COHORT or m["official_changed"] is not False or m["date"]<FIRST:raise ValueError("Not fresh grade")
    required=set(FILES)
    if any(n in m["hashes"] for n in PAIR):required.update(PAIR)
    if set(m["hashes"])!=required:raise ValueError("Unexpected grade members")
    verify_hashes(root,m["hashes"])
    g=read(root,PAIR[0]) if PAIR[0] in required else empty("goalie")
    a=read(root,"atg_graded.csv");u=read(root,"goalie_graded.csv")
    for x in (g,a,u):
        if not x.date.eq(m["date"]).all():raise ValueError("Grade date mismatch")
    return m,g,a,u

def rebuild(root,extra=None):
    paths=sorted((root/"dates").glob("*")) if (root/"dates").exists() else []
    if extra is not None:paths.append(extra)
    seen_dates=set();seen_sources=set();seen_grades=set();g=[];a=[];u=[]
    for p in paths:
        m,x,y,z=grade_frames(p)
        v=load_json(p/"publication.json")
        if v["date"]!=m["date"] or v["source_artifact"]!=m["source_artifact"] or v["grade_manifest_sha256"]!=digest(p/"manifest.json"):raise ValueError("Publication source mismatch")
        if m["date"] in seen_dates or m["source_artifact"] in seen_sources or v["grade_artifact"] in seen_grades:raise ValueError("Already published date or artifact")
        seen_dates.add(m["date"]);seen_sources.add(m["source_artifact"]);seen_grades.add(v["grade_artifact"])
        g.append(x);a.append(y);u.append(z)
    def combine(rows,market):
        nonempty=[r for r in rows if len(r)]
        return pd.concat(nonempty,ignore_index=True) if nonempty else empty(market)
    return report(combine(g,"goalie"),combine(a,"atg"),combine(u,"goalie"),seen_dates)

def publish(req,root):
    date=req["date"];cfg=load_json(CONFIG)
    if date<cfg["first_eligible_date"] or (root/"dates"/date).exists():raise ValueError("Already published or ineligible date")
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);grade=p/"grade";lock=p/"lock"
        run=json.loads(api(f"runs/{req['grade_run']}"))
        if run["path"]!=".github/workflows/dec08-prospective-challengers.yml" or run["head_branch"]!="main":raise ValueError("Wrong grade workflow")
        ga=artifact(req["grade_run"],req["grade_artifact"],"dec08-prospective-grade-"+date,grade,req)
        m,g,a,u=grade_frames(grade)
        if m["date"]!=date:raise ValueError("Wrong grade date")
        run=json.loads(api(f"runs/{m['source_run']}"))
        if run["path"]!=".github/workflows/dec08-prospective-challengers.yml" or run["head_branch"]!="main":raise ValueError("Wrong lock workflow")
        la=artifact(m["source_run"],m["source_artifact"],"dec08-prospective-"+date,lock)
        lm=load_json(lock/"manifest.json")
        if lm["date"]!=date or lm["status"]!="FRESH_RESEARCH_PENDING_ARTIFACT_VERIFICATION" or lm["official_changed"] is not False or lm["bundle_sha256"]!=cfg["bundle_sha256"]:raise ValueError("Invalid fresh lock")
        if not pd.Timestamp(lm["created_utc"])<=pd.Timestamp(la["created_at"])<pd.Timestamp(lm["first_puck_utc"])<pd.Timestamp(ga["created_at"]):raise ValueError("Invalid artifact chronology")
        verify_hashes(lock,lm["hashes"])
        b=read(lock,"goalie.csv");c=read(lock,"goalie_controls.csv");common=read(lock,"goalie_common.csv")
        ab=pd.concat([read(lock,"atg.csv"),read(lock,"atg_controls.csv")],ignore_index=True)
        if len(b)!=lm["goalie_rows"] or len(ab)!=lm["atg_rows"]+lm["atg_control_rows"] or len(common)!=lm["common_goalie_lines"] or len(c)!=lm["goalie_control_rows"]:raise ValueError("Source count mismatch")
        paired=pd.concat([b.merge(common,on=GK,validate="many_to_one"),c],ignore_index=True)
        frozen_equal(u,b,GK+["model"])
        if len(paired) or len(g):frozen_equal(g,paired,GK+["model"])
        frozen_equal(a,ab,AK+["model"])
        meta=dict(date=date,source_run=m["source_run"],source_artifact=m["source_artifact"],source_zip_digest=la["digest"],grade_run=req["grade_run"],grade_artifact=ga["id"],grade_zip_digest=ga["digest"],grade_manifest_sha256=digest(grade/"manifest.json"),cohort=COHORT)
        (grade/"publication.json").write_text(json.dumps(meta,indent=2)+"\n")
        result=rebuild(root,grade)
        dest=root/"dates"/date
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(grade,dest)
        (root/"cumulative.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print(json.dumps(result,indent=2,allow_nan=False))

def main():
    p=argparse.ArgumentParser();p.add_argument("--request",required=True);p.add_argument("--root",default="data/results/dec08_prospective")
    a=p.parse_args();r=load_json(a.request)
    if r["mode"]=="idle":return
    if r["mode"]!="publish":raise ValueError("Unknown publication request")
    publish(r,Path(a.root))
if __name__=="__main__":main()
