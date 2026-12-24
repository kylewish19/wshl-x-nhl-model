import warnings;warnings.simplefilter('ignore')
import pandas as pd,numpy as np,glob,sys,time
from scipy.stats import nbinom,poisson
from scipy.optimize import minimize,minimize_scalar
from sklearn.ensemble import HistGradientBoostingRegressor
sys.path.insert(0,'/home/claude/work/dev/src')
from wshlx_nhl.goalie_ratings_challenger import ShotRatings
import partA as A
V='/home/claude/work/priv/backup/daily_history/*/'
def load():
    s=pd.concat([pd.read_parquet('/home/claude/work/restore/skater_history/skater_games.parquet')]+[pd.read_parquet(f) for f in sorted(glob.glob(V+'skater_games.parquet'))],ignore_index=True)
    t=pd.concat([pd.read_parquet('/home/claude/work/restore/team_goalie/processed/2026-11-24_team_games.parquet')]+[pd.read_parquet(f) for f in sorted(glob.glob(V+'team_games.parquet'))],ignore_index=True)
    for x in (s,t):x['date']=pd.to_datetime(x.date)
    return s.sort_values(['player_id','date','game_id']).reset_index(drop=True),t.sort_values(['date','game_id','team']).reset_index(drop=True)
def ew(g,x,h,prior,k):
    d=.5**(1/h);w=pd.Series(1.,index=x.index);m=x.groupby(g).transform(lambda v:v.shift().ewm(halflife=h).mean()).fillna(0);n=x.groupby(g).cumcount();e=(1-d**n)/(1-d)
    return (m*e+k*prior)/(e+k)
def feats(s,t):
    g=s.player_id;F=pd.DataFrame(index=s.index);D=s.position.eq('D');lg=s.groupby('date').shots.agg(['sum','size']);r=lg.shift().rolling('30D').sum();lvl=(r['sum']/r['size']).ffill()
    F['league']=np.log(s.date.map(lvl).fillna(1.7));pm=np.where(D,.8,1.09)*np.exp(F.league);pt=np.where(D,1180.,960.)
    for h in (5,15,40):F[f'sog{h}']=np.log(ew(g,s.shots.astype(float),h,pm,4))
    t5,t15=ew(g,s.toi_seconds.astype(float),5,pt,3),ew(g,s.toi_seconds.astype(float),15,pt,3);t40=ew(g,s.toi_seconds.astype(float),40,pt,3)
    F['rate_toi5']=np.log(np.exp(F.sog40)/t40*t5);F['rate_toi15']=np.log(np.exp(F.sog40)/t40*t15);F['toi_trend']=np.log(t5/t15);F['toi15']=np.log(t15)
    F['ppg']=ew(g,s.pp_goals.astype(float),40,.05,10);F['D']=D.astype(float);F['home']=s.is_home.astype(float)
    n=g.groupby(g).cumcount();F['exp']=np.log1p(n.clip(upper=200));F['off']=(s.date-s.groupby('player_id').date.shift()).dt.days.clip(1,10).fillna(10)
    # expected shots for the player's team = shots conceded by opponent
    R=ShotRatings(t.assign(team_shots_against=t.shots_against));P=[]
    for d,q in t[t.date>='2022-07-01'].groupby('date'):
        R.fit(d);P.append(pd.DataFrame(dict(game_id=q.game_id.values,team=q.opponent.values,x=R.predict(q.team,q.opponent,q.is_home))))
    P=pd.concat(P);tt=t[['date','game_id','team','shots_for']].copy();tt['r20']=tt.groupby('team').shots_for.transform(lambda v:v.shift().rolling(20,min_periods=3).mean());tt['b2b']=(tt.date-tt.groupby('team').date.shift()).dt.days.eq(1).astype(float)
    m=s[['game_id','team']].merge(P,on=['game_id','team'],how='left').merge(tt[['game_id','team','r20','b2b']],on=['game_id','team'],how='left')
    F['team_x']=np.log(m.x.to_numpy());F['matchup']=np.log(m.x.to_numpy()/m.r20.fillna(m.x).to_numpy());F['b2b']=m.b2b.to_numpy()
    return F,n
def glm(X,y,l2=20.):
    mu,sd=X.mean(0),X.std(0);Z=np.c_[np.ones(len(X)),(X-mu)/sd];b=np.r_[np.log(y.mean()),np.zeros(X.shape[1])];pen=np.r_[0,np.full(X.shape[1],l2)]
    for _ in range(30):
        m=np.exp(Z@b);st=np.linalg.solve((Z*m[:,None]).T@Z+np.diag(pen+1e-9),Z.T@(y-m)-pen*b);b+=st
        if abs(st).max()<1e-9:break
    return (lambda Q:np.exp(np.c_[np.ones(len(Q)),(Q-mu)/sd]@b)),b,mu,sd
