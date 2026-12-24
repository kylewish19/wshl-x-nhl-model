from load import *
import sys;sys.path.insert(0,'/home/claude/kylewish19/wshl-x-nhl-model/src')
s=open('/home/claude/kylewish19/wshl-x-nhl-model/scripts/assemble_core_slate.py').read();i=s.index('TEAM_NAMES');ns={};exec(s[i:s.index('}',i)+1],ns);C={v.lower():k for k,v in ns['TEAM_NAMES'].items()}
import unicodedata
nm=lambda x:unicodedata.normalize('NFKD',str(x)).encode('ascii','ignore').decode().lower().replace('.','')
C={nm(k):v for k,v in C.items()};C.update({'utah hockey club':'UTA','arizona coyotes':'ARI'})
def ext():
    d=pd.read_pickle('ext_odds.pkl');d=d[d.home_team.notna()].copy();d['h']=d.home_team.map(lambda x:C.get(nm(x)));d['a']=d.away_team.map(lambda x:C.get(nm(x)))
    miss=set(d.home_team[d.h.isna()]);d=d[d.h.notna()&d.a.notna()]
    d['start']=pd.to_datetime(d.commence_time,utc=True,errors='coerce',format='mixed');t=pd.to_datetime(d.snapshot_taken_at_utc,utc=True,errors='coerce',format='mixed')
    api=pd.to_datetime(d.api_snapshot_timestamp_utc,utc=True,errors='coerce',format='mixed');d['t']=api.fillna(t);d['gd']=d.start.dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d');return d[d.t.notna()&d.start.notna()&(d.t<d.start)],miss
if __name__=='__main__':
    d,miss=ext();print('unmapped',miss);d['lab']=d.file.str.extract(r'_(open|morning|midday|close)')[0].fillna('plain');d['hrs']=(d.start-d.t).dt.total_seconds()/3600
    f=d[d.bookmaker=='fanduel'];print(f.groupby([f.gd.str[:7],'lab']).size().unstack().fillna(0).astype(int).to_string());print(d.groupby(d.gd.str[:4]).bookmaker.value_counts().unstack().fillna(0).astype(int).T.to_string())
    f=f[f.gd>='2026-09-29'];o=pd.read_csv('paired.csv');o['h']=o.game.str.split('@').str[1];o['a']=o.game.str.split('@').str[0]
    # closest-price check vs user's own submitted FanDuel lines, same-day snapshots
    R=[]
    for r in o[(o.market=='moneyline')].itertuples():
        g=f[(f.gd==r.date)&(f.h==r.h)&(f.a==r.a)]
        if len(g)==0: R.append((r.date,np.nan));continue
        c=np.where(r.home==1,g.ml_home,g.ml_away).astype(float);R.append((r.date,np.min(np.abs(imp(c)-imp(r.od)))))
    e=pd.DataFrame(R,columns=['d','x']);print('user ML lines',len(e),'found',e.x.notna().sum(),'median prob diff %.4f'%e.x.median(),'within 1pt',(e.x<.01).sum(),'>4pt',(e.x>.04).sum())
    R=[]
    for r in o[(o.market=='total')].itertuples():
        g=f[(f.gd==r.date)&(f.h==r.h)&(f.a==r.a)];R.append(np.nan if len(g)==0 else float((g.total_line==r.line).any()))
    print('totals line match',np.nanmean(R),np.isfinite(R).sum())
