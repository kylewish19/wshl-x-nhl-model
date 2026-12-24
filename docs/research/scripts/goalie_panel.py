from load import *
import glob
P='/home/claude/kylewish19/wshl-x-nhl-model/data/';G='/home/claude/work/gz/'
def panel():
    L=[]
    for f in sorted(glob.glob(P+'results/*_research_goalies_graded.csv'))+[G+'dec05/goalies_graded.csv',G+'dec07/goalies_graded.csv',G+'nov25_grading/shadow_grade/goalies_graded.csv',G+'nov28_grading/research/goalies_graded.csv',P+'results/partial/2026-12-20/graded/goalie/goalie_comparison_graded.csv']:
        d=pd.read_csv(f);L.append(d[['date','game','goalie_name','goalie_id','line','model','over_probability','expected_saves','saves','result','team']])
    a=pd.concat(L);a=a[a.result.isin(['WIN','LOSS'])]
    w=a.pivot_table(index=['date','game','goalie_name','goalie_id','line','team','saves'],columns='model',values=['over_probability','expected_saves']).reset_index()
    w.columns=[('p_' if x[0]=='over_probability' else 'e_' if x[0]=='expected_saves' else '')+(x[1] if x[1] else x[0]) for x in w.columns]
    E=[]
    for f in ['2026-10-06_goalie_shadow_graded','2026-10-09_goalie_shadow_graded','2026-11-08_goalie_shadow_graded','2026-11-12_goalie_models_graded']:
        d=pd.read_csv(P+'results/'+f+'.csv').rename(columns={'goalie':'goalie_name','actual_saves':'saves'})
        r=d[['date','game','goalie_name','line','saves']].copy()
        for m in ('v0_1','v0_2','v0_3'):
            if m+'_over_probability' in d: r['p_'+m]=d[m+'_over_probability'];r['e_'+m]=d[m+'_expected_saves']
        E.append(r)
    d=pd.read_csv(P+'results/2026-11-11_goalie_models_graded.csv');r=d[['date','game','goalie_name','line']].copy();r['saves']=d.actual_saves
    for m in ('v0_1','v0_2','v0_3'): r['p_'+m]=np.where(d[m+'_pick']=='Over',d[m+'_pick_probability'],1-d[m+'_pick_probability']);r['e_'+m]=d[m+'_expected_saves']
    x=pd.concat([w]+E+[r],ignore_index=True)
    O=[]
    for f in glob.glob(P+'odds/*_goalie_saves_FanDuel.csv')+glob.glob(P+'partial/*/odds/*goalie_saves_FanDuel.csv')+[P+'results/partial/2026-12-20/frozen_goalie/fanduel_input.csv']:
        d=pd.read_csv(f)
        if 'over_odds' not in d: continue
        if 'date' not in d:d['date']='2026-12-20'
        if 'game' not in d and 'away' in d:d['game']=d.away+'@'+d.home
        O.append(d[[c for c in ['date','game','goalie_name','team','opponent','is_home','line','over_odds','under_odds'] if c in d]])
    o=pd.concat(O).drop_duplicates(['date','game','goalie_name','line'])
    x=x.drop(columns='team').merge(o,on=['date','game','goalie_name','line'],how='left')
    q,z=imp(x.over_odds),imp(x.under_odds);x['nv']=q/(q+z);x['y']=(x.saves>x.line).astype(float)
    return x.sort_values(['date','game']).reset_index(drop=True)
if __name__=='__main__':
    import partA as A
    x=panel();x.to_csv('goalie_panel.csv',index=False);print(len(x),x.date.nunique(),x.isna().sum().to_dict())
    x=x[x.nv.notna()]
    for t,k in [('v0_1/v0_2 common',x.p_v0_2.notna()&x.p_v0_1.notna()),('all three common',x[['p_v0_1','p_v0_2','p_v0_3']].notna().all(axis=1))]:
        s=x[k].reset_index(drop=True);print('==',t,len(s),s.date.nunique(),'dates')
        for m in ['v0_1','v0_2','v0_3']:
            if s['p_'+m].isna().any():continue
            A.pscore(m,s['p_'+m],s.y,s.date,s.nv);A.pscore(m+' shrink50',(s['p_'+m]+s.nv)/2,s.y,s.date,s.nv)
        A.pscore('no-vig',s.nv,s.y,s.date)
        for m in ['v0_1','v0_2','v0_3']:
            if s['p_'+m].isna().any():continue
            a=s['e_'+m]-s.line;b=s.saves-s.line;c=np.cov(a,b);sl=c[0,1]/c[0,0];e=b-b.mean()-sl*(a-a.mean());se=np.sqrt((e**2).mean()/((a-a.mean())**2).sum())
            print(f'  {m}: slope of actual on forecast gap {sl:.2f} (se {se:.2f}); MAE model {abs(s.saves-s["e_"+m]).mean():.2f} vs just using the line {abs(s.saves-s.line).mean():.2f}');A.weight(s.y.to_numpy(),s['p_'+m].to_numpy(),s.nv.to_numpy())
        both=pd.concat([s.assign(sd='O',od=s.over_odds,w=s.y,n=s.nv),s.assign(sd='U',od=s.under_odds,w=1-s.y,n=1-s.nv)]);u=np.where(both.w==1,win(both.od),-1)
        A.fmt('all Overs',(both.sd=='O').to_numpy(),u,both.w.to_numpy(),both.date);A.fmt('all Unders',(both.sd=='U').to_numpy(),u,both.w.to_numpy(),both.date)
        for m in ['v0_1','v0_2','v0_3']:
            if s['p_'+m].isna().any():continue
            p=np.where(both.sd=='O',both['p_'+m],1-both['p_'+m]);g=A.gate(pd.Series(p),pd.Series(both.od.to_numpy()),.04).to_numpy();A.fmt(m+' 4pp gate',g,u,both.w.to_numpy(),both.date)
    print('miss direction: saves-line mean %.2f median %.2f; saves<=15 share %.3f'%((x.saves-x.line).mean(),(x.saves-x.line).median(),(x.saves<=15).mean()))
