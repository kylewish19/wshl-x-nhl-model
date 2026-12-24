import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('market.py').read().split("if __name__=='__main__':")[0])
import pandas as pd
D['gate']=A.gate(D.f,D.od);D['gu']=A.gate(D.u,D.od)
b=blocks();p=b['IV-B']
# his real totals Playable (non-late)
t=p[(p.market=='total')&(p.cohort!='late')].copy();t['a']=t.game.str.split('@').str[0];t['h']=t.game.str.split('@').str[1];t['sel']=t.selection.str.lower()
m=t.merge(D[D.market=='total'],on=['date','h','a','sel'],how='left',suffixes=('','_x'));print('his',len(t),'matched',m.pr.notna().sum(),'also pass rebuilt gate',m.gate.fillna(False).sum(),'result agree',(m[m.pr.notna()&(m.line==m.line_x)].y==(m[m.pr.notna()&(m.line==m.line_x)].result=='WIN')).mean())
D['d_']=pd.to_datetime(D.date).dt.strftime('%Y-%m-%d') if D.date.dtype!=object else D.date
a=b['IV-A'];a=a[a.source!='late'];sub={(r.date,r.game) for r in a[a.market=='total'].itertuples()}
D['sub']=[(x,f'{c}@{h}') in sub for x,c,h in zip(D.d_,D.a,D.h)]
S26=D.season.eq('20262027')
for mk in ('total','spread','ml'):
    for n,k in (('submitted games',D['sub'] if mk=='total' else None),('NOT submitted',~D['sub'] if mk=='total' else None)):
        if k is not None:A.fmt(f'{mk} official gate {n}',(S26&(D.market==mk)&D.gate&k).to_numpy(),D.pr.to_numpy(),D.y.to_numpy(),D.date)
q=D[S26&(D.market=='total')&D.gate];print(q.groupby(['line','sel']).agg(n=('y','size'),w=('y','sum'),u=('pr','sum')))
d,_=ext();d['lab']=d.file.str.extract(r'_(open|morning|midday|close)')[0].fillna('plain');d['yr']=np.where(d.gd<'2024-08','23-24',np.where(d.gd<'2025-08','24-25',np.where(d.gd<'2026-08','25-26','26-27')))
for c in ('total_over_odds','spread_home_odds'): print(c);print(d[pd.to_numeric(d[c],errors='coerce').notna()].groupby(['yr','lab','bookmaker']).gd.agg(lambda s:len(s)).unstack('yr').fillna(0).astype(int).to_string())
r=pd.read_pickle('ext_odds.pkl');r=r[r.date.astype(str)<'2024-08'];print('23-24 raw',len(r),r.file.str.replace(r'\d','#',regex=True).value_counts().head(3).to_dict(),r.bookmaker.value_counts().to_dict());print(r.head(1).T.dropna().to_string())
