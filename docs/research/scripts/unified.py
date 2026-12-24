from ratings import *
from scipy.stats import skellam,poisson
from scipy.optimize import minimize
from wshlx_nhl.team_market_shadow import build_team_features,baseline
d=hist();tb=pd.concat([pd.read_parquet('/home/claude/work/restore/team_goalie/processed/2026-11-24_team_games.parquet')]+[pd.read_parquet(f.replace('goalie_starts','team_games')) for f in sorted(glob.glob('/home/claude/work/priv/backup/daily_history/*/goalie_starts.parquet'))],ignore_index=True)
tb['date']=pd.to_datetime(tb.date);z=build_team_features(tb);z['season']=z.season.astype(str);bz=baseline(z)
mh=np.maximum(1.5,np.sqrt(z.home_gf*z.away_ga)*1.02);ma=np.maximum(1.5,np.sqrt(z.away_gf*z.home_ga)*.98)
s=d.season.astype(str);sh=R(d);gl=R(d);gl.y=d.goals_against.to_numpy(float)
# final credited goals against by team
ga=tb.set_index(['game_id','team']).goals_against;gl.y=ga.loc[list(zip(d.game_id,d.team))].to_numpy(float)
dev=s.isin(['20222023','20232024']).to_numpy();best=None
for hl in (120,240,480):
    for lam in (20,50,100):
        o=gl.walk(dev,hl,lam);v=(o[dev]-gl.y[dev]*np.log(o[dev])).mean();best=min(best or (9,),(v,hl,lam));print(hl,lam,round(v,5))
print('chosen',best);al=d.date.ge('2022-07-01').to_numpy()
d['lg']=np.log(gl.walk(al,*best[1:]));d['ls']=np.log(sh.walk(al,120,200));d['sv'],d['lgsv']=svrate(d);d['gq']=np.log((1-d.sv)/(1-d.lgsv))
d['b2b']=(d.date-d.groupby('team').date.shift()).dt.days.eq(1).astype(float)
k=d.set_index(['game_id','team']);H=k.loc[list(zip(z.game_id,z.team_h))].reset_index();W=k.loc[list(zip(z.game_id,z.team_a))].reset_index()
# home goals = goals conceded by away row
def X(own,opp,base,hm): return np.c_[np.ones(len(z)),np.full(len(z),hm),np.log(base),opp.lg,opp.ls,opp.gq,own.b2b,opp.b2b]
XH,XA=X(H,W,mh,1.),X(W,H,ma,0.);yh,ya=z.goals_for_h.to_numpy(float),z.goals_for_a.to_numpy(float)
T=['home_ml','home_minus15','away_minus15','over55','over65']
def pois(A_,y,l2=5.):
    mu0=A_.mean(0);mu0[0]=0;sd=A_.std(0);sd[sd==0]=1;Z=(A_-mu0)/sd
    f=lambda b:(np.exp(Z@b)-y*(Z@b)).sum()+l2*(b[1:]**2).sum();g=lambda b:Z.T@(np.exp(Z@b)-y)+2*l2*np.r_[0,b[1:]]
    b=minimize(f,np.r_[np.log(y.mean()),np.zeros(Z.shape[1]-1)],jac=g,method='BFGS').x;return lambda Q:np.exp(((Q-mu0)/sd)@b),b
def probs(h,a): return dict(home_ml=skellam.sf(0,h,a)+.5*skellam.pmf(0,h,a),home_minus15=skellam.sf(1,h,a),away_minus15=skellam.cdf(-2,h,a),over55=poisson.sf(5,h+a),over65=poisson.sf(6,h+a)+poisson.pmf(3,h)*poisson.pmf(3,a))
L=lambda p:np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
def cal(p,y):
    M=np.c_[np.ones(len(p)),L(p)];return minimize(lambda c:np.sum(np.logaddexp(0,M@c)-y*(M@c)),[0,1.],method='BFGS').x
