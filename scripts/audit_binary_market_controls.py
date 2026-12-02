"""Retrospective, fixed benchmark comparison on verified frozen cards (not new picks)."""
import json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from audit_frozen_goalie_spread_residuals import SOURCES,raw,api,restore,restore_bytes,digest
from wshlx_nhl.binary_market_controls import controls
from wshlx_nhl.odds import american_to_decimal

OUT=Path('market_controls');OUT.mkdir(exist_ok=True)
def main():
    aid=15655906293; run=46972967384
    h='d05a13b977f2d296e4df53a69169c7a81ef0185feeeaede80d041dd7babb2cb0'
    a=[x for x in api(f'runs/{run}/artifacts')['artifacts'] if x['id']==aid]
    assert len(a)==1 and a[0]['digest']=='sha256:'+h and not a[0]['expired']
    assert api(f'runs/{run}')['conclusion']=='success'
    restore_bytes(raw(f'artifacts/{aid}/zip'),dict(key='residuals',size_bytes=23014,zip_digest='sha256:'+h,members={}),OUT/'residuals')
    goalie=pd.read_csv(OUT/'residuals/goalie_residuals.csv')
    spread=pd.read_csv(OUT/'residuals/spread_residuals.csv')
    rows=[]
    for d,cr,ca,cs,ch,rr,ra,rs,rh in SOURCES:
        dest=OUT/'sources'/d
        restore(cr,ca,cs,ch,dest,d+'T23:59:59-05:00')
        lock=json.loads((dest/f'{d}_lock_manifest.json').read_text())
        assert pd.Timestamp(api(f'artifacts/{ca}')['created_at'])<pd.Timestamp(lock['first_puck_utc'])
        for n,sha in lock['hashes'].items():assert digest(dest/n)==sha
        g=pd.read_csv(dest/f'{d}_goalie_predictions.csv')
        z=goalie[goalie.date.eq(d)&goalie.model.eq('v0_2')].copy()
        for x in z.itertuples():
            p=g[g.game.eq(x.game)&g.goalie_id.astype(int).eq(x.goalie_id)&g.line.eq(x.line)]
            assert len(p)==1
            p=p.iloc[0]
            assert p.team==x.team and abs(p.v0_2_over_probability-x.over_probability)<1e-12
            assert x.line%1==.5 and np.isfinite(x.saves)
            append(rows,d,'goalie_saves',x.game,str(x.goalie_id),x.line,int(x.saves>x.line),p.v0_2_over_probability,p.over_odds,p.under_odds,.04)
        c=pd.read_csv(dest/f'{d}_core_candidates.csv')
        c=c[c.market.eq('spread')&c.active.eq(1)]
        for x in spread[spread.date.eq(d)&spread.model.eq('official_locked')].itertuples():
            p=c[c.game.eq(x.game)]
            assert len(p)==2 and set(p.line)=={-1.5,1.5}
            a=p[p.line.eq(1.5)].iloc[0];b=p[p.line.eq(-1.5)].iloc[0]
            assert a.selection==x.selection and abs(a.model_probability-x.probability)<1e-12
            assert abs(a.model_probability+b.model_probability-1)<1e-10
            append(rows,d,'spread',x.game,x.team,1.5,int(x.target),a.model_probability,a.odds_american,b.odds_american,.03)
    board=pd.DataFrame(rows)
    assert not board.duplicated(['date','market','game','identity','line','model','side']).any()
    assert len(board[board.market.eq('goalie_saves')&board.side.eq('A')&board.model.eq('official')])==49
    assert len(board[board.market.eq('spread')&board.side.eq('A')&board.model.eq('official')])==28
    out=[]
    for (market,model),g in board.groupby(['market','model']):
        out.append(dict(date='ALL',market=market,model=model,**summarize(g)))
    for (date,market,model),g in board.groupby(['date','market','model']):
        out.append(dict(date=date,market=market,model=model,**summarize(g)))
    report=dict(status='RETROSPECTIVE_DIAGNOSTIC_ONLY',source_residual_artifact=aid,source_residual_digest='sha256:'+h,summary=out,limitations=['Already observed outcomes; not prospective evidence','Market probabilities only Stage B, no odds-blind card changes','Fixed 50% blend borrowed from existing moneyline research, no weight optimization','Settled common cohort excludes two nonstarters','No-vig never qualifies'])
    (OUT/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    board.to_csv(OUT/'comparison.csv',index=False)
    print('=== MARKET CONTROLS ===')
    print(json.dumps(report,indent=2,allow_nan=False))
    print('=== END MARKET CONTROLS ===')
def append(rows,date,market,game,identity,line,target,p,a,b,edge):
    for x in controls(p,a,b,edge):
        y=target if x['side']=='A' else 1-target
        rows.append(dict(date=date,market=market,game=game,identity=identity,line=line,target=y,profit=(american_to_decimal(x['odds_american'])-1 if y else -1),**x))
def summarize(g):
    a=g[g.side.eq('A')]
    q=g[g.qualifies]
    p=a.probability.clip(1e-12,1-1e-12)
    return dict(n=len(a),brier=float(((p-a.target)**2).mean()),log_loss=float(-(a.target*np.log(p)+(1-a.target)*np.log(1-p)).mean()),mean_probability=float(a.probability.mean()),actual_rate=float(a.target.mean()),qualified=len(q),wins=int(q.target.sum()),losses=int(len(q)-q.target.sum()),profit=float(q.profit.sum()))
if __name__=='__main__':main()
