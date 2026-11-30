import pandas as pd
import pytest
from wshlx_nhl.moneyline_prospective import rows,append,COLUMNS

def fixture():
    date="2026-11-30"
    c=pd.DataFrame(dict(date=[date]*2,game=["A@B"]*2,market=["moneyline"]*2,active=[1,1],selection=["Away","Home"],model_probability=[.45,.55],odds_american=[150,-170]))
    f=pd.DataFrame(dict(date=[date],game=["A@B"],home_margin=[-2]))
    meta=dict(id=42,workflow_run=dict(id=41),created_at="2026-11-30T18:00:00Z")
    lock=dict(date=date,status="PREGAME_PENDING_ARTIFACT_VERIFICATION",first_puck_utc="2026-12-01T00:00:00Z")
    return c,f,meta,lock,{"A":"Away","B":"Home"}

def test_complete_paired_cohort():
    args=fixture();d=rows(*args)
    assert len(d)==1 and d.iloc[0].home_win==0 and d.iloc[0].home_margin==-2
    assert d.iloc[0].home_odds==-170 and d.iloc[0].away_odds==150
    assert d.iloc[0].official_home_probability==.55
    assert d.iloc[0].no_vig_home_probability==pytest.approx((170/270)/(170/270+.4))
    assert d.iloc[0].source_run_id==41
    prior=pd.DataFrame(columns=COLUMNS);h=pd.DataFrame({"date":["2026-11-28"]})
    result=append(prior,d,h)
    assert len(result)==1
    with pytest.raises(ValueError,match="Previously recorded"):append(result,d,h)
    with pytest.raises(ValueError,match="Previously recorded"):append(prior,d,pd.DataFrame({"date":["2026-11-30"]}))

def test_reject_incomplete_late_and_bad_probability():
    c,f,m,l,n=fixture()
    with pytest.raises(ValueError):rows(c.iloc[:1],f,m,l,n)
    with pytest.raises(ValueError,match="Nonpregame"):rows(c,f,{**m,"created_at":l["first_puck_utc"]},l,n)
    c.loc[0,"model_probability"]=.8
    with pytest.raises(ValueError):rows(c,f,m,l,n)
