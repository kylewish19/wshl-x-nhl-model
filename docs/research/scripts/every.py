import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('market.py').read().split("if __name__=='__main__':")[0]);M=D.copy()
    s_=open('old.py').read();s_=s_.replace("    for mk in ('total','spread'):","    for mk in ('total','spread'):",1).replace("        x=B[B.sd==1]","        KEEP.append(B.assign(market=mk,season=s_,book=book));x=B[B.sd==1]").replace("B['pr']=np.where(B.y==1,win(B.od),-1.);x=","B['pr']=np.where(B.y==1,win(B.od),-1.);KEEP.append(B.assign(market=mk,season=s_,book=book));x=")
    KEEP=[];exec(s_)
Q=pd.concat([k for k in KEEP if k.book.iloc[0]=='betmgm']+[M.assign(book='fanduel')],ignore_index=True)
Q=Q[['date','season','market','od','y','u','f','nv','pr','book']];Q['season']=Q.season.map({'20232024':'23-24','20242025':'24-25','20252026':'25-26','20262027':'26-27'})
def line(n,k):
    x=Q[k];n_=len(x)
    if not n_:return f'{n:34s} -'
    b=A.boot(pd.DataFrame({'date':x.date,'u':x.pr,'n':1.}),['u','n']);r=b[:,0]/b[:,1];return f"{n:34s} {int(x.y.sum())}-{int(n_-x.y.sum())} {100*x.y.mean():.1f}% {x.pr.sum():+.1f}u ROI {100*x.pr.mean():+.1f}% [{100*np.quantile(r,.025):+.0f},{100*np.quantile(r,.975):+.0f}] avg odds-implied {100*imp(x.od).mean():.1f}%"
for mk in ('ml','spread','total'):
    for nm,c in (('official','f'),('master','u')):
        k=(Q.market==mk)&(Q[c]>.5);print('==',mk,nm,'EVERY PICK');print(line('all',k))
        for z_ in sorted(Q.season[k].unique()):print('  ',line(z_,k&(Q.season==z_)))
        for lo,hi in ((.5,.55),(.55,.6),(.6,.65),(.65,.7),(.7,1)):print('  ',line(f'conf {lo:.2f}-{hi:.2f}',(Q.market==mk)&(Q[c]>lo)&(Q[c]<=hi)))
for nm,c in (('official','f'),('master','u')):
    z_=Q[(Q[c]>.5)].copy();z_['rk']=z_.groupby('date')[c].rank(ascending=False,method='first')
    for N in (1,3,10):
        ix=Q.index.isin(z_.index[z_.rk<=N]);print(f'== {nm} top {N} per day, all markets');print(line('all',ix))
        for q_ in ('23-24','24-25','25-26','26-27'):print('  ',line(q_,ix&(Q.season==q_)))
    zz=z_[z_.market=='ml'].copy();zz['rk']=zz.groupby('date')[c].rank(ascending=False,method='first');ix=Q.index.isin(zz.index[zz.rk<=1]);print(line(nm+' best ML pick of day',ix))
g=pd.read_csv('goalie_panel_r1.csv')
for m in ('v0_1','v0_2','v0_3','r1'):
    p=g['p_'+m]
    for lo in (.5,.6,.65):
        o=(p>lo)|(1-p>lo);x=g[o&p.notna()];ov=x['p_'+m]>.5;w=np.where(ov,x.y,1-x.y);u=np.where(w==1,win(np.where(ov,x.over_odds,x.under_odds)),-1);print('goalie',m,'conf>',lo,int(w.sum()),'-',int(len(w)-w.sum()),round(u.sum(),1))
