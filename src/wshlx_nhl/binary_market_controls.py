"""Fixed research-only binary-market controls. No model fitting or outcome inputs."""
import math
from .odds import no_vig_two_way,american_to_implied,expected_roi

def controls(p,odds_a,odds_b,edge_floor):
    """Return complementary probabilities for official, no-vig and fixed 50% blend.
    Side A is over or +1.5. Neither direction is forced to qualify.
    Market control never qualifies; blend is Stage B only.
    """
    if not math.isfinite(p) or not 0<=p<=1:raise ValueError("Invalid model probability")
    if any(not math.isfinite(o) or abs(o)<100 or int(o)!=o for o in (odds_a,odds_b)):raise ValueError("Invalid American price")
    if not math.isfinite(edge_floor) or not 0<=edge_floor<=1:raise ValueError("Invalid edge")
    fair,_=no_vig_two_way(odds_a,odds_b)
    out=[]
    for model,a in [('official',p),('no_vig',fair),('shrink50',(p+fair)/2)]:
        for side,q,o in [('A',a,odds_a),('B',1-a,odds_b)]:
            edge=q-american_to_implied(o)
            ev=expected_roi(q,o)
            out.append(dict(model=model,side=side,probability=q,odds_american=o,edge=edge,expected_roi=ev,
                            qualifies=model!='no_vig' and edge>=edge_floor and ev>=.05))
    return out