def nbfit(m,y):
    f=lambda la:-nbinom.logpmf(y,np.exp(la),np.exp(la)/(np.exp(la)+m)).mean();return float(np.exp(minimize_scalar(f,bounds=(0,6),method='bounded').x))
ll=lambda m,y,k:-nbinom.logpmf(y,k,k/(k+m)).mean()
over=lambda m,k,L:nbinom.sf(np.floor(L),k,k/(k+m))
if __name__=='__main__':
    t0=time.time();s,t=load();F,n=feats(s,t);F.to_pickle('shots_F.pkl');s.assign(n=n).to_pickle('shots_s.pkl');print('features',round(time.time()-t0),'s',F.isna().sum().sum())
    S=['20222023','20232024','20242025','20252026','20262027'];se=s.season.astype(str).to_numpy();use=(s.date>='2022-07-01').to_numpy();X=F.to_numpy(float);y=s.shots.to_numpy(float)
    sea=s.groupby(['player_id','season']).shots.transform(lambda v:v.shift().expanding().mean());l10=s.groupby('player_id').shots.transform(lambda v:v.shift().rolling(10,min_periods=1).mean())
    dec=np.exp(F.sog15).to_numpy();B={'season avg':sea.fillna(pd.Series(dec,index=s.index)).clip(lower=.15).to_numpy(),'last 10':l10.fillna(pd.Series(dec,index=s.index)).clip(lower=.15).to_numpy(),'decayed avg':dec}
    main=(dec>=1.75)&(n.to_numpy()>=20);line=np.clip(np.floor(dec),1,4)+.5
    gb=lambda tr:HistGradientBoostingRegressor(loss='poisson',learning_rate=.05,max_iter=250,max_leaf_nodes=15,min_samples_leaf=300,l2_regularization=10,random_state=1).fit(X[tr],y[tr]).predict
    tr=use&(se==S[0]);te=se==S[1];r={}
    for nm,f in (('regression',glm(X[tr],y[tr])[0]),('trees',gb(tr))):
        m,q=f(X[te]),f(X[tr]);r[nm]=ll(m,y[te],nbfit(q,y[tr]));print('DEV',nm,round(r[nm],5))
    win_=min(r,key=r.get);print('CHOSEN',win_)
    out=np.full(len(s),np.nan);pr=np.full(len(s),np.nan)
    for i in range(1,5):
        tr=use&np.isin(se,S[:i]);te=se==S[i];f=glm(X[tr],y[tr])[0] if win_=='regression' else gb(tr);k=nbfit(f(X[tr])[main[tr]],y[tr][main[tr]]);m=f(X[te]);out[te]=m;pr[te]=over(m,k,line[te]);j=te&main;jj=main[te];w=(y>line)[j].astype(float)
        res=[('S1',m[jj],pr[j])]
        for nm,b in B.items():
            kb=nbfit(b[tr&main],y[tr&main]);res.append((nm,b[j],over(b[j],kb,line[j])))
        print(S[i],'players-games',j.sum(),'disp',round(k,1));b0=(res[0][2]-w)**2
        for nm,mm,pp in res:
            x=pd.DataFrame({'date':s.date[j],'u':b0-(pp-w)**2,'n':1.});bs=A.boot(x,['u','n'],B=2000);q=bs[:,0]/bs[:,1];print(f'   {nm:12s} MAE {abs(mm-y[j]).mean():.4f} Brier {((pp-w)**2).mean():.5f} meanP {pp.mean():.3f} actual {w.mean():.3f}  S1 minus it {b0.mean()-((pp-w)**2).mean():+.5f} [{np.quantile(q,.025):+.5f},{np.quantile(q,.975):+.5f}]')
    s['m']=out;s['p']=pr;s['line']=line;s['w']=(y>line).astype(float);j=main&(np.isin(se,S[2:]));q=s[j];print(q.groupby(pd.cut(q.p,[0,.3,.35,.4,.45,.5,.55,.6,.65,1])).agg(n=('w','size'),p=('p','mean'),won=('w','mean')).round(3))
    fm=glm(X[use],y[use]);print('weights (1 SD, %)',dict(sorted(zip(F.columns,(100*fm[1][1:]).round(1)),key=lambda v:-abs(v[1]))))
    print('var explained main 25-26: %.1f%%; count-noise floor %.0f%%'%(100*(1-((out-y)[(se==S[3])&main]**2).mean()/y[(se==S[3])&main].var()),100*out[(se==S[3])&main].mean()/y[(se==S[3])&main].var()))
