import io,contextlib,sys
src=open('unified.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("# home goals = goals conceded")])
raw=d.copy();t=raw[['date','game_id','team','opponent','tsa']].copy();t['sf']=t.merge(t[['game_id','team','tsa']].rename(columns={'team':'opponent','tsa':'x'}),on=['game_id','opponent'],how='left').x.to_numpy()
F=pd.DataFrame(index=d.index);lg_=np.log
for n in (5,10,20):
    t[f'sa{n}']=t.groupby('team').tsa.transform(lambda x:x.shift().rolling(n,min_periods=1).mean());t[f'sf{n}']=t.groupby('team').sf.transform(lambda x:x.shift().rolling(n,min_periods=1).mean())
o=t[['game_id','team']+[f'sf{n}' for n in (5,10,20)]].rename(columns={'team':'opponent'});m_=t[['game_id','team','opponent']].merge(o,on=['game_id','opponent'],how='left')
for n in (5,10,20):F[f'own_allowed_{n}']=lg_(t[f'sa{n}']);F[f'opp_shots_{n}']=lg_(m_[f'sf{n}'].to_numpy())
gg=d.groupby('goalie_id');F['shot_rating']=d.ls;F['goalie_faced_20']=lg_(gg.shots_against.transform(lambda x:x.shift().rolling(20,min_periods=1).mean()).clip(lower=10))
F['save_rate']=lg_(d.sv);a_=gg.saves.transform(lambda x:x.shift().rolling(20,min_periods=1).sum());b_=gg.shots_against.transform(lambda x:x.shift().rolling(20,min_periods=1).sum());F['save_rate_20']=(a_+300*d.sv)/(b_+300);F['save_rate_20']=F.save_rate_20.fillna(d.sv)
opp=d[['game_id','team','lg','b2b']].rename(columns={'team':'opponent','lg':'olg','b2b':'ob2b'});q=d[['game_id','opponent']].merge(opp,on=['game_id','opponent'],how='left')
F['exp_margin']=np.exp(q.olg.to_numpy())-np.exp(d.lg);F['exp_total']=np.exp(q.olg.to_numpy())+np.exp(d.lg)
F['home']=d.is_home.astype(float);F['b2b']=d.b2b;F['opp_b2b']=q.ob2b.to_numpy();F['rest']=(d.date-gg.date.shift()).dt.days.clip(1,14).fillna(7)
cnt=gg.cumcount();sh_=d.toi_seconds.lt(3000).astype(float);F['short_rate']=(sh_.groupby(d.goalie_id).cumsum()-sh_+1)/(cnt+20)
r_=raw[['goalie_id','date']].copy();r_['v']=1.;F['starts7']=r_.groupby('goalie_id',group_keys=False).apply(lambda g:pd.Series([((g.date<x)&(g.date>=x-pd.Timedelta(days=7))).sum() for x in g.date],index=g.index)).astype(float)
use=d.date.ge('2022-07-01').to_numpy();seas=d.season.astype(str).to_numpy();X=F.to_numpy(float);y=d.saves.to_numpy(float)
def fitp(tr,l2,cols=None):
    A_=X[tr];md=np.nanmedian(A_,0);A_=np.where(np.isnan(A_),md,A_);mu,sd=A_.mean(0),A_.std(0);Z=np.c_[np.ones(len(A_)),(A_-mu)/sd]
    f=lambda b:(np.exp(Z@b)-y[tr]*(Z@b)).sum()+l2*(b[1:]**2).sum();g=lambda b:Z.T@(np.exp(Z@b)-y[tr])+2*l2*np.r_[0,b[1:]]
    b=minimize(f,np.r_[np.log(y[tr].mean()),np.zeros(X.shape[1])],jac=g,method='BFGS').x
    return (lambda k:np.exp(np.c_[np.ones(k.sum()),(np.where(np.isnan(X[k]),md,X[k])-mu)/sd]@b)),b[1:]
def pov(r,mu,L): return 1-np.searchsorted(np.sort(r),L/np.asarray(mu),side='right')/len(r)
S=['20222023','20232024','20242025','20252026','20262027'];tr0=use&(seas==S[0]);k0=seas==S[1]
best=min((float((lambda m:(m-y[k0]*np.log(m)).mean())(fitp(tr0,l)[0](k0))),l) for l in (5,50,500));l2=best[1];print('ridge',l2)
r1raw=(np.exp(d.ls)*d.sv).to_numpy();out=np.full(len(d),np.nan)
for i in range(1,5):
    tr=use&np.isin(seas,S[:i]);te=seas==S[i];f,b=fitp(tr,l2);e=f(te);out[te]=e;ra=y[tr]/f(tr);rr=y[tr]/r1raw[tr];e1=r1raw[te]*rr.mean()
    B=np.mean([(pov(ra,e,L)-(y[te]>L))**2 for L in LINES],0);B1=np.mean([(pov(rr,r1raw[te],L)-(y[te]>L))**2 for L in LINES],0);dl=B-B1;bs=A.boot(pd.DataFrame({'date':d.date[te],'u':dl,'n':1.}),['u','n']);v=bs[:,0]/bs[:,1]
    print(S[i],te.sum(),'M1 MAE %.3f Brier %.5f | R1 %.3f %.5f | d %+.5f [%.5f,%.5f]'%(abs(e-y[te]).mean(),B.mean(),abs(e1-y[te]).mean(),B1.mean(),dl.mean(),*np.quantile(v,[.025,.975])))
    if i==4: last=ra;print('weights (effect of 1 SD, % saves):',dict(sorted(zip(F.columns,(100*b).round(2)),key=lambda q:-abs(q[1]))))
d['m1']=out;x=pd.read_csv('goalie_panel_r1.csv');x['dt']=pd.to_datetime(x.date);x=x.merge(d[['date','team','m1']].rename(columns={'date':'dt'}),on=['dt','team'],how='left');assert x.m1.notna().all()
x['p_m1']=[pov(last,[a],L)[0] for a,L in zip(x.m1,x.line)];x=x.rename(columns={'over_odds':'od','under_odds':'opp','y':'win'})
def rep(x,cols):
    x=x.reset_index(drop=True);print('== priced',len(x));A.pscore('no-vig',x.nv,x.win,x.date)
    for n,c in cols:
        p=x[c] if isinstance(c,str) else c(x);A.pscore(n,p,x.win,x.date,x.nv);b=pd.concat([x.assign(p=p,o_=x.od,w=x.win),x.assign(p=1-p,o_=x.opp,w=1-x.win)],ignore_index=True);u=np.where(b.w==1,win(b.o_),-1);A.fmt(n+' gate',A.gate(b.p,b.o_,.04).to_numpy(),u,b.w.to_numpy(),b.date)
    A.weight(x.win.to_numpy(),x.p_m1.clip(.01,.99).to_numpy(),x.nv.to_numpy())
rep(x,[('master',"p_m1"),('R1','p_r1'),('v0.2','p_v0_2')]);z3=x[x.p_v0_3.notna()];rep(z3,[('master','p_m1'),('average of four',lambda q:q[['p_v0_1','p_v0_2','p_v0_3','p_r1']].mean(axis=1)),('v0.2','p_v0_2')])
c=x[['p_v0_1','p_v0_2','p_v0_3','p_r1','p_m1']].corr().round(2);print(c);print('expected saves corr v1/v2/v3\n',x[['e_v0_1','e_v0_2','e_v0_3','e_r1']].corr().round(2))
