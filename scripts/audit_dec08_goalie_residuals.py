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
SOURCES += [
 ('2026-12-02',46977529679,15655919519,28503,'928815f969403da40645957b944a71f80494c6dcd4f575108b8a87c7180f0725',46977811110,15658970096,47562,'56f777d75c4534674a7d77040f6a5c010166a3f473fab44b0c2a686a77fc9a07'),
 ('2026-12-03',47228218494,15785906711,87954,'e06b5436899eb0eff7cbd4d5f285d87896b634452c0f2c663a34428208b8d585',47228424709,15785537656,167147,'f6c737aac3804958bc281a43c069d14fca7db7bc610478f2c569dc3aed0972dd'),
 ('2026-12-05',47598405363,15965672955,22988,'5bb702f86fc1ece637b01b0e95d588ab0f4dab77452ea0f7ff4942367e428dff',47598405363,15965767057,35417,'b2a117d1ed603a375c6c836a4028e4cd155d292a63b8ec640c6e2206e6b1ca6a'),
 ('2026-12-07',47931427764,16109103159,28936,'e33a71bb996d65b0bed360057d118e2a528055dbe2e76e2f38e98ffe336389f2',47931427764,16110710230,47495,'afe3108c0c996c20ae68d01eb2f1593143e4d764c709a39b763745c4206e7fa8')
]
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
        partial=d in ('2026-12-05','2026-12-07')
        if partial:
            grade=json.loads((ROOT/'partial'/f'{d}_grading_summary.json').read_text())
            assert grade['source_run']==cr==rr and grade['core_artifact']==ca and grade['research_artifact']==ra and not grade['official_records_changed']
        else:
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
        assert rm['core_artifact_id']==ca and rm['core_run_id']==cr
        candidates=pd.read_csv(p.parent/f'{d}_core_candidates.csv')
        if partial:assert set(candidates.game)==set(grade['games'])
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
        if partial:
            from grade_daily_shadow import outcomes
            final,_,_=outcomes(team,actual.drop(columns=['game']),skater,d,set(candidates.game))
        else:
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
    # Compare all five on exactly the same settled identities; no fit or threshold search.
    key=['date','game','goalie_id']
    common=v.groupby(key).model.nunique().loc[lambda x:x.eq(5)].reset_index()[key]
    paired=v.merge(common,on=key,validate='many_to_one')
    matched=[]
    for model,x in paired.groupby('model'):
        target=x.saves.gt(x.line).astype(int)
        p=x.over_probability.clip(1e-6,1-1e-6)
        matched.append(dict(model=model,n=len(x),brier=mean((p-target)**2),log_loss=mean(-target*np.log(p)-(1-target)*np.log(1-p)),**{k:z for k,z in aggregate(x).items() if k!='n'}))
    components=[]
    for (model,group),x in v[v.expected_shots.notna()].assign(group=lambda t:np.where(t.toi_seconds.lt(3000),'short','full')).groupby(['model','group']):
        a=mean(x.shot_component.abs());b=mean(x.rate_component.abs())
        components.append(dict(model=model,group=group,n=len(x),shot_component_mae=a,rate_component_mae=b,shot_abs_share=a/(a+b) if a+b else None,save_mae=mean(x.save_error.abs()),shot_mae=mean(x.shot_error.abs())))
    v.to_csv(OUT/'goalie_residuals.csv',index=False)
    s.to_csv(OUT/'spread_residuals.csv',index=False)
    report=dict(common_five=matched,component_diagnostic=components,common_five_dates=sorted(common.date.unique().tolist()),sources=meta,goalie_by_date=goalie_by_date,goalie_overall=goalie_overall,goalie_residual_correlation=corr,spread_by_date=spread_by_date,spread_overall=spread_overall,limitations=['Selected observed slates; exploratory only, no fitting or selection of new thresholds','Outcomes re-fetched from NHL; no claim of exact original raw data parity','Goalie workload columns only available where original forecast artifact supplied them','+1.5 lines are not necessarily moneyline underdogs','Shared model errors are correlated and sample is small'])
    (OUT/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print('=== DIAGNOSTIC REPORT ===');print(json.dumps(report,indent=2,allow_nan=False))
    print('=== DEC7 GOALIE ACTUALS ===')
    print(v[v.date.eq('2026-12-07') & v.model.eq('v0_2')][['goalie_name','expected_shots','shots_against','expected_saves','saves','shot_component','rate_component']].to_csv(index=False))
    print('=== END DIAGNOSTIC ===')
def attach(d,z,actual):
    z=z.copy()
    z['goalie_id']=z.goalie_id.astype(int)
    z=z.merge(actual[['game','goalie_id','team','shots_against','saves','toi_seconds']],on=['game','goalie_id','team'],how='left',validate='many_to_one')
    z['date']=d
    return z
if __name__=='__main__':main()
