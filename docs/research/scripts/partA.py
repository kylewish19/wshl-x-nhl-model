from load import *
import json,sys
from scipy.stats import skellam
from sklearn.metrics import roc_auc_score
S=20261223
d=pd.read_csv('paired.csv')
def boot(df,cols,B=5000,seed=S,ratio=None):
    """date-cluster bootstrap of sums; returns 2.5/97.5 for each col"""
    g=df.groupby('date')[cols].sum().to_numpy();r=np.random.default_rng(seed);i=r.integers(0,len(g),(B,len(g)))
    return g[i].sum(1)
def fmt(name,sel,u,w,dates):
    n=int(sel.sum());x=pd.DataFrame({'date':dates,'u':np.where(sel,u,0.),'n':sel.astype(float)});b=boot(x,['u','n']);roi=b[:,0]/np.maximum(b[:,1],1)
    print(f"{name:34s} n={n:3d} {int(w[sel].sum())}-{int(n-w[sel].sum())} {100*w[sel].mean() if n else 0:5.1f}% units {u[sel].sum():+8.3f} ROI {100*u[sel].sum()/max(n,1):+6.1f}%  units95[{np.quantile(b[:,0],.025):+.1f},{np.quantile(b[:,0],.975):+.1f}] ROI95[{100*np.quantile(roi,.025):+.0f},{100*np.quantile(roi,.975):+.0f}]")
def sides(m):
    x=d[(d.market==m)&d.opp.notna()].reset_index(drop=True)
    a=x[['date','game','p','od','nv','win']].copy();a['line']=x.line;a['i']=x.index;a['sel']=x.sel
    b=a.copy();b['p']=1-x.p;b['od']=x.opp;b['nv']=1-x.nv;b['win']=1-x.win;b['sel']='opp'
    return x,pd.concat([a.assign(prim=1),b.assign(prim=0)],ignore_index=True)
def gate(p,od,e=.03): return ((p-imp(od))>=e-1e-12)&((p*(1+win(od))-1)>=.05-1e-12)
def pscore(name,p,y,dates,ref=None):
    p=np.clip(p,1e-6,1-1e-6);br=(p-y)**2;ll=-(y*np.log(p)+(1-y)*np.log(1-p))
    s=f"{name:22s} Brier {br.mean():.4f} LL {ll.mean():.4f} meanP {p.mean():.3f} act {y.mean():.3f}"
    if ref is not None:
        q=np.clip(ref,1e-6,1-1e-6);rb=(q-y)**2;x=pd.DataFrame({'date':dates,'u':br-rb,'n':1.});b=boot(x,['u','n']);t=b[:,0]/b[:,1];s+=f"  dBrier vs no-vig {np.mean(br-rb):+.4f} [{np.quantile(t,.025):+.4f},{np.quantile(t,.975):+.4f}]"
    print(s)
def weight(y,pm,pn):
    from scipy.optimize import minimize
    L=lambda p:np.log(p/(1-p));X=np.c_[np.ones(len(y)),L(pn),L(pm)-L(pn)]
    f=lambda b:np.sum(np.logaddexp(0,X@b)-y*(X@b));r=minimize(f,[0,1,0],method='BFGS');q=1/(1+np.exp(-X@r.x));H=X.T@(X*(q*(1-q))[:,None]);se=np.sqrt(np.diag(np.linalg.inv(H)))
    print('  weight test: slope no-vig %.2f (se %.2f); weight on model disagreement %.2f (se %.2f)'%(r.x[1],se[1],r.x[2],se[2]))
