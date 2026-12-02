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

# Separate market names preserve existing research and official ledgers.
MARKETS=("goalie_saves_market_control","spread_market_control")
MODELS=("official_control","no_vig_control","market_shrink_50")
NAMES=dict(zip(("official","no_vig","shrink50"),MODELS))
KEYS=["date","market","game","identity","line"]
COLUMNS=KEYS+["team","opponent_team","goalie_name","side","selection","model","probability","odds_american","edge","expected_roi","qualifies"]

def build_board(candidates,official_goalies,matched_goalies,team_names):
    """Use exact core price pairs and the already identity-matched goalie board."""
    import pandas as pd
    rows=[]
    def add(base,p,a,b,edge,selections):
        for x in controls(p,a,b,edge):
            side=x["side"]
            rows.append(dict(base,selection=selections[side],**{**x,"model":NAMES[x["model"]]}))
    g=matched_goalies[matched_goalies.model.eq("v0_2")]
    keys=["date","game","goalie_id","line"]
    if g.duplicated(keys).any() or official_goalies.duplicated(keys).any():
        raise ValueError("Duplicate goalie pair")
    z=g.merge(official_goalies[keys+["team","goalie_name","over_odds","under_odds","v0_2_over_probability"]],on=keys,suffixes=("","_source"),validate="one_to_one")
    if len(z)!=len(g):raise ValueError("Missing matched goalie source")
    for x in z.itertuples():
        if x.team!=x.team_source or x.goalie_name!=x.goalie_name_source or abs(x.over_probability-x.v0_2_over_probability)>1e-10 or x.line%1!=.5 or not str(x.goalie_id).isdigit() or x.team not in x.game.split("@"):
            raise ValueError("Goalie source mismatch")
        add(dict(date=x.date,market=MARKETS[0],game=x.game,identity=str(x.goalie_id),line=x.line,team=x.team,opponent_team="",goalie_name=x.goalie_name),x.over_probability,x.over_odds,x.under_odds,.04,{"A":"Over","B":"Under"})
    c=candidates[candidates.market.eq("spread")&candidates.active.eq(1)]
    for (date,game),p in c.groupby(["date","game"]):
        a,h=game.split("@")
        if len(p)!=2 or set(p.line)!={-1.5,1.5} or set(p.selection)!={team_names[a],team_names[h]} or abs(p.model_probability.sum()-1)>1e-10:
            raise ValueError("Incomplete spread pair")
        x=p[p.line.eq(1.5)].iloc[0];y=p[p.line.eq(-1.5)].iloc[0]
        team=a if x.selection==team_names[a] else h
        opp=h if team==a else a
        add(dict(date=date,market=MARKETS[1],game=game,identity=team,line=1.5,team=team,opponent_team=opp,goalie_name=""),x.model_probability,x.odds_american,y.odds_american,.03,{"A":x.selection,"B":y.selection})
    b=pd.DataFrame(rows,columns=COLUMNS)
    validate(b)
    return b

