import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    src=open('unified.py').read();exec(src[:src.index("te,o=P['20262027'];g=z[te]")])
import ext as X
r=pd.read_pickle('ext_odds.pkl');r=r[r.home_team.notna()].copy();r['h']=r.home_team.map(lambda x:X.C.get(X.nm(x)));r['a']=r.away_team.map(lambda x:X.C.get(X.nm(x)));r['start']=pd.to_datetime(r.commence_time,utc=True,errors='coerce',format='mixed');r['gd']=r.start.dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')
o=r[(r.gd<'2024-08')&r.h.notna()].copy();o['t']=pd.to_datetime(o.date.astype(str)+' 17:00',utc=True,errors='coerce');o=o[o.t<o.start]
n=r[(r.gd>='2025-08')&(r.gd<'2026-08')&r.h.notna()&(r.bookmaker=='betmgm')].copy();n['t']=pd.to_datetime(n.snapshot_taken_at_utc,utc=True,errors='coerce',format='mixed');n=n[n.t<n.start]
def run(name,q,book,s_):
    q=q[q.bookmaker==book].copy()
    for c in ['spread_home','spread_home_odds','spread_away_odds','total_line','total_over_odds','total_under_odds']:q[c]=pd.to_numeric(q[c],errors='coerce')
    q=q[q.total_over_odds.notna()&q.spread_home_odds.notna()].sort_values('t').drop_duplicates(['gd','h','a'],keep='last')
    te,O=P[s_];g=z[te][['date','team_h','team_a']+T].reset_index(drop=True)
    for m in T:g['u_'+m]=O['U1'][m];g['f_'+m]=O['official'][m]
    g['gd']=g.date.dt.strftime('%Y-%m-%d');f=q.merge(g.rename(columns={'date':'D','team_h':'h','team_a':'a'}),on=['gd','h','a']);print('=====',name,book,len(f),'games')
    for mk in ('total','spread'):
        if mk=='total':
            k=f[f.total_line.isin([5.5,6.5])];l=k.total_line==5.5;pt=lambda t:np.where(l,k[t+'over55'],k[t+'over65']);O1,O2,line=k.total_over_odds,k.total_under_odds,k.total_line
        else:
            k=f[f.spread_home.abs()==1.5];fv=k.spread_home<0;pt=lambda t:np.where(fv,k[t+'home_minus15'],1-k[t+'away_minus15']);O1,O2,line=k.spread_home_odds,k.spread_away_odds,k.spread_home
        y=pt('');pm=imp(O1)/(imp(O1)+imp(O2));B=[]
        for sd in (1,0):
            sg=lambda v:v if sd else 1-v
            B.append(pd.DataFrame(dict(date=k.D,od=O1 if sd else O2,y=sg(y),u=sg(pt('u_')),f=sg(pt('f_')),nv=sg(pm),sd=sd,line=line)))
        B=pd.concat(B,ignore_index=True);B['pr']=np.where(B.y==1,win(B.od),-1.);x=B[B.sd==1].reset_index(drop=True)
        A.pscore(mk+' official',x.f,x.y,x.date,x.nv);A.pscore(mk+' U1',x.u,x.y,x.date,x.nv);A.weight(x.y.to_numpy(float),x.u.to_numpy(),x.nv.to_numpy())
        for nm_,c in (('official','f'),('U1','u')):A.fmt(f'{mk} {nm_} gate',A.gate(B[c],B.od).to_numpy(),B.pr.to_numpy(),B.y.to_numpy(),B.date)
        if mk=='total':
            for L_,sd,nm_ in ((6.5,0,'under 6.5'),(5.5,1,'over 5.5')):A.fmt(f'  official gate {nm_}',(A.gate(B.f,B.od)&(B.line==L_)&(B.sd==sd)).to_numpy(),B.pr.to_numpy(),B.y.to_numpy(),B.date)
run('2023-24',o,'betmgm','20232024');run('2023-24',o,'caesars','20232024');run('2025-26',n,'betmgm','20252026')
