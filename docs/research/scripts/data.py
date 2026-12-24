"""Pair frozen official probabilities with both original FanDuel prices. Read-only."""
from load import *
import glob
P='/home/claude/kylewish19/wshl-x-nhl-model/'
import sys;sys.path.insert(0,P+'src')
def odds():
    fs=[]
    for f in sorted(glob.glob(P+'data/odds/*FanDuel*.csv')):
        d=pd.read_csv(f)
        if 'market' in d: fs.append(d)
    for x in ('05','07'): fs.append(pd.read_csv(P+f'data/partial/2026-12-{x}/odds/2026-12-{x}_core_FanDuel.csv'))
    w=pd.read_csv(P+'data/results/partial/2026-12-20/frozen_team/fanduel_input.csv');L=[]
    for r in w.itertuples():
        g=f'{r.away}@{r.home}'
        for m,s_,l,o_ in [('moneyline',r.away,None,r.away_ml),('moneyline',r.home,None,r.home_ml),('spread',r.away,r.away_spread,r.away_spread_odds),('spread',r.home,r.home_spread,r.home_spread_odds),('total','Over',r.total_line,r.over_odds),('total','Under',r.total_line,r.under_odds)]:
            L.append(dict(date='2026-12-20',game=g,market=m,selection=s_,line=l,odds_american=o_))
    fs.append(pd.DataFrame(L))
    o=pd.concat(fs);o=o[o.market.isin(['moneyline','spread','total'])].copy()
    o['line']=pd.to_numeric(o.line,errors='coerce');return o.drop_duplicates(['date','game','market','selection','line'])
from wshlx_nhl import team_aliases
import inspect
def names():
    s=open(P+'scripts/assemble_core_slate.py').read();i=s.index('TEAM_NAMES');j=s.index('}',i);ns={};exec(s[i:j+1],ns);return ns['TEAM_NAMES']
def paired():
    b=blocks();a=b['IV-A'];a=a[a.source!='late'].copy();o=odds();N=names();inv={v:k for k,v in N.items()}
    o['sel']=o.selection.map(lambda x:inv.get(x,x))
    R=[]
    for r in a.itertuples():
        q=o[(o.date==r.date)&(o.game==r.game)&(o.market==r.market)]
        if r.market=='total': q=q[q.line==r.line]
        me=q[q.sel==r.selection];ot=q[q.sel!=r.selection]
        away,home=r.game.split('@')
        R.append(dict(date=r.date,game=r.game,market=r.market,sel=r.selection,line=r.line,p=r.p,od=r.od,win=int(r.result=='WIN'),src=r.source,
          od_file=me.odds_american.iloc[0] if len(me) else np.nan,opp=ot.odds_american.iloc[0] if len(ot) else np.nan,nm=len(me),no=len(ot),
          home=int(r.selection==home) if r.market!='total' else int(r.selection=='Over')))
    d=pd.DataFrame(R);d['od']=d.od.fillna(d.od_file)
    q=imp(d.od);z=imp(d.opp);d['nv']=q/(q+z);d['hold']=q+z-1
    return d
if __name__=='__main__':
    d=paired();d.to_csv('paired.csv',index=False)
    print(d.groupby('market').agg(n=('p','size'),opp=('opp','count'),od=('od','count'),nm=('nm','max'),no=('no','max'),hold=('hold','mean')))
    bad=d[(d.od_file.notna())&(d.od!=d.od_file)];print('price mismatches',len(bad));print(d[d.opp.isna()].groupby(['date','market']).size())
    c=pd.concat([pd.read_csv(P+'data/results/'+f) for f in ['2026-11-29_moneyline_calibration_game_cohort.csv','moneyline_prospective_game_cohort.csv']])
    m=d[d.market=='moneyline'].merge(c,on=['date','game']);hp=np.where(m.home==1,m.p,1-m.p);hn=np.where(m.home==1,m.nv,1-m.nv);hw=np.where(m.home==1,m.win,1-m.win)
    print('ledger xcheck',len(m),abs(hp-m.official_home_probability).max(),abs(hn-m.no_vig_home_probability).max(),(hw!=m.home_win).sum())
