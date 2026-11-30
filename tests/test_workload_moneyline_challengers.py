import numpy as np
import pandas as pd
import pytest
from wshlx_nhl.moneyline_shadow import board,grade
from wshlx_nhl.goalie_workload_challenger import residual_cdf

class Margin:
    classes_=[0,1,2,3]
    def predict_proba(self,x):return np.tile([.2,.2,.3,.3],(len(x),1))

def test_moneyline_shrink():
    c=pd.DataFrame(dict(date=["2026-11-30"]*2,game=["A@B"]*2,market=["moneyline"]*2,active=[1,1],selection=["Away","Home"],model_probability=[.5,.5],odds_american=[150,-180]))
    f=pd.DataFrame({"x":[1]},index=["A@B"])
    b=board(c,f,Margin(),{"A":"Away","B":"Home"})
    assert len(b)==8
    assert np.allclose(b.groupby("model").probability.sum(),1)
    assert not b.loc[b.model.eq("no_vig_control"),"qualifies"].any()
    p=b[b.team.eq("A")].set_index("model").probability
    assert p["market_shrink_50"]==pytest.approx((p["official_control"]+p["no_vig_control"])/2)
    d,s=grade(b,pd.DataFrame(dict(date=["2026-11-30"],game=["A@B"],home_margin=[-1])))
    assert len(s)==4 and d.loc[d.team.eq("A"),"result"].eq("WIN").all()
    with pytest.raises(ValueError):board(c.iloc[:1],f,Margin(),{"A":"Away","B":"Home"})

def test_residual_probability_monotonic():
    r=np.array([-2.,0.,2.])
    assert residual_cdf(r,[20],19.5)[0]==pytest.approx(2/3)
    assert residual_cdf(r,[20],21.5)[0]==pytest.approx(1/3)
    with pytest.raises(ValueError):residual_cdf([], [20], 20.5)
