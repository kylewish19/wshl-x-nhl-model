"""Moneyline research comparisons. Market-aware probabilities are Stage B only."""
import numpy as np
import pandas as pd
from .daily_shadow import price_fields
from .daily_shadow_grading import settle,summary
from .atg_game_shadow import score
from .odds import american_to_implied

MODELS=("official_control","direct_margin_ml","no_vig_control","market_shrink_50")
def board(candidates,features,margin,team_names):
    c=candidates[candidates.market.eq("moneyline")&candidates.active.eq(1)].copy()
    if c.duplicated(["date","game","selection"]).any() or set(c.game)!=set(features.index):
        raise ValueError("Invalid moneyline coverage")
    if list(margin.classes_)!=[0,1,2,3]:raise ValueError("Invalid margin classes")
    pred=margin.predict_proba(features)
    if not np.isfinite(pred).all() or not np.allclose(pred.sum(axis=1),1):raise ValueError("Invalid margin probabilities")
    direct=pd.Series(pred[:,2]+pred[:,3],index=features.index)
    rows=[]
    for (date,game),g in c.groupby(["date","game"]):
        a,h=game.split("@")
        if len(g)!=2 or set(g.selection)!={team_names[a],team_names[h]} or not np.isclose(g.model_probability.sum(),1):
            raise ValueError("Incomplete moneyline pair")
        imp=g.odds_american.map(american_to_implied);den=imp.sum()
        for i,r in g.iterrows():
            home=r.selection==team_names[h];p=float(r.model_probability);nv=float(imp.loc[i]/den)
            for name,v in zip(MODELS,[p,float(direct[game] if home else 1-direct[game]),nv,.5*p+.5*nv]):
                fields=price_fields(v,r.odds_american,.03)
                if name=="no_vig_control":fields["qualifies"]=False
                rows.append(dict(date=date,game=game,team=h if home else a,selection=r.selection,model=name,**fields))
    return pd.DataFrame(rows)

def grade(b,finals):
    k=["date","game"]
    if b.duplicated(k+["team","model"]).any() or finals.duplicated(k).any():raise ValueError("Duplicate moneyline")
    d=b.merge(finals[k+["home_margin"]],on=k,how="left",validate="many_to_one")
    if d.home_margin.isna().any() or d.home_margin.eq(0).any():raise ValueError("Missing moneyline final")
    home=d.team.eq(d.game.str.split("@").str[1])
    d["target"]=d.home_margin.gt(0).eq(home).astype(int)
    d=settle(d,d.target.eq(1),np.zeros(len(d),dtype=bool))
    reports=[]
    for name,z in d.groupby("model"):
        x=z[z.team.eq(z.game.str.split("@").str[1])]
        if len(z)!=2*len(x):raise ValueError("Incomplete graded moneyline pairs")
        s=summary("moneyline_shadow",name,z,"probability","target")
        s.update(matched_rows=len(x),settled_rows=len(x),void_rows=0,**score(x.target,x.probability))
        reports.append(s)
    return d,pd.DataFrame(reports)
