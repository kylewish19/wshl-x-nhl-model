import math
import pytest
from wshlx_nhl.binary_market_controls import controls

def test_complement_and_fixed_shrink():
    r=controls(.7,-110,-110,.04)
    for name in ['official','no_vig','shrink50']:
        a,b=[x for x in r if x['model']==name]
        assert a['probability']+b['probability']==1
    assert [x for x in r if x['model']=='shrink50' and x['side']=='A'][0]['probability']==pytest.approx(.6)
    assert not any(x['qualifies'] for x in r if x['model']=='no_vig')
def test_reversal_symmetry():
    a=controls(.4,140,-170,.03)
    b=controls(.6,-170,140,.03)
    for x,y in zip(a,b[1::-1]+b[3:1:-1]+b[5:3:-1]):
        assert x['probability']==pytest.approx(y['probability'])
        assert x['qualifies']==y['qualifies']
@pytest.mark.parametrize('p,a,b,e',[(float('nan'),100,-110,.04),(1.2,100,-110,.04),(.5,0,-110,.04),(.5,100.1,-110,.04),(.5,100,-110,-.1)])
def test_invalid(p,a,b,e):
    with pytest.raises(ValueError):controls(p,a,b,e)

import pandas as pd
from wshlx_nhl.binary_market_controls import build_board,grade_board,coverage,validate,MARKETS

def sample():
    c=pd.DataFrame([dict(date="2026-12-02",game="AAA@BBB",market="spread",active=1,line=1.5,selection="Away",model_probability=.7,odds_american=-110),
                    dict(date="2026-12-02",game="AAA@BBB",market="spread",active=1,line=-1.5,selection="Home",model_probability=.3,odds_american=-110)])
    g=pd.DataFrame([dict(date="2026-12-02",game="AAA@BBB",goalie_id="123",line=23.5,team="AAA",goalie_name="Goalie",over_odds=-110,under_odds=-110,v0_2_over_probability=.7)])
    m=g[["date","game","goalie_id","line","team","goalie_name"]].assign(model="v0_2",over_probability=.7)
    return c,g,m,{"AAA":"Away","BBB":"Home"}

def test_daily_pair_and_settlement():
    b=build_board(*sample())
    assert len(b)==12 and coverage(b)[MARKETS[0]]["pairs"]==1
    finals=pd.DataFrame([dict(date="2026-12-02",game="AAA@BBB",home_margin=2)])
    starts=pd.DataFrame([dict(date="2026-12-02",game="AAA@BBB",goalie_id="123",team="AAA",saves=25)])
    d,s=grade_board(b,starts,finals)
    assert len(s)==6 and s.matched_rows.eq(1).all()
    assert s[s.market.eq(MARKETS[0])&s.model.eq("market_shrink_50")].paper_wins.iloc[0]==1
    assert s[s.market.eq(MARKETS[1])&s.model.eq("market_shrink_50")].paper_losses.iloc[0]==1
    assert s[s.model.eq("no_vig_control")].paper_count.eq(0).all()
    d,s=grade_board(b,starts.iloc[:0],finals)
    assert s[s.market.eq(MARKETS[0])].settled_rows.eq(0).all()
    assert s[s.market.eq(MARKETS[0])&s.model.eq("market_shrink_50")].paper_voids.iloc[0]==1

def test_reject_tampering_and_missing_pair():
    b=build_board(*sample())
    with pytest.raises(ValueError):validate(b.iloc[:-1])
    b.loc[b.index[0],"probability"]=.99
    with pytest.raises(ValueError):validate(b)
    c,g,m,t=sample()
    with pytest.raises(ValueError):build_board(c.iloc[:1],g,m,t)
    m.loc[0,"over_probability"]=.8
    with pytest.raises(ValueError):build_board(c,g,m,t)

def test_csv_roundtrip(tmp_path):
    b=build_board(*sample())
    p=tmp_path/"board.csv";b.to_csv(p,index=False)
    z=pd.read_csv(p,dtype={"identity":str},keep_default_na=False)
    validate(z)
    assert coverage(z)==coverage(b)
