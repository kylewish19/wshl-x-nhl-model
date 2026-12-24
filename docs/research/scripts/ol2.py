import pandas as pd,glob
O='/home/claude/nielsenz/odds-api-current-save/'
L=[]
for f in glob.glob(O+'**/*.csv',recursive=True):
    try:d=pd.read_csv(f,low_memory=False)
    except Exception:continue
    if {'home_team','bookmaker','ml_home'}<=set(d.columns):
        d['file']=f[len(O):];L.append(d)
d=pd.concat(L,ignore_index=True);d=d[d.sport.astype(str).str.contains('NHL|icehockey',case=False)|d.sport.isna()];d['date']=d.date.astype(str);d['m']=d.date.str[:7];d.to_pickle('/home/claude/work/research/ext_odds.pkl')
print(len(d));f=d[d.bookmaker.eq('fanduel')];print(f.groupby('m').agg(rows=('file','size'),games=('game_id','nunique')).T.to_string());print(f.file.str.replace(r'\d','#',regex=True).value_counts().head(15))
