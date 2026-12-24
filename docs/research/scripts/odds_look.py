import pandas as pd,glob
O='/home/claude/nielsenz/odds-api-current-save/data/'
fs=sorted(glob.glob(O+'historical/*.csv'))+sorted(glob.glob(O+'*.csv'))
L=[]
for f in fs:
    try:d=pd.read_csv(f)
    except Exception as e: continue
    d['file']=f.split('/')[-1];L.append(d)
d=pd.concat(L,ignore_index=True);print(d.shape,d.columns.tolist());print(d.head(4).T.to_string())
for c in d.columns:
    if d[c].nunique()<40:print(c,d[c].value_counts(dropna=False).head(30).to_dict())
d.to_pickle('/home/claude/work/research/ext_odds.pkl')