ap=lambda c,p:1/(1+np.exp(-(c[0]+c[1]*L(p))))
S=['20222023','20232024','20242025','20252026','20262027'];sz=z.season.to_numpy();rows=[];P={}
for i in range(1,5):
    tr=np.isin(sz,S[:i]);te=sz==S[i];out={}
    for nm,cols in (('U1',list(range(8))),('U1 no goalie',[0,1,2,3,4,6,7])):
        f,b=pois(np.r_[XH[tr],XA[tr]][:,cols],np.r_[yh[tr],ya[tr]]);pt,pe=probs(f(XH[tr][:,cols]),f(XA[tr][:,cols])),probs(f(XH[te][:,cols]),f(XA[te][:,cols]))
        out[nm]={m:ap(cal(pt[m],z[m].to_numpy()[tr]),pe[m]) for m in T}
        if nm=='U1' and i==4: print('coef',dict(zip(['c','home','base','goalrt','shotrt','goalie','b2b_own','b2b_opp'],b.round(3))))
    out['official']={m:bz[m].to_numpy()[te] for m in T};out['official recal']={m:ap(cal(bz[m].to_numpy()[tr],z[m].to_numpy()[tr]),bz[m].to_numpy()[te]) for m in T}
    P[S[i]]=(te,out)
    for m in T:
        y=z[m].to_numpy()[te];r=dict(season=S[i],market=m,n=len(y),**{q:((out[q][m]-y)**2).mean() for q in out});u=(out['U1'][m]-y)**2-(out['official recal'][m]-y)**2;q=np.random.default_rng(1);bs=u[q.integers(0,len(u),(2000,len(u)))].mean(1);r.update(d=u.mean(),lo=np.quantile(bs,.025),hi=np.quantile(bs,.975));rows.append(r)
r=pd.DataFrame(rows);print(r.round(4).to_string(index=False));print('mean over markets',r.groupby('season')[['official','official recal','U1 no goalie','U1']].mean().round(5))
te,o=P['20262027'];g=z[te][['date','team_h','team_a']].reset_index(drop=True);g['game']=g.team_a+'@'+g.team_h;g['date']=g.date.astype(str).str[:10]
for m in T:g[m]=o['U1'][m]
D=pd.read_csv('paired.csv');D=D[D.opp.notna()].merge(g,on=['date','game'],how='left');assert D.home_ml.notna().all()
def pick(r):
    if r.market=='moneyline':return r.home_ml if r.home==1 else 1-r.home_ml
    if r.market=='spread':return 1-r.away_minus15 if r.home==1 else 1-r.home_minus15
    q=r.over55 if r.line==5.5 else r.over65;return q if r.sel=='Over' else 1-q
D['u']=D.apply(pick,axis=1);D.to_csv('unified_priced.csv',index=False)
def rep(x,ps,e):
    x=x.reset_index(drop=True)
    for n,p in ps.items():
        A.pscore(n,p.reset_index(drop=True),x.win.astype(float),x.date,x.nv)
    A.pscore('no-vig',x.nv,x.win.astype(float),x.date);A.weight(x.win.to_numpy(float),ps['one model'].to_numpy(),x.nv.to_numpy())
    for n,p in ps.items():
        p=p.reset_index(drop=True);b=pd.concat([x.assign(p=p,o_=x.od,w=x.win),x.assign(p=1-p,o_=x.opp,w=1-x.win)],ignore_index=True);u=np.where(b.w==1,win(b.o_),-1);A.fmt(n+' gate',A.gate(b.p,b.o_,e).to_numpy(),u,b.w.to_numpy(),b.date)
for m in ('moneyline','spread','total'):
    x=D[D.market==m];print('== PRICED',m,len(x));rep(x,{'official':x.p,'one model':x.u,'one model+market':(x.u+x.nv)/2},.03)
x=pd.read_csv('goalie_panel_r1.csv');c=['p_v0_1','p_v0_2','p_v0_3','p_r1'];x=x[x[c].notna().all(axis=1)].rename(columns={'over_odds':'od','under_odds':'opp','y':'win'});x['one']=x[c].mean(axis=1);print('== PRICED goalie saves',len(x));rep(x,{'official':x.p_v0_2,'one model':x.one,'one model+market':(x.one+x.nv)/2},.04)
