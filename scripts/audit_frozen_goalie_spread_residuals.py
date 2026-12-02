"""Read-only outcome diagnostics on frozen pregame cards. No refits or grade changes."""
import csv,json,subprocess,sys,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from restore_frozen_inputs import restore_bytes
from grade_daily_core import fetch_outcomes

REPO='kylewish19/wshl-x-nhl-model'
SOURCES=[
 ('2026-11-28',46158907536,15268253295,91957,'45cfce45a3ed56afceacc9016278e6bf79b40702c38d34b14f1bdfc29fff464c',46159025076,15268692187,125013,'73b7efe96c9836f209b4fafc3391f4721ba665a4130f6c4a0b3b81aff44d4a12'),
 ('2026-11-30',46474025618,15403918053,45700,'86ee35ab0bdba0276a3ba5f2e3aa86ffc2cc9cf7c57f71aa391029c907076288',46476361318,15405726240,82608,'a51b9718e27720677df88f4b9f5c52a3b984b453166e33f6e7eb2e694d8476e9'),
 ('2026-12-01',46744082908,15538578705,67830,'38cbff12c0d2bd94d16f6f05223e12f7fb3ea3daff92a77abe5b3edb6b31b7ca',46744419747,15538343890,120761,'839cd03fb66ba0aad4f357faa2e6ccf5cd0d822ae6e1e062b5eaa10a9e726079')]
ROOT=Path('data/results')
OUT=Path('diagnostic')
OUT.mkdir(exist_ok=True)
def raw(p):return subprocess.check_output(['gh','api',f'repos/{REPO}/actions/{p}'])
def api(p):return json.loads(raw(p))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def restore(run,aid,size,h,dest,cutoff):
    a=[x for x in api(f'runs/{run}/artifacts')['artifacts'] if x['id']==aid]
    assert len(a)==1 and a[0]['digest']=='sha256:'+h and not a[0]['expired']
    assert pd.Timestamp(a[0]['created_at'])<pd.Timestamp(cutoff)
    restore_bytes(raw(f'artifacts/{aid}/zip'),dict(key=dest.name,size_bytes=size,zip_digest='sha256:'+h,members={}),dest)
def mean(x):return float(x.mean())
def aggregate(g):
    return dict(n=len(g),mean_save_error=mean(g.save_error),save_mae=mean(g.save_error.abs()),
                mean_shot_error=mean(g.shot_error) if g.shot_error.notna().all() else None,
                shot_mae=mean(g.shot_error.abs()) if g.shot_error.notna().all() else None,
                mean_shot_component=mean(g.shot_component) if g.shot_component.notna().all() else None,
                mean_rate_component=mean(g.rate_component) if g.rate_component.notna().all() else None,
                overpredicted_saves=int((g.save_error>0).sum()))
