"""Frozen three-way ATG price agreement. Research only."""
import numpy as np
import pandas as pd
from .atg_pregame import MODELS, price_comparison
from .odds import american_to_decimal

KEYS=["date","game","player_id"]

def strict_board(priced):
    d=priced.copy()
    if d.duplicated(KEYS).any() or d[KEYS].isna().any().any():
        raise ValueError("Invalid ATG identity")
    if not d[MODELS].apply(lambda x:x.between(0,1)).all().all():
        raise ValueError("Invalid probabilities")
    flags=[m+"_qualifies" for m in MODELS]
    if not d[flags].isin([True,False]).all().all():
        raise ValueError("Invalid price flags")
    recalculated=price_comparison(d.drop(columns="odds_american"),d[KEYS+["odds_american"]])
    if not np.array_equal(d[flags].to_numpy(),recalculated[flags].to_numpy()):
        raise ValueError("Frozen flags disagree with fixed gates")
    d["qualifies"]=d[flags].all(axis=1)
    fallback=d.model_basis.fillna("").str.contains("limited_history_fallback|rookie_projection_fallback",regex=True)
    d["fallback_guard_qualifies"]=d["official_probability_qualifies"] & (~fallback | d.qualifies)
    d["probability"]=d[MODELS].min(axis=1)
    d["consensus_edge"]=d[[m+"_edge" for m in MODELS]].min(axis=1)
    d["consensus_ev"]=d[[m+"_ev" for m in MODELS]].min(axis=1)
    return d[KEYS+["player_name","team","model_basis","odds_american",*MODELS,*flags,"qualifies","probability","consensus_edge","consensus_ev","fallback_guard_qualifies"]]

def grade_strict(frozen, graded):
    from .daily_shadow_grading import summary
    expected=strict_board(graded)
    d=frozen.merge(expected,on=KEYS,suffixes=("","_check"),validate="one_to_one")
    if len(d)!=len(frozen) or len(d)!=len(expected):raise ValueError("Strict board coverage")
    for col in expected.columns.difference(KEYS):
        if pd.api.types.is_numeric_dtype(expected[col]):
            if not np.allclose(d[col],d[col+"_check"],atol=1e-10,rtol=0):raise ValueError("Strict lock mismatch "+col)
        elif not d[col].eq(d[col+"_check"]).all():raise ValueError("Strict lock mismatch "+col)
    d=frozen.merge(graded[KEYS+["result","target","goals"]],on=KEYS,validate="one_to_one")
    d["profit"]=np.where(d.result.eq("WIN"),d.odds_american.map(american_to_decimal)-1,np.where(d.result.eq("LOSS"),-1.,0.))
    # Evaluate calibration only on selected rows: min is a conservative bound,
    # not an independently fitted probability model.
    q=d[d.qualifies].copy()
    s=summary("atg_consensus","unanimous_all_gates",q,"probability","target")
    s["candidate_count"]=len(d)
    guard=d[d.fallback_guard_qualifies].copy()
    guard["qualifies"]=True
    # The guard changes eligibility only; the original official estimate is kept.
    gs=summary("atg_fallback_guard","official_with_fallback_challenger_gate",guard,"official_probability","target")
    gs["candidate_count"]=len(d)
    return d,pd.DataFrame([s,gs])
