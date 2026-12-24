"""GOALIE_RATINGS_R1. Research only. Each date is scored from strictly earlier games."""
import warnings;warnings.simplefilter('ignore')
from load import *
import glob,sys,json,time
P='/home/claude/kylewish19/wshl-x-nhl-model/';sys.path.insert(0,P+'src')
import partA as A
from wshlx_nhl.goalie_workload_challenger import prep,fit,predict,LINES
def hist():
    g=pd.read_parquet('/home/claude/work/restore/team_goalie/processed/2026-11-24_goalie_features.parquet')
    t=pd.read_parquet('/home/claude/work/restore/team_goalie/processed/2026-11-24_team_games.parquet')
    for f in sorted(glob.glob('/home/claude/work/priv/backup/daily_history/*/goalie_starts.parquet')):
        g=pd.concat([g,pd.read_parquet(f)]);t=pd.concat([t,pd.read_parquet(f.replace('goalie_starts','team_games'))])
    g['date']=pd.to_datetime(g.date);t['date']=pd.to_datetime(t.date);g['goalie_id']=g.goalie_id.astype(str)
    assert not g.duplicated(['game_id','team']).any()
    d=g.merge(t[['game_id','team','shots_against']].rename(columns={'shots_against':'tsa'}),on=['game_id','team'],validate='1:1')
    return d.sort_values(['date','game_id','team']).reset_index(drop=True)
class R:
    def __init__(s,d):
        T=sorted(set(d.team)|{'UTA'});s.ix={t:i for i,t in enumerate(T)};s.T=T;m=lambda x:x.replace('ARI','UTA')
        n=len(T);s.n=n;s.K=2+3*n
        home=d.is_home.to_numpy();dt=d.team.map(m).map(s.ix).to_numpy();at=d.opponent.map(m).map(s.ix).to_numpy();ar=np.where(home==1,d.team,d.opponent);ar=pd.Series(ar).map(s.ix).to_numpy()
        # shots faced by d.team: attacker=opponent (home attacker when d.team is away)
        s.C=np.c_[np.zeros(len(d),int),2+at,2+n+dt,2+2*n+ar];s.h=(1-home).astype(float);s.y=d.tsa.to_numpy(float);s.day=(d.date-pd.Timestamp('2021-01-01')).dt.days.to_numpy()
    def eta(s,b,C,h): return b[C].sum(1)+b[1]*h
    def fit(s,end,day,hl,lam,b):
        lo=np.searchsorted(s.day,day-int(6*hl));C=s.C[lo:end];h=s.h[lo:end];y=s.y[lo:end];w=.5**((day-s.day[lo:end])/hl)
        pen=np.r_[1e-6,1e-3,np.full(s.K-2,lam)]
        for _ in range(3):
            mu=np.exp(s.eta(b,C,h));W=w*mu;r=w*(y-mu);g=-pen*b;g+=np.bincount(C.ravel(),np.repeat(r,4),s.K);g[1]+=r@h
            H=np.bincount((C[:,:,None]*s.K+C[:,None,:]).ravel(),np.repeat(W,16),s.K*s.K).reshape(s.K,s.K)
            c=np.bincount(C.ravel(),np.repeat(W*h,4),s.K);H[1]+=c;H[:,1]+=c;H[1,1]+=W@(h*h)
            H[np.diag_indices(s.K)]+=pen;b=b+np.linalg.solve(H,g)
        return b
    def walk(s,mask,hl,lam,ret=False):
        out=np.full(len(s.y),np.nan);b=np.zeros(s.K);b[0]=np.log(29);B={}
        for day in np.unique(s.day[mask]):
            e=np.searchsorted(s.day,day);b=s.fit(e,day,hl,lam,b);k=np.searchsorted(s.day,day+1);out[e:k]=np.exp(s.eta(b,s.C[e:k],s.h[e:k]))
        return out