def main():
    detail=[]; spread=[]; meta=[]
    for d,cr,ca,cs,ch,rr,ra,rs,rh in SOURCES:
        grade=json.loads((ROOT/f'{d}_grading_manifest.json').read_text())
        assert grade['source_core_run']==cr and grade['source_core_artifact']==ca and grade['research_source']['run_id']==rr and grade['research_source']['artifact_id']==ra
        base=OUT/'sources'/d
        # Source cutoff is checked against the actual original lock after extraction.
        restore(cr,ca,cs,ch,base/'core',d+'T23:59:59-05:00')
        p=base/'core'/f'{d}_lock_manifest.json'
        lock=json.loads(p.read_text())
        for n,h in lock['hashes'].items():assert digest(p.parent/n)==h,n
        assert pd.Timestamp(api(f'artifacts/{ca}')['created_at'])<pd.Timestamp(lock['first_puck_utc'])
        restore(rr,ra,rs,rh,base/'research',lock['first_puck_utc'])
        rp=base/'research'/'manifest.json'
        if not rp.exists():rp=base/'research'/'research'/'manifest.json'
        rm=json.loads(rp.read_text())
        for n,h in rm['output_hashes'].items():assert digest(rp.parent/n)==h,n
        candidates=pd.read_csv(p.parent/f'{d}_core_candidates.csv')
        team,actual,skater=fetch_outcomes(d,set(candidates.game))
        actual['goalie_id']=actual.goalie_id.astype(int)
        actual['game']=np.where(actual.is_home.eq(1),actual.opponent+'@'+actual.team,actual.team+'@'+actual.opponent)
        # The source grade contains the outcome for each original listed starter.
        comp=pd.read_csv(rp.parent/'goalie_comparison.csv')
        core=pd.read_csv(p.parent/f'{d}_goalie_predictions.csv')
        v3=pd.read_csv(p.parent/f'{d}_goalie_v03_research.csv')
        for model in ['v0_1','v0_2','v0_3']:
            source=v3 if model=='v0_3' else core
            z=source[['game','goalie_id',model+'_expected_saves']+([model+'_expected_shots'] if model!='v0_1' else [])].rename(columns={model+'_expected_saves':'expected_saves',model+'_expected_shots':'expected_shots'})
            z['model']=model
            if 'expected_shots' not in z:z['expected_shots']=np.nan
            c=comp[comp.model.eq(model)][['game','goalie_id','goalie_name','team','line','selection','qualifies','over_probability']]
            z=z.merge(c,on=['game','goalie_id'],validate='one_to_one')
            detail.append(attach(d,z,actual))
        wpath=rp.parent/'goalie_workload_comparison.csv'
        if wpath.exists():
            z=pd.read_csv(wpath)
            detail.append(attach(d,z,actual))
        s=pd.read_csv(rp.parent/'spread_comparison.csv')
        s=s[s.line.eq(1.5)].copy()
        final=pd.read_csv(ROOT/f'{d}_final_scores.csv')
        if 'home_margin' not in final:raise ValueError('missing final margin')
        s=s.merge(final[['game','home_margin']],on='game',validate='many_to_one')
        s['target']=(np.where(s.team.eq(s.game.str.split('@').str[1]),s.home_margin,-s.home_margin)+1.5>0).astype(int)
        s['implied']=np.where(s.odds_american>0,100/(100+s.odds_american),-s.odds_american/(100-s.odds_american))
        s['date']=d
        spread.append(s)
        meta.append(dict(date=d,core_artifact=ca,research_artifact=ra,listed_goalies=int(len(core)),final_games=len(final)))
    g=pd.concat(detail,ignore_index=True)
    s=pd.concat(spread,ignore_index=True)
    # Only final starters; no replacement or imputation for voids.
    v=g[g.saves.notna()].copy()
    v['save_error']=v.expected_saves-v.saves
    v['shot_error']=v.expected_shots-v.shots_against
    v['expected_rate']=v.expected_saves/v.expected_shots
    v['shot_component']=v.shot_error*v.expected_rate
    v['rate_component']=v.shots_against*v.expected_rate-v.saves
    assert np.allclose((v.shot_component+v.rate_component).dropna(),v.loc[v.shot_component.notna(),'save_error'])
    goalie_by_date=[dict(date=d,model=m,**aggregate(x)) for (d,m),x in v.groupby(['date','model'])]
    goalie_overall=[dict(model=m,**aggregate(x)) for m,x in v.groupby('model')]
    # Correlation of signed residuals on common goalie starts, not independent evidence.
    pivot=v.pivot(index=['date','game','goalie_id'],columns='model',values='save_error')
    corr=pivot.corr().round(4).to_dict()
    # For actual +1.5 lines, identify market underdogs using original moneyline price.
    # The +1.5 line itself does not necessarily identify the moneyline underdog.
    def spreads(x):
        return dict(n=len(x),actual_cover=mean(x.target),predicted_cover=mean(x.probability),
                    mean_error=mean(x.probability-x.target),brier=mean((x.probability-x.target)**2),
                    qualifiers=int(x.qualifies.sum()),qualifier_wins=int(x.loc[x.qualifies,'target'].sum()))
    spread_by_date=[dict(date=d,model=m,**spreads(x)) for (d,m),x in s.groupby(['date','model'])]
    spread_overall=[dict(model=m,**spreads(x)) for m,x in s.groupby('model')]
    v.to_csv(OUT/'goalie_residuals.csv',index=False)
    s.to_csv(OUT/'spread_residuals.csv',index=False)
    report=dict(sources=meta,goalie_by_date=goalie_by_date,goalie_overall=goalie_overall,goalie_residual_correlation=corr,spread_by_date=spread_by_date,spread_overall=spread_overall,limitations=['Selected observed slates; exploratory only, no fitting or selection of new thresholds','Outcomes re-fetched from NHL; no claim of exact original raw data parity','Goalie workload columns only available where original forecast artifact supplied them','+1.5 lines are not necessarily moneyline underdogs','Shared model errors are correlated and sample is small'])
    (OUT/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print('=== DIAGNOSTIC REPORT ===');print(json.dumps(report,indent=2,allow_nan=False))
    print('=== DEC1 GOALIE ACTUALS ===')
    print(v[v.date.eq('2026-12-01') & v.model.eq('v0_2')][['goalie_name','expected_shots','shots_against','expected_saves','saves','shot_component','rate_component']].to_csv(index=False))
    print('=== END DIAGNOSTIC ===')
def attach(d,z,actual):
    z=z.copy()
    z['goalie_id']=z.goalie_id.astype(int)
    z=z.merge(actual[['game','goalie_id','team','shots_against','saves','toi_seconds']],on=['game','goalie_id','team'],how='left',validate='many_to_one')
    z['date']=d
    return z
if __name__=='__main__':main()
