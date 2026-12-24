import re,io,pandas as pd,numpy as np
H='/mnt/user-data/uploads/df260948-WSHL_X_NHL_COMPLETE_HANDOFF_2026-12-23.md'
def blocks():
    t=open(H,encoding='utf8').read();t=t[t.index('## PART IV.'):]
    out={}
    for m in re.finditer(r'### (IV-[A-G])[^\n]*\n```csv\n(.*?)```',t,re.S): out[m[1]]=pd.read_csv(io.StringIO(m[2]))
    return out
def win(o): return np.where(np.asarray(o,float)>0,np.asarray(o,float)/100,100/np.abs(np.asarray(o,float)))
def imp(o): return 1/(1+win(o))
