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