def validate(b):
    import numpy as np
    if list(b.columns)!=COLUMNS or b.duplicated(KEYS+["model","side"]).any():
        raise ValueError("Invalid binary board schema or duplicate")
    if not b.market.isin(MARKETS).all() or not b.qualifies.isin([True,False]).all():
        raise ValueError("Invalid binary board flags")
    for _,g in b.groupby(KEYS,dropna=False):
        if len(g)!=6 or set(g.model)!=set(MODELS) or set(g.side)!={"A","B"}:
            raise ValueError("Incomplete binary pair")
        for col in ["team","opponent_team","goalie_name"]:
            if g[col].nunique(dropna=False)!=1:raise ValueError("Inconsistent pair identity")
        a=g[g.side.eq("A")];c=g[g.side.eq("B")]
        if len(a)!=3 or len(c)!=3 or a.odds_american.nunique()!=1 or c.odds_american.nunique()!=1 or a.selection.nunique()!=1 or c.selection.nunique()!=1:
            raise ValueError("Inconsistent pair price or side")
        base=a[a.model.eq(MODELS[0])].iloc[0]
        if base.market==MARKETS[0]:
            if base.line%1!=.5 or not str(base.identity).isdigit() or set(g.selection)!={"Over","Under"} or base.selection!="Over":raise ValueError("Invalid goalie identity or side")
        elif base.line!=1.5 or base.identity!=base.team or set([base.team,base.opponent_team])!=set(base.game.split("@")):
            raise ValueError("Invalid spread identity")
        expected=controls(base.probability,a.odds_american.iloc[0],c.odds_american.iloc[0],.04 if base.market==MARKETS[0] else .03)
        for x in expected:
            r=g[(g.model==NAMES[x["model"]])&(g.side==x["side"])].iloc[0]
            if any(not np.isclose(r[k],x[k],atol=1e-10,rtol=1e-10) for k in ["probability","edge","expected_roi"]) or bool(r.qualifies)!=x["qualifies"]:
                raise ValueError("Binary probability or gate mismatch")

def coverage(b):
    return {market:{"pairs":int(len(b[b.market.eq(market)])/6),
                    "qualified":{m:int(b.loc[b.market.eq(market)&b.model.eq(m),"qualifies"].sum()) for m in MODELS}}
            for market in MARKETS}

def grade_board(b,starts,finals):
    """Settle frozen pairs; probability metrics use only side A, void nonstarters."""
    import numpy as np
    import pandas as pd
    from .daily_shadow_grading import settle,summary
    from .atg_game_shadow import score
    validate(b)
    k=["date","game"]
    if finals.duplicated(k).any() or starts.duplicated(k+["goalie_id"]).any():raise ValueError("Duplicate outcomes")
    if not set(zip(b.date,b.game)).issubset(set(zip(finals.date,finals.game))):raise ValueError("Missing binary final")
    chunks=[]
    g=b[b.market.eq(MARKETS[0])].copy()
    if not g.empty:
        g=g.merge(starts[k+["goalie_id","team","saves"]].assign(goalie_id=lambda x:x.goalie_id.astype(str)).rename(columns={"goalie_id":"identity","team":"actual_team"}),on=k+["identity"],how="left",validate="many_to_one")
        played=g.saves.notna()
        if (played&g.team.ne(g.actual_team)).any():raise ValueError("Goalie team mismatch")
        g["target"]=np.where(played,g.saves.gt(g.line).eq(g.side.eq("A")).astype(int),np.nan)
        chunks.append(settle(g,g.target.eq(1),~played))
    s=b[b.market.eq(MARKETS[1])].copy()
    if not s.empty:
        s=s.merge(finals[k+["home_margin"]],on=k,how="left",validate="many_to_one")
        if s.home_margin.isna().any() or s.home_margin.eq(0).any():raise ValueError("Invalid spread final")
        margin=np.where(s.team.eq(s.game.str.split("@").str[1]),s.home_margin,-s.home_margin)
        s["target"]=((margin+1.5>0)==s.side.eq("A")).astype(int)
        chunks.append(settle(s,s.target.eq(1),np.zeros(len(s),dtype=bool)))
    d=pd.concat(chunks,ignore_index=True) if chunks else b.assign(target=pd.Series(dtype=float),result=pd.Series(dtype=str),profit=pd.Series(dtype=float))
    reports=[]
    for market in MARKETS:
        for model in MODELS:
            z=d[d.market.eq(market)&d.model.eq(model)]
            a=z[z.side.eq("A")]
            played=a[a.result.ne("VOID")]
            r=summary(market,model,z,"probability","target")
            r.update(matched_rows=len(a),settled_rows=len(played),void_rows=len(a)-len(played))
            if len(played):r.update(score(played.target,played.probability))
            else:r.update(rows=0,brier=None,log_loss=None,auc=None)
            reports.append(r)
    return d,pd.DataFrame(reports)
