import io,contextlib,itertools
buf=io.StringIO()
with contextlib.redirect_stdout(buf):
    src=open('every.py').read();exec(src[:src.index("def line(n,k):")])
    ms=open('master.py').read();G_={};exec(ms[:ms.index("def rep(x,cols):")],G_)
ie=lambda d,c:d[c]-imp(d.od)
def mask(d,e,cap,same,agree):
    g=ie(d,'u');k=(g>=e)&(d.u*(1+win(d.od))-1>0)
    if cap:k&=g<=cap
    if same:k&=d.u>.5
    if agree:k&=ie(d,'f')>0
    return k.to_numpy()
grid=list(itertools.product((0,.02,.03,.04,.05,.06),(None,.08),(False,True),(False,True)))
U=pd.read_csv('unified_priced.csv');H=pd.concat([U.assign(f=U.p),U.assign(f=1-U.p,u=1-U.u,od=U.opp,win=1-U.win,nv=1-U.nv)],ignore_index=True).rename(columns={'win':'y'});H['market']=H.market.replace({'moneyline':'ml'});H['pr']=np.where(H.y==1,win(H.od),-1.)
def show(n,d,k):A.fmt(n,k,d.pr.to_numpy(float),d.y.to_numpy(float),d.date)
for m in ('ml','spread','total'):
    L=Q[(Q.market==m)&(Q.season!='26-27')].reset_index(drop=True);T_=Q[(Q.market==m)&(Q.season=='26-27')].reset_index(drop=True);h=H[H.market==m].reset_index(drop=True);R=[]
    for g in grid:
        k=mask(L,*g)
        if k.sum()>=150:R.append((L.pr[k].mean(),int(k.sum()),g))
    R.sort(key=lambda r:-r[0]);print('=====',m,'learning rows',len(L)//2,'rules profitable in learning',sum(r[0]>0 for r in R),'of',len(R))
    tests=[(T_.pr[mask(T_,*r[2])].mean() if mask(T_,*r[2]).any() else np.nan) for r in R];print('rank corr learning vs test',pd.Series([r[0] for r in R]).corr(pd.Series(tests),method='spearman').round(2),'rules profitable in both',sum(r[0]>0 and t>0 for r,t in zip(R,tests)))
    b=R[0][2];print('chosen (floor,cap,likely side,official agrees)',b);show('LEARN',L,mask(L,*b))
    for s_ in sorted(L.season.unique()):show('   '+s_,L,mask(L,*b)&(L.season==s_).to_numpy())
    show('TEST 26-27 all games',T_,mask(T_,*b));show('HIS CARDS',h,mask(h,*b))
    old=(A.gate(h.f,h.od)).to_numpy();show('HIS CARDS old Playable',h,old)
    c=(0.03,None,False,False);show('simple master 3pt: LEARN',L,mask(L,*c));show('simple master 3pt: TEST',T_,mask(T_,*c));show('simple master 3pt: HIS',h,mask(h,*c))
x=G_['x'];d=pd.concat([x.assign(u=x.p_m1,f=x.p_v0_2,o_=x.od,y=x.win),x.assign(u=1-x.p_m1,f=1-x.p_v0_2,o_=x.opp,y=1-x.win)],ignore_index=True);d['od']=d.o_;d['pr']=np.where(d.y==1,win(d.od),-1.);D_=sorted(d.date.unique());cum=x.groupby('date').size().sort_index().cumsum();cut=cum.index[(cum>=len(x)/2).argmax()]
L,T_=d[d.date<=cut].reset_index(drop=True),d[d.date>cut].reset_index(drop=True);R=sorted([(L.pr[mask(L,*g)].mean(),g) for g in grid if mask(L,*g).sum()>=15],key=lambda r:-r[0]);b=R[0][1];print('===== goalie, split after',cut,'chosen',b,'profitable in learning',sum(r[0]>0 for r in R),'of',len(R));show('LEARN',L,mask(L,*b));show('TEST',T_,mask(T_,*b));show('ALL old gate',d,A.gate(d.f,d.od,.04).to_numpy());show('ALL master 4pt',d,A.gate(d.u,d.od,.04).to_numpy())
