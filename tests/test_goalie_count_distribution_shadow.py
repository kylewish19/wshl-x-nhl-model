import numpy as np
import pytest
from wshlx_nhl.goalie_count_distribution_shadow import GRID,empirical_pmf,nb_pmf,mix,paired_interval
from wshlx_nhl.goalie_workload_challenger import residual_cdf

def test_empirical_count_distribution():
    mu=np.array([1.2,20.,30.])
    res=np.array([-4.,0.,2.,6.])
    p=empirical_pmf(mu,res)
    assert p.shape==(3,81)
    assert np.allclose(p.sum(axis=1),1)
    assert (p>=0).all()
    assert p[0,0]==.25
    for l in [19.5,22.5,25.5,28.5,31.5]:
        assert np.allclose(p[:,GRID>l].sum(axis=1),residual_cdf(res,mu,l))

def test_nb_and_mix():
    a=nb_pmf([12,30],0.02);b=nb_pmf([12,30],0)
    p=mix(a,b,[0.,1.])
    assert np.allclose(p[0],b[0]) and np.allclose(p[1],a[1])
    assert np.allclose(p.sum(axis=1),1)
    assert (p>=-1e-12).all()
    with pytest.raises(ValueError):mix(a,b,[0.,1.5])

def test_bootstrap_game_cluster_constant_delta():
    lo,hi=paired_interval([.02,.02,.02,.02],[1,1,2,2])
    assert lo==pytest.approx(.02) and hi==pytest.approx(.02)