def svrate(d,K=1000):
    c=d.groupby('goalie_id');ps=c.saves.cumsum()-d.saves;pa=c.shots_against.cumsum()-d.shots_against
    day=d.groupby('date')[['saves','shots_against']].sum();r=day.shift().rolling('400D').sum();lg=(r.saves/r.shots_against).reindex(d.date).to_numpy();lg=np.where(np.isfinite(lg),lg,.9)
    return (ps.to_numpy()+K*lg)/(pa.to_numpy()+K),lg
if __name__=='__main__':
    d=hist();print(len(d),d.game_id.nunique(),d.date.max().date());m=R(d);s=d.season.astype(str)
    dev=s.isin(['20222023','20232024']).to_numpy();t0=time.time();res=[]
    pll=lambda mu,y:(mu-y*np.log(mu)).mean()
    for hl in (60,120,240):
        for ln,lam in (('small',50),('medium',200),('large',800)):
            o=m.walk(dev,hl,lam);res.append((pll(o[dev],m.y[dev]),hl,lam,abs(o[dev]-m.y[dev]).mean()));print(hl,ln,lam,'devLL %.5f MAE %.4f'%(res[-1][0],res[-1][3]),round(time.time()-t0),flush=True)
    _,hl,lam,_=min(res);print('CHOSEN on 2022-24 only:',hl,lam)
    base=(d.team_shots_against_r20+d.opponent_shots_for_r20)/2;k=dev&base.notna().to_numpy();print('simple r20 average dev MAE %.4f'%abs(base[k]-m.y[k]).mean())
    al=m.walk(d.date.ge('2022-07-01').to_numpy(),hl,lam);sv,lg=svrate(d);d['tm']=al;d['sv']=sv
    cal=s.eq('20242025').to_numpy();share=d.shots_against[cal].sum()/d.tsa[cal].sum();fac=d.tsa[cal].sum()/al[cal].sum();d['raw']=al*sv;ratio=np.sort((d.saves[cal]/d.raw[cal]).to_numpy());sc=ratio.mean();d['e']=d.raw*sc;d['es']=al*fac*share
    print('cal share %.4f factor %.4f'%(share,fac))
    po=lambda raw,L:1-np.searchsorted(ratio,L/np.asarray(raw),side='right')/len(ratio)
    # existing Poisson challenger, same frozen design and rows
    a=pd.read_parquet('/home/claude/work/restore/team_goalie/processed/2026-11-24_goalie_features.parquet');q=prep(a);q['season']=q.season.astype(str);bd=fit(q[q.season.isin(['20222023','20232024'])],q[q.season.eq('20242025')]);rows=[]
    for S in ('20252026','20262027'):
        x=q[q.season.eq(S)];o,_=predict(bd,x);o=o['poisson_empirical'];y=x[['game_id','team','saves','shots_against','date']].reset_index(drop=True).merge(d[['game_id','team','raw','e','es']],on=['game_id','team'],validate='1:1');assert (len(y)==len(x))
        br=[];bo=[]
        for L in LINES: t=(y.saves>L).astype(float);br.append((po(y.raw,L)-t)**2);bo.append((o['prob'][L]-t)**2)
        dl=np.mean(br,0)-np.mean(bo,0);b=A.boot(pd.DataFrame({'date':y.date,'u':dl,'n':1.}),['u','n']);r_=b[:,0]/b[:,1]
        am=abs(y.e-y.saves)-abs(o['saves']-y.saves);bm=A.boot(pd.DataFrame({'date':y.date,'u':am,'n':1.}),['u','n']);rm=bm[:,0]/bm[:,1]
        print(S,len(y),'R1 saves MAE %.3f shots MAE %.3f Brier %.5f | Poisson %.3f %.3f %.5f | dMAE %+.3f [%.3f,%.3f] dBrier %+.5f [%.5f,%.5f]'%(abs(y.e-y.saves).mean(),abs(y.es-y.shots_against).mean(),np.mean(br),abs(o['saves']-y.saves).mean(),abs(o['shots']-y.shots_against).mean(),np.mean(bo),am.mean(),*np.quantile(rm,[.025,.975]),dl.mean(),*np.quantile(r_,[.025,.975])))
        rows.append(dict(season=S,n=len(y),r1_mae=abs(y.e-y.saves).mean(),poisson_mae=abs(o['saves']-y.saves).mean(),r1_brier=np.mean(br),poisson_brier=np.mean(bo)))
    pd.DataFrame(rows).to_csv('ratings_benchmark.csv',index=False)
    # variance ceiling
    k=s.isin(['20252026']).to_numpy();v=d.tsa[k].var();print('team shots variance %.1f mean %.1f; explained by R1 %.1f%%; pure Poisson floor %.0f%% of variance'%(v,d.tsa[k].mean(),100*(1-((d.tsa[k]-al[k]*fac)**2).mean()/v),100*d.tsa[k].mean()/v))
    # priced lines
    x=pd.read_csv('goalie_panel.csv',dtype={'goalie_id':str});x['dt']=pd.to_datetime(x.date);x['goalie_id']=x.goalie_id.str.replace('.0','',regex=False);E=[];MM=[];b=np.zeros(m.K);b[0]=np.log(29)
    f=lambda n:n.replace('ARI','UTA')
    for r in x.itertuples():
        day=(r.dt-pd.Timestamp('2021-01-01')).days;e=np.searchsorted(m.day,day);b=m.fit(e,day,hl,lam,b);ar=r.team if r.is_home==1 else r.opponent
        C=np.array([[0,2+m.ix[r.opponent],2+m.n+m.ix[r.team],2+2*m.n+m.ix[ar]]]);mu=np.exp(m.eta(b,C,np.array([1.-r.is_home])))[0]
        gid=r.goalie_id
        if not isinstance(gid,str):
            h=d[(d.date==r.dt)&(d.team==r.team)];assert len(h)==1 and h.goalie_name.iloc[0].split()[-1].lower()[:4]==r.goalie_name.split()[-1].lower()[:4],r;gid=h.goalie_id.iloc[0];MM.append((r.date,r.goalie_name,r.line,h.saves.iloc[0],r.saves)) if h.saves.iloc[0]!=r.saves else None
        p=d[(d.goalie_id==gid)&(d.date<r.dt)];l=d[(d.date<r.dt)&(d.date>=r.dt-pd.Timedelta(days=400))];LG=l.saves.sum()/l.shots_against.sum();E.append(mu*(p.saves.sum()+1000*LG)/(p.shots_against.sum()+1000))
    print('save mismatches archive vs frozen:',MM)
    x['raw']=E;x['e_r1']=x.raw*sc;x['p_r1']=[po([a],b)[0] for a,b in zip(x.raw,x.line)];x.to_csv('goalie_panel_r1.csv',index=False)
    print('== PRICED',len(x));A.pscore('R1',x.p_r1,x.y,x.date,x.nv);A.pscore('R1 shrink50',(x.p_r1+x.nv)/2,x.y,x.date,x.nv);A.pscore('official v0.2',x.p_v0_2,x.y,x.date,x.nv);A.pscore('no-vig',x.nv,x.y,x.date)
    aa=x.e_r1-x.line;bb=x.saves-x.line;c=np.cov(aa,bb);sl=c[0,1]/c[0,0];ee=bb-bb.mean()-sl*(aa-aa.mean());print('slope %.2f se %.2f; MAE %.2f'%(sl,np.sqrt((ee**2).mean()/((aa-aa.mean())**2).sum()),abs(x.saves-x.e_r1).mean()));A.weight(x.y.to_numpy(),np.clip(x.p_r1,.01,.99).to_numpy(),x.nv.to_numpy())
    both=pd.concat([x.assign(p=x.p_r1,od=x.over_odds,w=x.y),x.assign(p=1-x.p_r1,od=x.under_odds,w=1-x.y)],ignore_index=True);u=np.where(both.w==1,win(both.od),-1);A.fmt('R1 4pp gate',A.gate(both.p,both.od,.04).to_numpy(),u,both.w.to_numpy(),both.date)
