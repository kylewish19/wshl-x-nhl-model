import numpy as np
import pandas as pd
from wshlx_nhl.goalie_conditional_shadow import pooled,groups,enrich
from wshlx_nhl.goalie_workload_challenger import residual_cdf

def test_pooled_calibration_shrinkage_and_unseen_group():
    res=np.array([-2.,0.,2.,4.])
    mu=np.array([20.,20.,20.])
    gc=np.array([0,0,1,1]);gt=np.array([0,1,9])
    low,bias=pooled(res,mu,gc,gt,19.5)
    high,_=pooled(res,mu,gc,gt,22.5)
    assert (low>=high).all()
    assert low[0]<low[1]
    assert low[2]==residual_cdf(res,mu,19.5)[2]
    assert bias[0]<res.mean()<bias[1]
    assert bias[2]==res.mean()

def test_groups_are_pregame_only():
    d=pd.DataFrame(dict(is_home=[0,1],saves=[1,99],team_shots_against_r20=[30.,32.],opponent_shots_for_r20=[31.,33.]))
    sh=np.array([25.,33.]);cut=[28.,31.]
    assert groups(d,sh,cut).tolist()==[0,5]
    before=enrich(d)
    d["saves"]=0
    after=enrich(d)
    assert before.drop(columns="saves").equals(after.drop(columns="saves"))
