import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from wshlx_nhl.dec08_research_ledger import GOALIES,ATG,report,validate
from wshlx_nhl.daily_shadow import price_fields
from wshlx_nhl.odds import american_to_decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from publish_dec08_research import rebuild,frozen_equal
from run_atg_pregame import digest

def fixtures(date="2026-12-09"):
    g=[];a=[]
    for i,(game,target) in enumerate([("A@B",1),("C@D",0),("E@F",None)]):
        for j,model in enumerate(GOALIES):
            p=.56+j*.01
            side="Over" if j%2==0 else "Under"
            price=-110 if side=="Over" else 110
            result="VOID" if target is None else "WIN" if target==int(side=="Over") else "LOSS"
            fields=price_fields(p if side=="Over" else 1-p,price,.04)
            g.append(dict(date=date,game=game,goalie_id=str(i+1),team=game[0],line=24.5,model=model,
                          over_probability=p,over_target=target,selection=side,result=result,
                          profit=american_to_decimal(price)-1 if result=="WIN" else -1 if result=="LOSS" else 0,**fields))
        for j,model in enumerate(ATG):
            p=.2+j*.01
            result="VOID" if target is None else "WIN" if target==1 else "LOSS"
            a.append(dict(date=date,game=game,player_id=str(i+100),team=game[0],model=model,
                model_basis="limited_history_fallback",target=target,result=result,
                profit=5 if result=="WIN" else -1 if result=="LOSS" else 0,**price_fields(p,500,.05)))
    g=pd.DataFrame(g);a=pd.DataFrame(a)
    return g,a,g[g.model.isin(GOALIES[-2:])].copy()

def test_report_distinct_common_counts_and_voids():
    g,a,u=fixtures()
    r=report(g,a,u,["2026-12-09"])
    assert r["goalie_common_lines"]==2 and r["atg_common_rows"]==2
    assert not r["goalie_interim_ready"] and not r["atg_interim_ready"]
    assert len(r["goalie_paired"])==7 and len(r["atg_paired"])==4
    assert len(r["goalie_deltas"])==12 and len(r["atg_deltas"])==6
    assert all(x["void_rows"]==1 for x in r["goalie_paired"]+r["atg_paired"])
    assert all(x["games"]==2 and x["cluster_bootstrap_95"] is not None for x in r["goalie_deltas"])
    assert r==report(g,a,u,["2026-12-09"])

def test_reject_duplicate_incomplete_old_and_bad_settlement():
    g,a,u=fixtures()
    for bad in [pd.concat([g,g.iloc[:1]]),g.iloc[1:],g.assign(date="2026-12-08"),g.assign(profit=999)]:
        with pytest.raises(ValueError):validate(bad,"goalie",GOALIES,True)
    bad=a.copy();bad.loc[0,"qualifies"]=not bad.loc[0,"qualifies"]
    with pytest.raises(ValueError):validate(bad,"atg",ATG,True)

def test_zero_rows_and_no_qualifiers():
    g,a,u=fixtures()
    r=report(g.iloc[:0],a.iloc[:0],u.iloc[:0],["2026-12-09"])
    assert r["goalie_common_lines"]==r["atg_common_rows"]==0
    assert r["graded_dates"]==["2026-12-09"]
    assert all(x["qualified"]==0 and x["roi"] is None for x in r["goalie_paired"]+r["atg_paired"])

def make_date(root,date,source,grade):
    p=root/"dates"/date;p.mkdir(parents=True)
    g,a,u=fixtures(date)
    for name,x in [("goalie_paired_graded.csv",g),("goalie_graded.csv",u),("atg_graded.csv",a),("summary.csv",pd.DataFrame({"x":[1]})),("goalie_paired_summary.csv",pd.DataFrame({"x":[1]}))]:
        x.to_csv(p/name,index=False)
    m=dict(date=date,cohort="FRESH_DEC08_RESEARCH",official_changed=False,source_artifact=source,source_run=1,
           hashes={f.name:digest(f) for f in p.iterdir()})
    (p/"manifest.json").write_text(json.dumps(m))
    (p/"publication.json").write_text(json.dumps(dict(date=date,source_artifact=source,grade_artifact=grade,grade_manifest_sha256=digest(p/"manifest.json"))))
    return p

def test_append_only_rebuild_and_hash_checks(tmp_path):
    p=make_date(tmp_path,"2026-12-09",10,20)
    r=rebuild(tmp_path);assert r["goalie_common_lines"]==2
    before={f.name:f.read_bytes() for f in p.iterdir()}
    q=make_date(tmp_path,"2026-12-10",11,21)
    assert rebuild(tmp_path)["goalie_common_lines"]==4
    assert before=={f.name:f.read_bytes() for f in p.iterdir()}
    with pytest.raises(ValueError):rebuild(tmp_path,p)
    v=json.loads((q/"publication.json").read_text());v["grade_artifact"]=20
    (q/"publication.json").write_text(json.dumps(v))
    with pytest.raises(ValueError):rebuild(tmp_path)
    (p/"goalie_graded.csv").write_text("tampered")
    with pytest.raises(ValueError):rebuild(tmp_path)

def test_frozen_equal_rejects_changed_probability():
    g,_,_=fixtures()
    locked=g.drop(columns=["result","profit","over_target"])
    frozen_equal(g,locked,["date","game","goalie_id","model"])
    with pytest.raises(AssertionError):frozen_equal(g.assign(probability=.99),locked,["date","game","goalie_id","model"])

def test_workload_metric_coverage():
    g,a,u=fixtures()
    g["expected_saves"]=25.
    g["saves"]=np.where(g.result.eq("VOID"),np.nan,22.)
    g["expected_shots"]=np.where(g.model.eq("v0_1"),np.nan,30.)
    g["shots_against"]=np.where(g.result.eq("VOID"),np.nan,25.)
    r=report(g,a,g[g.model.isin(GOALIES[-2:])],["2026-12-09"])
    v={x["model"]:x for x in r["goalie_paired"]}
    assert v["v0_1"]["shot_count"]==0 and v["v0_1"]["shot_mae"] is None
    assert v["team_pace"]["shot_count"]==2 and v["team_pace"]["shot_mae"]==5
    assert v["team_pace"]["save_mae"]==3

def test_attach_workload_to_frozen_and_graded():
    from dec08_prospective import attach_frozen_workload,attach_actual_workload
    from wshlx_nhl.dec08_research_ledger import GK
    g,_,_=fixtures()
    base=g[g.model.eq("v0_2")][GK].copy();base["v0_2_expected_shots"]=30.
    v3=base.rename(columns={"v0_2_expected_shots":"v0_3_expected_shots"})
    x=attach_frozen_workload(g,base,v3)
    assert x.loc[x.model.eq("v0_2"),"expected_shots"].eq(30).all()
    x["saves"]=np.where(x.result.eq("VOID"),np.nan,22.)
    starts=base.iloc[:2][["date","game","goalie_id"]].copy();starts["shots_against"]=25.
    y=attach_actual_workload(x,starts)
    assert y.loc[y.result.ne("VOID"),"shots_against"].eq(25).all()
    with pytest.raises(ValueError):attach_actual_workload(x,starts.iloc[:1])
