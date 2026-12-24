import io,contextlib
src=open('unified.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("te,o=P['20262027'];g=z[te]")])
from ext import ext
x,_=ext();x['lab']=x.file.str.extract(r'_(open|morning|midday|close)')[0];x=x[x.lab.eq('morning')].sort_values('t')
num=['ml_home','ml_away','spread_home','spread_home_odds','spread_away','spread_away_odds','total_line','total_over_odds','total_under_odds']
for c in num:x[c]=pd.to_numeric(x[c],errors='coerce')
last=x[x.bookmaker=='fanduel'].groupby(['gd','h','a']).t.max().rename('tm');x=x.merge(last,on=['gd','h','a']);x=x[x.t==x.tm].drop_duplicates(['gd','h','a','bookmaker'])
G=[]
for s_ in S[2:]:
    te,o=P[s_];g=z[te][['date','season','team_h','team_a']+T].reset_index(drop=True)
    for m in T:g['u_'+m]=o['U1'][m];g['f_'+m]=o['official'][m]
    G.append(g)
G=pd.concat(G,ignore_index=True);G['gd']=G.date.dt.strftime('%Y-%m-%d');G=G.rename(columns={'team_h':'h','team_a':'a'})
f=x[x.bookmaker=='fanduel'].merge(G,on=['gd','h','a'],how='inner');print('games with FanDuel',f.groupby('season').size().to_dict(),'of',G.groupby('season').size().to_dict());print('books',x[x.bookmaker!='fanduel'].bookmaker.value_counts().to_dict())
nv=lambda a,b:imp(a)/(imp(a)+imp(b))
R=[]
def add(k,mk,sel,line,od,opp,y,pu,pf,home,cons,nb):
    q=pd.DataFrame(dict(date=k.gd,season=k.season,h=k.h,a=k.a,market=mk,sel=sel,line=line,od=od,opp=opp,y=y,u=pu,f=pf,home=home,cons=cons,nb=nb));R.append(q[q.od.notna()&q.opp.notna()&q.od.abs().ge(100)&q.opp.abs().ge(100)])
ob=x[x.bookmaker!='fanduel'].merge(f[['gd','h','a','spread_home','total_line']].rename(columns={'spread_home':'sh','total_line':'tl'}),on=['gd','h','a'])
def con(k,A1,B1):
    w=k.assign(p=nv(k[A1],k[B1]));w=w[w.p.between(.02,.98)];return w.groupby(['gd','h','a']).p.agg(['mean','size'])
cm=con(ob,'ml_home','ml_away');cs=con(ob[ob.spread_home==ob.sh],'spread_home_odds','spread_away_odds');ct=con(ob[ob.total_line==ob.tl],'total_over_odds','total_under_odds')
K=pd.MultiIndex.from_frame(f[['gd','h','a']]);gm=cm.reindex(K).to_numpy();gs=cs.reindex(K).to_numpy();gt=ct.reindex(K).to_numpy()
for side in (1,0):
    sg=lambda p:p if side else 1-p
    add(f,'ml','home' if side else 'away',np.nan,f.ml_home if side else f.ml_away,f.ml_away if side else f.ml_home,sg(f.home_ml),sg(f.u_home_ml),sg(f.f_home_ml),side,sg(gm[:,0]),gm[:,1])
    k=f[f.spread_home.abs()==1.5];i=(f.spread_home.abs()==1.5).to_numpy()
    fav=k.spread_home<0;ph=lambda t:np.where(fav,k[t+'home_minus15'],1-k[t+'away_minus15']);y_=np.where(fav,k.home_minus15,1-k.away_minus15)
    add(k,'spread','home' if side else 'away',np.where(side,k.spread_home,-k.spread_home),k.spread_home_odds if side else k.spread_away_odds,k.spread_away_odds if side else k.spread_home_odds,sg(y_),sg(ph('u_')),sg(ph('f_')),side,sg(gs[i,0]),gs[i,1])
    j=f.total_line.isin([5.5,6.5]).to_numpy();k=f[j];lo=k.total_line==5.5;pt=lambda t:np.where(lo,k[t+'over55'],k[t+'over65'])
    add(k,'total','over' if side else 'under',k.total_line,k.total_over_odds if side else k.total_under_odds,k.total_under_odds if side else k.total_over_odds,sg(pt('')),sg(pt('u_')),sg(pt('f_')),side,sg(gt[j,0]),gt[j,1])
D=pd.concat(R,ignore_index=True);D['nv']=nv(D.od,D.opp);D['pr']=np.where(D.y==1,win(D.od),-1.);D.to_pickle('market.pkl')
if __name__=='__main__':
    dis=D.season.eq('20242025');cf=~dis
    def show(n,k):
        for t,q in (('DISCOVER',dis),('CONFIRM 25-26',D.season.eq('20252026')),('CONFIRM 26-27',D.season.eq('20262027'))):A.fmt(f'{n} {t}',(k&q).to_numpy(),D.pr.to_numpy(),D.y.to_numpy(),D.date)
    for m in ('ml','spread','total'):
        q=D[(D.market==m)&(D.home==1)].reset_index(drop=True);print('=== T1',m,len(q));A.pscore('official',q.f,q.y,q.date,q.nv);A.pscore('U1',q.u,q.y,q.date,q.nv);A.pscore('no-vig',q.nv,q.y,q.date);A.weight(q.y.to_numpy(float),q.u.to_numpy(),q.nv.to_numpy());A.weight(q.y.to_numpy(float),q.f.to_numpy(),q.nv.to_numpy())
        print('T2');show(m+' official gate',(D.market==m)&A.gate(D.f,D.od));show(m+' U1 gate',(D.market==m)&A.gate(D.u,D.od))
        print('T3 FanDuel vs other books');ev=D.cons*(1+win(D.od))-1
        for e in (0,.01,.02,.03):show(f'{m} ev>={e}',(D.market==m)&(D.nb>=3)&(ev>=e))
    print('T4');M=D.market
    for n,k in {'ml favourites':(M=='ml')&(D.nv>.5),'ml underdogs':(M=='ml')&(D.nv<.5),'ml home dogs':(M=='ml')&(D.nv<.5)&(D.home==1),'+1.5':(M=='spread')&(D.line==1.5),'-1.5':(M=='spread')&(D.line==-1.5),'over 5.5':(M=='total')&(D.line==5.5)&(D.sel=='over'),'under 5.5':(M=='total')&(D.line==5.5)&(D.sel=='under'),'over 6.5':(M=='total')&(D.line==6.5)&(D.sel=='over'),'under 6.5':(M=='total')&(D.line==6.5)&(D.sel=='under')}.items():show(n,k)