if __name__=='__main__':
    print('== A MONEYLINE');x,s=sides('moneyline');u=np.where(s.win==1,win(s.od),-1);w=s.win.to_numpy();D=s.date
    dirn=s.prim.eq(1).to_numpy();sh=(s.p+s.nv)/2;fav=(s.nv>.5).to_numpy()
    print('games',len(x),'model side = market favourite in',(dirn&fav).sum(),'; exact pickems',(s.nv==.5).sum()//2)
    G=gate(s.p,s.od).to_numpy();Gs=gate(sh,s.od).to_numpy();pol={'A1 model side, no filter':dirn,'A2 original Playable gate':G,'A3 same-direction gate':G&dirn,'A2 minus A3 (switched side)':G&~dirn,'A4 market favourite, no model':fav,'A1 where agrees w/ favourite':dirn&fav,'A1 where model takes underdog':dirn&~fav,'A5 shrink50 gate':Gs,'A6 shrink50 same-direction':Gs&(sh>.5).to_numpy(),'A1 excluding A2 games':dirn&~s.i.isin(s.i[G]).to_numpy()}
    for k,v in pol.items(): fmt(k,v,u,w,D)
    a=pd.DataFrame({'date':D,'u':np.where(dirn,u,0)-np.where(fav,u,0)});b=boot(a,['u']);print('A1-A4 units %.2f 95[%.1f,%.1f]'%(a.u.sum(),*np.quantile(b[:,0],[.025,.975])))
    big=u*dirn;print('A1 by period:');
    for nm,lo,hi in [('Sep29-Oct9','2026-09','2026-10-31'),('Nov8-28','2026-11-01','2026-11-29'),('Nov30-Dec20','2026-11-30','2026-12-31')]:
        k=((D>=lo)&(D<=hi)).to_numpy();fmt('  '+nm+' A1',dirn&k,u,w,D);fmt('  '+nm+' A4 fav',fav&k,u,w,D)
    h=np.where(x.home==1,1,0);ph=np.where(h,x.p,1-x.p);nh=np.where(h,x.nv,1-x.nv);y=np.where(h,x.win,1-x.win).astype(float)
    pscore('official',ph,y,x.date,nh);pscore('shrink50',(ph+nh)/2,y,x.date,nh);pscore('no-vig',nh,y,x.date);print('AUC',*[round(roc_auc_score(y,q),3) for q in (ph,(ph+nh)/2,nh)]);weight(y,ph,nh)
    f=s[s.nv>.5].copy();f['band']=pd.cut(f.nv,[.5,.55,.6,.65,.7,.9]);print(f.groupby('band',observed=True).agg(n=('win','size'),market=('nv','mean'),model=('p','mean'),won=('win','mean')).round(3))
    print('prob range official fav side',s.p.max(),' market',s.nv.max())
    print('== D SPREAD (+1.5 side)');x,s=sides('spread');u=np.where(s.win==1,win(s.od),-1);w=s.win.to_numpy();D=s.date;dirn=s.prim.eq(1).to_numpy();G=gate(s.p,s.od).to_numpy()
    print('lines',len(x),'all +1.5',(x.line==1.5).all())
    for k,v in {'every +1.5':dirn,'every -1.5':~dirn,'original gate':G,'gate on +1.5':G&dirn,'gate on -1.5':G&~dirn}.items(): fmt(k,v,u,w,D)
    pscore('official',x.p,x.win.astype(float),x.date,x.nv);pscore('no-vig',x.nv,x.win.astype(float),x.date);weight(x.win.to_numpy(float),x.p.to_numpy(),x.nv.to_numpy())
    x['mlfav']=x.od<x.opp;x['band']=pd.cut(x.p,[.5,.6,.65,.7,.75,.8]);print(x.groupby('band',observed=True).agg(n=('win','size'),model=('p','mean'),market=('nv','mean'),won=('win','mean')).round(3))
    x['underdog']=np.where(x.nv<.6,'big dog +1.5 (mkt<60%)',np.where(x.nv<.68,'mid','close game (mkt>=68%)'));print(x.groupby('underdog').agg(n=('win','size'),model=('p','mean'),market=('nv','mean'),won=('win','mean')).round(3))
    print(x.groupby('home').agg(n=('win','size'),model=('p','mean'),market=('nv','mean'),won=('win','mean')).round(3))
    print('== E TOTALS');x,s=sides('total');u=np.where(s.win==1,win(s.od),-1);w=s.win.to_numpy();D=s.date;dirn=s.prim.eq(1).to_numpy();G=gate(s.p,s.od).to_numpy();ov=((s.prim==1)&(s.sel=='Over'))|((s.prim==0)&s.i.isin(x.index[x.sel=='Under']));ov=ov.to_numpy();l=s.line.to_numpy()
    print('lines',len(x),x.line.value_counts().to_dict())
    for k,v in {'model side all':dirn,'original gate':G,'gate Over 5.5':G&ov&(l==5.5),'gate Under 6.5':G&~ov&(l==6.5),'gate other':G&~((ov&(l==5.5))|(~ov&(l==6.5))),'all Overs':ov,'all Unders':~ov,'all Over 5.5':ov&(l==5.5),'all Under 6.5':~ov&(l==6.5)}.items(): fmt(k,v,u,w,D)
    o=(x.sel=='Over').to_numpy();po=np.where(o,x.p,1-x.p);no=np.where(o,x.nv,1-x.nv);y=np.where(o,x.win,1-x.win).astype(float)
    pscore('official',po,y,x.date,no);pscore('no-vig',no,y,x.date);weight(y,po,no)
    for L in (5.5,6.5):
        k=(x.line==L).to_numpy();print('  line',L);pscore('  official',po[k],y[k],x.date[k],no[k]);
    # luck test: qualifiers vs market-implied chance; note Oct4/6 etc
    q=s[G];r=np.random.default_rng(S);sim=(r.random((200000,len(q)))<q.nv.to_numpy()).sum(1);print('gate wins',q.win.sum(),'of',len(q),'market expects %.1f'%q.nv.sum(),'model expects %.1f'%q.p.sum(),'P(>= that) if market right: %.3f'%(sim>=q.win.sum()).mean())
